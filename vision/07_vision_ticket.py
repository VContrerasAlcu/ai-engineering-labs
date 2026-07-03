"""
Paso 20B — Vision: extracción de datos de ticket/factura con minicpm-v

minicpm-v está optimizado para leer texto en imágenes (OCR) y documentos.
Le pedimos que devuelva los datos en JSON estructurado — combinando
vision multimodal con structured output.

Caso de uso real: el empleado fotografia un ticket y el sistema
extrae automáticamente los datos sin teclear nada.
"""

import base64
import sys
import json
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

load_dotenv()

llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0)


def imagen_a_base64(ruta: str) -> str:
    with open(ruta, "rb") as f:
        return base64.b64encode(f.read()).decode()


def extraer_datos_ticket(ruta_imagen: str) -> dict:
    extension = Path(ruta_imagen).suffix.lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(extension, "image/jpeg")
    imagen_b64 = imagen_a_base64(ruta_imagen)

    prompt = """Analiza este ticket o factura y extrae los datos en formato JSON.
Devuelve ÚNICAMENTE el JSON, sin explicaciones ni texto adicional.

Formato exacto:
{
  "establecimiento": "nombre del negocio o null",
  "fecha": "YYYY-MM-DD o null",
  "hora": "HH:MM o null",
  "items": [
    {"descripcion": "...", "cantidad": 1, "precio_unitario": 0.00, "subtotal": 0.00}
  ],
  "subtotal": 0.00,
  "impuestos": 0.00,
  "total": 0.00,
  "forma_pago": "efectivo/tarjeta/otro o null"
}"""

    mensaje = HumanMessage(content=[
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{imagen_b64}"}},
    ])
    contenido = llm.invoke([mensaje]).content

    # Extraer el JSON de la respuesta
    # El modelo a veces añade ```json ... ``` alrededor
    contenido = contenido.strip()
    if contenido.startswith("```"):
        contenido = contenido.split("```")[1]
        if contenido.startswith("json"):
            contenido = contenido[4:]

    return json.loads(contenido.strip())


def mostrar_ticket(datos: dict):
    print(f"  Establecimiento : {datos.get('establecimiento', 'N/A')}")
    print(f"  Fecha           : {datos.get('fecha', 'N/A')} {datos.get('hora', '')}")
    print(f"  Forma de pago   : {datos.get('forma_pago', 'N/A')}")
    print()
    print("  LÍNEAS:")
    for item in datos.get("items", []):
        print(f"    {item['cantidad']}x {item['descripcion']:<30} {item['subtotal']:.2f}€")
    print()
    print(f"  Subtotal : {datos.get('subtotal', 0):.2f}€")
    print(f"  Impuestos: {datos.get('impuestos', 0):.2f}€")
    print(f"  TOTAL    : {datos.get('total', 0):.2f}€")


# ── Demo ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else "ticket.jpg"

    if not Path(ruta).exists():
        print(f"No se encuentra '{ruta}'.")
        print("Uso: python 07_vision_ticket.py <ruta_ticket>")
        print("Ejemplo: python 07_vision_ticket.py ticket.jpg")
        sys.exit(1)

    print(f"Analizando ticket: {ruta}")
    print("Modelo: llama-4-scout (Groq)")
    print("-" * 50)

    try:
        datos = extraer_datos_ticket(ruta)

        print("DATOS EXTRAÍDOS (JSON):")
        print(json.dumps(datos, ensure_ascii=False, indent=2))
        print()
        print("RESUMEN FORMATEADO:")
        mostrar_ticket(datos)

    except json.JSONDecodeError as e:
        print(f"El modelo no devolvió JSON válido: {e}")
        print("Prueba con minicpm-v o con una imagen más nítida.")
