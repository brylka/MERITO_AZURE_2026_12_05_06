"""Pojedyncze pytanie do modelu w Azure OpenAI (na podstawie przykładu z portalu Foundry)."""
import os

from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
)

response = client.chat.completions.create(
    model=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # nazwa WDROŻENIA, nie modelu
    messages=[
        {"role": "user", "content": "Jaka data dzisiaj jest? Kto obchodzi imienimy?"},
    ],
)

print(response.choices[0].message.content)