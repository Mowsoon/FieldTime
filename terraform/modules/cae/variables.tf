variable "name" {
  type        = string
  description = "The name of the container app environment"
}
variable "location" {
  type        = string
  description = "The Azure region where resources will be deployed"
}
variable "resource_group_name" {
  type        = string
  description = "The name of the target resource group"
}
variable "log_analytics_workspace_id" {
  type        = string
  description = "The ID of the Log Analytics workspace associated with the environment"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resources"
  default     = {}
}