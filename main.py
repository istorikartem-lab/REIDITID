import os  # Добавим для работы с окружением
import uuid
import jwt
import hashlib
import datetime
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware  # Для CORS
from pydantic import BaseModel
from typing import Optional, Dict
import uvicorn

# --- КОНФИГУРАЦИЯ ИЗ ПЕРЕМЕННЫХ ОКРУЖЕНИЯ ---
SECRET_KEY = os.getenv("SECRET_KEY", "your-super-secret-key-change-it")  # Секрет из переменной
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")

# --- БАЗА ДАННЫХ (в памяти) ---
USERS_DB: Dict[str, dict] = {
    "user@test.com": {
        "password": hashlib.sha256("qwerty123".encode()).hexdigest(),
        "name": "Тестовый Пользователь",
        "username": "testuser",
        "avatar": "👤",
        "registered_at": "2024-01-01"
    }
}

auth_codes = {}

# --- FastAPI ---
app = FastAPI(
    title="REIDIT ID API",  # Название для документации
    description="API для единой авторизации REIDIT ID",
    version="1.0.0",
    docs_url="/api/docs",  # Документация будет по адресу /api/docs
    redoc_url="/api/redoc", # ReDoc по адресу /api/redoc
    openapi_url="/api/openapi.json"
)

# --- НАСТРОЙКА CORS (чтобы API могли вызывать разные сайты) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,  # Разрешаем только указанные источники
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ... (ВСЕ ВАШИ ЭНДПОИНТЫ ОСТАЮТСЯ БЕЗ ИЗМЕНЕНИЙ: login, auth, callback, token, protected, userinfo) ...

# --- ТОЧКА ВХОДА (для локального запуска) ---
if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)