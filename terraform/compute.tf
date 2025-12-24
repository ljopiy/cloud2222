resource "yandex_compute_instance" "backend" {
  name        = "cloud-notes-backend-1"
  platform_id = "standard-v3"
  zone        = "ru-central1-a"
  folder_id   = "b1gsdg7104cqudlmbc99"

  resources {
    cores  = 2
    memory = 2
  }

  boot_disk {
    initialize_params {
      image_id = "fd81r1dpns2m4mgssm0q"
      size     = 20
      type     = "network-ssd"
    }
  }

  network_interface {
    subnet_id = yandex_vpc_subnet.cloud-notes-subnet-a.id
    nat       = true
  }

  allow_stopping_for_update = true
  
  # Cloud-init конфигурация для установки SSH-ключа
  metadata = {
    user-data = <<-EOF
      #cloud-config
      users:
        - name: ubuntu
          groups: sudo
          shell: /bin/bash
          sudo: ['ALL=(ALL) NOPASSWD:ALL']
          ssh_authorized_keys:
            - ${var.ssh_public_key}
      ssh_pwauth: false
      disable_root: true
    EOF
  }
}