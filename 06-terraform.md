# 06. Terraform: cała infrastruktura jako kod

*Opracował: Bartosz Bryniarski*

**Cel:** odtworzyć całą infrastrukturę czatbota z modułów 05 i 05a jednym poleceniem `terraform apply`, z kluczami podpiętymi automatycznie.
**Czas:** ~60 min. **Wymagania:** moduły [05](05-app-service-gha.md) i [05a](05a-cosmos-db.md), Azure CLI.

**Efekty uczenia się.** Po ukończeniu modułu:
- instalujesz Terraform i łączysz go z subskrypcją przez Azure CLI,
- wyjaśniasz rolę bloków `terraform`, `provider`, `resource` i `output` oraz pliku state,
- uruchamiasz cykl `init`, `plan`, `apply`, `destroy` i czytasz wynik `plan`,
- opisujesz infrastrukturę czatbota (App Service, Speech, Azure OpenAI, Cosmos DB) w jednym pliku `main.tf`,
- przekazujesz klucze z utworzonych zasobów do App Settings bez ręcznego kopiowania,
- wyjaśniasz, dlaczego plik state trzeba chronić jak hasło.

Przez kilka modułów klikaliśmy zasoby w portalu: aplikację, plan, Speech, Azure OpenAI, Cosmos DB, a potem przepisywaliśmy klucze do **Zmiennych środowiskowych**. Terraform robi to samo z pliku tekstowego:

| | Portal / Azure CLI | Terraform |
|---|---|---|
| opis infrastruktury | kroki do wykonania („kliknij, wpisz, utwórz”) | stan docelowy („ma istnieć aplikacja z takimi ustawieniami”) |
| drugie uruchomienie | błąd albo duplikat | „No changes”: wszystko już jest |
| zmiana ustawienia | ręcznie, w każdym środowisku | zmiana w pliku, `apply` |
| klucze | kopiowane ręcznie | przekazywane w kodzie z zasobu do zasobu |
| usunięcie | zasób po zasobie albo cała grupa | `terraform destroy` |
| historia zmian | dziennik aktywności | plik w repozytorium Git |

**Podział pracy zostaje taki jak w module 05:** Terraform stawia **infrastrukturę** (zasoby i ich ustawienia), a **kod aplikacji** nadal wdraża GitHub Actions po każdym `git push`.

> **Terraform a Bicep.** Bicep opisuje zasoby tylko w Azure. Terraform (firmy HashiCorp) obsługuje setki dostawców (Azure, AWS, Google Cloud, GitHub…) jednym językiem HCL. Drugą różnicą jest plik **state**: Terraform zapisuje w nim, co utworzył, i porównuje go z planem i z rzeczywistością.

---

## Krok 1. Zainstaluj Terraform

W PowerShell:

```powershell
winget install --id Hashicorp.Terraform -e
```

Zamknij i otwórz terminal ponownie (instalator zmienia zmienną `PATH`), potem sprawdź:

```powershell
terraform version
```

```text
Terraform v1.17.2
on windows_amd64
```

W VS Code doinstaluj rozszerzenie **HashiCorp Terraform**: podświetla składnię i podpowiada nazwy atrybutów.

## Krok 2. Zaloguj się do Azure

Terraform korzysta z logowania Azure CLI. Nie potrzebuje osobnych kluczy:

```powershell
az login
az account show --query "{name:name, id:id}" -o table
```

> **Sprawdź:** `az account show` pokazuje subskrypcję, w której mają powstać zasoby. Jeśli masz kilka subskrypcji, wybierz właściwą: `az account set --subscription "<nazwa>"`.

## Krok 3. Napisz pierwszy plik: sama grupa zasobów

Zanim opiszemy cały czatbot, przećwiczymy cykl pracy na jednym zasobie. Utwórz pusty folder `terraform-test` i w nim plik `main.tf`:

```hcl
# Pierwszy plik Terraform: tylko grupa zasobów.

terraform {
  required_version = ">= 1.9"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-terraform-test"
  location = "swedencentral"
  tags = {
    kurs = "czatbot"
  }
}

output "resource_group_id" {
  value = azurerm_resource_group.rg.id
}
```

| Blok | Co robi |
|---|---|
| `terraform { required_providers … }` | jakich dostawców (*providers*) potrzebujemy i w jakich wersjach; `~> 5.16` oznacza „5.16 lub nowsza, ale nie 6.0” |
| `provider "azurerm"` | konfiguracja dostawcy Azure; pusty blok `features {}` jest wymagany |
| `resource "azurerm_resource_group" "rg"` | zasób: **typ** (`azurerm_resource_group`) i **nazwa w kodzie** (`rg`), po której odwołujemy się do niego w innych miejscach |
| `output` | wartość wypisywana po `apply`, np. identyfikator albo adres aplikacji |

> **Nazwa w kodzie a nazwa w Azure.** `rg` to etykieta w pliku Terraform. Nazwa w Azure to `name = "rg-terraform-test"`. Do zasobu odwołujesz się przez typ i etykietę: `azurerm_resource_group.rg.name`.

## Krok 4. Uruchom `init`, `plan`, `apply`

W folderze z plikiem:

```powershell
terraform init
```

`init` pobiera dostawcę `azurerm` do folderu `.terraform` i zapisuje dokładne wersje w pliku `.terraform.lock.hcl`.

```powershell
terraform plan
```

```text
Terraform will perform the following actions:

  # azurerm_resource_group.rg will be created
  + resource "azurerm_resource_group" "rg" {
      + id       = (known after apply)
      + location = "swedencentral"
      + name     = "rg-terraform-test"
      + tags     = {
          + "kurs" = "czatbot"
        }
    }

Plan: 1 to add, 0 to change, 0 to destroy.
```

`plan` niczego nie zmienia: pokazuje, co **zrobiłby** Terraform. Znak `+` oznacza tworzenie, `~` zmianę, `-` usunięcie.

```powershell
terraform apply
```

Terraform jeszcze raz pokaże plan i zapyta o potwierdzenie. Wpisz `yes`:

```text
azurerm_resource_group.rg: Creating...
azurerm_resource_group.rg: Creation complete after 24s [id=/subscriptions/.../resourceGroups/rg-terraform-test]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

resource_group_id = "/subscriptions/.../resourceGroups/rg-terraform-test"
```

> **Sprawdź:** w portalu jest grupa `rg-terraform-test` z tagiem `kurs : czatbot`, a w folderze pojawił się plik `terraform.tfstate`.

## Krok 5. Uruchom `plan` jeszcze raz i zmień coś ręcznie

Uruchom `terraform plan` drugi raz:

```text
No changes. Your infrastructure matches the configuration.
```

Terraform porównał plik `main.tf`, plik state i to, co naprawdę jest w Azure. Wszystko się zgadza, więc nie ma nic do zrobienia. To jest odpowiedź na zadanie z modułu 03a: skrypt Azure CLI uruchomiony drugi raz próbuje tworzyć zasoby od nowa i zgłasza błędy, a Terraform najpierw sprawdza, co już jest.

Teraz zmień grupę „ręcznie”, poza Terraformem: w portalu dodaj grupie tag `zmiana : reczna` (albo poleceniem `az group update -n rg-terraform-test --tags kurs=czatbot zmiana=reczna`). Uruchom `terraform plan`:

```text
  # azurerm_resource_group.rg will be updated in-place
  ~ resource "azurerm_resource_group" "rg" {
        name       = "rg-terraform-test"
      ~ tags       = {
            "kurs"   = "czatbot"
          - "zmiana" = "reczna" -> null
        }
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

Terraform wykrył **dryf** (*drift*): rzeczywistość odbiega od pliku. Kolejny `apply` przywróci stan z pliku, czyli usunie ręcznie dodany tag. Wniosek: zasobami zarządzanymi przez Terraform nie zarządzamy już w portalu.

## Krok 6. Usuń grupę testową

```powershell
terraform destroy
```

Po potwierdzeniu `yes`:

```text
azurerm_resource_group.rg: Destruction complete after 27s

Destroy complete! Resources: 1 destroyed.
```

> **Sprawdź:** grupy `rg-terraform-test` nie ma w portalu.

## Krok 7. Zobacz, jak wygląda kod wygenerowany automatycznie

Zanim napiszemy kod czatbota, sprawdźmy, czy Azure nie wygeneruje go za nas z istniejących zasobów.

**W portalu:** w grupie `rg-czatbot-merito` zaznacz zasoby, kliknij **…** na pasku narzędzi, potem **Eksportuj szablon → Eksportuj jako narzędzie Terraform**. Ta sama karta **Terraform** jest w menu grupy: **Automatyzacja → Eksportuj szablon**.

![Eksport szablonu jako Terraform w portalu](img/06-terraform/01-eksportuj-szablon-menu.png)

Funkcja jest w wersji zapoznawczej (*preview*) i bywa, że karta Terraform się nie ładuje, zarówno z poziomu grupy, jak i dla zaznaczonych zasobów:

![Błąd ładowania eksportu Terraform](img/06-terraform/02-eksport-terraform-blad.png)

Ten sam eksport zrobisz z linii komend narzędziem **`aztfexport`** (Azure Export for Terraform, narzędzie Microsoftu):

```powershell
winget install --id Microsoft.Azure.AztfExport -e
mkdir eksport
cd eksport
aztfexport resource-group --non-interactive --continue rg-czatbot-merito
```

`aztfexport` tworzy `main.tf` i od razu plik state. Fragment wygenerowanego pliku z aplikacją (klucze zamaskowane):

```hcl
resource "azurerm_linux_web_app" "res-1" {
  app_settings = {
    AZURE_OPENAI_API_KEY           = "***UKRYTE***"
    AZURE_OPENAI_ENDPOINT          = "https://openai-czatbot-merito.openai.azure.com/"
    COSMOS_KEY                     = "***UKRYTE***"
    SPEECH_KEY                     = "***UKRYTE***"
    ...
  }
  name                = "app-czatbot-merito"
  resource_group_name = azurerm_resource_group.res-1.name
  service_plan_id     = azurerm_service_plan.res-1.id
  ...
}
```

Wygenerowany kod przydaje się, żeby zobaczyć, co istnieje, ale nie nadaje się do dalszej pracy:

| Wygenerowany kod | Kod pisany ręcznie (krok 9) |
|---|---|
| **klucze wpisane jawnym tekstem** w `main.tf`, który ląduje w repozytorium | klucze pobierane z utworzonych zasobów, nigdy nie są wpisane w pliku |
| etykiety `res-1`, `res-2` | czytelne etykiety: `speech`, `openai`, `app` |
| wszystkie nazwy na sztywno | losowy sufiks, który zapobiega kolizjom z koszem |
| dodatkowe zasoby: tożsamość z Centrum wdrażania, wbudowane role Cosmos DB, powiązanie nazwy hosta | tylko to, czego potrzebuje aplikacja |
| brak wersji Pythona (`application_stack`) i części ustawień | wszystkie ustawienia z modułu 05 |

> **Uwaga.** Jeśli robisz eksport, nie wysyłaj wygenerowanych plików do repozytorium. `main.tf` i `terraform.tfstate` z eksportu zawierają wszystkie klucze. Po obejrzeniu usuń cały folder `eksport`.

## Krok 8. Usuń zasoby utworzone w portalu

Terraform utworzy nowe zasoby, a dwie darmowe warstwy mają limity:
- **Speech F0:** jeden zasób na region w subskrypcji,
- **Cosmos DB w warstwie Bezpłatna:** jedno konto w subskrypcji.

Dlatego najpierw usuń grupę `rg-czatbot-merito` (z poziomu grupy: **Usuń grupę zasobów**, albo poleceniem):

```powershell
az group delete -n rg-czatbot-merito --yes
```

Usuwanie trwa kilka minut, najdłużej usuwa się konto Cosmos DB. Speech i Azure OpenAI trafiają po usunięciu do kosza (*soft delete*, moduł 03a). Opróżnij kosz: wyszukaj **Usługa mowy** (albo **Azure OpenAI**), kliknij **Zarządzaj usuniętymi zasobami**, zaznacz zasób i kliknij **Przeczyść**:

![Zarządzanie usuniętymi zasobami](img/06-terraform/03-zarzadzaj-usunietymi.png)

![Potwierdzenie przeczyszczenia](img/06-terraform/04-potwierdz-przeczyszczenie.png)

To samo z linii komend:

```powershell
az cognitiveservices account list-deleted -o table
az cognitiveservices account purge -l swedencentral -g rg-czatbot-merito -n speech-czatbot-merito
az cognitiveservices account purge -l swedencentral -g rg-czatbot-merito -n openai-czatbot-merito
```

> **Sprawdź:** `az cognitiveservices account list-deleted -o table` nic nie zwraca.

## Krok 9. Opisz infrastrukturę czatbota w `main.tf`

Utwórz folder `terraform` w repozytorium czatbota i w nim plik `main.tf`:

```hcl
# Infrastruktura czatbota głosowego (moduły 05 i 05a) w jednym pliku.
# Terraform tworzy zasoby i podpina klucze do App Settings.
# Kod aplikacji nadal wdraża GitHub Actions.

terraform {
  required_version = ">= 1.9"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }
}

provider "azurerm" {
  # Subskrypcję Terraform bierze z Azure CLI (ta, którą pokazuje "az account show").
  features {
    cognitive_account {
      # Przy destroy usuwa Speech i Azure OpenAI na stałe, zamiast zostawiać je w koszu na 48 h.
      purge_soft_delete_on_destroy = true
    }
    resource_group {
      # Centrum wdrażania dodaje do grupy tożsamość, o której Terraform nie wie.
      # Bez tej opcji destroy odmówi usunięcia grupy, w której są "obce" zasoby.
      prevent_deletion_if_contains_resources = false
    }
  }
}

# ---------- Wspólne ustawienia ----------

locals {
  location = "swedencentral"
  tags     = { kurs = "czatbot" }
}

# Losowy sufiks nazw, np. "k3x9", żeby nazwy nie kolidowały z zasobami w koszu (soft delete).
resource "random_string" "suffix" {
  length  = 4
  special = false
  upper   = false
}

# Losowy klucz do podpisywania ciasteczek sesji Flaska.
resource "random_password" "flask_secret" {
  length  = 64
  special = false
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-czatbot-tf-${random_string.suffix.result}"
  location = local.location
  tags     = local.tags
}

# ---------- Usługi AI ----------

resource "azurerm_cognitive_account" "speech" {
  name                = "speech-czatbot-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = local.location
  kind                = "SpeechServices"
  sku_name            = "F0" # darmowa warstwa: jedna na typ usługi i region
  tags                = local.tags
}

resource "azurerm_cognitive_account" "openai" {
  name                  = "openai-czatbot-${random_string.suffix.result}"
  resource_group_name   = azurerm_resource_group.rg.name
  location              = local.location
  kind                  = "OpenAI"
  sku_name              = "S0"
  custom_subdomain_name = "openai-czatbot-${random_string.suffix.result}"
  tags                  = local.tags
}

resource "azurerm_cognitive_deployment" "gpt" {
  name                 = "gpt-4.1-nano"
  cognitive_account_id = azurerm_cognitive_account.openai.id

  model {
    format  = "OpenAI"
    name    = "gpt-4.1-nano"
    version = "2025-04-14"
  }

  sku {
    name     = "GlobalStandard"
    capacity = 10 # tysiące tokenów na minutę
  }
}

# ---------- Baza danych na historię rozmów ----------

resource "azurerm_cosmosdb_account" "cosmos" {
  name                = "cosmos-czatbot-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = local.location
  offer_type          = "Standard"
  free_tier_enabled   = true # warstwa bezpłatna: jedno konto na subskrypcję
  tags                = local.tags

  capacity {
    total_throughput_limit = 1000 # nie więcej niż darmowe 1000 RU/s
  }

  consistency_policy {
    consistency_level = "Session"
  }

  geo_location {
    location          = local.location
    failover_priority = 0
  }
}

# Bazę "czatbot" i kontener "conversations" tworzy aplikacja (history_store.py).

# ---------- App Service ----------

resource "azurerm_service_plan" "plan" {
  name                = "plan-czatbot-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = local.location
  os_type             = "Linux"
  sku_name            = "F1"
  tags                = local.tags
}

resource "azurerm_linux_web_app" "app" {
  name                = "app-czatbot-${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.rg.name
  location            = local.location
  service_plan_id     = azurerm_service_plan.plan.id
  https_only          = true
  tags                = local.tags

  site_config {
    always_on        = false # F1 nie obsługuje "zawsze włączone"
    app_command_line = "gunicorn --bind=0.0.0.0 --timeout 600 app:app"

    application_stack {
      python_version = "3.12"
    }
  }

  # Klucze biorą się wprost z utworzonych zasobów: nikt ich nie kopiuje ręcznie.
  app_settings = {
    SCM_DO_BUILD_DURING_DEPLOYMENT = "true"
    FLASK_SECRET_KEY               = random_password.flask_secret.result

    SPEECH_KEY      = azurerm_cognitive_account.speech.primary_access_key
    SPEECH_ENDPOINT = azurerm_cognitive_account.speech.endpoint
    TTS_VOICE       = "pl-PL-AgnieszkaNeural"

    LLM_PROVIDER             = "azure"
    AZURE_OPENAI_API_KEY     = azurerm_cognitive_account.openai.primary_access_key
    AZURE_OPENAI_ENDPOINT    = azurerm_cognitive_account.openai.endpoint
    AZURE_OPENAI_DEPLOYMENT  = azurerm_cognitive_deployment.gpt.name
    AZURE_OPENAI_API_VERSION = "2024-12-01-preview"

    COSMOS_ENDPOINT = azurerm_cosmosdb_account.cosmos.endpoint
    COSMOS_KEY      = azurerm_cosmosdb_account.cosmos.primary_key
  }
}

# ---------- Wyniki ----------

output "resource_group" {
  value = azurerm_resource_group.rg.name
}

output "app_name" {
  value = azurerm_linux_web_app.app.name
}

output "app_url" {
  value = "https://${azurerm_linux_web_app.app.default_hostname}"
}
```

Najważniejsze miejsca:

| Kod | Co robi |
|---|---|
| `features { cognitive_account { purge_soft_delete_on_destroy = true } }` | `destroy` od razu czyści kosz z Speech i Azure OpenAI, więc nie trzeba robić kroku 8 ręcznie |
| `features { resource_group { prevent_deletion_if_contains_resources = false } }` | pozwala usunąć grupę razem z zasobami, których Terraform nie utworzył (tożsamość z Centrum wdrażania, krok 12) |
| `random_string.suffix` | losowy sufiks, np. `w35a`, w nazwach wszystkich zasobów: nazwy nie kolidują z zasobami w koszu ani z zasobami innych studentów |
| `random_password.flask_secret` | losowy `FLASK_SECRET_KEY`; nie trzeba go generować ręcznie |
| `locals` | wartości wspólne dla wielu zasobów: region i tagi |
| `azurerm_cognitive_account.speech`, `.openai` | zasoby Speech (F0) i Azure OpenAI (S0), jak w modułach 01 i 03 |
| `azurerm_cognitive_deployment.gpt` | wdrożenie modelu `gpt-4.1-nano` w zasobie Azure OpenAI |
| `azurerm_cosmosdb_account.cosmos` | konto Cosmos DB z warstwą Bezpłatna i limitem 1000 RU/s, jak w module 05a |
| `azurerm_service_plan.plan`, `azurerm_linux_web_app.app` | plan F1 i aplikacja z Pythonem 3.12 i poleceniem uruchamiania z `gunicorn`, jak w module 05 |
| `SPEECH_KEY = azurerm_cognitive_account.speech.primary_access_key` | **klucz trafia z zasobu wprost do App Settings**; nikt go nie widzi i nie kopiuje |

Terraform sam ustala kolejność tworzenia z odwołań między zasobami. Aplikacja odwołuje się do klucza Speech, więc powstanie dopiero po zasobie Speech. Zasoby niezależne od siebie (Speech, OpenAI, Cosmos DB) tworzy równolegle.

Dopisz do `.gitignore` w repozytorium pliki, które nie mogą trafić do Gita:

```text
# Terraform
.terraform/
*.tfstate
*.tfstate.*
tfplan
```

Plik `.terraform.lock.hcl` **commitujemy**: dzięki niemu wszyscy używają tych samych wersji dostawców.

## Krok 10. Utwórz infrastrukturę

W folderze `terraform`:

```powershell
terraform init
terraform plan -out tfplan
```

```text
  # azurerm_cognitive_account.openai will be created
  # azurerm_cognitive_account.speech will be created
  # azurerm_cognitive_deployment.gpt will be created
  # azurerm_cosmosdb_account.cosmos will be created
  # azurerm_linux_web_app.app will be created
  # azurerm_resource_group.rg will be created
  # azurerm_service_plan.plan will be created
  # random_password.flask_secret will be created
  # random_string.suffix will be created

Plan: 9 to add, 0 to change, 0 to destroy.
```

`-out tfplan` zapisuje plan do pliku. `apply` z tym plikiem wykona dokładnie to, co pokazał `plan`, i nie pyta już o potwierdzenie:

```powershell
terraform apply tfplan
```

```text
azurerm_cognitive_account.speech: Creation complete after 15s
azurerm_service_plan.plan: Creation complete after 14s
azurerm_cognitive_account.openai: Creation complete after 1m50s
azurerm_cognitive_deployment.gpt: Creation complete after 13s
azurerm_cosmosdb_account.cosmos: Creation complete after 3m7s
azurerm_linux_web_app.app: Creation complete after 1m7s

Apply complete! Resources: 9 added, 0 changed, 0 destroyed.

Outputs:

app_name = "app-czatbot-w35a"
app_url = "https://app-czatbot-w35a.azurewebsites.net"
resource_group = "rg-czatbot-tf-w35a"
```

Sufiks (`w35a`) będzie u Ciebie inny. Całość trwa około 6 minut. To, co w modułach 05 i 05a zajęło kilkadziesiąt kliknięć, zrobiło jedno polecenie.

## Krok 11. Sprawdź zasoby w portalu

Otwórz grupę z wyniku `resource_group`:

![Grupa zasobów utworzona przez Terraform](img/06-terraform/10-grupa-z-terraform.png)

W aplikacji wejdź w **Ustawienia → Zmienne środowiskowe**:

![App Settings ustawione przez Terraform](img/06-terraform/11-app-settings-z-terraform.png)

> **Sprawdź:** jest 12 ustawień, w tym `SPEECH_KEY`, `AZURE_OPENAI_API_KEY` i `COSMOS_KEY`. Żadnego z nich nie wpisywałeś.

## Krok 12. Podłącz repozytorium w Centrum wdrażania

Aplikacja jest pusta: Terraform utworzył infrastrukturę, ale nie wdrożył kodu. Podłącz repozytorium tak jak w module 05 (krok 5): **Wdrażanie → Centrum wdrażania**, **Źródło: GitHub**, wybierz organizację, repozytorium i gałąź `main`:

![Centrum wdrażania: repozytorium](img/06-terraform/12-centrum-wdrazania-repo.png)

Portal doda nowy plik workflow `main_app-czatbot-<sufiks>.yml` i nową tożsamość do logowania z GitHub Actions:

![Centrum wdrażania: plik workflow i tożsamość](img/06-terraform/13-centrum-wdrazania-tozsamosc.png)

Kliknij **Zapisz**.

> **Uwaga: stary workflow.** W repozytorium jest jeszcze plik workflow z modułu 05 (`main_app-czatbot-merito.yml`). Wskazuje na usuniętą aplikację, więc przy każdym `push` kończyłby się błędem. Usuń go przed zapisem w Centrum wdrażania:
>
> `git rm .github/workflows/main_app-czatbot-merito.yml`, potem `git commit` i `git push`.

Po zapisaniu GitHub Actions od razu uruchamia wdrożenie. Po jego zakończeniu (i minucie na start nowej wersji) otwórz adres z `app_url`:

![Czatbot na infrastrukturze z Terraform](img/06-terraform/14-czatbot-z-terraform.png)

> **Sprawdź:** czatbot odpowiada głosem i pamięta imię. Speech, Azure OpenAI i Cosmos DB działają na kluczach, które przekazał Terraform.

---

> **Uwaga: plik state zawiera sekrety.** Terraform zapisuje w `terraform.tfstate` wszystkie atrybuty zasobów, także klucze. Sprawdź:
>
> `Select-String -Path terraform.tfstate -Pattern "primary_access_key"`
>
> Dlatego `*.tfstate` jest w `.gitignore`, a pliku state nie wysyła się nikomu. Kto ma plik state, ten ma klucze do wszystkich zasobów.

> **Dodatkowo: state w Storage Account.** Na zajęciach state leży lokalnie, w folderze `terraform`. W zespole trzyma się go w kontenerze Storage Account, żeby wszyscy pracowali na tym samym stanie, a Azure blokował jednoczesne `apply` dwóch osób. Wystarczy dopisać blok `backend` w bloku `terraform`:
>
> ```hcl
> backend "azurerm" {
>   resource_group_name  = "rg-terraform-state"
>   storage_account_name = "sttfstatemerito"
>   container_name       = "tfstate"
>   key                  = "czatbot.tfstate"
> }
> ```
>
> Grupę, konto i kontener tworzy się wcześniej (portal albo Azure CLI), a dostęp do kontenera ograniczasz do osób, które mogą widzieć klucze.

## Typowe problemy

| Objaw | Przyczyna | Rozwiązanie |
|---|---|---|
| `terraform` nie jest rozpoznawane | terminal otwarty przed instalacją | zamknij i otwórz terminal ponownie |
| błąd logowania przy `plan` | brak `az login` albo wygasła sesja | `az login`, potem `az account show` |
| błąd limitu przy tworzeniu Speech F0 | w regionie jest już zasób Speech F0 (także w koszu) | usuń go i przeczyść kosz (krok 8) albo zmień `sku_name` na `S0` |
| błąd warstwy Bezpłatna przy Cosmos DB | w subskrypcji jest już konto z warstwą Bezpłatna | usuń stare konto (krok 8) albo usuń `free_tier_enabled = true` (konto będzie płatne!) |
| `the Resource Group still contains Resources` przy `destroy` | w grupie są zasoby spoza Terraformu (np. tożsamość z Centrum wdrażania) | `prevent_deletion_if_contains_resources = false` w bloku `features` (jest w `main.tf` z kroku 9) |
| GitHub Actions: błąd przy starym workflow | plik workflow wskazuje na usuniętą aplikację | usuń stary plik z `.github/workflows` (krok 12) |
| aplikacja zwraca 503 zaraz po wdrożeniu | nowa wersja jeszcze startuje | odczekaj minutę; logi w **Monitorowanie → Rejestruj strumień** (moduł 05) |

## Zadanie

Dodaj do `main.tf` zmienną (blok `variable`) `llm_provider` z wartością domyślną `"azure"` i użyj jej w `app_settings` zamiast wpisanego na sztywno `"azure"`. Następnie przełącz czatbota na Gemini bez edytowania `main.tf`:
- dodaj zmienną `gemini_api_key` z `sensitive = true` oraz ustawienia `GEMINI_API_KEY` i `GEMINI_MODEL` w `app_settings`,
- wartości podaj w pliku `terraform.tfvars` (dopisz go do `.gitignore`),
- sprawdź w `terraform plan`, które zasoby się zmienią i co Terraform pokazuje w miejscu wartości klucza.

## Pytania kontrolne

Odpowiedz krótko, własnymi słowami. Odpowiedzi znajdziesz w treści modułu.

1. Czym różni się `terraform plan` od `terraform apply`? Co oznaczają znaki `+`, `~` i `-` w planie?
2. Co się stanie, gdy uruchomisz `terraform apply` drugi raz bez zmian w pliku? A co, gdy ktoś wcześniej zmienił zasób w portalu?
3. Dlaczego plik `terraform.tfstate` nie może trafić do repozytorium?
4. Po co w nazwach zasobów jest losowy sufiks?
5. Co robi Terraform, a co GitHub Actions w naszym czatbocie?

## Sprzątanie

W folderze `terraform`:

```powershell
terraform destroy
```

Terraform usuwa zasoby w odwrotnej kolejności niż przy tworzeniu. Najdłużej trwa usuwanie konta Cosmos DB i grupy zasobów, razem około 15–20 minut. Dzięki `purge_soft_delete_on_destroy = true` Speech i Azure OpenAI nie zostają w koszu.

Na koniec sprawdź, czy nic nie zostało:

```powershell
az group list -o table
az cognitiveservices account list-deleted -o table
```

> **Sprawdź:** nie ma grupy `rg-czatbot-tf-…`, a lista usuniętych zasobów jest pusta. W portalu możesz to samo sprawdzić w **Zarządzaj usuniętymi zasobami** (krok 8).

Usuń też lokalny plik state (`terraform.tfstate`, `terraform.tfstate.backup`) i plik `tfplan`: zawierają klucze do już nieistniejących zasobów, ale nie ma powodu ich trzymać.

## Zadania dodatkowe

1. Przenieś bazę `czatbot` i kontener `conversations` z kodu aplikacji do Terraformu (`azurerm_cosmosdb_sql_database`, `azurerm_cosmosdb_sql_container`). Co się stanie z danymi przy `terraform destroy`?
2. Podziel `main.tf` na pliki `providers.tf`, `variables.tf`, `main.tf` i `outputs.tf`. Terraform czyta wszystkie pliki `.tf` z folderu, więc nic więcej nie musisz zmieniać. Uruchom `terraform plan` i sprawdź, że wynik to „No changes”.
3. Przenieś state do Storage Account (ramka „Dodatkowo”) i uruchom `terraform init -migrate-state`.
4. Zamiast klucza Cosmos DB w App Settings nadaj aplikacji tożsamość zarządzaną i rolę danych Cosmos DB (`identity { type = "SystemAssigned" }` w aplikacji i `azurerm_cosmosdb_sql_role_assignment`). Jakie zmiany są potrzebne w `history_store.py`?
