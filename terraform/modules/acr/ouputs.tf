output "login_server" {
  value       = azurerm_container_registry.this.login_server
  description = "The login server for the container registry"
}

output "acr_id" {
  value       = azurerm_container_registry.this.id
  description = "The ID of the container registry"
}