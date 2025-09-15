"""
Модуль для LDAP авторизации с управлением сессиями
Интегрирован с SessionManager для ограничения активных сессий
"""

import ldap
import streamlit as st
from typing import Optional, Dict, Any
import logging
from session_manager import SessionManager

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LDAPAuth:
    """Класс для LDAP авторизации с управлением сессиями"""
    
    def __init__(self, ldap_config: Dict[str, str], session_manager: SessionManager):
        """
        Инициализация LDAP авторизации
        
        Args:
            ldap_config: Конфигурация LDAP сервера
            session_manager: Менеджер сессий
        """
        self.ldap_config = ldap_config
        self.session_manager = session_manager
        
        # Настройка LDAP
        ldap.set_option(ldap.OPT_X_TLS_REQUIRE_CERT, ldap.OPT_X_TLS_NEVER)
        ldap.set_option(ldap.OPT_PROTOCOL_VERSION, 3)
        ldap.set_option(ldap.OPT_REFERRALS, 0)
    
    def authenticate_user(self, username: str, password: str, ip_address: str = None, user_agent: str = None) -> Optional[str]:
        """
        Аутентификация пользователя через LDAP с созданием сессии
        
        Args:
            username: Имя пользователя
            password: Пароль
            ip_address: IP адрес пользователя
            user_agent: User-Agent браузера
            
        Returns:
            ID сессии при успешной аутентификации, None при ошибке
        """
        try:
            # Подключение к LDAP серверу
            ldap_server = ldap.initialize(self.ldap_config['server'])
            ldap_server.set_option(ldap.OPT_NETWORK_TIMEOUT, 10)
            
            # Привязка администратора для поиска пользователей
            admin_dn = "cn=admin,dc=demo,dc=local"
            admin_password = "admin123"
            ldap_server.simple_bind_s(admin_dn, admin_password)
            logger.info("Привязка администратора для поиска успешна")
            
            # Поиск пользователя в LDAP
            search_filter = f"({self.ldap_config['user_filter']}={username})"
            search_scope = ldap.SCOPE_SUBTREE
            
            # Используем специальный базовый DN для поиска пользователей, если он указан
            search_base = self.ldap_config.get('user_search_base', self.ldap_config['base_dn'])
            
            logger.info(f"Поиск пользователя {username} в базе {search_base} с фильтром {search_filter}")
            
            result = ldap_server.search_s(
                search_base,
                search_scope,
                search_filter,
                [self.ldap_config['user_attr']]
            )
            
            logger.info(f"Результат поиска: {result}")
            
            if not result:
                logger.warning(f"Пользователь {username} не найден в LDAP")
                return None
            
            # Получение DN пользователя
            user_dn = result[0][0]
            
            # Попытка привязки с паролем
            try:
                ldap_server.simple_bind_s(user_dn, password)
                logger.info(f"Успешная аутентификация пользователя {username}")
                
                # Создание сессии после успешной аутентификации
                session_id = self.session_manager.create_session(
                    username=username,
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                
                return session_id
                
            except ldap.INVALID_CREDENTIALS:
                logger.warning(f"Неверные учетные данные для пользователя {username}")
                return None
            except Exception as e:
                logger.error(f"Ошибка привязки LDAP для {username}: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка LDAP аутентификации для {username}: {e}")
            return None
        finally:
            try:
                ldap_server.unbind_s()
            except:
                pass
    
    def validate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Проверка валидности сессии
        
        Args:
            session_id: ID сессии
            
        Returns:
            Информация о сессии или None
        """
        return self.session_manager.validate_session(session_id)
    
    def logout_user(self, session_id: str) -> bool:
        """
        Выход пользователя из системы
        
        Args:
            session_id: ID сессии
            
        Returns:
            True при успешном выходе
        """
        return self.session_manager.deactivate_session(session_id)
    
    def get_user_info(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Получение информации о пользователе из LDAP
        
        Args:
            username: Имя пользователя
            
        Returns:
            Информация о пользователе или None
        """
        try:
            ldap_server = ldap.initialize(self.ldap_config['server'])
            ldap_server.set_option(ldap.OPT_NETWORK_TIMEOUT, 10)
            
            # Анонимная привязка для поиска
            ldap_server.simple_bind_s()
            
            search_filter = f"({self.ldap_config['user_filter']}={username})"
            search_scope = ldap.SCOPE_SUBTREE
            
            # Используем специальный базовый DN для поиска пользователей, если он указан
            search_base = self.ldap_config.get('user_search_base', self.ldap_config['base_dn'])
            
            result = ldap_server.search_s(
                search_base,
                search_scope,
                search_filter,
                ['cn', 'mail', 'displayName', 'department']
            )
            
            if result:
                user_info = {
                    'username': username,
                    'dn': result[0][0],
                    'attributes': result[0][1]
                }
                return user_info
            
            return None
            
        except Exception as e:
            logger.error(f"Ошибка получения информации о пользователе {username}: {e}")
            return None
        finally:
            try:
                ldap_server.unbind_s()
            except:
                pass

def get_client_info() -> Dict[str, str]:
    """
    Получение информации о клиенте (IP, User-Agent)
    
    Returns:
        Словарь с информацией о клиенте
    """
    try:
        # Получение IP адреса из Streamlit
        client_info = {
            'ip_address': st.session_state.get('client_ip', '127.0.0.1'),
            'user_agent': st.session_state.get('user_agent', 'Streamlit-Client')
        }
        
        # Попытка получить реальный IP из заголовков
        try:
            import streamlit.web.server.server as server
            if hasattr(server, 'get_current_request'):
                request = server.get_current_request()
                if request:
                    ip_addr = request.headers.get('X-Forwarded-For', 
                                                 request.headers.get('X-Real-IP', 
                                                                    request.remote_addr))
                    if ip_addr and ip_addr != 'unknown':
                        client_info['ip_address'] = ip_addr
                    client_info['user_agent'] = request.headers.get('User-Agent', 'Streamlit-Client')
        except:
            pass
            
        return client_info
    except:
        return {'ip_address': '127.0.0.1', 'user_agent': 'Streamlit-Client'}

def init_session_state():
    """Инициализация состояния сессии Streamlit"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'session_id' not in st.session_state:
        st.session_state.session_id = None
    if 'username' not in st.session_state:
        st.session_state.username = None
    if 'client_ip' not in st.session_state:
        st.session_state.client_ip = '127.0.0.1'
    if 'user_agent' not in st.session_state:
        st.session_state.user_agent = 'Streamlit-Client'
    
    # Инициализация завершена - Streamlit не сохраняет состояние между перезагрузками
    # Это нормальное поведение Streamlit