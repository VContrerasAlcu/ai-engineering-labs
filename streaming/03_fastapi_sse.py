"""
Paso 18C — FastAPI + Server-Sent Events (SSE)

SSE es un protocolo HTTP donde el servidor mantiene la conexión abierta
y envía datos en fragmentos. El navegador los recibe en tiempo real.

Formato SSE: cada mensaje es "data: <contenido>\n\n"
El frontend escucha con: new EventSource('/preguntar-stream?q=...')

Flujo:
  Frontend                     FastAPI
     │─── GET /stream?q=...  ──▶│
     │                          │ for chunk in llm.stream():
     │◀── data: "El "          ─│
     │◀── data: "día "         ─│
     │◀── data: "25..."        ─│
     │◀── data: [FIN]          ─│
     │─── cierra conexión      ─│
"""

import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent
from langchain_core.tools import tool

load_dotenv()

app = FastAPI()
llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


# ── Tools ─────────────────────────────────────────────────────────────────────

@tool
def consultar_ventas(fecha: str) -> str:
    """Consulta las ventas de una fecha concreta (formato YYYY-MM-DD)."""
    return f"Ventas del {fecha}: 12 tickets, total 380€"


@tool
def consultar_empleados() -> str:
    """Lista los empleados activos del restaurante."""
    return "Empleados: Laura Moreno, Miguel Romero, Elena Torres, Antonio Díaz"


agente = create_agent(
    llm,
    tools=[consultar_ventas, consultar_empleados],
    system_prompt="Eres un asistente del restaurante. Responde siempre en español.",
)


# ── Generador SSE ─────────────────────────────────────────────────────────────

async def generar_stream(pregunta: str):
    """Genera eventos SSE: tokens del LLM + eventos de tools."""

    async for evento in agente.astream_events(
        {"messages": [HumanMessage(content=pregunta)]},
        version="v2",
    ):
        tipo = evento["event"]
        nombre = evento.get("name", "")

        if tipo == "on_tool_start":
            yield f"data: [TOOL] Consultando {nombre}...\n\n"
            await asyncio.sleep(0)  # cede el control al event loop

        elif tipo == "on_chat_model_stream":
            token = evento["data"]["chunk"].content
            if token:
                # Los saltos de línea rompen el formato SSE, los escapamos
                token_escapado = token.replace("\n", "<br>")
                yield f"data: {token_escapado}\n\n"
                await asyncio.sleep(0)

    yield "data: [FIN]\n\n"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/preguntar-stream")
async def preguntar_stream(q: str):
    return StreamingResponse(
        generar_stream(q),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # desactiva el buffer de nginx
        },
    )


@app.get("/", response_class=HTMLResponse)
async def index():
    """Página de demo con un chat mínimo."""
    return """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Streaming Demo</title>
  <style>
    body { font-family: sans-serif; max-width: 700px; margin: 40px auto; padding: 0 20px; }
    #respuesta { background: #f5f5f5; padding: 16px; border-radius: 8px;
                 min-height: 80px; white-space: pre-wrap; line-height: 1.6; }
    .tool-msg { color: #888; font-style: italic; font-size: 0.9em; }
    input { width: 75%; padding: 8px; font-size: 1em; }
    button { padding: 8px 16px; font-size: 1em; cursor: pointer; }
  </style>
</head>
<body>
  <h2>Asistente del Restaurante</h2>
  <div>
    <input id="pregunta" type="text" placeholder="¿Cuánto se vendió el 2026-05-26?" />
    <button onclick="preguntar()">Enviar</button>
  </div>
  <br>
  <div id="respuesta">Escribe una pregunta...</div>

  <script>
    let source = null;

    function preguntar() {
      const q = document.getElementById('pregunta').value.trim();
      if (!q) return;

      // Cancela el stream anterior si sigue abierto
      if (source) source.close();

      const div = document.getElementById('respuesta');
      div.innerHTML = '';

      source = new EventSource('/preguntar-stream?q=' + encodeURIComponent(q));

      source.onmessage = (e) => {
        if (e.data === '[FIN]') {
          source.close();
          return;
        }
        if (e.data.startsWith('[TOOL]')) {
          div.innerHTML += '<span class="tool-msg">' + e.data + '</span><br>';
        } else {
          div.innerHTML += e.data;
        }
      };

      source.onerror = () => source.close();
    }

    // Enviar con Enter
    document.getElementById('pregunta').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') preguntar();
    });
  </script>
</body>
</html>
"""
