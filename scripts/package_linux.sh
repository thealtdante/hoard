#!/usr/bin/env bash
set -euo pipefail

BIN_PATH="${1:-dist/Hoard}"
OUT_DIR="${2:-release}"
RAW_VER="${3:-0.1.4}"
if [[ "$RAW_VER" =~ ^[0-9] ]]; then
  VERSION="$RAW_VER"
else
  VERSION="0.1.4"
fi
ICON_SRC="src/baixar/assets/icons/app-icon-3d.png"

mkdir -p "$OUT_DIR"
cp "$BIN_PATH" "$OUT_DIR/Hoard-linux-x86_64"
chmod +x "$OUT_DIR/Hoard-linux-x86_64"

# --- .deb package ---
DEB_ROOT="$(mktemp -d)"
mkdir -p "$DEB_ROOT/DEBIAN" "$DEB_ROOT/usr/local/bin" "$DEB_ROOT/usr/share/applications" "$DEB_ROOT/usr/share/icons/hicolor/512x512/apps"
cp "$BIN_PATH" "$DEB_ROOT/usr/local/bin/hoard"
chmod 755 "$DEB_ROOT/usr/local/bin/hoard"
cp "$ICON_SRC" "$DEB_ROOT/usr/share/icons/hicolor/512x512/apps/hoard.png"

cat > "$DEB_ROOT/usr/share/applications/hoard.desktop" << 'EOF'
[Desktop Entry]
Type=Application
Name=Hoard
GenericName=Media Downloader
Comment=Download videos and audio from social networks
Exec=/usr/local/bin/hoard
Icon=hoard
Terminal=false
Categories=Network;AudioVideo;
EOF

cat > "$DEB_ROOT/DEBIAN/control" << EOF
Package: hoard
Version: ${VERSION}
Section: net
Priority: optional
Architecture: amd64
Depends: libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-shape0, libxkbcommon-x11-0
Maintainer: Hoard Contributors
Description: Cross-platform desktop media downloader powered by yt-dlp and PySide6
EOF

dpkg-deb --build "$DEB_ROOT" "$OUT_DIR/Hoard-linux-x86_64.deb"
rm -rf "$DEB_ROOT"

# --- .AppImage package ---
APP_DIR="$(mktemp -d)/Hoard.AppDir"
mkdir -p "$APP_DIR/usr/bin"
cp "$BIN_PATH" "$APP_DIR/usr/bin/hoard"
chmod 755 "$APP_DIR/usr/bin/hoard"
cp "$ICON_SRC" "$APP_DIR/hoard.png"
cp "$ICON_SRC" "$APP_DIR/.DirIcon"

cat > "$APP_DIR/hoard.desktop" << 'EOF'
[Desktop Entry]
Type=Application
Name=Hoard
Exec=hoard
Icon=hoard
Terminal=false
Categories=Network;AudioVideo;
EOF

cat > "$APP_DIR/AppRun" << 'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/hoard" "$@"
EOF
chmod 755 "$APP_DIR/AppRun"

TOOL_BIN="$(mktemp)"
curl -fsSL -o "$TOOL_BIN" "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
chmod +x "$TOOL_BIN"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL_BIN" "$APP_DIR" "$OUT_DIR/Hoard-linux-x86_64.AppImage"
rm -rf "$(dirname "$APP_DIR")" "$TOOL_BIN"
