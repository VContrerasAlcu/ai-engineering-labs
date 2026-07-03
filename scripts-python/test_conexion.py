# test_conexion.py
#
# Verifica que Ollama responde y genera un embedding de prueba.
# Equivalente a scripts/test-conexion.js
#
# Uso: python test_conexion.py

from langchain_ollama import OllamaEmbeddings

embeddings = OllamaEmbeddings(
    model="nomic-embed-text:latest",
    base_url="http://vcontreras.es:11434"
)

print("Conectando con Ollama...")
vector = embeddings.embed_query("hola mundo")

print(f"Embedding generado: {len(vector)} dimensiones")
print(f"Primeros 5 valores: {vector[:5]}")
print("\nConexion con Ollama OK")
