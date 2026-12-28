"""Copy verified Stage 2 tournament PGNs and write sidecar manifests."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from chessopedia.pgn_collection import parse_collection_file
from chessopedia.storage import sha256_file

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE_CANDIDATES = (
    Path("/tmp/chessopedia-stage2/pgn-cache"),
    DATA / "tournaments" / "_cache",
)

RIGHTS_TERMS = (
    "No explicit license stated; files page says 'available for download, completely free' "
    "(checked 2026-12-26); footer 'Copyright © 2025 64 Squares.'"
)

TOURNAMENTS = [
    {
        "slug": "london-1851",
        "id": "col.bundled.london-1851",
        "import_id": "pgn-london1851-pgnmentor",
        "filename": "London1851.pgn",
        "title": "London 1851 International Chess Tournament",
        "tournament_id": "catalog.london-1851-international-chess-tournament",
        "catalog_id": "catalog.london-1851-international-chess-tournament",
        "catalog_slug": "london-1851-international-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/London1851.pgn",
        "expected_sha256": "fbf8969a11b4e447351fc33c3ed0a4ca57ad5181ee110e53eff99266ecb8f15e",
        "expected_games": 251,
        "main_event_labels": ["London"],
        "main_event_games": 85,
        "notes": [
            "Main event games carry Event label London (85). Other labels are side events and stay available through the Section filter.",
            "In the London section the Round tag is the game number within a match, not the knockout stage.",
            "End day 15 July 1851 rests on Chessmetrics alone: UNVERIFIED / INCOMPLETE.",
        ],
    },
    {
        "slug": "hastings-1895",
        "id": "col.bundled.hastings-1895",
        "import_id": "pgn-hastings1895-pgnmentor",
        "filename": "Hastings1895.pgn",
        "title": "Hastings 1895 International Chess Congress",
        "tournament_id": "catalog.hastings-1895-international-chess-congress",
        "catalog_id": "catalog.hastings-1895-international-chess-congress",
        "catalog_slug": "hastings-1895-international-chess-congress",
        "source_url": "https://www.pgnmentor.com/events/Hastings1895.pgn",
        "expected_sha256": "a0025e854e468c0d71f628fda083f9f9c37b063c592fecb5efb3aa0abb36c8e9",
        "expected_games": 231,
        "main_event_labels": ["Hastings"],
        "notes": ["Round is ? for all 231 games. Rounds are not inferred from file order."],
    },
    {
        "slug": "st-petersburg-1914",
        "id": "col.bundled.st-petersburg-1914",
        "import_id": "pgn-stpetersburg1914-pgnmentor",
        "filename": "StPetersburg1914.pgn",
        "title": "St. Petersburg 1914 International Chess Tournament",
        "tournament_id": "catalog.st-petersburg-1914-international-chess-tournament",
        "catalog_id": "catalog.st-petersburg-1914-international-chess-tournament",
        "catalog_slug": "st-petersburg-1914-international-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/StPetersburg1914.pgn",
        "expected_sha256": "29d53a3030d8a37eabdad3a30672e86d215245cada5cdf76022f876551285c88",
        "expected_games": 140,
        "main_event_labels": ["St Petersburg prel", "St Petersburg f"],
        "main_event_games": 75,
        "notes": [
            "Main tournament: St Petersburg prel (55) + St Petersburg f (20).",
            "St Petersburg (64) and St Petersburg+ (1) are kept as separate sections. Their identity as a concurrent side event is UNVERIFIED / INCOMPLETE.",
            "Exact playing hall: UNVERIFIED / INCOMPLETE.",
        ],
    },
    {
        "slug": "new-york-1924",
        "id": "col.bundled.new-york-1924",
        "import_id": "pgn-ny1924-pgnmentor",
        "filename": "NewYork1924.pgn",
        "title": "New York 1924 International Chess Tournament",
        "tournament_id": "event.new-york-1924",
        "catalog_id": "catalog.new-york-1924-international-chess-tournament",
        "article_slug": "new-york-1924",
        "catalog_slug": "new-york-1924-international-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/NewYork1924.pgn",
        "expected_sha256": "e617d7d8793bfc35bf37b5a81231370f2643276973895d0ff0eea2ed6555b5dc",
        "expected_games": 110,
        "main_event_labels": ["New York"],
        "notes": [
            "Round is ? for all 110 games. File order is not round order.",
            "Stage 1 games #21, #90, #100 and #106 keep their documented rounds.",
        ],
    },
    {
        "slug": "bled-1931",
        "id": "col.bundled.bled-1931",
        "import_id": "pgn-bled1931-pgnmentor",
        "filename": "Bled1931.pgn",
        "title": "Bled 1931 International Chess Tournament",
        "tournament_id": "catalog.bled-1931-international-chess-tournament",
        "catalog_id": "catalog.bled-1931-international-chess-tournament",
        "catalog_slug": "bled-1931-international-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/Bled1931.pgn",
        "expected_sha256": "84a2ab7f1c648cb2149353b04ab398e4618845f2e0aff17d077c96f7f8215a95",
        "expected_games": 182,
        "main_event_labels": ["Bled"],
        "notes": [
            "Round is ? for all games.",
            "Edo Ratings dates 22 August – 29 September 1931 conflict with 23 August – 20 September 1931: UNVERIFIED / INCOMPLETE.",
        ],
    },
    {
        "slug": "nottingham-1936",
        "id": "col.bundled.nottingham-1936",
        "import_id": "pgn-nottingham1936-pgnmentor",
        "filename": "Nottingham1936.pgn",
        "title": "Nottingham 1936 International Chess Tournament",
        "tournament_id": "catalog.nottingham-1936-international-chess-tournament",
        "catalog_id": "catalog.nottingham-1936-international-chess-tournament",
        "catalog_slug": "nottingham-1936-international-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/Nottingham1936.pgn",
        "expected_sha256": "ed97a10af1646238d35b3e0291ce5cb4b6febfe04ff782fcc62ab8f4dff0ad15",
        "expected_games": 105,
        "main_event_labels": ["Nottingham"],
        "notes": ["Round is ? for all games."],
    },
    {
        "slug": "avro-1938",
        "id": "col.bundled.avro-1938",
        "import_id": "pgn-avro1938-pgnmentor",
        "filename": "AVRO1938.pgn",
        "title": "AVRO 1938 Chess Tournament",
        "tournament_id": "catalog.avro-1938-chess-tournament",
        "catalog_id": "catalog.avro-1938-chess-tournament",
        "catalog_slug": "avro-1938-chess-tournament",
        "source_url": "https://www.pgnmentor.com/events/AVRO1938.pgn",
        "expected_sha256": "76519633636da8cff9bc03dc15ff580b1dd4cac44bf5147c23c7d8bfd9fd9e31",
        "expected_games": 56,
        "main_event_labels": ["AVRO"],
        "notes": ["Round is ? for all games. Site is Holland for 54 games and Amsterdam for 2."],
    },
    {
        "slug": "world-championship-1948",
        "id": "col.bundled.world-championship-1948",
        "import_id": "pgn-worldchamp1948-pgnmentor",
        "filename": "WorldChamp1948.pgn",
        "title": "World Chess Championship 1948",
        "tournament_id": "catalog.world-chess-championship-1948",
        "catalog_id": "catalog.world-chess-championship-1948",
        "catalog_slug": "world-chess-championship-1948",
        "source_url": "https://www.pgnmentor.com/events/WorldChamp1948.pgn",
        "expected_sha256": "3212112223974b4617b1d683667727a612bab18cdfa12991595da55e6848456b",
        "expected_games": 50,
        "main_event_labels": ["World Championship 18th"],
        "notes": [
            "Site tag is NLD/URS for all games; the archive does not say which games were played in The Hague and which in Moscow.",
            "Closing date 16–17 May 1948: UNVERIFIED / INCOMPLETE because sources differ.",
        ],
    },
    {
        "slug": "zurich-1953",
        "id": "col.bundled.zurich-1953",
        "import_id": "pgn-candidates1953-pgnmentor",
        "filename": "Candidates1953.pgn",
        "title": "Zurich 1953 Candidates Tournament",
        "tournament_id": "catalog.zurich-1953-candidates-tournament",
        "catalog_id": "catalog.zurich-1953-candidates-tournament",
        "catalog_slug": "zurich-1953-candidates-tournament",
        "source_url": "https://www.pgnmentor.com/events/Candidates1953.pgn",
        "expected_sha256": "8c1a3c8f4a8add332c384d07faad74cbc9f15b5b13b8f47a41bed61f631d4651",
        "expected_games": 210,
        "main_event_labels": ["Candidats Tournament"],
        "notes": [
            "Event tag is spelled Candidats Tournament in the source file.",
            "Overall span 28/29/30 August – 23/24 October 1953: UNVERIFIED / INCOMPLETE because sources differ.",
        ],
    },
    {
        "slug": "santa-monica-1966",
        "id": "col.bundled.santa-monica-1966",
        "import_id": "pgn-santamonica1966-pgnmentor",
        "filename": "SantaMonica1966.pgn",
        "title": "Second Piatigorsky Cup (Santa Monica 1966)",
        "tournament_id": "catalog.second-piatigorsky-cup",
        "catalog_id": "catalog.second-piatigorsky-cup",
        "catalog_slug": "second-piatigorsky-cup",
        "source_url": "https://www.pgnmentor.com/events/SantaMonica1966.pgn",
        "expected_sha256": "4fb9253ae4f2e8b8c9bf31831114b52c6762c1e2228956c2e213d5d6ae24bc8a",
        "expected_games": 90,
        "main_event_labels": ["Santa Monica"],
        "notes": [],
    },
    {
        "slug": "palma-1970",
        "id": "col.bundled.palma-1970",
        "import_id": "pgn-interzonal1970-pgnmentor",
        "filename": "Interzonal1970.pgn",
        "title": "Palma de Mallorca 1970 Interzonal Tournament",
        "tournament_id": "catalog.palma-de-mallorca-1970-interzonal-tournament",
        "catalog_id": "catalog.palma-de-mallorca-1970-interzonal-tournament",
        "catalog_slug": "palma-de-mallorca-1970-interzonal-tournament",
        "source_url": "https://www.pgnmentor.com/events/Interzonal1970.pgn",
        "expected_sha256": "a53063c6a701817dc26c914bcd2ae902986d88c4142189f587a5956a1e802fef",
        "expected_games": 276,
        "main_event_labels": ["Palma de Mallorca Interzonal"],
        "notes": [
            "Round 23 Fischer–Panno is stored as 1.c4 1-0 and is flagged as a possible forfeit, not a played miniature.",
            "Exact playing hall: UNVERIFIED / INCOMPLETE.",
        ],
    },
    {
        "slug": "linares-1994",
        "id": "col.bundled.linares-1994",
        "import_id": "pgn-linares1994-pgnmentor",
        "filename": "Linares1994.pgn",
        "title": "Linares 1994",
        "tournament_id": "catalog.linares-1994",
        "catalog_id": "catalog.linares-1994",
        "catalog_slug": "linares-1994",
        "source_url": "https://www.pgnmentor.com/events/Linares1994.pgn",
        "expected_sha256": "be3c95a0cc90e88c6f26e815490f72008f25c04a0c9074f0d34af80ac1b485c0",
        "expected_games": 91,
        "main_event_labels": ["Linares"],
        "notes": [
            "Catalog stub remains UNVERIFIED / INCOMPLETE.",
            "Start day 12 vs 23 February 1994: UNVERIFIED / INCOMPLETE.",
            "Exact playing hall: UNVERIFIED / INCOMPLETE.",
        ],
    },
]


def cache_dir() -> Path:
    for path in CACHE_CANDIDATES:
        if path.is_dir():
            return path
    raise FileNotFoundError("Stage 2 PGN cache is missing")


def compile_tournaments(cache: Path | None = None) -> list[dict]:
    source_root = cache or cache_dir()
    written = []
    for item in TOURNAMENTS:
        source = source_root / item["filename"]
        digest = sha256_file(source)
        if digest != item["expected_sha256"]:
            raise ValueError(f"{item['filename']} checksum mismatch")
        dest_dir = DATA / "tournaments" / item["slug"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / item["filename"]
        shutil.copy2(source, dest)
        parsed = parse_collection_file(dest, strip_annotations=True)
        if parsed["game_count"] != item["expected_games"]:
            raise ValueError(f"{item['filename']} game count {parsed['game_count']} != {item['expected_games']}")
        games_path = dest_dir / f"{item['slug']}.games.json"
        games_path.write_text(
            json.dumps(
                {
                    "source_sha256": parsed["source_sha256"],
                    "game_count": parsed["game_count"],
                    "games": parsed["games"],
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        sidecar = {
            "id": item["id"],
            "import_id": item["import_id"],
            "import_track": "bundled_vetted_archive",
            "collection_kind": "tournament",
            "filename": item["filename"],
            "title": item["title"],
            "tournament_id": item["tournament_id"],
            "catalog_id": item["catalog_id"],
            "catalog_slug": item["catalog_slug"],
            "article_slug": item.get("article_slug"),
            "source_name": "PGN Mentor",
            "source_url": item["source_url"],
            "source_archive": f"events/{item['filename']}",
            "access_verified_date": "2026-12-26",
            "retrieved": "2026-12-26",
            "source_license_or_terms": RIGHTS_TERMS,
            "source_sha256": parsed["source_sha256"],
            "source_bytes": parsed["source_bytes"],
            "encoding": parsed["encoding"],
            "line_endings": parsed["line_endings"],
            "cleaned_archive_sha256": parsed["cleaned_archive_sha256"],
            "cleaning_policy_applied": "clean_room_v1",
            "game_count": parsed["game_count"],
            "main_event_labels": item["main_event_labels"],
            "main_event_games": item.get("main_event_games"),
            "rights_note": "Moves and factual headers only; annotations removed.",
            "rights_status": "facts_only",
            "annotations_cleared": 0,
            "bundle_tier": "safe_to_bundle_offline",
            "attribution_credit_line": (
                f"Game scores: {item['title']} tournament file, PGN Mentor (pgnmentor.com), "
                "accessed December 26, 2026. Moves and factual headers only."
            ),
            "provenance": (
                f"PGN Mentor (pgnmentor.com); source archive events/{item['filename']}; "
                "retrieved 2026-12-26. Raw PGN preserved verbatim."
            ),
            "notes": item.get("notes") or [],
            "stripped_elements_summary": parsed["totals"],
        }
        sidecar_path = dest_dir / f"{item['slug']}.json"
        sidecar_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(sidecar)
    index = {
        "label": "Chessopedia Stage 2 bundled tournament collections",
        "collections": [
            {
                "id": item["id"],
                "slug": item["slug"],
                "title": item["title"],
                "tournament_id": item["tournament_id"],
                "catalog_slug": item["catalog_slug"],
                "article_slug": item.get("article_slug"),
                "game_count": item["expected_games"],
            }
            for item in TOURNAMENTS
        ],
    }
    (DATA / "tournaments" / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return written


if __name__ == "__main__":
    rows = compile_tournaments()
    print(f"Compiled {len(rows)} tournament collections")
