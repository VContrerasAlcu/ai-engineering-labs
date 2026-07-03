// ─────────────────────────────────────────────────────────────────────────────
// PASO 7 — agente-langchain.js
//
// Hace lo mismo que agente.js, pero usando las abstracciones de LangChain.
//
// Comparativa con agente.js:
//   generarEmbedding() + fetch SQL  →  PGVectorStore + retriever
//   llamarLLM() con fetch()         →  ChatOllama
//   for (iteraciones)               →  AgentExecutor
//   regex para parsear el texto     →  createToolCallingAgent (tool calling nativo)
//
// Por qué createToolCallingAgent en vez de createReactAgent:
//   createReactAgent es texto puro — el modelo tiene que escribir exactamente
//   "Action: buscar_articulos\nAction Input: ..." y esperar. Los modelos pequeños
//   como llama3.2:3b tienden a inventarse la respuesta completa de golpe en lugar
//   de esperar al resultado real de la herramienta.
//   createToolCallingAgent usa la API de tool calling nativa del modelo: en lugar
//   de texto, el modelo devuelve una llamada JSON estructurada. Es más fiable
//   porque no depende de que el modelo siga un formato de texto exacto.
//
// Uso: node agente-langchain.js "¿qué camisetas tenéis?"
// ─────────────────────────────────────────────────────────────────────────────

import { ChatOllama, OllamaEmbeddings } from '@langchain/ollama'
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector'
import { createRetrieverTool } from 'langchain/tools/retriever'
import { createToolCallingAgent, AgentExecutor } from 'langchain/agents'
import { ChatPromptTemplate, MessagesPlaceholder } from '@langchain/core/prompts'

// Misma BD 5437 donde indexar-langchain.js creó la tabla langchain_embeddings
const PGVECTOR_CONFIG = {
  postgresConnectionOptions: {
    host: 'localhost',
    port: 5437,
    database: 'gevensoft_gestion',
    user: 'gevensoft',
    password: process.env.DB_PASSWORD
  },
  tableName: 'langchain_embeddings'
}

// ── Prompt de tool calling ────────────────────────────────────────────────────
// Con createToolCallingAgent el prompt es mucho más simple que con createReactAgent.
// Ya no necesitamos explicarle al modelo el formato Thought/Action/Final Answer,
// porque eso lo gestiona la API de tool calling del propio modelo.
//
// El prompt solo necesita tres partes:
//   ['system', ...]        → instrucciones generales (idioma, rol, etc.)
//   ['human', '{input}']   → la pregunta del usuario
//   MessagesPlaceholder    → historial de llamadas a herramientas del turno actual
//                            (LangChain lo rellena automáticamente con los resultados
//                            de cada herramienta que se va ejecutando)
//
// La diferencia clave con createReactAgent:
//   ReAct       → modelo devuelve texto: "Action: buscar_articulos\nAction Input: camiseta"
//   Tool calling → modelo devuelve JSON: { name: "buscar_articulos", args: { query: "camiseta" } }
//   El JSON es estructurado y no depende de que el modelo escriba texto exacto → más fiable
const PROMPT = ChatPromptTemplate.fromMessages([
  ['system', 'Eres un asistente de una tienda. Responde siempre en español. Usa las herramientas disponibles para buscar artículos del catálogo antes de responder.'],
  ['human', '{input}'],
  new MessagesPlaceholder('agent_scratchpad')
])

async function ejecutarAgente(pregunta) {
  console.log(`\nPregunta: "${pregunta}"`)
  console.log('─'.repeat(50))

  // ── OllamaEmbeddings ─────────────────────────────────────────────────────
  // Necesitamos el modelo de embeddings también aquí, no solo al indexar.
  // Cuando el usuario hace una pregunta, hay que convertirla al mismo espacio
  // vectorial que los artículos para poder comparar. Mismo modelo = mismo espacio.
  const embeddings = new OllamaEmbeddings({
    model: 'nomic-embed-text:latest',
    baseUrl: 'http://vcontreras.es:11434'
  })

  // ── PGVectorStore.initialize() ────────────────────────────────────────────
  // A diferencia de fromDocuments(), initialize() NO inserta datos.
  // Solo se conecta a la tabla existente (la que creó indexar-langchain.js).
  // Es como abrir una conexión de lectura a la BD de vectores.
  const vectorStore = await PGVectorStore.initialize(embeddings, PGVECTOR_CONFIG)

  // ── Retriever ─────────────────────────────────────────────────────────────
  // Un retriever es un objeto que, dado un texto, devuelve documentos similares.
  // asRetriever(3) significa "cuando busques, devuelve los 3 más similares".
  //
  // Por dentro hace exactamente lo que hacía buscarArticulos() en agente.js:
  //   1. Convierte el texto a vector (con OllamaEmbeddings)
  //   2. Ejecuta SELECT ... ORDER BY embedding <=> $1 LIMIT 3
  //   3. Devuelve los Documents encontrados
  //
  // Pero tú no escribes nada de eso, LangChain lo hace solo.
  const retriever = vectorStore.asRetriever(3)

  // ── Herramienta ───────────────────────────────────────────────────────────
  // createRetrieverTool envuelve el retriever en una "herramienta" que el agente
  // puede invocar. El LLM decide cuándo usarla basándose en la description.
  //
  // name: el texto que el modelo escribe en "Action: buscar_articulos"
  // description: el modelo la lee para saber cuándo tiene sentido usarla.
  //   Una descripción clara y específica mejora mucho las respuestas.
  const herramienta = createRetrieverTool(retriever, {
    name: 'buscar_articulos',
    description: 'Busca artículos del catálogo por similitud semántica. Úsala cuando el usuario pregunte por productos o artículos.'
  })

  // ── ChatOllama ────────────────────────────────────────────────────────────
  // Equivalente LangChain de nuestra función llamarLLM() con fetch().
  // temperature: 0 → respuestas deterministas (sin aleatoriedad).
  //   Con temperatura más alta el modelo sería más creativo pero menos fiable
  //   para seguir el formato Thought/Action que necesitamos.
  const llm = new ChatOllama({
    model: 'llama3.2:3b',
    baseUrl: 'http://vcontreras.es:11434',
    temperature: 0
  })

  // ── createToolCallingAgent ────────────────────────────────────────────────
  // Ensambla las tres piezas: prompt + llm + herramientas.
  // Por dentro llama a llm.bindTools([herramienta]), que le dice al modelo
  // qué herramientas tiene disponibles en formato JSON schema.
  // Cuando el modelo quiere usar una herramienta, devuelve un tool_call
  // estructurado en vez de texto libre → el parser nunca falla por formato.
  const agente = await createToolCallingAgent({
    llm,
    tools: [herramienta],
    prompt: PROMPT
  })

  // ── AgentExecutor ─────────────────────────────────────────────────────────
  // Gestiona el bucle de iteraciones. Es el equivalente del:
  //   for (let i = 1; i <= MAX_ITERACIONES; i++) { ... }
  // de agente.js, pero LangChain controla el flujo automáticamente.
  //
  // verbose: true → imprime en consola cada Thought/Action/Observation
  //   que ocurre internamente. Muy útil para aprender y depurar.
  // maxIterations: 5 → evita bucles infinitos si el modelo se pierde
  const ejecutor = new AgentExecutor({
    agent: agente,
    tools: [herramienta],
    verbose: true,
    maxIterations: 5
  })

  // ── invoke() ──────────────────────────────────────────────────────────────
  // Lanza el bucle. LangChain:
  //   1. Rellena el prompt con {input} = pregunta
  //   2. Llama al LLM → el modelo devuelve un tool_call JSON
  //   3. Ejecuta la herramienta → obtiene los documentos reales de la BD
  //   4. Vuelve al punto 2 con {agent_scratchpad} = resultado real de la herramienta
  //   5. Cuando el modelo devuelve texto sin tool_call → es la respuesta final
  //
  // resultado.output contiene la respuesta final del modelo
  const resultado = await ejecutor.invoke({ input: pregunta })

  console.log('\n' + '─'.repeat(50))
  console.log(`\nRespuesta final:\n${resultado.output}`)

  // Cierra la conexión al pool de BD 5437
  await vectorStore.end()
}

const pregunta = process.argv[2]
if (!pregunta) {
  console.error('Uso: node agente-langchain.js "tu pregunta"')
  process.exit(1)
}

ejecutarAgente(pregunta).catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
