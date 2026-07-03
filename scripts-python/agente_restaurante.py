# agente_restaurante.py
#
# Agente con dos herramientas:
#   1. buscar_catalogo    → busqueda semantica en Qdrant (que hay en el menu, precios, ingredientes)
#   2. consultar_base_datos → ejecuta SQL contra la BD del restaurante (fichajes, ventas, empleados)
#
# Requisito: tunel SSH activo → ssh -L 5439:localhost:5439 root@vcontreras.es -N
# Uso: python agente_restaurante.py "tu pregunta"

import os
import sys
import re
import datetime
import psycopg2
from qdrant_client import QdrantClient
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_qdrant import QdrantVectorStore
from langchain_core.tools import tool
from langchain.agents import create_agent

DB_CONFIG = dict(
    host="localhost",
    port=5439,
    dbname="gevensoft_ia",
    user="ia_readonly",
    password=os.environ.get("DB_PASSWORD", "")
)

TABLAS_PROHIBIDAS = {"datos_banco", "cuenta_bancaria", "configuracion", "log", "sesion_caja"}
COLUMNAS_PROHIBIDAS = {"pass_login", "iban", "ccc"}

# ─── Herramienta 1: busqueda semantica en Qdrant ───────────────────────────

@tool
def buscar_catalogo(query: str) -> str:
    """Search the restaurant menu catalog using semantic search.
    Use this for questions about dishes, ingredients, menu items, or prices.
    Input: a natural language description of what you are looking for.
    Returns the most similar items from the catalog.
    """
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:latest",
        base_url="http://localhost:11434"
    )
    client = QdrantClient(url="http://localhost:6333")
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

# ─── Herramienta 2: consultas SQL contra la BD ─────────────────────────────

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
    - To compare a timestamp column to a date: column::date = 'YYYY-MM-DD'  (the date value is always a quoted string, never ::date)
    - Use NOT EXISTS for "missing" checks.
    Example (employees who checked in but NOT out on 2026-05-26):
    SELECT e.nombre, e.apellidos FROM entidad e JOIN fichaje_empleado f ON e.id = f.id_entidad_empleado WHERE f.id_tipo_movimiento = 1 AND f.fecha_hora::date = '2026-05-26' AND NOT EXISTS (SELECT 1 FROM fichaje_empleado f2 WHERE f2.id_entidad_empleado = e.id AND f2.id_tipo_movimiento = 2 AND f2.fecha_hora::date = '2026-05-26')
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


def _validar_sql(sql: str) -> str | None:
    """Devuelve mensaje de error o None si el SQL es valido."""
    limpio = sql.strip()
    if not limpio.upper().startswith("SELECT"):
        return "only SELECT queries are allowed"

    prohibidas_kw = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"]
    for kw in prohibidas_kw:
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

# ─── Herramienta 3: fichajes incompletos ───────────────────────────────────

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


# ─── Agente ────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print('Uso: python agente_restaurante.py "tu pregunta"')
        sys.exit(1)

    pregunta = sys.argv[1]

    llm = ChatOllama(
        model="llama3.2:3b",
        base_url="http://localhost:11434",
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

    agente = create_agent(llm, [buscar_catalogo, consultar_base_datos, verificar_fichajes_incompletos], system_prompt=system_prompt)

    print(f"\nPregunta: {pregunta}")
    print("Pensando...\n")

    resultado = agente.invoke({"messages": [("human", pregunta)]})
    respuesta = resultado["messages"][-1].content
    print(f"Respuesta:\n{respuesta}")

main()
