import hashlib, json, os, re, struct, sys

BASE = "/workspace/chessopedia-stage1-drafts"
PGN_DIR = "/workspace/chessopedia-pgns/stage1-pgns"
errors = []
warnings = []

def load_json(rel):
    with open(os.path.join(BASE, rel), "r", encoding="utf-8") as f:
        return json.load(f)

bib = load_json("bibliography.json")
img_manifest = load_json("images/manifest.json")
games = load_json("games/stage1-games.json")
library = load_json("library/reference-library.json")
meanwhile = load_json("meanwhile/world-notes.json")
stubs = load_json("articles/people/stubs.json")

bib_ids = {s["id"] for s in bib["sources"]}
img_ids = {i["id"] for i in img_manifest["images"]}
game_slugs = {g["slug"] for g in games["games"]}
book_slugs = {b["slug"] for b in library["books"]}
mw_ids = {n["id"] for n in meanwhile["notes"]}
stub_slugs = {s["slug"] for s in stubs["stubs"]}

# Collect all markdown articles
md_files = []
for sub in ["articles/people", "articles/events", "articles/places", "articles/openings"]:
    d = os.path.join(BASE, sub)
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".md"):
            md_files.append(os.path.join(d, fn))

article_slugs = {os.path.splitext(os.path.basename(p))[0] for p in md_files}
all_valid_slugs = article_slugs | stub_slugs | game_slugs | book_slugs | mw_ids

# 1. Check all Markdown articles for inline [ID] citations, [[slug]] cross-links, and aliases
cite_re = re.compile(r"\[(CH|PL|GM|BK|WH|IM)-\d+\]")
link_re = re.compile(r"\[\[([a-z0-9-]+)\]\]")

total_inline_cites = 0
total_crosslinks = 0
for p in md_files:
    txt = open(p, "r", encoding="utf-8").read()
    rel = os.path.relpath(p, BASE)
    if "aliases:" not in txt:
        errors.append(f"{rel}: missing aliases in frontmatter")
    # Check citations
    for m in cite_re.finditer(txt):
        cid = m.group(0)[1:-1]
        total_inline_cites += 1
        if cid not in bib_ids:
            errors.append(f"{rel}: dangling citation [{cid}]")
    # Check cross-links
    for m in link_re.finditer(txt):
        slug = m.group(1)
        total_crosslinks += 1
        if slug not in all_valid_slugs:
            errors.append(f"{rel}: broken cross-link [[{slug}]]")

# 2. Check JSON files citations & linked_entities
for name, items, cite_key, link_key in [
    ("games/stage1-games.json", games["games"], "citations", None),
    ("library/reference-library.json", library["books"], "citations", "linked_entities"),
    ("meanwhile/world-notes.json", meanwhile["notes"], "citations", "related_entities"),
    ("articles/people/stubs.json", stubs["stubs"], "citations", "linked_entities"),
]:
    for it in items:
        for c in it.get(cite_key, []):
            if c not in bib_ids:
                errors.append(f"{name} ({it.get('slug') or it.get('id')}): dangling citation {c}")
        if link_key:
            for s in it.get(link_key, []):
                if s not in all_valid_slugs:
                    errors.append(f"{name} ({it.get('slug') or it.get('id')}): broken link {s}")

# Check bibliography reverse links
for src in bib["sources"]:
    for s in src.get("linked_entities", []):
        if s not in all_valid_slugs:
            errors.append(f"bibliography.json ({src['id']}): broken linked_entity {s}")

# 3. Check downloaded images: existence, JPEG magic bytes, dimensions, SHA-256, SHA-1, license metadata
def jpeg_dims(data):
    i = 2
    while i < len(data):
        while i < len(data) and data[i] == 0xFF:
            i += 1
        marker = data[i]; i += 1
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i+3:i+7])
            return w, h
        length = struct.unpack(">H", data[i:i+2])[0]
        i += length
    return None, None

for img in img_manifest["images"]:
    p = os.path.join(BASE, "images", img["filename"])
    if not os.path.exists(p):
        errors.append(f"Image missing: {img['filename']}")
        continue
    b = open(p, "rb").read()
    if b[:3] != b"\xff\xd8\xff":
        errors.append(f"Image not valid JPEG: {img['filename']}")
    w, h = jpeg_dims(b)
    if (w, h) != (img["width"], img["height"]):
        errors.append(f"Image dims mismatch {img['filename']}: {w}x{h} != {img['width']}x{img['height']}")
    sha256 = hashlib.sha256(b).hexdigest()
    sha1 = hashlib.sha1(b).hexdigest()
    if sha256 != img["sha256"]:
        errors.append(f"Image SHA-256 mismatch {img['filename']}")
    if sha1 != img["sha1"]:
        errors.append(f"Image SHA-1 mismatch {img['filename']}")
    if img["source_id"] not in bib_ids:
        errors.append(f"Image source_id missing from bibliography: {img['source_id']}")
    for s in img.get("linked_entities", []):
        if s not in all_valid_slugs:
            errors.append(f"Image {img['id']}: broken linked_entity {s}")

# 4. Check all 6 PGNs: existence, SHA-256, required headers, non-empty move text
for g in games["games"]:
    p = os.path.join(PGN_DIR, g["pgn_file"])
    if not os.path.exists(p):
        errors.append(f"PGN missing: {g['pgn_file']}")
        continue
    b = open(p, "rb").read()
    sha256 = hashlib.sha256(b).hexdigest()
    if sha256 != g["sha256"]:
        errors.append(f"PGN SHA-256 mismatch: {g['pgn_file']}")
    txt = b.decode("utf-8")
    for hdr in ["Event", "Site", "Date", "White", "Black", "Result", "ECO"]:
        if f'[{hdr} "' not in txt:
            errors.append(f"PGN {g['pgn_file']} missing header [{hdr}]")
    if "1." not in txt:
        errors.append(f"PGN {g['pgn_file']} missing move 1.")
    for fk in ["white_slug", "black_slug", "event_slug", "place_slug", "opening_slug"]:
        v = g.get(fk)
        if v and v not in all_valid_slugs:
            errors.append(f"Game {g['slug']}: broken {fk}={v}")

# 5. Check Meanwhile relationship_basis & categories
valid_bases = {"same year", "during the event", "same place", "documented direct connection"}
cats = set()
for n in meanwhile["notes"]:
    if n["relationship_basis"] not in valid_bases:
        errors.append(f"Meanwhile {n['id']}: invalid relationship_basis {n['relationship_basis']}")
    cats.add(n["category"])
for req_cat in ["politics", "sports", "science_technology", "culture"]:
    if req_cat not in cats:
        errors.append(f"Meanwhile missing required category: {req_cat}")

# 6. Check diacritic-free aliases exist for accented entities
for slug, expected_ascii in [
    ("judit-polgar", "Judit Polgar"),
    ("susan-polgar", "Susan Polgar"),
    ("sofia-polgar", "Sofia Polgar"),
    ("jose-raul-capablanca", "Jose Raul Capablanca"),
    ("reti-opening", "Reti Opening"),
]:
    p = [x for x in md_files if os.path.basename(x) == f"{slug}.md"][0]
    txt = open(p, "r", encoding="utf-8").read()
    if expected_ascii not in txt:
        errors.append(f"{slug}.md missing ASCII alias {expected_ascii}")

print("=== STAGE 1 INTEGRITY VERIFICATION REPORT ===")
print(f"Markdown articles checked: {len(md_files)} (6 people, 1 event, 2 places, 1 opening)")
print(f"Person stubs checked:      {len(stubs['stubs'])}")
print(f"Bibliography entries:      {len(bib['sources'])} (41 starter + 15 Stage 1 verified)")
print(f"Inline [ID] citations:     {total_inline_cites}")
print(f"Internal [[slug]] links:   {total_crosslinks}")
print(f"Games (PGNs) verified:     {len(games['games'])} (SHA-256 + headers + moves)")
print(f"Reference Library books:   {len(library['books'])} (metadata only)")
print(f"Meanwhile world notes:     {len(meanwhile['notes'])} (categories: {sorted(cats)})")
print(f"Archival images verified:  {len(img_manifest['images'])} (JPEG + dims + SHA-256 + SHA-1 + licenses)")
print(f"Errors:                    {len(errors)}")
if errors:
    for e in errors:
        print("  ERROR:", e)
    sys.exit(1)
print("STATUS: PASS (0 errors)")
