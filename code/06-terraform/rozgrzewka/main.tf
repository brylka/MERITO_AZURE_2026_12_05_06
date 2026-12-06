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
