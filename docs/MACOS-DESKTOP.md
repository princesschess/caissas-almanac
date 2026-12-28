# Chessopedia macOS desktop shell

Chessopedia can run as a local Tauri 2 window that starts the same offline Python server used by `python3 -m chessopedia`. This branch builds a local ad-hoc app. It does not include Apple Developer ID signing or notarization.

## Requirements

- macOS 12.0 or later, with Xcode Command Line Tools
- Python 3.10+ (`python3 -m chessopedia` must work). This branch falls back to system `python3` unless a sidecar binary has been staged.
- Rust / Cargo
- Tauri 2 CLI already installed locally (`cargo-tauri` or `cargo tauri`)

The standalone web mode is unchanged:

```bash
python3 -m chessopedia --port 8765
./scripts/run.sh
```

## Writable app-data directory

The packaged `.app` bundle is treated as read-only. Runtime SQLite files and local backups are never written inside `Chessopedia.app/Contents/Resources`.

The desktop launcher creates Tauri's per-user `app_data_dir()` and passes it to the Python server as `CHESSOPEDIA_DATA_DIR`. Tauri derives that directory from the bundle identifier in `src-tauri/tauri.conf.json` (`org.chessopedia.desktop`). On macOS the path is:

```text
~/Library/Application Support/org.chessopedia.desktop
```

Resolution order for the Python server:

1. `CHESSOPEDIA_DATA_DIR` if set
2. Packaged defaults: `~/Library/Application Support/org.chessopedia.desktop` on macOS, `$XDG_DATA_HOME/chessopedia` or `~/.local/share/chessopedia` on Linux
3. Checkout / test default: `data/runtime/` inside the repository

Local development and automated tests keep using `data/runtime/` unless `CHESSOPEDIA_DATA_DIR` is set, so they stay isolated from a packaged install.

If the runtime SQLite file fails `PRAGMA integrity_check`, the local server stays up in recovery mode. `/api/health` returns `recovery_mode: true`, and the encyclopedia shows a recovery banner that points to Reference Library restore.

## Bundled Python / sidecar

The launcher looks for a bundled interpreter before falling back to system `python3`:

1. `CHESSOPEDIA_PYTHON` if set
2. Bundled sidecar paths such as `Resources/python/bin/python3`, `Resources/python3`, `Resources/chessopedia-python`, or the same names next to the app executable
3. System `python3`

This branch does not ship a bundled Python sidecar binary. A real-Mac packaging step still has to stage that redistributable interpreter if the app must run without system Python. This repository does not download that runtime.

If Python is missing or the server fails to start, Chessopedia shows a readable error in the window instead of crashing.

## Develop

From the repository root:

```bash
./scripts/dev-desktop.sh
```

The desktop shell picks a free `127.0.0.1` port, starts:

```bash
python3 -m chessopedia --host 127.0.0.1 --port <port> --no-browser
```

waits for `/api/health`, then opens a `1440×900` window titled **Chessopedia — Multimedia Reference Library**. Closing the window stops the Python child process.

Optional environment variables:

- `CHESSOPEDIA_ROOT` — project root if the binary is not launched from this checkout
- `CHESSOPEDIA_PYTHON` — Python interpreter, default `python3`
- `CHESSOPEDIA_DATA_DIR` — writable runtime directory for SQLite and local backups

## Build a local `.app` / `.dmg`

```bash
./scripts/build-macos.sh
```

The script fails immediately if the Tauri CLI is missing. It does not run a network `cargo install`. After a successful build it prints the SHA-256 of the `.app` tree and of the `.dmg` for QA verification.

Bundles are written under `src-tauri/target/release/bundle/`. The build uses ad-hoc signing (`signingIdentity: "-"`). Apple Developer ID signing and notarization are separate real-Mac packaging steps and are not performed on this branch. Gatekeeper may ask you to open the app from Finder the first time because it is not notarized. Right-click the app and choose Open if macOS blocks the first launch.

This Linux workspace can compile-check the Tauri crate. A real macOS `.app` build and WKWebView verification happen only on macOS hardware.

## Real-Mac QA acceptance checklist

- [ ] `./scripts/build-macos.sh` succeeds on macOS 12+ without downloading packages
- [ ] Printed SHA-256 values match a second `shasum` of the `.app` and `.dmg`
- [ ] First launch is possible after the Gatekeeper ad-hoc prompt
- [ ] The window opens at 1440×900 and loads `http://127.0.0.1:<port>/`
- [ ] `~/Library/Application Support/org.chessopedia.desktop/chessopedia.sqlite` is created
- [ ] No SQLite or backup files appear inside `Chessopedia.app/Contents/Resources`
- [ ] Create Local Backup writes a verified backup under the Application Support directory
- [ ] Restore from Backup uses the in-app confirmation dialog and returns the previous local store and reader preferences
- [ ] A corrupt runtime database opens recovery mode instead of a health-check timeout
- [ ] Missing Python shows the in-window error instead of a crash
- [ ] Fonts load from bundled `/static/fonts/*.woff2` with the network disabled
- [ ] Closing the window stops the Python child process
- [ ] A later packaging pass stages a Python sidecar if the Mac must run without system `python3`
- [ ] A later packaging pass applies Developer ID signing and notarization if Gatekeeper distribution is required

## Offline notes

- Fonts load from `/static/fonts/*.woff2` only.
- The Tauri CSP and capabilities allow localhost and the app itself. Remote origins are not enabled.
- The Python server remains localhost-only.
