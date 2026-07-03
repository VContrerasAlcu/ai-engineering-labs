// ─────────────────────────────────────────────────────────────────────────────
// watcher.js
//
// Escucha cambios en la tabla articulo (vía LISTEN/NOTIFY de Postgres) y
// re-indexa automáticamente el artículo modificado en Qdrant.
//
// Flujo:
//   INSERT/UPDATE en articulo
//     → trigger llama a pg_notify('articulo_cambio', id)
//     → este script recibe la notificación
//     → borra los vectores antiguos de ese artículo en Qdrant
//     → genera nuevos embeddings e inserta
//
// Requisitos previos:
//   1. Aplicar el trigger:  psql ... -f trigger-watcher.sql
//   2. Qdrant corriendo:    docker start gevensoft-qdrant
//   3. Colección indexada:  node indexar-qdrant.js  (al menos una vez)
//
// Uso: node watcher.js
// ─────────────────────────────────────────────────────────────────────────────

import pg from 'pg'
import { OllamaEmbeddings } from '@langchain/ollama'
import { QdrantVectorStore } from '@langchain/qdrant'
import { Document } from '@langchain/core/documents'
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters'

const { Client, Pool } = pg

const DB_CONFIG = {
  host: 'localhost',
  port: 5435,
  database: 'gevensoft_gestion',
  user: 'gevensoft',
  password: process.env.DB_PASSWORD
}

const QDRANT_URL = 'http://localhost:6333'
const QDRANT_CONFIG = { url: QDRANT_URL, collectionName: 'articulos' }

// Estas instancias se crean una vez y se reutilizan para todas las notificaciones
const embeddings = new OllamaEmbeddings({
  model: 'nomic-embed-text:latest',
  baseUrl: 'http://vcontreras.es:11434'
})

const splitter = new RecursiveCharacterTextSplitter({
  chunkSize: 300,
  chunkOverlap: 50
})

// Pool separado para las consultas de re-indexación.
// El Client principal no puede hacer consultas normales mientras está en modo LISTEN.
const pool = new Pool(DB_CONFIG)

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

  // ── Borrar vectores antiguos de este artículo ──────────────────────────────
  // Qdrant permite filtrar por cualquier campo del payload.
  // LangChain guarda la metadata bajo la clave "metadata", por eso el filtro
  // es "metadata.id_articulo" y no solo "id_articulo".
  await fetch(`${QDRANT_URL}/collections/articulos/points/delete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      filter: {
        must: [{ key: 'metadata.id_articulo', match: { value: a.id } }]
      }
    })
  })

  // ── Insertar los nuevos vectores ───────────────────────────────────────────
  // Usamos new QdrantVectorStore() + addDocuments() en lugar de fromDocuments()
  // porque la colección ya existe — no necesitamos crearla de nuevo.
  const vectorStore = new QdrantVectorStore(embeddings, QDRANT_CONFIG)
  await vectorStore.addDocuments(documentos)

  console.log(`  ✓ ${documentos.length} chunks re-indexados para "${a.nombre}"`)
}

async function iniciarWatcher() {
  // Client independiente dedicado solo a LISTEN.
  // Un cliente en modo LISTEN no debe usarse para otras consultas.
  const listener = new Client(DB_CONFIG)
  await listener.connect()
  await listener.query('LISTEN articulo_cambio')

  console.log('Watcher activo — escuchando cambios en artículos (Ctrl+C para detener)\n')

  listener.on('notification', async (msg) => {
    const id = parseInt(msg.payload)
    console.log(`[${new Date().toLocaleTimeString()}] Cambio detectado → artículo id=${id}`)
    try {
      await reindexarArticulo(id)
    } catch (err) {
      console.error(`  Error re-indexando artículo ${id}:`, err.message)
    }
  })

  listener.on('error', (err) => {
    console.error('Error en la conexión LISTEN:', err.message)
    process.exit(1)
  })
}

iniciarWatcher().catch(err => {
  console.error('Error al arrancar el watcher:', err.message)
  process.exit(1)
})
