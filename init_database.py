"""
Скрипт для инициализации базы данных PostgreSQL
Создает необходимые таблицы и функции для управления сессиями
"""

import psycopg2
import os
import sys
from dotenv import load_dotenv

def load_config():
    """Загрузка конфигурации из файла .env"""
    load_dotenv('config.env')
    
    return {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'database': os.getenv('DB_NAME', 'streamlit_sessions'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'password')
    }

def create_database(db_config):
    """Создание базы данных если она не существует"""
    # Подключение к PostgreSQL без указания базы данных
    admin_config = db_config.copy()
    admin_config['database'] = 'postgres'
    
    try:
        conn = psycopg2.connect(**admin_config)
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Проверка существования базы данных
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_config['database'],)
        )
        
        if not cursor.fetchone():
            # Создание базы данных
            cursor.execute(f"CREATE DATABASE {db_config['database']}")
            print(f"✅ База данных '{db_config['database']}' создана")
        else:
            print(f"ℹ️ База данных '{db_config['database']}' уже существует")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Ошибка создания базы данных: {e}")
        sys.exit(1)

def execute_sql_file(db_config, sql_file):
    """Выполнение SQL файла"""
    try:
        conn = psycopg2.connect(**db_config)
        conn.autocommit = True
        cursor = conn.cursor()
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Разделение SQL на отдельные команды
        sql_commands = [cmd.strip() for cmd in sql_content.split(';') if cmd.strip()]
        
        for command in sql_commands:
            if command:
                cursor.execute(command)
        
        print(f"✅ SQL файл '{sql_file}' выполнен успешно")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Ошибка выполнения SQL файла '{sql_file}': {e}")
        sys.exit(1)

def test_connection(db_config):
    """Тестирование подключения к базе данных"""
    try:
        conn = psycopg2.connect(**db_config)
        cursor = conn.cursor()
        
        # Проверка таблицы user_sessions
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = 'user_sessions'
        """)
        
        table_exists = cursor.fetchone()[0] > 0
        
        if table_exists:
            print("✅ Таблица 'user_sessions' существует")
            
            # Проверка функций
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.routines 
                WHERE routine_name = 'cleanup_inactive_sessions'
            """)
            
            function_exists = cursor.fetchone()[0] > 0
            
            if function_exists:
                print("✅ Функция 'cleanup_inactive_sessions' существует")
            else:
                print("⚠️ Функция 'cleanup_inactive_sessions' не найдена")
        else:
            print("❌ Таблица 'user_sessions' не найдена")
        
        cursor.close()
        conn.close()
        
        return table_exists
        
    except Exception as e:
        print(f"❌ Ошибка тестирования подключения: {e}")
        return False

def main():
    """Главная функция инициализации"""
    print("🚀 Инициализация базы данных для Streamlit приложения")
    print("=" * 60)
    
    # Загрузка конфигурации
    db_config = load_config()
    print(f"📋 Конфигурация базы данных:")
    print(f"   Хост: {db_config['host']}")
    print(f"   Порт: {db_config['port']}")
    print(f"   База данных: {db_config['database']}")
    print(f"   Пользователь: {db_config['user']}")
    print()
    
    # Создание базы данных
    print("1️⃣ Создание базы данных...")
    create_database(db_config)
    
    # Выполнение SQL схемы
    print("\n2️⃣ Создание таблиц и функций...")
    if os.path.exists('database_schema.sql'):
        execute_sql_file(db_config, 'database_schema.sql')
    else:
        print("❌ Файл 'database_schema.sql' не найден")
        sys.exit(1)
    
    # Тестирование подключения
    print("\n3️⃣ Тестирование подключения...")
    if test_connection(db_config):
        print("\n✅ Инициализация базы данных завершена успешно!")
        print("\n📝 Следующие шаги:")
        print("   1. Настройте LDAP конфигурацию в config.env")
        print("   2. Запустите приложение: streamlit run app.py")
    else:
        print("\n❌ Инициализация завершилась с ошибками")
        sys.exit(1)

if __name__ == "__main__":
    main()

