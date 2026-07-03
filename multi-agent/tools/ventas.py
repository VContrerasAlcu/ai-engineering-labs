import json
from langchain_core.tools import tool
from db import get_conn


@tool
def ver_ventas_por_fecha(fecha: str) -> str:
    """Devuelve el total de ventas de una fecha concreta. Formato fecha: YYYY-MM-DD."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) as tickets, COALESCE(SUM(c.importe), 0) as total
        FROM cab_documento cd
        JOIN cobro c ON c.id_documento = cd.id_documento
        WHERE cd.id_tipo_documento = 1
        AND DATE(cd.fecha) = %s
    """, (fecha,))
    row = cur.fetchone()
    conn.close()
    return json.dumps({"fecha": fecha, "tickets": row[0], "total_euros": float(row[1])}, ensure_ascii=False)


@tool
def ver_ultimas_ventas(limite: int = 5) -> str:
    """Devuelve las últimas N ventas registradas."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT cd.fecha, cd.numero_documento, COALESCE(c.importe, 0) as importe
        FROM cab_documento cd
        LEFT JOIN cobro c ON c.id_documento = cd.id_documento
        WHERE cd.id_tipo_documento = 1
        ORDER BY cd.fecha DESC
        LIMIT %s
    """, (limite,))
    rows = cur.fetchall()
    conn.close()
    resultado = [{"fecha": str(r[0]), "numero": r[1], "importe": float(r[2])} for r in rows]
    return json.dumps(resultado, ensure_ascii=False)
