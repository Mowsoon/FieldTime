variable "principal_id" {
  type        = string
  description = "The principal ID for the role assignment"
}

variable "role_assignments" {
  description = "A map of role assignments to create"
  type = map(object({
    role_definition_name = string
    scope                = string
  }))
  default = {}
}