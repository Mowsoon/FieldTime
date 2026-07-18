output "api_key" {
  value       = azurerm_static_web_app.frontend.api_key
  description = "SWA Deployment Key"
  sensitive   = true
}