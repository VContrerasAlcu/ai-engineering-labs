from langchain_groq import ChatGroq
from langchain.agents import create_agent
from tools.ventas import ver_ventas_por_fecha, ver_ultimas_ventas

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

agente_ventas = create_agent(
    llm,
    tools=[ver_ventas_por_fecha, ver_ultimas_ventas],
    system_prompt="Eres un especialista en ventas y facturación. Responde siempre en español.",
)
