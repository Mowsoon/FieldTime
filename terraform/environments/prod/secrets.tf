resource "azurerm_key_vault_secret" "swa_depoyment_token" {
  name         = "SWA-DEPLOYMENT-TOKEN"
  value        = module.frontend.api_key
  key_vault_id = module.keyvault.key_vault_id
  depends_on   = [module.frontend]
  content_type = "connection-string"
}