#!/usr/bin/env bash
# Builds the Linux AppImage:  dist/ImpostorSurvival-<version>.AppImage
# Run from the repository root:  bash installer/build_linux.sh 1.0.0
set -euo pipefail
VERSION="${1:-1.0.0}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "1/4 Building the page (nuxt generate)"
(cd frontend && npm install && npm run generate)

echo "2/4 Installing Python packages and PyInstaller"
python3 -m pip install --upgrade pip
python3 -m pip install -r backend/requirements.txt pyinstaller

echo "3/4 Bundling the game with PyInstaller"
python3 -m PyInstaller installer/impostor.spec --noconfirm --distpath build/dist --workpath build/work

echo "4/4 Building the AppImage"
APPDIR="build/AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp -r build/dist/ImpostorSurvival "$APPDIR/usr/bin/"
cp installer/linux/AppRun "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"
cp installer/linux/impostor-survival.desktop "$APPDIR/"
cp installer/assets/icon.png "$APPDIR/impostor-survival.png"
if [ ! -x build/appimagetool ]; then
  curl -fsSL -o build/appimagetool \
    https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x build/appimagetool
fi
mkdir -p dist
ARCH=x86_64 build/appimagetool --appimage-extract-and-run "$APPDIR" "dist/ImpostorSurvival-$VERSION.AppImage"
echo "Done: dist/ImpostorSurvival-$VERSION.AppImage"
