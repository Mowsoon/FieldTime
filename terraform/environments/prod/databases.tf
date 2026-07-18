module "postgresql" {
  source              = "../../modules/postgresql"
  server_name         = "psql-${var.project_name}-prod"
  resource_group_name = data.azurerm_resource_group.rg.name
  location            = var.location
  project_name        = var.project_name

  sku_name   = "B_Standard_B1ms"
  storage_mb = var.pg_storage_mb
  tags       = local.tags
}

