variable "project_name" {
  type        = string
  description = "The name of the project"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the existing resource group"
}

variable "data_location" {
  type    = string
  default = "Europe"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resource"
  default     = {}
}
