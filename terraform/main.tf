terraform {
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = ">= 0.87.0"
    }
  }
  
  # Локальное хранение состояния 
  backend "local" {
    path = "terraform.tfstate"
  }
}

provider "yandex" {
  service_account_key_file = "/home/husainova/.config/yandex-cloud/sa-key.json"
  cloud_id  = "b1gvl1uu5pqolbq9tu5j"
  folder_id = "b1gsdg7104cqudlmbc99"
  zone      = "ru-central1-a"
}

resource "yandex_vpc_network" "cloud-notes-network" {
  name = "cloud-notes-network"
}

resource "yandex_vpc_subnet" "cloud-notes-subnet-a" {
  name           = "cloud-notes-subnet-a"
  zone           = "ru-central1-a"
  network_id     = yandex_vpc_network.cloud-notes-network.id
  v4_cidr_blocks = ["10.128.0.0/24"]
}