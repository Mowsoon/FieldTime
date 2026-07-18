resource "random_string" "cae_suffix" {
  length  = 4
  special = false
  upper   = false
}

resource "azurerm_container_app_environment" "this" {
  name                       = "${var.name}-${random_string.cae_suffix.result}"
  location                   = var.location
  resource_group_name        = var.resource_group_name
  log_analytics_workspace_id = var.log_analytics_workspace_id
  tags                       = var.tags
}