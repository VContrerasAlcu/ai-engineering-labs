import json
from langchain_core.tools import tool
from db import get_conn


@tool
def ver_fichajes_empleado(nombre: str) -> str:
    """Devuelve los últimos 10 fichajes de un empleado buscando por nombre."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.nombre, e.apellidos, tmf.descripcion, f.fecha_hora
        FROM fichaje_empleado f
        JOIN entidad e ON e.id = f.id_entidad_empleado
        JOIN tipo_movimiento_fichaje tmf ON tmf.id = f.id_tipo_movimiento
        WHERE LOWER(e.nombre || ' ' || e.apellidos) LIKE LOWER(%s)
        ORDER BY f.fecha_hora DESC
        LIMIT 10
    """, (f"%{nombre}%",))
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return f"No se encontraron fichajes para '{nombre}'."
    resultado = [{"empleado": f"{r[0]} {r[1]}", "tipo": r[2], "fecha_hora": str(r[3])} for r in rows]
    return json.dumps(resultado, ensure_ascii=False)


@tool
def listar_empleados() -> str:
    """Devuelve la lista de todos los empleados con su rol."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT e.nombre, e.apellidos, p.nombre
        FROM entidad e
        JOIN permiso p ON p.id = e.id_permiso
        WHERE e.id_permiso IS NOT NULL
        ORDER BY e.nombre
    """)
    rows = cur.fetchall()
    conn.close()
    resultado = [{"nombre": f"{r[0]} {r[1]}", "rol": r[2]} for r in rows]
    return json.dumps(resultado, ensure_ascii=False)
