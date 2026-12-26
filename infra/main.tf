# Acolyte on AWS: tools, Region and settings

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ca-central-1"

  # Every resource carries these tags, so its cost can be found on the bill
  default_tags {
    tags = {
      Project   = "acolyte"
      ManagedBy = "terraform"
    }
  }
}

variable "my_ip" {
  description = "The only address that may reach the API, such as 203.0.113.7"
  type        = string
}

variable "running" {
  description = "How many copies of the app to run: 1 is on, 0 is off"
  type        = number
  default     = 0
}
variable "hybrid" {
  description = "Keyword search alongside meaning search: on or off"
  type        = string
  default     = "on"
}

variable "rerank" {
  description = "Reranking of the top 20 passages: on or off"
  type        = string
  default     = "off"
}

data "aws_caller_identity" "current" {}

locals {
  account = data.aws_caller_identity.current.account_id
}