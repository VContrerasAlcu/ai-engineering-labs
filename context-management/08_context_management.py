"""
Paso 21A — Context Management: Truncation y Summarization

Los LLMs tienen un límite de tokens en su ventana de contexto.
Una conversación larga acaba superándolo → error de la API o respuestas incoherentes.

Estrategias:
  1. Truncation   — elimina los mensajes más antiguos (rápido, pero pierde info)
  2. Summarization — resume los mensajes antiguos con un LLM antes de eliminarlos
                     (conserva el contexto, pero cuesta tokens extra)

Este script simula una conversación de 15 turnos y aplica ambas estrategias,
mostrando qué información conserva cada una cuando se supera el límite.
"""

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

load_dotenv()

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

LIMITE_MENSAJES = 6   # máximo de mensajes a conservar en contexto
SYSTEM = SystemMessage(content="Eres un asistente de un restaurante. Responde en español, de forma breve.")


# ── Utilidades ────────────────────────────────────────────────────────────────

def contar_tokens_aprox(messages: list) -> int:
    """Aproximación: 1 token ≈ 4 caracteres."""
    total = sum(len(str(m.content)) for m in messages)
    return total // 4


def mostrar_historial(etiqueta: str, messages: list):
    print(f"\n{'─'*50}")
    print(f"  {etiqueta}  ({len(messages)} mensajes, ~{contar_tokens_aprox(messages)} tokens)")
    print(f"{'─'*50}")
    for m in messages:
        rol = "Usuario" if isinstance(m, HumanMessage) else "Bot   "
        contenido = str(m.content)[:80] + ("..." if len(str(m.content)) > 80 else "")
        print(f"  {rol}: {contenido}")


# ── Estrategia 1: Truncation ──────────────────────────────────────────────────

def truncar(messages: list, limite: int) -> list:
    """Conserva solo los últimos `limite` mensajes."""
    return messages[-limite:]


# ── Estrategia 2: Summarization ───────────────────────────────────────────────

def resumir_y_truncar(messages: list, limite: int) -> list:
    """
    Cuando hay más mensajes que el límite:
      1. Resume los mensajes que se van a descartar
      2. Guarda el resumen como un AIMessage especial al principio
      3. Conserva solo los últimos mensajes recientes
    """
    if len(messages) <= limite:
        return messages

    # Los mensajes "viejos" que no caben → los resumimos
    punto_corte = len(messages) - limite
    mensajes_viejos = messages[:punto_corte]
    mensajes_recientes = messages[punto_corte:]

    # Pedir al LLM que resuma la conversación antigua
    historial_texto = "\n".join(
        f"{'Usuario' if isinstance(m, HumanMessage) else 'Bot'}: {m.content}"
        for m in mensajes_viejos
    )
    resumen_resp = llm.invoke([
        SystemMessage(content="Resume la siguiente conversación en 2-3 frases, capturando los datos clave mencionados."),
        HumanMessage(content=historial_texto),
    ])

    resumen_msg = AIMessage(content=f"[Resumen de conversación anterior: {resumen_resp.content}]")
    return [resumen_msg] + mensajes_recientes


# ── Demo ──────────────────────────────────────────────────────────────────────

# Simulamos una conversación de 10 turnos con datos relevantes
conversacion_completa = [
    HumanMessage(content="Hola, me llamo Pedro y trabajo como cocinero"),
    AIMessage(content="Hola Pedro, encantado. ¿En qué puedo ayudarte?"),
    HumanMessage(content="Quiero saber mis horas del mes de mayo"),
    AIMessage(content="En mayo trabajaste 168 horas en total."),
    HumanMessage(content="¿Y cuántos días libres tuve?"),
    AIMessage(content="Tuviste 8 días libres en mayo."),
    HumanMessage(content="¿Cuál fue mi día con más horas?"),
    AIMessage(content="El día con más horas fue el 15 de mayo con 10 horas."),
    HumanMessage(content="¿Hay alguna incidencia en mis fichajes?"),
    AIMessage(content="Sí, el 26 de mayo no registraste la salida."),
    HumanMessage(content="Ah sí, me olvidé. ¿Y las ventas de ayer?"),
    AIMessage(content="Ayer se vendieron 320€ en 18 tickets."),
    HumanMessage(content="¿Quién vendió más?"),
    AIMessage(content="El turno de tarde facturó 210€, el de mañana 110€."),
    HumanMessage(content="¿Cuánto se vendió esta semana en total?"),
    AIMessage(content="Esta semana: 1.840€ en 94 tickets."),
]

print("=" * 60)
print("CONVERSACIÓN COMPLETA")
print("=" * 60)
mostrar_historial("Original", conversacion_completa)

print("\n\n" + "=" * 60)
print("ESTRATEGIA 1 — TRUNCATION")
print(f"Solo conserva los últimos {LIMITE_MENSAJES} mensajes. Los anteriores se pierden.")
print("=" * 60)
truncado = truncar(conversacion_completa, LIMITE_MENSAJES)
mostrar_historial("Tras truncar", truncado)
print("\n⚠  Pedro, su nombre y el dato del 26 de mayo se han perdido.")

print("\n\n" + "=" * 60)
print("ESTRATEGIA 2 — SUMMARIZATION")
print(f"Resume los mensajes viejos, conserva los últimos {LIMITE_MENSAJES}.")
print("=" * 60)
resumido = resumir_y_truncar(conversacion_completa, LIMITE_MENSAJES)
mostrar_historial("Tras resumir", resumido)
print("\n✓  El resumen captura que Pedro es cocinero y la incidencia del 26/05.")
