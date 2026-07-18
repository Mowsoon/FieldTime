module "servicebus" {
  source              = "../../modules/servicebus"
  namespace_name      = "sb-${var.project_name}-prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  queue_name          = var.main_queue_name
  tags                = local.tags

  dlq_alert_action_group_id = azurerm_monitor_action_group.ops.id
}

module "notification_queue" {
  source              = "../../modules/servicebus"
  namespace_name      = "sb-${var.project_name}-prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  queue_name          = var.notification_queue_name
  tags                = local.tags
  create_namespace    = false

  dlq_alert_action_group_id = azurerm_monitor_action_group.ops.id

  depends_on = [module.servicebus]
}

