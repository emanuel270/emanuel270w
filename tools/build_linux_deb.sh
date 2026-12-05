#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

APP_ROOT="$ROOT/build/deb-root"
APP_DIR="$APP_ROOT/opt/bedrockseed3d"

if [[ ! -x "$ROOT/dist/BedrockSeed3D" ]]; then
  echo "Missing dist/BedrockSeed3D; build the PyInstaller app first." >&2
  exit 1
fi

rm -rf "$APP_ROOT"
install -Dm755 "$ROOT/dist/BedrockSeed3D" "$APP_DIR/BedrockSeed3D"
install -Dm644 "$ROOT/LICENSE" \
  "$APP_ROOT/usr/share/doc/bedrockseed3d/LICENSE"
install -Dm644 "$ROOT/THIRD_PARTY_NOTICES.md" \
  "$APP_ROOT/usr/share/doc/bedrockseed3d/copyright"
install -Dm644 "$ROOT/assets/bedrockseed3d.svg" \
  "$APP_ROOT/usr/share/icons/hicolor/scalable/apps/bedrockseed3d.svg"
install -Dm644 "$ROOT/packaging/linux/usr/share/applications/bedrockseed3d.desktop" \
  "$APP_ROOT/usr/share/applications/bedrockseed3d.desktop"
install -Dm644 "$ROOT/packaging/linux/DEBIAN/control" "$APP_ROOT/DEBIAN/control"
chmod 755 "$APP_ROOT/DEBIAN"

mkdir -p "$ROOT/dist"
dpkg-deb --build --root-owner-group "$APP_ROOT" \
  "$ROOT/dist/bedrockseed3d_2.3.0_amd64.deb"
echo "Created dist/bedrockseed3d_2.3.0_amd64.deb"
