variable "app_name" {
  type        = string
  description = "The name of the application"
}

variable "location" {
  type        = string
  description = "The location of the resources"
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