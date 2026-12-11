variable "api_url" {
  type        = string
  description = "Solid Cloud API endpoint."
  default     = "https://dku.kloud.zone/client/api"
}

variable "api_key" {
  description = "CloudStack API key supplied locally."
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "CloudStack secret key supplied locally."
  type        = string
  sensitive   = true
}

variable "name_prefix" {
  type        = string
  description = "Prefix unique within the lab account."

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,15}[a-z0-9]$", var.name_prefix))
    error_message = "Use 3 to 17 lowercase letters, numbers or hyphens, starting with a letter."
  }
}

variable "shared_network_id" {
  type        = string
  description = "ID of the DKU Shared Network reachable over the school VPN."

  validation {
    condition     = can(regex("^[0-9a-fA-F-]{36}$", var.shared_network_id))
    error_message = "Enter the Shared Network UUID from the console."
  }
}

variable "ssh_public_key_path" {
  type        = string
  description = "Path to the operator's SSH public key. The private key stays on the operator's PC."
  default     = "~/.ssh/campusseat_ed25519.pub"
}

variable "app_count" {
  type        = number
  description = "One app VM for baseline, two for failover, three for scale experiments."
  default     = 2

  validation {
    condition     = contains([1, 2, 3], var.app_count)
    error_message = "Choose 1, 2 or 3 app VMs."
  }
}
