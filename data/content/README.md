# Chessopedia content pack

Edit these JSON files to add or revise encyclopedia records. Do not put article prose, citations, or provenance fields in Python or JavaScript.

| File | What it holds |
| --- | --- |
| `bibliography.json` | Source and bibliography register. Every citation ID must exist here. |
| `entities.json` | Searchable people, events, openings, places, topics, books, games, and source records. |
| `articles.json` | Full articles and stub pages. |
| `world_notes.json` | *Meanwhile, in the World…* notes, each with a `relationship_basis`. |
| `images.json` | Displayed image records: creator, archive, license, rights status. |
| `games.json` | Game metadata for the archive viewer: player names and IDs, event, site, honest date, result, optional ECO/opening, and provenance. Point `pgn_file` at an untouched raw score in `data/pgn/` once a verified PGN exists. |
| `timeline.json` | Timeline markers linked by `entity_id`. |
| `books.json` | Reference Library catalog records. |

Raw PGN files, when a verified score is imported, belong in `data/pgn/` and must stay untouched. Record the SHA-256 in `data/manifest.json`.

Dates need `start_iso`, `end_iso`, `precision` (`year`, `month`, `day`, `range`, or `approximate`), and `display_label`. A year-only date is `1976`, not `1976-01-01`.

Every entity needs `completeness`: `verified`, `stub`, or `unverified`.

Validate the pack offline:

```bash
python3 -m chessopedia.validate
```
