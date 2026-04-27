from flask import Flask, render_template, request, Response, stream_with_context
import os
from groq import Groq
from ddgs import DDGS
import subprocess
import json

app = Flask(__name__)
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
MODELO = "qwen/qwen3-32b"

def ejecutar_comando(comando):
    try:
        resultado = subprocess.run(comando, shell=True, capture_output=True, text=True, timeout=30)
        salida = resultado.stdout or resultado.stderr
        return salida[:2000] if salida else "Comando ejecutado sin salida."
    except Exception as e:
        return f"Error: {e}"

def leer_archivo(ruta):
    try:
        with open(ruta, "r") as f:
            return f.read()
    except Exception as e:
        return f"Error al leer: {e}"

def escribir_archivo(ruta, contenido):
    try:
        with open(ruta, "w") as f:
            f.write(contenido)
        return f"Archivo '{ruta}' guardado correctamente."
    except Exception as e:
        return f"Error al escribir: {e}"

def buscar_internet(query):
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=4))
        if not resultados:
            return "No se encontraron resultados."
        texto = ""
        for r in resultados:
            texto += f"Título: {r['title']}\n"
            texto += f"Resumen: {r['body']}\n"
            texto += f"URL: {r['href']}\n\n"
        return texto[:2000]
    except Exception as e:
        return f"Error al buscar: {e}"

herramientas = [
    {
        "type": "function",
        "function": {
            "name": "ejecutar_comando",
            "description": "Ejecuta un comando bash en la terminal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comando": {"type": "string", "description": "El comando bash a ejecutar"}
                },
                "required": ["comando"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "leer_archivo",
            "description": "Lee el contenido de un archivo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta del archivo"}
                },
                "required": ["ruta"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escribir_archivo",
            "description": "Crea o escribe un archivo con el contenido dado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta del archivo"},
                    "contenido": {"type": "string", "description": "Contenido a escribir"}
                },
                "required": ["ruta", "contenido"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_internet",
            "description": "Busca información actualizada en internet sobre cualquier tema.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "La búsqueda a realizar"}
                },
                "required": ["query"]
            }
        }
    }
]

def usar_herramienta(nombre, args):
    if nombre == "ejecutar_comando":
        return ejecutar_comando(args["comando"])
    elif nombre == "leer_archivo":
        return leer_archivo(args["ruta"])
    elif nombre == "escribir_archivo":
        return escribir_archivo(args["ruta"], args["contenido"])
    elif nombre == "buscar_internet":
        return buscar_internet(args["query"])
    return "Herramienta no encontrada."

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    tarea = request.json.get("mensaje")

    def generar():
        mensajes = [
            {
                "role": "system",
                "content": (
                    "Eres un asistente de programación autónomo tipo Devin. "
                    "Puedes buscar en internet, crear archivos, ejecutar código y más. "
                    "Usa las herramientas disponibles para completar tareas paso a paso. "
                    "Responde siempre en español."
                )
            },
            {"role": "user", "content": tarea}
        ]

        for paso in range(10):
            yield f"data: {json.dumps({'tipo': 'paso', 'texto': f'--- Paso {paso+1} ---'})}\n\n"

            respuesta = client.chat.completions.create(
                model=MODELO,
                messages=mensajes,
                tools=herramientas,
                tool_choice="auto",
                max_tokens=4096
            )
            mensaje = respuesta.choices[0].message

            if not mensaje.tool_calls:
                yield f"data: {json.dumps({'tipo': 'final', 'texto': mensaje.content})}\n\n"
                return

            mensajes.append({
                "role": "assistant",
                "content": mensaje.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments}
                    }
                    for tc in mensaje.tool_calls
                ]
            })

            for tc in mensaje.tool_calls:
                nombre = tc.function.name
                args = json.loads(tc.function.arguments)
                yield f"data: {json.dumps({'tipo': 'herramienta', 'nombre': nombre, 'args': args})}\n\n"
                resultado = usar_herramienta(nombre, args)
                yield f"data: {json.dumps({'tipo': 'resultado', 'texto': resultado})}\n\n"
                mensajes.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": resultado
                })

    return Response(stream_with_context(generar()), mimetype="text/event-stream")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
