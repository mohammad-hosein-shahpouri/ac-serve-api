variable "REGISTRY_IMAGE" {
  default = "ghcr.io"
}

variable "APP_VERSION" {}

group "default" {
  targets = ["serve-api"]
}

target "serve-api" {
  context    = "."
  dockerfile = "Dockerfile"
  platforms  = ["linux/amd64"]
  tags = [
    "${REGISTRY_IMAGE}:v${APP_VERSION}",
    "${REGISTRY_IMAGE}:latest",  
  ]
}
