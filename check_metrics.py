# check_metrics.py
import requests
import json
import time

IAM_TOKEN = "<YOUR_YANDEX_IAM_TOKEN>"
FOLDER_ID = "b1gsdg7104cqudlmbc99"

headers = {
    'Authorization': f'Bearer {IAM_TOKEN}',
    'Content-Type': 'application/json'
}

def list_available_metrics():
    """Получает список всех доступных метрик"""
    url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/metrics/list"
    params = {"folderId": FOLDER_ID}
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            metrics = response.json()
            print(f"Total metrics found: {len(metrics.get('metrics', []))}")
            
            # Ищем наши метрики
            print("\nSearching for cloud_notes metrics...")
            for metric in metrics.get('metrics', []):
                name = metric.get('name', '')
                labels = metric.get('labels', {})
                
                if 'cloud_notes' in name or 'cloud' in name or 'notes' in name:
                    print(f"Found: {name}")
                    print(f"  Labels: {labels}")
                    print(f"  Type: {metric.get('type', 'N/A')}")
                    print("-" * 50)
                    
        else:
            print(f"Response: {response.text[:500]}")
            
    except Exception as e:
        print(f"Exception: {e}")

def search_metrics():
    """Ищет метрики по ключевым словам"""
    url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/data/read"
    
    # Пробуем разные варианты поиска
    search_terms = [
        "cloud_notes",
        "cloud",
        "notes",
        "requests",
        "response",
        "errors"
    ]
    
    for term in search_terms:
        print(f"\nSearching for '{term}'...")
        
        payload = {
            "folderId": FOLDER_ID,
            "selector": {
                "metric": term
            },
            "fromTime": "2025-12-21T18:00:00Z",
            "toTime": "2025-12-21T20:00:00Z"
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if 'timeSeries' in data and data['timeSeries']:
                    print(f"✅ Found {len(data['timeSeries'])} time series for '{term}'")
                    for ts in data['timeSeries']:
                        name = ts.get('metric', {}).get('name', 'N/A')
                        print(f"  - {name}")
                else:
                    print(f"❌ No time series found for '{term}'")
            else:
                print(f"❌ API error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Exception for '{term}': {e}")

if __name__ == "__main__":
    print("=== Checking Yandex Cloud Monitoring Metrics ===")
    print(f"Folder ID: {FOLDER_ID}")
    print("-" * 60)
    
    # 1. Список всех метрик
    list_available_metrics()
    
    # 2. Поиск метрик
    search_metrics()