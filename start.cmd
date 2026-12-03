@echo off
setlocal
title JobPilot AI - All-in-One Launcher

echo Starting JobPilot AI Backend (http://127.0.0.1:8000) and Frontend (http://localhost:3000)...
start "JobPilot Backend (8000)" cmd /k "cd /d "%~dp0backend" && .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "JobPilot Frontend (3000)" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"

echo.
echo Services launching:
echo   App:       http://localhost:3000
echo   Discovery: http://localhost:3000/discovery
echo   API Docs:  http://127.0.0.1:8000/api/docs
