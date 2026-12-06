"""Wypisuje głosy dostępne w usłudze Speech dla języka polskiego (pl-PL)."""
import os
import sys

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

speech_key = os.getenv("SPEECH_KEY")
speech_endpoint = os.getenv("SPEECH_ENDPOINT")
if not speech_key or not speech_endpoint:
    sys.exit("Brak SPEECH_KEY lub SPEECH_ENDPOINT. Uzupełnij plik .env.")

speech_config = speechsdk.SpeechConfig(subscription=speech_key, endpoint=speech_endpoint)
# audio_config=None: niczego nie odtwarzamy, pytamy tylko o listę głosów.
synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)

result = synthesizer.get_voices_async("pl-PL").get()

if result.reason == speechsdk.ResultReason.VoicesListRetrieved:
    for v in result.voices:
        print(f"{v.short_name:40} {v.gender.name:8} {v.local_name}")
else:
    print(f"Nie udało się pobrać listy głosów: {result.error_details}")
