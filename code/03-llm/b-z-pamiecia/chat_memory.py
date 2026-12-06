"""Czat w terminalu Z PAMIĘCIĄ: cała historia rozmowy jest wysyłana przy każdym pytaniu."""
import os

from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
)
deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]

# Historia rozmowy: lista słowników {"role": ..., "content": ...}
messages = []

print("Czat z pamięcią. Pusta linia kończy rozmowę.")
while True:
    question = input("\nTy: ").strip()
    if not question:
        break

    messages.append({"role": "user", "content": question})
    response = client.chat.completions.create(model=deployment, messages=messages)
    answer = response.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})  # odpowiedź też do historii

    print("Bot:", answer)
    print(f"  (wiadomości w historii: {len(messages)}, "
          f"tokeny wysłane: {response.usage.prompt_tokens})")
