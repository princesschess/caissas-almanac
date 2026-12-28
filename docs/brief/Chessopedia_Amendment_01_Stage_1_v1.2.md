# Chessopedia — Amendment 01: Tightened Stage 1 Specification

**Status:** Active addendum to *Chessopedia — Multimedia Reference Library – Work development brief* (v1.0, 24 December 2026)  
**Date:** 24 December 2026  
**Amendment version:** v1.2

## What this amendment replaces

This document **supersedes and replaces** the following passage in *Chessopedia - Work Development Brief.pdf*:

- **Page 8, Section 7 (*Staged build plan and acceptance tests*), subsection `Stage 1 - First complete encyclopedia slice`.**

It also refines the Stage 1 expectations summarized on **page 1** (*What Work should deliver first*) without modifying any other section of v1.0. Sections 1–6 (visual system, user journeys, *Meanwhile, in the World…* policy, source leads, architecture/data model, cost control), Stages 0 and 2–4, Release criteria, and Appendices A–H remain **in force as written**.

Where a tension exists between the brief's original Stage 1 wording and this amendment, **this amendment controls**.

---

## Stage 1 — First complete encyclopedia slice (replacement)

Stage 1 delivers a **local, offline, read-only encyclopedia vertical slice** on Sara's MacBook using the approved retro multimedia visual language (Appendices A–C). The seed dataset is intentionally capped so every claim, date, PGN file, and image license can be verified manually before expanding in Stages 2–4.

### 1. Capped seed dataset

| Entity type | Exact Stage 1 cap | Required records |
| :--- | :--- | :--- |
| Person articles | **6 full + stubs as needed** | Full: Judit Polgár, Susan Polgár, Sofia Polgár, Emanuel Lasker, José Raúl Capablanca, Alexander Alekhine. Stub entries allowed for remaining New York 1924 participants and Garry Kasparov so internal links never dead-end. |
| Event articles | **1** | New York 1924 (dates, format, venue, participants, final standings table). |
| Place records | **2** | Budapest (Hungary) and Hotel Alamac (Manhattan, New York). |
| Opening / idea articles | **1** | Réti Opening (validates non-biographical, non-event article layout). |
| Verified PGN games | **6** | 4 from New York 1924 (including Réti–Capablanca) and 2 Judit Polgár games (her 2002 rapid win over Kasparov plus one classical game). Store raw PGNs untouched with source attribution. |
| Reference Library books | **4 (metadata only)** | 1 **series/collection record** for the Judit Polgár book trilogy (listing individual volume titles inside the record, no copied text; not counted as 3 separate entries), 1 record for Alekhine's *New York 1924* tournament book, and 2 public-domain titles with archive/Project Gutenberg links. |
| *Meanwhile, in the World…* notes | **8–10** | Restricted to 1924 (New York) and 1991/2002 (Polgár milestones). Include at least one each from politics, sports, science/technology, and culture. No filler entries. |
| Verified images | **3–5** | Documented public-domain or CC-licensed assets only, starting with the Bain News Service NY 1924 photograph (Library of Congress) and Przemysław Jahr's 2013 Judit Polgár portrait (Wikimedia Commons, CC BY-SA 3.0). |

### 2. In scope for Stage 1

- **Read-only article renderer:** Dominant serif heading, readable body typography, Article Contents box, inline cross-links resolved by stable entity IDs, collapsible *Meanwhile, in the World…* context box, and visible Sources & Credits block.
- **Top horizontal toolbar & navigation:** Home, Back/Forward history, A–Z Index, Games, and Library with persistent search field and keyboard access (no mandatory sidebar). Atlas and Time Machine tabs may show a minimal read-only seed list or a clean "Stage 3" placeholder.
- **Offline search (SQLite + FTS5):** Accent-insensitive matching (`Polgar` matches `Polgár`; `Reti` matches `Réti`) while displaying the proper historical diacritics.
- **Interactive PGN replay:** Board with notation, first/previous/next/last controls, board flip, and raw PGN view/copy. Do not invent commentary or fill missing moves.
- **Honest date schema:** Store dates with explicit precision (`start_iso`, `end_iso`, `precision`, `display_label` or equivalent EDTF format). Never silently insert `January 1` for partial dates.
- **Visible completeness flags:** Render an explicit **Unverified / Incomplete** label on stub entries or missing sections rather than hiding gaps or inventing prose.

### 3. Explicitly deferred (out of scope for Stage 1)

- User-facing batch PGN import, staging preview, deduplication UI, and editorial review workflow (**Stage 2**).
- Bookmarks, user notes, collections, and backup/restore (**Stage 2 / Stage 4**).
- Dual-track Time Machine pan/zoom canvas, offline vector Atlas map, and Living Newspaper broadsheet view (**Stage 3**).
- Relationship graph view, Stockfish evaluation, Windows packaging, and iPad adaptation (**Stage 4**).

### 4. Stage 1 acceptance checks (pass / fail)

1. **Offline operation (network disabled):** With Wi-Fi turned off, the app launches locally, renders Home, searches, opens all seed articles, displays local assets, and replays all 6 PGN games without errors or network prompts.
2. **Accent-insensitive search:** Searching `Polgar`, `Polgár`, `Reti`, and `Capablanca` returns the expected entries while displaying accented historical spellings.
3. **Cross-linked navigation:** From *New York 1924*, open a participant article, jump to a linked PGN game, and return using Back without losing context.
4. **Honest dates & relationship labels:** Every *Meanwhile, in the World…* entry explicitly labels its relationship basis (`same year`, `during the event`, or `same place`), and partial dates never default to `January 1`.
5. **External-source link verification (network enabled):** In a separate online pass, click every source URL in articles, *Meanwhile, in the World…* notes, and public-domain Reference Library records; confirm each opens the exact cited source page (no dead links, generic homepages, or mismatched references).
6. **Rights & PGN fidelity:** Every displayed photograph shows creator, archive, and license metadata on screen; every game's raw PGN matches its source file move-for-move with zero parser errors or invented annotations.
