# Chessopedia Stage 0 report

## Local run

```bash
python3 -m chessopedia --port 8765
```

Open `http://127.0.0.1:8765/`.

## Tests

Run:

```bash
python3 -m chessopedia.validate
python3 -m unittest discover -s tests -v
```

Verification pass: **135 tests, 135 passed, 0 failed**. Content validator: **PASS**.

- FTS5 accent and alias search
- Path safety
- Manifest, integrity, WAL-safe backup, validated restore, and rollback
- Local server/API, including `POST /api/backup`, `GET /api/backups`, and `POST /api/restore`
- Shell navigation, journeys, search, text size, keyboard, bibliography, accessibility, and Game Archive replay
- Offline fonts, Tauri packaging markers, and QA remediation checks

## Design critique against the primary mockups

The shell follows the approved navy / bronze / paper system, upper toolbar, original crest, archival home feature, illustrated article, and Time Machine. Intentional deviations:

1. **Forward button and text-size toggle** sit in the toolbar. The mockups show Back only; the brief requires history and adjustable type.
2. **Featured article link** on Home (`Judit Polgár`) makes the Home → Article review path obvious. The archival photograph still opens New York 1924.
3. **Provenance lines are more complete** than the mockup captions, because the brief requires visible creator, archive, and license.
4. **Article contents** include short stub sections below Overview and Career. The first reading screen still leads with the mockup's overview text. The initial contents highlight is visible on open.
5. **Meanwhile, in the World…** appears as linked context cards on articles and the Time Machine.
6. **Game Archive** now replays the six verified PGN Mentor scores. Historical PGN pending items stay marked UNVERIFIED / INCOMPLETE.

## Backup and restore

Local backups use SQLite's online backup API so WAL-mode writes are captured consistently. Each backup writes a versioned `backup.json` with SHA-256 and byte counts, then re-checks those checksums and `PRAGMA integrity_check` before reporting success. Restore validates the backup first, stages files beside the live store, and swaps them only after validation succeeds.

## Platform

See [PLATFORM.md](PLATFORM.md) and [MACOS-DESKTOP.md](MACOS-DESKTOP.md). The Tauri 2 crate compile-checks in this Linux workspace. A real macOS `.app` build and WKWebView verification happen on macOS hardware.
