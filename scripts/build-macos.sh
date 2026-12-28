#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "build-macos.sh must be run on macOS to produce a local .app / .dmg." >&2
  echo "This Linux workspace can still run: cargo check --manifest-path src-tauri/Cargo.toml" >&2
  exit 1
fi

if ! command -v cargo >/dev/null 2>&1; then
  echo "cargo is required for the Chessopedia desktop build." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required because the desktop shell launches the local Chessopedia server." >&2
  exit 1
fi

export CHESSOPEDIA_ROOT="$ROOT"
export CHESSOPEDIA_PYTHON="${CHESSOPEDIA_PYTHON:-python3}"
# Ad-hoc signing only. No Apple Developer account is required.
export APPLE_SIGNING_IDENTITY="${APPLE_SIGNING_IDENTITY:--}"

python3 - <<'PY'
import json
from pathlib import Path
config = json.loads(Path("src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
resources = config.get("bundle", {}).get("resources") or {}
blob = json.dumps(resources)
if "runtime" in blob or resources.get("../data") == "data" or "../data" in resources:
    raise SystemExit("tauri.conf.json must not bundle data/runtime or the whole data/ tree")
if "stage1" in blob or "multimedia" in blob:
    raise SystemExit("tauri.conf.json must not bundle data/stage1 or data/multimedia")
print("Bundle resources exclude data/runtime, data/stage1, and data/multimedia.")
PY

if command -v cargo-tauri >/dev/null 2>&1; then
  cargo tauri build --bundles app,dmg
elif cargo tauri --version >/dev/null 2>&1; then
  cargo tauri build --bundles app,dmg
else
  echo "Tauri 2 CLI is missing. Install it locally before building; this script will not download it." >&2
  echo "From a machine that already has the crate cached, or after an offline install:" >&2
  echo "  cargo install tauri-cli --version \"^2\" --locked" >&2
  echo "Then re-run ./scripts/build-macos.sh" >&2
  exit 1
fi

hash_artifact() {
  local path="$1"
  if [[ -d "$path" ]]; then
    local digest
    digest="$(find "$path" -type f -print0 | sort -z | xargs -0 shasum -a 256 | shasum -a 256 | awk '{print $1}')"
    echo "SHA-256 $digest  $path"
  elif [[ -f "$path" ]]; then
    shasum -a 256 "$path"
  fi
}

APP_PATH="$(find "$ROOT/src-tauri/target/release/bundle/macos" -maxdepth 1 -name '*.app' | head -n 1 || true)"
if [[ -n "$APP_PATH" ]]; then
  if find "$APP_PATH/Contents/Resources" \( -name '*.sqlite' -o -name '*.sqlite-*' -o -name '*.sqlite3' \) | grep -q .; then
    echo "Bundled .app contains SQLite runtime files under Contents/Resources:" >&2
    find "$APP_PATH/Contents/Resources" \( -name '*.sqlite' -o -name '*.sqlite-*' -o -name '*.sqlite3' \) >&2
    exit 1
  fi
  if [[ -e "$APP_PATH/Contents/Resources/data/runtime" || -e "$APP_PATH/Contents/Resources/resources/data/runtime" ]]; then
    echo "Bundled .app contains data/runtime; refusing this build." >&2
    exit 1
  fi
  if [[ -e "$APP_PATH/Contents/Resources/data/stage1" || -e "$APP_PATH/Contents/Resources/resources/data/stage1" ]]; then
    echo "Bundled .app contains data/stage1; refusing this build." >&2
    exit 1
  fi
  if find "$APP_PATH/Contents/Resources" -name '*.sqlite*' | grep -q .; then
    echo "Bundled .app contains SQLite files; refusing this build." >&2
    exit 1
  fi
  codesign --force --deep --sign - "$APP_PATH"
  echo "Ad-hoc signed $APP_PATH"
  hash_artifact "$APP_PATH"
fi

DMG_PATH="$(find "$ROOT/src-tauri/target/release/bundle/dmg" -maxdepth 1 -name '*.dmg' | head -n 1 || true)"
if [[ -n "$DMG_PATH" ]]; then
  hash_artifact "$DMG_PATH"
fi

echo "Local macOS bundles are under src-tauri/target/release/bundle/"
echo "Real .app / WKWebView verification must be done on macOS hardware."
