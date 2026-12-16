@echo off
title DB Access Governance System
color 0B
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
)
venv\Scripts\python.exe -m pip install -q -r requirements.txt
venv\Scripts\python.exe setup_database.py
venv\Scripts\python.exe app.py
pause
