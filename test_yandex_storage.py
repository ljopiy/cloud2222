#!/usr/bin/env python3
"""
Тестирование подключения к Yandex Object Storage
"""
import os
import sys
from dotenv import load_dotenv

# Загружаем .env
load_dotenv()

print("🧪 Testing Yandex Object Storage Configuration")
print("=" * 50)

# Проверяем переменные окружения
print("\nEnvironment variables check:")
print(f"   YC_BUCKET_NAME: {os.getenv('YC_BUCKET_NAME')}")
print(f"   YC_ACCESS_KEY: {os.getenv('YC_ACCESS_KEY')[:15]}...")
print(f"   YC_SECRET_KEY: {'*' * 20 if os.getenv('YC_SECRET_KEY') else 'NOT SET'}")

if not all([os.getenv('YC_ACCESS_KEY'), os.getenv('YC_SECRET_KEY'), os.getenv('YC_BUCKET_NAME')]):
    print("\nERROR: Missing required environment variables!")
    print("   Please check your .env file")
    sys.exit(1)

print("\n All required environment variables are set")

# Импортируем и тестируем
try:
    from storage_service import SimpleYandexStorage
    
    print("\nCreating storage service instance...")
    storage = SimpleYandexStorage()
    
    if storage.s3:
        print("\n Storage service is ready to use!")
        print("\nTo test file upload:")
        print("1. Open http://localhost:80 in browser")
        print("2. Create a note")
        print("3. Upload a file to the note")
        print("4. Check bucket in Yandex Cloud Console")
    else:
        print("\n Storage service initialization failed")
        print("   Check the error messages above")
        
except Exception as e:
    print(f"\n Error importing storage service: {e}")
    import traceback
    traceback.print_exc()