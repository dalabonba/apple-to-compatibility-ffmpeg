#!/usr/bin/env bash
# 安裝到目前使用者的家目錄（不需要 root）
set -euo pipefail

SRC_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/apple-to-compatibility"
BIN_LINK="$HOME/.local/bin/apple-to-compatibility"
DESKTOP_FILE="$DATA_HOME/applications/apple-to-compatibility.desktop"
MARKER="$APP_DIR/.installed-by-install-sh"
EXE="$APP_DIR/app/apple_to_compatibility"

die() { echo "錯誤：$*" >&2; exit 1; }

[[ -x "$SRC_DIR/apple_to_compatibility/apple_to_compatibility" ]] \
    || die "找不到程式檔案，請在解壓縮後的資料夾中執行 install.sh。"

# 不覆蓋不是本腳本建立的東西
if [[ -e "$APP_DIR" && ! -f "$MARKER" ]]; then
    die "$APP_DIR 已存在且不是由本腳本安裝，請先移開。"
fi
if [[ -e "$BIN_LINK" || -L "$BIN_LINK" ]]; then
    [[ -L "$BIN_LINK" && "$(readlink -- "$BIN_LINK")" == "$EXE" ]] \
        || die "$BIN_LINK 已存在且不是由本腳本建立，請先移開。"
fi
if [[ -e "$DESKTOP_FILE" ]] && ! grep -qx 'X-Installed-By=install.sh' "$DESKTOP_FILE"; then
    die "$DESKTOP_FILE 已存在且不是由本腳本建立，請先移開。"
fi

rm -rf -- "$APP_DIR"
mkdir -p "$APP_DIR" "$HOME/.local/bin" "$DATA_HOME/applications"
touch "$MARKER"
cp -a "$SRC_DIR/apple_to_compatibility" "$APP_DIR/app"
install -m 644 "$SRC_DIR/icon.png" "$APP_DIR/icon.png"
install -m 755 "$SRC_DIR/uninstall.sh" "$APP_DIR/uninstall.sh"
ln -sfn "$EXE" "$BIN_LINK"

# 依 Desktop Entry 規格跳脫 Exec 路徑（引號內跳脫一次，字串值再跳脫一次）
bs='\'
exec_path="${EXE//"$bs"/"$bs$bs$bs$bs"}"
for ch in '"' '`' '$'; do
    exec_path="${exec_path//"$ch"/"$bs$bs$ch"}"
done
exec_path="${exec_path//%/%%}"

while IFS= read -r line; do
    case "$line" in
        Exec=*) printf 'Exec="%s"\n' "$exec_path" ;;
        Icon=*) printf 'Icon=%s\n' "${APP_DIR//"$bs"/"$bs$bs"}/icon.png" ;;
        *)      printf '%s\n' "$line" ;;
    esac
done < "$SRC_DIR/apple-to-compatibility.desktop" > "$DESKTOP_FILE"
echo 'X-Installed-By=install.sh' >> "$DESKTOP_FILE"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
fi

echo "安裝完成。可從應用程式選單啟動，或執行：$BIN_LINK"
echo "解除安裝請執行：$APP_DIR/uninstall.sh"
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) echo "提醒：$HOME/.local/bin 不在 PATH 中，重新登入後通常會自動加入。" ;;
esac
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
    echo "警告：找不到 ffmpeg／ffprobe，轉檔功能需要它。" >&2
    echo "      Ubuntu／Debian 可執行：sudo apt install ffmpeg" >&2
fi
