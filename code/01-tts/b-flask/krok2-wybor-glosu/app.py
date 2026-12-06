"""Krok 2: wybór głosu z listy (select/option)."""
import base64
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

# Polskie głosy neuronowe (nazwa techniczna -> opis do listy wyboru).
# Pełną listę wypisuje skrypt a-skrypt/list_voices.py.
VOICES = {
    "pl-PL-AgnieszkaNeural": "Agnieszka (kobieta)",
    "pl-PL-ZofiaNeural": "Zofia (kobieta)",
    "pl-PL-MarekNeural": "Marek (mężczyzna)",
}
DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"


def synthesize(text: str, voice: str) -> bytes:
    """Zamienia tekst na mowę wybranym głosem i zwraca plik WAV jako bajty."""
    # Konfigurację tworzymy przy każdym żądaniu: dwie osoby naraz mogą
    # wybrać różne głosy, więc nie zmieniamy jednego wspólnego obiektu.
    speech_config = speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )
    speech_config.speech_synthesis_voice_name = voice
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    text = ""
    voice = DEFAULT_VOICE
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        # Nie ufamy danym z formularza: akceptujemy tylko głosy z naszej listy.
        if voice not in VOICES:
            voice = DEFAULT_VOICE
        wav = synthesize(text, voice)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, voice=voice, voices=VOICES, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
