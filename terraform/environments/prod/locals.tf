locals {
  tags = {
    Project     = var.project_name
    Environment = "prod"
    ManagedBy   = "Terraform"
  }
}


locals {
  aca_jobs = {
    "auto-validate" = {
      name             = "auto-validate"
      cpu              = 0.5
      memory           = "1Gi"
      cron_expression  = "0 2 * * *"
      command          = ["python", "-m", "src.cli.auto_validate"]
      timeout          = 600
      trigger_type     = "Schedule"
      parallelism      = 1
      retry_limit      = 0
      completion_count = 1
    },
    "inactivity-check" = {
      name             = "inactivity-check"
      cpu              = 0.25
      memory           = "0.5Gi"
      cron_expression  = "0 6 * * 1"
      command          = ["python", "-m", "src.cli.inactivity_check"]
      timeout          = 300
      trigger_type     = "Schedule"
      parallelism      = 1
      retry_limit      = 2
      completion_count = 1
    }
  }
}