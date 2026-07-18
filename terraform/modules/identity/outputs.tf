output "id" {
  value       = azurerm_user_assigned_identity.this.id
  description = "The Resource ID of the identity"
}

output "principal_id" {
  value       = azurerm_user_assigned_identity.this.principal_id
  description = "The Principal ID (Object ID) of the identity"
}

output "client_id" {
  value       = azurerm_user_assigned_identity.this.client_id
  description = "The Client ID (Application ID) of the identity"
}
output "name" {
  value       = azurerm_user_assigned_identity.this.name
  description = "The name of the identity (also its PostgreSQL role name for Entra ID auth)"
}
