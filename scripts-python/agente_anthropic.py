import sys
import os
from langchain_anthropic import ChatAnthropic
from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_core.tools.retriever import create_retriever_tool
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent
from qdrant_client import QdrantClient

QDRANT_CONFIG = dict(
    url="http://localhost:6333",
    collection_name="articulos-python"
)

def ejecutar_agente(pregunta):
    print(f"\nPregunta: \"{pregunta}\"")
    print("-" * 50)

    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url="http://vcontreras.es:11434"
    )

    client = QdrantClient(url=QDRANT_CONFIG["url"])
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=QDRANT_CONFIG["collection_name"],
        embedding=embeddings
    )
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})

    herramienta = create_retriever_tool(
        retriever,
        name="buscar_articulos",
        description="Busca articulos del catalogo por similitud semantica. Usala cuando el usuario pregunte por productos o articulos."
    )

    # DIFERENCIA PRINCIPAL: ChatAnthropic en lugar de ChatOllama
    # - model: nombre del modelo de Anthropic (haiku = más barato, sonnet = más capaz)
    # - api_key: se lee de la variable de entorno ANTHROPIC_API_KEY
    # - NO necesita base_url porque siempre apunta a la API de Anthropic
    llm = ChatAnthropic(
        model="claude-haiku-4-5-20251001",
        api_key=os.environ.get("ANTHROPIC_API_KEY"),
        temperature=0
    )

    system_prompt = "Eres un asistente de una tienda. Responde siempre en espanol. Usa las herramientas disponibles para buscar articulos del catalogo antes de responder."
    agente = create_agent(llm, [herramienta], system_prompt=system_prompt)

    resultado = agente.invoke({"messages": [HumanMessage(content=pregunta)]})

    respuesta = resultado["messages"][-1].content
    print("\n" + "-" * 50)
    print(f"\nRespuesta final:\n{respuesta}")

if len(sys.argv) < 2:
    print('Uso: python agente_anthropic.py "tu pregunta"')
    sys.exit(1)

ejecutar_agente(sys.argv[1])
