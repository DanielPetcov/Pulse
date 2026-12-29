variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "instance_type" {
  description = "All containers together need about 560 MB, so 1 GB is too tight"
  type        = string
  default     = "t3.small"
}

variable "my_ip_cidr" {
  description = "The only address allowed to reach the server, such as 203.0.113.7/32"
  type        = string

  validation {
    condition     = can(cidrnetmask(var.my_ip_cidr)) && endswith(var.my_ip_cidr, "/32")
    error_message = "Use one IPv4 address followed by /32."
  }
}

variable "ssh_public_key_path" {
  type    = string
  default = "~/.ssh/id_ed25519.pub"
}

variable "github_oidc_subject" {
  description = <<-EOT
    The GitHub Actions identity allowed to deploy: this repository, main only.
    The numbers are the owner and repository IDs, so nobody can take over the
    permission by registering the same names later. Show the prefix with:
    gh api repos/OWNER/REPO/actions/oidc/customization/sub
  EOT
  type        = string
  default     = "repo:DanielPetcov@138512478/Pulse@1509194713:ref:refs/heads/main"
}
