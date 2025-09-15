#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI сервера и Streamlit приложения одновременно
"""

import subprocess
import sys
import time
import threading
import os
import signal
from multiprocessing import Process

# Определяем путь к Python в виртуальном окружении
def get_venv_python():
    """Получает путь к Python в виртуальном окружении"""
    venv_python = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.venv', 'Scripts', 'python.exe')
    if os.path.exists(venv_python):
        return venv_python
    else:
        # Если виртуальное окружение не найдено, используем текущий Python
        return sys.executable

def run_streamlit():
    """Запуск Streamlit приложения"""
    try:
        print("🚀 Запуск Streamlit приложения на порту 3000...")
        python_path = get_venv_python()
        print(f"🐍 Используется Python: {python_path}")
        cmd = [python_path, '-m', 'streamlit', 'run', 'test/app_production.py', '--server.port=3000', '--server.address=0.0.0.0']
        subprocess.run(cmd, check=True)
    except Exception as e:
        print(f"❌ Ошибка Streamlit: {e}")

def run_fastapi():
    """Запуск FastAPI сервера"""
    try:
        print("🚀 Запуск FastAPI сервера на порту 5000...")
        python_path = get_venv_python()
        print(f"🐍 Используется Python: {python_path}")
        cmd = [python_path, 'test/server.py']
        subprocess.run(cmd, check=True)
    except Exception as e:
        print(f"❌ Ошибка FastAPI: {e}")

def main():
    """Главная функция"""
    print("=" * 60)
    print("🚀 Запуск системы FastAPI + Streamlit")
    print("=" * 60)
    print("📱 Streamlit: http://0.0.0.0:3000 (доступен с других машин)")
    print("🌐 FastAPI: http://0.0.0.0:5000 (доступен с других машин)")
    print("=" * 60)
    print(f"🐍 Python: {get_venv_python()}")
    print("💡 Для получения IP перейдите на FastAPI сервер")
    print("🛑 Нажмите Ctrl+C для остановки")
    print("=" * 60)
    
    try:
        # Запускаем Streamlit в отдельном процессе
        streamlit_process = Process(target=run_streamlit)
        streamlit_process.start()
        
        # Ждем немного, чтобы Streamlit запустился
        time.sleep(3)
        
        # Запускаем FastAPI в отдельном процессе
        fastapi_process = Process(target=run_fastapi)
        fastapi_process.start()
        
        # Ждем завершения процессов
        streamlit_process.join()
        fastapi_process.join()
        
    except KeyboardInterrupt:
        print("\n🛑 Остановка сервисов...")
        try:
            streamlit_process.terminate()
            fastapi_process.terminate()
        except:
            pass
        print("✅ Сервисы остановлены")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()
