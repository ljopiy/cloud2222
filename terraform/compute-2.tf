resource "yandex_compute_instance" "backend_2" {
  name        = "cloud-notes-backend-2"
  platform_id = "standard-v3"
  zone        = "ru-central1-b" 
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
    subnet_id = yandex_vpc_subnet.cloud-notes-subnet-b.id  
    nat       = true
  }

  allow_stopping_for_update = true
  
  metadata = {
    ssh-keys = "ubuntu:${var.ssh_public_key}"
  }
}