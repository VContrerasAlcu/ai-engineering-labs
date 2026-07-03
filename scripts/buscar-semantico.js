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
const MODELO_EMBEDDING = 'nomic-embed-text:latest'

async function generarEmbedding(texto) {
  const res = await fetch(`${OLLAMA_URL}/api/embeddings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: MODELO_EMBEDDING, prompt: texto }),
  })
  const data = await res.json()
  return data.embedding
}

async function buscar(consulta, limite = 5) {
  console.log(`\nBuscando: "${consulta}"`)
  console.log('Generando embedding de la consulta...')

  const vector = await generarEmbedding(consulta)
  const vectorStr = JSON.stringify(vector)

  // <=> es distancia coseno: 0 = idéntico, 2 = opuesto
  // 1 - (vector <=> $1) convierte a similitud: 1 = idéntico, -1 = opuesto
  const res = await DB.query(
    `SELECT
       ae.id_articulo,
       ae.tipo,
       ae.texto,
       ROUND((1 - (ae.vector <=> $1::vector))::numeric, 4) AS similitud
     FROM articulos_embeddings ae
     ORDER BY ae.vector <=> $1::vector
     LIMIT $2`,
    [vectorStr, limite]
  )

  console.log(`\nTop ${res.rows.length} resultados:\n`)
  for (const row of res.rows) {
    const barra = '█'.repeat(Math.round(row.similitud * 20))
    console.log(`  ${String(row.similitud).padStart(6)} ${barra}  [${row.id_articulo}] ${row.tipo}: "${row.texto}"`)
  }

  await DB.end()
}

// Lee la consulta desde argumentos: node buscar-semantico.js "mi consulta"
const consulta = process.argv[2]

if (!consulta) {
  console.error('Uso: node buscar-semantico.js "texto a buscar"')
  process.exit(1)
}

buscar(consulta).catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
