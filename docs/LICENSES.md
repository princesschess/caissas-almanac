# Dependency and asset licenses

Chessopedia Stage 0 uses no paid libraries, accounts, or API keys.

## Runtime

| Component | Role | License |
|---|---|---|
| Python 3 standard library | Local HTTP server, SQLite, hashing, tests | PSF License |
| SQLite / FTS5 | Local database and accent-insensitive search | Public domain |
| HTML/CSS/JS written for this project | Visual shell | Project source |
| Libre Baskerville WOFF2 (`static/fonts/LibreBaskerville-*.woff2`) | Editorial serif for headings, article body, and titles | SIL Open Font License 1.1 (`static/fonts/OFL-LibreBaskerville.txt`) |
| Source Sans 3 WOFF2 (`static/fonts/SourceSans3-*.woff2`) | UI sans for toolbar, navigation, metadata, and search | SIL Open Font License 1.1 (`static/fonts/OFL-SourceSans3.txt`) |
| Tauri 2 (desktop wrapper, optional) | Local macOS WKWebView shell | Apache-2.0 / MIT |
| Original SVG crest and directory icons | Identity marks | Original project artwork |
| Original Staunton SVG chess pieces (`web/pieces/*.svg`, `web/pieces/classic/`, `web/pieces/bold/`, `web/pieces/editorial/`) | Offline board pieces: Classic Staunton, Bold Staunton, and Editorial Outline | Original project artwork |

## Photographs

| ID | Work | Credit | License |
|---|---|---|---|
| IM-01 | *Savielly Tartakower and Edward Lasker* | Unknown photographer; Bain News Service, publisher; Library of Congress ggbain.36710 | Public domain in the United States |
| IM-02 | *Judit Polgár, 2013* | Przemysław Jahr / Wikimedia Commons | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

IM-02 share-alike applies to adaptations of that photograph. The Stage 0 shell resizes/crops it for display and keeps the original file plus credit.

## Development-only tools

| Tool | Role | License |
|---|---|---|
| Playwright (optional, tests) | Headless navigation checks | Apache-2.0 |
| Google Chrome / Chromium | Local rendering and screenshots | Browser vendor terms |

These tools are not required to read the encyclopedia once the local server is running. The Stage 0 app itself does not import Playwright.

## Not used

No chess engine, map tile service, cloud database, analytics, or hosted font CDN is bundled or called at runtime.
