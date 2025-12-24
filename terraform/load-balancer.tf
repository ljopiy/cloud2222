# Целевая группа
resource "yandex_lb_target_group" "backend_group" {
  name      = "cloud-notes-backend-group"
  folder_id = "b1gsdg7104cqudlmbc99"
  
  target {
    subnet_id = yandex_vpc_subnet.cloud-notes-subnet-a.id
    address   = yandex_compute_instance.backend.network_interface.0.ip_address
  }
  
  target {
    subnet_id = yandex_vpc_subnet.cloud-notes-subnet-b.id
    address   = yandex_compute_instance.backend_2.network_interface.0.ip_address
  }
}

# Балансировщик с привязкой к целевой группе
resource "yandex_lb_network_load_balancer" "cloud_notes_lb" {
  name      = "cloud-notes-load-balancer"
  folder_id = "b1gsdg7104cqudlmbc99"
  
  listener {
    name = "http"
    port = 80
    external_address_spec {
      ip_version = "ipv4"
    }
  }

  listener {
    name = "api"
    port = 5000
    external_address_spec {
      ip_version = "ipv4"
    }
  }
  
  # Привязка целевой группы
  attached_target_group {
    target_group_id = yandex_lb_target_group.backend_group.id
    
    healthcheck {
      name = "http"
      http_options {
        port = 80
        path = "/"
      }
    }
  }
}