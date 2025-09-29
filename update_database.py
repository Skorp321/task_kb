#!/usr/bin/env python3
"""
Скрипт для обновления базы данных с новой таблицей логирования сессий
"""

import os
import psycopg2
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация подключения к PostgreSQL
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "streamlit_sessions"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}

def update_database():
    """Обновление базы данных с новой таблицей логирования"""
    try:
        # Подключение к базе данных
        connection = psycopg2.connect(**DB_CONFIG)
        connection.autocommit = True
        
        with connection.cursor() as cursor:
            logger.info("Создание таблицы session_logs...")
            
            # Создание таблицы для логирования событий сессий
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS session_logs (
                    id SERIAL PRIMARY KEY,
                    session_id VARCHAR(255) NOT NULL,
                    username VARCHAR(255) NOT NULL,
                    event_type VARCHAR(50) NOT NULL,
                    event_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ip_address INET,
                    user_agent TEXT,
                    details TEXT,
                    session_duration INTEGER
                )
            """)
            
            logger.info("Создание индексов...")
            
            # Создание индексов
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_logs_session_id 
                ON session_logs(session_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_logs_event_type 
                ON session_logs(event_type)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_logs_timestamp 
                ON session_logs(event_timestamp)
            """)
            
            logger.info("Создание функции логирования...")
            
            # Создание функции для логирования событий сессий
            cursor.execute("""
                CREATE OR REPLACE FUNCTION log_session_event(
                    p_session_id VARCHAR(255),
                    p_username VARCHAR(255),
                    p_event_type VARCHAR(50),
                    p_ip_address INET DEFAULT NULL,
                    p_user_agent TEXT DEFAULT NULL,
                    p_details TEXT DEFAULT NULL,
                    p_session_duration INTEGER DEFAULT NULL
                )
                RETURNS VOID AS $$
                BEGIN
                    INSERT INTO session_logs (
                        session_id, username, event_type, ip_address, 
                        user_agent, details, session_duration
                    ) VALUES (
                        p_session_id, p_username, p_event_type, p_ip_address,
                        p_user_agent, p_details, p_session_duration
                    );
                END;
                $$ LANGUAGE plpgsql
            """)
            
            logger.info("Проверка существующих записей...")
            
            # Проверяем, есть ли уже записи в таблице
            cursor.execute("SELECT COUNT(*) FROM session_logs")
            count = cursor.fetchone()[0]
            logger.info(f"В таблице session_logs уже есть {count} записей")
            
            logger.info("✅ База данных успешно обновлена!")
            
    except Exception as e:
        logger.error(f"❌ Ошибка обновления базы данных: {e}")
        raise
    finally:
        if 'connection' in locals():
            connection.close()

if __name__ == "__main__":
    update_database()
