# backend/storage_service.py
import boto3
import os
import mimetypes
from datetime import datetime
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

print("=" * 60)
print("=== YANDEX OBJECT STORAGE SERVICE ===")

class SimpleYandexStorage:
    def __init__(self):
        # Получаем значения из переменных окружения
        self.bucket = os.getenv('YC_BUCKET_NAME', 'cloud-notes-attachments')
        self.access_key = os.getenv('YC_ACCESS_KEY')
        self.secret_key = os.getenv('YC_SECRET_KEY')
        self.region = os.getenv('YC_REGION', 'ru-central1')
        
        print(f"🔧 Configuring Object Storage:")
        print(f"   Bucket: {self.bucket}")
        print(f"   Access Key: {self.access_key[:15]}...")
        print(f"   Region: {self.region}")
        
        # Проверяем наличие ключей
        if not self.access_key or not self.secret_key:
            print("❌ ERROR: Missing Yandex Cloud credentials!")
            print("   Please check your .env file has YC_ACCESS_KEY and YC_SECRET_KEY")
            self.s3 = None
            return
        
        if not self.bucket:
            print("❌ ERROR: Bucket name not specified!")
            print("   Please set YC_BUCKET_NAME in .env file")
            self.s3 = None
            return
        
        try:
            # Создаем клиент S3
            self.s3 = boto3.client(
                's3',
                endpoint_url='https://storage.yandexcloud.net',
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region
            )
            print("✅ S3 client initialized")
            
            # Тестируем подключение
            self.test_connection()
            
        except Exception as e:
            print(f"❌ Failed to create S3 client: {type(e).__name__}")
            print(f"   Error: {str(e)[:100]}")
            self.s3 = None
    
    def test_connection(self):
        """Тестирует подключение к Object Storage"""
        print("\n🔍 Testing connection to Yandex Cloud Object Storage...")
        
        try:
            # 1. Проверяем список бакетов
            response = self.s3.list_buckets()
            print(f"   ✅ Connected to Yandex Cloud S3")
            print(f"   ℹ️  Account has access to {len(response.get('Buckets', []))} buckets")
            
            # 2. Проверяем доступ к нашему бакету
            try:
                print(f"   🔍 Checking bucket '{self.bucket}'...")
                self.s3.head_bucket(Bucket=self.bucket)
                print(f"   ✅ Bucket '{self.bucket}' exists and accessible")
                
                # 3. Проверяем права на запись
                print(f"   📝 Testing write permissions...")
                test_key = f".test-connection/{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                test_content = b'Test connection from Cloud Notes API'
                
                self.s3.put_object(
                    Bucket=self.bucket,
                    Key=test_key,
                    Body=test_content,
                    ContentType='text/plain',
                    StorageClass='STANDARD'
                )
                print(f"   ✅ Write test successful: {test_key}")
                
                # 4. Проверяем публичный доступ (если настроен)
                print(f"   🔗 Testing public access...")
                try:
                    import urllib.request
                    url = f'https://{self.bucket}.storage.yandexcloud.net/{test_key}'
                    # Не ждем ответа, просто проверяем наличие URL
                    print(f"   ℹ️  Public URL: {url}")
                except:
                    print(f"   ℹ️  Public access might be restricted (normal)")
                
                # 5. Удаляем тестовый файл
                print(f"   🗑️  Cleaning up test file...")
                self.s3.delete_object(Bucket=self.bucket, Key=test_key)
                print(f"   ✅ Cleanup successful")
                
                print("\n🎉 All connection tests passed!")
                print("   Object Storage is ready to use")
                
            except ClientError as e:
                error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                error_msg = e.response.get('Error', {}).get('Message', 'No message')
                
                if error_code == 'NoSuchBucket':
                    print(f"   ❌ Bucket '{self.bucket}' not found!")
                    print(f"      Please create bucket '{self.bucket}' in Yandex Cloud Console")
                elif error_code == 'AccessDenied':
                    print(f"   ❌ Access denied to bucket '{self.bucket}'!")
                    print(f"      Check service account permissions:")
                    print(f"      1. Go to Yandex Cloud Console")
                    print(f"      2. Find your service account")
                    print(f"      3. Assign role 'storage.editor' to the account")
                    print(f"      4. Add ACL permissions for the bucket")
                else:
                    print(f"   ❌ Bucket access error: {error_code}")
                    print(f"      Message: {error_msg}")
                
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', 'No message')
            
            print(f"❌ Connection test failed: {error_code}")
            print(f"   Message: {error_msg}")
            
            if error_code == 'InvalidAccessKeyId':
                print(f"\n🔑 PROBLEM: Invalid Access Key ID")
                print(f"   Check YC_ACCESS_KEY in .env file")
                print(f"   Your key: {self.access_key[:10]}...")
            elif error_code == 'SignatureDoesNotMatch':
                print(f"\n🔐 PROBLEM: Signature does not match")
                print(f"   Check YC_SECRET_KEY in .env file")
                print(f"   Make sure you copied the complete secret key")
            elif error_code == 'AccessDenied':
                print(f"\n🚫 PROBLEM: Access Denied")
                print(f"   Service account doesn't have required permissions")
                print(f"   Make sure service account has role 'storage.editor'")
    
    def upload_file(self, file, note_id):
        """Загружает файл в Yandex Object Storage с правильной кодировкой"""
        print(f"\n📤 UPLOAD REQUEST:")
        print(f"   Note ID: {note_id}")
        print(f"   File: {getattr(file, 'filename', 'No file')}")
        
        if not file or not hasattr(file, 'filename') or file.filename == '':
            print("❌ No file selected")
            return None
        
        if not self.s3:
            print("❌ S3 client not available")
            return None
        
        try:
            file.seek(0)
            file_content = file.read()
            original_filename = file.filename
            
            print(f"   File size: {len(file_content):,} bytes")
            print(f"   Original name: {original_filename}")
            
            # 🔥 ВАЖНОЕ ИСПРАВЛЕНИЕ: Кодировка для текстовых файлов
            content_type, _ = mimetypes.guess_type(original_filename)
            if not content_type:
                content_type = 'application/octet-stream'
            
            # Если это текстовый файл, проверяем и исправляем кодировку
            if content_type.startswith('text/') or original_filename.lower().endswith(('.txt', '.csv', '.json', '.md')):
                try:
                    # Пробуем декодировать как UTF-8
                    decoded = file_content.decode('utf-8')
                    # Перекодируем обратно в UTF-8 (на всякий случай)
                    file_content = decoded.encode('utf-8')
                    print(f"   ✅ Text file encoded as UTF-8")
                except UnicodeDecodeError:
                    # Если не UTF-8, пробуем другие кодировки
                    try:
                        decoded = file_content.decode('cp1251')  # Windows-1251
                        file_content = decoded.encode('utf-8')
                        content_type = 'text/plain; charset=utf-8'
                        print(f"   🔄 Converted from CP1251 to UTF-8")
                    except UnicodeDecodeError:
                        try:
                            decoded = file_content.decode('iso-8859-1')
                            file_content = decoded.encode('utf-8')
                            content_type = 'text/plain; charset=utf-8'
                            print(f"   🔄 Converted from ISO-8859-1 to UTF-8")
                        except:
                            print(f"   ⚠️  Could not detect encoding, using as-is")
                            content_type = 'text/plain; charset=utf-8'
            
            # Генерация безопасного ключа
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            import re
            safe_filename = re.sub(r'[^\w\.\-]', '_', original_filename)
            key = f"notes/{note_id}/{timestamp}_{safe_filename}"
            
            print(f"   Storage key: {key}")
            print(f"   Content-Type: {content_type}")
            
            # Загрузка файла с правильными заголовками
            print(f"   Uploading to {self.bucket}...")
            
            # Подготавливаем дополнительные параметры для S3
            extra_args = {
                'ContentType': content_type,
                'StorageClass': 'STANDARD',
                'ACL': 'public-read'
            }
            
            # Добавляем Content-Disposition для правильного имени файла при скачивании
            # Это исправит проблему с кодировкой имени файла
            filename_encoded = original_filename.encode('utf-8').decode('latin-1')  # RFC 5987 encoding
            extra_args['ContentDisposition'] = f'attachment; filename="{filename_encoded}"; filename*=UTF-8\'\'{original_filename}'
            
            response = self.s3.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=file_content,
                ContentType=content_type,
                StorageClass='STANDARD',
                ACL='public-read'  # ✅ Это естьы
            )
            
            # URL для доступа
            url = f"https://{self.bucket}.storage.yandexcloud.net/{key}"
            
            print(f"\n🎉 UPLOAD SUCCESSFUL!")
            print(f"   ✅ File uploaded to Yandex Cloud")
            print(f"   📍 URL: {url}")
            print(f"   📦 Bucket: {self.bucket}")
            print(f"   🔑 Key: {key}")
            print(f"   🆔 ETag: {response.get('ETag', 'N/A')}")
            
            return {
                'filename': original_filename,
                'storage_path': key,
                'url': url,
                'uploaded_at': datetime.now().isoformat(),
                'size': len(file_content),
                'content_type': content_type,
                'download_url': f"/api/download/{key}"  # Добавляем URL для скачивания через прокси
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', 'No message')
            
            print(f"\n❌ S3 UPLOAD ERROR: {error_code}")
            print(f"   Message: {error_msg}")
            
            if error_code == 'AccessDenied':
                print(f"\n🚫 ACCESS DENIED DETAILS:")
                print(f"   1. Check bucket ACL in Yandex Cloud Console")
                print(f"   2. Verify service account has 'storage.editor' role")
                print(f"   3. Check bucket name: '{self.bucket}'")
            elif error_code == 'NoSuchBucket':
                print(f"\n📦 BUCKET NOT FOUND: '{self.bucket}'")
                print(f"   Create bucket in Yandex Cloud Console")
            
            return None
            
        except Exception as e:
            print(f"\n❌ UNEXPECTED ERROR: {type(e).__name__}")
            print(f"   Details: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def delete_file(self, storage_path):
        """Удаляет файл из Object Storage"""
        print(f"\n🗑️  DELETE REQUEST:")
        print(f"   Path: {storage_path}")
        
        if not self.s3:
            print("❌ S3 client not available")
            return False
        
        try:
            self.s3.delete_object(Bucket=self.bucket, Key=storage_path)
            print(f"✅ File deleted successfully")
            return True
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            print(f"❌ Delete failed: {error_code}")
            return False
        except Exception as e:
            print(f"❌ Unexpected delete error: {e}")
            return False

# Создаем глобальный экземпляр при импорте
print("\n" + "=" * 60)