"""Krok 2: czat z pamięcią, historia przechowywana w przeglądarce.

Przeglądarka przy każdym pytaniu wysyła CAŁĄ historię. Serwer niczego nie pamięta.
"""
from flask import Flask, jsonify, render_template, request

from llm import ask

SYSTEM_PROMPT = (
    "Jesteś Merit, asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 3 zdania) i życzliwie. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz."
)
MAX_HISTORY = 10
MAX_MESSAGE_LENGTH = 1000

app = Flask(__name__)


def clean_history(data) -> list[dict]:
    """Sprawdza historię od klienta. Nie ufamy temu, co przysyła przeglądarka."""
    if not isinstance(data, list) or not data:
        raise ValueError("Brak wiadomości.")
    history = []
    for item in data[-MAX_HISTORY:]:
        role = item.get("role") if isinstance(item, dict) else None
        content = item.get("content") if isinstance(item, dict) else None
        # Tylko "user" i "assistant": klient nie może podmienić promptu systemowego.
        if role not in ("user", "assistant") or not isinstance(content, str):
            raise ValueError("Niepoprawna wiadomość w historii.")
        if len(content) > MAX_MESSAGE_LENGTH:
            raise ValueError(f"Wiadomość może mieć najwyżej {MAX_MESSAGE_LENGTH} znaków.")
        history.append({"role": role, "content": content})
    if history[-1]["role"] != "user":
        raise ValueError("Ostatnia wiadomość musi być pytaniem użytkownika.")
    return history


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        history = clean_history(request.get_json(silent=True))
    except ValueError as err:
        return jsonify(error=str(err)), 400

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    return jsonify(answer=ask(messages))


if __name__ == "__main__":
    app.run(debug=True)
