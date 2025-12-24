# find_and_create_dashboard.py
import requests
import json
import time

IAM_TOKEN = "ваш_токен_здесь"
FOLDER_ID = "ваш_folder_id_здесь"

headers = {
    'Authorization': f'Bearer {IAM_TOKEN}',
    'Content-Type': 'application/json'
}

def create_dashboard():
    """Создает дашборд с найденными метриками"""
    
    # Шаг 1: Получить список метрик
    print("1. Getting list of metrics...")
    list_url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/metrics/list"
    list_params = {"folderId": FOLDER_ID}
    
    list_response = requests.get(list_url, headers=headers, params=list_params)
    
    if list_response.status_code != 200:
        print(f"❌ Failed to get metrics list: {list_response.status_code}")
        print(list_response.text[:500])
        return
    
    metrics_list = list_response.json()
    
    # Шаг 2: Ищем cloud_notes метрики
    print("\n2. Searching for cloud_notes metrics...")
    cloud_notes_metrics = []
    
    for metric in metrics_list.get('metrics', []):
        name = metric.get('name', '')
        if 'cloud_notes' in name or 'cloud.notes' in name:
            cloud_notes_metrics.append(metric)
            print(f"✅ Found: {name}")
    
    if not cloud_notes_metrics:
        print("❌ No cloud_notes metrics found!")
        print("\nTrying to find any custom metrics...")
        for metric in metrics_list.get('metrics', []):
            name = metric.get('name', '')
            if 'custom' in name:
                print(f"Found custom metric: {name}")
                cloud_notes_metrics.append(metric)
    
    # Шаг 3: Создаем дашборд
    if cloud_notes_metrics:
        print(f"\n3. Found {len(cloud_notes_metrics)} metrics. Creating dashboard...")
        
        # Формируем виджеты
        widgets = []
        
        for i, metric in enumerate(cloud_notes_metrics[:5]):  # Первые 5 метрик
            metric_name = metric['name']
            
            widget = {
                "position": {
                    "x": (i % 2) * 6,
                    "y": (i // 2) * 6,
                    "width": 6,
                    "height": 6
                },
                "type": "chart",
                "title": f"Metric: {metric_name}",
                "source": {
                    "type": "manual",
                    "queries": [
                        {
                            "query": metric_name,
                            "downsampling": {
                                "gridInterval": "1m",
                                "gapFilling": "null",
                                "maxPoints": 100
                            }
                        }
                    ],
                    "chartType": "line"
                }
            }
            widgets.append(widget)
        
        # Создаем дашборд
        dashboard_payload = {
            "name": "Cloud Notes Monitoring",
            "description": "Мониторинг Cloud Notes приложения",
            "labels": {
                "service": "cloud_notes",
                "environment": "production"
            },
            "widgets": widgets
        }
        
        create_url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/dashboards"
        create_params = {"folderId": FOLDER_ID}
        
        create_response = requests.post(
            create_url,
            headers=headers,
            params=create_params,
            json=dashboard_payload
        )
        
        if create_response.status_code == 200:
            result = create_response.json()
            print(f"\n🎉 Dashboard created successfully!")
            print(f"Dashboard ID: {result.get('id')}")
            print(f"Name: {result.get('name')}")
            
            # Ссылка на дашборд
            dashboard_url = f"https://console.cloud.yandex.ru/folders/{FOLDER_ID}/monitoring/dashboards/{result.get('id')}"
            print(f"\n📊 Dashboard URL: {dashboard_url}")
            
        else:
            print(f"\n❌ Failed to create dashboard: {create_response.status_code}")
            print(create_response.text[:500])
    
    else:
        print("\n❌ No metrics found to create dashboard")
        print("\nTry sending test metric first...")
        send_test_metric()

def send_test_metric():
    """Отправляет тестовую метрику"""
    print("\nSending test metric...")
    
    url = f"https://monitoring.api.cloud.yandex.net/monitoring/v2/data/write?folderId={FOLDER_ID}"
    
    payload = {
        "metrics": [
            {
                "name": "custom.cloud_notes.test_metric",
                "labels": {
                    "service": "cloud_notes",
                    "test": "true"
                },
                "value": 100.0
            }
        ]
    }
    
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        print("✅ Test metric sent successfully!")
        print(f"Response: {response.json()}")
        
        # Ждем и проверяем
        print("\nWaiting 30 seconds for metric to appear...")
        time.sleep(30)
        
        # Проверяем появилась ли метрика
        check_metric()
    else:
        print(f"❌ Failed to send test metric: {response.status_code}")
        print(response.text[:500])

def check_metric():
    """Проверяет появилась ли тестовая метрика"""
    print("\nChecking if test metric is available...")
    
    url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/data/read"
    
    payload = {
        "folderId": FOLDER_ID,
        "selector": {
            "metric": "custom.cloud_notes.test_metric"
        },
        "fromTime": "2025-12-21T19:00:00Z",
        "toTime": "2025-12-21T20:00:00Z"
    }
    
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code == 200:
        data = response.json()
        if 'timeSeries' in data and data['timeSeries']:
            print("✅ Test metric found in monitoring!")
            for ts in data['timeSeries']:
                print(f"  Metric: {ts.get('metric', {}).get('name')}")
                print(f"  Points: {len(ts.get('points', []))}")
        else:
            print("❌ Test metric not found yet (try again in 1-2 minutes)")
    else:
        print(f"❌ Check failed: {response.status_code}")
        print(response.text[:200])

if __name__ == "__main__":
    print("=== Yandex Cloud Dashboard Creator ===")
    print(f"Folder: {FOLDER_ID}")
    print("-" * 50)
    
    create_dashboard()