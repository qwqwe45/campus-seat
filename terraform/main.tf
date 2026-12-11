data "cloudstack_zone" "dku" {
  filter {
    name  = "name"
    value = "DKU"
  }
}

data "cloudstack_template" "ubuntu" {
  template_filter = "featured"
  filter {
    name  = "name"
    value = "^Ubuntu_24[.]04$"
  }
}

data "cloudstack_service_offering" "small" {
  filter {
    name  = "name"
    value = "^Small$"
  }
}

locals {
  hosts       = toset(concat(["edge", "data"], [for i in range(var.app_count) : format("app-%02d", i + 1)]))
  public_key  = trimspace(file(pathexpand(var.ssh_public_key_path)))
  cloud_config = {
    ssh_pwauth          = false
    disable_root        = true
    ssh_authorized_keys = [local.public_key]
  }
}

resource "cloudstack_instance" "vm" {
  for_each = local.hosts

  name             = "${var.name_prefix}-${each.key}"
  display_name     = "${var.name_prefix}-${each.key}"
  service_offering = data.cloudstack_service_offering.small.id
  network_id       = var.shared_network_id
  template         = data.cloudstack_template.ubuntu.id
  zone             = data.cloudstack_zone.dku.name
  root_disk_size   = 20
  expunge          = true
  user_data        = "#cloud-config\n${yamlencode(local.cloud_config)}"

  lifecycle {
    precondition {
      condition     = can(regex("^ssh-ed25519 [A-Za-z0-9+/=]+( .*)?$", local.public_key))
      error_message = "ssh_public_key_path must point to an Ed25519 public key."
    }
  }
}
