#!/usr/bin/env bash
# 移除 install.sh 安裝的內容
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/apple-to-compatibility"
BIN_LINK="$HOME/.local/bin/apple-to-compatibility"
DESKTOP_FILE="$DATA_HOME/applications/apple-to-compatibility.desktop"
removed=0

if [[ -L "$BIN_LINK" && "$(readlink -- "$BIN_LINK")" == "$APP_DIR/app/apple_to_compatibility" ]]; then
    rm -f -- "$BIN_LINK"
    removed=1
fi
if [[ -f "$DESKTOP_FILE" ]] && grep -qx 'X-Installed-By=install.sh' "$DESKTOP_FILE"; then
    rm -f -- "$DESKTOP_FILE"
    removed=1
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
    fi
fi
if [[ -f "$APP_DIR/.installed-by-install-sh" ]]; then
    rm -rf -- "$APP_DIR"
    removed=1
fi

if [[ "$removed" -eq 1 ]]; then
    echo "已解除安裝。"
else
    echo "找不到由 install.sh 安裝的內容，沒有刪除任何檔案。"
fi
