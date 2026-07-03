import anthropic
import os

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

print("Respuesta: ", end="", flush=True)

with client.messages.stream(
    model="claude-haiku-4-5-20251001",
    max_tokens=500,
    messages=[
        {"role": "user", "content": "Explícame qué es Kafka en 3 frases"}
    ]
) as stream:
    for token in stream.text_stream:
        print(token, end="", flush=True)

print()
