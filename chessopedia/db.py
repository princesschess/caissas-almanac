"""SQLite schema, FTS5 accent-insensitive search, and seed loading."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 3
READABLE_SCHEMA_VERSIONS = {"2", "3"}

TYPEAHEAD_GROUPS = (
    ("person", "People"),
    ("event", "Events"),
    ("opening", "Openings"),
    ("place", "Places"),
    ("topic", "Topics"),
    ("game", "Games"),
    ("book", "Books"),
    ("source", "Sources"),
    ("press", "Press"),
    ("achievement", "Achievements"),
    ("media", "Media"),
)

NOISY_SYMBOL_RE = re.compile(r'[+#=*?~^$%@&!<>\\/|"]')
ALNUM_TOKEN_RE = re.compile(r"[0-9a-zA-Z]+")

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    sort_title TEXT NOT NULL,
    aliases TEXT NOT NULL DEFAULT '',
    aliases_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    route TEXT NOT NULL,
    letter TEXT NOT NULL,
    extra_json TEXT NOT NULL DEFAULT '{}'
);

CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
    id UNINDEXED,
    title,
    aliases,
    summary,
    body,
    tokenize = 'unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS extra_search (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    aliases TEXT NOT NULL DEFAULT '',
    aliases_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    route TEXT NOT NULL,
    letter TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS extra_search_fts USING fts5(
    id UNINDEXED,
    title,
    aliases,
    summary,
    body,
    tokenize = 'unicode61 remove_diacritics 2'
);
"""


def fold_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


V3_SQL = """
CREATE TABLE IF NOT EXISTS pgn_collections (
    id                        TEXT PRIMARY KEY,
    tournament_id             TEXT,
    collection_kind           TEXT NOT NULL DEFAULT 'tournament'
                              CHECK (collection_kind IN ('tournament', 'player', 'custom')),
    player_id                 TEXT,
    dominant_player_name      TEXT,
    title                     TEXT NOT NULL,
    source_type               TEXT NOT NULL CHECK (source_type IN ('bundled_archive', 'user_local_import')),
    source_filename           TEXT NOT NULL,
    stored_relpath            TEXT NOT NULL,
    source_sha256             TEXT NOT NULL,
    source_bytes              INTEGER NOT NULL,
    encoding                  TEXT NOT NULL,
    line_endings              TEXT NOT NULL,
    provenance                TEXT NOT NULL DEFAULT '',
    rights_note               TEXT NOT NULL DEFAULT '',
    rights_status             TEXT NOT NULL DEFAULT 'facts_only'
                              CHECK (rights_status IN ('facts_only', 'annotations_cleared', 'user_local_unreviewed')),
    annotations_stripped      INTEGER NOT NULL DEFAULT 1 CHECK (annotations_stripped IN (0, 1)),
    annotations_cleared       INTEGER NOT NULL DEFAULT 0 CHECK (annotations_cleared IN (0, 1)),
    annotations_rights_basis  TEXT,
    cleaning_policy_applied   TEXT NOT NULL DEFAULT 'clean_room_v1'
                              CHECK (cleaning_policy_applied IN ('clean_room_v1', 'verbatim_cleared', 'user_local_preserved', 'user_local_stripped')),
    local_import_disclaimer_accepted INTEGER NOT NULL DEFAULT 0 CHECK (local_import_disclaimer_accepted IN (0, 1)),
    game_count                INTEGER NOT NULL DEFAULT 0,
    imported_at               TEXT NOT NULL,
    parser_version            TEXT NOT NULL,
    UNIQUE (source_sha256, source_type)
);

CREATE TABLE IF NOT EXISTS tournament_games (
    id                        TEXT PRIMARY KEY,
    tournament_id             TEXT,
    white_name                TEXT NOT NULL,
    black_name                TEXT NOT NULL,
    event_label               TEXT,
    site_label                TEXT,
    date_tag                  TEXT,
    round_label               TEXT,
    result                    TEXT,
    eco                       TEXT,
    headers_json              TEXT NOT NULL DEFAULT '{}',
    clean_pgn                 TEXT NOT NULL,
    mainline_san              TEXT NOT NULL DEFAULT '',
    move_hash                 TEXT,
    dedupe_key                TEXT,
    linked_game_slug          TEXT,
    replay_ok                 INTEGER NOT NULL DEFAULT 1 CHECK (replay_ok IN (0, 1)),
    replay_error              TEXT,
    completeness              TEXT NOT NULL DEFAULT 'unverified',
    warnings_json             TEXT NOT NULL DEFAULT '[]',
    cleared_annotations_json  TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_tournament_games_dedupe
    ON tournament_games (tournament_id, dedupe_key) WHERE dedupe_key IS NOT NULL;

CREATE TABLE IF NOT EXISTS collection_games (
    collection_id             TEXT NOT NULL REFERENCES pgn_collections(id) ON DELETE CASCADE,
    game_id                   TEXT NOT NULL REFERENCES tournament_games(id),
    game_index                INTEGER NOT NULL,
    round_label               TEXT,
    round_source              TEXT NOT NULL DEFAULT 'unknown'
                              CHECK (round_source IN ('pgn_header', 'stage1_record', 'curated_overlay', 'unknown')),
    round_sort_key            TEXT NOT NULL,
    raw_game_sha256           TEXT NOT NULL,
    annotations_stripped      INTEGER NOT NULL DEFAULT 0 CHECK (annotations_stripped IN (0, 1)),
    stripped_comment_count    INTEGER NOT NULL DEFAULT 0,
    stripped_variation_count  INTEGER NOT NULL DEFAULT 0,
    stripped_nag_count        INTEGER NOT NULL DEFAULT 0,
    stripped_glyph_count      INTEGER NOT NULL DEFAULT 0,
    stripped_tag_count        INTEGER NOT NULL DEFAULT 0,
    duplicate_of_existing     INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_of_existing IN (0, 1)),
    played_as                 TEXT CHECK (played_as IS NULL OR played_as IN ('white', 'black')),
    opponent_name             TEXT,
    opponent_key              TEXT,
    year                      TEXT,
    eco                       TEXT,
    result                    TEXT,
    player_outcome            TEXT CHECK (player_outcome IS NULL OR player_outcome IN ('win', 'draw', 'loss', 'unfinished')),
    date_sort_key             TEXT NOT NULL DEFAULT '',
    local_view_pgn            TEXT,
    PRIMARY KEY (collection_id, game_index)
);

CREATE INDEX IF NOT EXISTS ix_collection_games_order
    ON collection_games (collection_id, round_sort_key, game_index);

CREATE INDEX IF NOT EXISTS ix_collection_games_player
    ON collection_games (collection_id, year, opponent_key, played_as, eco, player_outcome);

CREATE TABLE IF NOT EXISTS collection_name_variants (
    collection_id             TEXT NOT NULL REFERENCES pgn_collections(id) ON DELETE CASCADE,
    raw_name                  TEXT NOT NULL,
    normalized_name           TEXT NOT NULL,
    resolved_player_id        TEXT,
    match_status              TEXT NOT NULL
                              CHECK (match_status IN ('exact_alias', 'prefix_given', 'initial', 'ambiguous', 'unmatched')),
    appearance_count          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (collection_id, raw_name)
);

CREATE TABLE IF NOT EXISTS user_players (
    id                        TEXT PRIMARY KEY,
    display_name              TEXT NOT NULL,
    aliases_json              TEXT NOT NULL DEFAULT '[]',
    created_at                TEXT NOT NULL,
    completeness              TEXT NOT NULL DEFAULT 'unverified'
);

CREATE TABLE IF NOT EXISTS user_tournaments (
    id                        TEXT PRIMARY KEY,
    title                     TEXT NOT NULL,
    event_label               TEXT,
    created_at                TEXT NOT NULL,
    completeness              TEXT NOT NULL DEFAULT 'unverified'
);

CREATE TABLE IF NOT EXISTS pgn_import_log (
    id                        INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_id             TEXT,
    source_sha256             TEXT NOT NULL,
    action                    TEXT NOT NULL CHECK (action IN ('import', 'reimport_noop', 'remove')),
    games_added               INTEGER NOT NULL DEFAULT 0,
    games_skipped_duplicate   INTEGER NOT NULL DEFAULT 0,
    at                        TEXT NOT NULL
);
"""


def schema_version_of(conn: sqlite3.Connection) -> str | None:
    try:
        row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    except sqlite3.Error:
        return None
    return str(row[0]) if row else None


def migrate_to_v3(conn: sqlite3.Connection) -> None:
    conn.executescript(V3_SQL)
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
        ("schema_version", "3"),
    )
    conn.commit()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    migrate_to_v3(conn)
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
        ("schema_version", str(SCHEMA_VERSION)),
    )
    conn.commit()


PERSON_SORT_NAME_OVERRIDES: dict[str, str] = {
    # French compound surname
    "Louis-Charles Mahé de La Bourdonnais": "La Bourdonnais, Louis-Charles Mahé de",
    # Dutch / particle surnames
    "Loek Van Wely": "Van Wely, Loek",
    "Nick DeFirmian": "DeFirmian, Nick",
    # Spanish / Latin American double surnames (paternal surname first)
    "Carlos Torre Repetto": "Torre Repetto, Carlos",
    "Francisco Vallejo Pons": "Vallejo Pons, Francisco",
    "Julio Becerra Rivero": "Becerra Rivero, Julio",
    "Julio Granda Zuniga": "Granda Zuniga, Julio",
    "Leinier Dominguez Perez": "Dominguez Perez, Leinier",
    "Miguel Illescas Cordoba": "Illescas Cordoba, Miguel",
    # Chinese & Vietnamese surname-first names
    "Bu Xiangzhi": "Bu, Xiangzhi",
    "Ding Liren": "Ding, Liren",
    "Hou Yifan": "Hou, Yifan",
    "Le Quang Liem": "Le, Quang Liem",
    "Li Chao": "Li, Chao",
    "Ni Hua": "Ni, Hua",
    "Wang Hao": "Wang, Hao",
    "Wang Yue": "Wang, Yue",
    "Wei Yi": "Wei, Yi",
    "Xie Jun": "Xie, Jun",
    "Xu Yuhua": "Xu, Yuhua",
    "Ye Jiangchuan": "Ye, Jiangchuan",
    "Yu Yangyi": "Yu, Yangyi",
    "Zhu Chen": "Zhu, Chen",
    # South Indian / traditional names (explicit chess-encyclopedia forms)
    "Dommaraju Gukesh": "Gukesh, Dommaraju",
    "Koneru Humpy": "Koneru, Humpy",
    "Krishnan Sasikiran": "Sasikiran, Krishnan",
    "Mir Sultan Khan": "Sultan Khan, Mir",
    "Pentala Harikrishna": "Harikrishna, Pentala",
    "Rameshbabu Praggnanandhaa": "Praggnanandhaa, Rameshbabu",
    "Viswanathan Anand": "Anand, Viswanathan",
}


def person_sort_name(title: str, kind: str = "person") -> str:
    """Return explicit Last, First sort/display form for person entries."""
    clean = (title or "").strip()
    if kind != "person" or not clean:
        return clean
    if clean in PERSON_SORT_NAME_OVERRIDES:
        return PERSON_SORT_NAME_OVERRIDES[clean]
    if "," in clean:
        return clean
    parts = clean.split()
    if len(parts) < 2:
        return clean
    return f"{parts[-1]}, {' '.join(parts[:-1])}"


def letter_for(title: str) -> str:
    folded = fold_diacritics(title).strip()
    if not folded:
        return "#"
    first = folded[0].upper()
    return first if "A" <= first <= "Z" else "#"


def load_seed(seed_path: Path) -> dict[str, Any]:
    with seed_path.open(encoding="utf-8") as handle:
        return json.load(handle)


def seed_fingerprint(seed_path: Path) -> str:
    return hashlib.sha256(seed_path.read_bytes()).hexdigest()


def normalize_aliases(raw: Any) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        values = raw
    else:
        values = [raw]
    aliases: list[str] = []
    seen: set[str] = set()
    for item in values:
        text = str(item).strip()
        if not text:
            continue
        key = fold_diacritics(text).lower()
        if key in seen:
            continue
        seen.add(key)
        aliases.append(text)
    return aliases


def _safe_fts_tokens(query: str) -> tuple[list[str], bool]:
    """Return (FTS5 tokens, requires_literal_check)."""
    folded = fold_diacritics(query or "").strip()
    if not folded:
        return [], False
    raw_words = [w for w in folded.split() if w]
    needs_literal = any(bool(NOISY_SYMBOL_RE.search(w)) for w in raw_words)
    tokens: list[str] = []
    for word in raw_words:
        for part in ALNUM_TOKEN_RE.findall(word.replace('"', " ")):
            tokens.append(part.lower())
    return tokens, needs_literal


def query_tokens(query: str) -> list[str]:
    tokens, _ = _safe_fts_tokens(query)
    return tokens


def text_tokens(text: str) -> list[str]:
    return query_tokens(text)


def tokens_match(query: list[str], candidate: list[str]) -> bool:
    if not query or not candidate:
        return False
    return all(any(token.startswith(part) for token in candidate) for part in query)


def matched_alias_for(query: str, title: str, aliases: Iterable[str]) -> str | None:
    """Return the alias that explains a hit when the canonical title did not match."""
    parts = query_tokens(query)
    if not parts:
        return None
    if tokens_match(parts, text_tokens(title)):
        return None
    ranked: list[tuple[int, int, str]] = []
    folded_query = " ".join(parts)
    for alias in aliases:
        alias_parts = text_tokens(alias)
        if not tokens_match(parts, alias_parts):
            continue
        folded_alias = " ".join(alias_parts)
        exact = 0 if folded_alias == folded_query else 1
        ranked.append((exact, len(folded_alias), alias))
    if not ranked:
        return None
    ranked.sort()
    return ranked[0][2]


def replace_entries(conn: sqlite3.Connection, entries: Iterable[dict[str, Any]]) -> None:
    conn.execute("DELETE FROM entries")
    conn.execute("DELETE FROM entries_fts")
    for entry in entries:
        aliases = normalize_aliases(entry.get("aliases"))
        alias_text = " ".join(aliases)
        extra = {
            key: value
            for key, value in entry.items()
            if key
            not in {
                "id",
                "kind",
                "title",
                "aliases",
                "summary",
                "body",
                "route",
            }
        }
        title = entry["title"]
        kind = entry["kind"]
        sort_name = entry.get("sort_name") or person_sort_name(title, kind)
        conn.execute(
            """
            INSERT INTO entries(
                id, kind, title, sort_title, aliases, aliases_json,
                summary, body, route, letter, extra_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry["id"],
                kind,
                title,
                fold_diacritics(sort_name).lower(),
                alias_text,
                json.dumps(aliases, ensure_ascii=False),
                entry.get("summary", ""),
                entry.get("body", ""),
                entry["route"],
                letter_for(sort_name),
                json.dumps(extra, ensure_ascii=False),
            ),
        )
        conn.execute(
            """
            INSERT INTO entries_fts(id, title, aliases, summary, body)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                entry["id"],
                title,
                alias_text,
                entry.get("summary", ""),
                entry.get("body", ""),
            ),
        )
    conn.commit()


def _row_aliases(row: sqlite3.Row) -> list[str]:
    raw = row["aliases_json"] if "aliases_json" in row.keys() else "[]"
    try:
        parsed = json.loads(raw or "[]")
    except json.JSONDecodeError:
        parsed = []
    if isinstance(parsed, list) and parsed:
        return [str(item) for item in parsed]
    return [part for part in str(row["aliases"] or "").split() if part]


def _build_extra_search_rows(data_root: Path) -> list[dict[str, Any]]:
    """Build supplemental search rows for bibliography, press, achievements, and media."""
    content_dir = data_root / "content"
    rows: list[dict[str, Any]] = []
    if not content_dir.is_dir():
        return rows

    def read_obj(name: str) -> dict[str, Any]:
        path = content_dir / name
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    bib = read_obj("bibliography.json")
    pages = bib.get("pages") or {}
    for source in bib.get("sources") or []:
        sid = str(source.get("id") or "").strip()
        if not sid:
            continue
        page = pages.get(sid.lower()) or {}
        title = str(source.get("title") or sid)
        creator = str(source.get("creator") or "")
        aliases = normalize_aliases([sid, creator, page.get("archive") or ""])
        rows.append(
            {
                "id": f"source.{sid.lower()}",
                "kind": "source",
                "title": f"{sid} — {title}",
                "aliases": aliases,
                "summary": str(source.get("citation") or page.get("notes") or ""),
                "body": " ".join(
                    str(part)
                    for part in (
                        creator,
                        page.get("archive") or "",
                        source.get("status") or "",
                        source.get("rights_code") or "",
                        page.get("notes") or "",
                    )
                    if part
                ),
                "route": f"#/source/{sid.lower()}",
            }
        )

    press = read_obj("press.json")
    for bucket, route in (("newspaper_coverage", "#/newspapers"), ("magazine_coverage", "#/magazines")):
        for item in press.get(bucket) or []:
            pid = str(item.get("id") or "").strip()
            headline = str(item.get("headline") or pid)
            if not pid:
                continue
            aliases = normalize_aliases([item.get("publication") or "", item.get("author") or ""])
            rows.append(
                {
                    "id": f"press.{pid}",
                    "kind": "press",
                    "title": headline,
                    "aliases": aliases,
                    "summary": str(item.get("original_summary") or ""),
                    "body": " ".join(
                        str(part)
                        for part in (
                            item.get("publication") or "",
                            item.get("author") or "",
                            item.get("date") or "",
                            item.get("archive_reference") or "",
                        )
                        if part
                    ),
                    "route": route,
                }
            )

    ach = read_obj("achievements.json")
    for item in ach.get("achievements") or []:
        slug = str(item.get("slug") or "").strip()
        if not slug:
            continue
        subject = item.get("person_or_subject") or {}
        aliases = normalize_aliases([subject.get("name") or "", *(subject.get("aliases") or [])])
        rows.append(
            {
                "id": f"achievement.{slug}",
                "kind": "achievement",
                "title": str(item.get("title") or slug),
                "aliases": aliases,
                "summary": str(item.get("summary") or ""),
                "body": " ".join(
                    str(part)
                    for part in (
                        item.get("category") or "",
                        item.get("date") or "",
                        subject.get("name") or "",
                    )
                    if part
                ),
                "route": "#/achievements",
            }
        )

    media = read_obj("media.json")
    for plate in media.get("plates") or []:
        pid = str(plate.get("id") or "").strip()
        if not pid:
            continue
        aliases = normalize_aliases([pid, plate.get("creator") or "", plate.get("institution") or ""])
        rows.append(
            {
                "id": f"media.{pid.lower()}",
                "kind": "media",
                "title": str(plate.get("title") or pid),
                "aliases": aliases,
                "summary": str(plate.get("caption") or ""),
                "body": " ".join(
                    str(part)
                    for part in (
                        plate.get("creator") or "",
                        plate.get("institution") or "",
                        plate.get("accession") or "",
                        plate.get("credit") or "",
                    )
                    if part
                ),
                "route": "#/library",
            }
        )
    for track in media.get("audio") or []:
        tid = str(track.get("id") or "").strip()
        if not tid:
            continue
        aliases = normalize_aliases([tid, track.get("performer") or "", track.get("composer") or ""])
        rows.append(
            {
                "id": f"media.{tid.lower()}",
                "kind": "media",
                "title": str(track.get("title") or tid),
                "aliases": aliases,
                "summary": str(track.get("caption") or ""),
                "body": " ".join(
                    str(part)
                    for part in (
                        track.get("performer") or "",
                        track.get("composer") or "",
                        track.get("institution") or "",
                        track.get("label_catalog") or "",
                        track.get("attribution") or "",
                    )
                    if part
                ),
                "route": "#/library",
            }
        )
    return rows


def ensure_extra_search_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS extra_search (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            aliases TEXT NOT NULL DEFAULT '',
            aliases_json TEXT NOT NULL DEFAULT '[]',
            summary TEXT NOT NULL DEFAULT '',
            body TEXT NOT NULL DEFAULT '',
            route TEXT NOT NULL,
            letter TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS extra_search_fts USING fts5(
            id UNINDEXED,
            title,
            aliases,
            summary,
            body,
            tokenize = 'unicode61 remove_diacritics 2'
        );
        """
    )


def populate_extra_search(conn: sqlite3.Connection, data_root: Path) -> int:
    ensure_extra_search_schema(conn)
    rows = _build_extra_search_rows(data_root)
    conn.execute("DELETE FROM extra_search")
    conn.execute("DELETE FROM extra_search_fts")
    for item in rows:
        aliases = normalize_aliases(item.get("aliases"))
        alias_text = " ".join(aliases)
        title = item["title"]
        conn.execute(
            """
            INSERT INTO extra_search(
                id, kind, title, aliases, aliases_json, summary, body, route, letter
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["kind"],
                title,
                alias_text,
                json.dumps(aliases, ensure_ascii=False),
                item.get("summary", ""),
                item.get("body", ""),
                item["route"],
                letter_for(title),
            ),
        )
        conn.execute(
            """
            INSERT INTO extra_search_fts(id, title, aliases, summary, body)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                title,
                alias_text,
                item.get("summary", ""),
                item.get("body", ""),
            ),
        )
    conn.commit()
    return len(rows)


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = ? LIMIT 1",
        (name,),
    ).fetchone()
    return row is not None


def _row_matches_literal(row: sqlite3.Row, needle: str) -> bool:
    haystack = fold_diacritics(
        " ".join(str(row[col] or "") for col in ("title", "aliases", "summary", "body"))
    ).lower()
    return needle in haystack


def _title_match_bucket(
    needle: str,
    tokens: list[str],
    kind: str,
    title: str,
    aliases: list[str],
) -> int:
    """Rank primary exact/title matches ahead of body-only and non-person mentions."""
    folded_title = fold_diacritics(title or "").lower().strip()
    folded_aliases = [fold_diacritics(a).lower().strip() for a in aliases]
    if needle == folded_title or needle in folded_aliases:
        return 0
    title_words = ALNUM_TOKEN_RE.findall(folded_title)
    title_word_set = set(title_words)
    alias_words = {w for a in folded_aliases for w in ALNUM_TOKEN_RE.findall(a)}
    is_person = kind == "person"
    if tokens and kind == "event" and len(tokens) >= 2 and all(tok in title_word_set for tok in tokens):
        return 0
    if tokens and all(tok in title_word_set for tok in tokens):
        return 1 if is_person else 2
    if tokens and all(tok in title_word_set or tok in alias_words for tok in tokens):
        return 1 if is_person else 2
    combined_words = title_word_set | alias_words
    if tokens and all(any(w.startswith(tok) for w in combined_words) for tok in tokens):
        return 3
    return 4


def search(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[dict[str, Any]]:
    cleaned = (query or "").strip()
    if not cleaned:
        return []
    tokens, needs_literal = _safe_fts_tokens(cleaned)
    if not tokens:
        return []
    match = " ".join(f'"{tok}"*' for tok in tokens)
    needle = fold_diacritics(cleaned).lower()
    fetch_limit = max(limit * 5, 100)

    def collect(table: str, fts_table: str, tier: int) -> list[tuple[int, int, float, dict[str, Any]]]:
        try:
            rows = conn.execute(
                f"""
                SELECT e.id, e.kind, e.title, e.summary, e.body, e.route, e.letter,
                       e.aliases, e.aliases_json,
                       bm25({fts_table}) AS rank
                FROM {fts_table}
                JOIN {table} e ON e.id = {fts_table}.id
                WHERE {fts_table} MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (match, fetch_limit),
            ).fetchall()
        except sqlite3.OperationalError:
            return []
        collected: list[tuple[int, int, float, dict[str, Any]]] = []
        for row in rows:
            if needs_literal and not _row_matches_literal(row, needle):
                continue
            aliases = _row_aliases(row)
            bucket = _title_match_bucket(needle, tokens, row["kind"], row["title"], aliases)
            item = {
                "id": row["id"],
                "kind": row["kind"],
                "title": row["title"],
                "summary": row["summary"],
                "route": row["route"],
                "letter": row["letter"],
                "rank": row["rank"],
                "aliases": aliases,
                "matched_alias": matched_alias_for(cleaned, row["title"], aliases),
            }
            collected.append((tier, bucket, float(row["rank"]), item))
        return collected

    combined = collect("entries", "entries_fts", 0)
    if _table_exists(conn, "extra_search_fts") and _table_exists(conn, "extra_search"):
        combined.extend(collect("extra_search", "extra_search_fts", 1))
    combined.sort(key=lambda tup: (tup[0], tup[1], tup[2]))
    return [item for _, _, _, item in combined[:limit]]


def group_typeahead(results: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = {kind: [] for kind, _label in TYPEAHEAD_GROUPS}
    for row in results:
        kind = row.get("kind")
        if kind in buckets:
            buckets[kind].append(row)
    groups: list[dict[str, Any]] = []
    for kind, label in TYPEAHEAD_GROUPS:
        items = buckets[kind]
        if items:
            groups.append({"kind": kind, "label": label, "results": items})
    return groups


def list_entries(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, kind, title, sort_title, summary, route, letter, extra_json
        FROM entries
        ORDER BY sort_title, title
        """
    ).fetchall()
    result: list[dict[str, Any]] = []
    for row in rows:
        item = {
            "id": row["id"],
            "kind": row["kind"],
            "title": row["title"],
            "summary": row["summary"],
            "route": row["route"],
            "letter": row["letter"],
        }
        try:
            extra = json.loads(row["extra_json"] or "{}")
        except (TypeError, ValueError):
            extra = {}
        sort_name = extra.get("sort_name") or person_sort_name(row["title"], row["kind"])
        item["sort_name"] = sort_name
        result.append(item)
    return result


def get_entry(conn: sqlite3.Connection, entry_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    return dict(row) if row else None


def read_schema_state(db_path: Path, seed_path: Path) -> dict[str, Any]:
    state = {
        "exists": db_path.exists() and seed_path.exists(),
        "version": None,
        "seed_matches": False,
        "has_aliases": False,
    }
    if not state["exists"]:
        return state
    conn = connect(db_path)
    try:
        version = conn.execute(
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone()
        fingerprint = conn.execute(
            "SELECT value FROM meta WHERE key = 'seed_sha256'"
        ).fetchone()
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(entries)").fetchall()
        }
    except sqlite3.Error:
        return state
    finally:
        conn.close()
    state["version"] = version[0] if version else None
    state["has_aliases"] = "aliases_json" in columns
    state["seed_matches"] = bool(fingerprint and fingerprint[0] == seed_fingerprint(seed_path))
    return state


def _infer_data_root(seed_path: Path) -> Path | None:
    if seed_path.parent.name == "content" and (seed_path.parent / "bibliography.json").is_file():
        return seed_path.parent.parent
    return None


def refresh_search_index(db_path: Path, seed_path: Path) -> None:
    conn = connect(db_path)
    try:
        seed = load_seed(seed_path)
        replace_entries(conn, seed["entries"])
        inferred = _infer_data_root(seed_path)
        if inferred is not None:
            populate_extra_search(conn, inferred)
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
            ("seed_label", seed.get("label", "stage0")),
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
            ("seed_sha256", seed_fingerprint(seed_path)),
        )
        conn.commit()
    finally:
        conn.close()


def database_is_current(db_path: Path, seed_path: Path) -> bool:
    state = read_schema_state(db_path, seed_path)
    if not state["exists"]:
        return False
    if state["version"] not in READABLE_SCHEMA_VERSIONS:
        return False
    if not state["has_aliases"]:
        return False
    return bool(state["seed_matches"] and state["version"] == str(SCHEMA_VERSION))


def rebuild_database(db_path: Path, seed_path: Path) -> sqlite3.Connection:
    if db_path.exists():
        db_path.unlink()
    wal = Path(str(db_path) + "-wal")
    shm = Path(str(db_path) + "-shm")
    if wal.exists():
        wal.unlink()
    if shm.exists():
        shm.unlink()
    conn = connect(db_path)
    init_schema(conn)
    seed = load_seed(seed_path)
    replace_entries(conn, seed["entries"])
    inferred = _infer_data_root(seed_path)
    if inferred is not None:
        populate_extra_search(conn, inferred)
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
        ("seed_label", seed.get("label", "stage0")),
    )
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
        ("seed_sha256", seed_fingerprint(seed_path)),
    )
    conn.commit()
    return conn
