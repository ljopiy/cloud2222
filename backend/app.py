from flask import Flask, jsonify, request
from flask_cors import CORS
import logging
from datetime import datetime
import os
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
import time

# Импорт storage_service
try:
    from storage_service import SimpleYandexStorage
    storage_service = SimpleYandexStorage()
    print("Storage service imported successfully")
except ImportError as e:
    print(f"Error importing SimpleYandexStorage: {e}")
    class DummyStorage:
        def upload_file(self, file, note_id):
            print(" DummyStorage: upload_file called")
            return {
                'filename': file.filename if file else 'unknown',
                'storage_path': f'/tmp/{file.filename}' if file else '/tmp/unknown',
                'url': f'/uploads/{file.filename}' if file else '/uploads/unknown',
                'uploaded_at': datetime.now().isoformat()
            }
        def delete_file(self, path):
            print("  DummyStorage: delete_file called (no actual deletion)")
            return True
    storage_service = DummyStorage()

# Импорт Yandex Monitoring
try:
    from yandex_monitoring import yandex_monitoring
    print("Yandex Monitoring imported successfully")
except ImportError as e:
    print(f"Error importing yandex_monitoring: {e}")
    class DummyYandexMonitoring:
        def __init__(self):
            self.iam_token = None
            self.folder_id = None
        
        def send_simple_metrics(self):
            print("  DummyYandexMonitoring: send_simple_metrics called")
            return False
        
        def get_dashboard_data(self):
            return {
                "kpi": [
                    {"title": "Всего заметок", "value": 12, "change": "+12%", "icon": "📝", "color": "#667eea"},
                    {"title": "Файлов в хранилище", "value": 8, "change": "+8%", "icon": "📎", "color": "#764ba2"},
                    {"title": "Среднее время API", "value": "8мс", "change": "-5%", "icon": "⚡", "color": "#51cf66"},
                    {"title": "Активность за 24ч", "value": 5, "change": "+3%", "icon": "👥", "color": "#f59f00"}
                ],
                "chart": {
                    "labels": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
                    "datasets": [{
                        "label": "Активность",
                        "data": [12, 19, 3, 5, 2, 3, 7],
                        "borderColor": "#667eea",
                        "backgroundColor": "rgba(102, 126, 234, 0.1)"
                    }]
                }
            }
    
    yandex_monitoring = DummyYandexMonitoring()

# Импорт планировщика метрик
try:
    from metrics_scheduler import metrics_thread
    print(" Metrics scheduler imported")
except ImportError as e:
    print(f" Metrics scheduler not available: {e}")

app = Flask(__name__)
# CORS настройка
CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost", "http://localhost:80", "http://localhost:5000", 
                    "http://127.0.0.1", "http://127.0.0.1:80", "http://backend:5000"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True,
        "expose_headers": ["Content-Disposition"]
    }
})

load_dotenv()
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'database': os.getenv('DB_NAME', 'notes_db'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'ssl_disabled': True
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ========== БАЗА ДАННЫХ ==========

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        logger.info(f"Database connected to {DB_CONFIG['host']}:{DB_CONFIG['port']}")
        return conn
    except mysql.connector.Error as e:
        logger.error(f" Database connection error: {e}")
        return None

def init_database():
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            cursor.execute('''CREATE TABLE IF NOT EXISTS notes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                is_deleted BOOLEAN DEFAULT FALSE
            )''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS attachments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                note_id INT NOT NULL,
                original_filename VARCHAR(255) NOT NULL,
                storage_path VARCHAR(500) NOT NULL,
                file_url VARCHAR(500) NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
                INDEX idx_note_id (note_id)
            )''')
            connection.commit()
            cursor.close()
            connection.close()
            logger.info(" Database tables initialized")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
    else:
        logger.warning("Skipping database initialization - connection failed")

init_database()

# ========== MIDDLEWARE ==========

@app.before_request
def before_request():
    request.start_time = time.time()

@app.after_request
def after_request(response):
    return response

# ========== ПРОСТЫЕ МОНИТОРИНГ ЭНДПОИНТЫ ==========

@app.route('/api/monitoring/simple-dashboard', methods=['GET'])
def get_simple_dashboard():
    """Простой дашборд с фиктивными данными"""
    try:
        # Пытаемся отправить метрики
        yandex_monitoring.send_simple_metrics()
        
        # Возвращаем данные для дашборда
        return jsonify({
            "success": True,
            "connected_to_yc": yandex_monitoring.iam_token is not None,
            "data": yandex_monitoring.get_dashboard_data(),
            "timestamp": datetime.now().isoformat(),
            "message": "Дашборд Cloud Notes"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "connected_to_yc": False,
            "data": {
                "kpi": [
                    {"title": "Всего заметок", "value": "?", "change": "?", "icon": "📝", "color": "#667eea"},
                    {"title": "Файлов", "value": "?", "change": "?", "icon": "📎", "color": "#764ba2"},
                    {"title": "Время API", "value": "?", "change": "?", "icon": "⚡", "color": "#51cf66"},
                    {"title": "Активность", "value": "?", "change": "?", "icon": "👥", "color": "#f59f00"}
                ],
                "chart": {
                    "labels": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
                    "datasets": [{"label": "Данные", "data": [1,2,3,4,5,6,7], "borderColor": "#ccc"}]
                }
            }
        })

@app.route('/api/monitoring/real-metrics', methods=['GET'])
def get_real_metrics():
    """Получает реальные метрики из Yandex Cloud"""
    try:
        if not yandex_monitoring.iam_token:
            return jsonify({
                "success": False,
                "error": "Not connected to Yandex Cloud",
                "metrics": yandex_monitoring.get_dashboard_data()
            })
        
        # Получаем данные из YC
        dashboard_data = yandex_monitoring.get_dashboard_data()
        
        # Также получаем данные из БД для сравнения
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM notes WHERE is_deleted = FALSE")
            real_notes = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM attachments")
            real_files = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
        else:
            real_notes = 0
            real_files = 0
        
        return jsonify({
            "success": True,
            "connected_to_yc": True,
            "data": dashboard_data,
            "real_time_data": {
                "notes": real_notes,
                "files": real_files,
                "timestamp": datetime.now().isoformat()
            },
            "message": "Real metrics from Yandex Cloud"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "data": yandex_monitoring.get_dashboard_data()
        })

@app.route('/api/monitoring/send-metrics', methods=['POST'])
def send_metrics_to_yc():
    """Отправляет метрики в Yandex Cloud"""
    try:
        success = yandex_monitoring.send_simple_metrics()
        
        return jsonify({
            "success": success,
            "message": "Метрики отправлены в Yandex Cloud" if success else "Ошибка отправки",
            "has_token": yandex_monitoring.iam_token is not None
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/monitoring/test-connection', methods=['GET'])
def test_yc_connection():
    """Тестирует подключение к Yandex Cloud"""
    return jsonify({
        "connected": yandex_monitoring.iam_token is not None,
        "folder_id": yandex_monitoring.folder_id,
        "timestamp": datetime.now().isoformat()
    })

# ========== ОСНОВНЫЕ ЭНДПОИНТЫ ==========

@app.route('/')
def index():
    db_status = "connected" if get_db_connection() else "disconnected"
    
    return jsonify({
        "message": " Cloud Notes API работает с Docker MySQL и Yandex Cloud!",
        "version": "3.0",
        "status": "operational",
        "monitoring": "Yandex Cloud integrated",
        "storage": "MySQL in Docker + Yandex Object Storage",
        "database_status": db_status,
        "database_host": DB_CONFIG['host'],
        "database_port": DB_CONFIG['port'],
        "monitoring_endpoints": {
            "GET /api/monitoring/simple-dashboard": "Простой дашборд",
            "GET /api/monitoring/real-metrics": "Реальные метрики из YC",
            "POST /api/monitoring/send-metrics": "Отправить метрики в YC",
            "GET /api/monitoring/test-connection": "Проверить подключение YC"
        }
    })

@app.route('/health', methods=['GET'])
def health():
    try:
        conn = get_db_connection()
        db_status = "connected" if conn else "disconnected"
        
        if conn:
            conn.close()
        
        return jsonify({
            "status": "healthy",
            "service": "cloud-notes-api",
            "version": "3.0",
            "timestamp": datetime.now().isoformat(),
            "database": db_status,
            "yandex_cloud": yandex_monitoring.iam_token is not None
        }), 200
    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/api/ping', methods=['GET'])
def ping():
    return jsonify({
        "message": "pong",
        "timestamp": datetime.now().isoformat(),
        "status": "ok"
    })

# ========== CRUD ДЛЯ ЗАМЕТОК ==========

@app.route('/api/notes', methods=['POST'])
def create_note():
    try:
        data = request.json
        
        if not data:
            return jsonify({"error": "Request body is required"}), 400
            
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        
        if not title:
            return jsonify({"error": "Title is required and cannot be empty"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute('INSERT INTO notes (title, content) VALUES (%s, %s)', (title, content))
        note_id = cursor.lastrowid
        conn.commit()
        
        cursor.execute('SELECT * FROM notes WHERE id = %s', (note_id,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        logger.info(f"CREATE: Note #{note_id} created: '{title}'")
        
        # Отправляем метрики в Yandex Cloud
        try:
            yandex_monitoring.send_simple_metrics()
            logger.info(f"📊 Metrics sent after creating note #{note_id}")
        except Exception as metrics_error:
            logger.error(f" Failed to send metrics: {metrics_error}")
        
        return jsonify({
            "id": result[0],
            "title": result[1],
            "content": result[2] or "",
            "created_at": result[3].isoformat() if result[3] else None,
            "updated_at": result[4].isoformat() if result[4] else None,
            "is_deleted": bool(result[5]),
            "message": "Заметка успешно создана"
        }), 201
        
    except Exception as e:
        logger.error(f" CREATE error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes', methods=['GET'])
def get_all_notes():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('''
            SELECT id, title, content, created_at, updated_at 
            FROM notes 
            WHERE is_deleted = FALSE 
            ORDER BY created_at DESC
        ''')
        
        notes = cursor.fetchall()
        
        for note in notes:
            if note['created_at']:
                note['created_at'] = note['created_at'].isoformat()
            if note['updated_at']:
                note['updated_at'] = note['updated_at'].isoformat()
            note['is_deleted'] = False
        
        cursor.close()
        conn.close()
        
        logger.info(f" READ ALL: Retrieved {len(notes)} notes")
        
        return jsonify({
            "notes": notes,
            "count": len(notes),
            "message": f"Найдено {len(notes)} заметок"
        })
        
    except Exception as e:
        logger.error(f" READ ALL error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes/<int:note_id>', methods=['GET'])
def get_note(note_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('''
            SELECT id, title, content, created_at, updated_at, is_deleted 
            FROM notes 
            WHERE id = %s
        ''', (note_id,))
        
        note = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if not note:
            return jsonify({"error": f"Заметка с ID {note_id} не найдена"}), 404
        
        if note['is_deleted']:
            return jsonify({"error": f"Заметка с ID {note_id} была удалена"}), 404
        
        if note['created_at']:
            note['created_at'] = note['created_at'].isoformat()
        if note['updated_at']:
            note['updated_at'] = note['updated_at'].isoformat()
        
        del note['is_deleted']
        
        logger.info(f" READ ONE: Retrieved note #{note_id}")
        
        return jsonify(note)
        
    except Exception as e:
        logger.error(f" READ ONE error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes/<int:note_id>', methods=['PUT'])
def update_note(note_id):
    try:
        data = request.json
        
        if not data:
            return jsonify({"error": "Request body is required"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute('SELECT is_deleted FROM notes WHERE id = %s', (note_id,))
        result = cursor.fetchone()
        
        if not result:
            cursor.close()
            conn.close()
            return jsonify({"error": f"Заметка с ID {note_id} не найдена"}), 404
        
        if result[0]:
            cursor.close()
            conn.close()
            return jsonify({"error": f"Нельзя обновить удаленную заметку"}), 400
        
        updates = []
        values = []
        
        if 'title' in data:
            title = data['title'].strip()
            if title:
                updates.append("title = %s")
                values.append(title)
            elif title == "":
                cursor.close()
                conn.close()
                return jsonify({"error": "Title cannot be empty"}), 400
                
        if 'content' in data:
            updates.append("content = %s")
            values.append(data['content'].strip())
        
        if not updates:
            cursor.close()
            conn.close()
            return jsonify({"message": "No changes detected"})
        
        values.append(note_id)
        
        update_query = f"UPDATE notes SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(update_query, values)
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f" UPDATE: Note #{note_id} updated")
        
        # Отправляем метрики в Yandex Cloud
        try:
            yandex_monitoring.send_simple_metrics()
            logger.info(f" Metrics sent after updating note #{note_id}")
        except Exception as metrics_error:
            logger.error(f" Failed to send metrics: {metrics_error}")
        
        return jsonify({
            "id": note_id,
            "message": "Заметка успешно обновлена"
        })
        
    except Exception as e:
        logger.error(f" UPDATE error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute('UPDATE notes SET is_deleted = TRUE WHERE id = %s AND is_deleted = FALSE', (note_id,))
        rows_affected = cursor.rowcount
        conn.commit()
        
        cursor.close()
        conn.close()
        
        if rows_affected == 0:
            return jsonify({"error": "Заметка не найдена или уже удалена"}), 404
        
        logger.info(f" DELETE: Note #{note_id} soft-deleted")
        
        # Отправляем метрики в Yandex Cloud
        try:
            yandex_monitoring.send_simple_metrics()
            logger.info(f" Metrics sent after deleting note #{note_id}")
        except Exception as metrics_error:
            logger.error(f" Failed to send metrics: {metrics_error}")
        
        return jsonify({
            "id": note_id,
            "message": "Заметка успешно удалена"
        })
        
    except Exception as e:
        logger.error(f" DELETE error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes/<int:note_id>/restore', methods=['POST'])
def restore_note(note_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute('UPDATE notes SET is_deleted = FALSE WHERE id = %s AND is_deleted = TRUE', (note_id,))
        rows_affected = cursor.rowcount
        conn.commit()
        
        cursor.close()
        conn.close()
        
        if rows_affected == 0:
            return jsonify({"error": "Заметка не найдена или не была удалена"}), 404
        
        logger.info(f" RESTORE: Note #{note_id} restored")
        
        return jsonify({
            "id": note_id,
            "message": "Заметка успешно восстановлена"
        })
        
    except Exception as e:
        logger.error(f" RESTORE error: {e}")
        return jsonify({"error": "Internal server error"}), 500

# ========== OBJECT STORAGE ==========

@app.route('/api/notes/<int:note_id>/attach', methods=['POST'])
def upload_attachment(note_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM notes WHERE id = %s AND is_deleted = FALSE', (note_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"error": f"Note with ID {note_id} not found"}), 404
        
        if 'file' not in request.files:
            cursor.close()
            conn.close()
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            cursor.close()
            conn.close()
            return jsonify({"error": "No file selected"}), 400
        
        file_info = storage_service.upload_file(file, note_id)
        
        if not file_info:
            cursor.close()
            conn.close()
            return jsonify({"error": "Failed to upload file to storage"}), 500
        
        cursor.execute('''
            INSERT INTO attachments (note_id, original_filename, storage_path, file_url) 
            VALUES (%s, %s, %s, %s)
        ''', (note_id, file_info['filename'], file_info['storage_path'], file_info['url']))
        
        attachment_id = cursor.lastrowid
        conn.commit()
        
        cursor.execute('SELECT * FROM attachments WHERE id = %s', (attachment_id,))
        attachment = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        logger.info(f" ATTACHMENT: Uploaded file '{file_info['filename']}' to note #{note_id}")
        
        # Отправляем метрики в Yandex Cloud
        try:
            yandex_monitoring.send_simple_metrics()
            logger.info(f" Metrics sent after uploading attachment")
        except Exception as metrics_error:
            logger.error(f" Failed to send metrics: {metrics_error}")
        
        return jsonify({
            "id": attachment[0],
            "note_id": attachment[1],
            "filename": attachment[2],
            "storage_path": attachment[3],
            "url": attachment[4],
            "uploaded_at": attachment[5].isoformat() if attachment[5] else None,
            "message": "File uploaded successfully to Yandex Object Storage"
        }), 201
        
    except Exception as e:
        logger.error(f" ATTACHMENT upload error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/notes/<int:note_id>/attachments', methods=['GET'])
def get_attachments(note_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('''
            SELECT id, note_id, original_filename, storage_path, file_url, uploaded_at 
            FROM attachments 
            WHERE note_id = %s 
            ORDER BY uploaded_at DESC
        ''', (note_id,))
        
        attachments = cursor.fetchall()
        
        for att in attachments:
            if att['uploaded_at']:
                att['uploaded_at'] = att['uploaded_at'].isoformat()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "note_id": note_id,
            "attachments": attachments,
            "count": len(attachments)
        })
        
    except Exception as e:
        logger.error(f" GET ATTACHMENTS error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/attachments/<int:attachment_id>', methods=['DELETE'])
def delete_attachment(attachment_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('SELECT * FROM attachments WHERE id = %s', (attachment_id,))
        attachment = cursor.fetchone()
        
        if not attachment:
            cursor.close()
            conn.close()
            return jsonify({"error": f"Attachment with ID {attachment_id} not found"}), 404
        
        success = storage_service.delete_file(attachment['storage_path'])
        
        if not success:
            cursor.close()
            conn.close()
            return jsonify({"error": "Failed to delete file from storage"}), 500
        
        cursor.execute('DELETE FROM attachments WHERE id = %s', (attachment_id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        logger.info(f" ATTACHMENT: Deleted attachment #{attachment_id}")
        
        return jsonify({
            "id": attachment_id,
            "message": "Attachment deleted successfully from Yandex Object Storage"
        })
        
    except Exception as e:
        logger.error(f" DELETE ATTACHMENT error: {e}")
        return jsonify({"error": "Internal server error"}), 500

# ========== ДОПОЛНИТЕЛЬНЫЕ ЭНДПОИНТЫ ==========



@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM notes')
        total = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM notes WHERE is_deleted = FALSE')
        active = cursor.fetchone()[0]
        
        deleted = total - active
        
        cursor.execute('SELECT MIN(id), MAX(id) FROM notes')
        min_max = cursor.fetchone()
        
        cursor.execute('SELECT COUNT(*) FROM attachments')
        attachments_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "total_notes": total,
            "active_notes": active,
            "deleted_notes": deleted,
            "attachments_count": attachments_count,
            "storage_type": "MySQL + Yandex Object Storage",
            "database_host": DB_CONFIG['host'],
            "first_note_id": min_max[0],
            "last_note_id": min_max[1]
        })
        
    except Exception as e:
        logger.error(f" STATS error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/search', methods=['GET'])
def search_notes():
    try:
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({"error": "Search query is required"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"error": "Database connection failed"}), 500
            
        cursor = conn.cursor(dictionary=True)
        
        search_query = f"%{query}%"
        cursor.execute('''
            SELECT id, title, content, created_at, updated_at 
            FROM notes 
            WHERE is_deleted = FALSE 
            AND (title LIKE %s OR content LIKE %s)
            ORDER BY created_at DESC
        ''', (search_query, search_query))
        
        results = cursor.fetchall()
        
        for note in results:
            if note['created_at']:
                note['created_at'] = note['created_at'].isoformat()
            if note['updated_at']:
                note['updated_at'] = note['updated_at'].isoformat()
        
        cursor.close()
        conn.close()
        
        logger.info(f" SEARCH: Found {len(results)} notes for query '{query}'")
        
        return jsonify({
            "query": query,
            "results": results,
            "count": len(results)
        })
        
    except Exception as e:
        logger.error(f" SEARCH error: {e}")
        return jsonify({"error": "Internal server error"}), 500

# ========== CORS ==========

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    return response

# ========== ЗАПУСК ==========

if __name__ == '__main__':
    print("=" * 60)
    print(" Cloud Notes API с Docker MySQL и Yandex Cloud")
    print(f"База данных: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(" Мониторинг: Подключен к Yandex Cloud")
    print("Yandex Cloud: Object Storage + Monitoring")
    print(" Адрес: http://localhost:5000")
    print("=" * 60)
    print("\n Эндпоинты мониторинга:")
    print("  GET  /api/monitoring/simple-dashboard - Простой дашборд")
    print("  GET  /api/monitoring/real-metrics    - Реальные метрики из YC")
    print("  POST /api/monitoring/send-metrics    - Отправить метрики в YC")
    print("  GET  /api/monitoring/test-connection - Проверить подключение")
    print("\n" + "=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True)