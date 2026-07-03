"""
Paso 19A — Exact Cache con SQLite

LangChain tiene un sistema de caché global: set_llm_cache().
Una vez activado, TODAS las llamadas a cualquier LLM pasan por él
automáticamente — sin cambiar nada en el resto del código.

Clave de caché = hash(prompt + modelo + parámetros)
Si la clave existe en SQLite → devuelve la respuesta guardada (instantáneo)
Si no existe              → llama al LLM y guarda el resultado

Limitación: solo acierta si el prompt es EXACTAMENTE igual.
"""

import time
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
import langchain
from langchain_community.cache import SQLiteCache

load_dotenv()

# Activar caché global — se guarda en un archivo local
langchain.llm_cache = SQLiteCache(database_path="llm_cache.db")

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

PREGUNTA = "¿Qué es un índice en una base de datos? Responde en 2 frases."


def medir(etiqueta: str, pregunta: str):
    inicio = time.time()
    respuesta = llm.invoke([HumanMessage(content=pregunta)])
    elapsed = time.time() - inicio
    print(f"[{etiqueta}] {elapsed:.2f}s → {respuesta.content[:80]}...")
    print()


print("=" * 60)
print("Primera llamada — sin caché, llama al LLM")
print("=" * 60)
medir("1ª llamada ", PREGUNTA)

print("=" * 60)
print("Segunda llamada — MISMO prompt, sale de caché")
print("=" * 60)
medir("2ª llamada ", PREGUNTA)

print("=" * 60)
print("Tercera llamada — prompt DISTINTO, llama al LLM")
print("=" * 60)
medir("3ª llamada ", "¿Qué es un índice en una base de datos? Responde en 3 frases.")

print("El archivo llm_cache.db contiene todas las respuestas guardadas.")
print("Bórralo para resetear la caché.")
