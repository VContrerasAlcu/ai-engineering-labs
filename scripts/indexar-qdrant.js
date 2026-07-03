// ─────────────────────────────────────────────────────────────────────────────
// PASO 8 — indexar-qdrant.js
//
// Mismo flujo que indexar-langchain.js, pero guardando los vectores en Qdrant
// en lugar de Postgres/pgvector.
//
// Diferencias respecto a indexar-langchain.js:
//   - PGVectorStore  →  QdrantVectorStore
//   - PGVECTOR_CONFIG (conexión Postgres) →  QDRANT_CONFIG (URL + nombre de colección)
//   - No necesita contenedor pgvector — Qdrant gestiona sus propios datos
//
// En Qdrant los datos se organizan en "colecciones" (equivale a una tabla en SQL).
// Cada colección almacena puntos; cada punto tiene: id, vector y payload (metadata).
//
// Uso: node indexar-qdrant.js
// ─────────────────────────────────────────────────────────────────────────────

import pg from 'pg'
import { OllamaEmbeddings } from '@langchain/ollama'
import { QdrantVectorStore } from '@langchain/qdrant'
import { Document } from '@langchain/core/documents'
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters'

const { Pool } = pg

// BD de solo lectura — de aquí sacamos los artículos
// NUNCA escribimos en esta BD
const DB_FUENTE = new Pool({
  host: 'localhost',
  port: 5435,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
})

// Configuración de Qdrant
// url: donde escucha Qdrant (puerto 6333 = API REST)
// collectionName: nombre de la colección donde se guardarán los vectores
//   (se crea automáticamente si no existe, igual que CREATE TABLE IF NOT EXISTS)
const QDRANT_CONFIG = {
  url: 'http://localhost:6333',
  collectionName: 'articulos'
}

async function indexar() {
  console.log('Leyendo artículos de BD fuente (puerto 5435)...')

  const { rows } = await DB_FUENTE.query(`
    SELECT id, nombre, descripcion_corta, descripcion_larga, referencia
    FROM articulo
    WHERE nombre IS NOT NULL
    ORDER BY id
  `)

  console.log(`${rows.length} artículos encontrados`)
  await DB_FUENTE.end()

  const splitter = new RecursiveCharacterTextSplitter({
    chunkSize: 300,
    chunkOverlap: 50
  })

  const documentos = []

  for (const a of rows) {
    const meta = { id_articulo: a.id, nombre: a.nombre }

    const identidad = [a.nombre, a.referencia].filter(Boolean).join(' - ')
    documentos.push(new Document({
      pageContent: identidad,
      metadata: { ...meta, tipo: 'identidad' }
    }))

    if (a.descripcion_corta) {
      const chunks = await splitter.splitText(a.descripcion_corta)
      chunks.forEach((chunk, i) => {
        documentos.push(new Document({
          pageContent: chunk,
          metadata: { ...meta, tipo: `desc_corta_${i + 1}` }
        }))
      })
    }

    if (a.descripcion_larga) {
      const chunks = await splitter.splitText(a.descripcion_larga)
      chunks.forEach((chunk, i) => {
        documentos.push(new Document({
          pageContent: chunk,
          metadata: { ...meta, tipo: `desc_larga_${i + 1}` }
        }))
      })
    }
  }

  console.log(`${documentos.length} documentos preparados`)

  const embeddings = new OllamaEmbeddings({
    model: 'nomic-embed-text:latest',
    baseUrl: 'http://vcontreras.es:11434'
  })

  console.log('\nGenerando embeddings e indexando en Qdrant...')
  console.log('(puede tardar 1-2 minutos)\n')

  // ── QdrantVectorStore.fromDocuments() ──────────────────────────────────────
  // Igual que PGVectorStore.fromDocuments() pero apuntando a Qdrant.
  // Por dentro hace:
  //   1. Crea la colección "articulos" si no existe (con vectorSize=768)
  //   2. Para cada Document: llama a Ollama → obtiene el vector
  //   3. Upsert de los puntos en Qdrant (id + vector + payload con texto y metadata)
  //
  // El cambio respecto a pgvector es solo esta línea y la config de arriba.
  // El resto del script es idéntico — eso es exactamente la ventaja de LangChain.
  await QdrantVectorStore.fromDocuments(documentos, embeddings, QDRANT_CONFIG)

  console.log(`\n✓ ${documentos.length} chunks indexados`)
  console.log('✓ Colección: articulos (Qdrant local puerto 6333)')
  console.log('\nSiguiente paso: node agente-qdrant.js "tu pregunta"')
}

indexar().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
