# 01. TTS – zamiana tekstu na mowę

*Opracował: Bartosz Bryniarski*

**Cel:** zamienić tekst na mowę w Azure AI Speech, najpierw skryptem w Pythonie, potem w aplikacji Flask w przeglądarce.
**Czas:** ~90 min. **Wymagania:** [moduł 00](00-przygotowanie.md) (projekt, `.venv`, zasób Speech, plik `.env`).

**Efekty uczenia się.** Po ukończeniu modułu:
- korzystasz z dokumentacji Microsoft Learn jako punktu wyjścia do własnego kodu,
- zamieniasz tekst na mowę przez Azure Speech SDK, zapisując wynik do pliku i do pamięci,
- wybierasz głos i sterujesz wymową za pomocą SSML (szybkość, wysokość),
- budujesz aplikację Flask, która odtwarza wygenerowany dźwięk w przeglądarce,
- sprawdzasz dane z przeglądarki po stronie serwera i wyjaśniasz, czemu to konieczne.

> Portal Azure pokazujemy **po polsku**. Jeśli masz portal po angielsku, nazwy przycisków będą inne (np. *Utwórz* → *Create*), ale układ ekranów jest ten sam. Język zmienisz w ustawieniach portalu (ikona koła zębatego na górnym pasku).

Moduł ma dwie części:
- **A. Skrypt** – wpisujesz tekst w terminalu i dostajesz plik WAV.
- **B. Flask** – ta sama funkcja w przeglądarce, rozbudowywana w pięciu krokach.

Kod wszystkich kroków jest w folderze [`code/01-tts/`](code/01-tts/).

---

# Część A. Skrypt w Pythonie

Zasób Speech, klucz i plik `.env` przygotowałeś w [module 00](00-przygotowanie.md). Jeśli skrypt `check_setup.py` z modułu 00 kończy się komunikatem *Wszystko gotowe!*, możesz zaczynać.

## Krok 1. Znajdź przykład w dokumentacji

Nie piszemy kodu z pamięci. Punktem wyjścia jest oficjalny szybki start Microsoft:
[Szybki start: konwertowanie tekstu na mowę (Python)](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/get-started-text-to-speech?pivots=programming-language-python)

Na górze strony wybierz zakładkę **Python**.

![Szybki start TTS w dokumentacji Microsoft Learn](img/01-tts/01-docs-szybki-start.png)

Sekcja *Konfigurowanie środowiska* mówi, że przykład czyta dwie zmienne środowiskowe: `SPEECH_KEY` i `ENDPOINT`. Dokumentacja ustawia je poleceniem `setx`. My zamiast tego używamy pliku `.env` z modułu 00.

![Zmienne środowiskowe w dokumentacji](img/01-tts/02-docs-zmienne-srodowiskowe.png)

Sekcja *Tworzenie aplikacji* zawiera polecenie instalacji SDK i kod przykładu:

![Kod przykładu w dokumentacji](img/01-tts/03-docs-kod.png)

Przykład z dokumentacji odtwarza dźwięk na głośniku. W sekcji *Uwagi → Zapisywanie dźwięku w pliku* jest wariant, który zapisuje WAV. Z niego skorzystamy.

![Zapisywanie dźwięku w pliku – dokumentacja](img/01-tts/04-docs-zapis-do-pliku.png)

> W starszych materiałach w internecie zobaczysz `SpeechConfig(subscription=klucz, region="westeurope")`. To też działa. Aktualna dokumentacja używa **punktu końcowego** (`endpoint=`) i tej wersji się trzymamy.

## Krok 2. Przygotuj folder i zainstaluj SDK

W folderze projektu (tym z modułu 00, z aktywnym `.venv`) utwórz folder `01-tts/a-skrypt`.

Plik **`01-tts/a-skrypt/requirements.txt`**:

```text
azure-cognitiveservices-speech==1.53.1
python-dotenv==1.2.4
```

```powershell
mkdir 01-tts\a-skrypt
cd 01-tts\a-skrypt
pip install -r requirements.txt
```

Klucz i punkt końcowy skrypty wezmą z pliku `.env` w folderze głównym projektu (moduł 00, krok 7). `load_dotenv()` znajdzie go, przeszukując foldery nadrzędne.

## Krok 3. Sprawdź dostępne polskie głosy

Nazwy głosów zmieniają się z czasem, więc zamiast przepisywać je z internetu, zapytamy usługę.

Plik **`list_voices.py`**:

```python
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
```

```powershell
python list_voices.py
```

Wynik (grudzień 2026):

```text
pl-PL-AgnieszkaNeural                    Female   Agnieszka
pl-PL-MarekNeural                        Male     Marek
pl-PL-ZofiaNeural                        Female   Zofia
pl-PL-Agnieszka:DragonLatestNeural       Female   Agnieszka Dragon Latest
pl-PL-Grant:MAI-Voice-2.1-Flash          Male     Grant MAI-Voice-2.1-Flash
pl-PL-Harper:MAI-Voice-2.1-Flash         Female   Harper MAI-Voice-2.1-Flash
pl-PL-Grant:MAI-Voice-2.1                Male     Grant MAI-Voice-2.1
pl-PL-Harper:MAI-Voice-2.1               Female   Harper MAI-Voice-2.1
```

> **Sprawdź:** lista się wyświetla, czyli klucz i punkt końcowy są poprawne. Jeśli widzisz błąd, zajrzyj do sekcji *Typowe problemy*.

Pierwsze trzy to klasyczne głosy neuronowe. `Dragon` i `MAI-Voice` to nowsze modele: często brzmią naturalniej, ale mogą mieć inne ceny i dostępność w regionach.

## Krok 4. Zamień tekst na mowę

Plik **`tts.py`** – przykład z dokumentacji, zmieniony tak, żeby:
- czytał klucz z `.env`,
- używał polskiego głosu (z `.env` albo domyślnie Agnieszka),
- zapisywał wynik do pliku WAV z datą i godziną w nazwie.

```python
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
```

```powershell
python tts.py
```

```text
Wpisz tekst do przeczytania > Dzień dobry! Witamy na zajęciach z budowy aplikacji w Microsoft Azure na uczelni Merito.
Gotowe! Głos: pl-PL-AgnieszkaNeural. Plik: mowa-20261204-210704.wav (226846 bajtów)
```

Otwórz plik WAV dwuklikiem i posłuchaj. Żeby zmienić głos, zmień `TTS_VOICE` w `.env`, np. na `pl-PL-MarekNeural`.

> **Sprawdź:** w folderze jest plik `mowa-….wav`, który mówi Twój tekst po polsku.

> **Format pliku:** domyślnie usługa zwraca WAV **16 kHz, mono, 16-bit**. Zapamiętaj ten format, bo w module 02 (rozpoznawanie mowy) usługa będzie go oczekiwać **na wejściu**.

---

# Część B. Aplikacja Flask

Teraz ta sama funkcja w przeglądarce. Budujemy ją w pięciu krokach, a każdy krok to osobny, kompletny folder w `code/01-tts/b-flask/`:

| Krok | Folder | Co dochodzi |
|---|---|---|
| 1 | `krok1-tekst` | pole tekstowe i odtwarzacz, jeden głos |
| 2 | `krok2-wybor-glosu` | lista wyboru (`<select>`) z głosami wpisanymi w kodzie |
| 3 | `krok3-glosy-z-api` | lista głosów pobierana z usługi |
| 4 | `krok4-szybkosc-ssml` | suwak szybkości mowy, SSML |
| 5 | `krok5-wysokosc` | suwak wysokości głosu |

## Krok B0. Przygotuj folder

Wszystkie kroki korzystają z tego samego pliku `.env` w folderze głównym projektu (moduł 00).

```text
czatbot-azure/
├── .env                  ← klucz (NIE trafia do repo)
└── 01-tts/
    ├── a-skrypt/
    └── b-flask/
        ├── requirements.txt
        ├── krok1-tekst/
        │   ├── app.py
        │   └── templates/index.html
        ├── krok2-wybor-glosu/
        └── …
```

Plik **`01-tts/b-flask/requirements.txt`**:

```text
azure-cognitiveservices-speech==1.53.1
python-dotenv==1.2.4
flask==3.1.3
```

```powershell
cd ..\b-flask
pip install -r requirements.txt
```

## Krok B1. Tekst i domyślny głos

Najprostsza wersja: formularz z polem tekstowym. Po kliknięciu **Przeczytaj** przeglądarka wysyła formularz (POST), serwer zamienia tekst na mowę i odsyła stronę z odtwarzaczem.

Dwie rzeczy różnią się od skryptu z części A:
- `audio_config=None` – nie zapisujemy pliku na dysku serwera, tylko odbieramy dźwięk w pamięci (`result.audio_data`);
- dźwięk wkładamy prosto w stronę jako **data URL** (`data:audio/wav;base64,…`). Base64 to sposób zapisu bajtów jako tekstu.

Plik **`krok1-tekst/app.py`**:

```python
"""Krok 1: formularz z tekstem, domyślny głos, odtwarzanie w przeglądarce."""
import base64
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

# Szuka pliku .env w tym folderze i w folderach nadrzędnych
# (u nas: .env w folderze głównym projektu, moduł 00).
load_dotenv()

app = Flask(__name__)

speech_config = speechsdk.SpeechConfig(
    subscription=os.environ["SPEECH_KEY"],
    endpoint=os.environ["SPEECH_ENDPOINT"],
)
speech_config.speech_synthesis_voice_name = "pl-PL-AgnieszkaNeural"


def synthesize(text: str) -> bytes:
    """Zamienia tekst na mowę i zwraca plik WAV jako bajty."""
    # audio_config=None: nie zapisujemy pliku ani nie gramy na głośniku,
    # tylko odbieramy dźwięk w pamięci (result.audio_data).
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    text = ""
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        wav = synthesize(text)
        # Dźwięk wkładamy prosto do strony jako data URL (base64).
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok1-tekst/templates/index.html`** (Flask szuka szablonów w folderze `templates`):

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Tekst na mowę</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        textarea { width: 100%; font-size: 18px; }
        button { font-size: 18px; margin-top: 0.5rem; }
    </style>
</head>
<body>
    <h1>Tekst na mowę (Azure Speech)</h1>

    <form method="post">
        <textarea name="text" rows="4" cols="60" required>{{ text }}</textarea>
        <br>
        <button type="submit">Przeczytaj</button>
    </form>

    {% if audio_b64 %}
        <h2>Wynik</h2>
        <audio controls autoplay src="data:audio/wav;base64,{{ audio_b64 }}"></audio>
    {% endif %}
</body>
</html>
```

```powershell
cd krok1-tekst
python app.py
```

Otwórz w przeglądarce **http://127.0.0.1:5000**, wpisz tekst i kliknij **Przeczytaj**.

![Krok 1 – formularz](img/01-tts/05-flask-krok1-formularz.png)

![Krok 1 – wynik z odtwarzaczem](img/01-tts/06-flask-krok1-wynik.png)

> **Sprawdź:** pojawia się sekcja *Wynik* i dźwięk odtwarza się sam (`autoplay`).

Serwer zatrzymasz w terminalu skrótem `Ctrl+C`.

## Krok B2. Wybór głosu z listy

Dodajemy listę `<select>` z trzema polskimi głosami. Zmiany względem kroku 1:
- słownik `VOICES` (nazwa techniczna → opis widoczny na liście);
- głos przychodzi z formularza, ale **sprawdzamy go**: akceptujemy tylko głosy z listy. Danym z przeglądarki nie można ufać, bo każdy może wysłać dowolną wartość;
- `SpeechConfig` tworzymy przy każdym żądaniu, a nie raz dla całej aplikacji. Dwie osoby naraz mogą wybrać różne głosy, a wspólny obiekt zmieniany przez obie dawałby losowe wyniki.

Plik **`krok2-wybor-glosu/app.py`**:

```python
"""Krok 2: wybór głosu z listy (select/option)."""
import base64
import os

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

# Polskie głosy neuronowe (nazwa techniczna -> opis do listy wyboru).
# Pełną listę wypisuje skrypt a-skrypt/list_voices.py.
VOICES = {
    "pl-PL-AgnieszkaNeural": "Agnieszka (kobieta)",
    "pl-PL-ZofiaNeural": "Zofia (kobieta)",
    "pl-PL-MarekNeural": "Marek (mężczyzna)",
}
DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"


def synthesize(text: str, voice: str) -> bytes:
    """Zamienia tekst na mowę wybranym głosem i zwraca plik WAV jako bajty."""
    # Konfigurację tworzymy przy każdym żądaniu: dwie osoby naraz mogą
    # wybrać różne głosy, więc nie zmieniamy jednego wspólnego obiektu.
    speech_config = speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )
    speech_config.speech_synthesis_voice_name = voice
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    text = ""
    voice = DEFAULT_VOICE
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        # Nie ufamy danym z formularza: akceptujemy tylko głosy z naszej listy.
        if voice not in VOICES:
            voice = DEFAULT_VOICE
        wav = synthesize(text, voice)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, voice=voice, voices=VOICES, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok2-wybor-glosu/templates/index.html`**:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Tekst na mowę</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        textarea { width: 100%; font-size: 18px; }
        select, button { font-size: 18px; margin-top: 0.5rem; }
    </style>
</head>
<body>
    <h1>Tekst na mowę (Azure Speech)</h1>

    <form method="post">
        <textarea name="text" rows="4" cols="60" required>{{ text }}</textarea>
        <br>
        <label for="voice">Głos:</label>
        <select name="voice" id="voice">
            {% for name, label in voices.items() %}
                <option value="{{ name }}" {% if name == voice %}selected{% endif %}>{{ label }}</option>
            {% endfor %}
        </select>
        <br>
        <button type="submit">Przeczytaj</button>
    </form>

    {% if audio_b64 %}
        <h2>Wynik</h2>
        <audio controls autoplay src="data:audio/wav;base64,{{ audio_b64 }}"></audio>
    {% endif %}
</body>
</html>
```

```powershell
cd ..\krok2-wybor-glosu
python app.py
```

![Krok 2 – wybór głosu Marek](img/01-tts/07-flask-krok2-wybor-glosu.png)

> **Sprawdź:** po wybraniu „Marek (mężczyzna)” słychać męski głos, a lista po przeładowaniu strony pamięta wybór.

## Krok B3. Lista głosów z usługi

Wpisana na sztywno lista się zestarzeje. Pobierzmy ją z usługi, tak jak w `list_voices.py`.

- `get_voices()` pyta usługę o głosy `pl-PL`;
- dekorator `@lru_cache` **zapamiętuje wynik**, więc usługę pytamy tylko raz po starcie aplikacji, a nie przy każdym wejściu na stronę;
- szablon `index.html` jest **identyczny jak w kroku 2** (pętla po `voices` działa dla dowolnej liczby głosów).

Plik **`krok3-glosy-z-api/app.py`**:

```python
"""Krok 3: lista głosów pobierana z usługi Speech zamiast wpisanej w kodzie."""
import base64
import os
from functools import lru_cache

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"
LOCALE = "pl-PL"


def make_config() -> speechsdk.SpeechConfig:
    return speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )


@lru_cache(maxsize=1)
def get_voices() -> dict[str, str]:
    """Pobiera z usługi listę głosów dla języka polskiego.

    @lru_cache zapamiętuje wynik: pytamy usługę tylko raz, przy pierwszym
    wejściu na stronę, a nie przy każdym odświeżeniu.
    """
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    result = synthesizer.get_voices_async(LOCALE).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        raise RuntimeError(result.error_details)
    gender = {"Female": "kobieta", "Male": "mężczyzna"}
    return {
        v.short_name: f"{v.local_name} ({gender.get(v.gender.name, v.gender.name)})"
        for v in result.voices
    }


def synthesize(text: str, voice: str) -> bytes:
    """Zamienia tekst na mowę wybranym głosem i zwraca plik WAV jako bajty."""
    speech_config = make_config()
    speech_config.speech_synthesis_voice_name = voice
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    voices = get_voices()
    text = ""
    voice = DEFAULT_VOICE
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        if voice not in voices:
            voice = DEFAULT_VOICE
        wav = synthesize(text, voice)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template("index.html", text=text, voice=voice, voices=voices, audio_b64=audio_b64)


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok3-glosy-z-api/templates/index.html`** (bez zmian względem kroku 2):

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Tekst na mowę</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        textarea { width: 100%; font-size: 18px; }
        select, button { font-size: 18px; margin-top: 0.5rem; }
    </style>
</head>
<body>
    <h1>Tekst na mowę (Azure Speech)</h1>

    <form method="post">
        <textarea name="text" rows="4" cols="60" required>{{ text }}</textarea>
        <br>
        <label for="voice">Głos:</label>
        <select name="voice" id="voice">
            {% for name, label in voices.items() %}
                <option value="{{ name }}" {% if name == voice %}selected{% endif %}>{{ label }}</option>
            {% endfor %}
        </select>
        <br>
        <button type="submit">Przeczytaj</button>
    </form>

    {% if audio_b64 %}
        <h2>Wynik</h2>
        <audio controls autoplay src="data:audio/wav;base64,{{ audio_b64 }}"></audio>
    {% endif %}
</body>
</html>
```

![Krok 3 – lista głosów z API, wybrany głos Harper MAI-Voice](img/01-tts/08-flask-krok3-glosy-z-api.png)

> **Sprawdź:** lista zawiera 8 głosów, w tym nowsze `Dragon` i `MAI-Voice`.

## Krok B4. Szybkość mowy (SSML)

Do zmiany szybkości potrzebny jest **SSML** (*Speech Synthesis Markup Language*), czyli XML, który opisuje, *jak* przeczytać tekst. Zamiast `speak_text_async(text)` wywołujemy `speak_ssml_async(ssml)`.

Dokumentacja: [Głos i dźwięk za pomocą SSML → Dostosowywanie prosodii](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/speech-synthesis-markup-voice). Atrybut `rate` przyjmuje wartości od 0,5 do 2 razy szybkości domyślnej, np. `-50%` albo `+30%`:

![Opis atrybutu rate w dokumentacji SSML](img/01-tts/10-docs-ssml-prosody-rate.png)

![Przykład zmiany tempa mówienia w dokumentacji](img/01-tts/11-docs-ssml-przyklad.png)

Zmiany względem kroku 3:
- funkcja `build_ssml()` buduje dokument SSML z głosem i `<prosody rate="…">`;
- tekst użytkownika przechodzi przez `escape()`. Bez tego znak `<` albo `&` w tekście zepsułby XML, a w gorszym przypadku ktoś mógłby wstrzyknąć własne znaczniki;
- wartość suwaka **ograniczamy** do −50…+50 po stronie serwera (znów: danym z przeglądarki nie ufamy).

Plik **`krok4-szybkosc-ssml/app.py`**:

```python
"""Krok 4: szybkość mowy ustawiana suwakiem, przekazywana przez SSML."""
import base64
import os
from functools import lru_cache
from xml.sax.saxutils import escape, quoteattr

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"
LOCALE = "pl-PL"


def make_config() -> speechsdk.SpeechConfig:
    return speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )


@lru_cache(maxsize=1)
def get_voices() -> dict[str, str]:
    """Pobiera z usługi listę głosów dla języka polskiego (raz, potem z pamięci)."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    result = synthesizer.get_voices_async(LOCALE).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        raise RuntimeError(result.error_details)
    gender = {"Female": "kobieta", "Male": "mężczyzna"}
    return {
        v.short_name: f"{v.local_name} ({gender.get(v.gender.name, v.gender.name)})"
        for v in result.voices
    }


def build_ssml(text: str, voice: str, rate: int) -> str:
    """Buduje dokument SSML: głos + szybkość mowy w procentach (np. +20%).

    escape() zamienia znaki specjalne XML (<, >, &) w tekście użytkownika,
    żeby nie zepsuły dokumentu SSML.
    """
    return (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{LOCALE}">'
        f"<voice name={quoteattr(voice)}>"
        f'<prosody rate="{rate:+d}%">{escape(text)}</prosody>'
        "</voice></speak>"
    )


def synthesize(text: str, voice: str, rate: int) -> bytes:
    """Zamienia tekst na mowę (przez SSML) i zwraca plik WAV jako bajty."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    # Głos jest teraz w SSML, więc nie ustawiamy go w speech_config.
    result = synthesizer.speak_ssml_async(build_ssml(text, voice, rate)).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    voices = get_voices()
    text = ""
    voice = DEFAULT_VOICE
    rate = 0
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        if voice not in voices:
            voice = DEFAULT_VOICE
        # Zakres -50%..+50% mieści się w dozwolonym przedziale usługi (0,5x-2x).
        rate = max(-50, min(50, request.form.get("rate", 0, type=int)))
        wav = synthesize(text, voice, rate)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template(
        "index.html", text=text, voice=voice, voices=voices, rate=rate, audio_b64=audio_b64
    )


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok4-szybkosc-ssml/templates/index.html`** (nowy suwak `<input type="range">` z podglądem wartości):

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Tekst na mowę</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        textarea { width: 100%; font-size: 18px; }
        select, button { font-size: 18px; margin-top: 0.5rem; }
        input[type=range] { width: 300px; vertical-align: middle; }
    </style>
</head>
<body>
    <h1>Tekst na mowę (Azure Speech)</h1>

    <form method="post">
        <textarea name="text" rows="4" cols="60" required>{{ text }}</textarea>
        <br>
        <label for="voice">Głos:</label>
        <select name="voice" id="voice">
            {% for name, label in voices.items() %}
                <option value="{{ name }}" {% if name == voice %}selected{% endif %}>{{ label }}</option>
            {% endfor %}
        </select>
        <br>
        <label for="rate">Szybkość:</label>
        <input type="range" name="rate" id="rate" min="-50" max="50" step="10" value="{{ rate }}"
               oninput="rateValue.textContent = (this.value > 0 ? '+' : '') + this.value + '%'">
        <span id="rateValue">{{ ('+' if rate > 0 else '') ~ rate }}%</span>
        <br>
        <button type="submit">Przeczytaj</button>
    </form>

    {% if audio_b64 %}
        <h2>Wynik</h2>
        <audio controls autoplay src="data:audio/wav;base64,{{ audio_b64 }}"></audio>
    {% endif %}
</body>
</html>
```

![Krok 4 – suwak szybkości ustawiony na −30%](img/01-tts/09-flask-krok4-szybkosc.png)

> **Sprawdź:** przy −50% nagranie trwa mniej więcej dwa razy dłużej niż przy 0%, a przy +50% wyraźnie krócej. Wpisz też tekst z `<` i `&`, np. `Ala & kot <test>`: aplikacja powinna go przeczytać, a nie zgłosić błąd.

## Krok B5. Wysokość głosu

Ten sam element `<prosody>` ma atrybut `pitch` (wysokość). Dokumentacja podaje stałe wartości od `x-low` (−45%) do `x-high` (+45%), więc suwak ma zakres −40…+40%.

Plik **`krok5-wysokosc/app.py`**:

```python
"""Krok 5: do szybkości dochodzi wysokość głosu (pitch), też przez SSML."""
import base64
import os
from functools import lru_cache
from xml.sax.saxutils import escape, quoteattr

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv
from flask import Flask, render_template, request

load_dotenv()

app = Flask(__name__)

DEFAULT_VOICE = "pl-PL-AgnieszkaNeural"
LOCALE = "pl-PL"


def make_config() -> speechsdk.SpeechConfig:
    return speechsdk.SpeechConfig(
        subscription=os.environ["SPEECH_KEY"],
        endpoint=os.environ["SPEECH_ENDPOINT"],
    )


@lru_cache(maxsize=1)
def get_voices() -> dict[str, str]:
    """Pobiera z usługi listę głosów dla języka polskiego (raz, potem z pamięci)."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    result = synthesizer.get_voices_async(LOCALE).get()
    if result.reason != speechsdk.ResultReason.VoicesListRetrieved:
        raise RuntimeError(result.error_details)
    gender = {"Female": "kobieta", "Male": "mężczyzna"}
    return {
        v.short_name: f"{v.local_name} ({gender.get(v.gender.name, v.gender.name)})"
        for v in result.voices
    }


def build_ssml(text: str, voice: str, rate: int, pitch: int) -> str:
    """Buduje dokument SSML: głos + szybkość i wysokość w procentach (np. +20%).

    escape() zamienia znaki specjalne XML (<, >, &) w tekście użytkownika,
    żeby nie zepsuły dokumentu SSML.
    """
    return (
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{LOCALE}">'
        f"<voice name={quoteattr(voice)}>"
        f'<prosody rate="{rate:+d}%" pitch="{pitch:+d}%">{escape(text)}</prosody>'
        "</voice></speak>"
    )


def synthesize(text: str, voice: str, rate: int, pitch: int) -> bytes:
    """Zamienia tekst na mowę (przez SSML) i zwraca plik WAV jako bajty."""
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=make_config(), audio_config=None)
    # Głos jest teraz w SSML, więc nie ustawiamy go w speech_config.
    result = synthesizer.speak_ssml_async(build_ssml(text, voice, rate, pitch)).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(result.cancellation_details.error_details)
    return result.audio_data


@app.route("/", methods=["GET", "POST"])
def index():
    voices = get_voices()
    text = ""
    voice = DEFAULT_VOICE
    rate = 0
    pitch = 0
    audio_b64 = None
    if request.method == "POST":
        text = request.form["text"]
        voice = request.form["voice"]
        if voice not in voices:
            voice = DEFAULT_VOICE
        # Zakres -50%..+50% mieści się w dozwolonym przedziale usługi (0,5x-2x).
        rate = max(-50, min(50, request.form.get("rate", 0, type=int)))
        # Wysokość: dokumentacja podaje stałe wartości od x-low (-45%) do x-high (+45%).
        pitch = max(-40, min(40, request.form.get("pitch", 0, type=int)))
        wav = synthesize(text, voice, rate, pitch)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return render_template(
        "index.html", text=text, voice=voice, voices=voices, rate=rate, pitch=pitch, audio_b64=audio_b64
    )


if __name__ == "__main__":
    app.run(debug=True)
```

Plik **`krok5-wysokosc/templates/index.html`**:

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <title>Tekst na mowę</title>
    <style>
        body { font-family: sans-serif; max-width: 700px; margin: 2rem auto; font-size: 18px; }
        textarea { width: 100%; font-size: 18px; }
        select, button { font-size: 18px; margin-top: 0.5rem; }
        input[type=range] { width: 300px; vertical-align: middle; }
    </style>
</head>
<body>
    <h1>Tekst na mowę (Azure Speech)</h1>

    <form method="post">
        <textarea name="text" rows="4" cols="60" required>{{ text }}</textarea>
        <br>
        <label for="voice">Głos:</label>
        <select name="voice" id="voice">
            {% for name, label in voices.items() %}
                <option value="{{ name }}" {% if name == voice %}selected{% endif %}>{{ label }}</option>
            {% endfor %}
        </select>
        <br>
        <label for="rate">Szybkość:</label>
        <input type="range" name="rate" id="rate" min="-50" max="50" step="10" value="{{ rate }}"
               oninput="rateValue.textContent = (this.value > 0 ? '+' : '') + this.value + '%'">
        <span id="rateValue">{{ ('+' if rate > 0 else '') ~ rate }}%</span>
        <br>
        <label for="pitch">Wysokość:</label>
        <input type="range" name="pitch" id="pitch" min="-40" max="40" step="10" value="{{ pitch }}"
               oninput="pitchValue.textContent = (this.value > 0 ? '+' : '') + this.value + '%'">
        <span id="pitchValue">{{ ('+' if pitch > 0 else '') ~ pitch }}%</span>
        <br>
        <button type="submit">Przeczytaj</button>
    </form>

    {% if audio_b64 %}
        <h2>Wynik</h2>
        <audio controls autoplay src="data:audio/wav;base64,{{ audio_b64 }}"></audio>
    {% endif %}
</body>
</html>
```

![Krok 5 – głos Zofia, szybkość +20%, wysokość +30%](img/01-tts/12-flask-krok5-wysokosc.png)

> **Sprawdź:** przy +40% głos jest wyraźnie wyższy, a przy −40% niższy. W naszym teście (głos Zofia) średnia wysokość wyniosła ok. 114 Hz przy −40%, 190 Hz przy 0% i 269 Hz przy +40%.

---

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| `Brak SPEECH_KEY lub SPEECH_ENDPOINT` albo `KeyError: 'SPEECH_KEY'` | brak pliku `.env` albo zła nazwa zmiennej | sprawdź, czy plik nazywa się dokładnie `.env` (nie `.env.txt`) i leży w folderze skryptu albo nadrzędnym |
| `Synteza anulowana … 401` / `Authentication error` | zły klucz albo klucz z innego zasobu | skopiuj ponownie **KLUCZ 1** z tego samego zasobu, z którego jest punkt końcowy |
| Błąd połączenia / `404` | zły punkt końcowy | punkt końcowy musi pasować do regionu zasobu, np. `https://swedencentral.api.cognitive.microsoft.com/` |
| `429 Too Many Requests` | przekroczony limit warstwy F0 | odczekaj chwilę; F0 ma limity zapytań i znaków na miesiąc |
| Plik WAV jest pusty albo nie ma dźwięku w przeglądarce | błąd syntezy | przeczytaj komunikat w terminalu (`error_details`) |
| `Address already in use` / port 5000 zajęty | działa jeszcze poprzedni krok | zatrzymaj go `Ctrl+C` w jego terminalu |
| `TemplateNotFound: index.html` | szablon nie jest w folderze `templates` | struktura: `app.py` obok folderu `templates/` z plikiem `index.html` |

## Zadanie

Dodaj do aplikacji z kroku B5 suwak **głośności** (atrybut `volume` elementu `<prosody>`).

- Dopuszczalny zakres sprawdź w [dokumentacji SSML](https://learn.microsoft.com/pl-pl/azure/ai-services/speech-service/speech-synthesis-markup-voice) i zapisz go w komentarzu w kodzie.
- Ogranicz wartość po stronie serwera, tak jak szybkość i wysokość.

Zastanów się: dlaczego zakres ograniczamy na serwerze, skoro suwak w przeglądarce ma już `min` i `max`?

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Czym różni się `speak_text_async()` od `speak_ssml_async()` i kiedy potrzebujesz SSML?
2. Dlaczego w aplikacji Flask ustawiamy `audio_config=None`?
3. Po co tekst użytkownika przechodzi przez `escape()`, zanim trafi do SSML?
4. Dlaczego `SpeechConfig` tworzymy przy każdym żądaniu, a nie raz dla całej aplikacji?
5. Co daje `@lru_cache` w funkcji `get_voices()` i jaką ma wadę?

## Sprzątanie

Ten moduł nie tworzy nowych zasobów. Zasób Speech z modułu 00 zostaw, bo będzie potrzebny w modułach 02 i 04. Usuń tylko wygenerowane pliki `mowa-*.wav`, jeśli nie są Ci potrzebne (i tak nie trafią do repozytorium, bo `*.wav` jest w `.gitignore`).

## Zadania dodatkowe

1. Dodaj przycisk **Pobierz WAV**, który zapisuje nagranie na dysku (podpowiedź: atrybut `download` w znaczniku `<a>` z tym samym data URL).
2. W skrypcie z części A dodaj argumenty wiersza poleceń (`argparse`): `python tts.py --glos pl-PL-MarekNeural "Tekst do przeczytania"`.
3. Sprawdź, co się stanie, gdy polskim głosem przeczytasz tekst angielski, a co, gdy w SSML dodasz `<lang xml:lang="en-US">…</lang>`.
