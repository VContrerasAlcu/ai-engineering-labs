"""
Multi-agent con LangGraph — Supervisor Pattern

Arquitectura:
  Usuario → Supervisor → Agente Fichajes  → Supervisor → Respuesta final
                       → Agente Ventas   →

El supervisor decide qué agente especializado necesita la pregunta,
ese agente ejecuta sus tools y devuelve el resultado al supervisor,
que sintetiza la respuesta final.
"""

from typing import TypedDict, Literal
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from agents.fichajes import agente_fichajes
from agents.ventas import agente_ventas
from validaciones import validar_entrada, validar_salida

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

# ── Estado ────────────────────────────────────────────────────────────────────

class Estado(TypedDict):
    pregunta: str
    siguiente: str
    resultado_agente: str
    respuesta_final: str

# ── Nodos ─────────────────────────────────────────────────────────────────────

def nodo_supervisor(estado: Estado) -> dict:
    """Decide qué agente especializado debe responder la pregunta."""
    respuesta = llm.invoke([
        SystemMessage(content="""Eres un supervisor que decide qué agente especializado debe responder.
Analiza la pregunta y responde SOLO con una de estas palabras:
- "fichajes" → si la pregunta es sobre empleados, fichajes, horarios, entradas/salidas
- "ventas" → si la pregunta es sobre ventas, tickets, facturación, ingresos
- "fin" → si ya tienes un resultado_agente suficiente para responder al usuario

Responde ÚNICAMENTE con la palabra, sin explicación."""),
        HumanMessage(content=f"""Pregunta: {estado['pregunta']}
Resultado previo del agente: {estado.get('resultado_agente', 'ninguno')}""")
    ])
    decision = respuesta.content.strip().lower()
    if decision not in ("fichajes", "ventas", "fin"):
        decision = "fin"
    print(f"[Supervisor] → delega a: {decision}")
    return {"siguiente": decision}


def nodo_fichajes(estado: Estado) -> dict:
    """Ejecuta el agente especializado en fichajes."""
    print("[Agente Fichajes] ejecutando...")
    resultado = agente_fichajes.invoke({"messages": [HumanMessage(content=estado["pregunta"])]})
    return {"resultado_agente": resultado["messages"][-1].content}


def nodo_ventas(estado: Estado) -> dict:
    """Ejecuta el agente especializado en ventas."""
    print("[Agente Ventas] ejecutando...")
    resultado = agente_ventas.invoke({"messages": [HumanMessage(content=estado["pregunta"])]})
    return {"resultado_agente": resultado["messages"][-1].content}


def nodo_sintetizar(estado: Estado) -> dict:
    """Sintetiza la respuesta final con el resultado del sub-agente."""
    respuesta = llm.invoke([
        SystemMessage(content="Eres un asistente de empresa. Formula una respuesta clara y concisa en español."),
        HumanMessage(content=f"""Pregunta original: {estado['pregunta']}
Información obtenida: {estado['resultado_agente']}

Redacta una respuesta final para el usuario.""")
    ])

    permitido, motivo = validar_salida(respuesta.content)
    if not permitido:
        return {"respuesta_final": f"[Respuesta bloqueada por seguridad: {motivo}]"}

    return {"respuesta_final": respuesta.content}

# ── Routing ───────────────────────────────────────────────────────────────────

def router(estado: Estado) -> Literal["nodo_fichajes", "nodo_ventas", "nodo_sintetizar"]:
    if estado["siguiente"] == "fichajes":
        return "nodo_fichajes"
    elif estado["siguiente"] == "ventas":
        return "nodo_ventas"
    else:
        return "nodo_sintetizar"

# ── Grafo ─────────────────────────────────────────────────────────────────────

grafo = StateGraph(Estado)

grafo.add_node("nodo_supervisor", nodo_supervisor)
grafo.add_node("nodo_fichajes", nodo_fichajes)
grafo.add_node("nodo_ventas", nodo_ventas)
grafo.add_node("nodo_sintetizar", nodo_sintetizar)

grafo.add_edge(START, "nodo_supervisor")
grafo.add_conditional_edges("nodo_supervisor", router)
grafo.add_edge("nodo_fichajes", "nodo_supervisor")
grafo.add_edge("nodo_ventas", "nodo_supervisor")
grafo.add_edge("nodo_sintetizar", END)

app = grafo.compile()

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    preguntas = [
        "¿Cuáles son los últimos fichajes de Miguel?",
        "¿Cuánto se vendió el 2026-05-20?",
        "Muéstrame los empleados que trabajan en el restaurante",
    ]

    for pregunta in preguntas:
        print(f"\n{'='*60}")
        print(f"Pregunta: {pregunta}")
        print('='*60)

        permitido, motivo = validar_entrada(pregunta)
        if not permitido:
            print(f"[Guardrail entrada] BLOQUEADA: {motivo}")
            continue

        resultado = app.invoke({"pregunta": pregunta, "resultado_agente": "", "respuesta_final": ""})
        print(f"\nRespuesta: {resultado['respuesta_final']}")
