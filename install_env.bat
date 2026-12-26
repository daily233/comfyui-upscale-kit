@echo off
setlocal
cd /d "%~dp0"

echo [1/4] Checking uv...
where uv >nul 2>nul
if errorlevel 1 (
    echo Installing uv...
    powershell -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    set "PATH=%USERPROFILE%\.local\bin;%PATH%"
)

echo [2/4] Cloning ComfyUI and ComfyUI-VOSR2...
if not exist "ComfyUI\.git" (
    git clone --depth 1 https://github.com/Comfy-Org/ComfyUI.git ComfyUI
)
if not exist "ComfyUI\custom_nodes\ComfyUI-VOSR2\.git" (
    git clone --depth 1 https://github.com/ylchen333/ComfyUI-VOSR2.git ComfyUI\custom_nodes\ComfyUI-VOSR2
)

echo [3/4] Creating Python 3.12 venv and installing PyTorch CUDA 12.8 + dependencies...
if not exist "ComfyUI\.venv\Scripts\python.exe" (
    uv venv ComfyUI\.venv --python 3.12
)
uv pip install --python ComfyUI\.venv\Scripts\python.exe torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
uv pip install --python ComfyUI\.venv\Scripts\python.exe -r ComfyUI\requirements.txt -r ComfyUI\custom_nodes\ComfyUI-VOSR2\requirements.txt huggingface_hub hf_transfer

echo [4/4] Installing ready-to-use workflows and enabling Nodes 2.0 (for ImageCompare)...
if not exist "ComfyUI\user\default\workflows" mkdir "ComfyUI\user\default\workflows"
copy /Y "workflows\*.json" "ComfyUI\user\default\workflows\" >nul
if not exist "ComfyUI\user\default\comfy.settings.json" (
    echo {"Comfy.VueNodes.Enabled": true}> "ComfyUI\user\default\comfy.settings.json"
)

echo.
echo Environment ready! Next: run download_models.bat, then start_comfyui.bat.
pause
