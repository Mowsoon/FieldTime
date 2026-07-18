variable "server_name" {
  type        = string
  description = "The name of the PostgreSQL flexible server"
}

variable "resource_group_name" {
  type        = string
  description = "The name of the resource group"
}

variable "location" {
  type        = string
  description = "The location of the PostgreSQL flexible server"
}

variable "project_name" {
  type        = string
  description = "The name of the project, used for tagging and naming conventions"
}

variable "pg_version" {
  type        = string
  description = "The version of PostgreSQL to use"
  default     = "15"
}

variable "storage_mb" {
  type        = number
  description = "The storage size in MB for the PostgreSQL flexible server"
  default     = 32768
}

variable "sku_name" {
  type        = string
  description = "The SKU name for the PostgreSQL flexible server"
  default     = "B_Standard_B1ms"
}

variable "tags" {
  type        = map(string)
  description = "A map of tags to assign to the resource"
  default     = {}
}