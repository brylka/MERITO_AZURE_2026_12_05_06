"""Krok 3: lista głosów pobierana z usługi Speech zamiast wpisanej w kodzie."""
import base64
import os
from functools import lru_cache

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"
LOCALE = "pl-PL"


def make_config() -> speechsdk.SpeechConfig:
    return speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )


@lru_cache(maxsize=1)
def get_voices() -> dict[str, str]:
    """Pobiera z usługi listę głosów dla języka polskiego.

    @lru_cache zapamiętuje wynik: pytamy usługę tylko raz, przy pierwszym
    wejściu na stronę, a nie przy każdym odświeżeniu.
    """
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    result = synthesizer.get_voices_async(LOCALE).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        raise RuntimeError(result.error_details)
    gender = {"Female": "kobieta", "Male": "mężczyzna"}
    return {
        v.short_name: f"{v.local_name} ({gender.get(v.gender.name, v.gender.name)})"
        for v in result.voices
    }


def synthesize(text: str, voice: str) -> bytes:
    """Zamienia tekst na mowę wybranym głosem i zwraca plik WAV jako bajty."""
    speech_config = make_config()
    speech_config.speech_synthesis_voice_name = voice
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    voices = get_voices()
    text = ""
    voice = DEFAULT_VOICE
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        if voice not in voices:
            voice = DEFAULT_VOICE
        wav = synthesize(text, voice)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, voice=voice, voices=voices, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
