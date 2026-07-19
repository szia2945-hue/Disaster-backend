@echo off
cd /d "%~dp0"
call .venv-ai\Scripts\activate.bat
python app.py
pause