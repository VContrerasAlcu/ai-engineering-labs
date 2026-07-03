from langchain_groq import ChatGroq
from langchain.agents import create_agent
from tools.fichajes import ver_fichajes_empleado, listar_empleados

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

agente_fichajes = create_agent(
    llm,
    tools=[ver_fichajes_empleado, listar_empleados],
    system_prompt="Eres un especialista en control de presencia. Responde siempre en español.",
)
