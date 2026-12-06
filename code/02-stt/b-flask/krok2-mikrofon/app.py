"""Krok 2: nagrywanie w przeglądarce, WAV wysyłany przez fetch, odpowiedź w JSON."""
import io
import os
import threading
import wave

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # maks. 10 MB na plik

# Format, którego oczekuje usługa: 16 kHz, 16 bitów, 1 kanał (mono).
SAMPLE_RATE = 16000
SAMPLE_WIDTH = 2  # bajty, czyli 16 bitów
CHANNELS = 1


def read_wav(data: bytes) -> bytes:
    """Sprawdza nagłówek WAV i zwraca same próbki dźwięku (PCM)."""
    try:
        with wave.open(io.BytesIO(data)) as wav:
            if (wav.getframerate(), wav.getsampwidth(), wav.getnchannels()) != (
                SAMPLE_RATE, SAMPLE_WIDTH, CHANNELS
            ):
                raise ValueError(
                    f"Plik ma format {wav.getframerate()} Hz, {wav.getsampwidth() * 8} bit, "
                    f"{wav.getnchannels()} kanał(y). Potrzebny jest WAV 16 kHz, 16 bit, mono."
                )
            return wav.readframes(wav.getnframes())
    except (wave.Error, EOFError):  # EOFError: plik pusty lub za krótki
        raise ValueError("To nie jest poprawny plik WAV (PCM).")


def recognize(pcm: bytes) -> str:
    """Rozpoznaje mowę z próbek PCM (rozpoznawanie ciągłe, cały plik)."""
    speech_config = speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )
    speech_config.speech_recognition_language = "pl-PL"

    # Strumień w pamięci zamiast pliku na dysku: wpychamy (push) do niego próbki.
    stream_format = speechsdk.audio.AudioStreamFormat(
        samples_per_second=SAMPLE_RATE, bits_per_sample=SAMPLE_WIDTH * 8, channels=CHANNELS
    )
    stream = speechsdk.audio.PushAudioInputStream(stream_format=stream_format)
    audio_config = speechsdk.audio.AudioConfig(stream=stream)
    recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

    sentences = []
    errors = []
    done = threading.Event()

    def on_recognized(evt):
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            sentences.append(evt.result.text)

    def on_canceled(evt):
        if evt.cancellation_details.reason == speechsdk.CancellationReason.Error:
            errors.append(evt.cancellation_details.error_details)
        done.set()

    recognizer.recognized.connect(on_recognized)
    recognizer.canceled.connect(on_canceled)
    recognizer.session_stopped.connect(lambda evt: done.set())

    recognizer.start_continuous_recognition()
    stream.write(pcm)
    stream.close()  # sygnał "koniec nagrania"
    done.wait(timeout=60)
    recognizer.stop_continuous_recognition()

    if errors:
        raise RuntimeError(errors[0])
    return " ".join(sentences)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recognize", methods=["POST"])
def api_recognize():
    """Przyjmuje surowy plik WAV w treści żądania i zwraca rozpoznany tekst jako JSON."""
    try:
        text = recognize(read_wav(request.get_data()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400  # 400 = błąd po stronie klienta (zły plik)
    except RuntimeError as exc:
        return jsonify(error=str(exc)), 502  # 502 = błąd usługi, z którą rozmawia serwer
    return jsonify(text=text)


if __name__ == "__main__":
    app.run(debug=True)
