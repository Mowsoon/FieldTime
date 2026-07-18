variable "name" {
  type        = string
  description = "The name of the container job"
}

variable "location" {
  type        = string
  description = "The Azure region where resources will be deployed"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the target resource group"
}

variable "cae_id" {
  type        = string
  description = "The ID of the container app environment"
}

variable "cpu" {
  type        = number
  description = "The amount of CPU cores to allocate to the container job"
}

variable "memory" {
  type        = string
  description = "The amount of memory to allocate to the container job (e.g., 1Gi)"
}

variable "acr_login_server" {
  type        = string
  description = "The login server for the Azure Container Registry"
}

variable "identity_id" {
  type        = string
  description = "The Resource ID of the User Assigned Identity"
}

variable "trigger_type" {
  type        = string
  description = "The trigger type for the container job"
  default     = "Schedule"
}

variable "cron_expression" {
  type        = string
  description = "The cron expression for the container job"
  default     = "0 2 * * *"
}

variable "parallelism" {
  type        = number
  description = "The number of parallel replicas to run for the container job"
  default     = 1
}

variable "replica_timeout_in_seconds" {
  type        = number
  description = "The timeout for each replica in seconds"
  default     = 1800
}

variable "replica_retry_limit" {
  type        = number
  description = "The number of retries for each replica"
  default     = 0
}

variable "replica_completion_count" {
  type        = number
  description = "The number of replicas to complete before the job is marked as completed"
  default     = 1
}

variable "image" {
  type        = string
  description = "The image to run for the container job"
  default     = "mcr.microsoft.com/azuredocs/aci-helloworld:latest"
}

variable "command" {
  type        = list(string)
  description = "The command to run for the container job"
  default     = []
}

variable "secrets" {
  type = list(object({
    name                = string
    key_vault_secret_id = string
    identity            = string
  }))
  description = "A list of Key Vault secrets to map into the container job"
  default     = []
}

variable "env_variables" {
  type = list(object({
    name        = string
    value       = optional(string)
    secret_name = optional(string)
  }))
  description = "A list of environment variables to configure in the container"
  default     = []
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resources"
  default     = {}
}