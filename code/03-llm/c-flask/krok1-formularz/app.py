"""Krok 1: formularz z pytaniem, odpowiedź modelu bez pamięci."""
from flask import Flask, render_template, request

from llm import ask

SYSTEM_PROMPT = (
    "Jesteś Merit, asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 3 zdania) i życzliwie."
)
MAX_QUESTION_LENGTH = 1000

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    question = ""
    answer = None
    error = None

    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if not question:
            error = "Wpisz pytanie."
        elif len(question) > MAX_QUESTION_LENGTH:
            error = f"Pytanie może mieć najwyżej {MAX_QUESTION_LENGTH} znaków."
        else:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ]
            answer = ask(messages)

    return render_template("index.html", question=question, answer=answer, error=error)


if __name__ == "__main__":
    app.run(debug=True)
