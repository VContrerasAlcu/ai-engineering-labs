import pg from 'pg'

const { Pool } = pg

const DB = new Pool({
  host: 'localhost',
  port: 5437,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
})

const OLLAMA_URL = 'http://vcontreras.es:11434'
const MODELO_AGENTE = 'llama3.2:3b'
const MODELO_EMBEDDING = 'nomic-embed-text:latest'
const MAX_ITERACIONES = 5

const SYSTEM_PROMPT = `Eres un asistente de una tienda de ropa. Puedes buscar artículos usando una herramienta de búsqueda semántica.

Usa EXACTAMENTE este formato en cada respuesta:

Thought: [razona qué necesitas hacer]
Action: buscar_articulos("[texto a buscar]")

O si ya tienes suficiente información para responder:

Thought: [razona la respuesta final]
Answer: [tu respuesta en español]

REGLAS:
- Solo puedes usar la acción buscar_articulos
- Escribe solo UN Thought y UN Action (o Answer) por respuesta
- No inventes artículos, usa solo los resultados de la búsqueda
- Responde siempre en español`

async function generarEmbedding(texto) {
  const res = await fetch(`${OLLAMA_URL}/api/embeddings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: MODELO_EMBEDDING, prompt: texto }),
  })
  const data = await res.json()
  return data.embedding
}

async function buscarArticulos(consulta) {
  const vector = await generarEmbedding(consulta)
  const res = await DB.query(
    `SELECT
       ae.id_articulo,
       ae.tipo,
       ae.texto,
       ROUND((1 - (ae.vector <=> $1::vector))::numeric, 4) AS similitud
     FROM articulos_embeddings ae
     ORDER BY ae.vector <=> $1::vector
     LIMIT 3`,
    [JSON.stringify(vector)]
  )

  if (res.rows.length === 0) return 'No se encontraron artículos.'

  return res.rows
    .map(r => `- Artículo ${r.id_articulo} (similitud ${r.similitud}): ${r.texto}`)
    .join('\n')
}

async function llamarLLM(mensajes) {
  const res = await fetch(`${OLLAMA_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: MODELO_AGENTE, messages: mensajes, stream: false }),
  })
  const data = await res.json()

  if (!data.message) {
    throw new Error(`Respuesta inesperada de Ollama: ${JSON.stringify(data)}`)
  }

  // Elimina bloques <think>...</think> por si el modelo los incluye igualmente
  return data.message.content.replace(/<think>[\s\S]*?<\/think>/g, '').trim()
}

async function ejecutarAgente(pregunta) {
  console.log(`\nPregunta: "${pregunta}"`)
  console.log('─'.repeat(50))

  const mensajes = [
    { role: 'system', content: SYSTEM_PROMPT },
    { role: 'user', content: pregunta },
  ]

  for (let i = 1; i <= MAX_ITERACIONES; i++) {
    console.log(`\n[Iteración ${i}]`)

    const respuesta = await llamarLLM(mensajes)
    console.log(respuesta)

    // ¿El modelo quiere llamar a la herramienta?
    const matchAction = respuesta.match(/Action:\s*buscar_articulos\("([^"]+)"\)/)
    if (matchAction) {
      const consulta = matchAction[1]
      console.log(`\n→ Buscando: "${consulta}"`)
      const resultados = await buscarArticulos(consulta)
      console.log(`Resultados:\n${resultados}`)

      mensajes.push({ role: 'assistant', content: respuesta })
      mensajes.push({ role: 'user', content: `Observation:\n${resultados}` })
      continue
    }

    // ¿El modelo tiene respuesta final?
    const matchAnswer = respuesta.match(/Answer:\s*([\s\S]+)/)
    if (matchAnswer) {
      console.log('\n' + '─'.repeat(50))
      console.log(`\nRespuesta final:\n${matchAnswer[1].trim()}`)
      break
    }

    // El modelo no siguió el formato — le recordamos
    console.log('\n[formato incorrecto, recordando instrucciones...]')
    mensajes.push({ role: 'assistant', content: respuesta })
    mensajes.push({ role: 'user', content: 'Recuerda: debes responder con Thought + Action o Thought + Answer.' })
  }

  await DB.end()
}

const pregunta = process.argv[2]
if (!pregunta) {
  console.error('Uso: node agente.js "tu pregunta"')
  process.exit(1)
}

ejecutarAgente(pregunta).catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
