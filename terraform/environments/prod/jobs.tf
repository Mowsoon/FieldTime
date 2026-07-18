# ---------------------------------------------------------------------------
# 1. Job : Auto-Validation
# ---------------------------------------------------------------------------
module "job_auto_validate" {
  source              = "../../modules/containerjob"
  name                = "job-auto-validate"
  location            = var.location
  resource_group_name = var.resource_group_name
  cae_id              = module.cae.id
  tags                = local.tags

  identity_id      = module.identity.id
  acr_login_server = module.acr.login_server

  trigger_type               = local.aca_jobs["auto-validate"].trigger_type
  cron_expression            = local.aca_jobs["auto-validate"].cron_expression
  parallelism                = local.aca_jobs["auto-validate"].parallelism
  replica_timeout_in_seconds = local.aca_jobs["auto-validate"].timeout
  replica_retry_limit        = local.aca_jobs["auto-validate"].retry_limit
  replica_completion_count   = local.aca_jobs["auto-validate"].completion_count
  command                    = local.aca_jobs["auto-validate"].command
  cpu                        = local.aca_jobs["auto-validate"].cpu
  memory                     = local.aca_jobs["auto-validate"].memory

  secrets = []

  env_variables = [
    { name = "DB_HOST", value = module.postgresql.server_fqdn },
    { name = "DB_PORT", value = "5432" },
    { name = "DB_USER", value = module.identity.name },
    { name = "DB_NAME", value = module.postgresql.database_name_1 },
    { name = "AZURE_CLIENT_ID", value = module.identity.client_id }
  ]

  depends_on = [module.rbac_main_app]
}

# ---------------------------------------------------------------------------
# 2. Job : Inactivity Check
# ---------------------------------------------------------------------------
module "job_inactivity_check" {
  source              = "../../modules/containerjob"
  name                = "job-inactivity-check"
  location            = var.location
  resource_group_name = var.resource_group_name
  cae_id              = module.cae.id
  tags                = local.tags

  identity_id      = module.identity_inactivity_job.id
  acr_login_server = module.acr.login_server

  trigger_type               = local.aca_jobs["inactivity-check"].trigger_type
  cron_expression            = local.aca_jobs["inactivity-check"].cron_expression
  parallelism                = local.aca_jobs["inactivity-check"].parallelism
  replica_timeout_in_seconds = local.aca_jobs["inactivity-check"].timeout
  replica_retry_limit        = local.aca_jobs["inactivity-check"].retry_limit
  replica_completion_count   = local.aca_jobs["inactivity-check"].completion_count
  command                    = local.aca_jobs["inactivity-check"].command
  cpu                        = local.aca_jobs["inactivity-check"].cpu
  memory                     = local.aca_jobs["inactivity-check"].memory

  secrets = []

  env_variables = [
    { name = "DB_HOST", value = module.postgresql.server_fqdn },
    { name = "DB_PORT", value = "5432" },
    { name = "DB_USER", value = module.identity_inactivity_job.name },
    { name = "DB_NAME", value = module.postgresql.database_name_1 },
    { name = "AZURE_CLIENT_ID", value = module.identity_inactivity_job.client_id },

    { name = "SERVICEBUS_FULLY_QUALIFIED_NAMESPACE", value = "${module.servicebus.servicebus_namespace_name}.servicebus.windows.net" },
    { name = "NOTIFICATION_QUEUE_NAME", value = var.notification_queue_name },
    { name = "MANAGER_EMAIL", value = var.management_email }
  ]

  depends_on = [module.rbac_inactivity_job]
}