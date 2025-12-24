#!/usr/bin/env python3
"""
Скрипт для создания дашборда в Yandex Cloud Monitoring
"""

import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

def get_iam_token():
    """Получение IAM токена"""
    token = os.getenv('YC_IAM_TOKEN')
    if token:
        return token
    
    import subprocess
    result = subprocess.run(['yc', 'iam', 'create-token'], 
                          capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout.strip()
    
    return None

def create_cloud_notes_dashboard():
    """Создание дашборда Cloud Notes в Yandex Monitoring"""
    
    iam_token = get_iam_token()
    folder_id = os.getenv('YC_FOLDER_ID', 'b1gsdg7104cqudlmbc99')
    
    if not iam_token:
        print(" Не найден IAM токен. Установите YC_IAM_TOKEN в .env файле")
        print("   Или выполните: yc iam create-token")
        return
    
    headers = {
        "Authorization": f"Bearer {iam_token}",
        "Content-Type": "application/json"
    }
    
    dashboard_data = {
        "name": "cloud-notes-dashboard",
        "title": "Cloud Notes Monitoring",
        "description": "Мониторинг приложения Cloud Notes с Yandex Object Storage",
        "folderId": folder_id,
        "labels": {
            "project": "cloud-notes",
            "environment": "production",
            "service": "notes-api"
        },
        "widgets": [
            # Виджет 1: Время ответа API
            {
                "position": {
                    "x": 0,
                    "y": 0,
                    "w": 12,
                    "h": 6
                },
                "text": {
                    "text": "Время ответа API",
                    "size": "M"
                }
            },
            {
                "position": {
                    "x": 0,
                    "y": 6,
                    "w": 12,
                    "h": 8
                },
                "chart": {
                    "name": "response_time_chart",
                    "title": "Время ответа (мс)",
                    "seriesOverrides": [],
                    "queries": [
                        {
                            "downsampling": {
                                "mode": "MAX"
                            },
                            "queries": [
                                {
                                    "query": "custom.cloud_notes_response_time{service=\"cloud-notes-api\"}",
                                    "disabled": False
                                }
                            ]
                        }
                    ],
                    "visualizationSettings": {
                        "colorSchemeSettings": {
                            "automatic": True
                        },
                        "title": "",
                        "type": "LINE",
                        "yaxisSettings": {
                            "left": {
                                "type": "LINEAR",
                                "precision": 0
                            }
                        }
                    }
                }
            },
            
            # Виджет 2: Количество запросов
            {
                "position": {
                    "x": 12,
                    "y": 0,
                    "w": 12,
                    "h": 6
                },
                "text": {
                    "text": "Запросы к API",
                    "size": "M"
                }
            },
            {
                "position": {
                    "x": 12,
                    "y": 6,
                    "w": 12,
                    "h": 8
                },
                "chart": {
                    "name": "requests_chart",
                    "title": "Количество запросов",
                    "seriesOverrides": [],
                    "queries": [
                        {
                            "downsampling": {
                                "mode": "MAX"
                            },
                            "queries": [
                                {
                                    "query": "custom.cloud_notes_requests_total{service=\"cloud-notes-api\"}",
                                    "disabled": False
                                }
                            ]
                        }
                    ],
                    "visualizationSettings": {
                        "colorSchemeSettings": {
                            "automatic": True
                        },
                        "title": "",
                        "type": "LINE"
                    }
                }
            },
            
            # Виджет 3: Ошибки
            {
                "position": {
                    "x": 0,
                    "y": 14,
                    "w": 12,
                    "h": 6
                },
                "text": {
                    "text": "Ошибки API",
                    "size": "M"
                }
            },
            {
                "position": {
                    "x": 0,
                    "y": 20,
                    "w": 12,
                    "h": 8
                },
                "chart": {
                    "name": "errors_chart",
                    "title": "Количество ошибок",
                    "seriesOverrides": [],
                    "queries": [
                        {
                            "downsampling": {
                                "mode": "MAX"
                            },
                            "queries": [
                                {
                                    "query": "custom.cloud_notes_errors_total{service=\"cloud-notes-api\"}",
                                    "disabled": False
                                }
                            ]
                        }
                    ],
                    "visualizationSettings": {
                        "colorSchemeSettings": {
                            "automatic": True
                        },
                        "title": "",
                        "type": "LINE"
                    }
                }
            },
            
            # Виджет 4: Файлы в хранилище
            {
                "position": {
                    "x": 12,
                    "y": 14,
                    "w": 12,
                    "h": 6
                },
                "text": {
                    "text": "📎 Файлы в Object Storage",
                    "size": "M"
                }
            },
            {
                "position": {
                    "x": 12,
                    "y": 20,
                    "w": 12,
                    "h": 8
                },
                "chart": {
                    "name": "files_chart",
                    "title": "Загружено файлов",
                    "seriesOverrides": [],
                    "queries": [
                        {
                            "downsampling": {
                                "mode": "MAX"
                            },
                            "queries": [
                                {
                                    "query": "custom.cloud_notes_files_total{service=\"cloud-notes-api\"}",
                                    "disabled": False
                                }
                            ]
                        }
                    ],
                    "visualizationSettings": {
                        "colorSchemeSettings": {
                            "automatic": True
                        },
                        "title": "",
                        "type": "LINE"
                    }
                }
            }
        ]
    }
    
    # URL API Yandex Monitoring
    api_url = "https://monitoring.api.cloud.yandex.net/monitoring/v2/dashboards"
    
    try:
        print("🔄 Создание дашборда в Yandex Cloud Monitoring...")
        
        response = requests.post(
            api_url,
            headers=headers,
            json=dashboard_data,
            timeout=30
        )
        
        if response.status_code == 200:
            dashboard_info = response.json()
            print("Дашборд успешно создан!")
            print(f"   ID: {dashboard_info.get('id')}")
            print(f"   Название: {dashboard_info.get('title')}")
            print(f"   Ссылка: https://console.cloud.yandex.ru/folders/{folder_id}/monitoring/dashboards")
            return dashboard_info
        else:
            print(f"Ошибка создания дашборда: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return None
            
    except Exception as e:
        print(f" Ошибка: {e}")
        return None

if __name__ == "__main__":
    create_cloud_notes_dashboard()