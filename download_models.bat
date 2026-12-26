@echo off
setlocal
cd /d "%~dp0"

set "PY=ComfyUI\.venv\Scripts\python.exe"
if exist "python_embeded\python.exe" set "PY=python_embeded\python.exe"

if not exist "%PY%" (
    echo Python runtime not found. Please run install_env.bat first.
    pause
    exit /b 1
)

echo Download SeedVR2 3B INT8 + VOSR2 1.4B models (~10.7 GB total).
echo Pass --mirror to use https://hf-mirror.com
"%PY%" scripts\download_models.py %*
pause
