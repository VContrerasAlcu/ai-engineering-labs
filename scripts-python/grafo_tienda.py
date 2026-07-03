# grafo_tienda.py
#
# LangGraph avanzado — grafo propio con nodos y edges condicionales.
# A diferencia de create_react_agent (grafo prefabricado), aquí
# controlamos exactamente qué ocurre en cada paso.
#
# Flujo:
#   clasificar → [productos] → buscar → responder
#              → [fuera_tema] → rechazar
#
# Uso: python grafo_tienda.py "tu pregunta"

import sys
from typing import TypedDict, Literal
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_qdrant import QdrantVectorStore
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from qdrant_client import QdrantClient

# ---------------------------------------------------------------------------
# 1. ESTADO — el diccionario que viaja por todos los nodos
# ---------------------------------------------------------------------------

class EstadoTienda(TypedDict):
    pregunta:   str        # la pregunta original del usuario
    categoria:  str        # "productos" o "fuera_tema" (la decide el nodo clasificar)
    documentos: list[str]  # artículos encontrados en Qdrant (los rellena el nodo buscar)
    respuesta:  str        # texto final para el usuario

# ---------------------------------------------------------------------------
# 2. RECURSOS COMPARTIDOS
# ---------------------------------------------------------------------------

OLLAMA_URL = "http://vcontreras.es:11434"

llm = ChatOllama(model="llama3.2:3b", base_url=OLLAMA_URL, temperature=0)

embeddings = OllamaEmbeddings(model="nomic-embed-text:latest", base_url=OLLAMA_URL)
client = QdrantClient(url="http://localhost:6333")
vector_store = QdrantVectorStore(
    client=client,
    collection_name="articulos-python",
    embedding=embeddings
)

# ---------------------------------------------------------------------------
# 3. NODOS — funciones que reciben el estado y devuelven qué campos cambiar
# ---------------------------------------------------------------------------

def clasificar(estado: EstadoTienda) -> dict:
    """Decide si la pregunta es sobre productos de la tienda o no."""
    prompt = f"""Classify the question. Reply ONLY with "products" or "other". No explanation.

Examples:
"do you have jeans?" -> products
"what is the weather?" -> other
"tienes camisetas?" -> products
"que tiempo hara?" -> other
"cuanto cuesta el pantalon?" -> products
"quien es el presidente?" -> other

Question: "{estado["pregunta"]}"
Classification:"""

    resultado = llm.invoke(prompt)
    texto = resultado.content.strip().lower()
    categoria = "productos" if "products" in texto else "fuera_tema"

    print(f"[clasificar] respuesta del LLM: '{texto}' | categoria: {categoria}")
    return {"categoria": categoria}


def buscar(estado: EstadoTienda) -> dict:
    """Busca en Qdrant los artículos más similares a la pregunta."""
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    docs = retriever.invoke(estado["pregunta"])
    textos = [doc.page_content for doc in docs]

    print(f"[buscar] {len(textos)} articulos encontrados")
    return {"documentos": textos}


def responder(estado: EstadoTienda) -> dict:
    """Genera la respuesta final usando los documentos encontrados."""
    contexto = "\n".join(f"- {t}" for t in estado["documentos"])
    prompt = f"""Eres un asistente de tienda. Responde en español usando solo esta información:

{contexto}

Pregunta: {estado["pregunta"]}
Respuesta:"""

    resultado = llm.invoke(prompt)
    return {"respuesta": resultado.content.strip()}


def rechazar(estado: EstadoTienda) -> dict:
    """Responde que la pregunta está fuera del ámbito de la tienda."""
    return {"respuesta": "Solo puedo ayudarte con artículos del catálogo de la tienda."}

# ---------------------------------------------------------------------------
# 4. FUNCIÓN DE ROUTING — decide qué nodo sigue después de clasificar
# ---------------------------------------------------------------------------

def routing(estado: EstadoTienda) -> Literal["buscar", "rechazar"]:
    if estado["categoria"] == "productos":
        return "buscar"
    return "rechazar"

# ---------------------------------------------------------------------------
# 5. CONSTRUCCIÓN DEL GRAFO
# ---------------------------------------------------------------------------

grafo = StateGraph(EstadoTienda)

# Añadir nodos
grafo.add_node("clasificar", clasificar)
grafo.add_node("buscar",     buscar)
grafo.add_node("responder",  responder)
grafo.add_node("rechazar",   rechazar)

# Nodo de entrada
grafo.set_entry_point("clasificar")

# Edge condicional: según la categoría va a buscar o rechazar
grafo.add_conditional_edges("clasificar", routing)

# Edges fijos
grafo.add_edge("buscar",    "responder")
grafo.add_edge("responder", END)
grafo.add_edge("rechazar",  END)

# Compilar
app = grafo.compile()

# ---------------------------------------------------------------------------
# 6. EJECUCIÓN
# ---------------------------------------------------------------------------

if len(sys.argv) < 2:
    print('Uso: python grafo_tienda.py "tu pregunta"')
    sys.exit(1)

pregunta = sys.argv[1]
print(f'\nPregunta: "{pregunta}"')
print("-" * 50)

estado_final = app.invoke({"pregunta": pregunta, "categoria": "", "documentos": [], "respuesta": ""})

print("-" * 50)
print(f"\nRespuesta:\n{estado_final['respuesta']}")
