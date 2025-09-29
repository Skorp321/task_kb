"""
Middleware для проверки активности сессии в Streamlit
Обеспечивает автоматическую проверку и управление сессиями
"""

import streamlit as st
import time
from typing import Optional, Callable, Any
import logging
from session_manager import SessionManager
from ldap_auth import LDAPAuth

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SessionMiddleware:
    """Middleware для управления сессиями в Streamlit"""
    
    def __init__(self, ldap_auth: LDAPAuth, session_timeout: int = 3600):
        """
        Инициализация middleware
        
        Args:
            ldap_auth: Объект LDAP авторизации
            session_timeout: Таймаут сессии в секундах (по умолчанию 1 час)
        """
        self.ldap_auth = ldap_auth
        self.session_timeout = session_timeout
        self.last_activity_key = 'last_activity'
        self.session_validated_key = 'session_validated'
    
    def check_session_validity(self) -> bool:
        """
        Проверка валидности текущей сессии
        
        Returns:
            True если сессия валидна, False если нет
        """
        # Проверяем наличие сессии в состоянии Streamlit
        if not st.session_state.get('authenticated', False):
            return False
        
        session_id = st.session_state.get('session_id')
        if not session_id:
            return False
        
        # Проверяем валидность сессии в базе данных
        session_info = self.ldap_auth.validate_session(session_id)
        if not session_info:
            logger.info(f"Сессия {session_id} не найдена или неактивна")
            self.clear_session()
            return False
        
        # Проверяем таймаут сессии
        current_time = time.time()
        last_activity = st.session_state.get(self.last_activity_key, current_time)
        
        if current_time - last_activity > self.session_timeout:
            logger.info(f"Сессия {session_id} истекла по таймауту")
            # Логируем завершение сессии по таймауту
            self.ldap_auth.session_manager.deactivate_session_with_logging(
                session_id=session_id,
                event_type='timeout',
                details=f"Сессия истекла по таймауту ({self.session_timeout} секунд)"
            )
            self.clear_session()
            return False
        
        # Обновляем время последней активности
        st.session_state[self.last_activity_key] = current_time
        st.session_state[self.session_validated_key] = True
        
        return True
    
    def clear_session(self, event_type: str = 'manual_logout', details: str = None):
        """
        Очистка сессии пользователя
        
        Args:
            event_type: Тип события ('manual_logout', 'timeout', 'concurrent_session')
            details: Дополнительная информация о событии
        """
        session_id = st.session_state.get('session_id')
        if session_id:
            # Логируем завершение сессии с указанным типом события
            self.ldap_auth.session_manager.deactivate_session_with_logging(
                session_id=session_id,
                event_type=event_type,
                details=details or f"Сессия завершена: {event_type}"
            )
        
        # Очистка состояния Streamlit
        st.session_state.authenticated = False
        st.session_state.session_id = None
        st.session_state.username = None
        st.session_state[self.last_activity_key] = None
        st.session_state[self.session_validated_key] = False
        st.session_state.need_session_validation = False
        
        # Очистка завершена
    
    def require_auth(self, func: Callable) -> Callable:
        """
        Декоратор для функций, требующих авторизации
        
        Args:
            func: Функция для обертывания
            
        Returns:
            Обернутая функция
        """
        def wrapper(*args, **kwargs):
            if not self.check_session_validity():
                st.error("❌ Ваша сессия истекла или недействительна. Пожалуйста, войдите в систему заново.")
                st.stop()
            return func(*args, **kwargs)
        return wrapper
    
    def show_session_info(self):
        """Отображение информации о текущей сессии"""
        if st.session_state.get('authenticated', False):
            session_id = st.session_state.get('session_id', 'N/A')
            username = st.session_state.get('username', 'N/A')
            last_activity = st.session_state.get(self.last_activity_key, 0)
            
            # Вычисляем оставшееся время сессии
            current_time = time.time()
            remaining_time = self.session_timeout - (current_time - last_activity)
            remaining_minutes = max(0, int(remaining_time / 60))
            
            with st.sidebar:
                st.markdown("---")
                st.markdown("### 📊 Информация о сессии")
                st.markdown(f"**Пользователь:** {username}")
                st.markdown(f"**ID сессии:** `{session_id[:8]}...`")
                st.markdown(f"**Осталось времени:** {remaining_minutes} мин")
                
                if st.button("🚪 Выйти", key="logout_btn"):
                    self.clear_session(
                        event_type='manual_logout',
                        details="Пользователь нажал кнопку выхода"
                    )
                    st.rerun()
    
    def handle_session_expiry(self):
        """Обработка истечения сессии"""
        if not self.check_session_validity():
            st.error("""
            ## ⏰ Сессия истекла
            
            Ваша сессия истекла по таймауту или была завершена с другого устройства.
            Пожалуйста, войдите в систему заново.
            """)
            
            if st.button("🔄 Обновить страницу"):
                st.rerun()
            
            st.stop()
    
    def check_for_concurrent_sessions(self) -> bool:
        """
        Проверка на одновременные сессии
        
        Returns:
            True если обнаружены одновременные сессии
        """
        username = st.session_state.get('username')
        if not username:
            return False
        
        # Проверяем количество активных сессий пользователя
        active_sessions = self.ldap_auth.session_manager.get_user_active_sessions(username)
        current_session_id = st.session_state.get('session_id')
        
        # Если есть другие активные сессии, деактивируем текущую
        other_sessions = [s for s in active_sessions if s['session_id'] != current_session_id]
        if other_sessions:
            logger.warning(f"Обнаружены одновременные сессии для пользователя {username}")
            self.clear_session(
                event_type='concurrent_session',
                details=f"Обнаружена одновременная сессия. Количество других активных сессий: {len(other_sessions)}"
            )
            return True
        
        return False
    
    def auto_cleanup_sessions(self):
        """Автоматическая очистка старых сессий"""
        try:
            # Очищаем старые сессии каждые 10 минут
            last_cleanup = st.session_state.get('last_cleanup', 0)
            current_time = time.time()
            
            if current_time - last_cleanup > 600:  # 10 минут
                deleted_count = self.ldap_auth.session_manager.cleanup_old_sessions()
                if deleted_count > 0:
                    logger.info(f"Автоматически удалено {deleted_count} старых сессий")
                st.session_state['last_cleanup'] = current_time
        except Exception as e:
            logger.error(f"Ошибка автоматической очистки сессий: {e}")

def session_required(func: Callable) -> Callable:
    """
    Глобальный декоратор для функций, требующих авторизации
    Используется для упрощения применения middleware
    
    Args:
        func: Функция для обертывания
        
    Returns:
        Обернутая функция
    """
    def wrapper(*args, **kwargs):
        # Получаем middleware из состояния Streamlit
        middleware = st.session_state.get('session_middleware')
        if middleware:
            if not middleware.check_session_validity():
                st.error("❌ Требуется авторизация")
                st.stop()
        else:
            st.error("❌ Middleware сессий не инициализирован")
            st.stop()
        
        return func(*args, **kwargs)
    return wrapper

def init_session_middleware(ldap_auth: LDAPAuth, session_timeout: int = 3600):
    """
    Инициализация middleware сессий
    
    Args:
        ldap_auth: Объект LDAP авторизации
        session_timeout: Таймаут сессии в секундах
    """
    if 'session_middleware' not in st.session_state:
        st.session_state.session_middleware = SessionMiddleware(ldap_auth, session_timeout)
    
    # Автоматическая очистка старых сессий
    st.session_state.session_middleware.auto_cleanup_sessions()
    
    # Проверка на одновременные сессии
    if st.session_state.get('authenticated', False):
        st.session_state.session_middleware.check_for_concurrent_sessions()
