terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }

  # The bucket name is in backend.hcl:
  #   terraform init -backend-config=backend.hcl
  backend "s3" {
    key          = "server/terraform.tfstate"
    region       = "eu-central-1"
    use_lockfile = true # stops two runs from changing the state at once
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "pulse", ManagedBy = "terraform" }
  }
}
