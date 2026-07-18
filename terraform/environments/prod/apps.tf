# ---------------------------------------------------------------------------
# 1. Compute Module
# ---------------------------------------------------------------------------
module "worker" {
  source              = "../../modules/containerapp"
  app_name            = "ca-${var.project_name}-worker-prod"
  resource_group_name = var.resource_group_name
  location            = var.location
  cae_id              = module.cae.id
  cpu                 = var.worker_cpu
  memory              = var.worker_memory
  acr_login_server    = module.acr.login_server
  identity_id         = module.identity.id
  ingress_enabled     = true
  tags                = local.tags

  target_port = var.api_worker_target_port

  probes = [
    {
      type                    = "liveness"
      transport               = "HTTP"
      port                    = var.api_worker_health_port
      path                    = "/health"
      initial_delay           = 15
      interval_seconds        = 10
      failure_count_threshold = 3
    }
  ]

  secrets = [
    {
      name                = "lucca-api-key"
      key_vault_secret_id = "${module.keyvault.key_vault_uri}secrets/LUCCA-API-KEY"
      identity            = module.identity.id
    },
    {
      name                = "pme-api-key"
      key_vault_secret_id = "${module.keyvault.key_vault_uri}secrets/PME-API-KEY"
      identity            = module.identity.id
    },
    {
      name                = "pme-service-key"
      key_vault_secret_id = "${module.keyvault.key_vault_uri}secrets/PME-API-TOKEN"
      identity            = module.identity.id
    }
  ]

  env_variables = [
    {
      name  = "DB_HOST"
      value = module.postgresql.server_fqdn
    },
    {
      name  = "DB_PORT"
      value = "5432"
    },
    {
      name  = "DB_USER"
      value = module.identity.name
    },
    {
      name  = "DB_NAME"
      value = module.postgresql.database_name_1
    },
    {
      name  = "SERVICEBUS_FULLY_QUALIFIED_NAMESPACE"
      value = "${module.servicebus.servicebus_namespace_name}.servicebus.windows.net"
    },
    {
      name  = "SERVICEBUS_QUEUE_NAME"
      value = var.main_queue_name
    },
    {
      name  = "NOTIFICATION_QUEUE_NAME"
      value = var.notification_queue_name
    },
    {
      name  = "AZURE_CLIENT_ID"
      value = module.identity.client_id
    },
    {
      name  = "LUCCA_API_URL"
      value = var.lucca_api_url
    },
    {
      name        = "LUCCA_API_KEY"
      secret_name = "lucca-api-key"
    },
    {
      name  = "PME_API_URL"
      value = var.pme_api_url
    },
    {
      name        = "PME_API_KEY"
      secret_name = "pme-api-key"
    },
    {
      name        = "PME_SERVICE_KEY"
      secret_name = "pme-service-key"
    },
    {
      name  = "ACS_ENDPOINT"
      value = module.acs.acs_endpoint
    },
    {
      name  = "SENDER_EMAIL"
      value = "DoNotReply@${module.acs.sender_email}"
    }
  ]

  depends_on = [module.rbac_main_app, module.rbac_inactivity_job]
}


# ---------------------------------------------------------------------------
# 2. Static Web App
# ---------------------------------------------------------------------------

module "frontend" {
  source              = "../../modules/swa"
  project_name        = var.project_name
  resource_group_name = var.resource_group_name
  location            = var.location-front
  backend_resource_id = module.worker.container_app_id
  tags                = local.tags
}