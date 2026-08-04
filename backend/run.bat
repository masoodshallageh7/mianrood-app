@echo off
REM -----------------------------
REM Run Backend (FastAPI) on Windows
REM Fixed address behind nginx: 127.0.0.1:8000 (see nginx.conf: location /api/ and /ws)
REM -----------------------------

cd /d %~dp0

if not exist .venv (
    python -m venv .venv
)

call .venv\Scripts\activate.bat
pip install -r requirements.txt --quiet

if not exist .env (
    copy .env.example .env
    echo .env file created. Please replace JWT_SECRET_KEY with a random value.
    echo To generate one: python -c "import secrets; print(secrets.token_hex(32))"
    pause
)

start "Hybrid App Backend" cmd /k "call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
