# 04. Czatbot głosowy

*Opracował: Bartosz Bryniarski*

**Cel:** połączyć rozpoznawanie mowy, model językowy i syntezę mowy w jedną aplikację: mówisz do mikrofonu, a czatbot odpowiada głosem.
**Czas:** ~60 min. **Wymagania:** moduły [01 (TTS)](01-tts.md), [02 (STT)](02-stt.md) i [03 (LLM)](03-llm.md).

**Efekty uczenia się.** Po ukończeniu modułu:
- łączysz rozpoznawanie mowy, model językowy i syntezę mowy w jeden przepływ,
- opisujesz format danych na każdym etapie przepływu,
- dostosowujesz prompt systemowy do rozmowy głosowej,
- mierzysz czas poszczególnych etapów i wskazujesz najwolniejszy,
- obsługujesz błąd jednego etapu tak, żeby użytkownik dostał jak najwięcej (np. tekst bez dźwięku).

W tym module nie ma nowych usług ani nowych zasobów w Azure. Składamy w całość kod, który już działa:

| Element | Skąd |
|---|---|
| nagrywanie WAV w przeglądarce (`wav-recorder.js`, `recorder-worklet.js`) | moduł 02, krok B2 |
| rozpoznawanie mowy `recognize()` | moduł 02, krok B2 |
| model językowy `ask()` z pliku `llm.py` (Azure OpenAI lub Gemini) | moduł 03, część C i D |
| historia rozmowy na serwerze (sesja) | moduł 03, krok C3 |
| synteza mowy `synthesize()` | moduł 01, część B |

Kod jest w folderze [`code/04-czatbot-glosowy/`](code/04-czatbot-glosowy/).

## Przepływ danych

```mermaid
sequenceDiagram
    autonumber
    actor U as Użytkownik
    participant B as Przeglądarka
    participant F as Flask (/api/voice-chat)
    participant S as Azure AI Speech
    participant L as Model językowy<br/>(Azure OpenAI / Gemini)

    U->>B: mówi do mikrofonu
    Note over B: AudioWorklet: próbki float 48 kHz<br/>→ WAV 16 kHz, mono, 16 bit
    B->>F: POST, treść: plik WAV (audio/wav)
    F->>S: próbki PCM (PushAudioInputStream)
    S-->>F: tekst pytania (pl-PL)
    Note over F: historia rozmowy z sesji<br/>+ prompt systemowy
    F->>L: lista wiadomości (JSON)
    L-->>F: tekst odpowiedzi
    F->>S: tekst odpowiedzi + głos (TTS_VOICE)
    S-->>F: WAV 16 kHz (bajty)
    F-->>B: JSON: pytanie, odpowiedź, audio (base64), czasy
    B->>U: odtwarza odpowiedź (element audio)
```

| Etap | Wejście | Wyjście | Format |
|---|---|---|---|
| Nagrywanie (przeglądarka) | mikrofon | plik WAV | 16 kHz, mono, 16 bit PCM |
| STT (Azure AI Speech) | próbki PCM | tekst | `str`, język `pl-PL` |
| LLM | lista wiadomości | tekst | `list[dict]` → `str` |
| TTS (Azure AI Speech) | tekst | plik WAV | 16 kHz, mono, 16 bit PCM |
| Odpowiedź serwera | – | JSON | WAV zakodowany w base64 |

| Folder | Co robi | Opis |
|---|---|---|
| `krok1-glos-do-czatu` | mowa → tekst → model, odpowiedź tekstem | krok 3 |
| `krok2-odpowiedz-glosem` | jak wyżej, plus odpowiedź czytana na głos | krok 4 |

## Krok 1. Przygotuj folder i pakiety

Utwórz folder `04-czatbot-glosowy` i zainstaluj pakiety ze wszystkich poprzednich modułów.

Plik **`04-czatbot-glosowy/requirements.txt`**:

```text
azure-cognitiveservices-speech==1.53.1
openai==3.63.0
google-genai==3.7.0
python-dotenv==1.2.4
flask==3.1.3
```

```powershell
mkdir 04-czatbot-glosowy
cd 04-czatbot-glosowy
pip install -r requirements.txt
```

W pliku `.env` muszą być już zmienne z modułów 00–03: `SPEECH_KEY`, `SPEECH_ENDPOINT`, `TTS_VOICE`, `LLM_PROVIDER`, klucze wybranego dostawcy modelu i `FLASK_SECRET_KEY`. Wzór: [`code/.env.example`](code/.env.example).

## Krok 2. Zbierz kod mowy w `speech_service.py`

Rozpoznawanie i syntezę mowy przenosimy do jednego pliku, tak jak w module 03 zrobiliśmy z modelem w `llm.py`. Funkcje `read_wav()`, `recognize()` i `synthesize()` są takie same jak w modułach 01 i 02. Dodaliśmy tylko wspólną funkcję `make_config()`, a głos odczytujemy z `TTS_VOICE`.

Plik **`krok1-glos-do-czatu/speech_service.py`**:

```python
"""Usługa Azure AI Speech: rozpoznawanie mowy (STT) i synteza mowy (TTS).

Kod pochodzi z modułów 01 (TTS) i 02 (STT), zebrany w jednym pliku.
"""
import io
import os
import threading
import wave

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

# Format, którego oczekuje rozpoznawanie mowy: 16 kHz, 16 bitów, 1 kanał (mono).
SAMPLE_RATE = 16000
SAMPLE_WIDTH = 2  # bajty, czyli 16 bitów
CHANNELS = 1


def make_config() -> speechsdk.SpeechConfig:
    return speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )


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
    """Rozpoznaje polską mowę z próbek PCM (rozpoznawanie ciągłe, całe nagranie)."""
    speech_config = make_config()
    speech_config.speech_recognition_language = "pl-PL"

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


def synthesize(text: str) -> bytes:
    """Zamienia tekst na mowę głosem z TTS_VOICE i zwraca plik WAV jako bajty."""
    speech_config = make_config()
    speech_config.speech_synthesis_voice_name = os.getenv("TTS_VOICE", "pl-PL-AgnieszkaNeural")
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data
```

Skopiuj też do folderu kroku:
- `llm.py` z modułu 03 (`03-llm/c-flask/krok3-historia-serwer/llm.py`),
- folder `static/` z plikami `wav-recorder.js` i `recorder-worklet.js` z modułu 02 (`02-stt/b-flask/krok2-mikrofon/static/`).

```powershell
mkdir krok1-glos-do-czatu
copy ..\03-llm\c-flask\krok3-historia-serwer\llm.py krok1-glos-do-czatu\
xcopy ..\02-stt\b-flask\krok2-mikrofon\static krok1-glos-do-czatu\static\
```

Struktura folderu:

```text
krok1-glos-do-czatu/
├── app.py
├── llm.py              ← z modułu 03
├── speech_service.py
├── static/
│   ├── recorder-worklet.js   ← z modułu 02
│   └── wav-recorder.js       ← z modułu 02
└── templates/
    └── index.html
```

## Krok 3. Głos do czatu (STT → LLM)

Jeden adres `/api/voice-chat` robi wszystko po kolei: rozpoznaje mowę, dokleja pytanie do historii i pyta model. Każdy etap mierzymy (`time.perf_counter()`), żeby zobaczyć, ile trwa.

Zwróć uwagę na **prompt systemowy**. Jest inny niż w module 03, bo:
- odpowiedź będzie czytana na głos, więc ma być krótka i bez list, pogrubień czy emoji (synteza mowy przeczytałaby gwiazdki albo nazwy emoji),
- pytanie pochodzi z rozpoznawania mowy i może zawierać błędy, więc model ma się domyślić, o co chodziło.

Jeśli rozpoznawanie zwróci pusty tekst (cisza, szum), nie pytamy modelu: zwracamy komunikat i nie płacimy za tokeny.

Plik **`krok1-glos-do-czatu/app.py`**:

```python
"""Krok 1: mówisz do mikrofonu, model odpowiada tekstem (STT -> LLM)."""
import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from llm import ask
from speech_service import read_wav, recognize

load_dotenv()

# Odpowiedzi będą czytane na głos (krok 2), więc prosimy o krótki, mówiony styl.
SYSTEM_PROMPT = (
    "Jesteś Merit, głosowym asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 2-3 zdania), językiem mówionym. "
    "Nie używasz list, nagłówków, pogrubień, emoji ani linków, bo odpowiedź będzie czytana na głos. "
    "Pytanie pochodzi z rozpoznawania mowy, więc może zawierać błędy: domyśl się, o co chodzi. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz."
)
MAX_HISTORY = 10

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # maks. 10 MB nagrania
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Historie rozmów w pamięci serwera (jak w module 03, krok C3).
conversations: dict[str, list[dict]] = {}


def get_history() -> list[dict]:
    conversation_id = session.get("conversation_id")
    if conversation_id not in conversations:
        conversation_id = str(uuid.uuid4())
        session["conversation_id"] = conversation_id
        conversations[conversation_id] = []
    return conversations[conversation_id]


@app.route("/")
def index():
    return render_template("index.html", history=get_history())


@app.route("/api/voice-chat", methods=["POST"])
def voice_chat():
    timings = {}  # ile milisekund trwał każdy etap

    # 1. Mowa -> tekst (Azure AI Speech)
    start = time.perf_counter()
    try:
        question = recognize(read_wav(request.get_data()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except RuntimeError as exc:
        return jsonify(error=f"Rozpoznawanie mowy: {exc}"), 502
    timings["stt"] = round((time.perf_counter() - start) * 1000)

    if not question:
        return jsonify(error="Nie rozpoznano mowy. Spróbuj powiedzieć coś wyraźniej."), 400

    # 2. Tekst -> odpowiedź modelu (z historią rozmowy)
    history = get_history()
    history.append({"role": "user", "content": question})
    del history[:-MAX_HISTORY]
    start = time.perf_counter()
    try:
        answer = ask([{"role": "system", "content": SYSTEM_PROMPT}] + history)
    except Exception:
        history.pop()
        raise
    timings["llm"] = round((time.perf_counter() - start) * 1000)
    history.append({"role": "assistant", "content": answer})

    return jsonify(question=question, answer=answer, timings=timings)


@app.route("/api/reset", methods=["POST"])
def reset():
    conversations.pop(session.pop("conversation_id", None), None)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok1-glos-do-czatu/templates/index.html`** – nagrywanie jak w module 02, wyświetlanie rozmowy jak w module 03:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Czatbot głosowy Merit</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        #chat { border: 1px solid #ccc; border-radius: 6px; padding: 1rem; min-height: 200px; }
        .user { text-align: right; color: #0b5394; }
        .assistant { background: #f2f2f2; padding: 0.5rem; border-radius: 6px; }
        .error { color: #b00020; }
        .controls { display: flex; gap: 0.5rem; margin-top: 1rem; }
        button { font-size: 18px; padding: 0.4rem 1rem; }
        #timings { color: #666; font-size: 15px; }
    </style>
</head>
<body>
    <h1>Czatbot głosowy Merit</h1>

    <div id="chat">
        {% for message in history %}
            <p class="{{ message.role }}">{{ message.content }}</p>
        {% endfor %}
    </div>
    <div class="controls">
        <button id="recordButton">🎤 Mów</button>
        <button id="stopButton" disabled>⏹ Wyślij</button>
        <button id="resetButton">Nowa rozmowa</button>
    </div>
    <p id="status">Kliknij „Mów” i zadaj pytanie po polsku.</p>
    <p id="timings"></p>

    <script src="/static/wav-recorder.js"></script>
    <script>
        const chat = document.getElementById("chat");
        const recordButton = document.getElementById("recordButton");
        const stopButton = document.getElementById("stopButton");
        const statusText = document.getElementById("status");
        const timingsText = document.getElementById("timings");

        const recorder = new WavRecorder();
        let stream = null;

        function show(role, text) {
            const p = document.createElement("p");
            p.className = role;
            p.textContent = text;
            chat.appendChild(p);
        }

        function setStatus(text, isError = false) {
            statusText.textContent = text;
            statusText.className = isError ? "error" : "";
        }

        recordButton.onclick = async () => {
            try {
                stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            } catch (err) {
                setStatus("Brak dostępu do mikrofonu: " + err.message, true);
                return;
            }
            await recorder.start(stream);
            recordButton.disabled = true;
            stopButton.disabled = false;
            setStatus("Słucham... mów teraz.");
        };

        stopButton.onclick = async () => {
            stopButton.disabled = true;
            const wav = await recorder.stop();
            stream.getTracks().forEach((track) => track.stop()); // wyłącza mikrofon
            setStatus("Rozpoznaję mowę i myślę nad odpowiedzią...");

            try {
                const response = await fetch("/api/voice-chat", {
                    method: "POST",
                    headers: { "Content-Type": "audio/wav" },
                    body: wav,
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.error);

                show("user", data.question);
                show("assistant", data.answer);
                setStatus("Gotowe. Kliknij „Mów”, żeby zadać kolejne pytanie.");
                timingsText.textContent =
                    `Czas: rozpoznawanie mowy ${data.timings.stt} ms, model ${data.timings.llm} ms`;
            } catch (err) {
                setStatus("Błąd: " + err.message, true);
            }
            recordButton.disabled = false;
        };

        document.getElementById("resetButton").onclick = async () => {
            await fetch("/api/reset", { method: "POST" });
            chat.innerHTML = "";
            timingsText.textContent = "";
            setStatus("Nowa rozmowa. Kliknij „Mów”.");
        };
    </script>
</body>
</html>
```

```powershell
cd krok1-glos-do-czatu
python app.py
```

Otwórz **http://127.0.0.1:5000**.

![Krok 1 – strona przed rozmową](img/04-czatbot-glosowy/01-krok1-start.png)

Kliknij **Mów**, powiedz *Nazywam się …*, kliknij **Wyślij**. Potem zapytaj *Jak się nazywam?*.

![Krok 1 – rozmowa głosowa z odpowiedzią tekstem](img/04-czatbot-glosowy/02-krok1-rozmowa.png)

> **Sprawdź:**
> - pod rozmową widać czasy: rozpoznawanie mowy około 1,5 s, model poniżej 1 s,
> - model pamięta imię z poprzedniego pytania.
>
> Ciekawostka: rozpoznawanie mowy czasem zapisuje nazwisko małą literą (np. *„Bartosz bryniarski”*), a model w odpowiedzi poprawia je na wielką literę. Model językowy potrafi „naprawiać” drobne błędy rozpoznawania.

## Krok 4. Odpowiedź głosem (STT → LLM → TTS)

Ostatni element: odpowiedź modelu zamieniamy na mowę i odsyłamy razem z tekstem. Plik WAV kodujemy w **base64** (jak w module 01), bo JSON przenosi tylko tekst. W przeglądarce ustawiamy go jako źródło `<audio>` w postaci adresu `data:audio/wav;base64,...` i odtwarzamy.

Jeśli synteza mowy się nie uda, i tak zwracamy tekst odpowiedzi: użytkownik ją przeczyta, zamiast dostać sam błąd.

Utwórz folder `krok2-odpowiedz-glosem` z tymi samymi plikami `llm.py`, `speech_service.py` i `static/` co w kroku 1.

Plik **`krok2-odpowiedz-glosem/app.py`** – różnice względem kroku 1: import `base64` i `synthesize`, etap 3 na końcu funkcji `voice_chat()`:

```python
"""Krok 2: pełny czatbot głosowy (STT -> LLM -> TTS)."""
import base64
import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from llm import ask
from speech_service import read_wav, recognize, synthesize

load_dotenv()

# Odpowiedzi są czytane na głos, więc prosimy o krótki, mówiony styl.
SYSTEM_PROMPT = (
    "Jesteś Merit, głosowym asystentem studentów uczelni Merito. "
    "Odpowiadasz po polsku, krótko (najwyżej 2-3 zdania), językiem mówionym. "
    "Nie używasz list, nagłówków, pogrubień, emoji ani linków, bo odpowiedź będzie czytana na głos. "
    "Pytanie pochodzi z rozpoznawania mowy, więc może zawierać błędy: domyśl się, o co chodzi. "
    "Zwracasz się do rozmówcy po imieniu, jeśli je znasz."
)
MAX_HISTORY = 10

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # maks. 10 MB nagrania
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# Historie rozmów w pamięci serwera (jak w module 03, krok C3).
conversations: dict[str, list[dict]] = {}


def get_history() -> list[dict]:
    conversation_id = session.get("conversation_id")
    if conversation_id not in conversations:
        conversation_id = str(uuid.uuid4())
        session["conversation_id"] = conversation_id
        conversations[conversation_id] = []
    return conversations[conversation_id]


@app.route("/")
def index():
    return render_template("index.html", history=get_history())


@app.route("/api/voice-chat", methods=["POST"])
def voice_chat():
    timings = {}  # ile milisekund trwał każdy etap

    # 1. Mowa -> tekst (Azure AI Speech)
    start = time.perf_counter()
    try:
        question = recognize(read_wav(request.get_data()))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except RuntimeError as exc:
        return jsonify(error=f"Rozpoznawanie mowy: {exc}"), 502
    timings["stt"] = round((time.perf_counter() - start) * 1000)

    if not question:
        return jsonify(error="Nie rozpoznano mowy. Spróbuj powiedzieć coś wyraźniej."), 400

    # 2. Tekst -> odpowiedź modelu (z historią rozmowy)
    history = get_history()
    history.append({"role": "user", "content": question})
    del history[:-MAX_HISTORY]
    start = time.perf_counter()
    try:
        answer = ask([{"role": "system", "content": SYSTEM_PROMPT}] + history)
    except Exception:
        history.pop()
        raise
    timings["llm"] = round((time.perf_counter() - start) * 1000)
    history.append({"role": "assistant", "content": answer})

    # 3. Odpowiedź -> mowa (Azure AI Speech)
    start = time.perf_counter()
    try:
        audio = synthesize(answer)
    except RuntimeError as exc:
        # Tekst odpowiedzi już mamy, więc zwracamy go mimo błędu syntezy.
        return jsonify(question=question, answer=answer, timings=timings,
                       error=f"Synteza mowy: {exc}")
    timings["tts"] = round((time.perf_counter() - start) * 1000)

    # Plik WAV wysyłamy w JSON jako tekst base64 (jak w module 01).
    audio_b64 = base64.b64encode(audio).decode("ascii")
    return jsonify(question=question, answer=answer, audio=audio_b64, timings=timings)


@app.route("/api/reset", methods=["POST"])
def reset():
    conversations.pop(session.pop("conversation_id", None), None)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok2-odpowiedz-glosem/templates/index.html`** – różnice: element `<audio id="player">`, odtwarzanie odpowiedzi i przerwanie czytania, gdy zaczynasz mówić:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Czatbot głosowy Merit</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        #chat { border: 1px solid #ccc; border-radius: 6px; padding: 1rem; min-height: 200px; }
        .user { text-align: right; color: #0b5394; }
        .assistant { background: #f2f2f2; padding: 0.5rem; border-radius: 6px; }
        .error { color: #b00020; }
        .controls { display: flex; gap: 0.5rem; margin-top: 1rem; }
        button { font-size: 18px; padding: 0.4rem 1rem; }
        #timings { color: #666; font-size: 15px; }
    </style>
</head>
<body>
    <h1>Czatbot głosowy Merit</h1>

    <div id="chat">
        {% for message in history %}
            <p class="{{ message.role }}">{{ message.content }}</p>
        {% endfor %}
    </div>
    <div class="controls">
        <button id="recordButton">🎤 Mów</button>
        <button id="stopButton" disabled>⏹ Wyślij</button>
        <button id="resetButton">Nowa rozmowa</button>
    </div>
    <p id="status">Kliknij „Mów” i zadaj pytanie po polsku.</p>
    <p id="timings"></p>
    <audio id="player"></audio>

    <script src="/static/wav-recorder.js"></script>
    <script>
        const chat = document.getElementById("chat");
        const recordButton = document.getElementById("recordButton");
        const stopButton = document.getElementById("stopButton");
        const statusText = document.getElementById("status");
        const timingsText = document.getElementById("timings");
        const player = document.getElementById("player");

        const recorder = new WavRecorder();
        let stream = null;

        function show(role, text) {
            const p = document.createElement("p");
            p.className = role;
            p.textContent = text;
            chat.appendChild(p);
        }

        function setStatus(text, isError = false) {
            statusText.textContent = text;
            statusText.className = isError ? "error" : "";
        }

        recordButton.onclick = async () => {
            player.pause(); // przerywamy czytanie poprzedniej odpowiedzi
            try {
                stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            } catch (err) {
                setStatus("Brak dostępu do mikrofonu: " + err.message, true);
                return;
            }
            await recorder.start(stream);
            recordButton.disabled = true;
            stopButton.disabled = false;
            setStatus("Słucham... mów teraz.");
        };

        stopButton.onclick = async () => {
            stopButton.disabled = true;
            const wav = await recorder.stop();
            stream.getTracks().forEach((track) => track.stop()); // wyłącza mikrofon
            setStatus("Rozpoznaję mowę i myślę nad odpowiedzią...");

            try {
                const response = await fetch("/api/voice-chat", {
                    method: "POST",
                    headers: { "Content-Type": "audio/wav" },
                    body: wav,
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.error);

                show("user", data.question);
                show("assistant", data.answer);
                timingsText.textContent =
                    `Czas: rozpoznawanie mowy ${data.timings.stt} ms, model ${data.timings.llm} ms` +
                    (data.timings.tts ? `, synteza mowy ${data.timings.tts} ms` : "");

                if (data.audio) {
                    // Odtwarzamy odpowiedź: WAV zakodowany w base64 jako adres "data:".
                    player.src = "data:audio/wav;base64," + data.audio;
                    setStatus("Mówię...");
                    await player.play();
                    player.onended = () => setStatus("Gotowe. Kliknij „Mów”, żeby zadać kolejne pytanie.");
                } else {
                    setStatus(data.error || "Gotowe.", Boolean(data.error));
                }
            } catch (err) {
                setStatus("Błąd: " + err.message, true);
            }
            recordButton.disabled = false;
        };

        document.getElementById("resetButton").onclick = async () => {
            await fetch("/api/reset", { method: "POST" });
            chat.innerHTML = "";
            timingsText.textContent = "";
            setStatus("Nowa rozmowa. Kliknij „Mów”.");
        };
    </script>
</body>
</html>
```

```powershell
cd ..\krok2-odpowiedz-glosem
python app.py
```

Włącz głośniki, otwórz **http://127.0.0.1:5000** i porozmawiaj z czatbotem.

![Krok 2 – czatbot odpowiada głosem](img/04-czatbot-glosowy/03-krok2-rozmowa.png)

> **Sprawdź:**
> - odpowiedź jest czytana na głos, a po jej zakończeniu status zmienia się na *Gotowe*,
> - czasy trzech etapów, przykładowo: rozpoznawanie mowy 1676 ms, model 738 ms, synteza mowy 777 ms. Od kliknięcia **Wyślij** do pierwszego dźwięku mijają więc około 3 sekundy.

> **Zmień model jedną linią.** Ustaw w `.env` `LLM_PROVIDER=gemini` i uruchom aplikację ponownie. Czatbot działa tak samo, a w kodzie nic się nie zmienia. Pamiętaj o limitach darmowego Gemini (moduł 03, część D).

## Dlaczego to trwa 3 sekundy?

Każdy etap czeka na poprzedni, a każdy to osobne zapytanie przez Internet do innej usługi. Najdłużej trwa rozpoznawanie mowy, bo cała wypowiedź jest wysyłana dopiero po kliknięciu **Wyślij**.

W profesjonalnych asystentach głosowych opóźnienie skraca się m.in.:
- **strumieniowaniem**: rozpoznawanie mowy działa już w trakcie mówienia, model odsyła odpowiedź po kawałku, a synteza zaczyna czytać pierwsze zdanie, zanim model skończy pisać,
- **modelami „mowa do mowy”**, które przyjmują i zwracają dźwięk bez etapu tekstu.

To temat na osobny projekt. Nasza wersja jest prostsza i łatwo w niej zobaczyć każdy etap.

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| *Nie rozpoznano mowy. Spróbuj powiedzieć coś wyraźniej.* | nagranie zbyt krótkie, ciche albo zły mikrofon | mów dłużej i bliżej mikrofonu, sprawdź mikrofon domyślny |
| *Brak dostępu do mikrofonu* | brak zgody albo strona nie jest `localhost`/`https` | jak w module 02 |
| *Rozpoznawanie mowy: …* (kod 502) | błąd usługi Speech, np. zły klucz | sprawdź `SPEECH_KEY` i `SPEECH_ENDPOINT` |
| Odpowiedź tekstem jest, ale bez dźwięku, status *Synteza mowy: …* | błąd syntezy, np. zły `TTS_VOICE` | sprawdź nazwę głosu skryptem `list_voices.py` z modułu 01 |
| Odpowiedź tekstem jest, dźwięku brak i nie ma błędu | wyciszona karta lub głośniki, przeglądarka zablokowała odtwarzanie | sprawdź głośność i ikonę dźwięku na karcie przeglądarki |
| Błąd serwera 500 przy pytaniu do modelu | błąd dostawcy modelu (klucz, limit) | zobacz komunikat w terminalu z Flaskiem i tabelę w module 03 |
| Czatbot czyta gwiazdki, myślniki lub nazwy emoji | model użył formatowania mimo promptu | doprecyzuj prompt systemowy |

## Zadanie

Dodaj wybór głosu do czatbota z kroku 4.

- Na stronie dodaj listę `<select>` z polskimi głosami (jak w module 01, krok B2 lub B3).
- Przeglądarka wysyła wybrany głos razem z nagraniem. Podpowiedź: dopisz go do adresu, np. `/api/voice-chat?voice=pl-PL-MarekNeural`, i odczytaj we Flasku przez `request.args`.
- Serwer akceptuje tylko głosy z listy (danym z przeglądarki nie ufamy), a funkcja `synthesize()` dostaje głos jako parametr.

Sprawdź w jednej rozmowie, że odpowiedzi są czytane dwoma różnymi głosami.

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Jakie dane i w jakim formacie przechodzą między etapami: przeglądarka → STT → model → TTS → przeglądarka?
2. Dlaczego prompt systemowy czatbota głosowego zabrania list, pogrubień i emoji?
3. Dlaczego nie pytamy modelu, gdy rozpoznawanie mowy zwróci pusty tekst?
4. Dlaczego dźwięk w odpowiedzi JSON jest zakodowany w base64?
5. Który etap trwa najdłużej i jak można skrócić czas oczekiwania na odpowiedź?

## Sprzątanie

Ten moduł nie tworzy nowych zasobów. Zasoby Speech i Azure OpenAI zostaw, bo w module 05 wdrożymy tę aplikację na App Service.

## Zadania dodatkowe

1. Pokaż w przeglądarce rozpoznany tekst pytania, zanim przyjdzie odpowiedź modelu. Podpowiedź: rozdziel `/api/voice-chat` na dwa adresy, `/api/recognize` i `/api/answer`.
2. Dodaj do promptu systemowego informacje o Twoim kierunku studiów (np. plan zajęć) i sprawdź, czy czatbot odpowiada na pytania o nie. To najprostsza wersja „wiedzy” asystenta.
3. Zmierz, o ile szybciej działa czatbot, gdy odpowiedzi są krótsze. Zmień w prompcie systemowym limit „2-3 zdania” na „jedno zdanie”.
