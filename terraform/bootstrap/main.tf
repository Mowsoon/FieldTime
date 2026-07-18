data "azurerm_resource_group" "existing_rg" {
  name = var.resource_group_name
}

resource "azurerm_storage_account" "fieldtime_storage" {
  name                            = "st${var.project_name}tfstate"
  resource_group_name             = data.azurerm_resource_group.existing_rg.name
  location                        = var.location
  account_tier                    = "Standard"
  account_replication_type        = "GRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false

  shared_access_key_enabled = false

  tags = {
    Project     = var.project_name
    Environment = "prod"
    Purpose     = "Terraform State Backend"
  }
}

resource "azurerm_storage_container" "tfstate" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.fieldtime_storage.id
  container_access_type = "private"
}