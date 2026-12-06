# 05. App Service + GitHub Actions

*Opracował: Bartosz Bryniarski*

**Cel:** wdrożyć czatbota głosowego na Azure App Service tak, żeby każdy `git push` sam publikował nową wersję, a klucze były trzymane w ustawieniach aplikacji, a nie w kodzie.
**Czas:** ~75 min. **Wymagania:** moduły [00](00-przygotowanie.md)–[04](04-czatbot-glosowy.md), konto GitHub, zasoby Speech i Azure OpenAI (lub klucz Gemini).

**Efekty uczenia się.** Po ukończeniu modułu:
- tworzysz aplikację internetową App Service (Linux, Python 3.12) w darmowym planie F1,
- konfigurujesz ciągłe wdrażanie z GitHub przez Centrum wdrażania i GitHub Actions,
- objaśniasz wygenerowany plik workflow i rolę sekretów `AZUREAPPSERVICE_*`,
- przekazujesz klucze do aplikacji przez ustawienia aplikacji (App Settings) zamiast pliku `.env`,
- znajdujesz przyczynę błędu 503 w dziennikach aplikacji,
- wyjaśniasz, dlaczego historia rozmowy trzymana w pamięci serwera znika po ponownym wdrożeniu.

Plan modułu: najpierw wdrażamy najprostszą aplikację Flask, żeby sprawdzić samą ścieżkę „GitHub → Azure”. Potem aplikację, która odczytuje testowy sekret z ustawień aplikacji. Na końcu czatbota z modułu 04.

```mermaid
flowchart LR
    D[Twój komputer] -- git push --> G[GitHub<br/>repozytorium]
    G -- uruchamia --> A[GitHub Actions<br/>build + deploy]
    A -- logowanie OIDC<br/>i wdrożenie --> W[Azure App Service<br/>app-czatbot-merito]
    S[Ustawienia aplikacji<br/>klucze, endpointy] --> W
    W --> SP[Azure AI Speech]
    W --> L[Azure OpenAI / Gemini]
```

---

## Krok 1. Utwórz aplikację internetową

W portalu wyszukaj **App Services** i kliknij **+ Utwórz → Aplikacja internetowa**.

![Menu Utwórz w App Services](img/05-app-service/01-utworz-aplikacje-internetowa.png)

Na karcie **Podstawowe** wypełnij:

| Pole | Wartość |
|---|---|
| Grupa zasobów | `rg-czatbot-merito` |
| Nazwa | `app-czatbot-merito` (z Twoimi inicjałami, jeśli nazwa jest zajęta) |
| Publikuj | Kod |
| Stos środowiska uruchomieniowego | Python 3.12 |
| System operacyjny | Linux |
| Region | Sweden Central |
| Plan systemu Linux | **Utwórz nową**: `plan-czatbot-merito` |
| Plan cenowy | **Bezpłatna F1** |

> **Uwaga: domyślny plan jest płatny.** Po utworzeniu nowego planu portal sam wybiera **Premium (wersja 3) P0V3**, około 65 USD miesięcznie.
>
> ![Domyślnie wybrany plan P0V3](img/05-app-service/02a-plan-domyslny-p0v3.png)
>
> Rozwiń listę **Plan cenowy** i wybierz **Bezpłatna F1**. Na liście widać szacowane ceny pozostałych planów:
>
> ![Lista planów cenowych](img/05-app-service/02b-plany-cenowe.png)

Po zmianie formularz wygląda tak:

![Formularz z planem F1](img/05-app-service/02-formularz-f1.png)

> **Sprawdź:** w polu **Plan cenowy** jest **Bezpłatna F1 (1 GB pamięci)**.

Na karcie **Wdrożenie** ciągłe wdrażanie jest wyłączone i nie da się go włączyć: dla planu F1 i Linuksa portal nie konfiguruje GitHub Actions przy tworzeniu aplikacji. Zrobimy to po utworzeniu, w Centrum wdrażania (krok 5).

![Karta Wdrożenie: GitHub Actions niedostępne](img/05-app-service/03-wdrozenie-gha-niedostepne.png)

Przejdź do **Przeglądanie + tworzenie** i kliknij **Utwórz**.

![Podsumowanie przed utworzeniem](img/05-app-service/04-przeglad-i-tworzenie.png)

> **Sprawdź:** w podsumowaniu jest **Jednostka SKU: Bezpłatna** i **Szacowane cene - Bezpłatnie**.

Opcja **Spróbuj użyć bezpiecznej unikatowej domyślnej nazwy hosta** jest włączona, dlatego adres aplikacji będzie miał losowy dopisek, np. `app-czatbot-merito-<losowy-ciąg>.swedencentral-01.azurewebsites.net`. Dzięki temu nikt nie zgadnie adresu po samej nazwie aplikacji.

![Wdrożenie zakończone](img/05-app-service/05-wdrozenie-ukonczone.png)

## Krok 2. Otwórz aplikację

Kliknij **Przejdź do zasobu**. Na stronie **Przegląd** znajdziesz **Domenę domyślną**, czyli adres aplikacji, oraz plan **plan-czatbot-merito (F1: 1)**.

![Przegląd aplikacji](img/05-app-service/06-przeglad-aplikacji.png)

Kliknij adres w polu **Domena domyślna**. Aplikacja jeszcze nie ma naszego kodu, więc App Service pokazuje stronę domyślną:

![Domyślna strona App Service](img/05-app-service/07-domyslna-strona.png)

## Krok 3. Ustaw polecenie uruchamiania

App Service musi wiedzieć, jak uruchomić aplikację. Na serwerze nie używamy `flask run` ani `app.run(debug=True)`, tylko serwera **gunicorn**, który jest przeznaczony do pracy produkcyjnej.

Wejdź w **Ustawienia → Konfiguracja → Ustawienia stosu** i w polu **Polecenie uruchamiania** wpisz:

```text
gunicorn --bind=0.0.0.0 --timeout 600 app:app
```

Kliknij **Zastosuj**.

![Polecenie uruchamiania](img/05-app-service/08-polecenie-uruchamiania.png)

| Fragment | Znaczenie |
|---|---|
| `gunicorn` | serwer WSGI, który uruchamia aplikację Flask |
| `--bind=0.0.0.0` | nasłuchuj na wszystkich interfejsach (App Service przekazuje ruch do kontenera) |
| `--timeout 600` | pozwól na długie żądania (rozpoznawanie i synteza mowy) |
| `app:app` | z pliku `app.py` weź obiekt `app` (nasz `Flask(__name__)`) |

> **Uwaga.** Jeśli `app.py` leży w głównym katalogu repozytorium, App Service zwykle sam wykryje aplikację. Jawne polecenie uruchamiania usuwa zgadywanie i ułatwia szukanie błędów.

## Krok 4. Przygotuj repozytorium

App Service wdraża **główny katalog repozytorium**. W nim muszą być `app.py` i `requirements.txt`. Na początek najprostsza aplikacja, żeby sprawdzić samą ścieżkę wdrożenia.

Plik `app.py` (w głównym katalogu repozytorium):

```python
"""Krok 1: najprostsza aplikacja Flask, żeby sprawdzić wdrożenie na App Service."""
from flask import Flask

app = Flask(__name__)


@app.route("/")
def index():
    return "<h1>Czatbot Merit</h1><p>Aplikacja działa na Azure App Service.</p>"


if __name__ == "__main__":
    app.run(debug=True)
```

Plik `requirements.txt` (w głównym katalogu repozytorium):

```text
flask==3.1.3
gunicorn==27.0.1
```

> **Uwaga: `gunicorn` musi być w `requirements.txt`.** Lokalnie go nie używamy (na Windows i tak nie działa), ale na serwerze bez niego aplikacja nie wystartuje.

Zapisz zmiany w repozytorium:

```powershell
git add app.py requirements.txt
git commit -m "Prosta aplikacja do wdrożenia"
```

Jeśli projekt jest już na GitHubie, wyślij zmiany:

```powershell
git push
```

Jeśli projektu nie ma jeszcze na GitHubie, na github.com kliknij **New repository**, nadaj nazwę (np. `czatbot-azure`), wybierz **Private** i nie dodawaj plików README ani `.gitignore` (masz je lokalnie). Potem połącz repozytorium lokalne z GitHubem (adres skopiuj ze strony nowego repozytorium), zmień nazwę gałęzi na `main` (domyślnie może to być `master`) i wyślij ją pierwszy raz:

```powershell
git remote add origin https://github.com/<konto>/czatbot-azure.git
git branch -M main
git push -u origin main
```

> **Sprawdź:** w repozytorium na GitHubie w głównym katalogu są `app.py` i `requirements.txt`, a `.env` **nie** ma (jest w `.gitignore`).

## Krok 5. Połącz Centrum wdrażania z GitHub

Wejdź w **Wdrażanie → Centrum wdrażania**, karta **Ustawienia**:

1. **Źródło:** GitHub. Za pierwszym razem portal poprosi o autoryzację konta GitHub.
2. **Organizacja:** Twoje konto, **Repozytorium:** Twoje repozytorium, **Gałąź:** `main` (albo `master`, jeśli tak nazywa się Twoja gałąź).
3. **Opcja przepływu pracy:** *Dodaj przepływ pracy*. Portal sam utworzy plik workflow w repozytorium.

![Centrum wdrażania: źródło GitHub](img/05-app-service/09-centrum-wdrazania-github.png)

Niżej, w **Ustawieniach uwierzytelniania**, zostaw domyślne **Tożsamość przypisana przez użytkownika** i nową tożsamość `oidc-msi-...`.

![Centrum wdrażania: uwierzytelnianie](img/05-app-service/10-centrum-wdrazania-uwierzytelnianie.png)

To znaczy, że portal utworzy w Azure tożsamość zarządzaną, nada jej uprawnienia do wdrażania tej jednej aplikacji i pozwoli GitHub Actions logować się jako ta tożsamość. GitHub nie dostaje żadnego hasła ani klucza, tylko identyfikatory (o tym w kroku 7).

Kliknij **Podgląd pliku**, żeby zobaczyć workflow przed zapisaniem:

![Podgląd pliku workflow](img/05-app-service/11-podglad-workflow.png)

Zamknij podgląd i kliknij **Zapisz** na górze strony.

> **Sprawdź:** w repozytorium na GitHubie pojawił się nowy commit *Add or update the Azure App Service build and deployment workflow config* i plik `.github/workflows/main_app-czatbot-merito.yml`. Pobierz go do siebie: `git pull`.

## Krok 6. Przeczytaj wygenerowany workflow

Plik `.github/workflows/main_app-czatbot-merito.yml` (wygenerowany przez portal, bez zmian):

```yaml
# Docs for the Azure Web Apps Deploy action: https://github.com/Azure/webapps-deploy
# More GitHub Actions for Azure: https://github.com/Azure/actions
# More info on Python, GitHub Actions, and Azure App Service: https://aka.ms/python-webapps-actions

name: Build and deploy Python app to Azure Web App - app-czatbot-merito

on:
  push:
    branches:
      - 'main'
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read #This is required for actions/checkout

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python version
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      # 🛠️ Local Build Section (Optional)
      # The following section in your workflow is designed to catch build issues early on the client side, before deployment. This can be helpful for debugging and validation. However, if this step significantly increases deployment time and early detection is not critical for your workflow, you may remove this section to streamline the deployment process.
      - name: Create and Start virtual environment and Install dependencies
        run: |
          python -m venv antenv
          source antenv/bin/activate
          pip install -r requirements.txt
                
      # By default, when you enable GitHub CI/CD integration through the Azure portal, the platform automatically sets the SCM_DO_BUILD_DURING_DEPLOYMENT application setting to true. This triggers the use of Oryx, a build engine that handles application compilation and dependency installation (e.g., pip install) directly on the platform during deployment. Hence, we exclude the antenv virtual environment directory from the deployment artifact to reduce the payload size. 
      - name: Upload artifact for deployment jobs
        uses: actions/upload-artifact@v4
        with:
          name: python-app
          path: |
            .
            !antenv/

      # 🚫 Opting Out of Oryx Build
      # If you prefer to disable the Oryx build process during deployment, follow these steps:
      # 1. Remove the SCM_DO_BUILD_DURING_DEPLOYMENT app setting from your Azure App Service Environment variables.
      # 2. Refer to sample workflows for alternative deployment strategies: https://github.com/Azure/actions-workflow-samples/tree/master/AppService
      

  deploy:
    runs-on: ubuntu-latest
    needs: build
    permissions:
      id-token: write #This is required for requesting the JWT
      contents: read #This is required for actions/checkout

    steps:
      - name: Download artifact from build job
        uses: actions/download-artifact@v4
        with:
          name: python-app
      
      - name: Login to Azure
        uses: azure/login@v2
        with:
          client-id: ${{ secrets.AZUREAPPSERVICE_CLIENTID_35E9BC14695842989B1C8C361F08C4D5 }}
          tenant-id: ${{ secrets.AZUREAPPSERVICE_TENANTID_53C8E1FDE5324AFDA7FD7AF1C0E88239 }}
          subscription-id: ${{ secrets.AZUREAPPSERVICE_SUBSCRIPTIONID_460037D1DF05436290BA48AB5517D129 }}

      - name: 'Deploy to Azure Web App'
        uses: azure/webapps-deploy@v3
        id: deploy-to-webapp
        with:
          app-name: 'app-czatbot-merito'
          slot-name: 'Production'
          
```

Omówienie po kolei:

| Linie | Co robią |
|---|---|
| `name:` | nazwa workflow widoczna na karcie **Actions** w GitHubie |
| `on: push: branches: - 'main'` | workflow uruchamia się po każdym `git push` do gałęzi `main` |
| `workflow_dispatch:` | można go też uruchomić ręcznie przyciskiem **Run workflow** |
| `jobs:` | workflow ma dwa zadania (*jobs*): `build` i `deploy` |
| `build: runs-on: ubuntu-latest` | zadanie `build` działa na maszynie wirtualnej Ubuntu udostępnianej przez GitHub |
| `permissions: contents: read` | zadanie może tylko czytać repozytorium |
| `actions/checkout@v4` | pobiera kod z repozytorium na maszynę |
| `actions/setup-python@v5` z `python-version: '3.12'` | instaluje Pythona w tej samej wersji co na App Service |
| `python -m venv antenv` … `pip install -r requirements.txt` | próbna instalacja pakietów: jeśli w `requirements.txt` jest błąd, workflow zatrzyma się już tutaj |
| `actions/upload-artifact@v4` | pakuje kod (bez `antenv/`) jako *artefakt*, czyli plik przekazywany do następnego zadania |
| `deploy: needs: build` | zadanie `deploy` startuje dopiero po udanym `build` |
| `permissions: id-token: write` | pozwala poprosić GitHub o token OIDC, którym zadanie przedstawi się w Azure |
| `actions/download-artifact@v4` | pobiera artefakt z zadania `build` |
| `azure/login@v2` z `client-id`, `tenant-id`, `subscription-id` | logowanie do Azure jako tożsamość `oidc-msi-...`; wartości pochodzą z sekretów `secrets.AZUREAPPSERVICE_*` |
| `azure/webapps-deploy@v3` z `app-name` | wysyła kod do aplikacji `app-czatbot-merito` w gnieździe `Production` |

Komentarz w pliku wspomina o ustawieniu `SCM_DO_BUILD_DURING_DEPLOYMENT`. Portal dodał je do ustawień aplikacji z wartością `true`: po otrzymaniu kodu App Service sam instaluje pakiety z `requirements.txt` (robi to narzędzie Oryx). Dlatego katalog `antenv/` z maszyny GitHuba nie jest wysyłany.

## Krok 7. Sprawdź przebieg w GitHub Actions i sekrety

Zapisanie ustawień w Centrum wdrażania dodało commit, a commit uruchomił workflow. Otwórz w repozytorium kartę **Actions** i kliknij przebieg:

![Przebieg workflow: build i deploy](img/05-app-service/12-github-actions-przebieg.png)

> **Sprawdź:** oba zadania, **build** i **deploy**, mają zielony znaczek. Całość trwa 1–2 minuty.

Teraz zobacz, skąd workflow wziął identyfikatory do logowania. Wejdź w **Settings → Secrets and variables → Actions**:

![Sekrety repozytorium dodane przez Centrum wdrażania](img/05-app-service/13-github-secrets.png)

Centrum wdrażania dodało trzy sekrety: `AZUREAPPSERVICE_CLIENTID_…`, `AZUREAPPSERVICE_TENANTID_…` i `AZUREAPPSERVICE_SUBSCRIPTIONID_…`. To identyfikatory tożsamości, katalogu i subskrypcji, **nie hasła**. Logowanie działa bez hasła dzięki OIDC: GitHub wystawia dla przebiegu workflow krótkotrwały token, a Azure ufa tokenom z tego repozytorium i tej gałęzi.

**GitHub Secrets** to zaszyfrowane wartości przechowywane w repozytorium. Workflow odczytuje je jako `${{ secrets.NAZWA }}`. Po zapisaniu nie da się ich odczytać w interfejsie, można je tylko nadpisać. W logach workflow GitHub zamienia je na `***`.

> **Uwaga: pierwszy przebieg może się nie udać.** Zdarza się, że zadanie **deploy** za pierwszym razem kończy się błędem *No subscriptions found* i *Login failed*. Uprawnienia nowej tożsamości potrzebują chwili, żeby zacząć działać. Wystarczy ponowić przebieg: **Re-run jobs → Re-run failed jobs**.

## Krok 8. Sprawdź aplikację

Otwórz adres aplikacji. Nowa wersja pojawia się zwykle 30–60 sekund po zakończeniu workflow, bo App Service musi jeszcze zainstalować pakiety i uruchomić kontener.

![Aplikacja z kroku 4 na App Service](img/05-app-service/14-aplikacja-krok1.png)

> **Sprawdź:** zamiast domyślnej strony App Service widzisz nagłówek **Czatbot Merit**. Od teraz każdy `git push` do `main` publikuje nową wersję.

> **Uwaga: plan F1.** Darmowy plan nie ma opcji *Zawsze włączone*: po kilkunastu minutach bez ruchu aplikacja jest usypiana, a pierwsze wejście po przerwie trwa dłużej. F1 ma też dzienny limit czasu procesora. Na zajęcia to wystarcza.

## Krok 9. Odczytaj ustawienie z App Settings

Lokalnie klucze trzymamy w pliku `.env`. Na serwerze pliku `.env` nie ma (i nie może go być w repozytorium). Zamiast niego App Service ma **ustawienia aplikacji** (*App Settings*): pary nazwa = wartość, które App Service przekazuje aplikacji jako **zmienne środowiskowe**. Kod czyta je tak samo jak wartości z `.env`: `os.getenv("NAZWA")`.

Sprawdzimy to na testowym sekrecie. Podmień `app.py` w głównym katalogu repozytorium:

```python
"""Krok 2: aplikacja odczytuje ustawienie z App Settings (zmienną środowiskową).

Lokalnie wartość pochodzi z pliku .env, a na App Service z ustawień aplikacji
(Environment variables). Kod jest w obu przypadkach ten sam.
"""
import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()  # na App Service nie ma pliku .env, więc nic się nie wczyta i to jest w porządku

app = Flask(__name__)


def mask(value: str | None) -> str:
    """Nigdy nie pokazujemy całego sekretu: tylko długość i 4 ostatnie znaki."""
    if not value:
        return "(brak)"
    return f"{'*' * 8}{value[-4:]} (długość: {len(value)})"


@app.route("/")
def index():
    test_secret = os.getenv("TEST_SECRET")
    # WEBSITE_SITE_NAME ustawia samo App Service, lokalnie jej nie ma.
    site_name = os.getenv("WEBSITE_SITE_NAME", "(uruchomione lokalnie)")
    return (
        "<h1>Czatbot Merit</h1>"
        f"<p>Aplikacja: {site_name}</p>"
        f"<p>TEST_SECRET: {mask(test_secret)}</p>"
    )


if __name__ == "__main__":
    app.run(debug=True)
```

Doszedł `python-dotenv`, więc podmień też `requirements.txt`:

```text
flask==3.1.3
gunicorn==27.0.1
python-dotenv==1.2.4
```

Funkcja `mask()` pokazuje tylko długość i 4 ostatnie znaki. Całego sekretu nie wyświetlamy nigdy, nawet w aplikacji testowej.

```powershell
git add app.py requirements.txt
git commit -m "Odczyt TEST_SECRET z ustawień aplikacji"
git push
```

Po wdrożeniu aplikacja pokazuje, że sekretu jeszcze nie ma:

![TEST_SECRET: brak](img/05-app-service/15-aplikacja-sekret-brak.png)

Dodaj go w portalu. Wejdź w **Ustawienia → Zmienne środowiskowe**, karta **Ustawienia aplikacji**. Na liście jest już `SCM_DO_BUILD_DURING_DEPLOYMENT` z kroku 6.

![Zmienne środowiskowe aplikacji](img/05-app-service/16-zmienne-srodowiskowe.png)

Kliknij **+ Dodaj**, wpisz **Nazwę** `TEST_SECRET` i dowolną **Wartość**, np. `sekret-testowy-merito-1234`. Pola **Ustawienie miejsca wdrożenia** nie zaznaczaj. Kliknij **Zastosuj** w panelu.

![Dodawanie ustawienia TEST_SECRET](img/05-app-service/17-dodaj-test-secret.png)

Ustawienie jest na liście, ale jeszcze niezapisane. Kliknij **Zastosuj** na dole strony, a potem **Potwierdź**. Portal ostrzega, że aplikacja zostanie uruchomiona ponownie: zmienne środowiskowe są odczytywane przy starcie procesu.

![TEST_SECRET na liście ustawień](img/05-app-service/17b-zastosuj.png)

Odśwież stronę aplikacji (po restarcie może to potrwać około minuty):

![TEST_SECRET odczytany z ustawień aplikacji](img/05-app-service/18-aplikacja-sekret-ok.png)

> **Sprawdź:** aplikacja pokazuje `********1234 (długość: 26)`. Ten sam kod uruchomiony lokalnie wziąłby wartość z `.env`.

Wartości ustawień są zapisane w Azure i nie trafiają ani do repozytorium, ani do GitHuba. To zalecany sposób przekazywania kluczy do aplikacji.

## Krok 10. Wdróż czatbota z modułu 04

Skopiuj do głównego katalogu repozytorium pliki czatbota z `04-czatbot-glosowy/krok2-odpowiedz-glosem/`: `app.py`, `llm.py`, `speech_service.py` oraz foldery `static/` i `templates/`. Plik `requirements.txt` to pakiety z modułu 04 i `gunicorn`:

```text
azure-cognitiveservices-speech==1.53.1
openai==3.63.0
google-genai==3.7.0
python-dotenv==1.2.4
flask==3.1.3
gunicorn==27.0.1
```

```powershell
git add .
git status
git commit -m "Czatbot głosowy z modułu 04"
git push
```

> **Sprawdź:** przed `git commit` przeczytaj wynik `git status`. Na liście nie może być `.env`.

Workflow kończy się sukcesem, ale strona aplikacji pokazuje błąd:

![Błąd 503 Service Unavailable](img/05-app-service/19-blad-503.png)

## Krok 11. Znajdź przyczynę w dziennikach

Błąd 503 mówi tylko, że aplikacja nie odpowiada. Przyczynę trzeba znaleźć w dziennikach. Najpierw włącz zapisywanie dzienników aplikacji: **Monitorowanie → Dzienniki usługi App Service**, **Rejestrowanie aplikacji: System plików**, **Okres przechowywania (dni):** `3`, **Zapisz**.

![Włączenie dzienników aplikacji](img/05-app-service/20-dzienniki-system-plikow.png)

Potem otwórz **Monitorowanie → Rejestruj strumień**. Jeśli widok jest pusty, wyłącz przełącznik **Wypróbuj nasze środowisko w wersji zapoznawczej** i użyj klasycznego widoku. Przewiń na koniec:

![KeyError w strumieniu dzienników](img/05-app-service/21-strumien-keyerror.png)

Przyczyna: `KeyError: 'FLASK_SECRET_KEY'` w linii `app.secret_key = os.environ["FLASK_SECRET_KEY"]`. Lokalnie ta zmienna była w `.env`, a na serwerze jeszcze nikt jej nie ustawił. Gunicorn nie mógł zaimportować aplikacji (*Worker failed to boot*), więc kontener się zatrzymał.

> **Uwaga.** Pierwsze wpisy w strumieniu mogą być stare. Szukaj najnowszych znaczników czasu na dole.

## Krok 12. Dodaj klucze w ustawieniach aplikacji

Dodaj w **Zmiennych środowiskowych** te same zmienne, które masz w `.env` (wartości skopiuj z pliku `.env` albo z portalu):

| Nazwa | Skąd wartość |
|---|---|
| `SPEECH_KEY`, `SPEECH_ENDPOINT` | zasób Speech → **Klucze i punkt końcowy** |
| `TTS_VOICE` | np. `pl-PL-ZofiaNeural` |
| `LLM_PROVIDER` | `azure` albo `gemini` |
| `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION` | jak w `.env` (przy `LLM_PROVIDER=azure`) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | jak w `.env` (przy `LLM_PROVIDER=gemini`) |
| `FLASK_SECRET_KEY` | **nowa** losowa wartość, nie ta z `.env` |

Nową wartość `FLASK_SECRET_KEY` wygenerujesz poleceniem:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Wiele ustawień naraz wygodniej dodać przyciskiem **Edycja zaawansowana**: otwiera listę ustawień w formacie JSON, do której dopisujesz kolejne pozycje `{"name": "...", "value": "...", "slotSetting": false}`.

> **Uwaga.** Edycja zaawansowana pokazuje wszystkie wartości jawnie, łącznie z kluczami.

Po **Zastosuj** i **Potwierdź** lista wygląda tak:

![Ustawienia aplikacji czatbota](img/05-app-service/22-ustawienia-czatbota.png)

Odśwież stronę aplikacji, kliknij **Mów** i przedstaw się, a potem zapytaj o imię:

![Czatbot głosowy na App Service](img/05-app-service/23-czatbot-na-azure.png)

> **Sprawdź:** czatbot odpowiada głosem i pamięta imię z poprzedniego pytania. Mikrofon działa, bo strona jest serwowana przez HTTPS: przeglądarka udostępnia mikrofon tylko stronom HTTPS i `localhost`.

## Krok 13. Wdróż ponownie i sprawdź pamięć

Zrób dowolną drobną zmianę w kodzie (np. `MAX_HISTORY = 12` w `app.py`), `commit` i `push`. Po wdrożeniu odśwież stronę czatbota w tej samej karcie:

![Po ponownym wdrożeniu historia zniknęła](img/05-app-service/24-pamiec-utracona.png)

Historia rozmowy zniknęła, a na pytanie „Jak mam na imię?” czatbot odpowiada, że nie zna imienia. Przyczyna jest w kodzie z modułu 04:

```python
conversations: dict[str, list[dict]] = {}
```

Historie rozmów są w **pamięci procesu**. Każde wdrożenie, zmiana ustawień aplikacji, restart albo uśpienie aplikacji w planie F1 uruchamia nowy proces z pustym słownikiem. Ciasteczko sesji w przeglądarce nadal ma identyfikator rozmowy, ale na serwerze nie ma już pod nim żadnej historii.

Ten sam problem pojawia się przy skalowaniu: dwie instancje aplikacji mają dwa osobne słowniki. Rozwiązanie to trzymanie historii poza procesem aplikacji, w bazie danych. Tym zajmiemy się w [module 05a](05a-cosmos-db.md) (Cosmos DB).

---

## Dodatkowo: klucze przesyłane z GitHub Secrets

Ustawienia aplikacji można też ustawiać z workflow. Klucze trzymasz wtedy w GitHubie: sekrety w **Settings → Secrets and variables → Actions**, zakładka **Secrets**, a zwykłe wartości (bez tajemnic) w zakładce **Variables**. Workflow wpisuje je do ustawień aplikacji przy każdym wdrożeniu.

Przykładowy krok, dopisany w zadaniu `deploy` po kroku `Login to Azure` (z przykładowym sekretem `SPEECH_KEY` i zmienną `LLM_PROVIDER`):

```yaml
# Fragment pliku .github/workflows/main_app-czatbot-merito.yml
# Dodatkowy krok w zadaniu "deploy", wstawiony PO kroku "Login to Azure".
# Ustawia App Settings aplikacji z GitHub Secrets (sekrety) i GitHub Variables (zwykłe wartości).

      - name: Set App Settings from GitHub
        run: |
          az webapp config appsettings set \
            --name app-czatbot-merito \
            --resource-group rg-czatbot-merito \
            --settings \
              SPEECH_KEY="${{ secrets.SPEECH_KEY }}" \
              LLM_PROVIDER="${{ vars.LLM_PROVIDER }}" \
            --output none
```

`${{ secrets.SPEECH_KEY }}` odczytuje sekret, a `${{ vars.LLM_PROVIDER }}` zmienną. Tożsamość `oidc-msi-...` ma uprawnienia do tej aplikacji, więc może zmieniać jej ustawienia.

Ten wariant ma sens, gdy kilka środowisk (np. testowe i produkcyjne) konfigurujesz z jednego miejsca albo gdy chcesz, żeby konfiguracja zmieniała się razem z kodem. Wariant z portalu (krok 12) jest prostszy: klucze nie opuszczają Azure, jest mniej miejsc, w których mogą wyciec, i nie trzeba zmieniać workflow.

> **Dodatkowo: Managed Identity i Key Vault.** Klucz w ustawieniach aplikacji widzi każdy, kto ma dostęp do aplikacji w portalu. Dwa kolejne poziomy ochrony:
> - **Odwołania do Key Vault:** klucz leży w Azure Key Vault, a ustawienie aplikacji ma wartość `@Microsoft.KeyVault(SecretUri=https://<magazyn>.vault.azure.net/secrets/<nazwa>/)`. Aplikacja nadal czyta zwykłą zmienną środowiskową, a App Service pobiera wartość z magazynu swoją tożsamością zarządzaną (**Ustawienia → Tożsamość**), która dostaje rolę *Key Vault Secrets User*.
> - **Bez kluczy:** usługi Azure AI (Speech, Azure OpenAI) przyjmują logowanie tożsamością zarządzaną. Aplikacja dostaje rolę RBAC na zasobie (np. *Cognitive Services User*) i w ogóle nie potrzebuje klucza. Wymaga to zmiany kodu (`DefaultAzureCredential` z pakietu `azure-identity`).

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| plan kosztuje kilkadziesiąt USD miesięcznie | portal domyślnie wybrał P0V3 | przy tworzeniu wybierz **Bezpłatna F1** (krok 1) |
| zadanie **deploy**: *No subscriptions found*, *Login failed* | uprawnienia nowej tożsamości jeszcze nie działają | odczekaj chwilę i **Re-run failed jobs** |
| wciąż widać domyślną stronę App Service albo starą wersję | wdrożenie i start kontenera jeszcze trwają | odczekaj 1–2 minuty i odśwież |
| 503, w dzienniku `ModuleNotFoundError: No module named 'app'` | brak `app.py` w głównym katalogu repozytorium albo złe polecenie uruchamiania | sprawdź strukturę repozytorium i krok 3 |
| 503, w dzienniku `gunicorn: command not found` | brak `gunicorn` w `requirements.txt` | dopisz `gunicorn==27.0.1` |
| 503, w dzienniku `KeyError: '...'` | brak zmiennej w ustawieniach aplikacji | dodaj ją w **Zmiennych środowiskowych** (krok 12) |
| strumień dzienników jest pusty | wyłączone dzienniki aplikacji albo widok zapoznawczy | krok 11: **System plików** i widok klasyczny |
| zmienione ustawienie nie działa | aplikacja nie została zapisana albo jeszcze się restartuje | **Zastosuj → Potwierdź**, odczekaj minutę |
| przeglądarka nie pyta o mikrofon | strona otwarta przez `http://` | używaj adresu `https://` |
| historia rozmowy znika | historia w pamięci procesu | krok 13 i moduł 05a |

## Zadanie

Dodaj do czatbota stronę `/health`, która zwraca JSON z informacją, czy aplikacja ma wszystkie potrzebne ustawienia, **bez pokazywania ich wartości**, np. `{"SPEECH_KEY": true, "FLASK_SECRET_KEY": true, "LLM_PROVIDER": "azure"}`. Lista wymaganych zmiennych ma zależeć od `LLM_PROVIDER` (inne dla `azure`, inne dla `gemini`).

Wdróż zmianę przez `git push`, usuń na chwilę jedno ustawienie w portalu i sprawdź, co pokazuje `/health`. Potem przywróć ustawienie.

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Co uruchamia workflow wygenerowany przez Centrum wdrażania i z jakich dwóch zadań się składa?
2. Dlaczego sekrety `AZUREAPPSERVICE_*` w GitHubie nie są hasłami i jak GitHub Actions loguje się do Azure?
3. Skąd aplikacja na App Service bierze wartości, które lokalnie są w pliku `.env`?
4. Aplikacja zwraca 503. Gdzie szukasz przyczyny i co trzeba wcześniej włączyć?
5. Dlaczego historia rozmowy znika po ponownym wdrożeniu i co by się stało przy dwóch instancjach aplikacji?

## Sprzątanie

Jeśli przechodzisz do modułu 05a, niczego nie usuwaj.

Po zakończeniu pracy:
- usuń grupę zasobów (aplikacja, plan i tożsamość `oidc-msi-...` są w niej): `az group delete -n rg-czatbot-merito --yes --no-wait`;
- w repozytorium na GitHubie usuń sekrety `AZUREAPPSERVICE_*` (**Settings → Secrets and variables → Actions**) i plik workflow, albo wyłącz workflow na karcie **Actions**. Bez aplikacji w Azure każdy `push` kończyłby się błędem wdrożenia.

## Zadania dodatkowe

1. Wdróż aplikację z `LLM_PROVIDER=gemini`, zmieniając tylko ustawienia aplikacji, bez zmiany kodu. Ile czasu minęło od kliknięcia **Potwierdź** do pierwszej odpowiedzi z Gemini?
2. Dodaj do workflow krok, który po wdrożeniu sprawdza stronę aplikacji (np. `curl --fail` na adres `/health` z zadania) i oznacza przebieg jako nieudany, jeśli aplikacja nie odpowiada.
3. Przenieś `FLASK_SECRET_KEY` do Azure Key Vault i ustaw w aplikacji odwołanie `@Microsoft.KeyVault(...)` (ramka „Dodatkowo: Managed Identity i Key Vault”).
