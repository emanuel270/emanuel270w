#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

cmake -S native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --parallel
ctest --test-dir build/native --output-on-failure
python -m unittest -v test_app.py
python tools/make_icon.py
pyinstaller --noconfirm --clean --onefile --windowed \
  --add-data "assets/logo.png:assets" \
  --add-data "licenses/cubiomes-bedrock-LICENSE.txt:licenses" \
  --add-binary "build/native/bin/libseedfinder_native.so:." \
  --name BedrockSeedExplorer app.py

APP_ROOT="build/deb-root"
rm -rf "$APP_ROOT"
install -Dm755 dist/BedrockSeedExplorer \
  "$APP_ROOT/opt/bedrock-seed-explorer/BedrockSeedExplorer"
install -Dm644 assets/logo.png \
  "$APP_ROOT/usr/share/icons/hicolor/256x256/apps/bedrock-seed-explorer.png"
install -Dm644 licenses/cubiomes-bedrock-LICENSE.txt \
  "$APP_ROOT/usr/share/doc/bedrock-seed-explorer/copyright"
install -Dm644 packaging/linux/usr/share/applications/bedrock-seed-explorer.desktop \
  "$APP_ROOT/usr/share/applications/bedrock-seed-explorer.desktop"
install -Dm644 packaging/linux/DEBIAN/control "$APP_ROOT/DEBIAN/control"
chmod 755 "$APP_ROOT/DEBIAN"

mkdir -p dist
dpkg-deb --build --root-owner-group "$APP_ROOT" \
  dist/bedrock-seed-explorer_1.2.0.beta.1_amd64.deb
