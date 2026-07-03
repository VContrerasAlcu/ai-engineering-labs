import os
import anthropic

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

mensaje = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=500,
    messages=[
        {"role": "user", "content": "Hola, ¿qué eres y qué puedes hacer?"}
    ]
)

print(mensaje.content[0].text)
