output "acs_id" {
  value = azurerm_communication_service.this.id
}

output "acs_endpoint" {
  description = "The ACS endpoint for the worker"
  value       = "https://${azurerm_communication_service.this.name}.communication.azure.com/"
}

output "sender_email" {
  description = "The sender email address"
  value       = azurerm_email_communication_service_domain.this.from_sender_domain
}