# 03a. Odtworzenie zasobów z Azure CLI

*Opracował: Bartosz Bryniarski*

**Cel:** odtworzyć usunięte zasoby (Speech, Azure OpenAI, wdrożenie modelu) kilkoma poleceniami Azure CLI i poznać mechanizm *soft delete*.
**Czas:** ~20 min. **Wymagania:** moduły [00](00-przygotowanie.md) i [03](03-llm.md), zainstalowane Azure CLI albo Cloud Shell.

**Efekty uczenia się.** Po ukończeniu modułu:
- tworzysz grupę zasobów, zasób Speech, zasób Azure OpenAI i wdrożenie modelu poleceniami Azure CLI,
- wyjaśniasz, czym jest *soft delete* i dlaczego blokuje nazwę usuniętego zasobu,
- wybierasz między przywróceniem (`recover`) a trwałym usunięciem (`purge`) zasobu,
- odczytujesz klucze z linii komend i zapisujesz je w `.env`.

Po zajęciach usunęliśmy grupę zasobów `rg-czatbot-merito`, żeby nie płacić za noc. Teraz odtworzymy ją bez klikania w portalu. Ten sam efekt w portalu zajął kilkanaście kroków, tu wystarczy kilka poleceń.

> **Gdzie wpisywać polecenia?** W terminalu na swoim komputerze (PowerShell z zainstalowanym Azure CLI) albo w **Cloud Shell** w portalu Azure. Każde polecenie mieści się w jednej linii, więc działa tak samo w PowerShell i w Bash.
>
> Nazwy zasobów muszą być unikalne. Jeśli w poprzednich modułach dodałeś do nazw swoje inicjały, używaj tych samych nazw także tutaj.

> **Grupa nadal istnieje?** Moduł zaczyna się od stanu, w którym grupy `rg-czatbot-merito` nie ma, a zasoby Speech i Azure OpenAI są w koszu. Jeśli Twoja grupa nadal istnieje, usuń ją i poczekaj na koniec usuwania (kilka minut):
>
> `az group delete -n rg-czatbot-merito --yes`

---

## Krok 1. Zaloguj się i sprawdź subskrypcję

```powershell
az login
az account show --query "{name:name, state:state}" -o table
```

```text
Name                           State
-----------------------------  -------
Subskrypcja platformy Azure 1  Enabled
```

> **Uwaga.** Jeśli logowanie kończy się komunikatem *The refresh token has expired due to inactivity* i *No subscriptions found*, zaloguj się wprost do swojego katalogu (identyfikator jest w komunikacie): `az login --tenant <identyfikator-katalogu>`.

## Krok 2. Utwórz grupę zasobów

```powershell
az group create -n rg-czatbot-merito -l swedencentral --tags kurs=czatbot -o table
```

```text
Location       Name
-------------  -----------------
swedencentral  rg-czatbot-merito
```

## Krok 3. Spróbuj utworzyć zasób Speech

```powershell
az cognitiveservices account create -n speech-czatbot-merito -g rg-czatbot-merito -l swedencentral --kind SpeechServices --sku F0 --yes
```

Jeśli zasób o tej nazwie był niedawno usunięty, zobaczysz błąd:

```text
ERROR: (FlagMustBeSetForRestore) An existing resource with ID '/subscriptions/.../resourceGroups/rg-czatbot-merito/providers/Microsoft.CognitiveServices/accounts/speech-czatbot-merito' has been soft-deleted. To restore the resource, you must specify 'restore' to be 'true' in the property. If you don't want to restore existing resource, please purge it first.
```

To **soft delete**. Usunięty zasób usług AI nie znika od razu: przez jakiś czas leży w koszu, z którego można go przywrócić. Do tego czasu jego nazwa jest zajęta. Zobacz, co leży w koszu:

```powershell
az cognitiveservices account list-deleted --query "[].{name:name, kind:kind, location:location, deleted:properties.deletionDate, purge:properties.scheduledPurgeDate}" -o table
```

```text
Name                   Kind            Location       Deleted                       Purge
---------------------  --------------  -------------  ----------------------------  ----------------------------
speech-czatbot-merito  SpeechServices  swedencentral  2026-12-05T13:58:17.7006164Z  2026-12-07T13:58:17.7006164Z
openai-czatbot-merito  OpenAI          swedencentral  2026-12-05T14:01:46.0461376Z  2026-12-07T14:01:46.0461376Z
```

> **Sprawdź:** kolumna *Location* to region, w którym zasób był przed usunięciem. Ten sam region podajesz w `-l` przy `recover` i `purge`. Kolumna *Purge* to termin trwałego usunięcia: **48 godzin** po usunięciu zasobu.

Masz trzy wyjścia:

| Sposób | Polecenie | Kiedy |
|---|---|---|
| przywrócić zasób | `az cognitiveservices account recover` | chcesz odzyskać zasób z jego ustawieniami |
| usunąć trwale i utworzyć od nowa | `az cognitiveservices account purge`, potem `create` | chcesz czysty zasób o tej samej nazwie |
| użyć innej nazwy | `create` z nową nazwą | nie chcesz czekać ani niczego usuwać |

Pokażemy dwa pierwsze: Speech przywrócimy, a Azure OpenAI utworzymy od nowa.

> **Uwaga: limit F0.** Jeśli przy tworzeniu nowego zasobu Speech F0 dostaniesz błąd o limicie darmowej warstwy, sprawdź kosz. Zasób w soft delete może zajmować limit, dopóki go nie przywrócisz albo trwale nie usuniesz.

## Krok 4. Przywróć zasób Speech

```powershell
az cognitiveservices account recover -n speech-czatbot-merito -g rg-czatbot-merito -l swedencentral
az cognitiveservices account show -n speech-czatbot-merito -g rg-czatbot-merito --query "{sku:sku.name, state:properties.provisioningState, endpoint:properties.endpoint}" -o table
```

```text
Sku    State      Endpoint
-----  ---------  --------------------------------------------------
F0     Succeeded  https://swedencentral.api.cognitive.microsoft.com/
```

> **Uwaga: przywrócony zasób ma te same klucze.** Klucz Speech po przywróceniu jest taki sam jak przed usunięciem, więc plik `.env` nie wymaga zmian. Jeśli klucz kiedykolwiek wyciekł, po przywróceniu **zregeneruj go**: `az cognitiveservices account keys regenerate -n speech-czatbot-merito -g rg-czatbot-merito --key-name key1`.

## Krok 5. Usuń trwale i utwórz od nowa zasób Azure OpenAI

Trwałe usunięcie z kosza (**nieodwracalne**):

```powershell
az cognitiveservices account purge -n openai-czatbot-merito -g rg-czatbot-merito -l swedencentral
```

Utworzenie zasobu:

```powershell
az cognitiveservices account create -n openai-czatbot-merito -g rg-czatbot-merito -l swedencentral --kind OpenAI --sku S0 --custom-domain openai-czatbot-merito --yes --query "{state:properties.provisioningState, endpoint:properties.endpoint}" -o table
```

```text
State      Endpoint
---------  -----------------------------------------------
Succeeded  https://openai-czatbot-merito.openai.azure.com/
```

Parametr `--custom-domain` nadaje zasobowi własny adres `https://<nazwa>.openai.azure.com/`, taki sam jak przy tworzeniu w portalu. Bez niego adres byłby wspólny dla regionu, tak jak w zasobie Speech powyżej. Tworzenie trwa około półtorej minuty.

## Krok 6. Wdróż model

Najpierw sprawdź, w jakiej wersji model jest dostępny w regionie:

```powershell
az cognitiveservices model list -l swedencentral --query "[?model.name=='gpt-4.1-nano' && kind=='OpenAI'].{version:model.version, retire:model.deprecation.inference}" -o table
```

```text
Version     Retire
----------  --------------------
2025-04-14  2027-04-14T00:00:00Z
```

Wdróż model (typ *Global Standard*, jak w portalu):

```powershell
az cognitiveservices account deployment create -n openai-czatbot-merito -g rg-czatbot-merito --deployment-name gpt-4.1-nano --model-name gpt-4.1-nano --model-version 2025-04-14 --model-format OpenAI --sku-name GlobalStandard --sku-capacity 10 -o table
```

| Parametr | Znaczenie |
|---|---|
| `--deployment-name` | nazwa wdrożenia, której używamy w kodzie (`AZURE_OPENAI_DEPLOYMENT`) |
| `--model-name`, `--model-version` | który model i w jakiej wersji |
| `--sku-name GlobalStandard` | typ wdrożenia *Standard globalny* |
| `--sku-capacity 10` | limit: 10 tysięcy tokenów na minutę, w zupełności wystarczy na zajęcia |

> **Sprawdź:** w wyniku jest `Succeeded`.

## Krok 7. Zaktualizuj `.env`

Klucz Speech się nie zmienił (krok 4). Nowy zasób Azure OpenAI ma nowy klucz. Odczytaj go:

```powershell
az cognitiveservices account keys list -n openai-czatbot-merito -g rg-czatbot-merito --query key1 -o tsv
```

Wklej wynik do `.env` jako `AZURE_OPENAI_API_KEY`. Pozostałe zmienne (`AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`) zostają bez zmian, bo nazwy zasobu i wdrożenia są takie same jak w module 03.

> **Uwaga.** Polecenie wypisuje klucz na ekranie.

## Krok 8. Sprawdź, czy wszystko działa

W głównym folderze projektu (z aktywnym środowiskiem `venv`):

```powershell
python 00-przygotowanie/check_setup.py
cd 03-llm\a-bez-pamieci
python chat_once.py
```

> **Sprawdź:** `check_setup.py` kończy się komunikatem *Wszystko gotowe!*, a `chat_once.py` wypisuje odpowiedź modelu. Możesz przejść do [modułu 04](04-czatbot-glosowy.md).

---

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| `FlagMustBeSetForRestore … has been soft-deleted` | zasób o tej nazwie jest w koszu | `recover` albo `purge` (krok 3) |
| `az` nie jest rozpoznawane | brak Azure CLI | zainstaluj Azure CLI albo użyj Cloud Shell |
| *No subscriptions found* po `az login` | wygasłe logowanie do katalogu | `az login --tenant <identyfikator-katalogu>` |
| `401` w `chat_once.py` | stary klucz OpenAI w `.env` | wklej klucz z kroku 7 |
| `404 DeploymentNotFound` | wdrożenie jeszcze się nie uruchomiło albo inna nazwa | odczekaj minutę, sprawdź `--deployment-name` |

## Zadanie

Napisz skrypt `odtworz.ps1` (albo `odtworz.sh` dla Cloud Shell), który jednym uruchomieniem tworzy wszystkie zasoby z tego modułu. Nazwy zasobów i region trzymaj w zmiennych na początku skryptu.

Uruchom skrypt **dwa razy** pod rząd. Co się dzieje przy drugim uruchomieniu i dlaczego? Zapamiętaj odpowiedź, wrócimy do niej przy Terraformie (moduł 06).

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Czym jest *soft delete* i dlaczego nie można od razu utworzyć zasobu o tej samej nazwie?
2. Czym różni się `recover` od `purge`? Który z nich jest nieodwracalny?
3. Dlaczego po przywróceniu zasobu, którego klucz wyciekł, trzeba zregenerować klucz?
4. Po co przy tworzeniu zasobu Azure OpenAI podajemy `--custom-domain`?
5. Co oznacza `--sku-capacity 10` przy wdrożeniu modelu?

## Sprzątanie

Po zajęciach usuń grupę zasobów:

```powershell
az group delete -n rg-czatbot-merito --yes --no-wait
```

Zasoby Speech i Azure OpenAI znów trafią do kosza na 48 godzin. Jeśli chcesz od razu zwolnić nazwy, usuń je trwale poleceniem `purge` (krok 5).

## Zadania dodatkowe

1. Zamiast wklejać klucz ręcznie, napisz polecenie, które od razu dopisuje go do `.env` (w PowerShell: `Add-Content`). Sprawdź, że w pliku nie ma potem dwóch wierszy `AZURE_OPENAI_API_KEY`.
2. Znajdź w pomocy (`az cognitiveservices account deployment create --help`) inne typy wdrożeń niż `GlobalStandard` i porównaj ich ceny w cenniku Azure OpenAI.
