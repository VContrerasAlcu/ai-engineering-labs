# chat_tienda.py
#
# Paso 10B — Memoria con MemorySaver
#
# Diferencias respecto a grafo_tienda.py:
#   1. Estado tiene campo "historial" con Annotated[list, operator.add]
#      → se ACUMULA entre invocaciones en vez de sobreescribirse
#   2. Compilado con checkpointer=MemorySaver()
#      → LangGraph guarda el estado completo después de cada run
#   3. config={"configurable": {"thread_id": "..."}} identifica la sesión
#      → mismo thread_id = misma memoria; distinto thread_id = nueva conversación
#   4. El nodo "responder" incluye el historial en el prompt
#      → el LLM puede responder teniendo en cuenta preguntas anteriores
#
# Uso: python chat_tienda.py

import operator
from typing import TypedDict, Annotated, Literal
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_qdrant import QdrantVectorStore
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from qdrant_client import QdrantClient

# ---------------------------------------------------------------------------
# 1. ESTADO
# ---------------------------------------------------------------------------
# Annotated[list[dict], operator.add] es la clave:
#   - operator.add para listas = concatenación (como + en Python)
#   - cuando un nodo devuelve {"historial": [x]}, LangGraph hace:
#     historial_nuevo = historial_existente + [x]
#   - sin Annotated, lo sobreescribiría completamente

class EstadoTienda(TypedDict):
    pregunta:   str
    categoria:  str
    documentos: list[str]
    respuesta:  str
    historial:  Annotated[list[dict], operator.add]

# ---------------------------------------------------------------------------
# 2. RECURSOS
# ---------------------------------------------------------------------------

OLLAMA_URL = "http://vcontreras.es:11434"

llm = ChatOllama(model="llama3.2:3b", base_url=OLLAMA_URL, temperature=0)
embeddings = OllamaEmbeddings(model="nomic-embed-text:latest", base_url=OLLAMA_URL)
client = QdrantClient(url="http://localhost:6333")
vector_store = QdrantVectorStore(
    client=client,
    collection_name="articulos-python",
    embedding=embeddings,
)

# ---------------------------------------------------------------------------
# 3. NODOS
# ---------------------------------------------------------------------------

def clasificar(estado: EstadoTienda) -> dict:
    prompt = f"""Classify the question. Reply ONLY with "products" or "other". No explanation.

Examples:
"do you have jeans?" -> products
"what is the weather?" -> other
"tienes camisetas?" -> products
"que tiempo hara?" -> other
"cuanto cuesta el pantalon?" -> products
"quien es el presidente?" -> other

Question: "{estado['pregunta']}"
Classification:"""

    resultado = llm.invoke(prompt)
    texto = resultado.content.strip().lower()
    categoria = "productos" if "products" in texto else "fuera_tema"
    print(f"  [clasificar] '{texto}' → {categoria}")
    return {"categoria": categoria}


def buscar(estado: EstadoTienda) -> dict:
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    docs = retriever.invoke(estado["pregunta"])
    textos = [doc.page_content for doc in docs]
    print(f"  [buscar] {len(textos)} artículos encontrados")
    return {"documentos": textos}


def responder(estado: EstadoTienda) -> dict:
    contexto = "\n".join(f"- {t}" for t in estado["documentos"])

    # Incluir las últimas 3 preguntas para dar contexto al LLM
    turnos_previos = ""
    for turno in estado["historial"][-3:]:
        turnos_previos += f"Cliente: {turno['pregunta']}\nTienda: {turno['respuesta']}\n"

    prompt = f"""Eres un asistente de tienda. Responde en español usando solo el catálogo.

Catálogo disponible:
{contexto}

{turnos_previos}
Cliente: {estado["pregunta"]}
Tienda:"""

    respuesta = llm.invoke(prompt).content.strip()
    # Devolver la nueva entrada al historial: operator.add la añade al final
    return {
        "respuesta": respuesta,
        "historial": [{"pregunta": estado["pregunta"], "respuesta": respuesta}],
    }


def rechazar(estado: EstadoTienda) -> dict:
    respuesta = "Solo puedo ayudarte con artículos del catálogo de la tienda."
    return {
        "respuesta": respuesta,
        "historial": [{"pregunta": estado["pregunta"], "respuesta": respuesta}],
    }

# ---------------------------------------------------------------------------
# 4. ROUTING
# ---------------------------------------------------------------------------

def routing(estado: EstadoTienda) -> Literal["buscar", "rechazar"]:
    return "buscar" if estado["categoria"] == "productos" else "rechazar"

# ---------------------------------------------------------------------------
# 5. GRAFO — igual que antes, pero con checkpointer
# ---------------------------------------------------------------------------

grafo = StateGraph(EstadoTienda)
grafo.add_node("clasificar", clasificar)
grafo.add_node("buscar",     buscar)
grafo.add_node("responder",  responder)
grafo.add_node("rechazar",   rechazar)
grafo.set_entry_point("clasificar")
grafo.add_conditional_edges("clasificar", routing)
grafo.add_edge("buscar",    "responder")
grafo.add_edge("responder", END)
grafo.add_edge("rechazar",  END)

# La única línea diferente al compilar:
memory = MemorySaver()
app = grafo.compile(checkpointer=memory)

# ---------------------------------------------------------------------------
# 6. CHAT LOOP
# ---------------------------------------------------------------------------

print("Asistente de tienda con memoria")
print("Escribe 'salir' para terminar, 'historial' para ver la conversación")
print("-" * 50)

# thread_id = identificador de la sesión.
# Podrías usar el ID del usuario, un UUID, etc.
# Cambiar thread_id = empezar conversación nueva sin memoria de la anterior.
config = {"configurable": {"thread_id": "sesion1"}}

while True:
    pregunta = input("\nTú: ").strip()
    if not pregunta:
        continue

    if pregunta.lower() in ("salir", "exit", "quit"):
        print("¡Hasta luego!")
        break

    if pregunta.lower() == "historial":
        # Leer el estado actual del checkpoint sin ejecutar el grafo
        estado_actual = app.get_state(config)
        h = estado_actual.values.get("historial", [])
        if not h:
            print("  (sin historial aún)")
        for i, turno in enumerate(h, 1):
            print(f"  [{i}] Tú: {turno['pregunta']}")
            print(f"       Tienda: {turno['respuesta']}")
        continue

    estado_final = app.invoke(
        {"pregunta": pregunta, "categoria": "", "documentos": [], "respuesta": ""},
        config=config,
    )

    print(f"\nTienda: {estado_final['respuesta']}")
    n = len(estado_final["historial"])
    print(f"  [turno {n} | thread: sesion1]")
