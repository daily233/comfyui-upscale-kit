@echo off
setlocal
cd /d "%~dp0"

if exist "python_embeded\python.exe" (
    echo Starting ComfyUI with embedded Python...
    "python_embeded\python.exe" -s ComfyUI\main.py --windows-standalone-build --auto-launch %*
) else if exist "ComfyUI\.venv\Scripts\python.exe" (
    echo Starting ComfyUI with local venv...
    "ComfyUI\.venv\Scripts\python.exe" ComfyUI\main.py --auto-launch %*
) else (
    echo Python environment not found. Please run install_env.bat first.
)
pause
