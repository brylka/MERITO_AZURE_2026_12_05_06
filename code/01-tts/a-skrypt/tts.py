"""Zamiana tekstu na mowę (TTS) w Azure AI Speech.

Skrypt pyta o tekst, wysyła go do usługi Speech i zapisuje odpowiedź
jako plik WAV. Na podstawie szybkiego startu z dokumentacji Microsoft:
https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/get-started-text-to-speech?pivots=programming-language-python
"""
import os
import sys
from datetime import datetime

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

# Wczytaj zmienne z pliku .env (SPEECH_KEY, SPEECH_ENDPOINT, TTS_VOICE).
load_dotenv()

speech_key = os.getenv("SPEECH_KEY")
speech_endpoint = os.getenv("SPEECH_ENDPOINT")
voice = os.getenv("TTS_VOICE", "pl-PL-AgnieszkaNeural")

if not speech_key or not speech_endpoint:
    sys.exit("Brak SPEECH_KEY lub SPEECH_ENDPOINT. Uzupełnij plik .env.")

# Konfiguracja połączenia z usługą i wybór głosu.
speech_config = speechsdk.SpeechConfig(subscription=speech_key, endpoint=speech_endpoint)
speech_config.speech_synthesis_voice_name = voice

# Wynik zapisujemy do pliku WAV zamiast odtwarzać na głośniku.
file_name = datetime.now().strftime("mowa-%Y%m%d-%H%M%S.wav")
audio_config = speechsdk.audio.AudioOutputConfig(filename=file_name)

synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)

text = input("Wpisz tekst do przeczytania > ")
result = synthesizer.speak_text_async(text).get()

if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
    print(f"Gotowe! Głos: {voice}. Plik: {file_name} ({len(result.audio_data)} bajtów)")
elif result.reason == speechsdk.ResultReason.Canceled:
    details = result.cancellation_details
    print(f"Synteza anulowana: {details.reason}")
    if details.reason == speechsdk.CancellationReason.Error:
        print(f"Szczegóły błędu: {details.error_details}")
        print("Sprawdź klucz i endpoint w pliku .env.")
