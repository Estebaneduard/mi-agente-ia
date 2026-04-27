from duckduckgo_search import DDGS

def buscar_internet(query):
    try:
        with DDGS() as ddgs:
            resultados = list(ddgs.text(query, max_results=4))
        if not resultados:
            return "No se encontraron resultados."
        texto = ""
        for r in resultados:
            texto += f"Titulo: {r['title']}\n"
            texto += f"Resumen: {r['body']}\n"
            texto += f"URL: {r['href']}\n\n"
        return texto[:2000]
    except Exception as e:
        return f"Error al buscar: {e}"

# Prueba
print(buscar_internet("qué es Python"))
