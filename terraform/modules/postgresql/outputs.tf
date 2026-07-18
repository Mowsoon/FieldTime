output "server_fqdn" {
  value       = azurerm_postgresql_flexible_server.this.fqdn
  description = "The fully qualified domain name of the PostgreSQL flexible server"
}

output "database_name_1" {
  value       = azurerm_postgresql_flexible_server_database.DB_1.name
  description = "The name of the first database"
}