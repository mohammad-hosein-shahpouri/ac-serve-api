variable "REGISTRY_IMAGE" {
  default = "ghcr.io"
}

variable "VERSION" {}

group "default" {
  targets = ["serve-api"]
}

target "serve-api" {
  context    = "."
  dockerfile = "Dockerfile"
  platforms  = ["linux/amd64"]
  tags = [
    "${REGISTRY_IMAGE}:v${VERSION}",
    "${REGISTRY_IMAGE}:latest",  
  ]
}
