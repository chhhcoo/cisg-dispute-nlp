@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "VENV=.venv\Scripts\python.exe"
if exist "%VENV%" goto check
echo Creating a project environment...

if exist "D:\anaconda3\envs\py311env\python.exe" goto anaconda
py -3.11 -V >nul 2>&1
if not errorlevel 1 goto py311
py -3 -V >nul 2>&1
if not errorlevel 1 goto anypy
python -m venv .venv
goto check
:anaconda
"D:\anaconda3\envs\py311env\python.exe" -m venv .venv
goto check
:py311
py -3.11 -m venv .venv
goto check
:anypy
py -3 -m venv .venv
:check
if not exist "%VENV%" goto fail
"%VENV%" -c "import sys;assert sys.version_info>=(3,10)" >nul 2>&1
if errorlevel 1 goto fail
"%VENV%" -W ignore -c "import requests, streamlit, pypdf, docx, yaml, jieba;assert streamlit.__version__=='1.68.0'" >nul 2>&1
if not errorlevel 1 goto open
echo Installing packages for the first run. Internet access is required.
"%VENV%" -m pip install --disable-pip-version-check -r requirements-app.txt
if errorlevel 1 goto fail
:open
if /i "%~1"=="--check" goto selftest
"%VENV%" -c "from urllib.request import urlopen;assert urlopen('http://127.0.0.1:8527/_stcore/health', timeout=1).read().strip()==b'ok'" >nul 2>&1
if errorlevel 1 goto serve
start "" "http://127.0.0.1:8527"
exit /b 0
:serve
echo Opening the CISG app on http://127.0.0.1:8527
echo Keep this window open. Press Ctrl+C to stop.
"%VENV%" -m streamlit run src/app/app.py --server.address 127.0.0.1 --server.port 8527 --server.headless false --browser.serverAddress 127.0.0.1
if errorlevel 1 goto fail
exit /b 0
:selftest
"%VENV%" -c "from src.app.components.case_page import analyze,SAMPLES;print('Ready:',analyze(SAMPLES[0][-1],'aligned')['results'][0]['case_id'])"
exit /b %errorlevel%
:fail
echo Could not start. Check Python 3.11, internet access, and the error shown above.
if /i not "%~1"=="--check" pause
exit /b 1
