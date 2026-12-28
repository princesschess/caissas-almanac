"""Offline content and provenance validator for Chessopedia."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import re

from chessopedia.content import CONTENT_FILES, load_content
from chessopedia.paths import PathSafetyError, safe_join
from chessopedia.pgn import replay_pgn
from chessopedia.pgn_collection import parse_collection_file
from chessopedia.storage import sha256_file

CITE_RE = re.compile(r"\[((?:CH|PL|GM|BK|WH|IM)-\d+|CIT-[A-Z0-9-]+)\]")
LINK_RE = re.compile(r"\[\[([a-z0-9-]+)\]\]")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data"

DATE_PRECISIONS = {"year", "month", "day", "range", "approximate"}
COMPLETENESS = {"verified", "stub", "unverified"}
RELATIONSHIP_BASES = {"same year", "during the event", "same place"}
UNCLEAR_RIGHTS = {"unclear", "unknown", "rights-unclear", "unresolved"}


class ValidationError(Exception):
    """Raised when the content pack cannot be read."""


def _err(errors: list[str], path: str, record: str, message: str) -> None:
    errors.append(f"{path}: {record}: {message}")


def _load(data_root: Path) -> dict[str, Any]:
    try:
        return load_content(data_root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise ValidationError(f"{data_root}: cannot read content pack ({exc})") from exc


def _check_date(errors: list[str], path: str, record: str, value: Any) -> None:
    if not isinstance(value, dict):
        _err(errors, path, record, "date must be an object with start_iso, end_iso, precision, and display_label")
        return
    missing = [field for field in ("start_iso", "end_iso", "precision", "display_label") if not value.get(field)]
    if missing:
        _err(errors, path, record, "date missing " + ", ".join(missing))
        return
    precision = value["precision"]
    if precision not in DATE_PRECISIONS:
        _err(errors, path, record, f"date precision {precision!r} is not one of {sorted(DATE_PRECISIONS)}")
    start = str(value["start_iso"])
    end = str(value["end_iso"])
    if precision in {"year", "month"} and (start.endswith("-01-01") or end.endswith("-01-01")):
        _err(
            errors,
            path,
            record,
            f"partial date {start!r} silently inserts January 1; use precision {precision!r} without -01-01",
        )
    if precision == "month" and (start.endswith("-01") and len(start) == 10):
        _err(errors, path, record, f"month precision date {start!r} silently inserts day 01")
    if precision == "year" and len(start) != 4:
        _err(errors, path, record, f"year precision date {start!r} must be YYYY, not a padded calendar day")


def _check_citations(
    errors: list[str],
    path: str,
    record: str,
    citations: Any,
    source_ids: set[str],
    *,
    required: bool,
) -> None:
    if citations is None:
        citations = []
    if not isinstance(citations, list):
        _err(errors, path, record, "citations must be a list of source IDs")
        return
    if required and not citations:
        _err(errors, path, record, "missing citation; add at least one bibliography source ID")
    for cite in citations:
        if cite not in source_ids:
            _err(errors, path, record, f"unknown citation ID {cite}")


def _check_completeness(errors: list[str], path: str, record: str, value: Any) -> None:
    if value not in COMPLETENESS:
        _err(
            errors,
            path,
            record,
            "missing completeness flag; use verified, stub, or unverified",
        )


def _check_links(
    errors: list[str],
    path: str,
    record: str,
    refs: Any,
    entity_ids: set[str],
    label: str,
) -> None:
    if not refs:
        return
    if isinstance(refs, str):
        refs = [refs]
    for ref in refs:
        if not ref:
            continue
        if ref not in entity_ids:
            _err(errors, path, record, f"dead internal link {label} {ref}")


def validate_content(data_root: Path | None = None) -> list[str]:
    root = Path(data_root) if data_root else DEFAULT_DATA
    errors: list[str] = []
    try:
        pack = _load(root)
    except ValidationError as exc:
        return [str(exc)]

    for name in CONTENT_FILES:
        if not (root / "content" / name).is_file():
            errors.append(f"data/content/{name}: missing content file")

    sources = pack["bibliography"].get("sources") or []
    source_ids = {item.get("id") for item in sources if item.get("id")}
    if not source_ids:
        errors.append("data/content/bibliography.json: register: no source IDs found")

    entities = pack["entities"].get("entries") or []
    entity_ids = {item.get("id") for item in entities if item.get("id")}
    entity_path = "data/content/entities.json"
    for item in entities:
        record = item.get("id") or "<missing id>"
        _check_completeness(errors, entity_path, record, item.get("completeness"))
        if item.get("date"):
            _check_date(errors, entity_path, record, item.get("date"))
        _check_links(errors, entity_path, record, item.get("related_ids"), entity_ids, "related_ids")
        kind = item.get("kind")
        required = kind in {"book"}
        _check_citations(
            errors,
            entity_path,
            record,
            item.get("citations"),
            source_ids,
            required=required,
        )

    articles_path = "data/content/articles.json"
    for article in pack["articles"].get("articles") or []:
        record = article.get("id") or article.get("slug") or "<article>"
        _check_completeness(errors, articles_path, record, article.get("completeness"))
        _check_links(errors, articles_path, record, article.get("entity_id"), entity_ids, "entity_id")
        _check_links(errors, articles_path, record, article.get("related_ids"), entity_ids, "related_ids")
        _check_links(errors, articles_path, record, article.get("game_id"), entity_ids, "game_id")
        image_id = article.get("image_id")
        image_ids = {item.get("id") for item in pack["images"].get("images") or []}
        if image_id and image_id not in image_ids:
            _err(errors, articles_path, record, f"displayed image {image_id} has no image record")
        note_ids = {item.get("id") for item in pack["world_notes"].get("notes") or []}
        for note_id in article.get("world_note_ids") or []:
            if note_id not in note_ids:
                _err(errors, articles_path, record, f"dead internal link world_note_ids {note_id}")
        sections = article.get("sections") or []
        if not sections:
            _err(errors, articles_path, record, "article has no sections")
        for section in sections:
            section_id = f"{record} / {section.get('id') or '<section>'}"
            paragraphs = section.get("paragraphs") or []
            if not paragraphs:
                _err(errors, articles_path, section_id, "missing citation; section has no cited paragraphs")
            for index, paragraph in enumerate(paragraphs, start=1):
                _check_citations(
                    errors,
                    articles_path,
                    f"{section_id} paragraph {index}",
                    paragraph.get("citations"),
                    source_ids,
                    required=True,
                )
        for source_id in article.get("source_ids") or []:
            if source_id not in source_ids:
                _err(errors, articles_path, record, f"unknown citation ID {source_id}")

    for stub in pack["articles"].get("stubs") or []:
        record = stub.get("entity_id") or stub.get("slug") or "<stub>"
        _check_completeness(errors, articles_path, record, stub.get("completeness"))
        _check_links(errors, articles_path, record, stub.get("entity_id"), entity_ids, "entity_id")
        _check_citations(
            errors,
            articles_path,
            record,
            stub.get("citations"),
            source_ids,
            required=True,
        )

    notes_path = "data/content/world_notes.json"
    for note in pack["world_notes"].get("notes") or []:
        record = note.get("id") or "<world note>"
        _check_completeness(errors, notes_path, record, note.get("completeness"))
        basis = note.get("relationship_basis")
        if basis not in RELATIONSHIP_BASES:
            _err(
                errors,
                notes_path,
                record,
                "missing relationship_basis; use 'same year', 'during the event', or 'same place'",
            )
        _check_citations(errors, notes_path, record, note.get("citations"), source_ids, required=True)
        _check_date(errors, notes_path, record, note.get("date"))
        _check_links(errors, notes_path, record, note.get("entity_ids"), entity_ids, "entity_ids")

    books_path = "data/content/books.json"
    allowed_book_rights = {
        "public_domain_us_candidate",
        "HOLD_non_us_pre_1931_pending_scan",
        "metadata_and_summary_only",
    }
    for book in pack["books"].get("books") or []:
        record = book.get("id") or "<book>"
        _check_completeness(errors, books_path, record, book.get("completeness"))
        is_catalog_v1 = bool(book.get("rights_status")) and (book.get("entity_id") not in entity_ids)
        if not is_catalog_v1:
            _check_citations(errors, books_path, record, book.get("citations"), source_ids, required=True)
            _check_links(errors, books_path, record, book.get("entity_id"), entity_ids, "entity_id")
        else:
            if book.get("citations"):
                _check_citations(errors, books_path, record, book.get("citations"), source_ids, required=False)
            if book.get("rights_status") not in allowed_book_rights:
                _err(errors, books_path, record, f"invalid Book Catalog rights_status: {book.get('rights_status')!r}")
            if not book.get("verification_notes"):
                _err(errors, books_path, record, "missing verification_notes on Book Catalog entry")

    manifest = pack["manifest"]
    manifest_assets = {item.get("id"): item for item in manifest.get("assets") or []}
    images_path = "data/content/images.json"
    assets_root = root / "assets"
    for image in pack["images"].get("images") or []:
        record = image.get("id") or "<image>"
        _check_completeness(errors, images_path, record, image.get("completeness"))
        for field in ("creator", "archive", "license", "rights_status"):
            if not image.get(field):
                _err(errors, images_path, record, f"missing image rights field {field}")
        rights = str(image.get("rights_status") or "").strip().lower()
        if rights in UNCLEAR_RIGHTS and image.get("publishable"):
            _err(errors, images_path, record, "rights-unclear asset cannot be marked publishable")
        manifest_row = manifest_assets.get(record)
        if not manifest_row:
            _err(errors, images_path, record, "displayed image is missing from the asset manifest")
            continue
        for field in ("creator", "archive", "license", "rights_status"):
            if not manifest_row.get(field):
                _err(errors, "data/manifest.json", record, f"missing image rights field {field}")
        filename = image.get("filename") or manifest_row.get("filename")
        try:
            asset_path = safe_join(assets_root, filename or "")
        except PathSafetyError as exc:
            _err(errors, images_path, record, str(exc))
            continue
        if not asset_path.is_file():
            _err(errors, images_path, record, f"verified local file missing: {filename}")
        elif manifest_row.get("sha256") and sha256_file(asset_path) != manifest_row.get("sha256"):
            _err(errors, "data/manifest.json", record, f"asset checksum mismatch for {filename}")
        _check_citations(errors, images_path, record, image.get("citations"), source_ids, required=True)
        if image.get("date"):
            _check_date(errors, images_path, record, image.get("date"))

    timeline_path = "data/content/timeline.json"
    for event in pack["timeline"].get("events") or []:
        record = event.get("id") or "<timeline>"
        _check_links(errors, timeline_path, record, event.get("entity_id"), entity_ids, "entity_id")

    games_path = "data/content/games.json"
    pgn_root = root / "pgn"
    manifest_pgn = {item.get("filename"): item for item in manifest.get("pgn") or []}
    for game in pack["games"].get("games") or []:
        record = game.get("id") or "<game>"
        _check_completeness(errors, games_path, record, game.get("completeness"))
        _check_citations(errors, games_path, record, game.get("citations"), source_ids, required=True)
        _check_links(errors, games_path, record, game.get("white_id"), entity_ids, "white_id")
        _check_links(errors, games_path, record, game.get("black_id"), entity_ids, "black_id")
        _check_links(errors, games_path, record, game.get("event_id"), entity_ids, "event_id")
        _check_links(errors, games_path, record, game.get("site_id"), entity_ids, "site_id")
        _check_links(errors, games_path, record, game.get("opening_id"), entity_ids, "opening_id")
        if game.get("date"):
            _check_date(errors, games_path, record, game.get("date"))
        pgn_file = game.get("pgn_file")
        if not pgn_file:
            continue
        manifest_row = manifest_pgn.get(pgn_file)
        if not manifest_row or not manifest_row.get("sha256"):
            _err(errors, "data/manifest.json", record, f"referenced PGN {pgn_file} has no manifest SHA-256")
            continue
        try:
            pgn_path = safe_join(pgn_root, pgn_file)
        except PathSafetyError as exc:
            _err(errors, games_path, record, str(exc))
            continue
        if not pgn_path.is_file():
            _err(errors, games_path, record, f"referenced raw PGN file missing: {pgn_file}")
            continue
        actual = sha256_file(pgn_path)
        expected = manifest_row["sha256"]
        if actual != expected:
            _err(
                errors,
                "data/manifest.json",
                record,
                f"PGN checksum mismatch for {pgn_file} (expected {expected}, got {actual})",
            )
        recorded = game.get("sha256")
        if recorded and recorded != actual:
            _err(errors, games_path, record, f"PGN checksum mismatch for {pgn_file}")
        replay = replay_pgn(pgn_path.read_text(encoding="utf-8"))
        if not replay.get("ok"):
            _err(errors, games_path, record, f"PGN is not fully legal: {replay.get('error')}")

    required_source_ids = {f"IM-0{index}" for index in range(1, 7)} | {
        "CIT-VM-01",
        "CIT-BF-01",
        "CIT-MC-01",
        "CIT-DG-01",
        "CIT-FIDE-01",
        "CIT-MCC-01",
        "CIT-MAR-01",
        "CIT-STL-01",
        "CIT-REG-01",
        "CIT-SIM-01",
    }
    missing_sources = sorted(required_source_ids - source_ids)
    if missing_sources:
        errors.append(
            "data/content/bibliography.json: register: missing required sources " + ", ".join(missing_sources)
        )
    if len(source_ids) < 57:
        errors.append(f"data/content/bibliography.json: register: expected the expanded source register, found {len(source_ids)}")

    slug_routes = set()
    for entity in entities:
        route = str(entity.get("route") or "")
        if route.rsplit("/", 1)[-1]:
            slug_routes.add(route.rsplit("/", 1)[-1])
    for article in pack["articles"].get("articles") or []:
        slug_routes.add(article.get("slug"))
    for stub in pack["articles"].get("stubs") or []:
        slug_routes.add(stub.get("slug"))
    for game in pack["games"].get("games") or []:
        slug_routes.add(game.get("slug") or str(game.get("route") or "").rsplit("/", 1)[-1])
    for book in pack["books"].get("books") or []:
        if book.get("slug"):
            slug_routes.add(book["slug"])
    for note in pack["world_notes"].get("notes") or []:
        slug_routes.add(note.get("id"))

    articles_path = "data/content/articles.json"
    for article in pack["articles"].get("articles") or []:
        record = article.get("slug") or "<article>"
        blob = json.dumps(article, ensure_ascii=False)
        for cite in CITE_RE.findall(blob):
            if cite not in source_ids:
                _err(errors, articles_path, record, f"dangling citation [{cite}]")
        for slug in LINK_RE.findall(blob):
            if slug not in slug_routes:
                _err(errors, articles_path, record, f"broken cross-link [[{slug}]]")

    images_path = "data/content/images.json"
    images = pack["images"].get("images") or []
    if len(images) != 5:
        errors.append(f"{images_path}: expected 5 archival images, found {len(images)}")
    im01 = next((item for item in images if item.get("id") == "IM-01"), None)
    if not im01:
        errors.append(f"{images_path}: IM-01: missing New York 1924 photograph record")
    else:
        caption = str(im01.get("caption") or "")
        if "exact photograph date unconfirmed" in caption:
            _err(errors, images_path, "IM-01", "caption still says the photograph date is unconfirmed")
        if im01.get("source_url") != "https://www.loc.gov/pictures/item/2014716859/":
            _err(errors, images_path, "IM-01", "canonical Library of Congress URL is missing")
        date_label = ((im01.get("date") or {}).get("display_label") if isinstance(im01.get("date"), dict) else "") or ""
        if date_label != "4/12/24":
            _err(errors, images_path, "IM-01", "date display label must be 4/12/24")
        if not im01.get("loc_no_warranty_advisory"):
            _err(errors, images_path, "IM-01", "missing loc_no_warranty_advisory")
    im06 = next((item for item in images if item.get("id") == "IM-06"), None)
    if not im06:
        errors.append(f"{images_path}: IM-06: missing Capablanca portrait record")
    else:
        if im06.get("sha256") != "217855be7acc2e9c9210e7d69578732fead59f18ff3f6bddeace9888d230bcd7":
            _err(errors, images_path, "IM-06", "Capablanca portrait checksum does not match the verified bundle")
        if not im06.get("loc_no_warranty_advisory"):
            _err(errors, images_path, "IM-06", "missing loc_no_warranty_advisory")
    for image in images:
        record = image.get("id") or "<image>"
        for field in ("license", "attribution", "sha256", "creator"):
            if not image.get(field):
                _err(errors, images_path, record, f"missing image rights field {field}")
        filename = image.get("filename")
        try:
            asset_path = safe_join(root / "assets", filename or "")
        except PathSafetyError as exc:
            _err(errors, images_path, record, str(exc))
            continue
        if asset_path.is_file() and image.get("sha256") and sha256_file(asset_path) != image.get("sha256"):
            _err(errors, images_path, record, f"image checksum mismatch for {filename}")

    press = pack.get("press") or {}
    newspapers = press.get("newspaper_coverage") or []
    magazines = press.get("magazine_coverage") or []
    if len(newspapers) != 38:
        errors.append(f"data/content/press.json: expected 38 newspaper records, found {len(newspapers)}")
    if len(magazines) != 33:
        errors.append(f"data/content/press.json: expected 33 magazine records, found {len(magazines)}")
    for item in newspapers + magazines:
        record = item.get("id") or "<press>"
        rights = item.get("rights_status")
        if rights not in {
            "public_domain_us",
            "public_domain_us_candidate",
            "HOLD_non_us_pre_1931_pending_scan",
            "copyrighted_citation_and_summary_only",
            "metadata_and_summary_only",
        }:
            _err(errors, "data/content/press.json", record, "missing or unknown rights_status")
        if rights != "public_domain_us" and item.get("public_domain_excerpt"):
            _err(errors, "data/content/press.json", record, "copyrighted coverage cannot carry a public-domain excerpt")
        if not item.get("original_summary"):
            _err(errors, "data/content/press.json", record, "missing original summary")
        for subject in item.get("related_subjects") or []:
            slug = subject.get("slug") if isinstance(subject, dict) else subject
            if slug and slug not in slug_routes:
                _err(errors, "data/content/press.json", record, f"broken cross-link [[{slug}]]")

    achievements = (pack.get("achievements") or {}).get("achievements") or []
    if len(achievements) != 36:
        errors.append(f"data/content/achievements.json: expected 36 achievements, found {len(achievements)}")
    for item in achievements:
        record = item.get("slug") or "<achievement>"
        if not item.get("summary") or not item.get("citations"):
            _err(errors, "data/content/achievements.json", record, "missing summary or citations")
        subject = (item.get("person_or_subject") or {}).get("slug")
        if subject and subject not in slug_routes and subject not in {row.get("slug") for row in (pack.get("catalog") or {}).get("entries") or []}:
            # Institutional subjects may be catalogued by slug even without an encyclopedia article.
            if item.get("category") != "institutional_milestone":
                _err(errors, "data/content/achievements.json", record, f"broken cross-link [[{subject}]]")

    catalog = (pack.get("catalog") or {}).get("entries") or []
    if len(catalog) != 1233:
        errors.append(f"data/content/catalog.json: expected 1233 PGN Mentor records, found {len(catalog)}")
    verified = sum(1 for item in catalog if item.get("verified_stub"))
    unverified = sum(1 for item in catalog if not item.get("verified_stub"))
    if verified != 98 or unverified != 1135:
        errors.append(
            f"data/content/catalog.json: expected 98 verified stubs and 1135 catalog index rows, found {verified} and {unverified}"
        )
    for item in catalog:
        if not item.get("verified_stub") and item.get("completeness") != "unverified":
            _err(errors, "data/content/catalog.json", item.get("slug") or "<catalog>", "catalog index rows must stay UNVERIFIED / INCOMPLETE")

    books = pack["books"].get("books") or []
    strategy = next((book for book in books if book.get("slug") == "bk-04-chess-strategy"), None)
    if not strategy:
        errors.append("data/content/books.json: bk-04-chess-strategy: missing metadata-only catalog record")
    elif strategy.get("completeness") != "unverified":
        errors.append("data/content/books.json: bk-04-chess-strategy: unverified print date must stay UNVERIFIED / INCOMPLETE")

    media = pack.get("media") or {}
    plates = media.get("plates") or []
    audio = media.get("audio") or []
    expected_plates = {
        "ART-01": "825bac04fb9236631ef519bd9ac1e2cbf9b8200dc97e8a7003c7e142d99635c5",
        "ART-02": "14274c38c35b79df96e795457b0ba7627bb04910092aba923f5af162cde0ffcc",
        "ART-03": "0731a2723572e77898fcae2a24ec12745cfe0929b334d42821e4456ffff8a18c",
        "ART-06": "4919d0cecd0fe1c631ec1d3dcde9c444db66bd014c2ae76afbb4dde07711c462",
        "ART-13": "851b752748353a1f95e729c8723038a919111ea7fb932738dda2fc7c13cdc2f8",
    }
    if {item.get("id") for item in plates} != set(expected_plates):
        errors.append("data/content/media.json: expected the five cleared Met CC0 art plates")
    for plate in plates:
        record = plate.get("id") or "<plate>"
        for field in ("filename", "caption", "credit", "license", "source_url", "sha256", "accession"):
            if not plate.get(field):
                _err(errors, "data/content/media.json", record, f"missing plate field {field}")
        if "CC0" not in str(plate.get("license") or ""):
            _err(errors, "data/content/media.json", record, "plate license must record CC0")
        if not plate.get("museum_no_endorsement"):
            _err(errors, "data/content/media.json", record, "missing museum_no_endorsement")
        expected = expected_plates.get(record)
        if expected and plate.get("sha256") != expected:
            _err(errors, "data/content/media.json", record, "plate checksum does not match the verified bundle")
        filename = plate.get("filename")
        try:
            asset_path = safe_join(root / "assets", filename or "")
        except PathSafetyError as exc:
            _err(errors, "data/content/media.json", record, str(exc))
            continue
        if not asset_path.is_file():
            _err(errors, "data/content/media.json", record, f"verified local file missing: {filename}")
        elif plate.get("sha256") and sha256_file(asset_path) != plate.get("sha256"):
            _err(errors, "data/content/media.json", record, f"plate checksum mismatch for {filename}")
        manifest_row = manifest_assets.get(record)
        if not manifest_row:
            _err(errors, "data/manifest.json", record, "art plate is missing from the asset manifest")
        elif manifest_row.get("sha256") != plate.get("sha256"):
            _err(errors, "data/manifest.json", record, "manifest checksum does not match the plate record")

    expected_audio = {
        "AUD-01": "f7a7bca0d354857c6a0f6fee90e1e048f172e18dcc63fbd97a5ff10a5d6a737b",
        "AUD-02": "35c5662a4385012356188cb9fb50841ef83c2f719b23c6ccb6af0cdad6f5a98f",
    }
    if {item.get("id") for item in audio} != set(expected_audio):
        errors.append("data/content/media.json: expected the two verified era recordings")
    money_note = (
        "FALLBACK SOURCE: the live LoC tile URL above returned HTTP 503 on three attempts today. "
        "The bundled file was downloaded from the Internet Archive mirror loc-jukebox-19693-money-blues, "
        "whose metadata says it was mirrored from the LoC National Jukebox tile service on 2026-09-30 as a bit-exact copy, "
        "and which names https://www.loc.gov/item/jukebox-19693/ as the source. Downloaded MD5 430af226fe00de56619ff180730df9bb "
        "matches the MD5 in the Internet Archive metadata. Unlike AUD-01, this file could not be compared byte-for-byte with a live LoC download today; "
        "re-verify against tile.loc.gov when LoC responds."
    )
    for track in audio:
        record = track.get("id") or "<audio>"
        for field in ("filename", "title", "attribution", "caption", "sha256", "source_url"):
            if not track.get(field):
                _err(errors, "data/content/media.json", record, f"missing audio field {field}")
        expected = expected_audio.get(record)
        if expected and track.get("sha256") != expected:
            _err(errors, "data/content/media.json", record, "audio checksum does not match the verified bundle")
        filename = track.get("filename")
        try:
            asset_path = safe_join(root / "assets", filename or "")
        except PathSafetyError as exc:
            _err(errors, "data/content/media.json", record, str(exc))
            continue
        if not asset_path.is_file():
            _err(errors, "data/content/media.json", record, f"verified local file missing: {filename}")
        elif track.get("sha256") and sha256_file(asset_path) != track.get("sha256"):
            _err(errors, "data/content/media.json", record, f"audio checksum mismatch for {filename}")
        manifest_row = manifest_assets.get(record)
        if not manifest_row:
            _err(errors, "data/manifest.json", record, "audio file is missing from the asset manifest")
    aud02 = next((item for item in audio if item.get("id") == "AUD-02"), None)
    if aud02 and aud02.get("provenance_note") != money_note:
        _err(errors, "data/content/media.json", "AUD-02", "Money Blues provenance note must be preserved exactly")

    capablanca = next((item for item in pack["articles"].get("articles") or [] if item.get("slug") == "jose-raul-capablanca"), None)
    if not capablanca or capablanca.get("image_id") != "IM-06":
        errors.append("data/content/articles.json: jose-raul-capablanca: missing Capablanca portrait IM-06")

    leaked = []
    for path_name in ("articles.json", "entities.json", "catalog.json", "bibliography.json", "images.json"):
        blob = (root / "content" / path_name).read_text(encoding="utf-8")
        for needle in ("in Stage 3", "PD-US-LINK-ONLY-STAGE1", "seed person.", "exact photograph date unconfirmed", "cultural center ."):
            if needle in blob:
                leaked.append(f"data/content/{path_name}: leaked reader string {needle!r}")
    seed_blob = (root / "seed.json").read_text(encoding="utf-8") if (root / "seed.json").is_file() else ""
    if "in Stage 3" in seed_blob:
        leaked.append("data/seed.json: leaked reader string 'in Stage 3'")
    errors.extend(leaked)

    stub_only: set[str] = set()
    for item in catalog:
        if item.get("slug") in stub_only and item.get("full_article"):
            _err(errors, "data/content/catalog.json", item.get("slug"), "stub-only player must not be marked as a full article")

    errors.extend(_validate_tournaments(root, pack, catalog, entity_ids))
    return errors


STAGE2_TOURNAMENTS = {
    "london-1851": {
        "filename": "London1851.pgn",
        "sha256": "fbf8969a11b4e447351fc33c3ed0a4ca57ad5181ee110e53eff99266ecb8f15e",
        "games": 251,
        "main_event_games": 85,
        "main_event_labels": ["London"],
    },
    "hastings-1895": {
        "filename": "Hastings1895.pgn",
        "sha256": "a0025e854e468c0d71f628fda083f9f9c37b063c592fecb5efb3aa0abb36c8e9",
        "games": 231,
    },
    "st-petersburg-1914": {
        "filename": "StPetersburg1914.pgn",
        "sha256": "29d53a3030d8a37eabdad3a30672e86d215245cada5cdf76022f876551285c88",
        "games": 140,
        "main_event_games": 75,
        "main_event_labels": ["St Petersburg prel", "St Petersburg f"],
    },
    "new-york-1924": {
        "filename": "NewYork1924.pgn",
        "sha256": "e617d7d8793bfc35bf37b5a81231370f2643276973895d0ff0eea2ed6555b5dc",
        "games": 110,
    },
    "bled-1931": {
        "filename": "Bled1931.pgn",
        "sha256": "84a2ab7f1c648cb2149353b04ab398e4618845f2e0aff17d077c96f7f8215a95",
        "games": 182,
    },
    "nottingham-1936": {
        "filename": "Nottingham1936.pgn",
        "sha256": "ed97a10af1646238d35b3e0291ce5cb4b6febfe04ff782fcc62ab8f4dff0ad15",
        "games": 105,
    },
    "avro-1938": {
        "filename": "AVRO1938.pgn",
        "sha256": "76519633636da8cff9bc03dc15ff580b1dd4cac44bf5147c23c7d8bfd9fd9e31",
        "games": 56,
    },
    "world-championship-1948": {
        "filename": "WorldChamp1948.pgn",
        "sha256": "3212112223974b4617b1d683667727a612bab18cdfa12991595da55e6848456b",
        "games": 50,
    },
    "zurich-1953": {
        "filename": "Candidates1953.pgn",
        "sha256": "8c1a3c8f4a8add332c384d07faad74cbc9f15b5b13b8f47a41bed61f631d4651",
        "games": 210,
    },
    "santa-monica-1966": {
        "filename": "SantaMonica1966.pgn",
        "sha256": "4fb9253ae4f2e8b8c9bf31831114b52c6762c1e2228956c2e213d5d6ae24bc8a",
        "games": 90,
    },
    "palma-1970": {
        "filename": "Interzonal1970.pgn",
        "sha256": "a53063c6a701817dc26c914bcd2ae902986d88c4142189f587a5956a1e802fef",
        "games": 276,
    },
    "linares-1994": {
        "filename": "Linares1994.pgn",
        "sha256": "be3c95a0cc90e88c6f26e815490f72008f25c04a0c9074f0d34af80ac1b485c0",
        "games": 91,
    },
}

ANNOTATION_MARKERS = ("{", "}", ";", "$")


def _validate_tournaments(
    root: Path,
    pack: dict[str, Any],
    catalog: list[dict[str, Any]],
    entity_ids: set[str],
) -> list[str]:
    errors: list[str] = []
    tournaments_root = root / "tournaments"
    if not tournaments_root.is_dir():
        errors.append("data/tournaments: bundled Stage 2 tournament collections are missing")
        return errors
    if (tournaments_root / "groningen-1946").exists() or (tournaments_root / "Groningen1946.pgn").exists():
        errors.append("data/tournaments: Groningen 1946 is the researched alternate and must not be bundled")
    catalog_ids = {item.get("id") for item in catalog}
    catalog_slugs = {item.get("slug") for item in catalog}
    article_slugs = {item.get("slug") for item in pack["articles"].get("articles") or []}
    person_ids = {item.get("id") for item in catalog if item.get("kind") == "person"}
    found = []
    for slug, expected in STAGE2_TOURNAMENTS.items():
        folder = tournaments_root / slug
        sidecar_path = folder / f"{slug}.json"
        pgn_path = folder / expected["filename"]
        record = slug
        if not sidecar_path.is_file():
            _err(errors, f"data/tournaments/{slug}", record, "sidecar is missing")
            continue
        if not pgn_path.is_file():
            _err(errors, f"data/tournaments/{slug}", record, f"PGN file missing: {expected['filename']}")
            continue
        try:
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, f"cannot read sidecar ({exc})")
            continue
        found.append(slug)
        actual = sha256_file(pgn_path)
        if actual != expected["sha256"]:
            _err(errors, f"data/tournaments/{slug}", record, f"PGN checksum mismatch (expected {expected['sha256']}, got {actual})")
        if sidecar.get("source_sha256") != expected["sha256"]:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "sidecar source_sha256 does not match the verified cache")
        if int(sidecar.get("game_count") or 0) != expected["games"]:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, f"game_count {sidecar.get('game_count')} != {expected['games']}")
        for field in ("rights_note", "provenance", "cleaning_policy_applied", "tournament_id", "title"):
            if not sidecar.get(field):
                _err(errors, f"data/tournaments/{slug}/{slug}.json", record, f"missing {field}")
        if sidecar.get("cleaning_policy_applied") != "clean_room_v1":
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "bundled archives must use clean_room_v1")
        if sidecar.get("source_type") == "user_local_import" or sidecar.get("import_track") == "user_local_import":
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "user local import must not appear in the bundled corpus")
        tournament_id = sidecar.get("tournament_id")
        if tournament_id not in entity_ids and tournament_id not in catalog_ids:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, f"tournament_id {tournament_id!r} does not resolve")
        if sidecar.get("catalog_id") and sidecar.get("catalog_id") not in catalog_ids:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "catalog_id does not resolve")
        if sidecar.get("catalog_slug") and sidecar.get("catalog_slug") not in catalog_slugs:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "catalog_slug does not resolve")
        if sidecar.get("article_slug") and sidecar.get("article_slug") not in article_slugs:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "article_slug does not resolve")
        if sidecar.get("collection_kind") == "player" and sidecar.get("player_id") not in person_ids:
            _err(errors, f"data/tournaments/{slug}/{slug}.json", record, "player_id does not resolve to a person article or stub")
        games_cache = folder / f"{slug}.games.json"
        games: list[dict[str, Any]]
        if games_cache.is_file():
            cached = json.loads(games_cache.read_text(encoding="utf-8"))
            games = cached.get("games") or []
            if cached.get("source_sha256") != expected["sha256"]:
                _err(errors, f"data/tournaments/{slug}/{slug}.games.json", record, "games cache checksum does not match the PGN")
        else:
            parsed = parse_collection_file(pgn_path, strip_annotations=True)
            games = parsed["games"]
        if len(games) != expected["games"]:
            _err(errors, f"data/tournaments/{slug}", record, f"parsed game count {len(games)} != {expected['games']}")
        labels = expected.get("main_event_labels")
        if labels:
            main_count = sum(1 for game in games if game.get("event_label") in labels)
            if main_count != expected.get("main_event_games"):
                _err(errors, f"data/tournaments/{slug}", record, f"main-event game count {main_count} != {expected.get('main_event_games')}")
        seen_keys: set[str] = set()
        for game in games:
            clean = game.get("clean_pgn") or ""
            movetext = clean.split("\n\n", 1)[-1]
            if any(marker in movetext for marker in ANNOTATION_MARKERS) or "(" in movetext or ")" in movetext:
                _err(errors, f"data/tournaments/{slug}", f"game {game.get('game_index')}", "clean_pgn still contains annotation text")
            if not (games_cache.is_file() and game.get("replay_ok")):
                replay = replay_pgn(clean)
                if not replay.get("ok"):
                    _err(errors, f"data/tournaments/{slug}", f"game {game.get('game_index')}", f"PGN is not fully legal: {replay.get('error') or game.get('replay_error')}")
            key = game.get("dedupe_key")
            if key:
                if key in seen_keys:
                    _err(errors, f"data/tournaments/{slug}", f"game {game.get('game_index')}", "duplicate dedupe_key within tournament")
                seen_keys.add(key)
            round_label = str(game.get("round_label") or "")
            if slug in {"new-york-1924", "hastings-1895", "bled-1931", "nottingham-1936", "avro-1938"} and round_label not in {"", "?"}:
                _err(errors, f"data/tournaments/{slug}", f"game {game.get('game_index')}", "rounds must not be invented when the source Round tag is ?")
        if slug == "new-york-1924":
            by_index = {game.get("game_index"): game for game in games}
            expected_links = {
                21: ("Reti, Richard", "Capablanca, Jose Raul"),
                90: ("Capablanca, Jose Raul", "Reti, Richard"),
                100: ("Alekhine, Alexander", "Lasker, Emanuel"),
                106: ("Capablanca, Jose Raul", "Lasker, Emanuel"),
            }
            for index, names in expected_links.items():
                game = by_index.get(index) or {}
                if (game.get("white_name"), game.get("black_name")) != names:
                    _err(errors, f"data/tournaments/{slug}", f"game {index}", "Stage 1 overlap game identity does not match the source file")
        if slug == "palma-1970":
            flagged = [
                game
                for game in games
                if "Fischer" in (game.get("white_name") or "")
                and "Panno" in (game.get("black_name") or "")
                and str(game.get("round_label")) == "23"
            ]
            if not flagged or not any(game.get("possible_forfeit") for game in flagged):
                _err(errors, f"data/tournaments/{slug}", "round 23 Fischer-Panno", "possible forfeit must stay flagged")
        overlay = folder / f"{slug}.rounds.json"
        if overlay.is_file():
            overlay_data = json.loads(overlay.read_text(encoding="utf-8"))
            if not overlay_data.get("citation"):
                _err(errors, f"data/tournaments/{slug}/{slug}.rounds.json", record, "rounds overlay is missing a citation")
    missing = [slug for slug in STAGE2_TOURNAMENTS if slug not in found]
    if missing:
        errors.append("data/tournaments: missing collections " + ", ".join(missing))
    return errors


def format_report(errors: list[str]) -> str:
    lines = ["Chessopedia content validation"]
    if not errors:
        lines.append("PASS  content set is valid")
        return "\n".join(lines)
    lines.append(f"FAIL  {len(errors)} problem(s)")
    lines.extend(f"  {item}" for item in errors)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Chessopedia content and provenance")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Path to the data directory")
    args = parser.parse_args(argv)
    errors = validate_content(args.data)
    print(format_report(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
