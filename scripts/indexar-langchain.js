// ─────────────────────────────────────────────────────────────────────────────
// PASO 7 — indexar-langchain.js
//
// Hace lo mismo que generar-embeddings.js + insertar-embeddings.js juntos,
// pero usando las abstracciones de LangChain en lugar de código manual.
//
// Flujo:
//   1. Lee artículos de BD 5435 (la original, solo lectura)
//   2. Divide los textos en chunks (Document de LangChain)
//   3. Genera embeddings con Ollama (nomic-embed-text)
//   4. Inserta todo en la tabla langchain_embeddings de BD 5437
// ─────────────────────────────────────────────────────────────────────────────

import pg from 'pg'
import { OllamaEmbeddings } from '@langchain/ollama'
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector'
import { Document } from '@langchain/core/documents'
import { RecursiveCharacterTextSplitter } from 'langchain/text_splitter'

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

// Configuración de LangChain para conectarse a la BD de vectores (5437)
// LangChain crea automáticamente la tabla con estas columnas:
//   id        → uuid único por chunk
//   document  → el texto del chunk (pageContent)
//   cmetadata → datos extra en JSON (metadata)
//   embedding → el vector de 768 dimensiones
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

async function indexar() {
  console.log('Leyendo artículos de BD fuente (puerto 5435)...')

  // Misma consulta que en generar-embeddings.js
  const { rows } = await DB_FUENTE.query(`
    SELECT id, nombre, descripcion_corta, descripcion_larga, referencia
    FROM articulo
    WHERE nombre IS NOT NULL
    ORDER BY id
  `)

  console.log(`${rows.length} artículos encontrados`)

  // Cerramos la conexión a 5435 en cuanto terminamos de leer
  // Ya no la necesitamos para nada más
  await DB_FUENTE.end()

  // ── RecursiveCharacterTextSplitter ─────────────────────────────────────────
  // Equivalente LangChain de nuestra función manual chunksDeTexto()
  //
  // La diferencia clave: esta versión intenta cortar por párrafos (\n\n),
  // luego por frases (\n), luego por espacios, y solo como último recurso
  // corta por caracteres. Así no parte palabras por la mitad.
  //
  // chunkSize: tamaño máximo de cada trozo (en caracteres)
  // chunkOverlap: cuántos caracteres se solapan entre chunks consecutivos
  //   → el solapamiento evita que una idea quede cortada entre dos chunks
  const splitter = new RecursiveCharacterTextSplitter({
    chunkSize: 300,
    chunkOverlap: 50
  })

  const documentos = []

  for (const a of rows) {
    // Metadata común a todos los chunks de este artículo
    // Se guardará en la columna cmetadata de la tabla
    const meta = { id_articulo: a.id, nombre: a.nombre }

    // ── Chunk 1: identidad ──────────────────────────────────────────────────
    // Igual que en generar-embeddings.js: nombre + referencia juntos
    // filter(Boolean) elimina el campo si es null o vacío
    const identidad = [a.nombre, a.referencia].filter(Boolean).join(' - ')
    documentos.push(new Document({
      pageContent: identidad,          // el texto que se convierte en vector
      metadata: { ...meta, tipo: 'identidad' }  // datos que guardamos junto al vector
    }))

    // ── Chunks 2+: descripcion_corta ───────────────────────────────────────
    // Pasa por el splitter igual que descripcion_larga. Si tiene menos de 300
    // chars, splitText() devuelve un array de un elemento (sin cambios).
    // Si fuera más larga, la divide correctamente en vez de enviarla entera.
    if (a.descripcion_corta) {
      const chunks = await splitter.splitText(a.descripcion_corta)
      chunks.forEach((chunk, i) => {
        documentos.push(new Document({
          pageContent: chunk,
          metadata: { ...meta, tipo: `desc_corta_${i + 1}` }
        }))
      })
    }

    // ── Chunks 3+: descripcion_larga ────────────────────────────────────────
    // Si el texto es largo, el splitter lo divide en varios trozos.
    // Cada trozo se convierte en un Document separado con su propio vector.
    // splitText() devuelve un array de strings, no de Documents.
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

  // ── OllamaEmbeddings ───────────────────────────────────────────────────────
  // Equivalente LangChain de nuestra función generarEmbedding()
  // En vez de hacer el fetch() manualmente, LangChain lo hace por dentro
  const embeddings = new OllamaEmbeddings({
    model: 'nomic-embed-text:latest',
    baseUrl: 'http://vcontreras.es:11434'
  })

  console.log('\nGenerando embeddings e indexando en BD 5437...')
  console.log('(puede tardar 1-2 minutos)\n')

  // ── PGVectorStore.fromDocuments() ──────────────────────────────────────────
  // Esta UNA línea sustituye todo lo que hacían generar-embeddings.js
  // e insertar-embeddings.js juntos. Por dentro hace:
  //   1. CREATE TABLE IF NOT EXISTS langchain_embeddings (...)
  //   2. Para cada Document: llama a Ollama → obtiene el vector
  //   3. INSERT INTO langchain_embeddings (document, cmetadata, embedding)
  //
  // Devuelve una instancia de PGVectorStore conectada a la tabla
  const vectorStore = await PGVectorStore.fromDocuments(documentos, embeddings, PGVECTOR_CONFIG)

  console.log(`\n✓ ${documentos.length} chunks indexados`)
  console.log('✓ Tabla: langchain_embeddings (BD 5437)')
  console.log('\nSiguiente paso: node agente-langchain.js "tu pregunta"')

  // Cierra la conexión al pool de BD 5437
  await vectorStore.end()
}

indexar().catch(err => {
  console.error('Error:', err.message)
  process.exit(1)
})
