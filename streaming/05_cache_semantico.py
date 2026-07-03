"""
Paso 19B — Semantic Cache manual

El exact cache falla con variaciones de lenguaje natural:
  "¿Qué es un índice en BD?"  ≠  "Explícame qué es un índice de BD"
  → mismo significado, distintas claves → dos llamadas al LLM

Solución: semantic cache
  1. Convierte la pregunta en un embedding (vector numérico)
  2. Compara con los embeddings de preguntas ya respondidas (similitud coseno)
  3. Si alguna es muy similar (> umbral), devuelve esa respuesta
  4. Si no, llama al LLM y guarda pregunta + embedding + respuesta

No usamos ninguna librería de caché — lo construimos desde cero
para entender exactamente qué ocurre por dentro.
"""

import time
import json
import numpy as np
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

load_dotenv()

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

CACHE_FILE = Path("semantic_cache.json")
UMBRAL = 0.92          # similitud coseno mínima para considerar "la misma pregunta"
OLLAMA_URL = "http://localhost:11434"   # túnel SSH activo


# ── Embeddings via Ollama ─────────────────────────────────────────────────────

import urllib.request

def get_embedding(texto: str) -> list[float]:
    """Llama a Ollama para obtener el embedding del texto."""
    payload = json.dumps({"model": "nomic-embed-text", "input": texto}).encode()
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/embed",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())["embeddings"][0]


def similitud_coseno(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a), np.array(b)
    return float(np.dot(va, vb) / (np.linalg.norm(va) * np.linalg.norm(vb)))


# ── Caché en disco (JSON) ─────────────────────────────────────────────────────

def cargar_cache() -> list[dict]:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return []


def guardar_cache(entradas: list[dict]):
    CACHE_FILE.write_text(json.dumps(entradas, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Función principal ─────────────────────────────────────────────────────────

def preguntar(pregunta: str) -> tuple[str, bool]:
    """
    Devuelve (respuesta, desde_cache).
    Busca en caché semántica antes de llamar al LLM.
    """
    entradas = cargar_cache()
    embedding_pregunta = get_embedding(pregunta)

    # Buscar en caché
    mejor_similitud = 0.0
    mejor_respuesta = None
    for entrada in entradas:
        sim = similitud_coseno(embedding_pregunta, entrada["embedding"])
        if sim > mejor_similitud:
            mejor_similitud = sim
            mejor_respuesta = entrada["respuesta"]

    if mejor_similitud >= UMBRAL:
        return mejor_respuesta, True  # cache hit

    # Cache miss → llamar al LLM
    respuesta = llm.invoke([HumanMessage(content=pregunta)]).content

    # Guardar en caché
    entradas.append({
        "pregunta": pregunta,
        "embedding": embedding_pregunta,
        "respuesta": respuesta,
    })
    guardar_cache(entradas)

    return respuesta, False


# ── Demo ──────────────────────────────────────────────────────────────────────

preguntas = [
    "¿Qué es un índice en una base de datos?",          # original → LLM
    "Explícame qué es un índice de base de datos",      # similar  → caché
    "¿Para qué sirven los índices en BD?",              # similar  → caché
    "¿Qué es el protocolo HTTP?",                       # distinta → LLM
]

print(f"Umbral de similitud: {UMBRAL}\n")
print("=" * 60)

for pregunta in preguntas:
    inicio = time.time()
    respuesta, desde_cache = preguntar(pregunta)
    elapsed = time.time() - inicio

    origen = "CACHÉ ⚡" if desde_cache else "LLM   🌐"
    print(f"[{origen}] {elapsed:.2f}s")
    print(f"  Pregunta:  {pregunta}")
    print(f"  Respuesta: {respuesta[:100]}...")
    print()
