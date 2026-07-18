resource "azurerm_role_assignment" "this" {
  for_each = var.role_assignments

  principal_id         = var.principal_id
  role_definition_name = each.value.role_definition_name
  scope                = each.value.scope
}