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