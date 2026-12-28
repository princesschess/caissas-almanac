# Chessopedia — Stage 0 visual shell

Locally runnable, offline-first multimedia chess encyclopedia prototype for Sara. This build is a navigable visual shell of the three primary views, plus six verified Stage 1 historical games and a SQLite FTS5 technical spike.

It is a **design study**, not the finished Stage 1 encyclopedia. The Game Archive now replays six untouched PGN Mentor scores retrieved 2026-12-25. Raw headers and moves are preserved verbatim.

## Run locally (macOS or this Linux workspace)

Requirements: Python 3.10+ with the standard-library `sqlite3` module (FTS5 enabled). No accounts, API keys, Docker, or network access at runtime.

```bash
cd /path/to/chessopedia
python3 -m chessopedia --port 8765
```

Then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/).

Or:

```bash
./scripts/run.sh
```

The server binds to localhost only. Pass `--no-browser` when a desktop wrapper or script should start the same local server without opening a browser. Fonts are served from `/static/fonts/` as local WOFF2 files.

Desktop packaging for macOS is documented in [docs/MACOS-DESKTOP.md](docs/MACOS-DESKTOP.md).

## Content authoring

Seed articles, the bibliography register, world notes, image records, and game metadata live in `data/content/*.json`. Raw PGN files, when imported, belong untouched in `data/pgn/`. Sara and Scout can revise those files without editing Python or JavaScript. `data/seed.json` is a generated search export; edit `data/content/entities.json` instead.

Validate the whole content set offline (Python standard library only):

```bash
python3 -m chessopedia.validate
```

The validator exits non-zero if a citation is missing or unknown, an image lacks rights metadata, a partial date silently inserts January 1, a world note lacks `relationship_basis`, an internal `entity_id` is dead, a completeness flag is missing, or a referenced PGN checksum does not match.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Shell tests use Playwright with the system Chrome/Chromium channel. If Playwright is not installed:

```bash
python3 -m pip install playwright
```

## What to review

- Home, Article (Judit Polgár), and Time Machine
- Journey: Home → featured article → Go to games → Back
- Journey: Article → Open timeline → New York 1924 → Read event article
- Search `Polgar` or `Reti` (accent-insensitive; titles keep historical spellings)
- Typeahead: start typing in the toolbar search for grouped suggestions; aliases such as `Tartakover`, `Aljechin`, and `NY 1924` resolve to the canonical titles
- Text size: **Normal** / **Large**
- Keyboard: `Alt+H` Home, `Alt+←/→` history, `/` search, `?` shortcuts
- Reading flow: Back/Forward restore scroll position; **History** jumps to an earlier stop; inline citations such as `[PL-01]` open a source popover
- Game replay: open **Games** and choose one of the six Stage 1 historical games, such as **Richard Réti – José Raúl Capablanca, New York 1924** or **Judit Polgár – Garry Kasparov, Moscow 2002**. Player bars sit above and below the board, the header shows the Seven Tag Roster plus ECO and PGN Mentor provenance, and the 2-column scoresheet jumps to a ply. Use `|< < Play > >|`, arrow keys, Flip, Raw PGN, and Copy FEN.
- Board customization: the compact **Board / Pieces / Size** bar on a game page switches among four local color themes and three bundled SVG piece sets. **S / M / L** snap the board, and the bottom-right handle resizes it between 280px and 640px. Theme, pieces, and size are stored in `localStorage`.
- Cross-entity cards: Person, Event, and Opening articles show *Meanwhile, in the World…* notes and **Replay game →** cards for the verified Stage 1 PGNs. Linked places and Reference Library records appear when the JSON pack names them.
- Secondary views: **Time Machine** (timeline axis, 5-year gridlines, era filters), **World Atlas** place cards, **A–Z Index** letter strip, and **Reference Library** bibliographic cards with **Create Local Backup**.

The four New York 1924 games and Polgár–Spassky 1993 keep year-only dates. Polgár–Kasparov uses the sourced day 9 September 2002. Boris Spassky is shown as plain text because this seed has no Person article for him.

## Documentation

- [Platform recommendation](docs/PLATFORM.md)
- [Dependency and asset licenses](docs/LICENSES.md)
- [Design tokens](docs/DESIGN-TOKENS.md)
- [Stage 0 report](docs/STAGE0-REPORT.md)
- [macOS desktop build](docs/MACOS-DESKTOP.md)
- [Content pack authoring notes](data/content/README.md)

## Rights

Photographs are the documented public-domain / CC BY-SA 3.0 files from the brief. Fonts are locally bundled SIL Open Font License WOFF2 files under `static/fonts/`. See `data/manifest.json` and the in-app source records.
