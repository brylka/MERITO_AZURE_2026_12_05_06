"""Czatbot głosowy (STT -> LLM -> TTS) z historią rozmów w Azure Cosmos DB."""
import base64
import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from history_store import delete_history, load_history, save_history
from llm import ask
from speech_service import read_wav, recognize, synthesize

load_dotenv()

# Odpowiedzi są czytane na głos, więc prosimy o krótki, mówiony styl.
SYSTEM_PROMPT = (
    "Jesteś Merit, głosowym asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 2-3 zdania), językiem mówionym. "
    "Nie używasz list, nagłówków, pogrubień, emoji ani linków, bo odpowiedź będzie czytana na głos. "
    "Pytanie pochodzi z rozpoznawania mowy, więc może zawierać błędy: domyśl się, o co chodzi. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz."
)
MAX_HISTORY = 10

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # maks. 10 MB nagrania
app.secret_key = os.environ["FLASK_SECRET_KEY"]


def get_conversation_id() -> str:
    """Identyfikator rozmowy z ciasteczka sesji; nowy, jeśli go jeszcze nie ma."""
    conversation_id = session.get("conversation_id")
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
        session["conversation_id"] = conversation_id
    return conversation_id


@app.route("/")
def index():
    return render_template("index.html", history=load_history(get_conversation_id()))


@app.route("/api/voice-chat", methods=["POST"])
def voice_chat():
    timings = {}  # ile milisekund trwał każdy etap

    # 1. Mowa -> tekst (Azure AI Speech)
    start = time.perf_counter()
    try:
        question = recognize(read_wav(request.get_data()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except RuntimeError as exc:
        return jsonify(error=f"Rozpoznawanie mowy: {exc}"), 502
    timings["stt"] = round((time.perf_counter() - start) * 1000)

    if not question:
        return jsonify(error="Nie rozpoznano mowy. Spróbuj powiedzieć coś wyraźniej."), 400

    # 2. Tekst -> odpowiedź modelu (z historią rozmowy)
    conversation_id = get_conversation_id()
    history = load_history(conversation_id)  # odczyt z Cosmos DB
    history.append({"role": "user", "content": question})
    del history[:-MAX_HISTORY]
    start = time.perf_counter()
    answer = ask([{"role": "system", "content": SYSTEM_PROMPT}] + history)
    timings["llm"] = round((time.perf_counter() - start) * 1000)
    history.append({"role": "assistant", "content": answer})
    save_history(conversation_id, history)  # zapis do Cosmos DB

    # 3. Odpowiedź -> mowa (Azure AI Speech)
    start = time.perf_counter()
    try:
        audio = synthesize(answer)
    except RuntimeError as exc:
        # Tekst odpowiedzi już mamy, więc zwracamy go mimo błędu syntezy.
        return jsonify(question=question, answer=answer, timings=timings,
                       error=f"Synteza mowy: {exc}")
    timings["tts"] = round((time.perf_counter() - start) * 1000)

    # Plik WAV wysyłamy w JSON jako tekst base64 (jak w module 01).
    audio_b64 = base64.b64encode(audio).decode("ascii")
    return jsonify(question=question, answer=answer, audio=audio_b64, timings=timings)


@app.route("/api/reset", methods=["POST"])
def reset():
    conversation_id = session.pop("conversation_id", None)
    if conversation_id:
        delete_history(conversation_id)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
