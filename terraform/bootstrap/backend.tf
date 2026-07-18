terraform {
  backend "azurerm" {
    resource_group_name  = "rg-fieldtime-prod"
    storage_account_name = "stfieldtimetfstate"
    container_name       = "tfstate"
    key                  = "boostrap.terraform.tfstate"
    use_azuread_auth     = true
  }
}