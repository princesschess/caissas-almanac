# Chessopedia Public Domain & Archival Rights Guide

**Document Version:** 1.0 (Stage 1 Baseline)  
**Date Verified:** December 25, 2026 (America/New_York, UTC-5)  
**Prepared by:** Public Domain & Archival Rights Specialist  
**Target Project:** Chessopedia (offline-first, local macOS multimedia chess encyclopedia; no external publication or deployment)

> **Non-Legal-Advice Disclaimer:** This guide is archival rights research and operational curation guidance prepared for internal Stage 1 planning and asset validation. It is **not legal advice** and does not create an attorney-client relationship. Any move from local personal/internal offline use to **public, commercial, App Store, open-source, or international distribution** requires formal review by a qualified intellectual property (IP) attorney.

---

## 1. Scope & Core Principles

### 1.1 Local Offline-First Use vs. Future Public/Commercial Distribution
Chessopedia is currently designed as an **offline-first, local macOS application** that is not published or deployed externally. Even so, Stage 1 curation enforces **distribution-grade provenance discipline** from day one so that:
1. Every bundled asset has an auditable, machine-validated rights record.
2. We never silently mix clean Public Domain / CC0 assets with NonCommercial (`CC-NC`), ShareAlike (`CC-BY-SA`), or copyrighted press assets.
3. If Sara ever authorizes public, commercial, or international distribution later, the validator can immediately separate assets that are globally clear from those requiring replacement, attribution UI, or IP-attorney clearance.

### 1.2 The Non-Negotiable Provenance-First Rule
- **Never invent** dates, creators, catalog numbers, licenses, or URLs.
- **Default Gate:** Any asset whose publication date, author/composer death date (where relevant), repository terms, or dual-copyright audio clearance cannot be verified from a primary authoritative source MUST be tagged **`UNVERIFIED / DO NOT BUNDLE`** and rejected by the asset validator.
- **Upcoming Rollover Alert (6 days away):** All US statutory cutoffs below are verified as of **December 25, 2026** (post-January 1, 2026 Public Domain Day). On **January 1, 2027**, US public-domain cutoffs advance by one year:
  - Published books, texts, sheet music, artworks, photographs, and newspapers: **1930 -> 1931** (95 years after publication year).
  - Pre-1972 sound recordings (17 U.S.C. § 1401): **1925 -> 1926** (100 years after publication year for 1923–1946 recordings).

### 1.3 Alignment with Existing Stage 1 Workspace Drafts
Before drafting this guide, `/workspace/chessopedia-stage1-drafts/` was inspected on December 25, 2026:
- **Judit's Stage 1 drafts present:** `images/manifest.json` (4 downloaded photos), `library/reference-library.json` (4 books), `bibliography.json`, `meanwhile/world-notes.json`, `games/stage1-games.json`, `pgnmentor-stubs.json`, `scripts/check_assets.py`, `scripts/verify_stage1.py`, and Stage 1 articles.
- **Violet's curation file:** `violet-multimedia-curation.md` was **not yet present** in `/workspace/chessopedia-stage1-drafts/` as of this run; the schema and decision matrix below are designed to accept Violet's upcoming multimedia candidates directly.
- **Immediate Stage 1 alignment flags spotted in Judit's files** (addressed in detail in Sections 2–3):
  - `library/reference-library.json` (`bk-04-chess-strategy`, Edward Lasker's *Chess Strategy*): original print edition date is explicitly marked `UNVERIFIED / INCOMPLETE` -> must remain **metadata/external link only** (`UNVERIFIED / DO NOT BUNDLE` for full text) until exact pre-1931 English edition & translator rights are confirmed.
  - `library/reference-library.json` (`bk-02-ny1924`, *The Book of the New York International Chess Tournament 1924*, 1925): US Public Domain (1925 <= 1930), **but** editor Hermann Helms died in 1963 -> still protected under EU/UK/Canada life+70 until 2034.
  - `images/manifest.json` (`img-judit-polgar-2013`): licensed **CC BY-SA 3.0** AND depicts a **living person** (Judit Polgár) -> requires attribution, ShareAlike compliance if adapted, and right-of-publicity review before any commercial/public release.
  - `images/manifest.json` (`img-emanuel-lasker-1929`): German Federal Archives (*Bundesarchiv*, Bild 102-00457) licensed **CC BY-SA 3.0 de** -> requires exact credit line and ShareAlike awareness.
  - `images/manifest.json` (`img-ny1924-tartakower-edward-lasker` & `img-alexander-alekhine-bain`): Library of Congress Bain News Service (`ggbain.36710`, `ggbain.36943`) -> "No known restrictions on publication" is a curatorial statement, not a formal legal warranty (see § 3.1).

---

## 2. Historical Chess Books & Texts

### 2.1 US Public-Domain Cutoffs (Verified as of December 25, 2026)
Per the U.S. Copyright Office ([*Lifecycle of Copyright: 1930 Works in the Public Domain*](https://blogs.loc.gov/copyright/2025/12/lifecycle-of-copyright-1930-works-in-the-public-domain/), Dec 31, 2025) and Cornell University Library's [*Copyright Term and the Public Domain in the United States*](https://guides.library.cornell.edu/copyright/publicdomain):

| Publication Period (US Works) | US Copyright Status (as of Dec 25, 2026) | Chessopedia Bundling Rule |
|---|---|---|
| **Published through 1930** (Jan 1, 1930 – Dec 31, 1930 and earlier) | **Public Domain in the US** (95-year term expired; 1930 works entered PD on Jan 1, 2026). *(1931 enters Jan 1, 2027.)* | **Safe to Bundle Offline** (US PD), subject to clean scan/text provenance and international caveats below. |
| **Published 1931–1963** | Protected for 95 years **if** published with notice and renewed; PD **only if** published without notice (pre-1978) or copyright was **not renewed** after the initial 28-year term. | **`UNVERIFIED / DO NOT BUNDLE`** by default. Requires formal renewal search (Copyright Office records / Stanford Copyright Renewal Database) + IP-attorney review before bundling. Treat **pre-1931** as our safe bright line. |
| **Published 1964–1977** | Automatic renewal (95 years from publication if published with notice). | **Cite / Summarize Only** (Copyrighted). |
| **Published 1978–present** | Life of author + 70 years (or 95 years from publication / 120 years from creation for works made for hire). | **Cite / Summarize Only** (Copyrighted; e.g., Judit's `bk-01-polgar-trilogy`, 2012–2014). |

**Critical Edition Trap (Reprints & Translations):** Even when an original pre-1931 chess book is in the US public domain (e.g., Alekhine's 1925 *New York 1924* tournament book, `bk-02-ny1924`), **modern reprints** (such as Dover or contemporary annotated editions) may hold new copyrights in:
- New introductions, forewords, footnotes, or modern algebraic notation re-annotations;
- New translations (translations carry independent copyright);
- Newly created editorial selections or custom typography/illustrations.
Always source directly from a **verified pre-1931 edition** (scan or clean transcription of the original edition).

### 2.2 International Distribution Caveats
A work that is Public Domain in the United States is **NOT automatically Public Domain worldwide**:
- **Life + 70 Years (EU, UK, Canada, Australia, etc.):** Most Berne Convention jurisdictions calculate copyright from the **death of the last surviving author/editor/translator** + 70 years (Canada extended from life+50 to life+70 on December 30, 2022).
  - *Example (`bk-03-chess-fundamentals`):* José Raúl Capablanca's *Chess Fundamentals* (1921) — Capablanca died in **1942** (1942 + 70 = 2012) -> PD in the US **and** in life+70 jurisdictions.
  - *Example (`bk-02-ny1924`):* *The Book of the New York International Chess Tournament 1924* (1925) — Alekhine died in 1946 (1946 + 70 = 2016), **but** editor Hermann Helms died in **1963** (1963 + 70 = 2033) -> US PD today, **not** yet clear in life+70 jurisdictions until January 1, 2034.
  - *Example (`bk-04-chess-strategy`):* Edward Lasker's *Chess Strategy* — original English edition date is currently `UNVERIFIED / INCOMPLETE` in `reference-library.json`, and English translator Julius du Mont died in 1956 (1956 + 70 = 2026 -> expires Jan 1, 2027 in life+70 jurisdictions). Do **not** bundle full text until the exact pre-1931 edition and translator metadata are verified.
- **Berne Convention & Rule of the Shorter Term (Art. 7(8)):** Some countries cap a foreign work's term at the term of its country of origin, while others (including the US) do **not** apply the rule of the shorter term.
- **URAA Foreign Copyright Restoration (17 U.S.C. § 104A):** Foreign works published 1931 or later that fell into the US public domain solely for failure to comply with US formalities (notice/renewal) were **restored** to US copyright on January 1, 1996 if still protected in their home country. Pre-1931 works are safely past the 95-year US cap regardless, which is another reason pre-1931 is our bright line.

### 2.3 Repository-Specific Guidance

#### A. Project Gutenberg
Per Project Gutenberg's live [Permissions & Licensing Policy](https://www.gutenberg.org/policy/permission.html) (verified Dec 25, 2026):
- Most Project Gutenberg eBooks are US Public Domain, so no copyright permission is needed to reuse the underlying text.
- **Trademark Rule (CRITICAL):** *"Project Gutenberg"* is a **registered trademark**. Keeping the Project Gutenberg name, header, footer, or Small Print License triggers trademark terms—including **royalties for commercial use**—to prevent implying Project Gutenberg endorsement.
- **Best Practice for Chessopedia:**
  1. **If bundling full PD text:** Strip all Project Gutenberg headers, footers, license boilerplate, and *"Project Gutenberg"* trademark mentions so you bundle only the clean underlying public-domain text (and independently verify the original pre-1931 print edition date!).
  2. **If referencing only (Stage 1 pattern in `reference-library.json`):** Keep clean bibliographic/catalog metadata (title, author, original publication year, publisher) and link to the Project Gutenberg **landing page** (e.g., `https://www.gutenberg.org/ebooks/<id>`), **not** deep-linked raw files (Project Gutenberg explicitly prohibits deep-linking to raw HTML/TXT files).

#### B. Internet Archive
- **Distinguish Verified Pre-1931 PD Scans from CDL/Restricted Books:** Internet Archive hosts both genuine pre-1931 public-domain library scans (downloadable PDF/EPUB/DJVU/plain text without login) and post-1930 in-copyright books offered only via Controlled Digital Lending (CDL / "Borrow") or restricted previews.
- **Rule:** Only bundle scans/texts from Internet Archive where the **title page / copyright page inside the scan** confirms publication **<= 1930** (do not trust uploader metadata alone!). Never scrape, circumvent, or bundle CDL/borrow-only scans.

#### C. HathiTrust Digital Library
Per HathiTrust's live [Copyright & Access Policy](https://www.hathitrust.org/the-collection/search-access/copyright-access/) (verified Dec 25, 2026):
- HathiTrust distinguishes **PDUS** (Public Domain in the United States only — volumes published in the US >95 years ago, or foreign volumes treated as US PD for US IP addresses only) from **PD-worldwide** (volumes published outside the US >125 years ago, or verified worldwide PD).
- **Bulk/Download Caveats:** Member vs. non-member download limits apply, and some Google-digitized scans carry Google Books / HathiTrust terms restricting commercial redistribution of the scan images themselves (even though the underlying text is PD). For any future commercial release, verify scan-provider terms or extract/proofread clean plain text rather than redistributing third-party scan PDFs without review.

#### D. Library of Congress Digitized Books
- Digitized pre-1931 books in the Library of Congress General Collections / Rare Book Division carry explicit **Rights Advisory** statements on each item page. Verify that the item's publication date is <= 1930 and that no donor or third-party restriction is noted.

---

## 3. Chess Art & Archival Photographs

### 3.1 Live-Verified Repository Licensing & Open-Access Policies

| Repository | Live-Verified Policy (Dec 25, 2026) | Licensing Model | Key Caveats for Chessopedia |
|---|---|---|---|
| **The Metropolitan Museum of Art (Met Open Access)** | [Met Image & Data Resources FAQ](https://www.metmuseum.org/policies/frequently-asked-questions-image-and-data-resources) | **CC0 1.0 Universal** for images displaying the Open Access icon. | Only use items explicitly bearing the **Open Access** badge. Met explicitly warns that *"other third-party rights, such as trademarks, patents, or the rights of publicity or privacy, may apply to a work in the public domain."* |
| **Rijksmuseum (Rijksstudio / Open Data)** | [Rijksmuseum Information & Data Policy (§ 3.7)](https://data.rijksmuseum.nl/policy/information-and-data-policy) | **Public Domain Mark (PDM)** and/or **CC0 1.0** (§§ 3.7.1–3.7.2). Rare museum-held exceptions use **CC BY 4.0**. | Check the individual object page to confirm PDM / CC0 1.0 vs. CC BY 4.0 or third-party copyrighted modern artworks. |
| **National Gallery of Art (NGA)** | [Free Images & Open Access](https://www.nga.gov/artworks/free-images-and-open-access) & [Terms and Notices](https://www.nga.gov/terms-and-notices) | **Open Access** (60,000+ images free for commercial or non-commercial use); **CC0 1.0** for 130,000+ artwork open dataset. | Non-Open-Access site content defaults to **personal, educational, non-commercial use only**. Do not use NGA's logo or imply endorsement. |
| **Library of Congress (Prints & Photographs)** | Item-level *Rights Advisory* (e.g., Bain News Service `ggbain.36710`, `ggbain.36943`) | Often labeled **"No known restrictions on publication."** | **Not a legal warranty of Public Domain.** LoC states it is unaware of restrictions, but the user remains responsible for checking publication date, foreign copyright, and right of publicity. Verify <= 1930 US publication or clear PD basis. |
| **Wikimedia Commons** | Per-file license template (community-curated) | Mix of **CC0**, **PD-old / PD-US**, **CC BY**, **CC BY-SA**, etc. | **Never trust a Commons tag blindly.** Verify the underlying primary source (museum/LoC permalink, photographer death date, or pre-1931 US publication). Watch out for **CC BY-SA** (ShareAlike) and mislabeled press photos! |

### 3.2 CC0 vs. CC-BY vs. CC-BY-SA vs. CC-NC
- **CC0 1.0 / Public Domain Mark (Gold Standard):** No legal attribution requirement (though scholarly credit is good practice), no ShareAlike copyleft, no NonCommercial restriction. Safest for both offline bundling and any future commercial release.
- **CC BY (3.0 / 4.0):** Safe to bundle offline and commercially **provided** the app UI displays the required attribution (creator, title, source URL, license name + URL, and indication of any modifications).
- **CC BY-SA (3.0 / 4.0 / 3.0 de — e.g., Judit's `img-judit-polgar-2013` & `img-emanuel-lasker-1929`):**
  - *Unmodified standalone image* displayed inside an encyclopedia article with proper attribution: generally treated as a collective/aggregate work, not a derivative of the photo, so it does **not** force the entire app codebase or article prose under CC BY-SA.
  - *Hazard:* If you **crop creatively, composite, annotate, or remix** a CC BY-SA image into a new graphic (e.g., a custom collage or app banner), that derivative graphic **must** be licensed under the same CC BY-SA license. Keep CC BY-SA photos strictly unmodified (apart from technical resizing/format conversion) and display full credit + license link.
- **CC BY-NC / CC BY-NC-SA / CC BY-NC-ND (NonCommercial):** Acceptable **only** for strictly non-commercial local personal use. **Hard blocker** for any future paid app, App Store commercial distribution, or monetized product. Tag `bundle_tier: "attorney_review_required"` (or replace with CC0/PD before any public launch).

### 3.3 2D Faithful Art Reproduction Rules (US vs. EU vs. UK)
When a museum photographs a flat, **two-dimensional (2D) public-domain artwork** (e.g., a 17th-century oil painting of chess players or a 19th-century chess engraving):
- **United States:** Under *Bridgeman Art Library, Ltd. v. Corel Corp.*, 36 F. Supp. 2d 191 (S.D.N.Y. 1999) (and reinforced by *Meshwerks, Inc. v. Toyota Motor Sales U.S.A., Inc.*, 528 F.3d 1258 (10th Cir. 2008)), slavish photographic reproductions of 2D public-domain artworks lack the minimum originality required for a new US copyright.
- **European Union:** **Article 14 of the EU Copyright in the Digital Single Market (CDSM) Directive (2019/790)** explicitly provides that when the term of protection of a work of visual art has expired, any material resulting from an act of reproduction of that work is **not** subject to copyright or related rights unless the reproduction is original in the sense of being the author's own intellectual creation.
- **United Kingdom:** Historically, UK museums claimed copyright in faithful 2D photographs under the old "skill and labour" standard. However, in ***THJ Systems Ltd v. Sheridan* [2023] EWCA Civ 1354**, the Court of Appeal of England and Wales confirmed that UK copyright originality requires the *"author's own intellectual creation"* (free and creative choices), severely undermining copyright claims in slavish 2D art photos.
- **Practical Caveat (3D Objects & Museum Contracts):**
  - **3D objects** (e.g., antique Staunton or Lewis chessmen photographed with creative lighting and camera angle) **CAN** carry a fresh photographer's copyright! Always rely on explicit **CC0 / Open Access** (Met, Rijksmuseum, NGA) for photographs of 3D chess sets.
  - Even for 2D works, some museums restrict reuse via **website Terms of Use / contract** rather than copyright. Prefer Met/Rijksmuseum/NGA Open Access CC0 sources so neither copyright nor contract terms create friction.

### 3.4 Rights of Publicity, Privacy & Living Figures (Judit, Susan, and Sofia Polgár)
Copyright in a photograph belongs to the **photographer**, NOT the subject—meaning a CC-licensed Wikimedia Commons photo of a living chess player clears *copyright* (if the uploader truly owns it), **not** necessarily *right of publicity* or *privacy*!
- **Living & Recent Figures (e.g., Judit Polgár, Susan Polgár, Sofia Polgár):**
  - **Editorial / Biographical Use (Encyclopedia Context):** In the US, using a lawfully licensed photograph of a public figure (such as Judit Polgár) inside an informational/biographical encyclopedia article is generally protected under First Amendment / editorial-use principles.
  - **Commercial / Endorsement Risk:** Using a living player's name, portrait, or likeness in **app marketing, App Store screenshots, splash screens, icons, or promotional materials** can trigger state **Right of Publicity** claims (and EU/Hungarian personality rights) if it implies sponsorship or endorsement.
  - **Press Photos (1993/2002 Polgár matches, AP/Getty/Reuters, FIDE press photos):** Strictly **copyrighted** by the photo agency or photographer. **Never bundle** press photos unless explicitly licensed; stick to verified Wikimedia Commons own-work CC photos (like `img-judit-polgar-2013` by Przemysław Jahr, CC BY-SA 3.0) for local offline biographical entries, and flag for **IP-attorney review** before any public/commercial release.

---

## 4. Period Music Snippets Tied to Tournament Dates

### 4.1 The Two Separate Copyrights in Recorded Music
Every commercial music recording involves **two distinct copyrights** that MUST **both** be cleared before bundling an audio snippet:

1. **The Underlying Musical Composition** (melody, harmony, arrangement, and lyrics):
   - Governed by standard US copyright term rules.
   - **As of December 25, 2026:** Compositions published in the US **through 1930** are in the **US Public Domain** (1931 enters January 1, 2027).
   - **International Caveat:** In EU/UK/Canada (life + 70), the composition remains copyrighted for 70 years after the death of the **last surviving composer or lyricist**! (For example, Irving Berlin died in 1989 and Eubie Blake died in 1983—their 1910s–1920s songs are US PD today, but still protected in the EU/UK/Canada.)

2. **The Sound Recording** (the specific recorded performance/master):
   - Pre-February 15, 1972 sound recordings are governed in the US by the **Classics Protection and Access Act** (Title II of the Orrin G. Hatch–Bob Goodlatte **Music Modernization Act**, **17 U.S.C. § 1401**), verified live from the [U.S. Copyright Office](https://www.copyright.gov/music-modernization/pre1972-soundrecordings/):

| Sound Recording First Publication Period | Statutory Term (17 U.S.C. § 1401) | US Public-Domain Status (as of Dec 25, 2026) |
|---|---|---|
| **Published before 1923** (through Dec 31, 1922) | Protection ended Dec 31, 2021 | **Public Domain in the US** (since Jan 1, 2022). |
| **Published 1923–1946** | 95 + 5 = **100 years** after year of first publication | **1923, 1924, and 1925** are **Public Domain in the US** (1925 entered Jan 1, 2026). **1926 enters Jan 1, 2027.** |
| **Published 1947–1956** | 95 + 15 = **110 years** after year of first publication | Protected (1947 enters Jan 1, 2058). |
| **Fixed before Feb 15, 1972 (published 1957+ or unpublished)** | Protection ends **Feb 15, 2067** | Protected. |

> **Remastering / Transfer Nuance:** A faithful, mechanical digital transfer of an old 78 rpm disc or wax cylinder does not generally create a new US copyright in the underlying sound recording, **but** heavily restored/remixed commercial reissues or institutional website transfer licenses (see UCSB below) can introduce separate contractual or licensing constraints. Always check the hosting archive's own licensing page!

### 4.2 Safe Public-Domain / CC0 Audio Repositories (Live-Verified)

1. **Library of Congress — National Jukebox**
   - *Verified Source:* [LoC *Now See Hear!* Recorded Sound Division post (Oct 12, 2022)](https://blogs.loc.gov/now-see-hear/2022/10/good-times-are-here-new-to-the-national-jukebox/)
   - *Critical Nuance:* Originally launched in 2011 under a streaming-only agreement with **Sony Music Entertainment** (owner of Victor Talking Machine Co. masters). Following the January 1, 2022 MMA public-domain rollover, the LoC Recorded Sound Section enabled **direct public downloads** for **5,868 Victor Talking Machine Co. US sides published 1900–1922** held in LoC collections, with additional PD sides added over time.
   - *Chessopedia Rule:* Prioritize sides explicitly enabled for download by LoC (no stream-ripping of Sony-restricted streams).

2. **UCSB Cylinder Audio Archive**
   - *Verified Source:* [UCSB Cylinder Audio Archive — Copyright and Licensing](https://cylinders.library.ucsb.edu/licensing.php)
   - *Critical Nuance (Caught via Live Verification):*
     - **Cylinders recorded prior to December 31, 1922 (pre-1923):** UCSB explicitly states these are in the **US public domain** and *"can be freely downloaded and used for whatever purpose, commercial or non-commercial."*
     - **Cylinders recorded on or after January 1, 1923 (including 1923–1925):** Even though 1923–1925 underlying recordings are now US PD under 17 U.S.C. § 1401, UCSB's live licensing page still asserts that its **MP3 transfers** of post-1922 cylinders are `©2005-2022 by the Regents of the University of California` under **CC BY-NC 2.5** (Attribution-NonCommercial 2.5, credit: *"University of California, Santa Barbara Library"*).
   - *Chessopedia Rule:* Pre-1923 UCSB cylinders are **cleanest** (commercial or non-commercial). For 1923–1925 UCSB MP3 transfers, treat as **Safe to Bundle Offline (Non-Commercial with UCSB attribution)**, and flag for **IP-attorney review / clean WAV clearance** before any commercial distribution.

3. **Musopen (CC0 / Public Domain Classical Recordings)**
   - *Verified Source:* [Musopen — The Complete Chopin Collection on Internet Archive](https://archive.org/details/musopen-chopin) (`Usage: CC0 1.0 Universal`)
   - *Why It Matters:* Because **both** the 19th-century classical compositions (e.g., Chopin, d. 1849) **and** Musopen's modern recordings dedicated under **CC0 1.0 Universal** are free of copyright **worldwide**, Musopen CC0 recordings avoid *both* the MMA pre-1926 cutoff *and* EU/UK/Canada life+70 composer traps!
   - *Caveat:* Always verify the **per-recording license** on Musopen or Internet Archive—some Musopen recordings are **CC0 1.0 / Public Domain Mark**, while others are **CC BY** (requiring performer attribution).

---

### 4.3 Verified Candidate Period Music Recordings (10 Live-Verified Candidates)

All 10 candidates below were **live-verified on December 25, 2026** via their repository pages or official Library of Congress Recorded Sound Division downloadable catalog listing. *(Rejected during verification: Polla's Clover Gardens Orchestra, "Nightingale" waltz, 1924, UCSB `990039387600203776` — page confirms "This cylinder has not been digitized for online access." Also flagged `UNVERIFIED / DO NOT BUNDLE`: Internet Archive user-uploaded compilation `PaulWhitemanAndHisOrchestra-1924` until individual tracks' composition dates and transfer provenance are verified.)*

| # | Title | Composer / Lyricist (Dates Verified) | Performer / Ensemble | Rec. / Pub. Year | Repository & Live-Verified Source URL | Composition Rights (US 2026) | Sound Recording Rights (US 2026) | Bundle Verdict & Era Fit |
|---|---|---|---|---|---|---|---|---|
| 1 | **Easy Melody : fox trot** | Unlisted on UCSB record (verify before intl. use); bandleader Nathan Glantz (1860?–1937) | Nathan Glantz and His Orchestra | **1924** (Edison Blue Amberol 4832; Cyl. 10240) | UCSB Cylinder Audio Archive — https://cylinders.library.ucsb.edu/detail.php?query_type=mms_id&query=990035061060203776 | **US PD** (pub. <= 1924 <= 1930) | **US PD** (1924 <= 1925 under 17 U.S.C. § 1401); **UCSB MP3 transfer carries CC BY-NC 2.5 notice** | **Safe to Bundle Offline (Non-Commercial)**; *Needs Review before commercial release* (UCSB CC-NC transfer notice). **Exact 1924 NY Jazz Age fit.** |
| 2 | **June Night : fox trot** | Abel Baer (1893–1976) & Cliff Friend | Nathan Glantz and His Orchestra | **1924** (Edison Blue Amberol 4922; Cyl. 2784) | UCSB Cylinder Audio Archive — https://cylinders.library.ucsb.edu/detail.php?query_type=mms_id&query=990025576290203776 | **US PD** (pub. 1924 <= 1930; *Intl. caveat: Baer d. 1976 -> EU/UK/CA protected through 2046*) | **US PD** (1924 <= 1925); **UCSB MP3 transfer carries CC BY-NC 2.5 notice** | **Safe to Bundle Offline (Non-Commercial)**; *Needs Review before commercial/intl. release*. **Exact 1924 NY dance-band fit.** |
| 3 | **I'm Just Wild About Harry** (from *Shuffle Along*) | Noble Sissle & Eubie Blake (pub. 1921) | Paul Whiteman and His Orchestra | **1922** (Aug 1, 1922; Victor 18938) | LoC National Jukebox (confirmed downloadable PD set) — https://www.loc.gov/item/jukebox-63199/ | **US PD** (pub. 1921 <= 1930; *Intl. caveat: Blake d. 1983 -> EU/UK/CA protected through 2053*) | **US PD** (pre-1923; LoC downloadable PD set) | **Safe to Bundle Offline** (US). *Attorney review before intl. distribution.* **Prime NYC Broadway/Jazz Age fit for New York 1924.** |
| 4 | **Deenah : fox trot** | Henry Scharf | Harry Raderman's Jazz Orchestra | **1921** (Edison Blue Amberol 4300; Cyl. 6368) | UCSB Cylinder Audio Archive — https://cylinders.library.ucsb.edu/detail.php?query_type=mms_id&query=990026665270203776 | **US PD** (pub. <= 1921 <= 1930) | **US PD** (pre-1923; UCSB confirms free commercial & non-commercial PD) | **Safe to Bundle Offline** (clean US PD, no CC-NC). **Early 1920s NYC jazz fit for New York 1924.** |
| 5 | **Money Blues** | Hugo Frey | Joseph C. Smith's Orchestra (Plaza Hotel NYC band) | **1916** (Sept 25, 1916) | LoC National Jukebox (confirmed downloadable PD set) — https://www.loc.gov/item/jukebox-19693/ | **US PD** (pub. <= 1916 <= 1930) | **US PD** (pre-1923; LoC downloadable PD set) | **Safe to Bundle Offline** (US). **NYC hotel dance orchestra ambiance (echoes Hotel Alamac / NY 1924).** |
| 6 | **Castle's Lame Duck** | James Reese Europe (1880–1919) | Europe's Society Orchestra | **1914** (Feb 10, 1914; Victor 35372) | LoC National Jukebox (confirmed downloadable PD set) — https://www.loc.gov/item/jukebox-134542/ | **US PD** (pub. <= 1914) & **Life+70 PD** (Europe d. 1919 -> expired 1989) | **US PD** (pre-1923; LoC downloadable PD set) | **Safe to Bundle Offline** (strongest historical jazz/waltz candidate for 1910s–1920s NYC). |
| 7 | **Black and White Rag** | George Botsford (pub. 1908) | Albert Benzler (piano solo) | **1911** (U.S. Everlasting 380; Cyl. 14960) | UCSB Cylinder Audio Archive — https://cylinders.library.ucsb.edu/detail.php?query_type=mms_id&query=990045040350203776 | **US PD** (pub. 1908 <= 1930) | **US PD** (pre-1923; UCSB confirms free commercial & non-commercial PD) | **Safe to Bundle Offline** (clean US PD). **1900s–1910s chess era (Lasker/Capablanca rise) + chess-evocative title.** |
| 8 | **Smiler Rag** | Percy Wenrich (1887–1952) | Victor Orchestra (cond. Walter B. Rogers) | **1910** (Mar 1, 1910) | LoC National Jukebox (confirmed downloadable PD set) — https://www.loc.gov/item/jukebox-128575/ | **US PD** (pub. <= 1910) & **Life+70 PD** (Wenrich d. 1952 -> expired 2022) | **US PD** (pre-1923; LoC downloadable PD set) | **Safe to Bundle Offline** (clean US PD & life+70 composition). **Late-1900s / early-1910s era.** |
| 9 | **The Washington Post March** | John Philip Sousa (1854–1932; pub. 1889) | Sousa's Band (cond. Arthur Pryor) | **1902** (Jan 2, 1902; Victor 1183) | LoC National Jukebox (confirmed downloadable PD set) — https://www.loc.gov/item/jukebox-3408/ | **US PD** (pub. 1889) & **Life+70 PD** (Sousa d. 1932 -> expired 2002) | **US PD** (pre-1923; LoC downloadable PD set) | **Safe to Bundle Offline** (clean US PD & worldwide life+70 composition). **Late-19th / turn-of-century chess era.** |
| 10 | **Chopin Piano Works** (e.g., *Ballade No. 1, Op. 23*; *Grande Valse Brillante, Op. 18*; *Fantaisie-Impromptu, Op. 66*) | Frédéric Chopin (1810–1849) | Musopen / Aaron Dunn collection | Modern recording (uploaded 2015; **CC0 1.0**) | Internet Archive / Musopen — https://archive.org/details/musopen-chopin | **Worldwide PD** (Chopin d. 1849) | **CC0 1.0 Universal** (dedicated to public domain worldwide) | **Safe to Bundle Offline** (cleanest worldwide option). **19th-century European salon / classical chess era.** |

> **Verification Note on LoC National Jukebox URLs:** On December 25, 2026, direct automated `WebFetch` requests to `www.loc.gov` returned HTTP 403 / 520, whereas the official Library of Congress Recorded Sound Division blog post ([*Good Times Are Here!: New to the National Jukebox*](https://blogs.loc.gov/now-see-hear/2022/10/good-times-are-here-new-to-the-national-jukebox/)) loaded cleanly and explicitly lists each `https://www.loc.gov/item/jukebox-...` permalink, Victor catalog number, recording date, and downloadable PD status. Before downloading the actual audio files for bundling, open each `loc.gov/item/jukebox-...` page in a standard browser to confirm the active download button and capture the SHA-256 hash.

---

## 5. Historical Newspaper & Magazine Articles

### 5.1 Pre-1931 US Newspapers (Full Reproduction or Excerpts)
- **US Public-Domain Bright Line:** US newspapers and periodicals published **through December 31, 1930** (e.g., 1924 *New York Times*, *Brooklyn Daily Eagle*, or regional coverage of the New York 1924 International Chess Tournament at the Hotel Alamac) are in the **US Public Domain** as of 2026 (1931 enters Jan 1, 2027).
- **Best Source — Library of Congress *Chronicling America*:** Digitized historic US newspapers hosted by the Library of Congress (*Chronicling America*, `https://www.loc.gov/collections/chronicling-america/`) are explicitly curated as public-domain / no-known-restrictions US historical newspapers with open APIs and bulk downloads. Full article reproductions, clipped images, and verbatim excerpts from pre-1931 Chronicling America issues are **Safe to Bundle Offline**.
- **Commercial Aggregator Trap (Newspapers.com, ProQuest, Gale, NYT TimesMachine):** Even when a 1924 newspaper article is in the US public domain, commercial subscription databases bind subscribers to **Terms of Service (contract law)** restricting bulk scraping or redistribution of their proprietary scans and OCR text. **Rule:** Source pre-1931 newspaper scans/text from **Chronicling America** or open library archives rather than scraping commercial paywalled databases.

### 5.2 Post-1930 Magazines & Modern Press (e.g., 1993/2002 Polgár Coverage)
- **Copyrighted Periodicals:** Post-1930 coverage—including 1993 and 2002 press coverage of **Judit, Susan, and Sofia Polgár**, *Chess Life*, *New In Chess*, *British Chess Magazine*, *Sports Illustrated*, and post-1930 *New York Times* articles—is **protected by copyright**.
- **What Chessopedia MAY Do:**
  - **Cite and summarize historical facts in original prose** (dates, tournament results, Elo ratings, biographical milestones, and factual events are never copyrightable).
  - Include **very brief, attributed direct quotations** (e.g., a 1–2 sentence quote of a player's statement or a notable critical phrase) where strictly justified for commentary/historical context—recognizing that **Fair Use (17 U.S.C. § 107)** is a fact-specific legal defense, not a blanket license, and carries higher risk in a commercial app.
- **What Chessopedia MUST NOT Do:**
  - Never bundle full-text PDFs, screenshots, scans, or lengthy verbatim excerpts of post-1930 newspaper/magazine articles.
  - Tag all post-1930 press sources as **`cite_summarize_only`**.

### 5.3 Chess-Specific Rule: Game Scores vs. Annotations
- **Bare Chess Move Lists (PGN move sequences & basic factual headers):** Under US copyright law (*Feist Publications, Inc. v. Rural Telephone Service Co.*, 499 U.S. 340 (1991)), historical facts—including the sequence of moves played in a real chess game, player names, event, date, and result—are **not copyrightable**. Clean, unannotated PGN move lists are **Safe to Bundle Offline**.
- **Copyrighted Annotations & Editorial Compilations:** Prose commentary, analytical variations written by a modern annotator, tactical evaluations, custom diagram selections, and a book's unique curated selection/arrangement of games **ARE** copyrightable. Never copy prose annotations from post-1930 books, magazines, or commercial databases (e.g., ChessBase Mega Database commentary or *Judit Polgar Teaches Chess* annotations).

---

## 6. Asset Clearance Decision Matrix

| Media Type | Asset Scenario | Decision Tier | Required Action / Validator Gate |
|---|---|---|---|
| **Books & Texts** | Pre-1931 US edition (clean scan/text; PG trademark stripped if from Gutenberg; author/editor/translator verified) | **Safe to Bundle Offline** | Record original print year (<= 1930) & source URL. Flag international life+70 status if any contributor died after 1955. |
| **Books & Texts** | 1931–1963 book (unverified renewal) or unverified print edition (e.g., `bk-04-chess-strategy`) | **UNVERIFIED / DO NOT BUNDLE** | Hard-fail bundling. Keep metadata-only link until pre-1931 edition or renewal search is verified. |
| **Books & Texts** | Post-1930 copyrighted book (e.g., `bk-01-polgar-trilogy`, 2012–2014) or modern reprint commentary | **Cite / Summarize Only** | Metadata + original prose summary + external publisher link only. Zero text/diagram bundling. |
| **Art & Photos** | Met Open Access (CC0), Rijksmuseum (PDM/CC0), NGA Open Access (CC0) of pre-1931 / PD artworks | **Safe to Bundle Offline** | Record museum permalink, CC0/PDM tag, and scholarly credit line. |
| **Art & Photos** | LoC Prints & Photographs ("No known restrictions", e.g., Bain News Service <= 1930, `ggbain.36710`) | **Safe to Bundle Offline** | Verify <= 1930 publication/creation context; log LoC `hdl.loc.gov` permalink; note non-warranty advisory. |
| **Art & Photos** | Wikimedia Commons **CC BY** / **CC BY-SA** photo of historical figure (e.g., `img-emanuel-lasker-1929`, CC BY-SA 3.0 de) | **Safe to Bundle Offline** *(with strict attribution)* | Keep unmodified; display exact creator, license, and license URL in UI; verify ShareAlike isolation before public launch. |
| **Art & Photos** | Wikimedia Commons **CC BY-SA** photo of **living figure** (e.g., `img-judit-polgar-2013`) | **Needs IP-Attorney Review Before Any Public Distribution** *(OK for local offline biographical use with attribution)* | Display required CC BY-SA attribution; **never** use in marketing/icons/endorsement; clear right of publicity before any public/commercial release. |
| **Art & Photos** | Modern press/agency photo (AP, Getty, FIDE press) or **CC-NC** photo | **Cite / Summarize Only** *(Do Not Bundle)* | Do not bundle; replace with CC0/PD or verified CC-BY/CC-BY-SA Wikimedia Commons alternative. |
| **Period Music** | Pre-1923 US sound recording (LoC National Jukebox downloadable set or UCSB pre-1923 cylinder) + pre-1931 composition | **Safe to Bundle Offline** | Populate `dual_copyright_audio` for both composition and recording; flag composer death date for intl. life+70 review. |
| **Period Music** | Musopen **CC0 1.0** recording of PD classical composition (e.g., Chopin) | **Safe to Bundle Offline** *(Globally clean)* | Verify per-track CC0 1.0 tag; populate `dual_copyright_audio`. |
| **Period Music** | 1923–1925 US sound recording from **UCSB Cylinder Audio Archive** (MP3 transfer carries UCSB **CC BY-NC 2.5** notice) | **Needs IP-Attorney Review Before Any Public Distribution** *(Safe for local non-commercial offline use with UCSB credit)* | Credit *"University of California, Santa Barbara Library"*; obtain clean PD transfer or commercial WAV license before any commercial release. |
| **Period Music** | Post-1925 sound recording (1926+ until Jan 1, 2027) or post-1930 composition or unverified IA user upload | **UNVERIFIED / DO NOT BUNDLE** | Hard-fail validator. |
| **Newspapers & Magazines** | Pre-1931 US newspaper via LoC *Chronicling America* | **Safe to Bundle Offline** | Record publication title, exact issue date (<= 1930), and Chronicling America permalink. |
| **Newspapers & Magazines** | Post-1930 magazine/newspaper (e.g., 1993/2002 Polgár press, *Chess Life*, *New In Chess*, post-1930 *NYT*) | **Cite / Summarize Only** | Summarize facts in original prose; cite bibliographic source; no full-text or scan bundling. |
| **Chess Games (PGN)** | Bare historical move lists + factual headers (no modern prose annotations) | **Safe to Bundle Offline** | Verify move legality (`check_assets.py`); strip any copyrighted third-party prose commentary. |

---

## 7. Provenance Metadata Schema for the Chessopedia Validator

To extend Judit's existing `images/manifest.json` and `scripts/check_assets.py` into a unified Stage 1–2 asset validator, every bundled or referenced asset MUST carry a manifest entry conforming to the schema below.

### 7.1 Required & Conditional Fields

| Field | Type | Required | Description / Allowed Values |
|---|---|---|---|
| `asset_id` | string | **Always** | Unique stable ID (e.g., `aud-ny1924-whiteman-harry-1922`, `img-ny1924-tartakower-edward-lasker`). |
| `media_type` | enum | **Always** | `"book_text"` \| `"artwork"` \| `"photograph"` \| `"audio"` \| `"newspaper_article"` \| `"pgn_game"` |
| `title` | string | **Always** | Exact work title from primary source. |
| `creator` | string | **Always** | Author, artist, photographer, or performer (or `"Unknown"` if verified unknown on primary record). |
| `creation_or_publication_date` | string | **Always** | ISO date (`YYYY`, `YYYY-MM`, or `YYYY-MM-DD`) or explicit `"UNVERIFIED"` (which triggers validator hard-fail if bundled). |
| `source_repository` | string | **Always** | Hosting archive (e.g., `"Library of Congress National Jukebox"`, `"UCSB Cylinder Audio Archive"`, `"Met Open Access"`). |
| `source_url` | string (URI) | **Always** | Exact live-verified item landing page / archive permalink (no broken or guessed URLs). |
| `access_verified_date` | string (ISO) | **Always** | Date URL and rights statement were live-verified (`YYYY-MM-DD`). |
| `rights_basis` | string | **Always** | Concise factual basis (e.g., `"US published <= 1930 (17 U.S.C.)"`, `"CC0 1.0 Universal dedication"`, `"Pre-1923 US sound recording (17 U.S.C. § 1401)"`). |
| `license_spdx_or_tag` | enum | **Always** | `"PD-US"` \| `"PD-WORLDWIDE"` \| `"CC0-1.0"` \| `"CC-BY-4.0"` \| `"CC-BY-3.0"` \| `"CC-BY-SA-4.0"` \| `"CC-BY-SA-3.0"` \| `"CC-BY-SA-3.0-DE"` \| `"CC-BY-NC-2.5"` \| `"COPYRIGHTED-CITE-ONLY"` \| `"UNVERIFIED"` |
| `us_pd_cutoff_basis` | string | **Always** | Explicit cutoff rule applied (e.g., `"Published 1922 <= 1930 (text/comp); <= 1925 (audio)"` or `"N/A - CC0"`). |
| `international_clearance_status` | enum | **Always** | `"clear_worldwide"` \| `"us_only_life_plus_70_active"` \| `"unverified_international"` \| `"not_applicable_cite_only"` |
| `bundle_tier` | enum | **Always** | `"safe_to_bundle_offline"` \| `"cite_summarize_only"` \| `"attorney_review_required"` \| `"UNVERIFIED_DO_NOT_BUNDLE"` |
| `attribution_text` | string | **Always** | Exact credit string for UI display (required even for CC0/PD as scholarly provenance). |
| `trademark_or_publicity_flags` | array[enum] | **Always** | `[]` (empty if none), or any of: `"living_person_publicity"`, `"gutenberg_trademark_stripped"`, `"gutenberg_trademark_present"`, `"museum_no_endorsement"`, `"loc_no_warranty_advisory"`, `"sharealike_no_remix"`, `"noncommercial_transfer_license"`. |
| `dual_copyright_audio` | object | **Required iff `media_type == "audio"`** | Nested object with `composition` (`composer_lyricist`, `composer_death_year`, `composition_pub_year`, `us_rights_status`, `intl_rights_status`) and `sound_recording` (`performer`, `recording_pub_year`, `catalog_number`, `us_rights_status`, `transfer_license`). |
| `sha256` | string | **Required if bundled** | Hex SHA-256 of local bundled file (matches `scripts/check_assets.py`). |
| `reviewer_notes` | string | **Optional** | Escalation details, caveats, or verification notes. |

### 7.2 Sample JSON Manifest Entry (Dual-Copyright Audio)
```json
{
  "asset_id": "aud-ny1924-whiteman-harry-1922",
  "media_type": "audio",
  "title": "I'm Just Wild About Harry",
  "creator": "Paul Whiteman and His Orchestra",
  "creation_or_publication_date": "1922-08-01",
  "source_repository": "Library of Congress National Jukebox",
  "source_url": "https://www.loc.gov/item/jukebox-63199/",
  "access_verified_date": "2026-12-25",
  "rights_basis": "US Public Domain composition (1921 <= 1930) and pre-1923 US sound recording (17 U.S.C. § 1401; LoC downloadable PD set)",
  "license_spdx_or_tag": "PD-US",
  "us_pd_cutoff_basis": "Composition pub. 1921 <= 1930; Sound recording pub. 1922 <= 1925 (pre-1923 MMA tier)",
  "international_clearance_status": "us_only_life_plus_70_active",
  "bundle_tier": "safe_to_bundle_offline",
  "attribution_text": "Paul Whiteman and His Orchestra, 'I'm Just Wild About Harry' (Victor 18938, recorded August 1, 1922). Library of Congress National Jukebox. Public Domain (US).",
  "trademark_or_publicity_flags": [],
  "dual_copyright_audio": {
    "composition": {
      "composer_lyricist": "Noble Sissle and Eubie Blake",
      "composer_death_year": 1983,
      "composition_pub_year": 1921,
      "us_rights_status": "PD-US",
      "intl_rights_status": "Protected in life+70 jurisdictions (Eubie Blake d. 1983 -> through 2053)"
    },
    "sound_recording": {
      "performer": "Paul Whiteman and His Orchestra",
      "recording_pub_year": 1922,
      "catalog_number": "Victor 18938",
      "us_rights_status": "PD-US (17 U.S.C. § 1401)",
      "transfer_license": "None (Library of Congress downloadable PD set)"
    }
  },
  "sha256": "PENDING_DOWNLOAD_HASH",
  "reviewer_notes": "Confirmed in LoC Recorded Sound Division's 5,868 downloadable 1900-1922 PD sides (blogs.loc.gov/now-see-hear/2022/10/good-times-are-here-new-to-the-national-jukebox/). Clear for US offline bundle; requires IP-attorney review before international distribution."
}
```

### 7.3 Hard-Fail Validator Rules (For `scripts/check_assets.py` / CI)
The Chessopedia asset validator MUST **hard-fail** a build if any bundled file violates these rules:
1. **Missing Mandatory Provenance:** Any bundled asset missing `asset_id`, `source_url`, `access_verified_date`, `rights_basis`, `license_spdx_or_tag`, `bundle_tier`, or `sha256`.
2. **Blocked Bundle Tiers:** Any local bundled file whose `bundle_tier` is `"UNVERIFIED_DO_NOT_BUNDLE"` or `"cite_summarize_only"`.
3. **Unverified Audio Dual-Copyright:** Any asset with `media_type == "audio"` missing `dual_copyright_audio.composition` OR `dual_copyright_audio.sound_recording`, or where either `composition_pub_year > 1930` (unless `CC0-1.0` / `PD-WORLDWIDE`) or `recording_pub_year > 1925` (unless `CC0-1.0` modern recording).
4. **Gutenberg Trademark Leak:** Any bundled `book_text` containing the string `"Project Gutenberg"` (case-insensitive) unless explicitly whitelisted for non-commercial PG-licensed use.
5. **Commercial-Release Gate (Future Flag `--commercial-release`):** Automatically reject any bundled asset carrying `CC-BY-NC-*`, `noncommercial_transfer_license`, `attorney_review_required`, `living_person_publicity`, or `us_only_life_plus_70_active` (when targeting international stores).

---

## 8. Pre-Bundle Risk Checklist & IP-Attorney Escalation Triggers

### 8.1 Pre-Bundle Checklist (Run Before Every New Asset Enters the Bundle)
- [ ] **Primary source verified live:** Exact archive/museum URL opened and confirmed matching title, creator, and date.
- [ ] **US cutoff verified (2026):** Text/art/photo/newspaper published **<= 1930** (or explicit CC0 / CC-BY / CC-BY-SA); sound recording published **<= 1925** (or explicit CC0 modern recording).
- [ ] **Dual-copyright checked (Audio only):** Both composition AND sound recording cleared independently, AND archive transfer terms checked (e.g., UCSB pre-1923 vs. post-1922 CC-NC).
- [ ] **Trademark / endorsement stripped:** Project Gutenberg headers/footers removed from bundled texts; no museum logos or implied endorsement.
- [ ] **Attribution wired to UI:** Exact `attribution_text` and license URL (for CC-BY / CC-BY-SA) stored in manifest and rendered in-app.
- [ ] **Integrity hashed:** Local file SHA-256 recorded in manifest and verified by validator.
- [ ] **No copyrighted prose/annotations:** PGNs contain moves + factual headers only; post-1930 press/books are cited and summarized in original prose only.

### 8.2 Mandatory IP-Attorney Escalation Triggers (Before Any Public or Commercial Distribution)
Stop and consult a qualified IP attorney before proceeding if **any** of the following apply:
1. **Transition to Public, Commercial, or App Store Distribution:** Any plan to sell, distribute publicly, or release Chessopedia outside Sara's local personal macOS environment.
2. **International Distribution:** Distributing US-PD works where an author, editor, translator, or composer died within the last 70 years (e.g., Hermann Helms d. 1963 in *NY 1924*; Eubie Blake d. 1983 in *"I'm Just Wild About Harry"*; Abel Baer d. 1976 in *"June Night"*).
3. **Living Figures & Right of Publicity:** Using photos, names, or biographical portraits of living chess figures (**Judit, Susan, and Sofia Polgár**) in any public or commercial product—especially anywhere near marketing, App Store listings, or branding.
4. **NonCommercial / Transfer-License Conflicts:** Using UCSB post-1922 MP3 transfers (CC BY-NC 2.5 notice) or any `CC-NC` asset in a commercial product.
5. **1931–1963 "Unrenewed" US Works:** Relying on non-renewal or missing-notice arguments for any 1931–1963 book, photo, or magazine article.
6. **Fair Use Reliance:** Including any verbatim quotation or excerpt from a post-1930 copyrighted book, magazine, or newspaper beyond brief factual citation.
7. **CC BY-SA Modifications:** Any cropping, compositing, or UI derivative work made from a `CC BY-SA` asset (such as `img-judit-polgar-2013` or `img-emanuel-lasker-1929`).
