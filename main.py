import uuid
import jwt
import hashlib
import datetime
import os
from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict
import uvicorn

# --- КОНФИГУРАЦИЯ ---
SECRET_KEY = os.getenv("SECRET_KEY", "your-super-secret-key-change-it")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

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
app = FastAPI(title="REIDIT ID API", docs_url="/docs", redoc_url="/redoc")

# --- CORS (разрешено всем) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CSS СТИЛИ ДЛЯ СТРАНИЦ ---
CSS_STYLES = """
<style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 20px;
    }
    .container {
        background: white;
        border-radius: 24px;
        box-shadow: 0 20px 60px rgba(0,0,0,0.5);
        width: 100%;
        max-width: 440px;
        padding: 48px 40px;
        animation: slideUp 0.5s ease-out;
    }
    @keyframes slideUp {
        from { opacity: 0; transform: translateY(30px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .brand { text-align: center; margin-bottom: 32px; }
    .brand-logo { font-size: 56px; display: block; }
    .brand-name {
        font-size: 32px;
        font-weight: 900;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: 1px;
    }
    .brand-sub { font-size: 14px; color: #888; margin-top: 6px; letter-spacing: 2px; }
    .brand-sub span {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 600;
    }
    .tabs {
        display: flex;
        gap: 8px;
        margin-bottom: 28px;
        background: #f0f0f0;
        padding: 4px;
        border-radius: 12px;
    }
    .tab-btn {
        flex: 1;
        padding: 10px;
        border: none;
        background: transparent;
        border-radius: 10px;
        font-size: 15px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s;
        color: #666;
    }
    .tab-btn.active {
        background: white;
        color: #667eea;
        box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
    }
    .tab-btn:hover { color: #667eea; }
    .form-group { margin-bottom: 20px; }
    .form-group label {
        display: block;
        font-size: 14px;
        font-weight: 600;
        color: #333;
        margin-bottom: 6px;
    }
    .form-group input {
        width: 100%;
        padding: 12px 16px;
        border: 2px solid #e0e0e0;
        border-radius: 12px;
        font-size: 15px;
        transition: all 0.3s;
        background: #fafafa;
    }
    .form-group input:focus {
        outline: none;
        border-color: #667eea;
        background: white;
        box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
    }
    .btn-submit {
        width: 100%;
        padding: 14px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        font-size: 16px;
        font-weight: 700;
        cursor: pointer;
        transition: all 0.3s;
        margin-top: 8px;
    }
    .btn-submit:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
    }
    .message {
        padding: 12px 16px;
        border-radius: 12px;
        margin-bottom: 16px;
        font-size: 14px;
        display: none;
    }
    .message.error {
        display: block;
        background: #fee;
        color: #c0392b;
        border: 1px solid #f5c6cb;
    }
    .hidden { display: none !important; }
    .footer-text {
        text-align: center;
        margin-top: 20px;
        font-size: 12px;
        color: #ccc;
        border-top: 1px solid #eee;
        padding-top: 16px;
    }
    @media (max-width: 480px) {
        .container { padding: 32px 20px; }
        .brand-name { font-size: 26px; }
    }
</style>
"""

# --- HTML СТРАНИЦА ВХОДА ---
def get_login_html(client_id: str, redirect_uri: str, state: Optional[str] = None):
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>REIDIT ID</title>
        {CSS_STYLES}
    </head>
    <body>
        <div class="container">
            <div class="brand">
                <span class="brand-logo">🔐</span>
                <div class="brand-name">REIDIT ID</div>
                <div class="brand-sub">Единая <span>авторизация</span></div>
            </div>
            
            <div class="tabs">
                <button class="tab-btn active" onclick="switchTab('login')">Вход</button>
                <button class="tab-btn" onclick="switchTab('register')">Регистрация</button>
            </div>
            
            <div id="message" class="message"></div>
            
            <form id="login-form" action="/auth" method="post" onsubmit="return validateLogin()">
                <input type="hidden" name="client_id" value="{client_id}">
                <input type="hidden" name="redirect_uri" value="{redirect_uri}">
                <input type="hidden" name="state" value="{state or ''}">
                <input type="hidden" name="action" value="login">
                
                <div class="form-group">
                    <label>📧 Email</label>
                    <input type="email" id="login-email" name="email" required placeholder="user@example.com">
                </div>
                <div class="form-group">
                    <label>🔒 Пароль</label>
                    <input type="password" id="login-password" name="password" required placeholder="••••••••">
                </div>
                <button type="submit" class="btn-submit">Войти</button>
            </form>
            
            <form id="register-form" action="/auth" method="post" class="hidden" onsubmit="return validateRegister()">
                <input type="hidden" name="client_id" value="{client_id}">
                <input type="hidden" name="redirect_uri" value="{redirect_uri}">
                <input type="hidden" name="state" value="{state or ''}">
                <input type="hidden" name="action" value="register">
                
                <div class="form-group">
                    <label>👤 Имя</label>
                    <input type="text" id="reg-name" name="name" required placeholder="Анна">
                </div>
                <div class="form-group">
                    <label>👤 Username</label>
                    <input type="text" id="reg-username" name="username" required placeholder="anna_2024">
                </div>
                <div class="form-group">
                    <label>📧 Email</label>
                    <input type="email" id="reg-email" name="email" required placeholder="anna@example.com">
                </div>
                <div class="form-group">
                    <label>🔒 Пароль</label>
                    <input type="password" id="reg-password" name="password" required placeholder="минимум 6 символов" minlength="6">
                </div>
                <div class="form-group">
                    <label>🔒 Подтвердите пароль</label>
                    <input type="password" id="reg-password2" required placeholder="повторите пароль">
                </div>
                <button type="submit" class="btn-submit">Создать аккаунт</button>
            </form>
            
            <div class="footer-text">
                REIDIT ID © 2024 — Все права защищены
            </div>
        </div>
        
        <script>
            function switchTab(tab) {{
                const loginForm = document.getElementById('login-form');
                const registerForm = document.getElementById('register-form');
                const tabs = document.querySelectorAll('.tab-btn');
                const msg = document.getElementById('message');
                msg.className = 'message';
                msg.textContent = '';
                
                if (tab === 'login') {{
                    loginForm.classList.remove('hidden');
                    registerForm.classList.add('hidden');
                    tabs[0].classList.add('active');
                    tabs[1].classList.remove('active');
                }} else {{
                    loginForm.classList.add('hidden');
                    registerForm.classList.remove('hidden');
                    tabs[1].classList.add('active');
                    tabs[0].classList.remove('active');
                }}
            }}
            
            function showMessage(text, type) {{
                const msg = document.getElementById('message');
                msg.textContent = text;
                msg.className = 'message ' + type;
            }}
            
            function validateLogin() {{
                const email = document.getElementById('login-email').value;
                const password = document.getElementById('login-password').value;
                if (!email || !password) {{
                    showMessage('Заполните все поля!', 'error');
                    return false;
                }}
                return true;
            }}
            
            function validateRegister() {{
                const name = document.getElementById('reg-name').value;
                const username = document.getElementById('reg-username').value;
                const email = document.getElementById('reg-email').value;
                const password = document.getElementById('reg-password').value;
                const password2 = document.getElementById('reg-password2').value;
                
                if (!name || !username || !email || !password) {{
                    showMessage('Заполните все поля!', 'error');
                    return false;
                }}
                if (password.length < 6) {{
                    showMessage('Пароль должен быть минимум 6 символов!', 'error');
                    return false;
                }}
                if (password !== password2) {{
                    showMessage('Пароли не совпадают!', 'error');
                    return false;
                }}
                return true;
            }}
        </script>
    </body>
    </html>
    """

# --- ЭНДПОИНТЫ ---

@app.get("/")
async def root():
    """Перенаправление на страницу входа (для удобства)"""
    return RedirectResponse(url="/login?client_id=test&redirect_uri=https://redit-id.onrender.com/callback")

@app.get("/login")
async def login_page(client_id: str, redirect_uri: str, state: Optional[str] = None):
    return HTMLResponse(content=get_login_html(client_id, redirect_uri, state))

@app.post("/auth")
async def authenticate(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    client_id: str = Form(...),
    redirect_uri: str = Form(...),
    action: str = Form("login"),
    name: Optional[str] = Form(None),
    username: Optional[str] = Form(None),
    state: Optional[str] = Form(None)
):
    if action == "register":
        if email in USERS_DB:
            return HTMLResponse(
                content=f"""
                <html><head><title>REIDIT ID - Ошибка</title>{CSS_STYLES}</head>
                <body>
                    <div class="container" style="text-align:center;">
                        <div style="font-size:48px;margin-bottom:16px;">❌</div>
                        <h2>Пользователь уже существует</h2>
                        <p>Email <strong>{email}</strong> уже зарегистрирован</p>
                        <br>
                        <a href="/login?client_id={client_id}&redirect_uri={redirect_uri}" style="color:#667eea;font-weight:600;">↩️ Вернуться назад</a>
                    </div>
                </body>
                </html>
                """,
                status_code=400
            )
        
        for user_data in USERS_DB.values():
            if user_data.get("username") == username:
                return HTMLResponse(
                    content=f"""
                    <html><head><title>REIDIT ID - Ошибка</title>{CSS_STYLES}</head>
                    <body>
                        <div class="container" style="text-align:center;">
                            <div style="font-size:48px;margin-bottom:16px;">❌</div>
                            <h2>Username занят</h2>
                            <p>Username <strong>@{username}</strong> уже используется</p>
                            <br>
                            <a href="/login?client_id={client_id}&redirect_uri={redirect_uri}" style="color:#667eea;font-weight:600;">↩️ Вернуться назад</a>
                        </div>
                    </body>
                    </html>
                    """,
                    status_code=400
                )
        
        USERS_DB[email] = {
            "password": hashlib.sha256(password.encode()).hexdigest(),
            "name": name or email.split("@")[0],
            "username": username or email.split("@")[0],
            "avatar": "👤",
            "registered_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        }
    
    user = USERS_DB.get(email)
    if not user or not verify_password(password, user["password"]):
        return HTMLResponse(
            content=f"""
            <html><head><title>REIDIT ID - Ошибка</title>{CSS_STYLES}</head>
            <body>
                <div class="container" style="text-align:center;">
                    <div style="font-size:48px;margin-bottom:16px;">🔐</div>
                    <h2>Неверный email или пароль</h2>
                    <p>Пожалуйста, проверьте данные или <a href="/login?client_id={client_id}&redirect_uri={redirect_uri}" style="color:#667eea;font-weight:600;">зарегистрируйтесь</a></p>
                    <br>
                    <a href="/login?client_id={client_id}&redirect_uri={redirect_uri}" style="color:#667eea;font-weight:600;">↩️ Попробовать снова</a>
                </div>
            </body>
            </html>
            """,
            status_code=400
        )
    
    code = str(uuid.uuid4())
    auth_codes[code] = {
        "email": email,
        "client_id": client_id,
        "used": False,
        "created_at": datetime.datetime.now().isoformat()
    }
    
    redirect_url = f"{redirect_uri}?code={code}"
    if state:
        redirect_url += f"&state={state}"
    
    return RedirectResponse(url=redirect_url)

@app.get("/callback")
async def callback(code: str, state: Optional[str] = None):
    code_data = auth_codes.get(code)
    if not code_data:
        return HTMLResponse("<h2>❌ Неверный код</h2>", status_code=400)
    
    user = USERS_DB.get(code_data["email"], {})
    
    return HTMLResponse(f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>REIDIT ID - Успешно</title>
        {CSS_STYLES}
    </head>
    <body>
        <div class="container">
            <div class="brand">
                <span class="brand-logo">✅</span>
                <div class="brand-name">REIDIT ID</div>
                <div class="brand-sub">Успешная <span>авторизация</span></div>
            </div>
            
            <div style="text-align:center;padding:16px 0;background:#f8f9fa;border-radius:12px;margin-bottom:20px;">
                <div style="font-size:48px;">{user.get('avatar', '👤')}</div>
                <h3 style="margin:8px 0 4px;">{user.get('name', 'Пользователь')}</h3>
                <p style="color:#888;font-size:14px;">@{user.get('username', 'user')}</p>
                <p style="color:#aaa;font-size:12px;margin-top:4px;">Зарегистрирован: {user.get('registered_at', '—')}</p>
            </div>
            
            <div style="background:#f0f4ff;padding:16px;border-radius:12px;margin-bottom:20px;">
                <p style="font-size:13px;color:#666;margin-bottom:8px;">🔑 Ваш код авторизации:</p>
                <code style="background:#fff;padding:12px;border-radius:8px;display:block;word-break:break-all;font-size:13px;border:1px solid #e0e0e0;">
                    {code}
                </code>
            </div>
            
            <div style="background:#e8f5e9;padding:16px;border-radius:12px;margin-bottom:20px;">
                <p style="font-size:13px;color:#2e7d32;margin:0;">
                    💡 Обменяйте этот код на токен через POST запрос к <code style="background:#c8e6c9;padding:2px 8px;border-radius:4px;">/token</code>
                </p>
            </div>
            
            <button onclick="copyCode()" class="btn-submit" style="margin-bottom:12px;">📋 Скопировать код</button>
            <a href="/login?client_id=test&redirect_uri=https://redit-id.onrender.com/callback" style="display:block;text-align:center;color:#667eea;text-decoration:none;font-weight:600;">↩️ Вернуться на страницу входа</a>
            
            <div class="footer-text">
                REIDIT ID © 2024 — Все права защищены
            </div>
        </div>
        
        <script>
            function copyCode() {{
                const code = '{code}';
                navigator.clipboard.writeText(code).then(() => {{
                    const btn = document.querySelector('.btn-submit');
                    btn.textContent = '✅ Скопировано!';
                    setTimeout(() => {{
                        btn.textContent = '📋 Скопировать код';
                    }}, 2000);
                }});
            }}
        </script>
    </body>
    </html>
    """)

@app.post("/token")
async def exchange_token(token_req: dict):
    code = token_req.get("code")
    client_id = token_req.get("client_id")
    
    if not code or not client_id:
        raise HTTPException(status_code=400, detail="code and client_id required")
    
    code_data = auth_codes.get(code)
    if not code_data:
        raise HTTPException(status_code=400, detail="Invalid code")
    if code_data.get("used"):
        raise HTTPException(status_code=400, detail="Code already used")
    if code_data.get("client_id") != client_id:
        raise HTTPException(status_code=400, detail="Client mismatch")
    
    auth_codes[code]["used"] = True
    access_token = create_jwt_token(code_data["email"])
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": {
            "email": code_data["email"],
            "name": USERS_DB[code_data["email"]].get("name"),
            "username": USERS_DB[code_data["email"]].get("username"),
            "avatar": USERS_DB[code_data["email"]].get("avatar", "👤")
        }
    }

@app.get("/protected")
async def protected_route(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    
    token = auth_header.split(" ")[1]
    payload = decode_jwt_token(token)
    user = USERS_DB.get(payload["sub"], {})
    
    return {
        "message": f"👋 Привет, {user.get('name', payload['sub'])}!",
        "user": {
            "email": payload["sub"],
            "name": user.get("name"),
            "username": user.get("username"),
            "avatar": user.get("avatar", "👤")
        }
    }

@app.get("/userinfo")
async def userinfo(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    
    token = auth_header.split(" ")[1]
    payload = decode_jwt_token(token)
    user = USERS_DB.get(payload["sub"], {})
    
    return {
        "email": payload["sub"],
        "name": user.get("name"),
        "username": user.get("username"),
        "avatar": user.get("avatar", "👤"),
        "registered_at": user.get("registered_at")
    }

@app.get("/widget")
async def widget():
    """Виджет для вставки на любой сайт"""
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>REIDIT ID - Виджет входа</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: transparent;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
            }
            .redit-widget {
                background: white;
                border-radius: 16px;
                padding: 24px;
                width: 320px;
                box-shadow: 0 8px 30px rgba(0,0,0,0.12);
                text-align: center;
            }
            .redit-widget .logo {
                font-size: 40px;
                margin-bottom: 8px;
            }
            .redit-widget h2 {
                font-size: 20px;
                font-weight: 800;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 4px;
            }
            .redit-widget p {
                color: #888;
                font-size: 13px;
                margin-bottom: 16px;
            }
            .redit-widget .btn {
                display: inline-block;
                padding: 10px 24px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                text-decoration: none;
                transition: all 0.3s;
            }
            .redit-widget .btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
            }
            .redit-widget .footer {
                margin-top: 12px;
                font-size: 11px;
                color: #ccc;
            }
        </style>
    </head>
    <body>
        <div class="redit-widget">
            <div class="logo">🔐</div>
            <h2>REIDIT ID</h2>
            <p>Единая авторизация для ваших сервисов</p>
            <a href="/login?client_id=test&redirect_uri=https://redit-id.onrender.com/callback" class="btn">Войти через REIDIT ID</a>
            <div class="footer">REIDIT ID © 2024</div>
        </div>
    </body>
    </html>
    """)

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def verify_password(plain_password, hashed_password):
    return hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password

def create_jwt_token(email: str) -> str:
    payload = {
        "sub": email,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_jwt_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)