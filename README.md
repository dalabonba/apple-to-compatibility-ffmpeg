# Apple 格式批次轉換通用格式工具

<img src=".github/img/icon.png" alt="描述文字" width="20%">

這是一個基於 `tkinter` 與 `FFmpeg` 的桌面 GUI 工具，用於將 Apple 影片格式批次轉換為更通用、兼容的 `H.264 + AAC` MP4 檔案。

## 開發目的
解決 Apple 影片格式於內嵌 PowerPoint 中時`無法正常嵌入`的問題。  
（對於已嵌入但無法正常顯示的媒體，請嘗試使用 PowerPoint 中的`最佳化媒體相容性`功能解決）

> [!NOTE]
> ## 📢揭露
> 本人是廢物，程式碼皆為LLM撰寫。

## 🖼️截圖
![alt text](.github/img/screenshot.png)

## ✨主要功能

- 加入多個影片檔案進行批次轉換，可直接拖放檔案或整個資料夾
- 逐檔、整體雙進度條顯示，並預估目前檔案的剩餘時間
- 轉檔速度選項：`ultrafast`、`medium`、`veryslow` (速度越快轉檔後體積越大)
- 畫質選項：高、標準、較小檔案
- 設定輸出檔案後綴與輸出資料夾
- iPhone HDR 影片自動轉換為一般螢幕色彩，避免畫面泛白
- 支援含「空間音訊」的 iPhone 影片（自動選用可解碼的音軌）
- 支援停止/取消目前轉檔工作，以及一鍵重試失敗或已取消的檔案
- 顯示每個檔案的狀態、耗時與輸出檔名
- 支援 Windows 與 Linux

## 🧑‍🏫使用說明

前往 [Releases 頁面](https://github.com/dalabonba/apple_to_compatibility_ffmpeg/releases) 下載已打包的版本。

### Windows

下載 `apple_to_compatibility-<版本>.zip`，解壓縮後執行 `apple_to_compatibility.exe`。

### Linux（x86_64，glibc 2.35 以上）

Ubuntu 22.04、Debian 12 或更新版本，下載 `.deb` 安裝（會一併安裝 `ffmpeg`）：

```bash
sudo apt install ./apple-to-compatibility_<版本>_amd64.deb
```

其他發行版下載 `.tar.xz`，解壓縮後在資料夾內執行（不需要 root，`ffmpeg` 請自行安裝）：

```bash
./install.sh
```

若要移除，執行同資料夾的 `./uninstall.sh`。

### 操作步驟

1. 點選「加入檔案」或直接把檔案、資料夾拖進視窗
2. 選擇轉檔速度與畫質
3. 選擇輸出後綴（或使用原檔名輸出）與輸出位置
4. 點選「開始全部轉換」開始批次轉換
5. 若要中斷，點選「停止」
6. 若要重跑失敗或已取消的檔案，點選「重試未完成」
7. 若要移除已加入的檔案，使用「移除選取」或「清空佇列」

> [!WARNING]
> ## ⚠️注意事項
>
> - 此程式依賴外部 `ffmpeg`，若系統找不到 `ffmpeg`，程式會顯示錯誤。
> - 於 cmd 或 PowerShell 執行以下指令確認系統是否有安裝`ffmpeg`
>    ```powershell
>    ffmpeg -version
>    ```
> - 若要安裝`ffmpeg`，Windows 請於 cmd 或 PowerShell 執行
>    ```powershell
>    winget install ffmpeg
>    ```
>    Ubuntu / Debian 執行
>    ```bash
>    sudo apt install ffmpeg
>    ```

## 🖨️輸出行為

- 預設輸出為 `MP4` 格式
- 影片編碼：`libx264`
- 色彩格式：`yuv420p`
- 音訊編碼：`aac`
- 輸出檔名會加上`後綴選項`再加上 `.mp4`
- 不會覆蓋任何既有檔案；檔名重複時會自動改為 `名稱 (1).mp4`
- 轉換成功才會產生輸出檔，取消或失敗不會留下不完整的影片

# 🧑‍💻開發者資訊

以下針對開發者與維護者，說明專案環境、依賴、檔案結構與執行方式。

## 專案概述

- 主程式：`apple_to_compatibility.py`
- 這是一個使用 tkinter 實現的桌面 GUI 應用，透過 `ffmpeg` 批次轉換 Apple 影片格式為兼容的 MP4。

## 開發環境

- Python 3.8+（建議使用最新穩定版本）
- Windows 或 Linux

## 依賴

- `tkinter`（Windows 版 Python 內建；Ubuntu / Debian 需執行 `sudo apt install python3-tk`）
- `tkinterdnd2`（拖放檔案功能，版本見 `requirements.txt`；未安裝時仍可用按鈕加入檔案）
- `ffmpeg` 與 `ffprobe` 可執行檔已安裝並加入系統 `PATH`

### 安裝套件

```bash
pip install -r requirements.txt
```

### 確認 ffmpeg

```bash
ffmpeg -version
```

## 本地執行

在專案目錄下執行：

```powershell
python apple_to_compatibility.py
```

## 檔案結構

- `apple_to_compatibility.py`：主程式，包含 GUI 與轉檔流程
- `tests/`：自動化測試（會實際呼叫 `ffmpeg`）
- `packaging/linux/`：Linux 打包與安裝腳本
- `.github/`：PyInstaller 設定與自動打包流程

## 測試

```bash
pip install -r requirements-dev.txt
python -m pytest tests
```

Linux 沒有桌面環境時，改用 `xvfb-run -a python -m pytest tests`。

## 打包與發佈

- 安裝包大小上限為 10 MB，超過時自動建置會失敗
- 每次推送都會自動測試、打包，並在 Ubuntu 22.04、24.04 與 Debian 12 實際安裝檢查
- 發佈新版：到 GitHub 的 **Actions → Build and Release → Run workflow**，選 `main` 並輸入版本（例如 `v1.2.0`）。全部檢查通過後才會建立標籤與 Release
- 也可以自行推送 `v*` 標籤來發佈
- 在本機打包 Linux 版（需要 `pyinstaller` 與 `dpkg-deb`），產物位於 `dist/`：

```bash
packaging/linux/build.sh v1.0.0
```

## 重要程式區塊

- `probe_media()`：以 `ffprobe` 讀取時長、軌道與 HDR 資訊
- `build_ffmpeg_command()`：組出 `ffmpeg` 指令
- `FFmpegWorker`：負責在背景執行 `ffmpeg`，並透過訊號回報進度與完成狀態
- `BatchConverterUI`：建立 GUI 介面、管理檔案佇列、更新進度與狀態顯示
- `_post()` / `_poll()`：背景執行緒透過佇列通知介面（tkinter 只能在主執行緒操作）

## 開發建議

- 若要調整轉檔參數，請修改 `build_ffmpeg_command()`
- 若要改進進度顯示，可優化 `FFmpegWorker._convert()` 的解析邏輯
