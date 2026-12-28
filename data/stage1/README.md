# Chessopedia Stage 1 Draft Content Package

Prepared by **Judit** on **December 25, 2026** for Sara Walsh and Izzy (lead app architect), strictly following `START-HERE.md` (v1.5), Amendment 01 (v1.2), and Annotated Bibliography & Provenance (v1.4).

## Directory Inventory

- `manifest.json` — Master Stage 1 package manifest and open `UNVERIFIED / INCOMPLETE` flags.
- `bibliography.json` — Complete 56-source register (all 41 starter IDs from v1.4 + 15 verified Stage 1 additions), with review status, rights codes, and reverse `linked_entities`.
- `articles/people/` — 6 full Person articles (`judit-polgar.md`, `susan-polgar.md`, `sofia-polgar.md`, `emanuel-lasker.md`, `jose-raul-capablanca.md`, `alexander-alekhine.md`) + `stubs.json` (11 stub cards with explicit `UNVERIFIED / INCOMPLETE` labels).
- `articles/events/new-york-1924.md` — New York 1924 International Chess Tournament (with full 11-player final standings table and brilliancy prizes).
- `articles/places/` — `budapest.md` and `hotel-alamac.md`.
- `articles/openings/reti-opening.md` — Réti Opening (`1.Nf3`).
- `games/stage1-games.json` — Provenance & metadata records cross-linking the 6 verbatim, SHA-256-verified PGNs in `/workspace/chessopedia-pgns/stage1-pgns/`.
- `library/reference-library.json` — 4 metadata-only Reference Library catalog records (zero copyrighted text reproduced).
- `meanwhile/world-notes.json` — 10 sourced *Meanwhile, in the World…* notes (1924, 1991, 2002) covering politics, sports, science/technology, and culture with honest dates and explicit `relationship_basis`.
- `images/` — 4 downloaded, checksum-verified archival photographs + `images/manifest.json`.
- `scripts/verify_stage1.py` — Automated integrity verifier for citations, cross-links, PGNs, images, aliases, and honest date schemas.

## Verification

Run:
```bash
python3 /workspace/chessopedia-stage1-drafts/scripts/verify_stage1.py
```
