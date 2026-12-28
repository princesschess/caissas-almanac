#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! command -v cargo >/dev/null 2>&1; then
  echo "cargo is required for the Chessopedia desktop shell." >&2
  exit 1
fi

export CHESSOPEDIA_ROOT="$ROOT"
export CHESSOPEDIA_PYTHON="${CHESSOPEDIA_PYTHON:-python3}"

if command -v cargo-tauri >/dev/null 2>&1 || cargo tauri --version >/dev/null 2>&1; then
  exec cargo tauri dev
fi

echo "Tauri CLI not found; starting the debug desktop binary with cargo run."
cd "$ROOT/src-tauri"
exec cargo run
