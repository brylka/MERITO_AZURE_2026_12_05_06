"""Rozpoznawanie mowy z pliku WAV – cały plik (rozpoznawanie ciągłe).

recognize_once kończy pracę na pierwszej pauzie. Rozpoznawanie ciągłe
działa do końca pliku i zwraca kolejne zdania przez zdarzenia (events).
Na podstawie: https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/how-to-recognize-speech?pivots=programming-language-python
"""
import os
import sys
import threading

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

file_name = sys.argv[1] if len(sys.argv) > 1 else "probka.wav"

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
speech_config.speech_recognition_language = "pl-PL"
audio_config = speechsdk.audio.AudioConfig(filename=file_name)
recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

sentences = []
done = threading.Event()  # "flaga" ustawiana, gdy rozpoznawanie się skończy


def on_recognized(evt: speechsdk.SpeechRecognitionEventArgs) -> None:
    """Wywoływane po każdym rozpoznanym fragmencie (zwykle zdaniu)."""
    if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
        print(f"  fragment: {evt.result.text}")
        sentences.append(evt.result.text)


def on_canceled(evt: speechsdk.SpeechRecognitionCanceledEventArgs) -> None:
    """Koniec pliku też zgłaszany jest jako "canceled" (powód: EndOfStream)."""
    if evt.cancellation_details.reason == speechsdk.CancellationReason.Error:
        print(f"Błąd: {evt.cancellation_details.error_details}")
    done.set()


# Podpinamy funkcje pod zdarzenia rozpoznawania.
recognizer.recognized.connect(on_recognized)
recognizer.canceled.connect(on_canceled)
recognizer.session_stopped.connect(lambda evt: done.set())

print(f"Rozpoznaję plik {file_name}...")
recognizer.start_continuous_recognition()
done.wait()  # czekamy, aż usługa przetworzy cały plik
recognizer.stop_continuous_recognition()

print(f"\nCały tekst: {' '.join(sentences)}")
