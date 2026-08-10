import uuid
import jwt
import hashlib
import datetime
import os
import json
from fastapi import FastAPI, HTTPException, Request, Form, Depends, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import uvicorn

# ---------- КОНФИГ ----------
SECRET_KEY = os.getenv("SECRET_KEY", "your-super-secret-key-change-it")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# ---------- ФЕЙК-БАЗА ДАННЫХ (для демо, в памяти) ----------
# Пользователи
USERS_DB: Dict[str, dict] = {
    "admin@redit.com": {
        "password": hashlib.sha256("admin123".encode()).hexdigest(),
        "name": "Администратор",
        "role": "admin",
        "avatar": "👑"
    },
    "user@test.com": {
        "password": hashlib.sha256("qwerty123".encode()).hexdigest(),
        "name": "Тестовый Разработчик",
        "role": "developer",
        "avatar": "👤"
    }
}

# Сервисы (приложения, которые используют REIDIT ID)
SERVICES_DB: Dict[str, dict] = {
    "mango-rita": {
        "id": "mango-rita",
        "name": "Mango Rita",
        "description": "Социальная сеть для общения",
        "platforms": ["web", "android"],
        "website": "https://mangorita.com",
        "logo": "🥭",
        "owner": "user@test.com",
        "verified": True,
        "created_at": "2024-01-01",
        "redirect_uris": ["https://mangorita.com/callback"],
        "client_secret": "secret_mango"
    },
    "taskflow": {
        "id": "taskflow",
        "name": "TaskFlow",
        "description": "Планировщик задач",
        "platforms": ["ios", "web"],
        "website": "https://taskflow.app",
        "logo": "✅",
        "owner": "user@test.com",
        "verified": False,
        "created_at": "2024-02-10",
        "redirect_uris": ["https://taskflow.app/oauth"],
        "client_secret": "secret_task"
    }
}

# Заявки на верификацию
VERIFICATION_REQUESTS: List[dict] = []

# Коды авторизации (OAuth)
auth_codes = {}

# ---------- FASTAPI ----------
app = FastAPI(title="REIDIT ID Console", docs_url="/api/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ----------
def hash_password(pwd: str) -> str:
    return hashlib.sha256(pwd.encode()).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    return hash_password(plain) == hashed

def create_jwt(email: str, role: str = "developer") -> str:
    payload = {
        "sub": email,
        "role": role,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_jwt(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except:
        raise HTTPException(401, "Invalid or expired token")

def get_current_user(authorization: Optional[str] = None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing token")
    token = authorization.split(" ")[1]
    payload = decode_jwt(token)
    user = USERS_DB.get(payload["sub"])
    if not user:
        raise HTTPException(401, "User not found")
    return {**payload, **user}

# ---------- HTML ШАБЛОНЫ ----------
BASE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>REIDIT ID — Конструктор входов</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f0f2f5;
            color: #1a1a2e;
            min-height: 100vh;
        }
        .navbar {
            background: white;
            padding: 16px 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }
        .navbar .brand {
            font-size: 24px;
            font-weight: 800;
            background: linear-gradient(135deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            text-decoration: none;
        }
        .navbar .brand span { font-size: 28px; -webkit-text-fill-color: initial; }
        .nav-links { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
        .nav-links a {
            text-decoration: none;
            color: #555;
            font-weight: 500;
            font-size: 14px;
            transition: 0.2s;
        }
        .nav-links a:hover { color: #667eea; }
        .nav-links .btn {
            padding: 8px 18px;
            border-radius: 8px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white !important;
            font-weight: 600;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 24px 20px;
        }
        .hero {
            background: white;
            border-radius: 24px;
            padding: 40px;
            display: flex;
            flex-wrap: wrap;
            gap: 40px;
            align-items: center;
            margin-bottom: 32px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.04);
        }
        .hero .logo-box {
            width: 300px;
            height: 300px;
            background: linear-gradient(135deg, #667eea15, #764ba215);
            border-radius: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 120px;
            border: 2px dashed #667eea30;
            flex-shrink: 0;
        }
        .hero .info { flex: 1; min-width: 280px; }
        .hero .info h1 {
            font-size: 36px;
            font-weight: 800;
            margin-bottom: 8px;
        }
        .hero .info h1 span {
            background: linear-gradient(135deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .hero .info p { color: #666; font-size: 18px; line-height: 1.6; margin-bottom: 16px; }
        .badge {
            display: inline-block;
            background: #e8f5e9;
            color: #2e7d32;
            padding: 4px 14px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 600;
        }
        .badge.verified { background: #e3f2fd; color: #0d47a1; }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
            gap: 24px;
            margin: 24px 0;
        }
        .card {
            background: white;
            border-radius: 16px;
            padding: 24px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
            transition: 0.2s;
            border: 1px solid #f0f0f0;
        }
        .card:hover { transform: translateY(-4px); box-shadow: 0 8px 30px rgba(0,0,0,0.08); }
        .card .logo { font-size: 48px; display: block; margin-bottom: 8px; }
        .card h3 { font-size: 18px; margin-bottom: 4px; }
        .card .platforms { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0; }
        .card .platforms span {
            background: #f0f0f0;
            padding: 2px 10px;
            border-radius: 12px;
            font-size: 12px;
        }
        .card .verified-badge {
            display: inline-block;
            background: #e3f2fd;
            color: #0d47a1;
            font-size: 12px;
            padding: 2px 12px;
            border-radius: 12px;
            margin-top: 6px;
        }
        .card .actions { margin-top: 12px; display: flex; gap: 8px; flex-wrap: wrap; }
        .card .actions a {
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 13px;
            text-decoration: none;
            border: 1px solid #ddd;
            color: #333;
            transition: 0.2s;
        }
        .card .actions a:hover { border-color: #667eea; color: #667eea; }
        .btn-primary {
            display: inline-block;
            padding: 10px 24px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white !important;
            border-radius: 10px;
            text-decoration: none;
            font-weight: 600;
            border: none;
            cursor: pointer;
            transition: 0.3s;
        }
        .btn-primary:hover { transform: translateY(-2px); box-shadow: 0 4px 20px rgba(102,126,234,0.4); }
        .btn-outline {
            display: inline-block;
            padding: 10px 24px;
            border: 2px solid #667eea;
            color: #667eea;
            border-radius: 10px;
            text-decoration: none;
            font-weight: 600;
            background: transparent;
            cursor: pointer;
            transition: 0.3s;
        }
        .btn-outline:hover { background: #667eea10; }
        .form-group { margin-bottom: 16px; }
        .form-group label {
            display: block;
            font-weight: 600;
            font-size: 14px;
            margin-bottom: 4px;
            color: #333;
        }
        .form-group input, .form-group select, .form-group textarea {
            width: 100%;
            padding: 10px 14px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 14px;
            background: #fafafa;
            transition: 0.2s;
        }
        .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
            outline: none;
            border-color: #667eea;
            background: white;
        }
        .modal {
            display: none;
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.5);
            align-items: center;
            justify-content: center;
            z-index: 1000;
            padding: 20px;
        }
        .modal.active { display: flex; }
        .modal-content {
            background: white;
            max-width: 500px;
            width: 100%;
            border-radius: 24px;
            padding: 32px;
            max-height: 90vh;
            overflow-y: auto;
            animation: slideUp 0.3s ease-out;
        }
        @keyframes slideUp {
            from { opacity: 0; transform: translateY(30px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .modal .close {
            float: right;
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            color: #999;
        }
        .footer {
            text-align: center;
            padding: 24px;
            color: #999;
            font-size: 13px;
            border-top: 1px solid #eee;
            margin-top: 32px;
        }
        .tabs {
            display: flex;
            gap: 4px;
            background: #f0f0f0;
            padding: 4px;
            border-radius: 12px;
            margin-bottom: 24px;
        }
        .tab-btn {
            padding: 10px 20px;
            border: none;
            background: transparent;
            border-radius: 10px;
            font-weight: 600;
            cursor: pointer;
            transition: 0.2s;
            color: #666;
            flex: 1;
        }
        .tab-btn.active { background: white; color: #667eea; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        @media (max-width: 640px) {
            .hero { flex-direction: column; text-align: center; padding: 24px; }
            .hero .logo-box { width: 200px; height: 200px; font-size: 80px; }
            .navbar { flex-direction: column; align-items: stretch; }
            .nav-links { justify-content: center; }
        }
    </style>
</head>
<body>
    <nav class="navbar">
        <a href="/" class="brand"><span>🔐</span> REIDIT ID</a>
        <div class="nav-links">
            <a href="/">Главная</a>
            <a href="/my-services">Мои сервисы</a>
            <a href="/admin">Админ-панель</a>
            <a href="/login?client_id=console&redirect_uri=/callback" class="btn">Войти</a>
        </div>
    </nav>
    <div class="container">
        <!-- Контент будет вставлен через Jinja-подобные замены, но мы используем чистый HTML в эндпоинтах -->
        {{CONTENT}}
    </div>
    <div class="footer">REIDIT ID © 2025 — Платформа единой авторизации</div>
</body>
</html>
"""

# ---------- ЭНДПОИНТЫ ----------

@app.get("/")
async def home():
    content = f"""
    <div class="hero">
        <div class="logo-box">🔐</div>
        <div class="info">
            <h1>Конструктор входов <span>REIDIT ID</span></h1>
            <p>Добавьте единую авторизацию в своё приложение за 5 минут. Поддерживает веб, Android и iOS.</p>
            <div style="display:flex;gap:12px;flex-wrap:wrap;">
                <a href="/new-service" class="btn-primary">➕ Добавить сервис</a>
                <a href="#services" class="btn-outline">Смотреть примеры</a>
            </div>
            <div style="margin-top:16px;display:flex;gap:8px;flex-wrap:wrap;">
                <span class="badge">✅ 2 проверенных сервиса</span>
                <span class="badge verified">📱 Android SDK</span>
                <span class="badge verified">🍏 iOS SDK</span>
            </div>
        </div>
    </div>
    
    <h2 id="services" style="margin-bottom:12px;">🔥 Проверенные REIDIT'ом сервисы</h2>
    <div class="grid">
        {''.join([
            f"""
            <div class="card">
                <span class="logo">{s['logo']}</span>
                <h3>{s['name']}</h3>
                <p style="color:#666;font-size:14px;">{s['description']}</p>
                <div class="platforms">{''.join([f'<span>{p}</span>' for p in s['platforms']])}</div>
                {f'<span class="verified-badge">✅ Проверенный REIDIT\'ом</span>' if s.get('verified') else ''}
                <div class="actions">
                    <a href="{s['website']}" target="_blank">🌐 Сайт</a>
                    <a href="/service/{s['id']}">Подробнее</a>
                </div>
            </div>
            """ for s in SERVICES_DB.values()
        ])}
    </div>
    """
    return HTMLResponse(BASE_HTML.replace("{{CONTENT}}", content))

@app.get("/my-services")
async def my_services(request: Request):
    # В реальности — вытаскиваем по токену, для демо покажем все
    content = """
    <h2>📋 Мои сервисы</h2>
    <div style="display:flex;gap:12px;margin-bottom:20px;flex-wrap:wrap;">
        <a href="/new-service" class="btn-primary">➕ Новый сервис</a>
    </div>
    <div class="grid">
        """ + ''.join([
            f"""
            <div class="card">
                <span class="logo">{s['logo']}</span>
                <h3>{s['name']}</h3>
                <p style="color:#666;font-size:14px;">{s['description']}</p>
                <div class="platforms">{''.join([f'<span>{p}</span>' for p in s['platforms']])}</div>
                {f'<span class="verified-badge">✅ Проверенный</span>' if s.get('verified') else '<span style="color:#999;font-size:13px;">⏳ На модерации</span>'}
                <div class="actions">
                    <a href="/service/{s['id']}/edit">✏️ Редактировать</a>
                    <a href="/service/{s['id']}/delete" onclick="return confirm('Удалить?')">🗑️</a>
                    <a href="#" onclick="alert('Client ID: {s['id']}\\nSecret: {s.get('client_secret', '—')}')">🔑 Ключи</a>
                </div>
            </div>
            """ for s in SERVICES_DB.values()
        ]) + """
    </div>
    """
    return HTMLResponse(BASE_HTML.replace("{{CONTENT}}", content))

@app.get("/admin")
async def admin_panel():
    pending = [s for s in SERVICES_DB.values() if not s.get('verified')]
    content = f"""
    <h2>👑 Админ-панель</h2>
    <p style="color:#666;margin-bottom:16px;">Управление заявками на верификацию «Проверенный REIDIT'ом»</p>
    <div class="tabs">
        <button class="tab-btn active" onclick="switchTab('pending')">На модерации ({len(pending)})</button>
        <button class="tab-btn" onclick="switchTab('all')">Все сервисы</button>
    </div>
    <div id="tab-pending" class="tab-content active">
        {''.join([
            f"""
            <div class="card" style="margin-bottom:12px;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;">
                    <div>
                        <span style="font-size:28px;">{s['logo']}</span>
                        <strong>{s['name']}</strong> 
                        <span style="color:#888;font-size:13px;">by {s['owner']}</span>
                    </div>
                    <div style="display:flex;gap:8px;">
                        <form action="/admin/verify/{s['id']}" method="post">
                            <button class="btn-primary" style="padding:6px 16px;font-size:13px;">✅ Подтвердить</button>
                        </form>
                        <form action="/admin/reject/{s['id']}" method="post">
                            <button class="btn-outline" style="padding:6px 16px;font-size:13px;border-color:#f5576c;color:#f5576c;">❌ Отклонить</button>
                        </form>
                    </div>
                </div>
            </div>
            """ for s in pending if not s.get('verified')
        ]) or '<p style="color:#888;">Нет заявок на модерацию</p>'}
    </div>
    <div id="tab-all" class="tab-content">
        <div class="grid">
            {''.join([
                f"""
                <div class="card">
                    <span class="logo">{s['logo']}</span>
                    <h3>{s['name']}</h3>
                    <p style="color:#666;font-size:14px;">{s['description']}</p>
                    {f'<span class="verified-badge">✅ Проверенный</span>' if s.get('verified') else '<span style="color:#999;">⏳ Не проверен</span>'}
                </div>
                """ for s in SERVICES_DB.values()
            ])}
        </div>
    </div>
    <script>
        function switchTab(tab) {{
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.getElementById('tab-' + tab).classList.add('active');
            document.querySelector(`.tab-btn[onclick="switchTab('{tab}')"]`).classList.add('active');
        }}
    </script>
    """
    return HTMLResponse(BASE_HTML.replace("{{CONTENT}}", content))

@app.post("/admin/verify/{service_id}")
async def verify_service(service_id: str):
    if service_id in SERVICES_DB:
        SERVICES_DB[service_id]['verified'] = True
    return RedirectResponse("/admin", 302)

@app.post("/admin/reject/{service_id}")
async def reject_service(service_id: str):
    # В реальности — удаляем или помечаем как отклонённый
    if service_id in SERVICES_DB:
        SERVICES_DB[service_id]['verified'] = False
    return RedirectResponse("/admin", 302)

@app.get("/new-service")
async def new_service_form():
    content = """
    <h2>➕ Добавить сервис</h2>
    <div style="max-width:500px;">
        <form action="/service/create" method="post">
            <div class="form-group">
                <label>Название сервиса</label>
                <input type="text" name="name" required placeholder="Мой Супер Сервис">
            </div>
            <div class="form-group">
                <label>Описание</label>
                <textarea name="description" rows="3" placeholder="Краткое описание"></textarea>
            </div>
            <div class="form-group">
                <label>Сайт</label>
                <input type="url" name="website" placeholder="https://myservice.com">
            </div>
            <div class="form-group">
                <label>Логотип (эмодзи или URL)</label>
                <input type="text" name="logo" placeholder="🚀" value="🚀">
            </div>
            <div class="form-group">
                <label>Платформы</label>
                <select name="platforms" multiple style="height:80px;">
                    <option value="web">🌐 Веб</option>
                    <option value="android">📱 Android</option>
                    <option value="ios">🍏 iOS</option>
                </select>
                <small style="color:#888;">Зажмите Ctrl для выбора нескольких</small>
            </div>
            <div class="form-group">
                <label>Redirect URI (для OAuth)</label>
                <input type="url" name="redirect_uri" placeholder="https://myservice.com/callback">
            </div>
            <button type="submit" class="btn-primary">Создать сервис</button>
        </form>
    </div>
    """
    return HTMLResponse(BASE_HTML.replace("{{CONTENT}}", content))

@app.post("/service/create")
async def create_service(
    name: str = Form(...),
    description: str = Form(""),
    website: str = Form(""),
    logo: str = Form("🚀"),
    platforms: List[str] = Form([]),
    redirect_uri: str = Form("")
):
    service_id = name.lower().replace(" ", "-") + "-" + str(uuid.uuid4())[:6]
    SERVICES_DB[service_id] = {
        "id": service_id,
        "name": name,
        "description": description,
        "website": website,
        "logo": logo or "🚀",
        "platforms": platforms or ["web"],
        "owner": "user@test.com",  # В реальности — из токена
        "verified": False,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d"),
        "redirect_uris": [redirect_uri] if redirect_uri else [],
        "client_secret": str(uuid.uuid4())[:16]
    }
    return RedirectResponse("/my-services", 302)

@app.get("/service/{service_id}")
async def service_detail(service_id: str):
    s = SERVICES_DB.get(service_id)
    if not s:
        return HTMLResponse("<h2>Сервис не найден</h2>", 404)
    content = f"""
    <h2>{s['logo']} {s['name']}</h2>
    <div style="background:white;padding:24px;border-radius:16px;max-width:600px;">
        <p><strong>Описание:</strong> {s['description']}</p>
        <p><strong>Сайт:</strong> <a href="{s['website']}" target="_blank">{s['website']}</a></p>
        <p><strong>Платформы:</strong> {', '.join(s['platforms'])}</p>
        <p><strong>Статус:</strong> {'✅ Проверенный REIDIT\'ом' if s.get('verified') else '⏳ На модерации'}</p>
        <p><strong>Client ID:</strong> <code>{s['id']}</code></p>
        <p><strong>Client Secret:</strong> <code>{s.get('client_secret', '—')}</code></p>
        <h3 style="margin:16px 0 8px;">📦 Виджет для вставки</h3>
        <textarea style="width:100%;padding:10px;border-radius:8px;border:1px solid #ddd;font-family:monospace;font-size:13px;min-height:60px;" readonly>
<a href="https://redit-id.onrender.com/login?client_id={s['id']}&redirect_uri={s['redirect_uris'][0] if s['redirect_uris'] else 'https://your-site.com/callback'}" 
   style="display:inline-block;padding:12px 28px;background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;border-radius:10px;text-decoration:none;font-weight:600;">
   🔐 Войти через REIDIT ID
</a>
        </textarea>
        <p style="margin-top:12px;">
            <a href="/my-services" class="btn-outline" style="font-size:14px;">← Назад</a>
        </p>
    </div>
    """
    return HTMLResponse(BASE_HTML.replace("{{CONTENT}}", content))

# ---------- OAuth ЭНДПОИНТЫ (упрощённые) ----------
@app.get("/login")
async def oauth_login(client_id: str, redirect_uri: str, state: Optional[str] = None):
    # Упрощённая страница логина (можно сделать красивую позже)
    return HTMLResponse("""
    <h2>Вход через REIDIT ID</h2>
    <form action="/auth" method="post">
        <input type="hidden" name="client_id" value="{}">
        <input type="hidden" name="redirect_uri" value="{}">
        <input type="hidden" name="state" value="{}">
        <input type="email" name="email" placeholder="Email" required><br><br>
        <input type="password" name="password" placeholder="Пароль" required><br><br>
        <button type="submit">Войти</button>
    </form>
    <p>Тестовые данные: user@test.com / qwerty123</p>
    """.format(client_id, redirect_uri, state or ""))

@app.post("/auth")
async def auth(
    email: str = Form(...),
    password: str = Form(...),
    client_id: str = Form(...),
    redirect_uri: str = Form(...),
    state: Optional[str] = Form(None)
):
    user = USERS_DB.get(email)
    if not user or not verify_password(password, user["password"]):
        return HTMLResponse("<h2>Ошибка входа</h2><p>Неверный email или пароль</p>", 400)
    
    code = str(uuid.uuid4())
    auth_codes[code] = {"email": email, "client_id": client_id, "used": False}
    
    redirect_url = f"{redirect_uri}?code={code}"
    if state:
        redirect_url += f"&state={state}"
    return RedirectResponse(redirect_url, 302)

@app.post("/token")
async def token(request: Request):
    body = await request.json()
    code = body.get("code")
    client_id = body.get("client_id")
    
    code_data = auth_codes.get(code)
    if not code_data or code_data.get("used"):
        raise HTTPException(400, "Invalid code")
    if code_data["client_id"] != client_id:
        raise HTTPException(400, "Client mismatch")
    
    auth_codes[code]["used"] = True
    access_token = create_jwt(code_data["email"])
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@app.get("/protected")
async def protected(request: Request):
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(401, "Missing token")
    payload = decode_jwt(auth.split(" ")[1])
    return {"message": f"Hello {payload['sub']}", "user": payload}

# ---------- ЗАПУСК ----------
if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)