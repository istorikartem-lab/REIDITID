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

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ГЛАВНАЯ СТРАНИЦА С КОНСТРУКТОРОМ КНОПКИ ---
@app.get("/")
async def home():
    return HTMLResponse("""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>REIDIT ID — Добавь кнопку входа на свой сайт</title>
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
            max-width: 700px;
            width: 100%;
            padding: 48px 40px;
        }
        .header {
            text-align: center;
            margin-bottom: 32px;
        }
        .header .logo {
            font-size: 56px;
            display: block;
        }
        .header h1 {
            font-size: 32px;
            font-weight: 900;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .header p {
            color: #888;
            margin-top: 8px;
            font-size: 16px;
        }
        .step {
            background: #f8f9fa;
            border-radius: 16px;
            padding: 20px 24px;
            margin-bottom: 16px;
            border-left: 4px solid #667eea;
        }
        .step h3 {
            color: #333;
            font-size: 16px;
            margin-bottom: 8px;
        }
        .step code {
            background: #e9ecef;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 14px;
            color: #333;
        }
        .step .copy-btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 4px 12px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 12px;
            margin-left: 8px;
        }
        .step .copy-btn:hover {
            background: #5a6fd6;
        }
        .preview {
            background: #1a1a2e;
            border-radius: 12px;
            padding: 24px;
            text-align: center;
            margin: 20px 0;
        }
        .preview .btn {
            display: inline-block;
            padding: 12px 28px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            transition: all 0.3s;
        }
        .preview .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
        }
        .preview .btn:active {
            transform: translateY(0);
        }
        .footer {
            text-align: center;
            margin-top: 24px;
            font-size: 13px;
            color: #ccc;
            border-top: 1px solid #eee;
            padding-top: 16px;
        }
        .tabs {
            display: flex;
            gap: 8px;
            margin-bottom: 20px;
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
            font-size: 14px;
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
        .tab-content {
            display: none;
        }
        .tab-content.active {
            display: block;
        }
        textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 12px;
            font-family: 'Courier New', monospace;
            font-size: 13px;
            background: #fafafa;
            resize: vertical;
            min-height: 80px;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        .label {
            font-size: 14px;
            font-weight: 600;
            color: #333;
            margin-bottom: 6px;
            display: block;
        }
        .input-group {
            margin-bottom: 16px;
        }
        .input-group input {
            width: 100%;
            padding: 10px 14px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 14px;
            background: #fafafa;
        }
        .input-group input:focus {
            outline: none;
            border-color: #667eea;
        }
        @media (max-width: 480px) {
            .container { padding: 24px 16px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <span class="logo">🔐</span>
            <h1>REIDIT ID</h1>
            <p>Добавь кнопку входа на свой сайт за 1 минуту</p>
        </div>

        <div class="tabs">
            <button class="tab-btn active" onclick="switchTab('html')">HTML</button>
            <button class="tab-btn" onclick="switchTab('iframe')">Iframe</button>
            <button class="tab-btn" onclick="switchTab('js')">JavaScript</button>
        </div>

        <!-- HTML -->
        <div id="tab-html" class="tab-content active">
            <div class="step">
                <h3>📌 Шаг 1: Скопируй код</h3>
                <textarea id="html-code" readonly><a href="https://redit-id.onrender.com/login?client_id=test&redirect_uri=https://redit-id.onrender.com/callback" 
   style="display:inline-block;padding:12px 28px;background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;border-radius:10px;text-decoration:none;font-weight:600;font-size:16px;transition:all 0.3s;box-shadow:0 4px 15px rgba(102,126,234,0.3);">
   🔐 Войти через REIDIT ID
</a></textarea>
                <button class="copy-btn" onclick="copyCode('html-code')">📋 Копировать</button>
            </div>
            <div class="step">
                <h3>📌 Шаг 2: Вставь код в свой сайт</h3>
                <p style="color:#666;font-size:14px;">Вставь код туда, где хочешь видеть кнопку входа.</p>
            </div>
        </div>

        <!-- Iframe -->
        <div id="tab-iframe" class="tab-content">
            <div class="step">
                <h3>📌 Шаг 1: Скопируй код</h3>
                <textarea id="iframe-code" readonly><iframe src="https://redit-id.onrender.com/widget" 
        style="border:none;width:100%;max-width:350px;height:280px;border-radius:16px;">
</iframe></textarea>
                <button class="copy-btn" onclick="copyCode('iframe-code')">📋 Копировать</button>
            </div>
            <div class="step">
                <h3>📌 Шаг 2: Вставь код в свой сайт</h3>
                <p style="color:#666;font-size:14px;">Вставь код туда, где хочешь видеть виджет входа.</p>
            </div>
        </div>

        <!-- JavaScript -->
        <div id="tab-js" class="tab-content">
            <div class="step">
                <h3>📌 Шаг 1: Настрой параметры</h3>
                <div class="input-group">
                    <label class="label">🌐 URL твоего сайта (куда вернуть пользователя)</label>
                    <input id="redirect-input" type="text" placeholder="https://твой-сайт.com/callback" value="https://redit-id.onrender.com/callback">
                </div>
            </div>
            <div class="step">
                <h3>📌 Шаг 2: Скопируй код</h3>
                <textarea id="js-code" readonly></textarea>
                <button class="copy-btn" onclick="copyCode('js-code')">📋 Копировать</button>
            </div>
        </div>

        <!-- Превью -->
        <div class="preview">
            <a href="https://redit-id.onrender.com/login?client_id=test&redirect_uri=https://redit-id.onrender.com/callback" 
               class="btn" target="_blank">
               🔐 Войти через REIDIT ID
            </a>
            <p style="color:#888;font-size:13px;margin-top:12px;">👆 Нажми, чтобы проверить</p>
        </div>

        <!-- Документация -->
        <div style="background:#f0f4ff;border-radius:12px;padding:16px;margin-top:16px;">
            <p style="font-size:13px;color:#555;">
                📖 <strong>API для разработчиков:</strong> 
                <a href="/docs" style="color:#667eea;text-decoration:none;font-weight:600;">/docs</a> · 
                <a href="/protected" style="color:#667eea;text-decoration:none;font-weight:600;">/protected</a> · 
                <a href="/userinfo" style="color:#667eea;text-decoration:none;font-weight:600;">/userinfo</a>
            </p>
            <p style="font-size:12px;color:#888;margin-top:4px;">
                🔑 Тестовый вход: user@test.com / qwerty123
            </p>
        </div>

        <div class="footer">
            REIDIT ID © 2024 — Единая авторизация для всех
        </div>
    </div>

    <script>
        function switchTab(tab) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.getElementById('tab-' + tab).classList.add('active');
            document.querySelector(`.tab-btn[onclick="switchTab('${tab}')"]`).classList.add('active');
            if (tab === 'js') updateJsCode();
        }

        function updateJsCode() {
            const redirect = document.getElementById('redirect-input').value || 'https://redit-id.onrender.com/callback';
            const code = `<!-- Кнопка -->
<button onclick="loginWithRedit()" 
        style="padding:12px 28px;background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;border:none;border-radius:10px;cursor:pointer;font-weight:600;font-size:16px;transition:all 0.3s;box-shadow:0 4px 15px rgba(102,126,234,0.3);">
   🔐 Войти через REIDIT ID
</button>

<script>
function loginWithRedit() {
    const redirectUri = encodeURIComponent('${redirect}');
    window.open(
        'https://redit-id.onrender.com/login?client_id=test&redirect_uri=' + redirectUri,
        'REIDIT ID',
        'width=450,height=600,scrollbars=yes'
    );
}
<\/script>`;
            document.getElementById('js-code').value = code;
        }

        function copyCode(id) {
            const textarea = document.getElementById(id);
            textarea.select();
            document.execCommand('copy');
            const btn = textarea.parentElement.querySelector('.copy-btn');
            const original = btn.textContent;
            btn.textContent = '✅ Скопировано!';
            setTimeout(() => btn.textContent = original, 2000);
        }

        document.getElementById('redirect-input').addEventListener('input', updateJsCode);
        updateJsCode();
    </script>
</body>
</html>
    """)

# --- СТРАНИЦА ВХОДА ---
@app.get("/login")
async def login_page(client_id: str, redirect_uri: str, state: Optional[str] = None):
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
    
    return HTMLResponse(f"""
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
    """)

# --- ОСТАЛЬНЫЕ ЭНДПОИНТЫ (AUTH, TOKEN, PROTECTED, USERINFO, CALLBACK, WIDGET) ---
# ... (они остаются те же, что были в прошлом коде)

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