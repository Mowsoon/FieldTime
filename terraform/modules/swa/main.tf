resource "azurerm_static_web_app" "frontend" {
  name                = "swa-${var.project_name}-prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  sku_size            = "Standard"
  sku_tier            = "Standard"
  tags                = var.tags


  lifecycle {
    ignore_changes = [
      repository_url,
      repository_branch
    ]
  }
}

resource "azapi_resource" "swa_backend_link" {
  type      = "Microsoft.Web/staticSites/linkedBackends@2022-09-01"
  name      = "worker-backend"
  parent_id = azurerm_static_web_app.frontend.id
  location  = var.location

  schema_validation_enabled = false

  body = jsonencode({
    properties = {
      backendResourceId = var.backend_resource_id
      region            = var.location
    }
  })

}

resource "azapi_resource" "backend_auth_lockdown" {
  type      = "Microsoft.App/containerApps/authConfigs@2024-03-01"
  name      = "current"
  parent_id = var.backend_resource_id

  schema_validation_enabled = false

  body = jsonencode({
    properties = {
      platform = {
        enabled = true
      }
      globalValidation = {
        unauthenticatedClientAction = "Return401"
      }
      identityProviders = {
        azureStaticWebApps = {
          registration = {
            clientId = azurerm_static_web_app.frontend.default_host_name
          }
        }
      }
    }
  })

  depends_on = [azapi_resource.swa_backend_link]
}