# 02. STT – zamiana mowy na tekst

*Opracował: Bartosz Bryniarski*

**Cel:** rozpoznać polską mowę w Azure AI Speech: najpierw z pliku i mikrofonu w skrypcie, potem z mikrofonu w przeglądarce.
**Czas:** ~90 min. **Wymagania:** [moduł 00](00-przygotowanie.md) (zasób Speech, plik `.env`), [moduł 01](01-tts.md) (synteza mowy).

**Efekty uczenia się.** Po ukończeniu modułu:
- rozróżniasz rozpoznawanie jednorazowe i ciągłe i dobierasz je do zadania,
- rozpoznajesz polską mowę z pliku, z mikrofonu i ze strumienia w pamięci,
- wyjaśniasz, jakiego formatu audio oczekuje usługa i czemu nagranie z `MediaRecorder` się nie nadaje,
- nagrywasz dźwięk w przeglądarce i wysyłasz go na serwer przez `fetch`,
- projektujesz proste API, które zwraca JSON i właściwe kody błędów,
- oceniasz ograniczenia rozpoznawania mowy (nazwy własne, słowa obce).

Moduł ma dwie części:
- **A. Skrypt** – rozpoznawanie z pliku WAV (jedna wypowiedź i cały plik) oraz z mikrofonu.
- **B. Flask** – najpierw wysyłanie pliku formularzem, potem nagrywanie w przeglądarce.

Kod wszystkich kroków jest w folderze [`code/02-stt/`](code/02-stt/).

---

# Część A. Skrypt w Pythonie

## Krok 1. Znajdź przykład w dokumentacji

Punktem wyjścia jest szybki start Microsoft:
[Szybki start: rozpoznawanie i konwertowanie mowy na tekst (Python)](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/get-started-speech-to-text?pivots=programming-language-python)

Na górze strony wybierz zakładkę **Python**.

![Szybki start STT w dokumentacji Microsoft Learn](img/02-stt/01-docs-szybki-start-stt.png)

Przykład rozpoznaje mowę z mikrofonu. Zwróć uwagę na linię `speech_recognition_language="en-US"`. My zmienimy język na `pl-PL`.

![Kod przykładu – rozpoznawanie z mikrofonu](img/02-stt/02-docs-kod-mikrofon.png)

W sekcji *Uwagi* są dwie ważne informacje:
- `recognize_once_async` rozpoznaje **jedną wypowiedź**: do pierwszej dłuższej ciszy, maksymalnie kilkanaście–kilkadziesiąt sekund;
- żeby rozpoznać plik zamiast mikrofonu, wystarczy `AudioConfig(filename="plik.wav")`. Pliki skompresowane (np. MP4) wymagają dodatkowo biblioteki GStreamer. Do tego wrócimy w części B.

![Uwagi w dokumentacji: recognize_once i rozpoznawanie z pliku](img/02-stt/03-docs-uwagi-plik.png)

## Krok 2. Przygotuj folder i nagranie testowe

W folderze projektu (z aktywnym `.venv`) utwórz folder `02-stt/a-skrypt`. Pakiety są te same co w module 01.

Plik **`02-stt/a-skrypt/requirements.txt`**:

```text
azure-cognitiveservices-speech==1.53.1
python-dotenv==1.2.4
```

```powershell
mkdir 02-stt\a-skrypt
cd 02-stt\a-skrypt
pip install -r requirements.txt
```

Do testów potrzebujemy nagrania. Zamiast mówić do mikrofonu, wygenerujemy je syntezą mowy z modułu 01. Dzięki temu każdy ma ten sam plik i może porównać wyniki.

Plik **`create_sample.py`**:

```python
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
```

```powershell
python create_sample.py
```

```text
Utworzono probka.wav
```

> **Sprawdź:** w folderze jest `probka.wav` (ok. 16 s, WAV 16 kHz, mono, 16 bit). Odsłuchaj go.

## Krok 3. Rozpoznaj jedną wypowiedź z pliku

Plik **`recognize_file.py`** – przykład z dokumentacji z dwiema zmianami: plik zamiast mikrofonu i język polski.

```python
"""Rozpoznawanie mowy z pliku WAV – jedna wypowiedź (recognize_once).

Na podstawie szybkiego startu z dokumentacji Microsoft:
https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/get-started-speech-to-text?pivots=programming-language-python
"""
import os
import sys

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

file_name = sys.argv[1] if len(sys.argv) > 1 else "probka.wav"

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
# Bez tej linii usługa zakłada język angielski (en-US).
speech_config.speech_recognition_language = "pl-PL"

# Zamiast mikrofonu (use_default_microphone=True) podajemy plik WAV.
audio_config = speechsdk.audio.AudioConfig(filename=file_name)
recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)

print(f"Rozpoznaję plik {file_name}...")
result = recognizer.recognize_once_async().get()

if result.reason == speechsdk.ResultReason.RecognizedSpeech:
    print(f"Rozpoznano: {result.text}")
elif result.reason == speechsdk.ResultReason.NoMatch:
    print("Nie rozpoznano mowy.")
elif result.reason == speechsdk.ResultReason.Canceled:
    details = result.cancellation_details
    print(f"Rozpoznawanie anulowane: {details.reason}")
    if details.reason == speechsdk.CancellationReason.Error:
        print(f"Szczegóły błędu: {details.error_details}")
```

```powershell
python recognize_file.py
```

```text
Rozpoznaję plik probka.wav...
Rozpoznano: Dzień dobry.
```

> **Sprawdź:** skrypt zwrócił tylko **pierwsze zdanie**. To nie błąd: `recognize_once` kończy pracę na pierwszej pauzie.

## Krok 4. Rozpoznaj cały plik (rozpoznawanie ciągłe)

Żeby rozpoznać całe nagranie, używamy **rozpoznawania ciągłego**. Opis jest na stronie [Jak rozpoznawać mowę → Korzystanie z funkcji ciągłego rozpoznawania](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/how-to-recognize-speech?pivots=programming-language-python):

![Ciągłe rozpoznawanie w dokumentacji](img/02-stt/04-docs-ciagle-rozpoznawanie.png)

![Kod ciągłego rozpoznawania w dokumentacji](img/02-stt/05-docs-ciagle-kod.png)

Ciągłe rozpoznawanie działa inaczej niż wszystko, co do tej pory robiliśmy. Nie czekamy na jeden wynik, tylko **podpinamy funkcje pod zdarzenia** (*events*):
- `recognized` – wywoływane po każdym rozpoznanym fragmencie (zwykle zdaniu),
- `canceled` – błąd **albo koniec pliku** (powód `EndOfStream`),
- `session_stopped` – koniec sesji rozpoznawania.

Główny program czeka na `threading.Event`, czyli „flagę”, którą ustawia funkcja wywołana na końcu.

Plik **`recognize_file_continuous.py`**:

```python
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
```

```powershell
python recognize_file_continuous.py
```

```text
Rozpoznaję plik probka.wav...
  fragment: Dzień dobry.
  fragment: Nazywam się Agnieszka i Jestem głosem z usługi ażer.
  fragment: Za chwilę zamienimy to nagranie z powrotem na tekst.
  fragment: Ciekawe czy rozpoznawanie mowy poradzi sobie z polskimi znakami, zarzuć gęślą jaźni.

Cały tekst: Dzień dobry. Nazywam się Agnieszka i Jestem głosem z usługi ażer. Za chwilę zamienimy to nagranie z powrotem na tekst. Ciekawe czy rozpoznawanie mowy poradzi sobie z polskimi znakami, zarzuć gęślą jaźni.
```

> **Sprawdź:** tym razem rozpoznany jest cały plik. Porównaj wynik z tekstem w `create_sample.py`: „Azure” zamieniło się w „ażer”, a „zażółć gęślą jaźń” w „zarzuć gęślą jaźni”. Rozpoznawanie mowy **zawsze** popełnia błędy, szczególnie przy nazwach własnych i słowach obcych. Pamiętaj o tym w module 04, gdy tekst z STT trafi do modelu językowego.

## Krok 5. Rozpoznaj mowę z mikrofonu

Plik **`recognize_microphone.py`** – przykład z dokumentacji z językiem polskim:

```python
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
```

```powershell
python recognize_microphone.py
```

Gdy pojawi się napis *Mów do mikrofonu (jedno zdanie)...*, powiedz jedno zdanie po polsku.

> **Sprawdź:** skrypt wypisuje to, co powiedziałeś. Jeśli widzisz *Nie rozpoznano mowy*, sprawdź w ustawieniach dźwięku systemu, który mikrofon jest domyślny.

---

# Część B. Aplikacja Flask

| Krok | Folder | Co robi |
|---|---|---|
| 1 | `krok1-plik` | formularz z plikiem WAV, wynik na stronie |
| 2 | `krok2-mikrofon` | nagrywanie w przeglądarce, wysyłanie przez `fetch`, odpowiedź w JSON |

Plik **`02-stt/b-flask/requirements.txt`**:

```text
azure-cognitiveservices-speech==1.53.1
python-dotenv==1.2.4
flask==3.1.3
```

```powershell
cd ..\b-flask
pip install -r requirements.txt
```

## Krok B1. Wysyłanie pliku WAV formularzem

Zaczynamy od wysyłania gotowego pliku. Dwie nowe rzeczy względem części A:

- **Rozpoznawanie z pamięci zamiast z dysku.** Plik z formularza mamy jako bajty, więc zamiast `AudioConfig(filename=…)` używamy `PushAudioInputStream`: „strumienia”, do którego wpychamy (*push*) próbki dźwięku. Nie trzeba zapisywać pliku tymczasowego na serwerze.
- **Sprawdzanie formatu.** Usługa przez SDK oczekuje WAV **16 kHz, 16 bit, mono** (to ten sam format, który zwracała synteza w module 01). Moduł `wave` z biblioteki standardowej Pythona czyta nagłówek pliku. Jeśli format jest inny, zwracamy czytelny komunikat zamiast tajemniczego błędu z usługi.

Plik **`krok1-plik/app.py`**:

```python
"""Krok 1: wysyłamy plik WAV formularzem, serwer zamienia mowę na tekst."""
import io
import os
import threading
import wave

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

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


@app.route("/", methods=["GET", "POST"])
def index():
    text = None
    error = None
    if request.method == "POST":
        uploaded = request.files.get("audio")
        if not uploaded or not uploaded.filename:
            error = "Wybierz plik WAV."
        else:
            try:
                text = recognize(read_wav(uploaded.read())) or "(nie rozpoznano mowy)"
            except (ValueError, RuntimeError) as exc:
                error = str(exc)
    return render_template("index.html", text=text, error=error)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok1-plik/templates/index.html`**:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Mowa na tekst</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        input, button { font-size: 18px; margin-top: 0.5rem; }
        .error { color: #b00020; }
        .result { background: #f2f2f2; padding: 1rem; border-radius: 6px; }
    </style>
</head>
<body>
    <h1>Mowa na tekst (Azure Speech)</h1>

    <!-- enctype="multipart/form-data" jest wymagane, żeby formularz wysłał plik -->
    <form method="post" enctype="multipart/form-data">
        <label for="audio">Plik WAV (16 kHz, mono, 16 bit):</label><br>
        <input type="file" name="audio" id="audio" accept=".wav,audio/wav">
        <br>
        <button type="submit">Rozpoznaj</button>
    </form>

    {% if error %}
        <p class="error">{{ error }}</p>
    {% endif %}

    {% if text %}
        <h2>Rozpoznany tekst</h2>
        <p class="result">{{ text }}</p>
    {% endif %}
</body>
</html>
```

```powershell
cd krok1-plik
python app.py
```

Otwórz **http://127.0.0.1:5000**, wybierz `probka.wav` z części A i kliknij **Rozpoznaj**.

![Krok 1 – wybrany plik probka.wav](img/02-stt/07-flask-krok1-plik.png)

![Krok 1 – rozpoznany tekst](img/02-stt/08-flask-krok1-wynik.png)

> **Sprawdź:** tekst jest taki sam jak w skrypcie `recognize_file_continuous.py`. Spróbuj też wysłać plik, który nie jest WAV-em (np. `.txt`). Aplikacja powinna pokazać *To nie jest poprawny plik WAV (PCM).*, a nie stronę błędu.

## Krok B2. Nagrywanie w przeglądarce

Teraz nagrywamy mowę prosto w przeglądarce. Tu czeka na nas **pułapka formatu**.

### Pułapka: przeglądarka nie nagrywa WAV

Najprostszy sposób nagrywania w przeglądarce to `MediaRecorder`. Problem w tym, że MediaRecorder zapisuje dźwięk **skompresowany**. Sprawdziliśmy to w Chrome funkcją `MediaRecorder.isTypeSupported()`:

| Format | Obsługiwany przez MediaRecorder w Chrome |
|---|---|
| `audio/wav` | nie |
| `audio/webm;codecs=opus` | tak (domyślny) |
| `audio/mp4` | tak |
| `audio/ogg;codecs=opus` | nie |

Usługa Speech przez SDK oczekuje WAV PCM, a pliki skompresowane obsługuje tylko z biblioteką **GStreamer** (zrzut z kroku 1 części A). Można by konwertować webm do WAV na serwerze programem **ffmpeg**, ale **Azure App Service go domyślnie nie ma**, a w module 05 właśnie tam wdrożymy aplikację.

**Rozwiązanie:** zbieramy w przeglądarce **surowe próbki** dźwięku przez Web Audio API i sami budujemy plik WAV 16 kHz. Serwer dostaje od razu gotowy format i nie potrzebuje żadnych dodatkowych programów.

### Jak to działa

```mermaid
flowchart LR
    A[Mikrofon<br/>getUserMedia] --> B[AudioWorklet<br/>próbki float, 48 kHz]
    B --> C[downsample<br/>48 kHz → 16 kHz]
    C --> D[encodeWav<br/>nagłówek + int16]
    D --> E[fetch POST<br/>/api/recognize]
    E --> F[Flask<br/>PushAudioInputStream]
    F --> G[Azure Speech<br/>pl-PL]
    G --> H[JSON<br/>tekst]
```

1. `getUserMedia` daje dostęp do mikrofonu (przeglądarka pyta o zgodę).
2. **AudioWorklet** to mały program działający w osobnym wątku audio. Dostaje kolejne porcje próbek (liczby od −1 do 1) i odsyła je do strony.
3. Karta dźwiękowa pracuje zwykle z częstotliwością **48 kHz** (tyle zwraca `AudioContext.sampleRate` w naszym Chrome). Funkcja `downsample` zmniejsza ją do **16 kHz**, uśredniając po 3 próbki.
4. `encodeWav` dopisuje 44-bajtowy nagłówek WAV i zamienia próbki na liczby 16-bitowe.
5. Plik trafia do serwera przez `fetch`, bez formularza i bez przeładowania strony. Serwer odpowiada w formacie **JSON**.

Wzorzec AudioWorklet pochodzi z dokumentacji MDN: [AudioWorkletProcessor](https://developer.mozilla.org/en-US/docs/Web/API/AudioWorkletProcessor). Sekcja *Usage notes* opisuje dokładnie nasze kroki: klasa dziedzicząca po `AudioWorkletProcessor` z metodą `process()`, `registerProcessor()`, `addModule()` i `AudioWorkletNode`.

![Dokumentacja MDN – AudioWorkletProcessor](img/02-stt/06-mdn-audioworklet.png)

### Kod

Plik **`krok2-mikrofon/static/recorder-worklet.js`** – procesor audio:

```javascript
// AudioWorklet działa w osobnym wątku audio przeglądarki.
// process() dostaje kolejne porcje dźwięku (zwykle po 128 próbek)
// i odsyła je do strony głównej przez port.postMessage().
class RecorderProcessor extends AudioWorkletProcessor {
    process(inputs) {
        const channel = inputs[0][0]; // pierwsze wejście, pierwszy kanał (mono)
        if (channel) {
            this.port.postMessage(channel.slice(0)); // kopia, bo bufor jest używany ponownie
        }
        return true; // true = działaj dalej
    }
}

registerProcessor("recorder", RecorderProcessor);
```

Plik **`krok2-mikrofon/static/wav-recorder.js`** – nagrywanie, zmiana częstotliwości i kodowanie WAV:

```javascript
// Nagrywanie dźwięku w przeglądarce i kodowanie go do WAV 16 kHz, mono, 16 bit.
//
// Dlaczego nie MediaRecorder? MediaRecorder zapisuje dźwięk skompresowany
// (np. audio/webm z kodekiem Opus), a usługa Speech przez SDK oczekuje WAV PCM.
// Zamiast konwertować na serwerze (np. ffmpeg, którego App Service nie ma),
// zbieramy surowe próbki przez Web Audio API i sami budujemy plik WAV.

const TARGET_SAMPLE_RATE = 16000;

class WavRecorder {
    async start(stream) {
        // Kontekst audio pracuje z częstotliwością karty dźwiękowej (zwykle 44,1 lub 48 kHz).
        this.context = new AudioContext();
        await this.context.audioWorklet.addModule("/static/recorder-worklet.js");

        this.source = this.context.createMediaStreamSource(stream);
        this.node = new AudioWorkletNode(this.context, "recorder");
        this.chunks = [];
        this.node.port.onmessage = (event) => this.chunks.push(event.data);

        // mikrofon -> worklet -> głośniki (worklet nic nie wypuszcza, więc słychać ciszę)
        this.source.connect(this.node);
        this.node.connect(this.context.destination);
    }

    async stop() {
        this.source.disconnect();
        this.node.disconnect();
        const sourceRate = this.context.sampleRate;
        await this.context.close();

        const samples = mergeChunks(this.chunks);
        const resampled = downsample(samples, sourceRate, TARGET_SAMPLE_RATE);
        return encodeWav(resampled, TARGET_SAMPLE_RATE);
    }
}

// Skleja porcje (Float32Array) w jedną tablicę.
function mergeChunks(chunks) {
    const length = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
    const result = new Float32Array(length);
    let offset = 0;
    for (const chunk of chunks) {
        result.set(chunk, offset);
        offset += chunk.length;
    }
    return result;
}

// Zmniejsza częstotliwość próbkowania, np. z 48 000 do 16 000 Hz.
// Każda nowa próbka to średnia z kilku starych (prosty filtr, który ogranicza zniekształcenia).
function downsample(input, fromRate, toRate) {
    if (fromRate === toRate) {
        return input;
    }
    const ratio = fromRate / toRate;
    const output = new Float32Array(Math.floor(input.length / ratio));
    for (let i = 0; i < output.length; i++) {
        const start = Math.floor(i * ratio);
        const end = Math.min(Math.floor((i + 1) * ratio), input.length);
        let sum = 0;
        for (let j = start; j < end; j++) {
            sum += input[j];
        }
        output[i] = sum / (end - start);
    }
    return output;
}

// Buduje plik WAV: 44-bajtowy nagłówek + próbki jako liczby 16-bitowe.
function encodeWav(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);
    const writeText = (offset, text) => {
        for (let i = 0; i < text.length; i++) {
            view.setUint8(offset + i, text.charCodeAt(i));
        }
    };

    writeText(0, "RIFF");
    view.setUint32(4, 36 + samples.length * 2, true); // rozmiar pliku - 8
    writeText(8, "WAVE");
    writeText(12, "fmt ");
    view.setUint32(16, 16, true);             // rozmiar sekcji fmt
    view.setUint16(20, 1, true);              // format 1 = PCM
    view.setUint16(22, 1, true);              // 1 kanał (mono)
    view.setUint32(24, sampleRate, true);     // próbki na sekundę
    view.setUint32(28, sampleRate * 2, true); // bajty na sekundę
    view.setUint16(32, 2, true);              // bajty na próbkę
    view.setUint16(34, 16, true);             // bity na próbkę
    writeText(36, "data");
    view.setUint32(40, samples.length * 2, true);

    // Próbki z zakresu -1..1 (float) zamieniamy na -32768..32767 (int16).
    for (let i = 0; i < samples.length; i++) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
    return new Blob([view], { type: "audio/wav" });
}
```

Plik **`krok2-mikrofon/templates/index.html`** – przyciski, odtwarzacz nagrania i wysyłanie:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Mowa na tekst</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        button { font-size: 18px; padding: 0.4rem 1rem; }
        .error { color: #b00020; }
        .result { background: #f2f2f2; padding: 1rem; border-radius: 6px; min-height: 1.5em; }
    </style>
</head>
<body>
    <h1>Mowa na tekst (Azure Speech)</h1>

    <button id="recordButton">🎤 Nagrywaj</button>
    <button id="stopButton" disabled>⏹ Zatrzymaj</button>
    <p id="status">Kliknij „Nagrywaj” i powiedz coś po polsku.</p>

    <h2>Twoje nagranie</h2>
    <audio id="playback" controls></audio>

    <h2>Rozpoznany tekst</h2>
    <p id="result" class="result"></p>

    <script src="/static/wav-recorder.js"></script>
    <script>
        const recordButton = document.getElementById("recordButton");
        const stopButton = document.getElementById("stopButton");
        const statusText = document.getElementById("status");
        const playback = document.getElementById("playback");
        const result = document.getElementById("result");

        const recorder = new WavRecorder();
        let stream = null;

        recordButton.onclick = async () => {
            try {
                // Przeglądarka zapyta o zgodę na użycie mikrofonu.
                stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            } catch (err) {
                statusText.textContent = "Brak dostępu do mikrofonu: " + err.message;
                statusText.className = "error";
                return;
            }
            await recorder.start(stream);
            recordButton.disabled = true;
            stopButton.disabled = false;
            statusText.className = "";
            statusText.textContent = "Nagrywam... mów teraz.";
        };

        stopButton.onclick = async () => {
            stopButton.disabled = true;
            const wav = await recorder.stop();
            stream.getTracks().forEach((track) => track.stop()); // wyłącza mikrofon
            playback.src = URL.createObjectURL(wav);

            statusText.textContent = `Wysyłam ${Math.round(wav.size / 1024)} KB do rozpoznania...`;
            try {
                // Wysyłamy sam plik WAV (bez formularza) i dostajemy odpowiedź w JSON.
                const response = await fetch("/api/recognize", {
                    method: "POST",
                    headers: { "Content-Type": "audio/wav" },
                    body: wav,
                });
                const data = await response.json();
                if (!response.ok) {
                    throw new Error(data.error);
                }
                result.textContent = data.text || "(nie rozpoznano mowy)";
                statusText.textContent = "Gotowe.";
            } catch (err) {
                statusText.textContent = "Błąd: " + err.message;
                statusText.className = "error";
            }
            recordButton.disabled = false;
        };
    </script>
</body>
</html>
```

Plik **`krok2-mikrofon/app.py`** – funkcje `read_wav()` i `recognize()` są takie same jak w kroku 1. Zamiast formularza jest **API**: adres `/api/recognize` przyjmuje plik WAV w treści żądania i zwraca JSON. Kody odpowiedzi mówią, czyja to wina: `400` – zły plik od klienta, `502` – błąd usługi Azure.

```python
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
```

```powershell
cd ..\krok2-mikrofon
python app.py
```

Otwórz **http://127.0.0.1:5000**.

![Krok 2 – strona przed nagraniem](img/02-stt/09-flask-krok2-start.png)

Kliknij **Nagrywaj**, zezwól na użycie mikrofonu, powiedz coś i kliknij **Zatrzymaj**.

![Krok 2 – nagranie i rozpoznany tekst](img/02-stt/10-flask-krok2-wynik.png)

> **Sprawdź:**
> - pojawia się rozpoznany tekst,
> - w odtwarzaczu *Twoje nagranie* słychać Twój głos z normalną szybkością i wysokością. Jeśli głos jest przyspieszony albo „wiewiórczy”, coś jest nie tak z częstotliwością próbkowania.

> Mikrofon w przeglądarce działa tylko na stronach **bezpiecznych**: `https://` albo `localhost` / `127.0.0.1`. Po wdrożeniu na App Service (moduł 05) strona będzie miała HTTPS, więc nagrywanie też zadziała.

Zwróć uwagę na wynik z naszego testu: *„Nazywam się Bartosz bryniarski.”* Imię ma wielką literę, a nazwisko małą. Usługa nie zna tego nazwiska, więc nie wie, że to nazwa własna.

---

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| Rozpoznany tekst jest po angielsku albo bez sensu | brak `speech_recognition_language = "pl-PL"` | domyślny język to `en-US`, ustaw `pl-PL` |
| Skrypt zwraca tylko pierwsze zdanie | `recognize_once` kończy na pierwszej pauzie | użyj rozpoznawania ciągłego (krok 4) |
| `Nie rozpoznano mowy` z mikrofonu | zły mikrofon domyślny albo za cicho | sprawdź ustawienia dźwięku systemu |
| *Plik ma format 48000 Hz…* | WAV w innym formacie niż 16 kHz mono 16 bit | przekonwertuj plik albo nagraj go w kroku B2 |
| *To nie jest poprawny plik WAV (PCM)* | wysłany plik webm, mp3 itp. | wysyłaj WAV PCM (krok B2 robi to automatycznie) |
| *Brak dostępu do mikrofonu: Permission denied* | odmówiono zgody na mikrofon | kliknij ikonę kłódki/mikrofonu przy adresie strony i zezwól |
| *Brak dostępu do mikrofonu* na stronie `http://` z innym adresem niż localhost | mikrofon wymaga bezpiecznej strony | używaj `127.0.0.1`/`localhost` lub `https://` |
| Nic się nie dzieje po kliknięciu, w konsoli przeglądarki błąd `addModule` | brak pliku `static/recorder-worklet.js` | sprawdź strukturę folderu `static/` |

## Zadanie

Rozpoznawanie mowy myli nazwy własne: w naszym teście „Azure” wychodziło jako „ażer”, a nazwisko było zapisane małą literą. Dodaj [listę fraz](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/improve-accuracy-phrase-list?pivots=programming-language-python) do funkcji `recognize()` w aplikacji z kroku B2. Frazy dodaje się po utworzeniu `recognizer`, a przed rozpoczęciem rozpoznawania:

```python
phrase_list = speechsdk.PhraseListGrammar.from_recognizer(recognizer)
phrase_list.addPhrase("Azure")
```

Dodaj do listy swoje nazwisko i co najmniej dwie inne frazy, które usługa u Ciebie myli.

Porównaj wynik dla tego samego zdania przed dodaniem listy fraz i po nim. Czy lista pomogła i przy których słowach? W naszym teście lista fraz poprawiła „zażółć gęślą jaźń”, ale nie „Azure”.

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Czym różni się `recognize_once_async()` od rozpoznawania ciągłego? Kiedy wybierzesz które?
2. Dlaczego nie wysyłamy do usługi nagrania z `MediaRecorder`?
3. Dlaczego plik WAV budujemy w przeglądarce, a nie konwertujemy nagrania programem ffmpeg na serwerze?
4. Co oznaczają kody `400` i `502` zwracane przez `/api/recognize` i po co je rozróżniać?
5. Dlaczego mikrofon działa na `127.0.0.1` i na stronach `https://`, a nie na dowolnej stronie `http://`?

## Sprzątanie

Ten moduł nie tworzy nowych zasobów. Zasób Speech z modułu 00 zostaw, bo przyda się w module 04. Pliki `*.wav` możesz usunąć. I tak nie trafią do repozytorium, bo są w `.gitignore`.

## Zadania dodatkowe

1. Dodaj listę fraz z sekcji *Zadanie* także do skryptu `recognize_file_continuous.py` (część A) i porównaj wynik dla pliku `probka.wav`.
2. Dodaj w kroku B2 licznik czasu nagrywania i automatyczne zatrzymanie po 30 sekundach.
3. Pokaż w kroku B2, ile trwało rozpoznawanie (zmierz czas od wysłania do odpowiedzi w JavaScript).
4. Sprawdź, co zwraca `/api/recognize`, gdy wyślesz pusty plik WAV (sama cisza). Jak lepiej pokazać to użytkownikowi?
