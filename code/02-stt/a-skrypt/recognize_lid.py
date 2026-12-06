"""Rozpoznawanie mowy z identyfikacją języka (LID): polski i angielski w jednym pliku.

Zamiast jednego języka (speech_recognition_language) podajemy listę języków
kandydujących. W trybie ciągłym (Continuous) usługa rozpoznaje język
każdego fragmentu osobno, więc język może się zmieniać w trakcie nagrania.
Na podstawie: https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/language-identification?pivots=programming-language-python
"""
import os
import sys
import threading

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

file_name = sys.argv[1] if len(sys.argv) > 1 else "probka-pl-en.wav"

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
# Tryb ciągły: język ustalany dla każdego fragmentu, a nie raz na początku nagrania.
speech_config.set_property(
    property_id=speechsdk.PropertyId.SpeechServiceConnection_LanguageIdMode, value="Continuous"
)
# Języki kandydujące: do 4 w trybie "na początku" (AtStart), do 10 w trybie ciągłym.
auto_detect_config = speechsdk.languageconfig.AutoDetectSourceLanguageConfig(
    languages=["pl-PL", "en-US"]
)

audio_config = speechsdk.audio.AudioConfig(filename=file_name)
recognizer = speechsdk.SpeechRecognizer(
    speech_config=speech_config,
    auto_detect_source_language_config=auto_detect_config,
    audio_config=audio_config,
)

done = threading.Event()


def on_recognized(evt: speechsdk.SpeechRecognitionEventArgs) -> None:
    if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
        language = speechsdk.AutoDetectSourceLanguageResult(evt.result).language
        print(f"  [{language}] {evt.result.text}")


def on_canceled(evt: speechsdk.SpeechRecognitionCanceledEventArgs) -> None:
    if evt.cancellation_details.reason == speechsdk.CancellationReason.Error:
        print(f"Błąd: {evt.cancellation_details.error_details}")
    done.set()


recognizer.recognized.connect(on_recognized)
recognizer.canceled.connect(on_canceled)
recognizer.session_stopped.connect(lambda evt: done.set())

print(f"Rozpoznaję plik {file_name} (pl-PL lub en-US)...")
recognizer.start_continuous_recognition()
done.wait()
recognizer.stop_continuous_recognition()
