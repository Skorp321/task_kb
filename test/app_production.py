import streamlit as st
from urllib.parse import parse_qs, unquote
import socket

# Настройка страницы
st.set_page_config(
    page_title="Тестовое приложение",
    page_icon="🌐",
    layout="wide"
)

def get_local_ip():
    """Получение локального IP адреса"""
    try:
        # Подключаемся к внешнему адресу для получения локального IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "Не удалось определить"

# Получение параметров из URL
query_params = st.query_params

# Получаем IP адрес из параметров
user_ip_raw = query_params.get("user_ip", "Неизвестно")

# Обрабатываем разные форматы параметров
if isinstance(user_ip_raw, list):
    user_ip_raw = user_ip_raw[0] if user_ip_raw else "Неизвестно"

# Декодируем IP адрес (на случай если он был закодирован)
if user_ip_raw != "Неизвестно":
    user_ip = unquote(str(user_ip_raw))
    # Убираем лишние пробелы и символы
    user_ip = user_ip.strip()
else:
    user_ip = "Неизвестно"

# Получаем локальный IP для сравнения
local_ip = get_local_ip()

# Заголовок
st.title("🌐 Добро пожаловать в тестовое приложение!")
st.markdown("---")

# Отображение информации об IP
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📍 Информация о подключении")
    
    # Отображаем полученный IP
    if user_ip != "Неизвестно":
        # Извлекаем чистый IP из строки типа "127.0.0.1 (localhost)"
        clean_ip = user_ip.split()[0] if ' ' in user_ip else user_ip
        st.write(f"**IP от FastAPI сервера:** `{clean_ip}`")
        if clean_ip != user_ip:
            st.caption(f"Полная информация: {user_ip}")
    else:
        st.write(f"**IP от FastAPI сервера:** `{user_ip}`")
    
    # Отображаем локальный IP
    st.write(f"**Локальный IP компьютера:** `{local_ip}`")
    
    # Определяем статус
    if user_ip != "Неизвестно":
        if "127.0.0.1" in user_ip or "localhost" in user_ip:
            st.info("🔄 Вы были перенаправлены с FastAPI сервера (localhost)")
            st.success("✅ IP успешно получен от FastAPI сервера!")
        else:
            st.success("✅ IP успешно получен от FastAPI сервера!")
            st.info("🔄 Вы были перенаправлены с FastAPI сервера")
    else:
        st.warning("⚠️ IP не передан. Возможно, вы зашли напрямую в Streamlit.")
        st.info("💡 Для получения IP перейдите на http://127.0.0.1:5000")

with col2:
    st.markdown("### 🔧 Статус системы")
    st.metric("Статус", "🟢 Работает")
    st.metric("IP получен", "✅" if user_ip != "Неизвестно" else "❌")
    st.metric("Локальный IP", local_ip)

# Дополнительная информация
st.markdown("---")
st.markdown("### 📋 Информация о сервисах")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**FastAPI сервер:**")
    st.code("http://127.0.0.1:5000")
    st.markdown("• Получает IP адрес клиента")
    st.markdown("• Перенаправляет на Streamlit")

with col2:
    st.markdown("**Streamlit приложение:**")
    st.code("http://127.0.0.1:3000")
    st.markdown("• Отображает полученный IP")
    st.markdown("• Показывает статус подключения")

# Кнопка для тестирования
if st.button("🔄 Обновить страницу"):
    st.rerun()
