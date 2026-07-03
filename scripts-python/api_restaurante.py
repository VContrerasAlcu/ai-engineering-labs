# api_restaurante.py
#
# API HTTP para el agente del restaurante El Patio.
# Expone el agente como POST /preguntar.
#
# Requisito: tunel SSH activo → ssh -L 5439:localhost:5439 root@vcontreras.es -N
# Arrancar:  uvicorn api_restaurante:app --reload --port 8000
# Docs:      http://localhost:8000/docs

import datetime
import os
import re

import psycopg2
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager

from qdrant_client import QdrantClient
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_qdrant import QdrantVectorStore
from langchain_core.tools import tool
from langchain.agents import create_agent

# ─── Configuración ─────────────────────────────────────────────────────────

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

DB_CONFIG = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5439")),
    dbname=os.getenv("DB_NAME", "gevensoft_ia"),
    user=os.getenv("DB_USER", "ia_readonly"),
    password=os.getenv("DB_PASSWORD", "")
)

TABLAS_PROHIBIDAS = {"datos_banco", "cuenta_bancaria", "configuracion", "log", "sesion_caja"}
COLUMNAS_PROHIBIDAS = {"pass_login", "iban", "ccc"}

# ─── Herramientas (igual que en agente_restaurante.py) ─────────────────────

@tool
def buscar_catalogo(query: str) -> str:
    """Search the restaurant menu catalog using semantic search.
    Use this for questions about dishes, ingredients, menu items, or prices.
    Input: a natural language description of what you are looking for.
    Returns the most similar items from the catalog.
    """
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url=OLLAMA_URL
    )
    client = QdrantClient(url=QDRANT_URL)
    store = QdrantVectorStore(
        client=client,
        collection_name="restaurante-articulos",
        embedding=embeddings
    )
    docs = store.similarity_search(query, k=4)
    if not docs:
        return "No results found in catalog."
    return "\n".join(
        f"- {d.page_content} (id: {d.metadata.get('id_articulo')})"
        for d in docs
    )


@tool
def consultar_base_datos(sql: str) -> str:
    """Execute a SQL SELECT query against the restaurant database.

    Available tables:
    - articulo(id, nombre, referencia, precio_base, descripcion_corta)
    - entidad(id, nombre, apellidos, email, telefono1, activo)  [never use pass_login]
    - cab_documento(id_documento, id_entidad, fecha, id_empleado, numero, anio)
    - fichaje_empleado(id, id_entidad_empleado, id_tipo_movimiento, fecha_hora)
    - tipo_movimiento_fichaje(id, nombre)  [1=entrada, 2=salida, 3=inicio_descanso, 4=fin_descanso]
    - categoria(id, nombre, id_padre)

    Rules:
    - SELECT only.
    - To compare a timestamp column to a date: column::date = 'YYYY-MM-DD'
    - Use NOT EXISTS for "missing" checks.
    """
    error = _validar_sql(sql)
    if error:
        return f"SQL error: {error}. Rewrite the query."

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        cur.close()
        conn.close()

        if not rows:
            return "Query returned no results."

        header = " | ".join(cols)
        lineas = [header, "-" * len(header)]
        for row in rows[:20]:
            lineas.append(" | ".join("NULL" if v is None else str(v) for v in row))
        if len(rows) > 20:
            lineas.append(f"... ({len(rows)} total, showing first 20)")
        return "\n".join(lineas)

    except Exception as e:
        return f"Query failed: {e}. Rewrite the query."


@tool
def verificar_fichajes_incompletos(fecha: str) -> str:
    """Check which employees clocked in but did NOT clock out on a given date.
    Use this for questions about missing clock-outs or incomplete shifts.
    Input: date in YYYY-MM-DD format (e.g. '2026-05-26').
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("""
            SELECT e.nombre, e.apellidos
            FROM entidad e
            JOIN fichaje_empleado f ON e.id = f.id_entidad_empleado
            WHERE f.id_tipo_movimiento = 1
            AND f.fecha_hora::date = %s
            AND NOT EXISTS (
                SELECT 1 FROM fichaje_empleado f2
                WHERE f2.id_entidad_empleado = e.id
                AND f2.id_tipo_movimiento = 2
                AND f2.fecha_hora::date = %s
            )
        """, (fecha, fecha))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        if not rows:
            return f"All employees clocked out on {fecha}."
        nombres = [f"{r[0]} {r[1] or ''}".strip() for r in rows]
        return f"Employees who did NOT clock out on {fecha}: {', '.join(nombres)}"
    except Exception as e:
        return f"Error: {e}"


def _validar_sql(sql: str) -> str | None:
    limpio = sql.strip()
    if not limpio.upper().startswith("SELECT"):
        return "only SELECT queries are allowed"
    for kw in ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"]:
        if re.search(r'\b' + kw + r'\b', limpio, re.IGNORECASE):
            return f"forbidden keyword: {kw}"
    if "--" in limpio:
        return "SQL comments (--) are not allowed"
    for tabla in TABLAS_PROHIBIDAS:
        if re.search(r'\b' + tabla + r'\b', limpio, re.IGNORECASE):
            return f"table not allowed: {tabla}"
    for col in COLUMNAS_PROHIBIDAS:
        if re.search(r'\b' + col + r'\b', limpio, re.IGNORECASE):
            return f"column not allowed: {col}"
    return None


# ─── Agente (se crea una sola vez al arrancar) ──────────────────────────────

agente = None  # se inicializa en el lifespan


def crear_agente():
    llm = ChatOllama(
        model="llama3.2:3b",
        base_url=OLLAMA_URL,
        temperature=0
    )
    today = datetime.date.today().isoformat()
    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    system_prompt = (
        "You are a helpful assistant for a restaurant called El Patio. "
        "Answer always in Spanish. "
        f"Today is {today}. Yesterday was {yesterday}. "
        "Tool usage rules:\n"
        "- Use buscar_catalogo for questions about the menu, dishes, ingredients, or prices.\n"
        "- Use verificar_fichajes_incompletos for questions about employees who did not clock out or have incomplete shifts. Always pass the date as YYYY-MM-DD.\n"
        "- Use consultar_base_datos only for other database queries (sales, counts, listings)."
    )
    return create_agent(llm, [buscar_catalogo, consultar_base_datos, verificar_fichajes_incompletos], system_prompt=system_prompt)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Código que se ejecuta AL ARRANCAR el servidor
    global agente
    print("Inicializando agente...")
    agente = crear_agente()
    print("Agente listo.")
    yield
    # Código que se ejecuta AL APAGAR el servidor (aquí no hay nada que cerrar)
    print("Servidor apagado.")


# ─── Aplicación FastAPI ─────────────────────────────────────────────────────

app = FastAPI(
    title="Agente Restaurante El Patio",
    description="API para consultar el catálogo y datos del restaurante mediante lenguaje natural.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Modelos de datos ───────────────────────────────────────────────────────

class PreguntaRequest(BaseModel):
    pregunta: str


class RespuestaResponse(BaseModel):
    pregunta: str
    respuesta: str


# ─── Endpoints ──────────────────────────────────────────────────────────────

@app.get("/")
def raiz():
    """Comprueba que la API está en línea."""
    return {"estado": "ok", "mensaje": "Agente Restaurante El Patio activo"}


@app.get("/health")
def health():
    """Health check para monitores y Docker."""
    return {"status": "ok"}


@app.post("/preguntar", response_model=RespuestaResponse)
def preguntar(body: PreguntaRequest):
    """Envía una pregunta en lenguaje natural al agente del restaurante."""
    if not body.pregunta.strip():
        raise HTTPException(status_code=400, detail="La pregunta no puede estar vacía.")

    try:
        resultado = agente.invoke({"messages": [("human", body.pregunta)]})
        respuesta = resultado["messages"][-1].content
        return RespuestaResponse(pregunta=body.pregunta, respuesta=respuesta)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error del agente: {e}")
