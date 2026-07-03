// ─────────────────────────────────────────────────────────────────────────────
// PASO 8 — agente-qdrant.js
//
// Mismo agente que agente-langchain.js, pero leyendo los vectores de Qdrant
// en lugar de Postgres/pgvector.
//
// Diferencias respecto a agente-langchain.js:
//   - PGVectorStore.initialize()  →  QdrantVectorStore conectando directamente
//   - PGVECTOR_CONFIG             →  QDRANT_CONFIG
//   - No necesita pool de Postgres ni vectorStore.end()
//
// El resto es idéntico: mismas herramientas, mismo prompt, mismo AgentExecutor.
//
// Uso: node agente-qdrant.js "¿qué camisetas tenéis?"
// ─────────────────────────────────────────────────────────────────────────────

import { ChatOllama, OllamaEmbeddings } from '@langchain/ollama'
import { QdrantVectorStore } from '@langchain/qdrant'
import { createRetrieverTool } from '@langchain/classic/tools/retriever'
import { createToolCallingAgent, AgentExecutor } from '@langchain/classic/agents'
import { ChatPromptTemplate, MessagesPlaceholder } from '@langchain/core/prompts'

const QDRANT_CONFIG = {
  url: 'http://localhost:6333',
  collectionName: 'articulos'
}

const PROMPT = ChatPromptTemplate.fromMessages([
  ['system', 'Eres un asistente de una tienda. Responde siempre en español. Usa las herramientas disponibles para buscar artículos del catálogo antes de responder.'],
  ['human', '{input}'],
  new MessagesPlaceholder('agent_scratchpad')
])

async function ejecutarAgente(pregunta) {
  console.log(`\nPregunta: "${pregunta}"`)
  console.log('─'.repeat(50))

  const embeddings = new OllamaEmbeddings({
    model: 'nomic-embed-text:latest',
    baseUrl: 'http://vcontreras.es:11434'
  })

  // ── QdrantVectorStore ──────────────────────────────────────────────────────
  // En Qdrant no existe .initialize() como en pgvector.
  // Simplemente construimos la instancia con new — la conexión es stateless
  // (cada consulta hace su propia petición HTTP a la API REST de Qdrant).
  // No hay pool que abrir ni cerrar.
  const vectorStore = new QdrantVectorStore(embeddings, QDRANT_CONFIG)

  const retriever = vectorStore.asRetriever(3)

  const herramienta = createRetrieverTool(retriever, {
    name: 'buscar_articulos',
    description: 'Busca artículos del catálogo por similitud semántica. Úsala cuando el usuario pregunte por productos o artículos.'
  })

  const llm = new ChatOllama({
    model: 'llama3.2:3b',
    baseUrl: 'http://vcontreras.es:11434',
    temperature: 0
  })

  const agente = await createToolCallingAgent({
    llm,
    tools: [herramienta],
    prompt: PROMPT
  })

  const ejecutor = new AgentExecutor({
    agent: agente,
    tools: [herramienta],
    verbose: true,
    maxIterations: 5
  })

  const resultado = await ejecutor.invoke({ input: pregunta })

  console.log('\n' + '─'.repeat(50))
  console.log(`\nRespuesta final:\n${resultado.output}`)
}

const pregunta = process.argv[2]
if (!pregunta) {
  console.error('Uso: node agente-qdrant.js "tu pregunta"')
  process.exit(1)
}

ejecutarAgente(pregunta).catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
