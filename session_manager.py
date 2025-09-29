"""
Модуль для управления сессиями пользователей в PostgreSQL
Обеспечивает ограничение одной активной сессии на пользователя
"""

import psycopg2
import psycopg2.extras
import uuid
import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
import streamlit as st

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SessionManager:
    """Класс для управления сессиями пользователей"""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Инициализация менеджера сессий
        
        Args:
            db_config: Конфигурация подключения к PostgreSQL
        """
        self.db_config = db_config
        self.connection = None
        # Автоматически подключаемся при инициализации
        self.connect()
    
    @st.cache_data(ttl=300)  # Кэш на 5 минут
    def get_active_sessions_cache(_self):
        """Получение активных сессий из кэша"""
        try:
            if not _self.connection:
                _self.connect()
            
            with _self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute("""
                    SELECT username, session_id, created_at, last_activity, ip_address, user_agent
                    FROM user_sessions 
                    WHERE is_active = TRUE
                """)
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Ошибка получения активных сессий из кэша: {e}")
            return []
        
    def connect(self):
        """Установка соединения с базой данных"""
        try:
            self.connection = psycopg2.connect(**self.db_config)
            self.connection.autocommit = True
            logger.info("Подключение к PostgreSQL установлено")
        except Exception as e:
            logger.error(f"Ошибка подключения к PostgreSQL: {e}")
            raise
    
    def disconnect(self):
        """Закрытие соединения с базой данных"""
        if self.connection:
            self.connection.close()
            logger.info("Соединение с PostgreSQL закрыто")
    
    def generate_session_id(self, username: str, ip_address: str = None) -> str:
        """
        Генерация уникального ID сессии
        
        Args:
            username: Имя пользователя
            ip_address: IP адрес пользователя
            
        Returns:
            Уникальный ID сессии
        """
        timestamp = str(int(time.time()))
        random_uuid = str(uuid.uuid4())
        session_data = f"{username}:{timestamp}:{random_uuid}:{ip_address or ''}"
        return hashlib.sha256(session_data.encode()).hexdigest()
    
    def create_session(self, username: str, ip_address: str = None, user_agent: str = None) -> str:
        """
        Создание новой сессии для пользователя
        Если у пользователя уже есть активная сессия, она будет деактивирована
        
        Args:
            username: Имя пользователя
            ip_address: IP адрес пользователя
            user_agent: User-Agent браузера
            
        Returns:
            ID новой сессии
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                # Деактивируем все существующие сессии пользователя
                cursor.execute(
                    "UPDATE user_sessions SET is_active = FALSE WHERE username = %s AND is_active = TRUE",
                    (username,)
                )
                
                # Создаем новую сессию
                session_id = self.generate_session_id(username, ip_address)
                cursor.execute(
                    """
                    INSERT INTO user_sessions (username, session_id, ip_address, user_agent, is_active)
                    VALUES (%s, %s, %s, %s, TRUE)
                    """,
                    (username, session_id, ip_address, user_agent)
                )
                
                # Очищаем кэш активных сессий
                self.get_active_sessions_cache.clear()
                
                # Логируем событие входа
                self.log_session_event(
                    session_id=session_id,
                    username=username,
                    event_type='login',
                    ip_address=ip_address,
                    user_agent=user_agent,
                    details=f"Создана новая сессия для пользователя {username}"
                )
                
                logger.info(f"Создана новая сессия для пользователя {username}")
                return session_id
                
        except Exception as e:
            logger.error(f"Ошибка создания сессии для {username}: {e}")
            raise
    
    def validate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Проверка валидности сессии
        
        Args:
            session_id: ID сессии для проверки
            
        Returns:
            Словарь с информацией о сессии или None если сессия недействительна
        """
        # Сначала проверяем кэш
        active_sessions = self.get_active_sessions_cache()
        for session in active_sessions:
            if session['session_id'] == session_id:
                # Обновляем время последней активности в БД
                try:
                    if not self.connection:
                        self.connect()
                    
                    with self.connection.cursor() as cursor:
                        cursor.execute(
                            "UPDATE user_sessions SET last_activity = CURRENT_TIMESTAMP WHERE session_id = %s",
                            (session_id,)
                        )
                except Exception as e:
                    logger.error(f"Ошибка обновления времени активности для сессии {session_id}: {e}")
                
                return session
        
        # Если не найдено в кэше, проверяем БД напрямую
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT username, session_id, created_at, last_activity, ip_address, user_agent
                    FROM user_sessions 
                    WHERE session_id = %s AND is_active = TRUE
                    """,
                    (session_id,)
                )
                
                session = cursor.fetchone()
                if session:
                    # Обновляем время последней активности
                    cursor.execute(
                        "UPDATE user_sessions SET last_activity = CURRENT_TIMESTAMP WHERE session_id = %s",
                        (session_id,)
                    )
                    return dict(session)
                return None
                
        except Exception as e:
            logger.error(f"Ошибка проверки сессии {session_id}: {e}")
            return None
    
    def deactivate_session(self, session_id: str) -> bool:
        """
        Деактивация сессии
        
        Args:
            session_id: ID сессии для деактивации
            
        Returns:
            True если сессия была деактивирована, False если не найдена
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE user_sessions SET is_active = FALSE WHERE session_id = %s",
                    (session_id,)
                )
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Ошибка деактивации сессии {session_id}: {e}")
            return False
    
    def deactivate_user_sessions(self, username: str) -> int:
        """
        Деактивация всех сессий пользователя
        
        Args:
            username: Имя пользователя
            
        Returns:
            Количество деактивированных сессий
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE user_sessions SET is_active = FALSE WHERE username = %s AND is_active = TRUE",
                    (username,)
                )
                return cursor.rowcount
                
        except Exception as e:
            logger.error(f"Ошибка деактивации сессий пользователя {username}: {e}")
            return 0
    
    def cleanup_old_sessions(self) -> int:
        """
        Очистка старых неактивных сессий
        
        Returns:
            Количество удаленных сессий
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT cleanup_inactive_sessions()")
                result = cursor.fetchone()
                deleted_count = result[0] if result else 0
                logger.info(f"Удалено {deleted_count} старых сессий")
                return deleted_count
                
        except Exception as e:
            logger.error(f"Ошибка очистки старых сессий: {e}")
            return 0
    
    def get_user_active_sessions(self, username: str) -> list:
        """
        Получение списка активных сессий пользователя
        
        Args:
            username: Имя пользователя
            
        Returns:
            Список активных сессий
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT session_id, created_at, last_activity, ip_address, user_agent
                    FROM user_sessions 
                    WHERE username = %s AND is_active = TRUE
                    ORDER BY last_activity DESC
                    """,
                    (username,)
                )
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Ошибка получения активных сессий для {username}: {e}")
            return []
    
    def is_user_session_limit_exceeded(self, username: str) -> bool:
        """
        Проверка превышения лимита сессий для пользователя
        
        Args:
            username: Имя пользователя
            
        Returns:
            True если лимит превышен (больше 1 активной сессии)
        """
        active_sessions = self.get_user_active_sessions(username)
        return len(active_sessions) > 1
    
    def log_session_event(self, session_id: str, username: str, event_type: str, 
                         ip_address: str = None, user_agent: str = None, 
                         details: str = None, session_duration: int = None) -> bool:
        """
        Логирование события сессии
        
        Args:
            session_id: ID сессии
            username: Имя пользователя
            event_type: Тип события ('login', 'logout', 'timeout', 'concurrent_session', 'manual_logout')
            ip_address: IP адрес пользователя
            user_agent: User-Agent браузера
            details: Дополнительная информация
            session_duration: Длительность сессии в секундах
            
        Returns:
            True при успешном логировании
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "SELECT log_session_event(%s, %s, %s, %s, %s, %s, %s)",
                    (session_id, username, event_type, ip_address, user_agent, details, session_duration)
                )
                logger.info(f"Записано событие сессии: {event_type} для пользователя {username}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка логирования события сессии {session_id}: {e}")
            return False
    
    def get_session_duration(self, session_id: str) -> Optional[int]:
        """
        Получение длительности сессии в секундах
        
        Args:
            session_id: ID сессии
            
        Returns:
            Длительность сессии в секундах или None
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at))::INTEGER as duration
                    FROM user_sessions 
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                result = cursor.fetchone()
                return result[0] if result else None
                
        except Exception as e:
            logger.error(f"Ошибка получения длительности сессии {session_id}: {e}")
            return None
    
    def deactivate_session_with_logging(self, session_id: str, event_type: str = 'logout', 
                                      details: str = None) -> bool:
        """
        Деактивация сессии с логированием события
        
        Args:
            session_id: ID сессии для деактивации
            event_type: Тип события ('logout', 'timeout', 'concurrent_session', 'manual_logout')
            details: Дополнительная информация
            
        Returns:
            True если сессия была деактивирована, False если не найдена
        """
        if not self.connection:
            self.connect()
        
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                # Получаем информацию о сессии перед деактивацией
                cursor.execute(
                    """
                    SELECT username, ip_address, user_agent, created_at
                    FROM user_sessions 
                    WHERE session_id = %s AND is_active = TRUE
                    """,
                    (session_id,)
                )
                session_info = cursor.fetchone()
                
                if not session_info:
                    logger.warning(f"Сессия {session_id} не найдена или уже неактивна")
                    return False
                
                # Вычисляем длительность сессии
                session_duration = self.get_session_duration(session_id)
                
                # Деактивируем сессию
                cursor.execute(
                    "UPDATE user_sessions SET is_active = FALSE WHERE session_id = %s",
                    (session_id,)
                )
                
                if cursor.rowcount > 0:
                    # Логируем событие завершения сессии
                    self.log_session_event(
                        session_id=session_id,
                        username=session_info['username'],
                        event_type=event_type,
                        ip_address=session_info['ip_address'],
                        user_agent=session_info['user_agent'],
                        details=details,
                        session_duration=session_duration
                    )
                    
                    # Очищаем кэш активных сессий
                    self.get_active_sessions_cache.clear()
                    
                    logger.info(f"Сессия {session_id} деактивирована с событием {event_type}")
                    return True
                
                return False
                
        except Exception as e:
            logger.error(f"Ошибка деактивации сессии {session_id} с логированием: {e}")
            return False