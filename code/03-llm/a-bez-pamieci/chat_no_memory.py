"""Czat w terminalu BEZ pamięci: każde pytanie trafia do modelu osobno."""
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

print("Czat bez pamięci. Pusta linia kończy rozmowę.")
while True:
    question = input("\nTy: ").strip()
    if not question:
        break

    # Wysyłamy TYLKO bieżące pytanie. Model nie widzi nic z wcześniejszej rozmowy.
    response = client.chat.completions.create(
        model=deployment,
        messages=[{"role": "user", "content": question}],
    )
    print("Bot:", response.choices[0].message.content)
