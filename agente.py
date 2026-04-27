import subprocess
from groq import Groq
import json

client = Groq(api_key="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")
MODELO = "llama-3.3-70b-versatile"

def ejecutar_comando(comando: str) -> str:
    try:
        resultado = subprocess.run(comando, shell=True, capture_output=True, text=True, timeout=30)
        salida = resultado.stdout or resultado.stderr
        return salida[:2000] if salida else "Comando ejecutado sin salida."
    except Exception as e:
        return f"Error: {e}"

def leer_archivo(ruta: str) -> str:
    try:
        with open(ruta, "r") as f:
            return f.read()
    except Exception as e:
        return f"Error al leer: {e}"

def escribir_archivo(ruta: str, contenido: str) -> str:
    try:
        with open(ruta, "w") as f:
            f.write(contenido)
        return f"Archivo '{ruta}' guardado correctamente."
    except Exception as e:
        return f"Error al escribir: {e}"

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
            "description": "Lee el contenido de un archivo en disco.",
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
    }
]

def usar_herramienta(nombre: str, args: dict) -> str:
    print(f"\n🔧 Herramienta: {nombre}")
    print(f"   Args: {args}")
    if nombre == "ejecutar_comando":
        resultado = ejecutar_comando(args["comando"])
    elif nombre == "leer_archivo":
        resultado = leer_archivo(args["ruta"])
    elif nombre == "escribir_archivo":
        resultado = escribir_archivo(args["ruta"], args["contenido"])
    else:
        resultado = f"Herramienta '{nombre}' no reconocida."
    print(f"   Resultado: {resultado[:200]}")
    return resultado

def correr_agente(tarea: str):
    print(f"\n🤖 Tarea: {tarea}\n")
    mensajes = [
        {
            "role": "system",
            "content": "Eres un asistente de programación autónomo tipo Devin. Usa las herramientas disponibles para completar tareas paso a paso. Siempre verifica tu trabajo ejecutando el código que crees."
        },
        {"role": "user", "content": tarea}
    ]

    for paso in range(10):
        print(f"--- Paso {paso + 1} ---")
        respuesta = client.chat.completions.create(
            model=MODELO,
            messages=mensajes,
            tools=herramientas,
            tool_choice="auto",
            max_tokens=4096
        )
        mensaje = respuesta.choices[0].message

        if not mensaje.tool_calls:
            print(f"\n✅ Agente terminó:\n{mensaje.content}")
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
            resultado = usar_herramienta(nombre, args)
            mensajes.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": resultado
            })

    print("\n⚠️  Se alcanzó el límite de pasos.")

if __name__ == "__main__":
    print("╔══════════════════════════╗")
    print("║   Mi Agente IA 🤖        ║")
    print("╚══════════════════════════╝")
    tarea = input("\n¿Qué quieres que haga? > ")
    correr_agente(tarea)
