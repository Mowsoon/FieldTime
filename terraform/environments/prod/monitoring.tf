# ---------------------------------------------------------------------------
# Monitoring : Action group receiving engineering alerts (DLQ depth, ...)
# ---------------------------------------------------------------------------
resource "azurerm_monitor_action_group" "ops" {
  name                = "ag-${var.project_name}-ops-prod"
  resource_group_name = var.resource_group_name
  short_name          = "ct-ops"

  email_receiver {
    name                    = "ops-email"
    email_address           = var.alerts_email
    use_common_alert_schema = true
  }

  tags = local.tags
}
