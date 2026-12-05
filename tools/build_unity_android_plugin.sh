#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
NDK="${ANDROID_NDK_HOME:-${ANDROID_NDK_ROOT:-}}"
if [[ -z "$NDK" || ! -f "$NDK/build/cmake/android.toolchain.cmake" ]]; then
  echo "Set ANDROID_NDK_HOME or ANDROID_NDK_ROOT to a valid Android NDK." >&2
  exit 1
fi

cmake -S "$ROOT/unity/Native" -B "$ROOT/build/unity-android-arm64" \
  -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a \
  -DANDROID_PLATFORM=android-23 \
  -DCMAKE_BUILD_TYPE=Release
cmake --build "$ROOT/build/unity-android-arm64" --config Release --parallel

PLUGIN="$ROOT/unity/Assets/Plugins/Android/arm64-v8a/libseedfinder_unity.so"
if [[ ! -s "$PLUGIN" ]]; then
  echo "The Android native plugin was not created: $PLUGIN" >&2
  exit 1
fi
echo "Created Unity Android plugin: $PLUGIN"
