from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_qdrant import QdrantVectorStore
from langchain_core.tools.retriever import create_retriever_tool
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent
from qdrant_client import QdrantClient
from ragas import evaluate, EvaluationDataset, SingleTurnSample
from ragas.metrics import Faithfulness, AnswerRelevancy, ContextPrecision
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
import math

# Dataset de prueba: pregunta + respuesta esperada (referencia)
# En un proyecto real tendrías 20-50 preguntas escritas por un experto del dominio
DATASET = [
    {
        "pregunta": "¿Qué artículos tenéis disponibles?",
        "referencia": "El catálogo incluye varios artículos con nombre, referencia y descripción."
    },
    {
        "pregunta": "¿Tenéis algún producto de limpieza?",
        "referencia": "Depende de los artículos indexados en el catálogo."
    },
    {
        "pregunta": "¿Cuánto cuesta el aceite?",
        "referencia": "El precio del aceite depende del artículo concreto del catálogo."
    },
]

def ejecutar_rag(pregunta, retriever, agente):
    resultado = agente.invoke({"messages": [HumanMessage(content=pregunta)]})
    respuesta = resultado["messages"][-1].content
    docs = retriever.invoke(pregunta)
    contextos = [doc.page_content for doc in docs]
    return respuesta, contextos

def formatear_score(valor):
    if isinstance(valor, list):
        validos = [x for x in valor if isinstance(x, float) and not math.isnan(x)]
        return f"{sum(validos)/len(validos):.2f}" if validos else "N/A (timeout)"
    if isinstance(valor, float) and math.isnan(valor):
        return "N/A (timeout)"
    return f"{valor:.2f}"

def main():
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url="http://vcontreras.es:11434"
    )

    client = QdrantClient(url="http://localhost:6333")
    vector_store = QdrantVectorStore(
        client=client,
        collection_name="articulos-python",
        embedding=embeddings
    )
    retriever = vector_store.as_retriever(search_kwargs={"k": 3})

    # timeout=300 para dar tiempo suficiente a Ollama (es más lento que una API de pago)
    llm = ChatOllama(
        model="llama3.2:3b",
        base_url="http://vcontreras.es:11434",
        temperature=0,
        timeout=300
    )

    herramienta = create_retriever_tool(
        retriever,
        name="buscar_articulos",
        description="Busca articulos del catalogo por similitud semantica."
    )
    system_prompt = "Eres un asistente de una tienda. Responde siempre en español. Usa las herramientas disponibles para buscar articulos del catalogo antes de responder."
    agente = create_agent(llm, [herramienta], system_prompt=system_prompt)

    print("Ejecutando RAG sobre las preguntas de prueba...\n")
    muestras = []
    for item in DATASET:
        print(f"  → {item['pregunta']}")
        respuesta, contextos = ejecutar_rag(item["pregunta"], retriever, agente)
        muestras.append(SingleTurnSample(
            user_input=item["pregunta"],
            response=respuesta,
            retrieved_contexts=contextos,
            reference=item["referencia"]
        ))

    llm_evaluador = LangchainLLMWrapper(llm)
    embeddings_evaluador = LangchainEmbeddingsWrapper(embeddings)

    dataset = EvaluationDataset(samples=muestras)

    print("\nEvaluando con RAGAS (puede tardar varios minutos con Ollama)...\n")
    resultado = evaluate(
        dataset=dataset,
        metrics=[Faithfulness(), AnswerRelevancy(), ContextPrecision()],
        llm=llm_evaluador,
        embeddings=embeddings_evaluador,
        raise_exceptions=False
    )

    print("\n=== Resultados ===")
    print(f"Fidelidad (faithfulness):   {formatear_score(resultado['faithfulness'])}")
    print(f"Relevancia respuesta:       {formatear_score(resultado['answer_relevancy'])}")
    print(f"Precisión contexto:         {formatear_score(resultado['context_precision'])}")

main()
