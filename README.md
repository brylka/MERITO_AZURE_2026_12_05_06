# Czatbot głosowy w Microsoft Azure – tutorial krok po kroku

*Opracował: Bartosz Bryniarski*

Materiały do przedmiotu **„Budowa aplikacji i przetwarzanie danych w Microsoft Azure”** na studiach podyplomowych **„Architekt rozwiązań IT w chmurze obliczeniowej”** (Merito).

Przejdziemy całą drogę: od pierwszego wywołania usługi AI w Pythonie do czatbota głosowego, który słucha, odpowiada i mówi. Na końcu wdrożymy go na Azure App Service przez GitHub Actions i postawimy infrastrukturę Terraformem.

## Spis treści

| Moduł | Temat |
|---|---|
| [00](00-przygotowanie.md) | **Przygotowanie** – projekt, `venv`, `.gitignore`, zasób Speech, klucz w `.env` |
| [01](01-tts.md) | **TTS** – zamiana tekstu na mowę (skrypt + Flask) |
| [02](02-stt.md) | **STT** – zamiana mowy na tekst (skrypt + Flask z mikrofonem) |
| [03](03-llm.md) | **LLM** – model językowy bez pamięci i z pamięcią (Azure OpenAI lub Gemini, terminal + Flask) |
| [03a](03a-odtworzenie-cli.md) | **Odtworzenie zasobów z Azure CLI** – soft delete, `recover`, `purge`, wdrożenie modelu z linii komend |
| [04](04-czatbot-glosowy.md) | **Czatbot głosowy** – mikrofon → STT → LLM → TTS |
| [05](05-app-service-gha.md) | **App Service + GitHub Actions** – wdrożenie z GitHub, klucze w ustawieniach aplikacji, dzienniki |
| [05a](05a-cosmos-db.md) | **Cosmos DB** – historia rozmowy w bazie danych (warstwa bezpłatna) |
| [06](06-terraform.md) | **Terraform** – ta sama infrastruktura jako kod |

## Wymagania

- Python 3.12, VS Code (lub PyCharm), Git,
- subskrypcja Azure (np. **Azure for Students**),
- konto GitHub (moduł 05),
- przeglądarka z mikrofonem (moduły 02 i 04).

Przydadzą się podstawy: Git i GitHub, portal Azure i grupy zasobów, Azure CLI, App Service, Python oraz ogólna wiedza o modelach językowych (LLM).

## Jak korzystać z materiałów

- Portal Azure na zrzutach jest **po polsku**. Przy portalu po angielsku nazwy przycisków się różnią, ale układ jest ten sam.
- Każdy moduł zaczyna się od **efektów uczenia się**, a kończy **zadaniami** do samodzielnego wykonania, **pytaniami kontrolnymi** i zadaniami dodatkowymi.
- Każdy moduł to jeden plik `NN-temat.md`. Zrzuty ekranu są w `img/NN-temat/`.
- W kodzie nazwy funkcji i zmiennych są po angielsku (zgodnie z konwencją Pythona), a komentarze i interfejs po polsku.
- Klucze trzymamy w pliku `.env`, który **nigdy** nie trafia do repozytorium. Jeden plik `.env` w folderze głównym projektu wystarcza dla wszystkich modułów.

## Struktura repozytorium

```text
├── README.md               ← ten plik
├── 00-przygotowanie.md     ← moduły tutoriala
├── 01-tts.md
├── 02-stt.md
├── 03-llm.md
├── 03a-odtworzenie-cli.md
├── 04-czatbot-glosowy.md
├── 05-app-service-gha.md
├── 05a-cosmos-db.md
├── 06-terraform.md
├── img/                    ← zrzuty ekranu, jeden folder na moduł
├── code/                   ← pełny kod modułów z tutoriala
│   ├── 00-przygotowanie/
│   ├── 01-tts/
│   │   ├── a-skrypt/       ← część A: skrypt
│   │   └── b-flask/        ← część B: aplikacja Flask, krok po kroku
│   ├── 02-stt/
│   ├── 03-llm/
│   ├── 04-czatbot-glosowy/
│   ├── 05-app-service/     ← kolejne wersje app.py do wdrożenia i plik workflow
│   ├── 05a-cosmos-db/      ← czatbot z historią w Cosmos DB
│   └── 06-terraform/       ← rozgrzewka i main.tf czatbota
├── praca-na-zajeciach/     ← kod pisany wspólnie na zajęciach (moduły 00–04)
├── app.py                  ← czatbot wdrożony na zajęciach na App Service
├── llm.py
├── speech_service.py
├── requirements.txt
├── static/
├── templates/
├── .github/workflows/      ← workflow GitHub Actions wygenerowany przez Centrum wdrażania
├── .env.example            ← wzór pliku .env (jeden dla całego kursu)
└── .gitignore
```

## Koszty

Używamy warstw bezpłatnych lub najtańszych (Speech **F0**, App Service **F1/B1**). Każdy moduł kończy się sekcją **Sprzątanie**. Po zakończeniu kursu usuń grupę zasobów `rg-czatbot-merito` (albo uruchom `terraform destroy`, jeśli infrastruktura powstała w module 06).
