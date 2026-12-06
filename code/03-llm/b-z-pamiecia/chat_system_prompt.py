"""Czat z pamięcią i promptem systemowym (ustawienia agenta) oraz limitem historii."""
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

# Prompt systemowy: kim jest asystent i jak ma odpowiadać. Użytkownik go nie widzi.
SYSTEM_PROMPT = (
    "Jesteś Merit, asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 3 zdania) i życzliwie. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz. "
    "Jeśli czegoś nie wiesz, mówisz to wprost i niczego nie wymyślasz."
)
MAX_HISTORY = 10  # ile ostatnich wiadomości (pytań i odpowiedzi) odsyłamy do modelu

history = []

print("Czat z asystentem Merit. Pusta linia kończy rozmowę.")
while True:
    question = input("\nTy: ").strip()
    if not question:
        break

    history.append({"role": "user", "content": question})
    history = history[-MAX_HISTORY:]  # przycinamy najstarsze wiadomości

    # Prompt systemowy zawsze na początku, potem ostatnie wiadomości z historii.
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    response = client.chat.completions.create(model=deployment, messages=messages)
    answer = response.choices[0].message.content
    history.append({"role": "assistant", "content": answer})

    print("Merit:", answer)
    print(f"  (wiadomości w historii: {len(history)}, "
          f"tokeny wysłane: {response.usage.prompt_tokens})")
