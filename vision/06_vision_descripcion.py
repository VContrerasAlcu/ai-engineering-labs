"""
Paso 20A — Vision: descripción de imagen con Groq (llama-3.2-11b-vision-preview)

Los modelos multimodal aceptan imagen + texto como entrada.
Groq recibe la imagen codificada en base64 dentro del mensaje,
en el mismo formato que OpenAI (image_url con data URI).

Flujo:
  imagen (archivo) → base64 string → Groq (llama-3.2-11b-vision) → descripción en texto

Nota: usamos Groq en vez de Ollama local porque los modelos de visión
necesitan más RAM de la disponible en el VPS (llava:7b requiere 5.3GB).
"""

import base64
import sys
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

load_dotenv()

llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0)


def imagen_a_base64(ruta: str) -> str:
    with open(ruta, "rb") as f:
        return base64.b64encode(f.read()).decode()


def describir_imagen(ruta_imagen: str, pregunta: str = "Describe detalladamente lo que ves en esta imagen. Responde en español.") -> str:
    extension = Path(ruta_imagen).suffix.lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "gif": "image/gif", "webp": "image/webp"}.get(extension, "image/jpeg")
    imagen_b64 = imagen_a_base64(ruta_imagen)

    mensaje = HumanMessage(content=[
        {"type": "text", "text": pregunta},
        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{imagen_b64}"}},
    ])
    return llm.invoke([mensaje]).content


# ── Demo ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Acepta la ruta de la imagen como argumento o usa una por defecto
    ruta = sys.argv[1] if len(sys.argv) > 1 else "imagen.jpg"

    if not Path(ruta).exists():
        print(f"No se encuentra '{ruta}'.")
        print("Uso: python 06_vision_descripcion.py <ruta_imagen>")
        print("Ejemplo: python 06_vision_descripcion.py foto.jpg")
        sys.exit(1)

    print(f"Analizando: {ruta}")
    print("Modelo: llama-4-scout (Groq)")
    print("-" * 50)

    # Pregunta 1 — descripción general
    print("DESCRIPCIÓN GENERAL:")
    print(describir_imagen(ruta))
    print()

    # Pregunta 2 — pregunta específica sobre la misma imagen
    print("PREGUNTA ESPECÍFICA — ¿Cuántas personas aparecen en la imagen?")
    print(describir_imagen(ruta, "¿Cuántas personas aparecen en la imagen? Si no hay personas dímelo."))
