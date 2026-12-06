"""Krok 1: najprostsza aplikacja Flask, żeby sprawdzić wdrożenie na App Service."""
from flask import Flask

app = Flask(__name__)


@app.route("/")
def index():
    return "<h1>Czatbot Merit</h1><p>Aplikacja działa na Azure App Service.</p><p>Bartosz Bryniarski</p>"


if __name__ == "__main__":
    app.run(debug=True)