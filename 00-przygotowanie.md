# 00. Przygotowanie

*Opracował: Bartosz Bryniarski*

**Cel:** przygotować projekt w Pythonie, utworzyć zasób Azure AI Speech i bezpiecznie zapisać jego klucz w pliku `.env`.
**Czas:** ~60 min. **Wymagania:** konto Azure z aktywną subskrypcją, konto GitHub.

**Efekty uczenia się.** Po ukończeniu modułu:
- tworzysz i aktywujesz środowisko wirtualne Pythona i instalujesz pakiety w przypiętych wersjach,
- tworzysz zasób Azure AI Speech w warstwie bezpłatnej i odczytujesz jego klucz i punkt końcowy,
- przechowujesz klucze w pliku `.env` i odczytujesz je w kodzie jako zmienne środowiskowe,
- konfigurujesz `.gitignore` tak, żeby klucze nie trafiły do repozytorium,
- wyjaśniasz, czemu klucz w historii Git to wyciek i co zrobić, gdy do niego dojdzie.

> Portal Azure pokazujemy **po polsku**. Jeśli masz portal po angielsku, nazwy przycisków będą inne (np. *Utwórz* → *Create*), ale układ ekranów jest ten sam. Język zmienisz w ustawieniach portalu (ikona koła zębatego na górnym pasku).

Kod modułu jest w folderze [`code/00-przygotowanie/`](code/00-przygotowanie/).

---

## Krok 1. Zainstaluj narzędzia

Potrzebujesz:

| Narzędzie | Wersja | Skąd |
|---|---|---|
| Python | **3.12** | [python.org/downloads](https://www.python.org/downloads/) – przy instalacji na Windows zaznacz *Add python.exe to PATH* |
| VS Code | aktualna | [code.visualstudio.com](https://code.visualstudio.com/) + rozszerzenie **Python** (Microsoft) |
| *lub* PyCharm | aktualna | [jetbrains.com/pycharm](https://www.jetbrains.com/pycharm/download/) – zamiast VS Code, jeśli wolisz to środowisko (darmowa wersja wystarczy) |
| Git | aktualna | [git-scm.com](https://git-scm.com/) |

Sprawdź w terminalu:

```powershell
python --version
git --version
```

> **Sprawdź:** `python --version` pokazuje `Python 3.12.x`. Jeśli masz kilka wersji Pythona, na Windows użyj `py -3.12` zamiast `python`.

## Krok 2. Utwórz folder projektu i środowisko wirtualne

Cały kurs robimy w **jednym folderze projektu**, który będzie też jednym repozytorium Git. Każdy moduł ma w nim swój podfolder:

```text
czatbot-azure/            ← folder projektu = repozytorium
├── .venv/                ← środowisko wirtualne (NIE trafia do repo)
├── .env                  ← klucze (NIE trafia do repo)
├── .env.example          ← wzór .env (trafia do repo)
├── .gitignore
├── 00-przygotowanie/
├── 01-tts/
└── …
```

Utwórz folder i środowisko wirtualne (*venv*). Venv to osobna „kopia” Pythona dla projektu: pakiety instalujesz w nim, a nie w całym systemie, więc różne projekty nie wchodzą sobie w drogę.

```powershell
mkdir czatbot-azure
cd czatbot-azure
python -m venv .venv
.venv\Scripts\activate
```

Na macOS i Linux aktywacja wygląda tak: `source .venv/bin/activate`.

> **Sprawdź:** na początku wiersza terminala pojawiło się `(.venv)`.

Otwórz folder w VS Code (`code .`). Jeśli VS Code zapyta o interpreter Pythona, wybierz ten z `.venv`. Możesz go też wskazać ręcznie: `Ctrl+Shift+P` → *Python: Select Interpreter*.

> **PyCharm zamiast VS Code.** Otwórz folder projektu (*File → Open*). PyCharm zwykle sam wykrywa `.venv` w folderze projektu. Jeśli nie, wskaż go w *File → Settings → Project → Python Interpreter* → *Add Interpreter* → *Add Local Interpreter* → istniejące środowisko `.venv\Scripts\python.exe`. Terminal wbudowany w PyCharm (*View → Tool Windows → Terminal*) aktywuje `.venv` automatycznie. Wszystkie polecenia z tutoriala wpisujesz w nim tak samo jak w terminalu VS Code.

> Jeśli PowerShell nie pozwala uruchomić `activate` (*running scripts is disabled on this system*), wykonaj raz: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Krok 3. Załóż `.gitignore` przed pierwszym commitem

Zanim w folderze pojawi się jakikolwiek klucz, utwórz plik `.gitignore`. Git pominie wymienione w nim pliki przy `git add`.

Plik **`.gitignore`**:

```text
# Sekrety – nigdy do repozytorium
.env

# Środowisko wirtualne i pliki Pythona
.venv/
__pycache__/

# Pliki generowane przez skrypty
*.wav
```

```powershell
git init
```

> **Dlaczego klucz w repozytorium to wyciek?** Kod trafia na GitHuba, a z repozytorium klucz może wyciec na wiele sposobów: repo jest publiczne, ktoś dostał do niego dostęp albo klucz został w **historii** (usunięcie pliku w kolejnym commicie nie usuwa go z historii). Boty skanują publiczne repozytoria w poszukiwaniu kluczy w ciągu minut. Wyciekły klucz trzeba od razu **zregenerować** w portalu. Najlepiej w ogóle do tego nie dopuścić, dlatego `.gitignore` tworzymy jako pierwszy plik.

## Krok 4. Znajdź usługę mowy w portalu

Teraz utworzymy pierwszy zasób: **Azure AI Speech**, czyli usługę zamiany tekstu na mowę i mowy na tekst. Wykorzystamy go w modułach 01, 02 i 04.

Zaloguj się do [portal.azure.com](https://portal.azure.com). W wyszukiwarce na górze wpisz **Usługi mowy** i wybierz pozycję z sekcji *Usługi*.

![Wyszukiwanie „Usługi mowy” w portalu](img/00-przygotowanie/01-wyszukaj-uslugi-mowy.png)

Zobaczysz listę zasobów Speech w Twojej subskrypcji (na początku pustą). Kliknij **+ Utwórz**.

![Lista zasobów usługi mowy z przyciskiem Utwórz](img/00-przygotowanie/02-lista-uslug-mowy.png)

> Portal grupuje usługi AI pod nazwą **Microsoft Foundry**. Usługa mowy (Speech) to jedna z nich.

## Krok 5. Utwórz zasób Speech w warstwie bezpłatnej

Wypełnij formularz:

| Pole | Wartość | Uwagi |
|---|---|---|
| Subskrypcja | Twoja subskrypcja | |
| Grupa zasobów | **Utwórz nowy** → `rg-czatbot-merito` | w tej grupie zbierzemy wszystkie zasoby kursu |
| Region | `Sweden Central` | ten region przyda się też w module 03 (modele językowe) |
| Nazwa | `speech-czatbot-merito-<twoje-inicjały>` | nazwa musi być unikalna w całym Azure |
| Warstwa cenowa | **Free F0** | darmowa |

![Formularz tworzenia usługi mowy](img/00-przygotowanie/03-formularz-speech-f0.png)

> **Limit warstwy F0.** Darmowy zasób Speech ma ograniczenia (m.in. 0,5 mln znaków TTS i 5 godzin STT miesięcznie). Liczba zasobów F0 jest też ograniczona. W naszym teście dało się utworzyć drugi zasób F0 **w innym regionie**. Jeśli opcja *Free F0* jest wyszarzona albo walidacja zgłasza błąd, wybierz inny region albo użyj istniejącego zasobu F0. Na subskrypcji **Azure for Students** obowiązuje dodatkowo lista dozwolonych regionów.

Kliknij **Przejrzyj i utwórz**. Azure sprawdzi formularz („Trwa weryfikacja końcowa…”), a potem aktywuje przycisk **Utwórz**.

![Podsumowanie przed utworzeniem](img/00-przygotowanie/04-przejrzyj-i-utworz.png)

Kliknij **Utwórz** i poczekaj kilkanaście sekund.

![Wdrożenie zostało ukończone](img/00-przygotowanie/05-wdrozenie-ukonczone.png)

> **Sprawdź:** komunikat *Wdrożenie zostało ukończone*. Kliknij **Przejdź do zasobu**.

## Krok 6. Odczytaj klucz i punkt końcowy

Na stronie *Przegląd* zasobu sprawdź, czy *Warstwa cenowa* to **Bezpłatna**, a *Lokalizacja* to **Sweden Central**.

![Przegląd zasobu Speech](img/00-przygotowanie/06-przeglad-zasobu-speech.png)

Przewiń w dół do sekcji **Klucze i punkt końcowy**. Potrzebujesz dwóch wartości:
- **KLUCZ 1** (przycisk *Pokaż klucze* odsłania go, a ikona obok kopiuje do schowka),
- **Punkt końcowy**, np. `https://swedencentral.api.cognitive.microsoft.com/`.

![Sekcja Klucze i punkt końcowy (klucze ukryte)](img/00-przygotowanie/07-klucze-i-endpoint.png)

> **Klucz to hasło do Twojego zasobu.** Kto go ma, korzysta z usługi na Twój koszt. Nie wklejaj go do kodu, nie wysyłaj na czacie i nie pokazuj na zrzutach ekranu. Są dwa klucze, żeby dało się je wymieniać bez przerwy w działaniu: aplikacja przechodzi na klucz 2, a klucz 1 regenerujesz.

## Krok 7. Zapisz klucz w pliku `.env`

Klucza **nie wpisujemy w kod**. Zamiast tego trafia do **zmiennej środowiskowej**, czyli wartości, którą system przekazuje programowi przy starcie. Program odczytuje ją przez `os.getenv("NAZWA")`.

Zmienne środowiskowe można ustawić w systemie (dokumentacja Microsoft robi to poleceniem `setx`), ale wygodniej trzymać je w pliku **`.env`** w folderze projektu. Biblioteka **`python-dotenv`** wczytuje go przy starcie skryptu (`load_dotenv()`), a potem kod czyta zmienne tak samo, jak systemowe.

Takie podejście ma ważną zaletę: w Azure App Service (moduł 05) te same zmienne ustawimy w portalu jako *App Settings*, a **kod się nie zmieni**.

Plik **`.env.example`** to wzór, który **trafia do repozytorium** (bez prawdziwych wartości). Dzięki niemu inni wiedzą, jakie zmienne są potrzebne:

```ini
# Wzór pliku .env – skopiuj jako .env i wpisz swoje wartości.
# Plik .env NIGDY nie trafia do repozytorium (jest w .gitignore).

# Azure AI Speech (moduł 00, krok 5): zasób Speech -> Przegląd -> Klucze i punkt końcowy
SPEECH_KEY=wklej-tutaj-klucz-1
SPEECH_ENDPOINT=https://swedencentral.api.cognitive.microsoft.com/

# Głos do syntezy mowy (opcjonalnie, moduł 01)
TTS_VOICE=pl-PL-AgnieszkaNeural

# Azure OpenAI (moduł 03): klucz i punkt końcowy z portalu Foundry -> Wdrożenia -> nazwa wdrożenia
AZURE_OPENAI_API_KEY=wklej-tutaj-klucz
AZURE_OPENAI_ENDPOINT=https://twoja-nazwa-zasobu.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-nano
AZURE_OPENAI_API_VERSION=2024-12-01-preview

# Flask (moduł 03, krok 3): losowy klucz do podpisywania ciasteczek sesji
# wygeneruj: python -c "import secrets; print(secrets.token_hex(32))"
FLASK_SECRET_KEY=wklej-tutaj-losowy-klucz
# Dostawca modelu językowego: azure albo gemini
LLM_PROVIDER=azure

# Gemini (moduł 03, alternatywa): klucz z Google AI Studio -> API Keys
GEMINI_API_KEY=wklej-tutaj-klucz-gemini
GEMINI_MODEL=gemini-3.1-flash-lite
```

Skopiuj go jako `.env` i wpisz swój klucz i punkt końcowy z kroku 6:

```powershell
copy .env.example .env
```

Na macOS i Linux: `cp .env.example .env`.

> `load_dotenv()` szuka pliku `.env` w folderze skryptu, a jeśli go tam nie ma, w folderach nadrzędnych. Dlatego jeden `.env` w folderze głównym projektu wystarczy dla wszystkich modułów.

Sprawdź, czy Git pomija `.env`:

```powershell
git add .
git status --short
git check-ignore -v .env
```

```text
A  .env.example
A  .gitignore
.gitignore:2:.env	.env
```

> **Sprawdź:** `git status` **nie** pokazuje pliku `.env`, a `git check-ignore` potwierdza, że wyklucza go reguła z `.gitignore`.

Teraz możesz zrobić pierwszy commit:

```powershell
git commit -m "Początek projektu: .gitignore i wzór .env"
```

## Krok 8. Sprawdź, czy wszystko działa

Zainstaluj pakiety i uruchom skrypt kontrolny. Sprawdza wersję Pythona, środowisko wirtualne i plik `.env`, a na koniec pyta usługę Speech o listę polskich głosów, czyli sprawdza, czy klucz działa.

Plik **`00-przygotowanie/requirements.txt`** (wersje przypięte, żeby u wszystkich działało tak samo):

```text
azure-cognitiveservices-speech==1.53.1
python-dotenv==1.2.4
```

Plik **`00-przygotowanie/check_setup.py`**:

```python
"""Sprawdza, czy środowisko jest gotowe do kursu.

1. wersja Pythona,
2. czy działa środowisko wirtualne (venv),
3. czy plik .env został znaleziony i ma klucz Speech,
4. czy klucz działa (pytamy usługę Speech o listę polskich głosów).
"""
import os
import sys

from dotenv import find_dotenv, load_dotenv

ok = True


def report(passed: bool, message: str) -> None:
    global ok
    ok = ok and passed
    print(("[OK]   " if passed else "[BŁĄD] ") + message)


# 1. Wersja Pythona
version = f"{sys.version_info.major}.{sys.version_info.minor}"
report(sys.version_info[:2] == (3, 12), f"Python {version} (oczekiwany 3.12)")

# 2. Środowisko wirtualne: w venv sys.prefix wskazuje na folder .venv
report(sys.prefix != sys.base_prefix, f"środowisko wirtualne: {sys.prefix}")

# 3. Plik .env
env_path = find_dotenv(usecwd=True)
report(bool(env_path), f"plik .env: {env_path or 'nie znaleziono'}")
load_dotenv(env_path)

key = os.getenv("SPEECH_KEY", "")
endpoint = os.getenv("SPEECH_ENDPOINT", "")
# Klucza nigdy nie wypisujemy w całości: pokazujemy tylko 4 ostatnie znaki.
masked = f"{'*' * 8}{key[-4:]}" if len(key) > 8 else "brak"
report(len(key) > 8 and "wklej" not in key, f"SPEECH_KEY: {masked}")
report(endpoint.startswith("https://"), f"SPEECH_ENDPOINT: {endpoint or 'brak'}")

# 4. Test połączenia z usługą Speech
if ok:
    import azure.cognitiveservices.speech as speechsdk

    config = speechsdk.SpeechConfig(subscription=key, endpoint=endpoint)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)
    result = synthesizer.get_voices_async("pl-PL").get()
    if result.reason == speechsdk.ResultReason.VoicesListRetrieved:
        report(True, f"usługa Speech odpowiada: {len(result.voices)} polskich głosów")
    else:
        report(False, f"usługa Speech: {result.error_details}")

print("\nWszystko gotowe!" if ok else "\nPopraw błędy powyżej i uruchom skrypt ponownie.")
```

```powershell
pip install -r 00-przygotowanie/requirements.txt
python 00-przygotowanie/check_setup.py
```

```text
[OK]   Python 3.12 (oczekiwany 3.12)
[OK]   środowisko wirtualne: C:\Users\student\czatbot-azure\.venv
[OK]   plik .env: C:\Users\student\czatbot-azure\.env
[OK]   SPEECH_KEY: ********abcd
[OK]   SPEECH_ENDPOINT: https://swedencentral.api.cognitive.microsoft.com/
[OK]   usługa Speech odpowiada: 8 polskich głosów

Wszystko gotowe!
```

Jeśli czegoś brakuje, skrypt to pokaże, np.:

```text
[BŁĄD] plik .env: nie znaleziono
[BŁĄD] SPEECH_KEY: brak
[BŁĄD] SPEECH_ENDPOINT: brak

Popraw błędy powyżej i uruchom skrypt ponownie.
```

> **Sprawdź:** wszystkie wiersze mają `[OK]`. Zwróć uwagę, że skrypt **nie wypisuje całego klucza**, tylko jego 4 ostatnie znaki. To dobry nawyk przy logowaniu czegokolwiek, co zawiera sekrety.

---

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| `python` uruchamia inną wersję niż 3.12 | kilka wersji Pythona w systemie | utwórz venv poleceniem `py -3.12 -m venv .venv` |
| `activate` zablokowane w PowerShell | polityka wykonywania skryptów | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `[BŁĄD] środowisko wirtualne` | venv nie jest aktywny | `.venv\Scripts\activate` w folderze projektu |
| `[BŁĄD] plik .env: nie znaleziono` | plik nazywa się inaczej albo leży w złym miejscu | nazwa dokładnie `.env` (nie `.env.txt` – Windows lubi dopisywać rozszerzenie), w folderze projektu |
| `usługa Speech: … 401` | zły klucz | skopiuj ponownie **KLUCZ 1** z tego samego zasobu, z którego jest punkt końcowy |
| *Free F0* jest wyszarzona | limit zasobów F0 albo brak darmowej puli w regionie | wybierz inny region albo użyj istniejącego zasobu F0 |
| `git status` pokazuje `.env` | `.gitignore` utworzony za późno, `.env` już był dodany | `git rm --cached .env`, a jeśli był już commit z kluczem – **zregeneruj klucz** |

## Zadanie

Rozbuduj `check_setup.py` o sprawdzenie, czy w folderze projektu jest plik `.gitignore` i czy zawiera wpis `.env`. Wynik wypisz w tym samym stylu co pozostałe sprawdzenia (`[OK]` albo `[BŁĄD]`).

Podpowiedź: folder projektu to folder, w którym skrypt znalazł plik `.env` (zmienna `env_path`).

Sprawdź oba przypadki: z poprawnym `.gitignore` i po tymczasowym usunięciu z niego wpisu `.env`. Potem **przywróć wpis**.

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Po co tworzymy środowisko wirtualne, zamiast instalować pakiety w całym systemie?
2. Dlaczego `.gitignore` tworzymy przed pierwszym commitem? Co się stanie, jeśli `.env` trafi do commita, a w kolejnym commicie go usuniemy?
3. Czym różni się plik `.env` od `.env.example` i który z nich trafia do repozytorium?
4. Po co zasób Speech ma dwa klucze?
5. Dlaczego przypinamy wersje pakietów w `requirements.txt`?

## Sprzątanie

Zasób Speech w warstwie **F0 jest bezpłatny**. Zostaw go, bo będzie potrzebny w kolejnych modułach.

Gdy skończysz kurs, usuń całą grupę zasobów: *Grupy zasobów* → `rg-czatbot-merito` → **Usuń grupę zasobów**.

> Usunięty zasób Speech trafia na jakiś czas do **usuniętych zasobów** (*soft delete*) i blokuje swoją nazwę. Na liście *Usługi mowy* jest przycisk **Zarządzaj usuniętymi zasobami**, gdzie można go trwale usunąć. Wrócimy do tego w module 06 (Terraform).

## Zadania dodatkowe

1. Wypchnij repozytorium na GitHuba i sprawdź na stronie repo, że nie ma tam pliku `.env`.
2. Poczytaj o [GitHub secret scanning](https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning) – mechanizmie, który wykrywa klucze wypchnięte do repozytorium.
