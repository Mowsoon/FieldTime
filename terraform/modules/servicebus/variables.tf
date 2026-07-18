variable "namespace_name" {
  type        = string
  description = "The name of the Service Bus namespace"
}

variable "location" {
  type        = string
  description = "The location of the Service Bus namespace"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the resource group"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resource"
  default     = {}
}

variable "queue_name" {
  type        = string
  description = "The name of the queue"
}

variable "create_namespace" {
  type        = bool
  description = "Whether to create the namespace or not"
  default     = true
}

variable "dlq_alert_action_group_id" {
  type        = string
  description = "ID of the action group notified when the queue's dead-letter depth is non-zero (null disables notification, the alert itself is always created)"
  default     = null
}