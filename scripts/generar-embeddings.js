import pg from 'pg'
import fs from 'fs'

const { Pool } = pg

// --- Configuración ---
const DB = new Pool({
  host: 'localhost',
  port: 5435,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
})

const OLLAMA_URL = 'http://vcontreras.es:11434'
const ARCHIVO_SALIDA = './embeddings-articulos.json'

// Genera el embedding de un texto usando nomic-embed-text
async function generarEmbedding(texto) {
  const res = await fetch(`${OLLAMA_URL}/api/embeddings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: 'nomic-embed-text', prompt: texto })
  })
  const { embedding } = await res.json()
  return embedding
}

// Divide un texto largo en chunks con solapamiento
function chunksDeTexto(texto, tamano = 300, solapamiento = 50) {
  const chunks = []
  let i = 0
  while (i < texto.length) {
    chunks.push(texto.slice(i, i + tamano))
    i += tamano - solapamiento
  }
  return chunks
}

async function main() {
  console.log('Leyendo artículos de la base de datos...')
  const { rows: articulos } = await DB.query(`
    SELECT id, nombre, descripcion_corta, descripcion_larga, referencia
    FROM articulo
    WHERE nombre IS NOT NULL
    ORDER BY id
  `)

  console.log(`   ${articulos.length} artículos encontrados\n`)

  const resultados = []
  let total = 0

  for (const art of articulos) {
    console.log(`Procesando: [${art.id}] ${art.nombre}`)

    // Chunk 1: nombre + referencia (identidad del artículo)
    const textoIdentidad = [art.nombre, art.referencia].filter(Boolean).join(' - ')
    const embIdentidad = await generarEmbedding(textoIdentidad)
    resultados.push({
      id_articulo: art.id,
      tipo: 'identidad',
      texto: textoIdentidad,
      vector: embIdentidad
    })
    total++

    // Chunk 2: descripcion_corta (si existe)
    if (art.descripcion_corta) {
      const embCorta = await generarEmbedding(art.descripcion_corta)
      resultados.push({
        id_articulo: art.id,
        tipo: 'descripcion_corta',
        texto: art.descripcion_corta,
        vector: embCorta
      })
      total++
    }

    // Chunk 3+: descripcion_larga dividida en chunks (si existe)
    if (art.descripcion_larga) {
      const chunks = chunksDeTexto(art.descripcion_larga)
      for (let i = 0; i < chunks.length; i++) {
        const emb = await generarEmbedding(chunks[i])
        resultados.push({
          id_articulo: art.id,
          tipo: `descripcion_larga_${i + 1}`,
          texto: chunks[i],
          vector: emb
        })
        total++
      }
    }
  }

  fs.writeFileSync(ARCHIVO_SALIDA, JSON.stringify(resultados, null, 2))
  console.log(`\n✓ ${total} embeddings generados`)
  console.log(`✓ Guardados en: ${ARCHIVO_SALIDA}`)

  await DB.end()
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
