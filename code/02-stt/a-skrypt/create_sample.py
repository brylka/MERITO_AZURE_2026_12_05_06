"""Tworzy plik probka.wav z kilkoma zdaniami – materiał do testów rozpoznawania mowy.

Używamy syntezy mowy z modułu 01, więc nie potrzebujesz mikrofonu.
"""
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

TEXT = (
    "Dzień dobry. Nazywam się Agnieszka i jestem głosem z usługi Azure. "
    "Za chwilę zamienimy to nagranie z powrotem na tekst. "
    "Ciekawe, czy rozpoznawanie mowy poradzi sobie z polskimi znakami: zażółć gęślą jaźń."
)

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
speech_config.speech_synthesis_voice_name = "pl-PL-AgnieszkaNeural"
audio_config = speechsdk.audio.AudioOutputConfig(filename="probka.wav")

synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
result = synthesizer.speak_text_async(TEXT).get()

if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
    print("Utworzono probka.wav")
else:
    print(f"Błąd: {result.cancellation_details.error_details}")
