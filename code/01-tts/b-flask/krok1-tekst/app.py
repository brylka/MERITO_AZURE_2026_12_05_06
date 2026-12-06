"""Krok 1: formularz z tekstem, domyślny głos, odtwarzanie w przeglądarce."""
import base64
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

# Szuka pliku .env w tym folderze i w folderach nadrzędnych
# (u nas: .env w folderze głównym projektu, moduł 00).
load_dotenv()

app = Flask(__name__)

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
speech_config.speech_synthesis_voice_name = "pl-PL-AgnieszkaNeural"


def synthesize(text: str) -> bytes:
    """Zamienia tekst na mowę i zwraca plik WAV jako bajty."""
    # audio_config=None: nie zapisujemy pliku ani nie gramy na głośniku,
    # tylko odbieramy dźwięk w pamięci (result.audio_data).
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    text = ""
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        wav = synthesize(text)
        # Dźwięk wkładamy prosto do strony jako data URL (base64).
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
