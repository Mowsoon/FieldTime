output "servicebus_namespace_id" {
  value       = var.create_namespace ? azurerm_servicebus_namespace.this[0].id : data.azurerm_servicebus_namespace.existing[0].id
  description = "The ID of the Service Bus namespace."
}

output "servicebus_namespace_name" {
  value       = var.create_namespace ? azurerm_servicebus_namespace.this[0].name : data.azurerm_servicebus_namespace.existing[0].name
  description = "The name of the Service Bus namespace."
}

output "queue_id" {
  value       = azurerm_servicebus_queue.queue.id
  description = "The ID of the service bus queue"
}