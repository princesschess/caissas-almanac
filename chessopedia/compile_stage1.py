"""Compile the Stage 1 draft pack into the offline encyclopedia content files."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from .db import person_sort_name

ROOT = Path(__file__).resolve().parent.parent
STAGE1 = ROOT / "data" / "stage1"
CONTENT = ROOT / "data" / "content"
ASSETS = ROOT / "data" / "assets"
MANIFEST = ROOT / "data" / "manifest.json"

CITE_RE = re.compile(r"\[((?:CH|PL|GM|BK|WH|IM)-\d+|CIT-[A-Z0-9-]+)\]")
LINK_RE = re.compile(r"\[\[([a-z0-9-]+)\]\]")

GAME_PROVENANCE = {
    "reti-capablanca-ny1924": "PGN Mentor (pgnmentor.com); source archive events/NewYork1924.pgn (game #21); retrieved 2026-12-25. Raw PGN preserved verbatim.",
    "alekhine-lasker-ny1924": "PGN Mentor (pgnmentor.com); source archive events/NewYork1924.pgn (game #100); retrieved 2026-12-25. Raw PGN preserved verbatim.",
    "capablanca-lasker-ny1924": "PGN Mentor (pgnmentor.com); source archive events/NewYork1924.pgn (game #106); retrieved 2026-12-25. Raw PGN preserved verbatim.",
    "capablanca-reti-ny1924": "PGN Mentor (pgnmentor.com); source archive events/NewYork1924.pgn (game #90); retrieved 2026-12-25. Raw PGN preserved verbatim.",
    "polgar-kasparov-moscow2002": "PGN Mentor (pgnmentor.com); source archive players/PolgarJ.zip -> PolgarJ.pgn (game #1166); retrieved 2026-12-25. Raw PGN preserved verbatim.",
    "polgar-spassky-budapest1993": "PGN Mentor (pgnmentor.com); source archive players/PolgarJ.zip -> PolgarJ.pgn (game #376); retrieved 2026-12-25. Raw PGN preserved verbatim.",
}
GAME_TITLES = {
    "polgar-kasparov-moscow2002": ("GM", "GM"),
    "polgar-spassky-budapest1993": ("GM", None),
}
GAME_IDS = {
    "reti-capablanca-ny1924": "game.reti-capablanca-1924",
    "alekhine-lasker-ny1924": "game.alekhine-lasker-ny1924",
    "capablanca-lasker-ny1924": "game.capablanca-lasker-ny1924",
    "capablanca-reti-ny1924": "game.capablanca-reti-ny1924",
    "polgar-kasparov-moscow2002": "game.judit-kasparov-2002",
    "polgar-spassky-budapest1993": "game.polgar-spassky-budapest1993",
}
BOOK_IDS = {
    "bk-01-polgar-trilogy": "book.polgar-trilogy",
    "bk-02-ny1924": "book.ny1924-alekhine",
    "bk-03-chess-fundamentals": "book.fundamentals",
    "bk-04-chess-strategy": "book.chess-strategy",
}
IMAGE_IDS = {
    "img-judit-polgar-2013": "IM-02",
    "img-ny1924-tartakower-edward-lasker": "IM-01",
    "img-alexander-alekhine-bain": "IM-04",
    "img-emanuel-lasker-1929": "IM-05",
    "img-capablanca-ca1909": "IM-06",
}
IMAGE_FILES = {
    "IM-02": "im-02-judit-polgar-2013.jpg",
    "IM-01": "im-01-tartakower-edward-lasker.jpg",
    "IM-04": "alexander-alekhine-bain.jpg",
    "IM-05": "emanuel-lasker-1929-bundesarchiv.jpg",
    "IM-06": "art-16-capablanca-cuban-chess-champion-ca1909.jpg",
}
RIGHTS_LABELS = {
    "PD-US-LINK-ONLY-STAGE1": "Public Domain (US) — External Link Only",
}
LOC_NO_WARRANTY = (
    "A Library of Congress rights statement is not a legal warranty of public domain."
)
KIND_PREFIX = {
    "person": "person",
    "event": "event",
    "place": "place",
    "opening": "opening",
}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def reader_text(text: str) -> str:
    cleaned = text.replace("Chessopedia's Stage 1 archive", "Chessopedia's archive")
    cleaned = cleaned.replace("Chessopedia’s Stage 1 archive", "Chessopedia’s archive")
    cleaned = cleaned.replace("Stage 1 archive", "archive")
    cleaned = cleaned.replace("Stage 1 dataset", "encyclopedia")
    cleaned = cleaned.replace("Stage 1 PGN archive", "PGN archive")
    cleaned = cleaned.replace("bundled in Stage 1", "bundled in this edition")
    cleaned = cleaned.replace("in Stage 1", "in this edition")
    cleaned = cleaned.replace("Stage 1 ", "")
    cleaned = cleaned.replace("Stage 0 ", "")
    cleaned = cleaned.replace("Stage 1", "this edition")
    cleaned = cleaned.replace("Stage 0", "this edition")
    cleaned = cleaned.replace("pending Stage 2 expansion", "pending a fuller sourced article")
    cleaned = cleaned.replace("pending Stage 2 verification", "pending later verification")
    cleaned = cleaned.replace("pending in Stage 2", "pending later verification")
    cleaned = cleaned.replace("Stage 2 ", "")
    cleaned = cleaned.replace("Stage 2", "a later edition")
    cleaned = cleaned.replace("pending licensed offline vector Atlas data in Stage 3", "pending licensed offline vector Atlas data")
    cleaned = cleaned.replace(" in Stage 3", "")
    cleaned = cleaned.replace("Stage 3 ", "")
    cleaned = cleaned.replace("Stage 3", "a later edition")
    cleaned = cleaned.replace("Stage 1 seed person.", "")
    cleaned = cleaned.replace("seed person.", "")
    cleaned = cleaned.replace("/workspace/chessopedia-pgns/stage1-pgns/", "the local PGN archive")
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def reader_rights(code: Any) -> str:
    text = str(code or "")
    return RIGHTS_LABELS.get(text, text)


def parse_scalar(raw: str) -> Any:
    value = raw.strip()
    if value in {"null", "~", ""}:
        return None
    if value == "[]":
        return []
    if value in {"true", "false"}:
        return value == "true"
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        raise ValueError("article is missing frontmatter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("article frontmatter is not closed")
    raw = text[4:end]
    body = text[end + 5 :]
    data: dict[str, Any] = {}
    current_key = ""
    current_list: list[Any] | None = None
    current_map: dict[str, Any] | None = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") and current_list is not None:
            current_list.append(parse_scalar(line[4:]))
            continue
        if line.startswith("  ") and current_map is not None and ":" in line:
            key, value = line.strip().split(":", 1)
            current_map[key] = parse_scalar(value)
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        current_list = None
        current_map = None
        if value == "":
            if key.endswith("date") or key in {"birth_date", "death_date", "event_date"}:
                current_map = {}
                data[key] = current_map
            else:
                current_list = []
                data[key] = current_list
            current_key = key
        else:
            data[key] = parse_scalar(value)
            current_key = key
    return data, body


def slug_id(kind: str, slug: str) -> str:
    if slug in GAME_IDS:
        return GAME_IDS[slug]
    if slug in BOOK_IDS:
        return BOOK_IDS[slug]
    prefix = KIND_PREFIX.get(kind, kind)
    return f"{prefix}.{slug}"


def citations_in(text: str) -> list[str]:
    found: list[str] = []
    for match in CITE_RE.finditer(text):
        if match.group(1) not in found:
            found.append(match.group(1))
    return found


def section_id(heading: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
    return slug or "section"


def markdown_sections(body: str) -> list[dict[str, Any]]:
    lines = body.splitlines()
    sections: list[dict[str, Any]] = []
    heading = "Overview"
    bucket: list[str] = []

    def flush() -> None:
        text = "\n".join(bucket).strip()
        if not text and sections:
            return
        paragraphs = blocks_to_paragraphs(text)
        cited = [cite for paragraph in paragraphs for cite in paragraph.get("citations") or []]
        for paragraph in paragraphs:
            if not paragraph.get("citations") and cited:
                paragraph["citations"] = list(dict.fromkeys(cited))
        if not paragraphs:
            paragraphs = [{"text": "This section is reserved for sourced notes.", "citations": []}]
        sections.append(
            {
                "id": section_id(heading),
                "heading": heading,
                "paragraphs": paragraphs,
            }
        )

    for line in lines:
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
            bucket = []
            continue
        bucket.append(line)
    flush()
    return sections


def blocks_to_paragraphs(text: str) -> list[dict[str, Any]]:
    paragraphs: list[dict[str, Any]] = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        chunk = block.strip()
        if not chunk:
            continue
        cleaned = reader_text(chunk)
        item: dict[str, Any] = {
            "text": cleaned,
            "citations": citations_in(cleaned),
        }
        if cleaned.startswith("|") or cleaned.startswith("- ") or cleaned.startswith("* "):
            item["format"] = "markdown"
        paragraphs.append(item)
    return paragraphs


def _strip_emphasis(text: str) -> str:
    cleaned = text
    while True:
        prev = cleaned
        cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
        cleaned = re.sub(r"\*\*([\s\S]+?)\*\*", r"\1", cleaned)
        cleaned = re.sub(r"\*([^*\n]+)\*", r"\1", cleaned)
        if cleaned == prev:
            break
    cleaned = cleaned.replace("`", "").replace("**", "").replace("*", "")
    return cleaned


def _split_complete_sentences(text: str) -> list[str]:
    """Split prose into complete sentences without breaking abbreviations or parentheticals."""
    sentences: list[str] = []
    start = 0
    paren_depth = 0
    i = 0
    abbrevs = {"no", "dr", "mr", "mrs", "ms", "st", "ed", "eds", "vol", "pp", "p", "ca", "cf", "vs", "u.s", "u.k"}
    length = len(text)
    while i < length:
        ch = text[i]
        if ch == "(":
            paren_depth += 1
        elif ch == ")" and paren_depth > 0:
            paren_depth -= 1
        elif ch in ".!?" and paren_depth == 0:
            nxt_idx = i + 1
            while nxt_idx < length and text[nxt_idx] in "\"'”’)*":
                nxt_idx += 1
            if nxt_idx < length and text[nxt_idx].isspace():
                after = text[nxt_idx:].lstrip()
                prev_word = re.findall(r"([A-Za-z.]+)$", text[start:i])
                token = prev_word[-1].lower() if prev_word else ""
                is_initial = len(token) == 1 and token.isalpha()
                if after and (after[0].isupper() or after[0] in "*(\"“‘") and not is_initial and token not in abbrevs:
                    seg = text[start:nxt_idx].strip()
                    if seg:
                        sentences.append(seg)
                    start = nxt_idx + (len(text[nxt_idx:]) - len(after))
                    i = start
                    continue
        i += 1
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def strip_markdown_prose(
    text: str,
    *,
    slug_titles: dict[str, str] | None = None,
    max_chars: int | None = None,
    preserve_paragraphs: bool = False,
) -> str:
    """Convert Markdown article prose into clean readable plain text."""
    blocks: list[str] = []
    skipped_h1 = False
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^##\s+Sources\s*&\s*Credits\s*$", line, re.IGNORECASE):
            break
        if re.match(r"^#\s+", line) and not skipped_h1:
            skipped_h1 = True
            continue
        is_heading = bool(re.match(r"^#{2,6}\s+", line))
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^[-*]\s+", "", line)
        if preserve_paragraphs and is_heading:
            blocks.append(f"\n\n{line}\n\n")
        else:
            blocks.append(line)
    if preserve_paragraphs:
        joined = " ".join(blocks)
        joined = re.sub(r"[ \t]*\n\n[ \t]*", "\n\n", joined)
    else:
        joined = " ".join(blocks)
    joined = re.sub(
        r"\[\[([a-z0-9-]+)\]\]",
        lambda match: (slug_titles or {}).get(match.group(1), match.group(1).replace("-", " ")),
        joined,
    )
    joined = CITE_RE.sub("", joined)
    joined = _strip_emphasis(joined)
    if preserve_paragraphs:
        cleaned_blocks = []
        for chunk in re.split(r"\n{2,}", joined):
            chunk = reader_text(chunk)
            chunk = re.sub(r"\s+([.,;:])", r"\1", chunk)
            chunk = re.sub(r"\s+", " ", chunk).strip()
            if chunk:
                cleaned_blocks.append(chunk)
        joined = "\n\n".join(cleaned_blocks)
    else:
        joined = reader_text(joined)
        joined = re.sub(r"\s+([.,;:])", r"\1", joined)
        joined = re.sub(r"\s+", " ", joined).strip()
    if max_chars is None or len(joined) <= max_chars:
        return joined
    if preserve_paragraphs:
        out_blocks: list[str] = []
        total = 0
        for chunk in joined.split("\n\n"):
            sep = 2 if out_blocks else 0
            if total + sep + len(chunk) <= max_chars:
                out_blocks.append(chunk)
                total += sep + len(chunk)
            else:
                remaining = max_chars - total - sep
                if remaining > 40:
                    selected = ""
                    for sentence in _split_complete_sentences(chunk):
                        candidate = f"{selected} {sentence}".strip() if selected else sentence
                        if not selected or len(candidate) <= remaining:
                            selected = candidate
                        else:
                            break
                    if selected and len(selected) <= remaining:
                        out_blocks.append(selected)
                break
        if out_blocks:
            return "\n\n".join(out_blocks)
    selected = ""
    for sentence in _split_complete_sentences(joined):
        candidate = f"{selected} {sentence}".strip() if selected else sentence
        if not selected or len(candidate) <= max_chars:
            selected = candidate
        else:
            break
    if selected and len(selected) <= max_chars:
        return selected
    clipped = joined[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:")
    return clipped


def first_paragraph(sections: list[dict[str, Any]], *, plain: bool = False, slug_titles: dict[str, str] | None = None, max_chars: int = 360) -> str:
    for section in sections:
        for paragraph in section.get("paragraphs") or []:
            text = re.sub(
                r"\[\[([a-z0-9-]+)\]\]",
                lambda match: (slug_titles or {}).get(match.group(1), match.group(1).replace("-", " ")),
                paragraph.get("text") or "",
            )
            text = CITE_RE.sub("", text)
            text = re.sub(r"`([^`]+)`", r"\1", text)
            if plain:
                text = _strip_emphasis(text)
            text = re.sub(r"\s+([.,;:])", r"\1", text)
            text = re.sub(r"\s+", " ", text).strip()
            if text:
                sentences = _split_complete_sentences(text)
                if not sentences:
                    return text
                selected = sentences[0]
                for extra in sentences[1:]:
                    candidate = f"{selected} {extra}"
                    if len(candidate) <= max_chars:
                        selected = candidate
                    else:
                        break
                return selected
    return ""


def completeness_of(value: Any) -> str:
    text = str(value or "")
    if text in {"verified", "verified_stage1"}:
        return "verified"
    if "UNVERIFIED" in text or text in {"stub", "unverified"}:
        return "unverified"
    return "unverified"


def load_articles() -> list[dict[str, Any]]:
    articles = []
    for folder in ("people", "events", "places", "openings", "topics"):
        for path in sorted((STAGE1 / "articles" / folder).glob("*.md")):
            meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
            meta["_body"] = body
            meta["_sections"] = markdown_sections(body)
            articles.append(meta)
    return articles


def compile_pack() -> None:
    bibliography = read_json(STAGE1 / "bibliography.json")
    games_src = read_json(STAGE1 / "games" / "stage1-games.json")
    library = read_json(STAGE1 / "library" / "reference-library.json")
    meanwhile = read_json(STAGE1 / "meanwhile" / "world-notes.json")
    stubs_src = read_json(STAGE1 / "articles" / "people" / "stubs.json")
    images_src = read_json(STAGE1 / "images" / "manifest.json")
    press = read_json(STAGE1 / "press-and-magazine-coverage.json")
    achievements = read_json(STAGE1 / "achievements-draft.json")
    catalog = read_json(STAGE1 / "pgnmentor-stubs.json")
    articles_src = load_articles()

    sources = []
    pages = {}
    for source in bibliography["sources"]:
        date = source.get("publication_date") or {}
        citation = f"{source.get('creator')}. {source.get('title')}."
        if date.get("display_label"):
            citation += f" {date['display_label']}."
        status = source.get("review_status") or "verified"
        if source["id"] == "GM-01":
            status = "Six verified PGN Mentor scores are stored locally and replayed offline."
        sources.append(
            {
                "id": source["id"],
                "citation": reader_text(citation),
                "status": reader_text(str(status).replace("_", " ")),
                "url": source.get("url") or "",
                "title": source.get("title"),
                "creator": source.get("creator"),
                "rights_code": reader_rights(source.get("rights_code")),
                "linked_entities": source.get("linked_entities") or [],
            }
        )
        pages[source["id"].lower()] = {
            "id": source["id"],
            "title": source.get("title"),
            "creator": source.get("creator") or "Creator pending",
            "archive": source.get("publisher_or_archive") or "Archive pending",
            "license": reader_rights(source.get("rights_code")) or "Rights pending",
            "date": (date.get("display_label") if isinstance(date, dict) else None) or "Date pending",
            "url": source.get("url") or "",
            "notes": reader_text(source.get("notes") or "Source record stored offline."),
        }

    if not any(item["id"] == "IM-06" for item in sources):
        sources.append(
            {
                "id": "IM-06",
                "citation": "NYWT&S staff photograph. José Raúl Capablanca, Cuban chess champion. ca. 1909.",
                "status": "verified inspected downloaded",
                "url": "https://www.loc.gov/pictures/item/2020630083/",
                "title": "José Raúl Capablanca, Cuban chess champion",
                "creator": "NYWT&S staff photograph (photographer not named)",
                "rights_code": "No known copyright restriction",
                "linked_entities": ["jose-raul-capablanca"],
            }
        )
        pages["im-06"] = {
            "id": "IM-06",
            "title": "José Raúl Capablanca, Cuban chess champion",
            "creator": "NYWT&S staff photograph (photographer not named)",
            "archive": "Library of Congress, Prints and Photographs Division",
            "license": "No known copyright restriction",
            "date": "ca. 1909",
            "url": "https://www.loc.gov/pictures/item/2020630083/",
            "notes": "NYWT&S staff photograph. Library of Congress, Prints and Photographs Division, NYWT&S Collection, LC-DIG-ds-13934. A Library of Congress rights statement is not a legal warranty of public domain.",
        }

    image_records = []
    manifest = read_json(MANIFEST)
    manifest_assets = []
    for image in images_src["images"]:
        image_id = IMAGE_IDS[image["id"]]
        filename = IMAGE_FILES[image_id]
        src_file = STAGE1 / "images" / image["filename"]
        dest = ASSETS / filename
        shutil.copy2(src_file, dest)
        record = {
            "id": image_id,
            "stage1_id": image["id"],
            "entity_id": f"source.{image_id.lower()}",
            "filename": filename,
            "src": f"/assets/{filename}",
            "alt": image.get("subject") or image.get("caption"),
            "caption": image.get("caption"),
            "credit": image.get("required_credit"),
            "source_route": f"#/source/{image_id.lower()}",
            "creator": image.get("creator"),
            "archive": image.get("holding_institution"),
            "license": image.get("license"),
            "license_url": image.get("license_url"),
            "rights_status": "cleared",
            "publishable": True,
            "completeness": "verified",
            "citations": [image["source_id"]],
            "date": image.get("date"),
            "sha256": image.get("sha256"),
            "attribution": image.get("required_credit"),
            "source_url": image.get("file_page_url"),
            "loc_no_warranty_advisory": bool(image.get("loc_no_warranty_advisory")),
            "loc_advisory": LOC_NO_WARRANTY if image.get("loc_no_warranty_advisory") else "",
        }
        image_records.append(record)
        manifest_assets.append(
            {
                "id": image_id,
                "filename": filename,
                "original_filename": image["filename"],
                "sha256": image["sha256"],
                "bytes": image["bytes"],
                "media_type": "image/jpeg",
                "width": image["width"],
                "height": image["height"],
                "caption": image.get("caption"),
                "creator": image.get("creator"),
                "archive": image.get("holding_institution"),
                "license": image.get("license"),
                "license_url": image.get("license_url"),
                "source_url": image.get("file_page_url"),
                "required_attribution": image.get("required_credit"),
                "rights_status": "cleared",
                "publishable": True,
                "loc_no_warranty_advisory": bool(image.get("loc_no_warranty_advisory")),
            }
        )
        pages[image_id.lower()] = {
            "id": image_id,
            "title": image.get("subject"),
            "creator": image.get("creator"),
            "archive": image.get("holding_institution"),
            "license": image.get("license"),
            "date": (image.get("date") or {}).get("display_label") or "Date pending",
            "url": image.get("file_page_url") or "",
            "notes": image.get("required_credit"),
        }
    multimedia = read_json(ROOT / "data" / "multimedia" / "manifest.json")
    plate_records = []
    for plate in multimedia.get("art_plates") or []:
        if plate.get("id") == "ART-16":
            continue
        filename = Path(plate["filename"]).name
        source = ROOT / "data" / "multimedia" / plate["filename"]
        shutil.copy2(source, ASSETS / filename)
        record = {
            "id": plate["id"],
            "filename": filename,
            "src": f"/assets/{filename}",
            "title": plate.get("title"),
            "creator": plate.get("creator"),
            "date": plate.get("date"),
            "institution": plate.get("institution"),
            "accession": plate.get("accession_or_id"),
            "caption": plate.get("caption"),
            "credit": plate.get("attribution_text"),
            "license": plate.get("license"),
            "source_url": plate.get("source_page_url"),
            "sha256": plate.get("sha256"),
            "museum_no_endorsement": bool(plate.get("museum_no_endorsement")),
            "alt": plate.get("caption") or plate.get("title"),
        }
        plate_records.append(record)
        manifest_assets.append(
            {
                "id": plate["id"],
                "filename": filename,
                "sha256": plate["sha256"],
                "bytes": plate["bytes"],
                "media_type": "image/jpeg",
                "width": plate["width"],
                "height": plate["height"],
                "caption": plate.get("caption"),
                "creator": plate.get("creator"),
                "archive": plate.get("institution"),
                "license": plate.get("license"),
                "source_url": plate.get("source_page_url"),
                "required_attribution": plate.get("attribution_text"),
                "rights_status": "cleared",
                "publishable": True,
                "museum_no_endorsement": True,
            }
        )
    audio_records = []
    for track in multimedia.get("audio_recordings") or []:
        filename = f"audio/{Path(track['filename']).name}"
        source = ROOT / "data" / "multimedia" / track["filename"]
        dest = ASSETS / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        audio_records.append(
            {
                "id": track["id"],
                "role": track.get("role"),
                "filename": filename,
                "src": f"/assets/{filename}",
                "title": track.get("title"),
                "performer": track.get("performer"),
                "composer": track.get("composer"),
                "recording_year": track.get("recording_year"),
                "recording_date": track.get("recording_date"),
                "label_catalog": track.get("label_catalog"),
                "institution": track.get("institution"),
                "source_url": track.get("source_page_url"),
                "attribution": track.get("attribution_text"),
                "caption": track.get("historical_context_caption"),
                "provenance_note": track.get("download_note"),
                "composition_rights": track.get("composition_rights"),
                "recording_rights": track.get("recording_rights"),
                "sha256": track.get("sha256"),
                "duration_seconds": track.get("duration_seconds"),
            }
        )
        manifest_assets.append(
            {
                "id": track["id"],
                "filename": filename,
                "sha256": track["sha256"],
                "bytes": track["bytes"],
                "media_type": "audio/mpeg",
                "caption": track.get("historical_context_caption"),
                "creator": track.get("performer"),
                "archive": track.get("institution"),
                "license": "Public domain (US)",
                "source_url": track.get("source_page_url"),
                "required_attribution": track.get("attribution_text"),
                "rights_status": "cleared",
                "publishable": True,
            }
        )
    write_json(CONTENT / "media.json", {"plates": plate_records, "audio": audio_records})
    manifest["assets"] = manifest_assets
    write_json(MANIFEST, manifest)

    slug_titles: dict[str, str] = {}
    for _art in articles_src:
        if _art.get("slug") and _art.get("display_name"):
            _s = _art["slug"]
            slug_titles[_s] = (
                "New York 1924" if _s == "new-york-1924" else (
                    "Hotel Alamac" if _s == "hotel-alamac" else str(_art["display_name"])
                )
            )
    for _stub in stubs_src.get("stubs") or []:
        if _stub.get("slug") and (_stub.get("display_name") or _stub.get("title")):
            slug_titles[_stub["slug"]] = str(_stub.get("display_name") or _stub.get("title"))

    slug_kind: dict[str, str] = {}
    entities: list[dict[str, Any]] = []
    articles = []
    stubs = []

    def add_entity(entry: dict[str, Any]) -> None:
        entities.append(entry)
        route = entry.get("route") or ""
        if route.startswith("#/article/") or route.startswith("#/game/") or route.startswith("#/catalog/"):
            slug_kind[route.rsplit("/", 1)[-1]] = entry["id"]

    for article in articles_src:
        kind = article["entity_type"]
        slug = article["slug"]
        entity_id = slug_id(kind, slug)
        sections = article["_sections"]
        date = article.get("birth_date") or article.get("event_date") or article.get("date")
        image_id = None
        for linked in article.get("linked_images") if isinstance(article.get("linked_images"), list) else []:
            image_id = IMAGE_IDS.get(linked)
            if image_id:
                break
        related = []
        for linked in (
            (article.get("linked_games") if isinstance(article.get("linked_games"), list) else [])
            + (article.get("linked_books") if isinstance(article.get("linked_books"), list) else [])
            + ([article.get("venue_slug")] if article.get("venue_slug") else [])
            + ([article.get("birth_place")] if False else [])
        ):
            if linked:
                related.append(linked)
        body_links = LINK_RE.findall(article["_body"])
        article_record = {
            "id": f"article.{slug}",
            "entity_id": entity_id,
            "slug": slug,
            "kind": kind,
            "title": article.get("display_name") or slug,
            "deck": first_paragraph(sections, slug_titles=slug_titles),
            "crumb": f"ENCYCLOPEDIA / {kind.upper()} / {(article.get('display_name') or slug).upper()}",
            "completeness": completeness_of(article.get("completeness")),
            "image_id": image_id,
            "game_id": GAME_IDS.get(article["linked_games"][0]) if isinstance(article.get("linked_games"), list) and article.get("linked_games") else None,
            "world_note_ids": article.get("linked_meanwhile") if isinstance(article.get("linked_meanwhile"), list) else [],
            "source_ids": article.get("citations") or [],
            "related_ids": [],
            "related_slugs": sorted(set(body_links)),
            "source_line": "Sources: " + ", ".join(article.get("citations") or []),
            "sections": sections,
        }
        articles.append(article_record)
        aliases = list(article.get("aliases") or [])
        if slug == "new-york-1924" and "New York 1924" not in aliases:
            aliases.append("New York 1924")
        if slug == "reti-opening":
            aliases.extend(["Réti Opening", "Reti Opening"])
        if slug == "alexander-alekhine" and "Aljechin" not in aliases:
            aliases.append("Aljechin")
        add_entity(
            {
                "id": entity_id,
                "kind": kind,
                "title": "Réti Opening" if slug == "reti-opening" else (
                    "New York 1924" if slug == "new-york-1924" else article.get("display_name")
                ),
                "aliases": aliases,
                "summary": first_paragraph(sections, plain=True, slug_titles=slug_titles),
                "body": strip_markdown_prose(
                    article["_body"],
                    slug_titles=slug_titles,
                    max_chars=1200,
                    preserve_paragraphs=(kind == "place"),
                ),
                "route": f"#/article/{slug}",
                "completeness": completeness_of(article.get("completeness")),
                "citations": article.get("citations") or [],
                "related_ids": [],
                "related_slugs": sorted(set(body_links + related)),
                "date": date if isinstance(date, dict) else None,
            }
        )

    full_article_slugs = {item.get("slug") for item in articles_src if item.get("slug")}
    for stub in stubs_src["stubs"]:
        slug = stub["slug"]
        if slug in full_article_slugs:
            continue
        entity_id = slug_id("person", slug)
        summary = reader_text(stub.get("summary") or "")
        stubs.append(
            {
                "slug": slug,
                "entity_id": entity_id,
                "title": stub.get("display_name"),
                "deck": summary,
                "completeness": "unverified",
                "citations": stub.get("citations") or [],
            }
        )
        aliases = list(stub.get("aliases") or [])
        if slug == "savielly-tartakower":
            aliases.extend(["Tartakover", "Savielly Tartakover", "Xavier Tartakover"])
        if slug == "alexander-alekhine":
            aliases.extend(["Aljechin", "Aljechin Alexander"])
        add_entity(
            {
                "id": entity_id,
                "kind": "person",
                "title": stub.get("display_name"),
                "aliases": aliases,
                "summary": summary,
                "body": summary,
                "route": f"#/article/{slug}",
                "completeness": "unverified",
                "citations": stub.get("citations") or [],
                "related_ids": [],
                "related_slugs": stub.get("linked_entities") or [],
            }
        )

    for item in achievements.get("achievements") or []:
        subject = item.get("person_or_subject") or {}
        slug = subject.get("slug") or ""
        for citation in item.get("citations") or []:
            cite_id = citation.get("id")
            if not cite_id or any(source["id"] == cite_id for source in sources):
                continue
            citation_text = ". ".join(
                part for part in (
                    citation.get("author"),
                    citation.get("title"),
                    citation.get("publication"),
                    citation.get("date"),
                ) if part
            )
            sources.append(
                {
                    "id": cite_id,
                    "citation": citation_text,
                    "status": "verified achievement source",
                    "url": citation.get("url") or "",
                    "title": citation.get("title"),
                    "creator": citation.get("author"),
                    "rights_code": "Citation and original summary",
                    "linked_entities": [slug] if slug else [],
                }
            )
            pages[cite_id.lower()] = {
                "id": cite_id,
                "title": citation.get("title") or cite_id,
                "creator": citation.get("author") or "Creator pending",
                "archive": citation.get("publication") or "Archive pending",
                "license": "Citation and original summary",
                "date": citation.get("date") or "Date pending",
                "url": citation.get("url") or "",
                "notes": citation.get("locator") or "Verified achievement source stored offline.",
            }

    existing_slugs = {item.get("slug") for item in articles_src} | {item["slug"] for item in stubs_src["stubs"]}
    for item in achievements.get("achievements") or []:
        subject = item.get("person_or_subject") or {}
        slug = subject.get("slug")
        if not slug or slug in existing_slugs:
            continue
        existing_slugs.add(slug)
        kind = "person" if item.get("category") != "institutional_milestone" else "topic"
        entity_id = f"{kind}.{slug}"
        title = subject.get("name") or item.get("title") or slug
        summary = (
            f"{title}. This directory card exists so achievement links resolve. "
            "A fuller sourced article is not yet in the encyclopedia. UNVERIFIED / INCOMPLETE."
        )
        stub_citations = []
        for citation in item.get("citations") or []:
            cite_id = citation.get("id")
            if not cite_id:
                continue
            stub_citations.append(cite_id)
        stubs.append(
            {
                "slug": slug,
                "entity_id": entity_id,
                "title": title,
                "deck": summary,
                "completeness": "unverified",
                "citations": stub_citations,
            }
        )
        add_entity(
            {
                "id": entity_id,
                "kind": kind,
                "title": title,
                "aliases": subject.get("aliases") or [],
                "summary": summary,
                "body": summary,
                "route": f"#/article/{slug}",
                "completeness": "unverified",
                "citations": stub_citations,
                "related_ids": [],
            }
        )

    # Places and people required by existing navigation but not given a full article.
    if "moscow" not in {item["slug"] for item in articles_src}:
        add_entity(
            {
                "id": "place.moscow",
                "kind": "place",
                "title": "Moscow",
                "aliases": ["Moskva"],
                "summary": "Moscow hosted the 2002 Russia vs. Rest of the World rapid match.",
                "body": "Place notes for the 2002 Moscow match remain limited to the verified game record.",
                "route": "#/article/moscow",
                "completeness": "unverified",
                "citations": ["GM-01"],
                "related_ids": ["game.judit-kasparov-2002"],
                "related_slugs": ["polgar-kasparov-moscow2002"],
            }
        )
        stubs.append(
            {
                "slug": "moscow",
                "entity_id": "place.moscow",
                "title": "Moscow",
                "deck": "Moscow hosted the 2002 Russia vs. Rest of the World rapid match.",
                "completeness": "unverified",
                "citations": ["GM-01"],
            }
        )

    books = []
    for book in library["books"]:
        book_id = BOOK_IDS[book["slug"]]
        unverified = "UNVERIFIED" in json.dumps(book)
        books.append(
            {
                "id": book_id,
                "slug": book["slug"],
                "title": book["title"],
                "author": book.get("author"),
                "publisher": book.get("publisher"),
                "citations": book.get("citations") or [],
                "completeness": "unverified" if unverified else "verified",
                "entity_id": book_id,
                "summary": reader_text(book.get("summary") or ""),
                "rights_status": reader_text(book.get("rights_status") or ""),
                "availability_label": reader_text(book.get("availability_label") or ""),
                "external_url": book.get("external_url") or "",
                "linked_entities": book.get("linked_entities") or [],
            }
        )
        add_entity(
            {
                "id": book_id,
                "kind": "book",
                "title": book["title"],
                "aliases": book.get("aliases") or [],
                "summary": reader_text(book.get("summary") or ""),
                "body": reader_text(book.get("rights_status") or ""),
                "route": "#/library",
                "completeness": "unverified" if unverified else "verified",
                "citations": book.get("citations") or [],
                "related_ids": [],
                "related_slugs": book.get("linked_entities") or [],
                "date": book.get("publication_date"),
            }
        )

    notes = []
    for note in meanwhile["notes"]:
        notes.append(
            {
                "id": note["id"],
                "title": note.get("title"),
                "text": reader_text(note.get("summary") or ""),
                "category": note.get("category"),
                "relationship_basis": note.get("relationship_basis"),
                "citations": note.get("citations") or [],
                "completeness": "verified",
                "date": note.get("date"),
                "entity_ids": [],
                "related_slugs": note.get("related_entities") or [],
            }
        )

    games = []
    name_by_slug = {}
    for entity in entities:
        route = entity.get("route") or ""
        if route.startswith("#/article/"):
            name_by_slug[route.rsplit("/", 1)[-1]] = entity["title"]
    for game in games_src["games"]:
        game_id = GAME_IDS[game["slug"]]
        white_id = slug_id("person", game["white_slug"])
        black_id = slug_id("person", game["black_slug"])
        event_id = slug_id("event", game["event_slug"]) if game.get("event_slug") else None
        site_slug = game.get("place_slug")
        site_id = slug_id("place", site_slug) if site_slug else None
        if game["slug"] == "polgar-kasparov-moscow2002":
            site_id = "place.moscow"
            site_slug = "moscow"
        opening_id = slug_id("opening", game["opening_slug"]) if game.get("opening_slug") else None
        pgn_text = (ROOT / "data" / "pgn" / game["pgn_file"]).read_text(encoding="utf-8")
        white_elo = re.search(r'\[WhiteElo "(\d+)"\]', pgn_text)
        black_elo = re.search(r'\[BlackElo "(\d+)"\]', pgn_text)
        white_title, black_title = GAME_TITLES.get(game["slug"], (None, None))
        games.append(
            {
                "id": game_id,
                "slug": game["slug"],
                "title": game["title"],
                "white_id": white_id,
                "black_id": black_id,
                "white_name": name_by_slug.get(game["white_slug"], game["white_slug"]),
                "black_name": name_by_slug.get(game["black_slug"], game["black_slug"]),
                "event_id": event_id,
                "event_name": name_by_slug.get(game.get("event_slug") or "", "Russia vs. Rest of the World" if "moscow" in game["slug"] else "Budapest match"),
                "round": game.get("verified_round"),
                "site_id": site_id,
                "site_name": name_by_slug.get(site_slug or "", "Moscow" if site_id == "place.moscow" else "Site pending"),
                "route": f"#/game/{game['slug']}",
                "pgn_file": game["pgn_file"],
                "sha256": game["sha256"],
                "completeness": "verified",
                "historical": True,
                "pgn_pending": False,
                "citations": game.get("citations") or [],
                "date": game.get("date"),
                "result": game.get("result"),
                "eco": game.get("eco"),
                "opening_name": "Réti Opening" if game.get("opening_slug") == "reti-opening" else None,
                "opening_id": opening_id,
                "white_title": white_title,
                "black_title": black_title,
                "white_rating": white_elo.group(1) if white_elo else None,
                "black_rating": black_elo.group(1) if black_elo else None,
                "provenance": GAME_PROVENANCE[game["slug"]],
                "banner": "Verified historical score from PGN Mentor. Raw PGN preserved verbatim; no moves have been edited.",
                "summary": game.get("summary"),
            }
        )
        add_entity(
            {
                "id": game_id,
                "kind": "game",
                "title": game["title"],
                "aliases": [game["slug"]],
                "summary": game.get("summary") or "",
                "body": game.get("summary") or "",
                "route": f"#/game/{game['slug']}",
                "completeness": "verified",
                "citations": game.get("citations") or [],
                "related_ids": [white_id, black_id],
            }
        )

    # Resolve related slugs to entity IDs now that every encyclopedia slug exists.
    id_by_slug = {}
    for entity in entities:
        route = entity.get("route") or ""
        if "/" in route:
            id_by_slug[route.rsplit("/", 1)[-1]] = entity["id"]
    for book in books:
        id_by_slug[book["slug"]] = book["id"]
    for game in games:
        id_by_slug[game["slug"]] = game["id"]

    def resolve(slugs: list[str]) -> list[str]:
        resolved = []
        for slug in slugs:
            entity_id = id_by_slug.get(slug)
            if entity_id and entity_id not in resolved:
                resolved.append(entity_id)
        return resolved

    for entity in entities:
        entity["related_ids"] = resolve(entity.pop("related_slugs", []) or [])
        if entity.get("date") is None:
            entity.pop("date", None)
    for article in articles:
        article["related_ids"] = resolve(article.pop("related_slugs", []) or [])
        if article.get("game_id") is None:
            article.pop("game_id", None)
        if article.get("image_id") is None:
            article.pop("image_id", None)
    readable_titles = []
    for entity in entities:
        route = str(entity.get("route") or "")
        if route.startswith("#/article/") or route.startswith("#/game/"):
            slug = route.rsplit("/", 1)[-1]
            readable_titles.append((slug.replace("-", " "), entity.get("title") or slug))
    readable_titles.sort(key=lambda item: -len(item[0]))
    for article in articles:
        deck = article.get("deck") or ""
        summary_entity = next((item for item in entities if item.get("id") == article.get("entity_id")), None)
        for plain, title in readable_titles:
            deck = re.sub(rf"\b{re.escape(plain)}\b", title, deck, flags=re.IGNORECASE)
            if summary_entity:
                summary_entity["summary"] = re.sub(
                    rf"\b{re.escape(plain)}\b",
                    title,
                    summary_entity.get("summary") or "",
                    flags=re.IGNORECASE,
                )
        article["deck"] = deck
    for note in notes:
        note["entity_ids"] = resolve(note.pop("related_slugs", []) or [])

    # Hotel Alamac atlas card must keep the honest playing-room uncertainty visible.
    for entity in entities:
        if entity["id"] == "place.hotel-alamac":
            entity["summary"] = (
                "Hotel Alamac in Manhattan hosted the New York 1924 tournament. "
                "The exact playing room remains UNVERIFIED / INCOMPLETE."
            )
            entity["body"] = entity["summary"]
        if entity["id"] == "place.budapest" and "Judit Polgár" not in (entity.get("summary") or ""):
            entity["summary"] = "Budapest, birthplace of Judit Polgár and site of her 1993 match with Boris Spassky. " + (
                entity.get("summary") or ""
            )

    catalog_entries = []
    full_article_slugs = {item["slug"] for item in articles}
    stub_slugs = {item["slug"] for item in stubs}
    encyclopedia_slugs = full_article_slugs | stub_slugs
    tier1 = catalog.get("tier_1_priority_stubs") or {}
    tier2 = catalog.get("tier_2_catalog_index") or {}
    for tier_name, bucket, verified in (
        ("verified_stub", tier1, True),
        ("catalog_index", tier2, False),
    ):
        for group, kind in (("players", "person"), ("events", "event")):
            for item in bucket.get(group) or []:
                slug = item["slug"]
                overlap = slug in encyclopedia_slugs
                full_article = slug in full_article_slugs
                route = f"#/article/{slug}" if overlap else f"#/catalog/{slug}"
                record = {
                    "id": f"catalog.{slug}",
                    "slug": slug,
                    "kind": kind,
                    "title": item.get("canonical_name") or item.get("title") or slug,
                    "aliases": item.get("aliases") or [],
                    "tier": tier_name,
                    "verified_stub": verified,
                    "completeness": "verified" if verified else "unverified",
                    "route": route,
                    "overlap": overlap,
                    "full_article": full_article,
                    "encyclopedia_stub": slug in stub_slugs,
                    "pgnmentor_url": item.get("pgnmentor_url") or "",
                    "pgnmentor_label": item.get("pgnmentor_label") or "",
                    "notes": reader_text(item.get("notes") or item.get("pgnmentor_label") or ""),
                    "verification_status": item.get("verification_status") or (
                        "verified" if verified else "UNVERIFIED / INCOMPLETE"
                    ),
                }
                catalog_entries.append(record)
                if not overlap:
                    add_entity(
                        {
                            "id": record["id"],
                            "kind": kind,
                            "title": record["title"],
                            "aliases": record["aliases"],
                            "summary": record["notes"] or record["pgnmentor_label"],
                            "body": record["notes"] or record["pgnmentor_label"],
                            "route": route,
                            "completeness": record["completeness"],
                            "citations": [],
                            "related_ids": [],
                            "catalog_only": True,
                        }
                    )

    for entity_id, title, summary in (
        ("event.cambridge-springs-1904", "Cambridge Springs 1904", "International tournament, 1904."),
        ("event.st-petersburg-1914", "St. Petersburg 1914", "International tournament, 1914."),
        ("event.buenos-aires-1927", "Buenos Aires 1927", "World championship match, 1927."),
        ("event.folkestone-1933", "Folkestone 1933", "Chess Olympiad, 1933."),
        ("event.avro-1938", "AVRO 1938", "AVRO tournament, 1938."),
        ("event.russia-vs-world-2002", "Russia vs. Rest of the World", "2002 team match in Moscow. Short event stub."),
    ):
        if entity_id not in {item.get("id") for item in entities}:
            add_entity(
                {
                    "id": entity_id,
                    "kind": "event",
                    "title": title,
                    "aliases": [],
                    "summary": summary,
                    "body": summary,
                    "route": "#/timeline",
                    "completeness": "unverified",
                    "citations": [],
                    "related_ids": [],
                }
            )

    timeline = [
        {
            "id": "cambridge-springs-1904",
            "entity_id": "event.cambridge-springs-1904",
            "year": 1904,
            "label": "1904 Cambridge Springs",
            "place": "below",
            "article_route": "#/timeline",
        },
        {
            "id": "st-petersburg-1914",
            "entity_id": "event.st-petersburg-1914",
            "year": 1914,
            "label": "1914 St. Petersburg",
            "place": "above",
            "article_route": "#/timeline",
        },
        {
            "id": "new-york-1924",
            "entity_id": "event.new-york-1924",
            "year": 1924,
            "label": "1924 New York",
            "place": "below",
            "article_route": "#/article/new-york-1924",
        },
        {
            "id": "buenos-aires-1927",
            "entity_id": "event.buenos-aires-1927",
            "year": 1927,
            "label": "1927 Buenos Aires",
            "place": "above",
            "article_route": "#/timeline",
        },
        {
            "id": "folkestone-1933",
            "entity_id": "event.folkestone-1933",
            "year": 1933,
            "label": "1933 Folkestone",
            "place": "below",
            "article_route": "#/timeline",
        },
        {
            "id": "avro-1938",
            "entity_id": "event.avro-1938",
            "year": 1938,
            "label": "1938 AVRO",
            "place": "above",
            "article_route": "#/timeline",
        },
    ]

    for item in entities:
        if item.get("kind") == "person":
            item["sort_name"] = person_sort_name(item.get("title") or "", "person")
    for item in catalog_entries:
        if item.get("kind") == "person":
            item["sort_name"] = person_sort_name(item.get("title") or "", "person")
    for item in articles:
        if item.get("entity_type") == "person":
            item["sort_name"] = person_sort_name(item.get("title") or "", "person")
    for item in stubs:
        entity_id = item.get("entity_id") or ""
        if entity_id.startswith("person."):
            item["sort_name"] = person_sort_name(item.get("title") or "", "person")

    write_json(CONTENT / "bibliography.json", {"label": "Chessopedia bibliography", "sources": sources, "pages": pages})
    write_json(CONTENT / "entities.json", {"label": "Chessopedia entities", "entries": entities})
    write_json(CONTENT / "articles.json", {"label": "Chessopedia articles", "articles": articles, "stubs": stubs})
    write_json(CONTENT / "world_notes.json", {"label": "Meanwhile notes", "notes": notes})
    write_json(CONTENT / "images.json", {"label": "Chessopedia images", "images": image_records})
    write_json(CONTENT / "games.json", {"label": "Chessopedia games", "games": games})
    write_json(CONTENT / "timeline.json", {"label": "Chessopedia timeline", "events": timeline})
    write_json(CONTENT / "books.json", {"label": "Chessopedia books", "books": books})
    write_json(
        CONTENT / "press.json",
        {
            "newspaper_coverage": [
                {**item, "original_summary": reader_text(item.get("original_summary") or "")}
                for item in (press.get("newspaper_coverage") or [])
            ],
            "magazine_coverage": [
                {**item, "original_summary": reader_text(item.get("original_summary") or "")}
                for item in (press.get("magazine_coverage") or [])
            ],
        },
    )
    write_json(CONTENT / "achievements.json", {"achievements": achievements.get("achievements") or []})
    write_json(CONTENT / "catalog.json", {"entries": catalog_entries, "count": len(catalog_entries)})
    write_json(
        ROOT / "data" / "seed.json",
        {
            "label": "Chessopedia encyclopedia search export",
            "note": "Generated from data/content/entities.json.",
            "entries": [
                {
                    "id": item["id"],
                    "kind": item["kind"],
                    "title": item["title"],
                    **({"sort_name": item["sort_name"]} if item.get("sort_name") else {}),
                    "aliases": item.get("aliases") or [],
                    "summary": item.get("summary") or "",
                    "body": item.get("body") or "",
                    "route": item["route"],
                }
                for item in entities
            ],
        },
    )
    print(f"Compiled {len(articles)} articles, {len(stubs)} stubs, {len(entities)} entities, {len(catalog_entries)} catalog rows")


if __name__ == "__main__":
    compile_pack()
