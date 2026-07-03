# agente_qdrant.py
#
# Equivalente Python de scripts/agente-qdrant.js
#
# Diferencia importante respecto a JS:
#   En Python LangChain v1 eliminaron AgentExecutor + createToolCallingAgent.
#   El reemplazo oficial es LangGraph, que ya viene incluido con langchain.
#   create_react_agent de LangGraph es el equivalente directo de AgentExecutor.
#
# Uso: python agente_qdrant.py "tu pregunta"

import sys
from langchain_ollama import OllamaEmbeddings, ChatOllama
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

    # -- Diferencia JS vs Python (QdrantVectorStore) --
    # JS:  new QdrantVectorStore(embeddings, { url, collectionName })
    # Py:  hay que crear el QdrantClient explicitamente y pasarlo al constructor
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

    llm = ChatOllama(
        model="llama3.2:3b",
        base_url="http://vcontreras.es:11434",
        temperature=0
    )

    # -- Diferencia JS vs Python --
    # JS:  createToolCallingAgent + AgentExecutor  (de @langchain/classic)
    # Py:  create_react_agent de LangGraph — es el patron moderno en Python
    #      internamente hace lo mismo: bucle LLM → tool → LLM → respuesta
    system_prompt = "Eres un asistente de una tienda. Responde siempre en espanol. Usa las herramientas disponibles para buscar articulos del catalogo antes de responder."
    agente = create_agent(llm, [herramienta], system_prompt=system_prompt)

    # -- Diferencia JS vs Python --
    # JS:  ejecutor.invoke({ input: pregunta })
    # Py:  agente.invoke({ "messages": [HumanMessage(content=pregunta)] })
    #      equivalente a usar la tupla ("human", pregunta)
    resultado = agente.invoke({"messages": [HumanMessage(content=pregunta)]})

    respuesta = resultado["messages"][-1].content
    print("\n" + "-" * 50)
    print(f"\nRespuesta final:\n{respuesta}")

if len(sys.argv) < 2:
    print('Uso: python agente_qdrant.py "tu pregunta"')
    sys.exit(1)

ejecutar_agente(sys.argv[1])
