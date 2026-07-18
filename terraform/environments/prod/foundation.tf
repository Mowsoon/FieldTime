module "keyvault" {
  source              = "../../modules/keyvault"
  key_vault_name      = "kv-${var.project_name}-prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = local.tags
}



module "acr" {
  source              = "../../modules/acr"
  registry_name       = "acr${var.project_name}prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  tags                = local.tags
}

module "log_analytics" {
  source              = "../../modules/log_analytics"
  app_name            = var.project_name
  resource_group_name = data.azurerm_resource_group.rg.name
  location            = var.location
  tags                = local.tags
}

module "cae" {
  source                     = "../../modules/cae"
  name                       = "cae-${var.project_name}-prod"
  resource_group_name        = data.azurerm_resource_group.rg.name
  location                   = var.location
  log_analytics_workspace_id = module.log_analytics.log_analytics_id
  tags                       = local.tags
}

module "acs" {
  source              = "../../modules/acs"
  project_name        = var.project_name
  resource_group_name = data.azurerm_resource_group.rg.name
  data_location       = "Europe"
  tags                = local.tags
}