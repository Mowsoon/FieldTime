resource "azurerm_servicebus_namespace" "this" {
  count               = var.create_namespace ? 1 : 0
  name                = var.namespace_name
  location            = var.location
  resource_group_name = var.resource_group_name
  sku                 = "Standard"

  local_auth_enabled  = false
  minimum_tls_version = "1.2"

  tags = var.tags
}

data "azurerm_servicebus_namespace" "existing" {
  count               = var.create_namespace ? 0 : 1
  name                = var.namespace_name
  resource_group_name = var.resource_group_name
}

resource "azurerm_servicebus_queue" "queue" {
  name         = var.queue_name
  namespace_id = var.create_namespace ? azurerm_servicebus_namespace.this[0].id : data.azurerm_servicebus_namespace.existing[0].id

  batched_operations_enabled = true
}

resource "azurerm_monitor_metric_alert" "dlq_depth" {
  name                = "alert-dlq-${var.queue_name}"
  resource_group_name = var.resource_group_name
  scopes              = [var.create_namespace ? azurerm_servicebus_namespace.this[0].id : data.azurerm_servicebus_namespace.existing[0].id]
  description         = "Dead-lettered messages present on queue ${var.queue_name}"
  severity            = 1
  frequency           = "PT5M"
  window_size         = "PT5M"

  criteria {
    metric_namespace = "Microsoft.ServiceBus/namespaces"
    metric_name      = "DeadletteredMessages"
    aggregation      = "Average"
    operator         = "GreaterThan"
    threshold        = 0

    dimension {
      name     = "EntityName"
      operator = "Include"
      values   = [var.queue_name]
    }
  }

  dynamic "action" {
    for_each = var.dlq_alert_action_group_id != null ? [1] : []
    content {
      action_group_id = var.dlq_alert_action_group_id
    }
  }

  tags = var.tags
}