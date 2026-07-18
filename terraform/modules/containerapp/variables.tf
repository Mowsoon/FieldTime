variable "app_name" {
  type        = string
  description = "The name of the container app"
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
  description = "The amount of CPU cores to allocate to the container app"
}

variable "memory" {
  type        = string
  description = "The amount of memory to allocate to the container app (e.g., 1Gi)"
}

variable "acr_login_server" {
  type        = string
  description = "The login server for the Azure Container Registry"
}

variable "identity_id" {
  type        = string
  description = "The Resource ID of the User Assigned Identity"
}

variable "ingress_enabled" {
  type        = bool
  description = "Specifies whether HTTP ingress is enabled for the container app"
  default     = false
}

variable "target_port" {
  type        = number
  description = "The target port on the container to route traffic to"
  default     = null
}

variable "secrets" {
  type = list(object({
    name                = string
    key_vault_secret_id = string
    identity            = string
  }))
  description = "A list of Key Vault secrets to map into the container app"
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

variable "probes" {
  type = list(object({
    type                    = string
    transport               = string
    port                    = number
    path                    = optional(string, null)
    initial_delay           = optional(number, 15)
    interval_seconds        = optional(number, 10)
    failure_count_threshold = optional(number, 3)
    success_count_threshold = optional(number, 1)
  }))
  description = "A list of liveness and readiness probes for the container"
  default     = []
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resources"
  default     = {}
}