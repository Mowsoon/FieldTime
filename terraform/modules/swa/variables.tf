variable "project_name" {
  type        = string
  description = "The name of the project"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the existing resource group"
}

variable "location" {
  type        = string
  description = "The location of the resources"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resource"
  default     = {}
}

variable "backend_resource_id" {
  type        = string
  description = "The ARM resource ID of the backend container instance to link."
}