# Mac-first desktop platform recommendation

## Recommendation

**Current local app:** keep the local web UI + Python standard-library server + SQLite, launched from `python3 -m chessopedia` or the Tauri 2 desktop shell.

**macOS packaging:** wrap the same UI in **Tauri 2** (WKWebView on macOS) rather than Electron.

## Why this path

| Option | Installer size | Offline | Mac fit | Maintenance | Notes |
|---|---|---|---|---|---|
| Local web UI + Python stdlib | Smallest | Yes | Good if Python 3 is present | Lowest | Current checkout and test path. |
| Tauri 2 | Small (uses system WebView) | Yes | Strong Mac-first fit | Moderate (Rust toolchain for builds) | Desktop shell is in `src-tauri/`. |
| Electron | Large (bundled Chromium) | Yes | Works, heavier | Easy JS packaging | Rejected as the first native target because of size and extra runtime. |
| Native SwiftUI | Native | Yes | Excellent Mac UX | High rewrite cost | Poor reuse for a later iPad/web reading surface. |

The brief asked for a portable local-first desktop app, Mac first, with possible later iPad reuse. A web UI keeps the reading surface portable. Tauri hosts that UI without changing the encyclopedia pages.

## Current results

- SQLite FTS5 with `unicode61 remove_diacritics 2` matches `Polgar` → `Polgár` and `Reti` → `Réti` while display titles keep accents.
- Asset files live under `data/assets/` and are addressed only through path-safe joins.
- `data/manifest.json` stores SHA-256, creator, archive, license, and caption.
- Local backups use SQLite `Connection.backup()`, a versioned checksum manifest, and post-write verification.
- Restore validates checksums, schema version, and SQLite integrity before touching the live store, then swaps staged files with rollback.
- Runtime SQLite and backups write to a writable data directory (`CHESSOPEDIA_DATA_DIR`, or `data/runtime/` in a checkout). Packaged macOS builds use Tauri `app_data_dir()` at `~/Library/Application Support/org.chessopedia.desktop`, not the read-only `.app` resources.
- A corrupt runtime database boots the local server in recovery mode so the encyclopedia can restore a verified backup.
- Runtime makes no outbound network calls. External source URLs open in a new browser tab only if the reader clicks them.
- Content validator: PASS.

## macOS build status

The Tauri crate compile-checks here (`cargo check` / `cargo test` in `src-tauri/`). This Linux workspace cannot produce or launch a real `.app`. Real macOS `.app` / `.dmg` build, ad-hoc signing, Gatekeeper, and WKWebView verification happen on macOS hardware. See [MACOS-DESKTOP.md](MACOS-DESKTOP.md).

This branch currently uses ad-hoc signing (`signingIdentity: "-"`) and falls back to system `python3` unless a sidecar binary is staged. A bundled Python sidecar and Apple Developer ID signing/notarization remain real-Mac packaging steps.

No Windows or iPad package is claimed.
