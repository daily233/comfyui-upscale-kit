# ComfyUI Image & Video Upscale Kit (SeedVR2 7B INT8 + VOSR2 1.4B)

一套开箱即用的 ComfyUI 图像与视频超分工作流与 Windows 云端打包方案，内置 **SeedVR2 7B INT8**（ComfyUI 原生节点，Tiled VAE + 自动时序分块防爆显存）与 **VOSR 2.0 1.4B**（`ComfyUI-VOSR2`，DiT/VAE 双分块）。

## 预置工作流 (`workflows/`)

### 图像放大
1. `01_Image_Upscale_SeedVR2_7B_Int8.json` — SeedVR2 7B INT8 图像放大（默认 4x，支持按倍数或指定目标分辨率，3D 国漫/人像/发丝与材质还原极佳）
2. `02_Image_Upscale_VOSR2_1.4B.json` — VOSR 2.0 1.4B 图像放大（默认 4x，文字/几何线条/细节锐利）
3. `03_Image_Upscale_Compare_SeedVR2_vs_VOSR2.json` — 单图双分支 A/B 滑动对比工作流

### 视频放大（原生支持保留原声音轨、原帧率与可选片段裁剪）
4. `04_Video_Upscale_SeedVR2_7B_Int8.json` — SeedVR2 7B INT8 视频放大（原生时序连贯不闪烁 + 自动时序分块防 16GB 爆显存）
5. `05_Video_Upscale_VOSR2_1.4B.json` — VOSR 2.0 1.4B 逐帧视频放大（速度更快，适合文字/建筑线条/静景动漫片段）

## 在新电脑上使用

### 方式 A：直接下载 GitHub Releases 便携整合包（推荐，免配 Python/CUDA）
1. 在本仓库 **Releases** 下载 `ComfyUI-Upscale-Portable-cu128-*.7z.001`（及后续分卷），用 7-Zip 解压。
2. 运行 `download_models.bat` 自动下载模型权重（共约 15.5 GB；国内加速可运行 `download_models.bat --mirror`）。
3. 双击 `start_comfyui.bat` 启动 ComfyUI，在左侧 **Workflows** 面板打开任意工作流即可。

### 方式 B：从仓库源码一键部署
```bat
git clone https://github.com/daily233/comfyui-upscale-kit.git
install_env.bat
download_models.bat
start_comfyui.bat
```

## 云端自动编译打包

推送 `v*` 标签（如 `git tag v1.0.0 && git push origin v1.0.0`），或在 GitHub Actions 页面手动触发 **Build & Package ComfyUI Upscale Portable**，即可自动构建：
- 轻量工具包 `ComfyUI-Upscale-Lite-Kit-*.zip`
- 完整免安装 Windows 便携版（内置 Python 3.12 + PyTorch CUDA 12.8 + ComfyUI + VOSR2）并按 1.8 GB 分卷发布到 GitHub Releases。
