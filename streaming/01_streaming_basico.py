"""
Paso 18 — Streaming básico

Sin streaming: el LLM genera toda la respuesta internamente y te la devuelve
               de golpe cuando termina (5-10 segundos de espera).

Con streaming:  el LLM emite cada token conforme lo genera. Tú los recibes
               y los muestras en tiempo real, como hace ChatGPT.

LangChain expone dos métodos:
  llm.invoke()  → espera toda la respuesta (str)
  llm.stream()  → devuelve un iterador de chunks, uno por token
"""

import time
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

load_dotenv()

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.7)

PREGUNTA = "Explícame en 5 puntos qué es un agente de IA."

# ── Sin streaming ─────────────────────────────────────────────────────────────

print("=" * 60)
print("SIN STREAMING — esperas a que termine...")
print("=" * 60)

inicio = time.time()
respuesta = llm.invoke([HumanMessage(content=PREGUNTA)])
fin = time.time()

print(respuesta.content)
print(f"\n⏱  Tiempo de espera: {fin - inicio:.1f}s\n")

# ── Con streaming ─────────────────────────────────────────────────────────────

print("=" * 60)
print("CON STREAMING — tokens en tiempo real:")
print("=" * 60)

inicio = time.time()
primer_token = None

for chunk in llm.stream([HumanMessage(content=PREGUNTA)]):
    if chunk.content:
        if primer_token is None:
            primer_token = time.time()
            print(f"(primer token en {primer_token - inicio:.1f}s)\n")
        print(chunk.content, end="", flush=True)

print(f"\n\n⏱  Tiempo total: {time.time() - inicio:.1f}s")
