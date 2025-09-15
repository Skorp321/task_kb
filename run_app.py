"""
Скрипт для запуска Streamlit приложения
Включает проверку зависимостей и инициализацию
"""

import subprocess
import sys
import os
from pathlib import Path

def check_dependencies():
    """Проверка установленных зависимостей"""
    required_packages = [
        'streamlit',
        'psycopg2',
        'ldap',
        'python-dotenv'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Отсутствуют необходимые пакеты:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n📦 Установите их командой:")
        print("   pip install -r requirements.txt")
        return False
    
    print("✅ Все необходимые пакеты установлены")
    return True

def check_config():
    """Проверка конфигурационных файлов"""
    config_file = Path('config.env')
    schema_file = Path('database_schema.sql')
    
    if not config_file.exists():
        print("⚠️ Файл config.env не найден")
        print("   Скопируйте config.env.example в config.env и настройте параметры")
        return False
    
    if not schema_file.exists():
        print("❌ Файл database_schema.sql не найден")
        return False
    
    print("✅ Конфигурационные файлы найдены")
    return True

def check_database():
    """Проверка подключения к базе данных"""
    try:
        from session_manager import SessionManager
        from dotenv import load_dotenv
        
        load_dotenv('config.env')
        
        db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'streamlit_sessions'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'password')
        }
        
        session_manager = SessionManager(db_config)
        session_manager.connect()
        
        # Проверка таблицы
        with session_manager.connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM user_sessions")
            cursor.fetchone()
        
        session_manager.disconnect()
        print("✅ Подключение к базе данных успешно")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка подключения к базе данных: {e}")
        print("   Запустите init_database.py для инициализации базы данных")
        return False

def main():
    """Главная функция запуска"""
    print("🚀 Запуск Streamlit приложения с LDAP авторизацией")
    print("=" * 60)
    
    # Проверка зависимостей
    print("1️⃣ Проверка зависимостей...")
    if not check_dependencies():
        sys.exit(1)
    
    # Проверка конфигурации
    print("\n2️⃣ Проверка конфигурации...")
    if not check_config():
        sys.exit(1)
    
    # Проверка базы данных
    print("\n3️⃣ Проверка базы данных...")
    if not check_database():
        print("\n💡 Для инициализации базы данных запустите:")
        print("   python init_database.py")
        sys.exit(1)
    
    # Запуск приложения
    print("\n4️⃣ Запуск Streamlit приложения...")
    print("   Приложение будет доступно по адресу: http://localhost:8501")
    print("   Для остановки нажмите Ctrl+C")
    print()
    
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], check=True)
    except KeyboardInterrupt:
        print("\n👋 Приложение остановлено пользователем")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Ошибка запуска приложения: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

