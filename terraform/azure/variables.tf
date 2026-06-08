variable "azure_location" {
  description = "Azure region for resource deployment"
  type        = string
  default     = "East US"
}

variable "environment" {
  description = "Environment name (production, staging, development)"
  type        = string
  default     = "production"
}

variable "vnet_address_space" {
  description = "Address space for the virtual network"
  type        = string
  default     = "10.1.0.0/16"
}

variable "frontend_subnet_cidr" {
  description = "CIDR block for frontend subnet"
  type        = string
  default     = "10.1.1.0/24"
}

variable "backend_subnet_cidr" {
  description = "CIDR block for backend subnet"
  type        = string
  default     = "10.1.2.0/24"
}

variable "database_subnet_cidr" {
  description = "CIDR block for database subnet"
  type        = string
  default     = "10.1.3.0/24"
}

variable "vm_admin_username" {
  description = "Admin username for virtual machines"
  type        = string
  default     = "azureadmin"
}

variable "ssh_public_key" {
  description = "SSH public key for VM authentication"
  type        = string
  sensitive   = true
}

variable "db_username" {
  description = "PostgreSQL admin username"
  type        = string
  default     = "cloudwise"
  sensitive   = true
}

variable "db_password" {
  description = "PostgreSQL admin password"
  type        = string
  sensitive   = true
}
