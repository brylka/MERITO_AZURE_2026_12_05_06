"""Rozpoznawanie mowy z mikrofonu – mów po polsku, skrypt wypisuje tekst.

Kod z szybkiego startu Microsoft, z językiem pl-PL i kluczem z pliku .env:
https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/get-started-speech-to-text?pivots=programming-language-python
"""
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
speech_config.speech_recognition_language = "pl-PL"

# Domyślny mikrofon systemu (ten sam, który wybierasz w ustawieniach dźwięku).
audio_config = speechsdk.audio.AudioConfig(use_default_microphone=True)
recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

print("Mów do mikrofonu (jedno zdanie)...")
result = recognizer.recognize_once_async().get()

if result.reason == speechsdk.ResultReason.RecognizedSpeech:
    print(f"Rozpoznano: {result.text}")
elif result.reason == speechsdk.ResultReason.NoMatch:
    print("Nie rozpoznano mowy. Sprawdź, czy mikrofon działa i czy mówisz wystarczająco głośno.")
elif result.reason == speechsdk.ResultReason.Canceled:
    details = result.cancellation_details
    print(f"Rozpoznawanie anulowane: {details.reason}")
    if details.reason == speechsdk.CancellationReason.Error:
        print(f"Szczegóły błędu: {details.error_details}")
