# indexar_qdrant.py
#
# Equivalente Python de scripts/indexar-qdrant.js
#
# Uso: python indexar_qdrant.py

import os
import psycopg2
from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# -- Diferencia JS vs Python --
# JS:  const DB_FUENTE = new Pool({ host, port, ... })
# Py:  psycopg2.connect(host=, port=, ...)  -- sin new, argumentos con nombre

DB_CONFIG = dict(
    host="localhost",
    port=5435,
    dbname="gevensoft_gestion",
    user="gevensoft",
    password=os.environ.get("DB_PASSWORD", "")
)

QDRANT_CONFIG = dict(
    url="http://localhost:6333",
    collection_name="articulos-python"   # coleccion separada para no mezclar con la de JS
)

def indexar():
    print("Leyendo articulos de BD fuente (puerto 5435)...")

    # -- Diferencia JS vs Python --
    # JS:  await DB_FUENTE.query(...)
    # Py:  sin await — psycopg2 es sincrono por defecto
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, descripcion_corta, descripcion_larga, referencia
        FROM articulo
        WHERE nombre IS NOT NULL
        ORDER BY id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    print(f"{len(rows)} articulos encontrados")

    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)

    documentos = []

    for row in rows:
        id_, nombre, desc_corta, desc_larga, referencia = row
        meta = {"id_articulo": id_, "nombre": nombre}

        identidad = " - ".join(filter(None, [nombre, referencia]))
        documentos.append(Document(page_content=identidad, metadata={**meta, "tipo": "identidad"}))

        if desc_corta:
            # -- Diferencia JS vs Python --
            # JS:  await splitter.splitText(texto)  → array de strings
            # Py:  splitter.split_text(texto)        → lista de strings (snake_case, sin await)
            chunks = splitter.split_text(desc_corta)
            for i, chunk in enumerate(chunks):
                documentos.append(Document(page_content=chunk, metadata={**meta, "tipo": f"desc_corta_{i+1}"}))

        if desc_larga:
            chunks = splitter.split_text(desc_larga)
            for i, chunk in enumerate(chunks):
                documentos.append(Document(page_content=chunk, metadata={**meta, "tipo": f"desc_larga_{i+1}"}))

    print(f"{len(documentos)} documentos preparados")

    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url="http://vcontreras.es:11434"
    )

    print("\nGenerando embeddings e indexando en Qdrant...")
    print("(puede tardar 1-2 minutos)\n")

    # -- Diferencia JS vs Python --
    # JS:  await QdrantVectorStore.fromDocuments(documentos, embeddings, QDRANT_CONFIG)
    # Py:  QdrantVectorStore.from_documents(documentos, embeddings, **QDRANT_CONFIG)
    #      sin await, snake_case, y los parametros se pasan con **
    QdrantVectorStore.from_documents(documentos, embeddings, **QDRANT_CONFIG)

    print(f"\n{len(documentos)} chunks indexados")
    print(f"Coleccion: {QDRANT_CONFIG['collection_name']} (Qdrant local puerto 6333)")
    print("\nSiguiente paso: python agente_qdrant.py \"tu pregunta\"")

indexar()
