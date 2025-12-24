#!/bin/bash

set -e  # Выход при ошибке

echo "🚀 Инициализация проекта Cloud Notes в Yandex Cloud"

# 1. Проверяем наличие YC CLI
if ! command -v yc &> /dev/null; then
    echo "❌ YC CLI не установлен. Установите: https://cloud.yandex.ru/docs/cli/quickstart"
    exit 1
fi

# 2. Аутентифицируемся
echo "🔑 Аутентификация в Yandex Cloud..."
yc config profile create cloud-notes || true
yc config set token ${YC_TOKEN}

# 3. Получаем ID облака и каталога
echo "📋 Получение информации об облаке..."
YC_CLOUD_ID=$(yc resource-manager cloud list --format=json | jq -r '.[0].id')
YC_FOLDER_ID=$(yc resource-manager folder list --format=json | jq -r '.[0].id')

# 4. Создаем Service Account для Terraform
echo "👤 Создание Service Account..."
SA_NAME="cloud-notes-terraform-sa"
SA_ID=$(yc iam service-account create --name $SA_NAME --folder-id $YC_FOLDER_ID --format=json | jq -r '.id')

# 5. Назначаем роли
echo "🔐 Назначение ролей Service Account..."
yc resource-manager folder add-access-binding $YC_FOLDER_ID \
  --role editor \
  --subject serviceAccount:$SA_ID

yc resource-manager folder add-access-binding $YC_FOLDER_ID \
  --role storage.editor \
  --subject serviceAccount:$SA_ID

# 6. Создаем статический ключ доступа
echo "🔑 Создание статического ключа..."
SA_KEYS=$(yc iam access-key create --service-account-name $SA_NAME --format=json)
SA_ACCESS_KEY=$(echo $SA_KEYS | jq -r '.access_key.key_id')
SA_SECRET_KEY=$(echo $SA_KEYS | jq -r '.secret')

# 7. Создаем файл .auto.tfvars
echo "📝 Создание переменных Terraform..."
cat > terraform/.auto.tfvars << EOF
yc_token       = "${YC_TOKEN}"
yc_cloud_id    = "${YC_CLOUD_ID}"
yc_folder_id   = "${YC_FOLDER_ID}"
sa_access_key  = "${SA_ACCESS_KEY}"
sa_secret_key  = "${SA_SECRET_KEY}"
project_name   = "cloud-notes"
environment    = "dev"
EOF

# 8. Инициализируем Terraform
echo "🔄 Инициализация Terraform..."
cd terraform
terraform init

# 9. План развертывания
echo "📋 Просмотр плана развертывания..."
terraform plan

echo "✅ Инициализация завершена!"
echo ""
echo "📋 Информация для развертывания:"
echo "   Cloud ID:    $YC_CLOUD_ID"
echo "   Folder ID:   $YC_FOLDER_ID"
echo "   SA ID:       $SA_ID"
echo "   Access Key:  $SA_ACCESS_KEY"
echo ""
echo "🚀 Для развертывания выполните:"
echo "   cd terraform && terraform apply"