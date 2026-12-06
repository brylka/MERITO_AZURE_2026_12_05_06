# 05a. Historia rozmowy w Azure Cosmos DB

*Opracował: Bartosz Bryniarski*

**Cel:** przenieść historię rozmów czatbota z pamięci serwera do bazy Azure Cosmos DB, żeby przetrwała ponowne wdrożenie i restart aplikacji.
**Czas:** ~40 min. **Wymagania:** moduł [05](05-app-service-gha.md) (działający czatbot na App Service).

**Efekty uczenia się.** Po ukończeniu modułu:
- tworzysz konto Azure Cosmos DB for NoSQL w warstwie bezpłatnej,
- wyjaśniasz pojęcia: konto, baza danych, kontener, dokument, klucz partycji, RU/s,
- zapisujesz i odczytujesz dokumenty JSON z Pythona (SDK `azure-cosmos`),
- oddzielasz stan aplikacji (historię rozmów) od procesu serwera,
- sprawdzasz zapisane dane w Eksploratorze danych.

Na końcu modułu 05 historia rozmowy znikała po każdym wdrożeniu i restarcie, bo leżała w słowniku w pamięci procesu. Teraz zapiszemy ją w bazie danych, poza aplikacją:

```mermaid
flowchart LR
    B[Przeglądarka<br/>ciasteczko sesji:<br/>conversation_id] --> A[App Service<br/>Flask]
    A -- odczyt / zapis<br/>dokumentu JSON --> C[(Azure Cosmos DB<br/>baza: czatbot<br/>kontener: conversations)]
```

Ciasteczko sesji w przeglądarce nadal przechowuje tylko identyfikator rozmowy. Wiadomości są w Cosmos DB, w jednym dokumencie na rozmowę.

**Dlaczego Cosmos DB?** To baza dokumentowa: przechowuje dokumenty JSON, a nasza historia rozmowy już jest listą słowników, czyli gotowym JSON-em. Nie trzeba projektować tabel. Cosmos DB ma też warstwę bezpłatną, która w zupełności wystarcza na zajęcia.

| Pojęcie | U nas | Odpowiednik w bazie SQL |
|---|---|---|
| konto (*account*) | `cosmos-czatbot-merito` | serwer |
| baza danych | `czatbot` | baza danych |
| kontener | `conversations` | tabela |
| dokument (*item*) | jedna rozmowa: `{"id": ..., "messages": [...]}` | wiersz |
| klucz partycji | `/id` | (brak odpowiednika) |
| RU/s | 400 RU/s dla kontenera | moc obliczeniowa serwera |

**RU** (*Request Unit*) to jednostka kosztu operacji w Cosmos DB. Odczyt małego dokumentu po identyfikatorze to około 1 RU, zapis kosztuje kilka razy więcej. **RU/s** to przepustowość: ile jednostek na sekundę baza może obsłużyć.

---

## Krok 1. Utwórz konto Cosmos DB

W portalu wyszukaj **Azure Cosmos DB** i kliknij **+ Utwórz**. Wybierz **Usługa Azure Cosmos DB for NoSQL → Utwórz**.

![Wybór interfejsu API](img/05a-cosmos-db/01-wybor-api-nosql.png)

Na karcie **Podstawy** wypełnij:

| Pole | Wartość |
|---|---|
| Typ obciążenia | **Nauka** |
| Grupa zasobów | `rg-czatbot-merito` |
| Nazwa konta | `cosmos-czatbot-merito` (z inicjałami, jeśli zajęta) |
| Strefy dostępności | Wyłącz |
| Lokalizacja | (Europe) Sweden Central |

![Karta Podstawy](img/05a-cosmos-db/02-podstawy.png)

Niżej sprawdź ustawienia warstwy bezpłatnej:

![Warstwa bezpłatna i limit przepływności](img/05a-cosmos-db/03-warstwa-bezplatna.png)

| Pole | Wartość | Dlaczego |
|---|---|---|
| Tryb wydajności | Aprowizowana przepływność | warstwa bezpłatna działa tylko w tym trybie |
| Zastosuj rabat w warstwie Bezpłatna | **Zastosuj** | 1000 RU/s i 25 GB bez opłat |
| Ogranicz łączną przepływność konta | **zaznaczone** | konto nie pozwoli przekroczyć darmowego limitu, więc nie zapłacisz przez pomyłkę |

> **Uwaga: jedno konto bezpłatne na subskrypcję.** Rabat warstwy Bezpłatna można włączyć tylko na jednym koncie Cosmos DB w subskrypcji. Jeśli opcja jest niedostępna, w subskrypcji jest już takie konto: użyj go albo je usuń.

Kliknij **Przegląd + Tworzenie**. Na karcie podsumowania zwróć uwagę na **Uwierzytelnianie oparte na kluczach: Włącz**: aplikacja połączy się z bazą kluczem, tak jak z usługą Speech.

![Przegląd + Tworzenie](img/05a-cosmos-db/04-przeglad-i-tworzenie.png)

Kliknij **Utwórz**. Tworzenie konta trwa kilka minut. W tym czasie przejdź do kroku 3 i przygotuj kod.

## Krok 2. Odczytaj adres i klucz

Po utworzeniu kliknij **Przejdź do zasobu**. Na stronie **Przegląd** sprawdź **Łączny limit przepływności: 1000 RU/s** i **Rabat na podstawie warstwy Bezpłatna: Zgoda**.

![Przegląd konta Cosmos DB](img/05a-cosmos-db/05-przeglad-konta.png)

Wejdź w **Ustawienia → Klucze**. Potrzebujesz dwóch wartości:

![Klucze konta Cosmos DB](img/05a-cosmos-db/06-klucze.png)

| Wartość w portalu | Zmienna w `.env` |
|---|---|
| **URI** | `COSMOS_ENDPOINT` |
| **KLUCZ PODSTAWOWY** (ikona oka pokazuje wartość) | `COSMOS_KEY` |

Dopisz je do pliku `.env` (wzór jest w `.env.example`):

```text
# Azure Cosmos DB (moduł 05a): konto Cosmos DB -> Ustawienia -> Klucze
COSMOS_ENDPOINT=https://cosmos-czatbot-merito.documents.azure.com:443/
COSMOS_KEY=wklej-tutaj-klucz-podstawowy
```

> **Uwaga.** Klucz podstawowy daje pełny dostęp do wszystkich danych na koncie, łącznie z usuwaniem. Traktuj go jak hasło.

## Krok 3. Dodaj pakiet `azure-cosmos`

Plik `requirements.txt` (w głównym katalogu repozytorium):

```text
azure-cognitiveservices-speech==1.53.1
openai==3.63.0
google-genai==3.7.0
python-dotenv==1.2.4
flask==3.1.3
gunicorn==27.0.1
azure-cosmos==4.17.1
```

```powershell
pip install -r requirements.txt
```

## Krok 4. Zapisuj historię w Cosmos DB

Cały dostęp do bazy zamykamy w jednym pliku. Reszta aplikacji woła tylko trzy funkcje: `load_history()`, `save_history()` i `delete_history()`. To ten sam pomysł co `llm.py` w module 03: aplikacja nie musi wiedzieć, gdzie i jak są przechowywane dane.

Plik `history_store.py` (nowy, w głównym katalogu repozytorium):

```python
"""Historia rozmów w Azure Cosmos DB zamiast słownika w pamięci serwera.

Jedna rozmowa to jeden dokument JSON w kontenerze "conversations":
{"id": "<identyfikator rozmowy>", "messages": [{"role": "user", "content": "..."}, ...]}
"""
import os
from functools import lru_cache

from azure.cosmos import ContainerProxy, CosmosClient, PartitionKey, exceptions

DATABASE_NAME = "czatbot"
CONTAINER_NAME = "conversations"


@lru_cache
def get_container() -> ContainerProxy:
    # Połączenie tworzymy raz, przy pierwszym użyciu (lru_cache zapamiętuje wynik).
    client = CosmosClient(os.environ["COSMOS_ENDPOINT"], credential=os.environ["COSMOS_KEY"])
    # Baza i kontener powstaną przy pierwszym uruchomieniu, potem są tylko odczytywane.
    database = client.create_database_if_not_exists(id=DATABASE_NAME)
    return database.create_container_if_not_exists(
        id=CONTAINER_NAME,
        partition_key=PartitionKey(path="/id"),  # każda rozmowa to osobna partycja
        offer_throughput=400,  # 400 RU/s mieści się w darmowych 1000 RU/s
    )


def load_history(conversation_id: str) -> list[dict]:
    """Zwraca wiadomości rozmowy albo pustą listę, jeśli rozmowy jeszcze nie ma."""
    try:
        item = get_container().read_item(item=conversation_id, partition_key=conversation_id)
    except exceptions.CosmosResourceNotFoundError:
        return []
    return item["messages"]


def save_history(conversation_id: str, messages: list[dict]) -> None:
    """Zapisuje całą rozmowę: tworzy dokument albo nadpisuje istniejący (upsert)."""
    get_container().upsert_item({"id": conversation_id, "messages": messages})


def delete_history(conversation_id: str) -> None:
    """Usuwa rozmowę (przycisk "Nowa rozmowa")."""
    try:
        get_container().delete_item(item=conversation_id, partition_key=conversation_id)
    except exceptions.CosmosResourceNotFoundError:
        pass
```

Najważniejsze miejsca:

| Kod | Co robi |
|---|---|
| `CosmosClient(endpoint, credential=key)` | połączenie z kontem Cosmos DB |
| `create_database_if_not_exists`, `create_container_if_not_exists` | przy pierwszym uruchomieniu tworzą bazę i kontener, potem tylko je odczytują; nie trzeba niczego klikać w portalu |
| `PartitionKey(path="/id")` | klucz partycji: pole, według którego Cosmos DB rozkłada dokumenty; każda rozmowa jest osobną partycją, więc odczyt rozmowy jest zawsze tani |
| `offer_throughput=400` | przepustowość kontenera; 400 RU/s to minimum i mieści się w darmowych 1000 RU/s |
| `read_item(item=id, partition_key=id)` | odczyt dokumentu po identyfikatorze, najtańsza operacja w Cosmos DB |
| `CosmosResourceNotFoundError` | dokumentu nie ma, czyli rozmowa jest nowa: zwracamy pustą listę |
| `upsert_item(...)` | *update or insert*: tworzy dokument albo nadpisuje istniejący |

## Krok 5. Podłącz `history_store.py` do aplikacji

Plik `app.py` (w głównym katalogu repozytorium; pozostałe pliki z modułu 04 bez zmian):

```python
"""Czatbot głosowy (STT -> LLM -> TTS) z historią rozmów w Azure Cosmos DB."""
import base64
import os
import time
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from history_store import delete_history, load_history, save_history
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


def get_conversation_id() -> str:
    """Identyfikator rozmowy z ciasteczka sesji; nowy, jeśli go jeszcze nie ma."""
    conversation_id = session.get("conversation_id")
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
        session["conversation_id"] = conversation_id
    return conversation_id


@app.route("/")
def index():
    return render_template("index.html", history=load_history(get_conversation_id()))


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
    conversation_id = get_conversation_id()
    history = load_history(conversation_id)  # odczyt z Cosmos DB
    history.append({"role": "user", "content": question})
    del history[:-MAX_HISTORY]
    start = time.perf_counter()
    answer = ask([{"role": "system", "content": SYSTEM_PROMPT}] + history)
    timings["llm"] = round((time.perf_counter() - start) * 1000)
    history.append({"role": "assistant", "content": answer})
    save_history(conversation_id, history)  # zapis do Cosmos DB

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
    conversation_id = session.pop("conversation_id", None)
    if conversation_id:
        delete_history(conversation_id)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(debug=True)
```

Co się zmieniło w porównaniu z modułem 04:

| Było (moduł 04) | Jest teraz |
|---|---|
| słownik `conversations` w pamięci | brak słownika, historia w Cosmos DB |
| `get_history()` zwracała listę ze słownika | `get_conversation_id()` zwraca tylko identyfikator z ciasteczka |
| historia zmieniała się „w miejscu” | `load_history()` na początku, `save_history()` po odpowiedzi modelu |
| przy błędzie modelu trzeba było cofać pytanie (`history.pop()`) | przy błędzie nic nie zapisujemy, więc nie ma czego cofać |
| `/api/reset` usuwał wpis ze słownika | `/api/reset` usuwa dokument z bazy |

Uruchom aplikację lokalnie i porozmawiaj z czatbotem:

```powershell
flask --app app run
```

Potem zatrzymaj serwer (Ctrl+C), uruchom go ponownie i odśwież stronę.

> **Sprawdź:** po restarcie serwera rozmowa nadal jest na stronie, a czatbot pamięta Twoje imię. W module 04 restart czyścił historię.

## Krok 6. Dodaj ustawienia na App Service i wdróż

W aplikacji `app-czatbot-merito` wejdź w **Ustawienia → Zmienne środowiskowe** i dodaj dwa ustawienia, tak jak w module 05 (krok 12):

| Nazwa | Wartość |
|---|---|
| `COSMOS_ENDPOINT` | URI z kroku 2 |
| `COSMOS_KEY` | klucz podstawowy z kroku 2 |

Kliknij **Zastosuj** i **Potwierdź**. Potem wyślij kod:

```powershell
git add app.py history_store.py requirements.txt
git status
git commit -m "Historia rozmów w Azure Cosmos DB"
git push
```

> **Uwaga: poczekaj na nową wersję.** Zielony znaczek w GitHub Actions oznacza, że kod trafił na App Service, ale stara wersja może odpowiadać jeszcze przez około minutę. Rozmowa zaczęta w tym czasie trafia do starej wersji i nie zapisuje się w bazie. Odczekaj chwilę i zacznij **Nową rozmowę**.

## Krok 7. Sprawdź, że historia przetrwa restart

Przedstaw się czatbotowi i zapytaj o imię:

![Rozmowa przed restartem](img/05a-cosmos-db/07-rozmowa-przed-restartem.png)

W portalu, na stronie **Przegląd** aplikacji internetowej, kliknij **Ponownie uruchom** i potwierdź **Tak**:

![Ponowne uruchomienie aplikacji](img/05a-cosmos-db/08-uruchom-ponownie.png)

Po restarcie odśwież stronę czatbota:

![Rozmowa po restarcie](img/05a-cosmos-db/09-rozmowa-po-restarcie.png)

> **Sprawdź:** rozmowa jest na miejscu. Proces aplikacji jest nowy, ale historia została w bazie. To samo dzieje się po `git push` z nową wersją kodu.

## Krok 8. Zobacz dane w Eksploratorze danych

W koncie Cosmos DB otwórz **Eksplorator danych**, rozwiń **czatbot → conversations** i kliknij **Items**. Na liście są identyfikatory rozmów. Kliknij jeden z nich:

![Dokument rozmowy w Eksploratorze danych](img/05a-cosmos-db/10-eksplorator-danych.png)

> **Sprawdź:** dokument ma pole `id` (identyfikator rozmowy z ciasteczka) i listę `messages` z pytaniami i odpowiedziami. Pola zaczynające się od `_` (`_rid`, `_etag`, `_ts`…) dodaje sam Cosmos DB; `_ts` to czas ostatniej zmiany.

Kliknij w aplikacji **Nowa rozmowa** i odśwież listę w Eksploratorze danych (ikona odświeżania nad listą). Dokument poprzedniej rozmowy zniknął.

---

> **Dodatkowo: bez klucza, z tożsamością zarządzaną.** Zamiast `COSMOS_KEY` aplikacja może łączyć się z Cosmos DB swoją tożsamością zarządzaną: włączasz ją w **Ustawienia → Tożsamość**, nadajesz jej rolę danych Cosmos DB (*Cosmos DB Built-in Data Contributor*) i w kodzie podajesz `DefaultAzureCredential()` z pakietu `azure-identity` zamiast klucza. Rolę danych Cosmos DB nadaje się poleceniem Azure CLI (`az cosmosdb sql role assignment create`), a nie w zakładce IAM portalu.

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| opcja warstwy Bezpłatna jest niedostępna | w subskrypcji jest już konto z warstwą Bezpłatna | użyj istniejącego konta albo je usuń |
| `KeyError: 'COSMOS_ENDPOINT'` w dzienniku | brak ustawień na App Service albo w `.env` | krok 2 (lokalnie) i krok 6 (App Service) |
| `Unauthorized` / `401` z Cosmos DB | zły albo zregenerowany klucz | skopiuj aktualny **KLUCZ PODSTAWOWY** |
| `ModuleNotFoundError: No module named 'azure.cosmos'` | brak pakietu | dopisz `azure-cosmos==4.17.1` do `requirements.txt` |
| historia nadal znika po wdrożeniu | odpowiada jeszcze stara wersja aplikacji | odczekaj minutę po zakończeniu GitHub Actions i zacznij nową rozmowę |
| w Eksploratorze danych nie ma bazy `czatbot` | aplikacja jeszcze nie zapisała żadnej rozmowy | baza powstaje przy pierwszym zapisie; porozmawiaj z czatbotem i odśwież |

## Zadanie

Dopisz do każdego dokumentu rozmowy pole `updated` z datą i godziną ostatniej wiadomości (w formacie ISO, np. `datetime.now(timezone.utc).isoformat()`). Potem w Eksploratorze danych napisz zapytanie, które pokaże rozmowy z ostatniej godziny, posortowane od najnowszej (`SELECT ... FROM c WHERE ... ORDER BY ...`).

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Dlaczego historia w Cosmos DB przetrwa restart aplikacji, a słownik w pamięci nie?
2. Co jest przechowywane w ciasteczku sesji, a co w bazie danych?
3. Czym jest RU/s i jak warstwa Bezpłatna chroni przed opłatami?
4. Po co jest klucz partycji i dlaczego u nas jest nim `/id`?
5. Czym różni się `upsert_item` od zwykłego wstawienia dokumentu?

## Sprzątanie

Konto w warstwie Bezpłatna z ograniczoną przepływnością nic nie kosztuje, ale zajmuje jedyny darmowy przydział w subskrypcji. Po zakończeniu kursu usuń konto:

```powershell
az cosmosdb delete -n cosmos-czatbot-merito -g rg-czatbot-merito --yes
```

albo całą grupę zasobów: `az group delete -n rg-czatbot-merito --yes --no-wait`. Usuń też ustawienia `COSMOS_ENDPOINT` i `COSMOS_KEY` z pliku `.env`.

## Zadania dodatkowe

1. Dopisz w `history_store.py` odczyt kosztu operacji: SDK zwraca go w nagłówku `x-ms-request-charge` (`get_container().client_connection.last_response_headers`). Ile RU kosztuje odczyt, a ile zapis rozmowy? Jak koszt zapisu zmienia się wraz z długością rozmowy?
2. Ustaw na kontenerze **czas wygaśnięcia** (*Time to Live*, w Eksploratorze danych: **Scale & Settings → Time to Live**), np. 24 godziny. Sprawdź, czy stare rozmowy znikają same. Do czego przydaje się to w prawdziwej aplikacji?
3. Połącz aplikację z Cosmos DB tożsamością zarządzaną zamiast klucza (ramka „Dodatkowo”).
