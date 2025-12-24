variable "ssh_public_key" {
  description = "SSH public key for VM access"
  type        = string
}

variable "db_password" {
  description = "Password for MySQL database"
  type        = string
  sensitive   = true
}
