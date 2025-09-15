from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
import uvicorn

app = FastAPI()

def get_client_ip(request: Request) -> str:
    """Получение реального IP адреса клиента"""
    # Проверяем заголовки прокси
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Берем первый IP из списка
        return forwarded_for.split(",")[0].strip()
    
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    
    # Если нет заголовков прокси, используем прямой IP
    client_ip = request.client.host
    
    # Если это localhost, попробуем получить внешний IP
    if client_ip in ["127.0.0.1", "::1", "localhost"]:
        return "127.0.0.1 (localhost)"
    
    return client_ip

@app.get("/")
async def main_page(request: Request):
    """Перенаправляет на Streamlit приложение с передачей IP адреса"""
    client_ip = get_client_ip(request)
    
    # Логируем информацию о запросе
    print(f"🌐 Запрос от IP: {client_ip}")
    print(f"📋 Заголовки: {dict(request.headers)}")
    

    # Кодируем IP адрес для URL
    from urllib.parse import quote
    encoded_ip = quote(client_ip)
    
    # Определяем правильный адрес для перенаправления
    # Если запрос пришел с внешнего IP, используем внешний адрес
    if client_ip not in ["127.0.0.1", "::1", "localhost"] and not client_ip.startswith("192.168."):
        # Внешний запрос - используем внешний IP
        external_ip = "95.31.20.57"  # Ваш внешний IP
        streamlit_url = f"http://{external_ip}:3000/?user_ip={encoded_ip}"
    else:
        # Локальный запрос - используем localhost
        streamlit_url = f"http://127.0.0.1:3000/?user_ip={encoded_ip}"
    
    print(f"🔄 Перенаправление на: {streamlit_url}")
    
    return RedirectResponse(url=streamlit_url, status_code=302)

@app.get("/health")
async def health_check():
    """Проверка здоровья сервера"""
    return {"status": "ok", "message": "Server is running"}

if __name__ == "__main__":
    print("🚀 Запуск FastAPI сервера на порту 5000")
    print("📱 Streamlit приложение будет доступно на http://127.0.0.1:3000")
    print("🌐 FastAPI сервер доступен на всех интерфейсах: http://0.0.0.0:5000")
    uvicorn.run(app, host="0.0.0.0", port=5000)