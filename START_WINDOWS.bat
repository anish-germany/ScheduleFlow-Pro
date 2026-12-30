@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Install Python 3.12 from python.org and retry. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if errorlevel 1 (echo Install Python 3.12 and retry. & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Dependency installation failed. & pause & exit /b 1)
.venv\Scripts\python.exe -m streamlit run app.py
pause
