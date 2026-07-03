"""
Paso 21B — Context Management integrado en el bot de WhatsApp

Versión mejorada de memoria.py que añade summarization automática.

Diferencia con el original:
  - Antes: al llegar a MAX_MENSAJES simplemente descartaba los más antiguos
  - Ahora: resume los mensajes antiguos y guarda el resumen en Redis
            → el bot recuerda datos clave aunque la conversación sea larga

Cómo funciona:
  guardar_historial() detecta cuando se supera el límite y llama a _resumir()
  antes de guardar, inyectando el resumen como primer mensaje del historial.
"""

import os
import redis
import json
from langchain_groq import ChatGroq
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage,
    messages_to_dict, messages_from_dict,
)

TTL_SEGUNDOS = 1800   # 30 minutos sin actividad → se borra el historial
MAX_MENSAJES = 20     # máximo de mensajes antes de resumir
VENTANA_RECIENTE = 10 # cuántos mensajes recientes conservar tras resumir

_r = redis.Redis(host="localhost", port=6379, decode_responses=True)
_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


def _clave(telefono: str) -> str:
    return f"historial:{telefono}"


def _solo_visibles(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Filtra ToolMessages e AIMessages intermedios (sin texto final)."""
    return [
        m for m in messages
        if isinstance(m, HumanMessage)
        or (isinstance(m, AIMessage) and m.content and not getattr(m, "tool_calls", None))
    ]


def _resumir(mensajes_viejos: list[BaseMessage]) -> AIMessage:
    """Llama al LLM para resumir los mensajes que se van a descartar."""
    historial_texto = "\n".join(
        f"{'Usuario' if isinstance(m, HumanMessage) else 'Bot'}: {m.content}"
        for m in mensajes_viejos
    )
    resumen = _llm.invoke([
        SystemMessage(content=(
            "Resume en 3-4 frases la siguiente conversación de un bot de restaurante. "
            "Captura: nombre del usuario, datos de fichajes, incidencias y cualquier dato numérico relevante."
        )),
        HumanMessage(content=historial_texto),
    ])
    return AIMessage(content=f"[Contexto de conversación anterior: {resumen.content}]")


def obtener_historial(telefono: str) -> list[BaseMessage]:
    items = _r.lrange(_clave(telefono), 0, -1)
    if not items:
        return []
    dicts = [json.loads(item) for item in items]
    return _solo_visibles(messages_from_dict(dicts))


def guardar_historial(telefono: str, messages: list[BaseMessage]):
    clave = _clave(telefono)
    visibles = _solo_visibles(messages)

    if len(visibles) > MAX_MENSAJES:
        # Los mensajes que no caben → resumir
        punto_corte = len(visibles) - VENTANA_RECIENTE
        mensajes_viejos = visibles[:punto_corte]
        mensajes_recientes = visibles[punto_corte:]

        resumen = _resumir(mensajes_viejos)
        visibles = [resumen] + mensajes_recientes

    pipe = _r.pipeline()
    pipe.delete(clave)
    for msg_dict in messages_to_dict(visibles):
        pipe.rpush(clave, json.dumps(msg_dict, ensure_ascii=False))
    pipe.expire(clave, TTL_SEGUNDOS)
    pipe.execute()


def limpiar_historial(telefono: str):
    _r.delete(_clave(telefono))
