"""Tworzy plik probka-pl-en.wav: zdania po polsku i po angielsku na przemian.

Materiał do testu identyfikacji języka (LID). Dwa głosy w jednym nagraniu
uzyskujemy przez SSML z kilkoma elementami <voice>.
"""
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

SSML = """
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pl-PL">
  <voice name="pl-PL-MarekNeural">
    Dzień dobry, dzisiaj wdrożymy naszą aplikację w chmurze.
  </voice>
  <voice name="en-US-AvaNeural">
    First, we will create a web app and connect it to our GitHub repository.
  </voice>
  <voice name="pl-PL-MarekNeural">
    Potem ustawimy klucze w zmiennych środowiskowych.
  </voice>
  <voice name="en-US-AvaNeural">
    Finally, we will check the logs to make sure everything works.
  </voice>
</speak>
"""

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
audio_config = speechsdk.audio.AudioOutputConfig(filename="probka-pl-en.wav")

synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
result = synthesizer.speak_ssml_async(SSML).get()

if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
    print("Utworzono probka-pl-en.wav")
else:
    print(f"Błąd: {result.cancellation_details.error_details}")
