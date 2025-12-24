# Virtual Network Architecture (Пункт 7 ТЗ)

## Дата создания: 2024-12-21

## Созданные ресурсы:

### 1. Облачная сеть (Cloud Network)
- **Имя:** `cloud-notes-network`
- **Назначение:** Изоляция и безопасность компонентов Cloud Notes
- **Регион:** ru-central1
- **Статус:** Активна

### 2. Подсеть (Subnet)
- **Имя:** `cloud-notes-subnet-a`
- **Зона доступности:** ru-central1-a
- **CIDR блок:** `10.128.0.0/24` (256 адресов)
- **Диапазон адресов:** 10.128.0.0 - 10.128.0.255
- **Назначение:** Размещение backend-серверов и внутренних сервисов

### 3. Группа безопасности (Security Group)
- **Имя:** `cloud-notes-sg`
- **Сеть:** cloud-notes-network
- **Правила доступа:**

#### Входящие правила (Ingress):
| Назначение | Протокол | Порт | Источник | Описание |
|------------|----------|------|----------|----------|
| Web access | TCP | 80 | 0.0.0.0/0 | HTTP трафик |
| Secure web | TCP | 443 | 0.0.0.0/0 | HTTPS трафик |
| API access | TCP | 5000 | 0.0.0.0/0 | Flask REST API |
| Administration | TCP | 22 | 0.0.0.0/0 | SSH для управления |

#### Исходящие правила (Egress):
| Назначение | Протокол | Порт | Назначение | Описание |
|------------|----------|------|------------|----------|
| Outbound | Любой | Любой | 0.0.0.0/0 | Разрешить весь исходящий трафик |

## Архитектура сети:

```mermaid
graph TB
    Internet["Интернет"] --> LB[Load Balancer]
    
    LB --> SG[Security Group<br/>cloud-notes-sg]
    
    SG --> VPC[VPC Network<br/>cloud-notes-network]
    
    VPC --> Subnet[Subnet<br/>10.128.0.0/24]
    
    Subnet --> BE1[Backend Instance 1<br/>10.128.0.10]
    Subnet --> BE2[Backend Instance 2<br/>10.128.0.11]
    
    BE1 --> OS[Object Storage]
    BE2 --> OS
    
    BE1 --> CF[Cloud Functions]
    BE2 --> CF
    
    Subnet --> MySQL[(Managed MySQL)]