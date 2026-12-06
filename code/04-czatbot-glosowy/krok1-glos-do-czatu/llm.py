"""Jedno miejsce, które rozmawia z modelem językowym.

Reszta aplikacji woła tylko ask(messages) i nie wie, jaki dostawca jest pod spodem.
Dostawcę wybiera zmienna LLM_PROVIDER w pliku .env: azure albo gemini.
"""
import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from openai import AzureOpenAI

load_dotenv()


def ask(messages: list[dict]) -> str:
    """Wysyła listę wiadomości {"role": ..., "content": ...} i zwraca odpowiedź modelu."""
    provider = os.getenv("LLM_PROVIDER", "azure")
    if provider == "azure":
        return ask_azure(messages)
    if provider == "gemini":
        return ask_gemini(messages)
    raise ValueError(f"Nieznany dostawca LLM_PROVIDER={provider!r}")


# --- Azure OpenAI -------------------------------------------------------------

@lru_cache
def azure_client() -> AzureOpenAI:
    # Klient jest tworzony raz i używany ponownie (lru_cache zapamiętuje wynik).
    return AzureOpenAI(
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    )


def ask_azure(messages: list[dict]) -> str:
    response = azure_client().chat.completions.create(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
        messages=messages,
    )
    return response.choices[0].message.content


# --- Google Gemini ------------------------------------------------------------

@lru_cache
def gemini_client() -> genai.Client:
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def ask_gemini(messages: list[dict]) -> str:
    # Gemini ma inny format niż OpenAI, więc tłumaczymy nasze wiadomości:
    # - prompt systemowy idzie osobno, w parametrze system_instruction,
    # - "user" -> krok "user_input", "assistant" -> krok "model_output".
    system_prompt = "\n".join(m["content"] for m in messages if m["role"] == "system")
    steps = [
        {
            "type": "user_input" if m["role"] == "user" else "model_output",
            "content": [{"type": "text", "text": m["content"]}],
        }
        for m in messages
        if m["role"] != "system"
    ]

    interaction = gemini_client().interactions.create(
        model=os.environ["GEMINI_MODEL"],
        system_instruction=system_prompt or None,
        input=steps,
        store=False,  # historię trzymamy sami, Google nie musi jej przechowywać
    )
    return interaction.output_text
