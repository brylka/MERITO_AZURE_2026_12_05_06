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
