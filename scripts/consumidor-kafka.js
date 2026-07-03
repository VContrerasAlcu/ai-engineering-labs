import pg from 'pg'
import { Kafka } from 'kafkajs'
import { OllamaEmbeddings } from '@langchain/ollama'
import { QdrantVectorStore } from '@langchain/qdrant'
import { Document } from '@langchain/core/documents'
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters'

const { Pool } = pg

const DB_CONFIG = {
  host: 'localhost',
  port: 5435,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
}

const QDRANT_URL = 'http://localhost:6333'
const QDRANT_CONFIG = { url: QDRANT_URL, collectionName: 'articulos' }

const pool = new Pool(DB_CONFIG)

const embeddings = new OllamaEmbeddings({
  model: 'nomic-embed-text:latest',
  baseUrl: 'http://vcontreras.es:11434'
})

const splitter = new RecursiveCharacterTextSplitter({ chunkSize: 300, chunkOverlap: 50 })

const kafka = new Kafka({ clientId: 'gevensoft-consumidor', brokers: ['localhost:9092', 'localhost:9093', 'localhost:9094'] })
// groupId identifica a este grupo de consumidores.
// Kafka recuerda el offset por groupId — si este proceso se reinicia, retoma donde lo dejó.
const consumer = kafka.consumer({ groupId: 'indexador-qdrant' })

async function reindexarArticulo(id) {
  const { rows } = await pool.query(
    'SELECT id, nombre, descripcion_corta, descripcion_larga, referencia FROM articulo WHERE id = $1',
    [id]
  )

  if (rows.length === 0) {
    console.log(`  Artículo ${id} no encontrado (¿eliminado?)`)
    return
  }

  const a = rows[0]
  const meta = { id_articulo: a.id, nombre: a.nombre }
  const documentos = []

  const identidad = [a.nombre, a.referencia].filter(Boolean).join(' - ')
  documentos.push(new Document({ pageContent: identidad, metadata: { ...meta, tipo: 'identidad' } }))

  if (a.descripcion_corta) {
    const chunks = await splitter.splitText(a.descripcion_corta)
    chunks.forEach((chunk, i) => {
      documentos.push(new Document({ pageContent: chunk, metadata: { ...meta, tipo: `desc_corta_${i + 1}` } }))
    })
  }

  if (a.descripcion_larga) {
    const chunks = await splitter.splitText(a.descripcion_larga)
    chunks.forEach((chunk, i) => {
      documentos.push(new Document({ pageContent: chunk, metadata: { ...meta, tipo: `desc_larga_${i + 1}` } }))
    })
  }

  await fetch(`${QDRANT_URL}/collections/articulos/points/delete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      filter: { must: [{ key: 'metadata.id_articulo', match: { value: a.id } }] }
    })
  })

  const vectorStore = new QdrantVectorStore(embeddings, QDRANT_CONFIG)
  await vectorStore.addDocuments(documentos)

  console.log(`  ✓ ${documentos.length} chunks re-indexados para "${a.nombre}"`)
}

async function main() {
  await consumer.connect()
  await consumer.subscribe({ topic: 'articulos-cambios', fromBeginning: false })

  console.log('Consumidor Kafka activo — esperando mensajes (Ctrl+C para detener)\n')

  await consumer.run({
    eachMessage: async ({ message }) => {
      const id = parseInt(message.value.toString())
      console.log(`[${new Date().toLocaleTimeString()}] Mensaje recibido → artículo id=${id}`)
      try {
        await reindexarArticulo(id)
      } catch (err) {
        console.error(`  Error re-indexando artículo ${id}:`, err.message)
      }
    }
  })
}

main().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
