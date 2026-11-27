#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if [[ -z "${JAVA_HOME:-}" && -x /opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home/bin/java ]]; then
  export JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
  export PATH="$JAVA_HOME/bin:$PATH"
fi
if [[ -z "${ANDROID_HOME:-}" && -d "$HOME/Library/Android/sdk" ]]; then
  export ANDROID_HOME="$HOME/Library/Android/sdk"
fi
if [[ -z "${ANDROID_HOME:-}" ]]; then
  echo "Android SDK not found; set ANDROID_HOME and retry." >&2
  exit 1
fi

echo "[1/4] Exporting the active vocabulary from Turso..."
PREVIOUS_VOCAB="$(mktemp "${TMPDIR:-/tmp}/wordling-termvault.XXXXXX")"
trap 'rm -f "$PREVIOUS_VOCAB"' EXIT
cp "$PROJECT_DIR/app/src/main/assets/termvault.txt" "$PREVIOUS_VOCAB"
export WORDLING_PREVIOUS_VOCAB="$PREVIOUS_VOCAB"
python3 export_termvault_from_turso.py

echo "[2/4] Generating bundled speech audio..."
python3 regenerate_wordling_audio.py

echo "[3/4] Building the Android debug APK..."
./gradlew assembleDebug

APK_SOURCE="$PROJECT_DIR/app/build/outputs/apk/debug/app-debug.apk"
APK_OUTPUT="$PROJECT_DIR/outputs/Wordling-debug.apk"
mkdir -p "$PROJECT_DIR/outputs"
cp "$APK_SOURCE" "$APK_OUTPUT"

echo "[4/4] Workflow complete. APK: $APK_OUTPUT"
