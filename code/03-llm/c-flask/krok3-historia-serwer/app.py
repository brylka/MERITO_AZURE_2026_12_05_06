"""Krok 3: czat z pamięcią, historia przechowywana na serwerze.

Przeglądarka wysyła tylko nowe pytanie. Serwer rozpoznaje rozmowę po identyfikatorze
zapisanym w ciasteczku sesji i sam dokleja historię.
"""
import os
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from llm import ask

load_dotenv()

SYSTEM_PROMPT = (
    "Jesteś Merit, asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 3 zdania) i życzliwie. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz."
)
MAX_HISTORY = 10
MAX_MESSAGE_LENGTH = 1000

app = Flask(__name__)
# Klucz, którym Flask podpisuje ciasteczko sesji. Bez niego sesja nie działa.
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Historie wszystkich rozmów: {identyfikator rozmowy: [wiadomości]}.
# Trzymamy je w pamięci procesu, więc znikają po restarcie serwera.
# TODO: przenieść historię do bazy danych na Azure (np. Azure SQL Database lub Cosmos DB),
#       żeby przetrwała restart i działała przy kilku procesach gunicorn (moduł 05).
#       Zmiany: get_history() czyta z bazy, chat() zapisuje historię po odpowiedzi,
#       reset() usuwa rozmowę z bazy. Szablon i llm.py zostają bez zmian.
conversations: dict[str, list[dict]] = {}


def get_history() -> list[dict]:
    """Zwraca historię bieżącego użytkownika (tworzy nową, jeśli jej nie ma)."""
    conversation_id = session.get("conversation_id")
    if conversation_id not in conversations:
        conversation_id = str(uuid.uuid4())
        session["conversation_id"] = conversation_id
        conversations[conversation_id] = []
    return conversations[conversation_id]


@app.route("/")
def index():
    # Historia przychodzi z serwera, więc odświeżenie strony jej nie kasuje.
    return render_template("index.html", history=get_history())


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = str(data.get("message", "")).strip()
    if not question:
        return jsonify(error="Wpisz wiadomość."), 400
    if len(question) > MAX_MESSAGE_LENGTH:
        return jsonify(error=f"Wiadomość może mieć najwyżej {MAX_MESSAGE_LENGTH} znaków."), 400

    history = get_history()
    history.append({"role": "user", "content": question})
    del history[:-MAX_HISTORY]  # zostawiamy tylko ostatnie wiadomości

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    try:
        answer = ask(messages)
    except Exception:
        history.pop()  # pytanie bez odpowiedzi nie zostaje w historii
        raise
    history.append({"role": "assistant", "content": answer})
    return jsonify(answer=answer, history_length=len(history))


@app.route("/api/reset", methods=["POST"])
def reset():
    conversations.pop(session.pop("conversation_id", None), None)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
