"""
Paso 18B — Streaming con LangGraph

.astream_events() emite eventos mientras el grafo se ejecuta:
  - on_chain_start/end   → un nodo del grafo empieza o termina
  - on_chat_model_stream → un token del LLM
  - on_tool_start/end    → una tool empieza o termina

Esto permite mostrar al usuario:
  "Consultando fichajes..."  ← on_tool_start
  "Miguel fichó a las 08:00" ← on_chat_model_stream (token a token)
"""

import asyncio
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain.agents import create_agent

load_dotenv()

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


# ── Tools de ejemplo ──────────────────────────────────────────────────────────

@tool
def consultar_ventas(fecha: str) -> str:
    """Consulta las ventas de una fecha concreta (formato YYYY-MM-DD)."""
    # Simulamos datos sin BD para este ejemplo
    return f"Ventas del {fecha}: 12 tickets, total 380€"


@tool
def consultar_empleados() -> str:
    """Lista los empleados activos del restaurante."""
    return "Empleados activos: Laura Moreno, Miguel Romero, Elena Torres, Antonio Díaz"


# ── Agente ────────────────────────────────────────────────────────────────────

agente = create_agent(
    llm,
    tools=[consultar_ventas, consultar_empleados],
    system_prompt="Eres un asistente del restaurante. Responde siempre en español.",
)


# ── Streaming de eventos ──────────────────────────────────────────────────────

async def preguntar_con_stream(pregunta: str):
    print(f"\nPregunta: {pregunta}")
    print("-" * 50)

    async for evento in agente.astream_events(
        {"messages": [HumanMessage(content=pregunta)]},
        version="v2",
    ):
        tipo = evento["event"]
        nombre = evento.get("name", "")

        if tipo == "on_tool_start":
            tool_input = evento["data"].get("input", {})
            print(f"\n🔧 Ejecutando tool: {nombre}({tool_input})")

        elif tipo == "on_tool_end":
            resultado = evento["data"].get("output", "")
            print(f"   → {resultado}")

        elif tipo == "on_chat_model_stream":
            token = evento["data"]["chunk"].content
            if token:
                print(token, end="", flush=True)

    print("\n")


# ── Demo ──────────────────────────────────────────────────────────────────────

async def main():
    await preguntar_con_stream("¿Cuánto se vendió el 2026-05-26?")
    await preguntar_con_stream("¿Qué empleados tenemos y cuántas ventas hubo el 2026-05-01?")

asyncio.run(main())
