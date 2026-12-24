#!/usr/bin/env bash
# 用法：packaging/linux/build.sh <版本>   （例如 v1.2.0）
# 在 dist/ 產生 tar.xz 與 .deb。需要 PyInstaller、PyQt5 與 dpkg-deb。
set -euo pipefail

if [[ $# -ne 1 || -z "$1" ]]; then
    echo "用法：$0 <版本>" >&2
    exit 2
fi

umask 022
PYTHON="${PYTHON:-python3}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
cd -- "$ROOT_DIR"

# 檔名用版本：分支名稱中的 / 等字元換成 -
VERSION="${1//[^A-Za-z0-9._+~-]/-}"

# Debian 版本必須以數字開頭；分支名稱或 sha 轉成 0.0.0+xxx
DEB_VERSION="${VERSION#v}"
if [[ "$DEB_VERSION" =~ ^[0-9]+(\.|$) ]]; then
    DEB_VERSION="${DEB_VERSION//_/.}"
    DEB_VERSION="${DEB_VERSION//-/\~}"   # 1.0.0-rc1 要排在 1.0.0 之前
else
    DEB_VERSION="0.0.0+${VERSION//[^A-Za-z0-9.+~]/.}"
fi

"$PYTHON" -m PyInstaller --noconfirm --clean .github/apple_to_compatibility.spec

APP_DIST="dist/apple_to_compatibility"
[[ -x "$APP_DIST/apple_to_compatibility" ]] || { echo "找不到 PyInstaller 產物" >&2; exit 1; }

STAGE="$(mktemp -d)"
trap 'rm -rf -- "$STAGE"' EXIT
chmod 755 "$STAGE"

# ---- tar.xz ----
TAR_NAME="apple_to_compatibility-${VERSION}-linux-x86_64"
TAR_ROOT="$STAGE/$TAR_NAME"
mkdir -p "$TAR_ROOT"
cp -a "$APP_DIST" "$TAR_ROOT/apple_to_compatibility"
install -m 755 -t "$TAR_ROOT" "$SCRIPT_DIR/install.sh" "$SCRIPT_DIR/uninstall.sh"
install -m 644 .github/img/icon.png "$TAR_ROOT/icon.png"
install -m 644 -t "$TAR_ROOT" "$SCRIPT_DIR/apple-to-compatibility.desktop"
tar --owner=0 --group=0 --numeric-owner -C "$STAGE" -cJf "dist/$TAR_NAME.tar.xz" "$TAR_NAME"

# ---- deb ----
DEB_ROOT="$STAGE/deb"
mkdir -p "$DEB_ROOT/DEBIAN" "$DEB_ROOT/opt" "$DEB_ROOT/usr/bin" \
    "$DEB_ROOT/usr/share/applications" "$DEB_ROOT/usr/share/pixmaps"
cp -a "$APP_DIST" "$DEB_ROOT/opt/apple-to-compatibility"
chmod -R u=rwX,go=rX "$DEB_ROOT/opt/apple-to-compatibility"
ln -s /opt/apple-to-compatibility/apple_to_compatibility "$DEB_ROOT/usr/bin/apple-to-compatibility"
install -m 644 -t "$DEB_ROOT/usr/share/applications" "$SCRIPT_DIR/apple-to-compatibility.desktop"
install -m 644 .github/img/icon.png "$DEB_ROOT/usr/share/pixmaps/apple-to-compatibility.png"

# 最低 glibc 版本依實際產物決定（在 ubuntu:22.04 建置即為 2.35 以下）
GLIBC_MIN="$({ find "$APP_DIST" -type f -exec objdump -T {} + 2>/dev/null || true; } \
    | grep -oE 'GLIBC_[0-9]+\.[0-9]+' | cut -d_ -f2 | sort -uV | tail -n 1)"
[[ -n "$GLIBC_MIN" ]] || { echo "無法判斷 glibc 版本（需要 binutils 的 objdump）" >&2; exit 1; }

# PyInstaller 不打包 glibc 與 GL／EGL／xcb 核心／wayland 函式庫，需由系統提供
DEPENDS="ffmpeg, libc6 (>= $GLIBC_MIN), libgl1, libegl1, libxcb1"
DEPENDS+=", libwayland-client0, libwayland-cursor0, libwayland-egl1"

INSTALLED_SIZE="$(du -sk --exclude=DEBIAN "$DEB_ROOT" | cut -f1)"
cat > "$DEB_ROOT/DEBIAN/control" <<CONTROL
Package: apple-to-compatibility
Version: $DEB_VERSION
Section: video
Priority: optional
Architecture: amd64
Installed-Size: $INSTALLED_SIZE
Depends: $DEPENDS
Maintainer: apple-to-compatibility maintainers <noreply@example.invalid>
Description: Batch video converter for Apple compatibility
 PyQt5 front end for FFmpeg that batch converts videos.
CONTROL

DEB_FILE="dist/apple-to-compatibility_${DEB_VERSION}_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$DEB_ROOT" "$DEB_FILE"

echo "完成："
ls -l "dist/$TAR_NAME.tar.xz" "$DEB_FILE"
