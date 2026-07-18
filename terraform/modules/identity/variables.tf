variable "identity_name" {
  type        = string
  description = "The name of the user-assigned identity"
}

variable "location" {
  type        = string
  description = "The Azure region where the identity will be created"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the resource group where the identity will be created"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the identity"
  default     = {}
}