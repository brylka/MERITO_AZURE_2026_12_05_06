"""Krok 5: do szybkości dochodzi wysokość głosu (pitch), też przez SSML."""
import base64
import os
from functools import lru_cache
from xml.sax.saxutils import escape, quoteattr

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
    """Pobiera z usługi listę głosów dla języka polskiego (raz, potem z pamięci)."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    result = synthesizer.get_voices_async(LOCALE).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        raise RuntimeError(result.error_details)
    gender = {"Female": "kobieta", "Male": "mężczyzna"}
    return {
        v.short_name: f"{v.local_name} ({gender.get(v.gender.name, v.gender.name)})"
        for v in result.voices
    }


def build_ssml(text: str, voice: str, rate: int, pitch: int) -> str:
    """Buduje dokument SSML: głos + szybkość i wysokość w procentach (np. +20%).

    escape() zamienia znaki specjalne XML (<, >, &) w tekście użytkownika,
    żeby nie zepsuły dokumentu SSML.
    """
    return (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{LOCALE}">'
        f"<voice name={quoteattr(voice)}>"
        f'<prosody rate="{rate:+d}%" pitch="{pitch:+d}%">{escape(text)}</prosody>'
        "</voice></speak>"
    )


def synthesize(text: str, voice: str, rate: int, pitch: int) -> bytes:
    """Zamienia tekst na mowę (przez SSML) i zwraca plik WAV jako bajty."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    # Głos jest teraz w SSML, więc nie ustawiamy go w speech_config.
    result = synthesizer.speak_ssml_async(build_ssml(text, voice, rate, pitch)).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    voices = get_voices()
    text = ""
    voice = DEFAULT_VOICE
    rate = 0
    pitch = 0
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        if voice not in voices:
            voice = DEFAULT_VOICE
        # Zakres -50%..+50% mieści się w dozwolonym przedziale usługi (0,5x-2x).
        rate = max(-50, min(50, request.form.get("rate", 0, type=int)))
        # Wysokość: dokumentacja podaje stałe wartości od x-low (-45%) do x-high (+45%).
        pitch = max(-40, min(40, request.form.get("pitch", 0, type=int)))
        wav = synthesize(text, voice, rate, pitch)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template(
        "index.html", text=text, voice=voice, voices=voices, rate=rate, pitch=pitch, audio_b64=audio_b64
    )


if __name__ == "__main__":
    app.run(debug=True)
