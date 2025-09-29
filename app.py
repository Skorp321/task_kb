import streamlit as st
import os
import time
from datetime import datetime
import logging

# Импорт наших модулей
from session_manager import SessionManager
from ldap_auth import LDAPAuth, init_session_state, get_client_info
from session_middleware import init_session_middleware, session_required

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация страницы
st.set_page_config(
    page_title="Secure Streamlit App",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Конфигурация подключения к PostgreSQL
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "streamlit_sessions"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}

# Конфигурация LDAP
LDAP_CONFIG = {
    "server": os.getenv("LDAP_SERVER", "ldap://your-ldap-server:389"),
    "base_dn": os.getenv("LDAP_BASE_DN", "dc=example,dc=com"),
    "user_filter": os.getenv("LDAP_USER_FILTER", "uid"),
    "user_attr": os.getenv("LDAP_USER_ATTR", "uid"),
    "user_search_base": os.getenv("LDAP_USER_SEARCH_BASE", "ou=users,dc=demo,dc=local"),
}


def init_app():
    """Инициализация приложения"""
    # Инициализация состояния сессии
    init_session_state()

    # Создание менеджера сессий
    session_manager = SessionManager(DB_CONFIG)

    # Создание LDAP авторизации
    ldap_auth = LDAPAuth(LDAP_CONFIG, session_manager)

    # Инициализация middleware
    init_session_middleware(ldap_auth, session_timeout=3600)  # 1 час

    return ldap_auth, session_manager


def login_form(ldap_auth: LDAPAuth):
    """Форма входа в систему"""
    st.markdown("## 🔐 Вход в систему")

    with st.form("login_form"):
        username = st.text_input("👤 Имя пользователя", placeholder="Введите ваш логин")
        password = st.text_input(
            "🔑 Пароль", type="password", placeholder="Введите ваш пароль"
        )

        col1, col2 = st.columns([1, 1])
        with col1:
            submit_button = st.form_submit_button("🚀 Войти", use_container_width=True)
        with col2:
            if st.form_submit_button("ℹ️ Информация", use_container_width=True):
                show_connection_info()

        if submit_button:
            if username and password:
                with st.spinner("Проверка учетных данных..."):
                    # Получение информации о клиенте
                    client_info = get_client_info()

                    # Аутентификация
                    session_id = ldap_auth.authenticate_user(
                        username=username,
                        password=password,
                        ip_address=client_info["ip_address"],
                        user_agent=client_info["user_agent"],
                    )

                    if session_id:
                        # Успешная авторизация
                        st.session_state.authenticated = True
                        st.session_state.session_id = session_id
                        st.session_state.username = username
                        st.session_state.client_ip = client_info["ip_address"]
                        st.session_state.user_agent = client_info["user_agent"]
                        st.session_state.last_activity = time.time()

                        # Сессия создана успешно

                        st.success(f"✅ Добро пожаловать, {username}!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(
                            "❌ Неверные учетные данные или ошибка подключения к LDAP"
                        )
            else:
                st.warning("⚠️ Пожалуйста, заполните все поля")


def show_connection_info():
    """Отображение информации о подключении"""
    with st.expander("📋 Информация о подключении", expanded=True):
        st.markdown("### Настройки LDAP:")
        st.code(
            f"""
Сервер: {LDAP_CONFIG['server']}
Base DN: {LDAP_CONFIG['base_dn']}
Фильтр пользователя: {LDAP_CONFIG['user_filter']}
        """
        )

        st.markdown("### Настройки базы данных:")
        st.code(
            f"""
Хост: {DB_CONFIG['host']}
Порт: {DB_CONFIG['port']}
База данных: {DB_CONFIG['database']}
Пользователь: {DB_CONFIG['user']}
        """
        )


@session_required
def main_app():
    """Основное приложение (доступно только авторизованным пользователям)"""
    middleware = st.session_state.session_middleware

    # Отображение информации о сессии
    middleware.show_session_info()

    # Заголовок приложения
    st.title("🏢 Secure Streamlit Application")
    st.markdown(f"Добро пожаловать, **{st.session_state.username}**!")

    # Основной контент
    tab1, tab2, tab3, tab4 = st.tabs(
        ["📊 Дашборд", "👤 Профиль", "🔒 Безопасность", "⚙️ Настройки"]
    )

    with tab1:
        st.markdown("### 📊 Дашборд")

        # Статистика сессии
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                label="Время в системе",
                value=f"{int((time.time() - st.session_state.get('last_activity', time.time())) / 60)} мин",
            )

        with col2:
            st.metric(label="Статус сессии", value="🟢 Активна")

        with col3:
            st.metric(
                label="IP адрес", value=st.session_state.get("client_ip", "Unknown")
            )

        # График активности (заглушка)
        st.markdown("### 📈 Активность")
        st.info("Здесь может быть график активности пользователя")

    with tab2:
        st.markdown("### 👤 Профиль пользователя")

        # Информация о пользователе
        user_info = st.session_state.get("user_info", {})

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Основная информация:**")
            st.text(f"Имя пользователя: {st.session_state.username}")
            st.text(f"ID сессии: {st.session_state.session_id[:16]}...")
            st.text(f"Дата входа: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        with col2:
            st.markdown("**Активные сессии:**")
            # Получение активных сессий пользователя
            active_sessions = (
                middleware.ldap_auth.session_manager.get_user_active_sessions(
                    st.session_state.username
                )
            )

            if active_sessions:
                for i, session in enumerate(active_sessions):
                    st.text(f"Сессия {i+1}: {session['session_id'][:8]}...")
                    st.text(f"IP: {session.get('ip_address', 'Unknown')}")
                    st.text(f"Последняя активность: {session['last_activity']}")
                    st.text("---")
            else:
                st.text("Нет активных сессий")

    with tab3:
        st.markdown("### 🔒 Безопасность")

        # Управление сессиями
        st.markdown("#### Управление сессиями")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("🔄 Обновить сессию", use_container_width=True):
                # Обновление времени последней активности
                st.session_state.last_activity = time.time()
                st.success("Сессия обновлена!")
                st.rerun()

        with col2:
            if st.button("🚪 Завершить все сессии", use_container_width=True):
                # Деактивация всех сессий пользователя
                count = middleware.ldap_auth.session_manager.deactivate_user_sessions(
                    st.session_state.username
                )
                st.success(f"Завершено {count} сессий")
                middleware.clear_session(
                    event_type='manual_logout',
                    details=f"Пользователь завершил все сессии ({count} сессий)"
                )
                st.rerun()

        # Информация о безопасности
        st.markdown("#### Информация о безопасности")
        st.info(
            """
        🔐 **Политика безопасности:**
        - Разрешена только одна активная сессия на пользователя
        - При входе с нового устройства предыдущая сессия автоматически завершается
        - Сессии автоматически истекают через 1 час неактивности
        - Все действия логируются в базе данных
        """
        )

    with tab4:
        st.markdown("### ⚙️ Настройки")

        # Настройки приложения
        st.markdown("#### Настройки приложения")

        # Таймаут сессии
        session_timeout = st.slider(
            "Таймаут сессии (минуты)", min_value=15, max_value=480, value=60, step=15
        )

        if st.button("💾 Сохранить настройки"):
            st.success(f"Таймаут сессии установлен: {session_timeout} минут")

        # Информация о системе
        st.markdown("#### Информация о системе")
        st.code(
            f"""
Версия Streamlit: {st.__version__}
Время запуска: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Статус подключения к БД: {'✅ Подключено' if middleware.ldap_auth.session_manager.connection else '❌ Не подключено'}
        """
        )


def main():
    """Главная функция приложения"""
    try:
        # Инициализация приложения
        ldap_auth, session_manager = init_app()

        # Проверка авторизации через middleware
        if st.session_state.get("authenticated", False) or st.session_state.get(
            "need_session_validation", False
        ):
            # Проверяем валидность сессии через middleware
            middleware = st.session_state.get("session_middleware")
            if middleware and middleware.check_session_validity():
                # Пользователь авторизован и сессия валидна - показываем основное приложение
                # Если сессия была восстановлена из cookies, устанавливаем флаги
                if st.session_state.get("need_session_validation", False):
                    st.session_state.authenticated = True
                    st.session_state.need_session_validation = False
                    # Получаем информацию о пользователе из сессии
                    session_info = middleware.ldap_auth.validate_session(
                        st.session_state.session_id
                    )
                    if session_info:
                        st.session_state.username = session_info["username"]
                        st.session_state.last_activity = time.time()
                main_app()
            else:
                # Сессия недействительна - показываем форму входа
                # Очищаем сессию с логированием (если есть session_id)
                if st.session_state.get('session_id'):
                    middleware.clear_session(
                        event_type='timeout',
                        details="Сессия истекла или была завершена с другого устройства"
                    )
                else:
                    # Просто очищаем состояние без логирования
                    st.session_state.authenticated = False
                    st.session_state.session_id = None
                    st.session_state.username = None
                    st.session_state.need_session_validation = False

                # Очистка URL параметров
                try:
                    if "session_id" in st.query_params:
                        del st.query_params.session_id
                except:
                    pass

                st.warning(
                    "⚠️ Ваша сессия истекла или была завершена с другого устройства. Пожалуйста, войдите в систему заново."
                )
                login_form(ldap_auth)
        else:
            # Пользователь не авторизован - показываем форму входа
            login_form(ldap_auth)

    except Exception as e:
        st.error(f"❌ Ошибка приложения: {str(e)}")
        logger.error(f"Ошибка в главной функции: {e}")

        # Показываем форму входа в случае ошибки
        if not st.session_state.get("authenticated", False):
            st.markdown("## 🔐 Вход в систему")
            st.warning(
                "Произошла ошибка. Пожалуйста, попробуйте войти в систему заново."
            )

    finally:
        # Соединение с базой данных остается открытым для middleware
        pass


if __name__ == "__main__":
    main()
