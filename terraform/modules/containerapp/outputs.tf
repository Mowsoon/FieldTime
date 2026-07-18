output "principal_id" {
  value       = azurerm_container_app.this.identity[0].principal_id
  description = "The principal ID of the container app"
}

output "container_app_id" {
  value       = azurerm_container_app.this.id
  description = "The fully qualified ARM resource ID of the Container App."
}