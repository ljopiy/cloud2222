resource "yandex_vpc_subnet" "cloud-notes-subnet-b" {
  name           = "cloud-notes-subnet-b"
  zone           = "ru-central1-b"
  network_id     = yandex_vpc_network.cloud-notes-network.id
  v4_cidr_blocks = ["10.129.0.0/24"]
}