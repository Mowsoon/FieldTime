# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
variable "project_name" {
  type        = string
  description = "The name of the project"
  default     = "fieldtime"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the existing resource group"
  default     = "rg-fieldtime-prod"
}

variable "location" {
  type        = string
  description = "The location of the resources"
  default     = "francecentral"
}

variable "location-front" {
  type        = string
  description = "The location of the SWA"
  default     = "westeurope"
}




# ---------------------------------------------------------------------------
# Database & Stateful
# ---------------------------------------------------------------------------
variable "pg_storage_mb" {
  type        = number
  description = "The storage size in MB for the PostgreSQL server"
  default     = 32768
}


# ---------------------------------------------------------------------------
# Compute & Apps
# ---------------------------------------------------------------------------
variable "worker_cpu" {
  type        = number
  description = "The amount of CPU to allocate to the worker"
  default     = 0.5
}

variable "worker_memory" {
  type        = string
  description = "The amount of memory to allocate to the worker"
  default     = "1Gi"
}

variable "api_worker_target_port" {
  type        = number
  description = "The target port for the worker container"
  default     = 8080
}

variable "api_worker_health_port" {
  type        = number
  description = "The health port for the worker container"
  default     = 9000
}


# ---------------------------------------------------------------------------
# Integrations
# ---------------------------------------------------------------------------
variable "lucca_api_url" {
  type        = string
  description = "The base URL for the Lucca API"
  default     = "https://acme.ilucca.net/api/v3"
}

variable "pme_api_url" {
  type        = string
  description = "The base URL for the PlanningPME API"
  default     = "https://api.planningpme.com/acme"
}

# ---------------------------------------------------------------------------
# Queue
# ---------------------------------------------------------------------------

variable "main_queue_name" {
  type        = string
  description = "The name of the Service Bus queue"
  default     = "raw_time_entries_queue"
}

variable "notification_queue_name" {
  type        = string
  description = "The name of the Service Bus queue"
  default     = "notification_queue"
}

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
variable "management_email" {
  type        = string
  description = "The email address of the manager"
  default     = "manager@example.com"
}

variable "alerts_email" {
  type        = string
  description = "The email address receiving engineering alerts (dead-letter queue depth, ...)"
  default     = "manager@example.com"
}