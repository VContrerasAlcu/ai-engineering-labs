# indexar_restaurante.py
#
# Lee los articulos del restaurante desde la BD del VPS (localhost:5439 via tunel SSH)
# y los indexa en Qdrant en la coleccion "restaurante-articulos".
#
# Requisito: tunel SSH activo → ssh -L 5439:localhost:5439 root@vcontreras.es -N
# Uso: python indexar_restaurante.py

import os
import psycopg2
from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

DB_CONFIG = dict(
    host="localhost",
    port=5439,
    dbname="gevensoft_ia",
    user="ia_readonly",
    password=os.environ.get("DB_PASSWORD", "")
)

COLECCION = "restaurante-articulos"

def indexar():
    print("Leyendo articulos del restaurante (puerto 5439 via tunel SSH)...")

    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, nombre, descripcion_corta, descripcion_larga, referencia, precio_base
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
        id_, nombre, desc_corta, desc_larga, referencia, precio = row
        precio_str = f"{float(precio):.2f}EUR" if precio else None
        meta = {"id_articulo": id_, "nombre": nombre}

        partes = list(filter(None, [nombre, referencia, f"Precio: {precio_str}" if precio_str else None]))
        identidad = " - ".join(partes)
        documentos.append(Document(page_content=identidad, metadata={**meta, "tipo": "identidad"}))

        if desc_corta:
            for i, chunk in enumerate(splitter.split_text(desc_corta)):
                documentos.append(Document(page_content=chunk, metadata={**meta, "tipo": f"desc_corta_{i+1}"}))

        if desc_larga:
            for i, chunk in enumerate(splitter.split_text(desc_larga)):
                documentos.append(Document(page_content=chunk, metadata={**meta, "tipo": f"desc_larga_{i+1}"}))

    print(f"{len(documentos)} documentos preparados")

    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url="http://localhost:11434"
    )

    print("\nGenerando embeddings e indexando en Qdrant...")
    print("(puede tardar 1-2 minutos)\n")

    QdrantVectorStore.from_documents(
        documentos,
        embeddings,
        url="http://localhost:6333",
        collection_name=COLECCION
    )

    print(f"{len(documentos)} chunks indexados en coleccion '{COLECCION}'")
    print("\nSiguiente paso: python agente_restaurante.py \"tu pregunta\"")

indexar()
