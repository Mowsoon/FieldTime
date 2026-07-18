# ---------------------------------------------------------------------------
# 1. Principal Identity Management
# ---------------------------------------------------------------------------
module "identity" {
  source              = "../../modules/identity"
  identity_name       = "id-${var.project_name}-prod"
  resource_group_name = data.azurerm_resource_group.rg.name
  location            = var.location
  tags                = local.tags
}

data "azurerm_role_definition" "acs_email_sender" {
  role_definition_id = "00000000-0000-0000-0000-000000000000"
  scope              = data.azurerm_resource_group.rg.id
}

module "rbac_main_app" {
  source       = "../../modules/rbac"
  principal_id = module.identity.principal_id

  role_assignments = {
    "acr_pull" = {
      role_definition_name = "AcrPull"
      scope                = module.acr.acr_id
    },
    "kv_secrets_user" = {
      role_definition_name = "Key Vault Secrets User"
      scope                = module.keyvault.key_vault_id
    },
    "sb_namespace_sender" = {
      role_definition_name = "Azure Service Bus Data Sender"
      scope                = module.servicebus.servicebus_namespace_id
    },
    "sb_namespace_receiver" = {
      role_definition_name = "Azure Service Bus Data Receiver"
      scope                = module.servicebus.servicebus_namespace_id
    },
    "acs_email_sender" = {
      role_definition_name = data.azurerm_role_definition.acs_email_sender.name
      scope                = module.acs.acs_id
    }
  }
}

# ---------------------------------------------------------------------------
# 2. Job Inactivity Check Identity
# ---------------------------------------------------------------------------
module "identity_inactivity_job" {
  source              = "../../modules/identity"
  identity_name       = "${var.project_name}-inactivity-job"
  resource_group_name = data.azurerm_resource_group.rg.name
  location            = var.location
  tags                = local.tags
}

module "rbac_inactivity_job" {
  source       = "../../modules/rbac"
  principal_id = module.identity_inactivity_job.principal_id

  role_assignments = {
    "acr_pull" = {
      role_definition_name = "AcrPull"
      scope                = module.acr.acr_id
    },
    "sb_queue_sender" = {
      role_definition_name = "Azure Service Bus Data Sender"
      scope                = module.notification_queue.queue_id
    }
  }
}