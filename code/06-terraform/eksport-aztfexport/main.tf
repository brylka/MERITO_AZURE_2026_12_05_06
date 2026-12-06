resource "azurerm_resource_group" "res-1" {
  location = "swedencentral"
  name     = "rg-czatbot-merito"
  tags = {
    kurs = "czatbot"
  }
}
resource "azurerm_cognitive_account" "res-1" {
  custom_subdomain_name = "openai-czatbot-merito"
  kind                  = "OpenAI"
  location              = "swedencentral"
  name                  = "openai-czatbot-merito"
  resource_group_name   = azurerm_resource_group.res-1.name
  sku_name              = "S0"
}
resource "azurerm_cognitive_deployment" "res-1" {
  cognitive_account_id = azurerm_cognitive_account.res-1.id
  name                 = "gpt-4.1-nano"
  model {
    format  = "OpenAI"
    name    = "gpt-4.1-nano"
    version = "2025-04-14"
  }
  sku {
    capacity = 10
    name     = "GlobalStandard"
  }
}
resource "azurerm_cognitive_account" "res-2" {
  kind                = "SpeechServices"
  location            = "swedencentral"
  name                = "speech-czatbot-merito"
  resource_group_name = azurerm_resource_group.res-1.name
  sku_name            = "F0"
  network_acls {
    default_action = "Allow"
  }
}
resource "azurerm_cosmosdb_account" "res-1" {
  automatic_failover_enabled = true
  free_tier_enabled          = true
  location                   = "swedencentral"
  name                       = "cosmos-czatbot-merito"
  offer_type                 = "Standard"
  resource_group_name        = azurerm_resource_group.res-1.name
  tags = {
    defaultExperience       = "Core (SQL)"
    hidden-cosmos-mmspecial = ""
    hidden-workload-type    = "Learning"
  }
  consistency_policy {
    consistency_level = "Session"
  }
  geo_location {
    failover_priority = 0
    location          = "swedencentral"
  }
}
resource "azurerm_cosmosdb_sql_database" "res-1" {
  account_name        = "cosmos-czatbot-merito"
  name                = "czatbot"
  resource_group_name = azurerm_resource_group.res-1.name
  depends_on = [
    azurerm_cosmosdb_account.res-1,
  ]
}
resource "azurerm_cosmosdb_sql_container" "res-1" {
  account_name          = "cosmos-czatbot-merito"
  database_name         = "czatbot"
  name                  = "conversations"
  partition_key_paths   = ["/id"]
  partition_key_version = 2
  resource_group_name   = azurerm_resource_group.res-1.name
  depends_on = [
    azurerm_cosmosdb_sql_database.res-1,
  ]
}
resource "azurerm_cosmosdb_sql_role_definition" "res-1" {
  account_name        = "cosmos-czatbot-merito"
  assignable_scopes   = [azurerm_cosmosdb_account.res-1.id]
  name                = "Cosmos DB Built-in Data Reader"
  resource_group_name = azurerm_resource_group.res-1.name
  type                = "BuiltInRole"
  permissions {
    data_actions = ["Microsoft.DocumentDB/databaseAccounts/readMetadata", "Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers/executeQuery", "Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers/items/read", "Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers/readChangeFeed"]
  }
}
resource "azurerm_cosmosdb_sql_role_definition" "res-2" {
  account_name        = "cosmos-czatbot-merito"
  assignable_scopes   = [azurerm_cosmosdb_account.res-1.id]
  name                = "Cosmos DB Built-in Data Contributor"
  resource_group_name = azurerm_resource_group.res-1.name
  type                = "BuiltInRole"
  permissions {
    data_actions = ["Microsoft.DocumentDB/databaseAccounts/readMetadata", "Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers/*", "Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers/items/*"]
  }
}
resource "azurerm_user_assigned_identity" "res-1" {
  location            = "swedencentral"
  name                = "oidc-msi-b404"
  resource_group_name = azurerm_resource_group.res-1.name
}
resource "azurerm_federated_identity_credential" "res-1" {
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  name                      = "oidc-credential-a26f"
  subject                   = "repo:<konto>/<repozytorium>:ref:refs/heads/main"
  user_assigned_identity_id = azurerm_user_assigned_identity.res-1.id
}
resource "azurerm_service_plan" "res-1" {
  location            = "swedencentral"
  name                = "plan-czatbot-merito"
  os_type             = "Linux"
  resource_group_name = azurerm_resource_group.res-1.name
  sku_name            = "F1"
}
resource "azurerm_linux_web_app" "res-1" {
  app_settings = {
    AZURE_OPENAI_API_KEY           = "***UKRYTE***"
    AZURE_OPENAI_API_VERSION       = "2024-12-01-preview"
    AZURE_OPENAI_DEPLOYMENT        = "gpt-4.1-nano"
    AZURE_OPENAI_ENDPOINT          = "https://openai-czatbot-merito.openai.azure.com/"
    COSMOS_ENDPOINT                = "https://cosmos-czatbot-merito.documents.azure.com:443/"
    COSMOS_KEY                     = "***UKRYTE***"
    FLASK_SECRET_KEY               = "***UKRYTE***"
    LLM_PROVIDER                   = "azure"
    SCM_DO_BUILD_DURING_DEPLOYMENT = "1"
    SPEECH_ENDPOINT                = "https://swedencentral.api.cognitive.microsoft.com/"
    SPEECH_KEY                     = "***UKRYTE***"
    TEST_SECRET                    = "***UKRYTE***"
    TTS_VOICE                      = "pl-PL-AgnieszkaNeural"
  }
  ftp_publish_basic_authentication_enabled       = false
  https_only                                     = true
  location                                       = "swedencentral"
  name                                           = "app-czatbot-merito"
  resource_group_name                            = azurerm_resource_group.res-1.name
  service_plan_id                                = azurerm_service_plan.res-1.id
  webdeploy_publish_basic_authentication_enabled = false
  auth_settings {
    enabled                       = false
    token_refresh_extension_hours = 0
  }
  logs {
    http_logs {
      file_system {
        retention_in_days = 3
        retention_in_mb   = 35
      }
    }
  }
  site_config {
    always_on                         = false
    app_command_line                  = "gunicorn --bind=0.0.0.0 --timeout 600 app:app"
    ftps_state                        = "FtpsOnly"
    ip_restriction_default_action     = ""
    scm_ip_restriction_default_action = ""
  }
}
resource "azurerm_app_service_custom_hostname_binding" "res-1" {
  app_service_name    = "app-czatbot-merito"
  hostname            = "app-czatbot-merito-ajghgndhf3hqe4fm.swedencentral-01.azurewebsites.net"
  resource_group_name = azurerm_resource_group.res-1.name
  depends_on = [
    azurerm_linux_web_app.res-1,
  ]
}
