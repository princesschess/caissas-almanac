# Chessopedia
## Multimedia Reference Library — Work development brief
**Updated draft handoff • 25 December 2026 • v1.5**

This consolidated Markdown brief incorporates Amendment 01 v1.2 (capped Stage 1) and draft Amendment 02 v1.3 (plugin workflow and visual gate). It also incorporates Amendment 03 v1.4, the annotated bibliography and claim-level provenance register. Read all three included documents for the detailed change record. The original v1.0 illustrated PDF is preserved for visual reference; this updated START-HERE.md controls where the documents differ. No Work session, implementation or publication is authorized by preparing this draft.

### The brief
Build a chess-focused multimedia encyclopedia that combines the depth of a well-organized reference library with the pleasure of exploring an old CD-ROM encyclopedia. Chessopedia is a visual, searchable, cross-linked historical resource covering players, tournaments, games, books, places, discoveries and the world around them.

Sara wants an encyclopedia first. It should be worth using even without AI, a subscription, a network connection, or a game mechanic. The approved visual direction borrows the spirit of Microsoft Encarta and Britannica CD-ROM editions, not their assets or trademarks. Work must treat the included three retro multimedia designs as the primary reference, with the earlier editorial and exploratory views as supporting designs.

### Scope decisions already made
- Reference-led, not a children's training app, tournament director simulator, SMCC dashboard, or Chess Nuts management system. Keep those projects separate.
- A single cohesive application with Encyclopedia, Atlas, Time Machine, Game Archive and Reference Library. A Living Newspaper view may sit within the archive and chronology.
- Real historic photographs and documented facts, large readable type, visible citations and relationships. Do not substitute generic cards, a ubiquitous permanent sidebar, or low-quality invented historical scenes.
- Historic games can be replayed; book records need not imply ownership of or access to the books.
- Include small period-context notes: **Meanwhile, in the World…** World leaders, inventions, public figures, headlines, sports, culture and everyday life.
- Mystery quests and elaborate simulated worlds are deferred. Avoid features that require paying for continuous generations or model calls. No spending, external account creation, or publication is authorized by this brief.

### What Work should deliver first
First deliver a locally runnable, navigable Stage 0 visual shell with three primary views and an editable design study. After Sara reviews the visual direction, proceed to the capped Stage 1 offline encyclopedia. See the updated Stage 0 and Stage 1 below. The platform remains a proposed decision; evaluate a portable, local-first desktop app for Mac first.

---PAGE---

## 1. Visual system and quality bar
**Primary design direction:** the three latest multimedia mockups (Appendix A–C). Sara explicitly said she loved the direction. Keep the navigational identity and editorial proportions rather than copying every pixel.

- Deep navy (#122840), muted bronze (#CFAD66), warm paper (#F5F0DF), slate-blue accents and restrained metallic navigation. A carefully drawn original crest/book emblem, not a generic app mark.
- Upper horizontal toolbar for Home, Back, A–Z Index, Atlas, Time Machine, Games and Library; persistent search field. Keyboard shortcuts and navigation history; no obligatory side rail.
- Home feels like opening a curated multimedia reference volume: one large authentic archival feature, an illustrated section directory, rotating featured topics selected from approved content.
- Reading view feels like an illustrated encyclopedia: a dominant article heading, good serif reading typography, clear sections, large authentic portraits, linked names, article contents and sources. Adjustable text size and clear focus states; allow images and references to collapse on small screens.
- Time Machine uses a dark, immersive chronological canvas with contrasting timelines, selected event and cross-links. Atlas, newspaper and books can use different page compositions while retaining the same typography, toolbar and crest.
- Embrace the useful qualities of 1990s multimedia: tactility, beveled controls, strong editorial voice, visually distinct reference tools; do not replicate tiny text, inaccessible controls or obsolete resolution restrictions.
- Prefer actual verified imagery over AI illustrations. An image must have provenance, rights, attribution and explicit labels for any reconstruction. Do not fabricate a historical photograph, scan or quote.
- Use accessible contrast, scalable type, generous tap targets, keyboard navigation, no hover-only information, and test the MacBook at actual window sizes. Make dark timeline and light reading modes independently readable.

### Design inspirations (reference only)
- Microsoft Encarta / Britannica CD-ROM: multimedia reference and navigable topic views; example [Encarta MindMaze screenshots](https://www.mobygames.com/game/51797/microsoft-encarta-included-game/screenshots/).
- [Where in the World Is Carmen Sandiego? (1992 Deluxe)](https://www.mobygames.com/game/8195/where-in-the-world-is-carmen-sandiego-deluxe-edition/screenshots/) and [1996 edition](https://www.mobygames.com/game/206964/where-in-the-world-is-carmen-sandiego/screenshots/): travel, location-specific context, notebook and almanac. No detective plot in first release.
- [Oregon Trail II](https://www.mobygames.com/game/2217/oregon-trail-ii/screenshots/): maps and historical diary; [3D Atlas](https://www.mobygames.com/game/103255/3d-atlas/): spatial browsing; [Museum of the World](https://artsandculture.google.com/experiment/the-museum-of-the-world/zgGAGPpSNAynjg?hl=en): chronological cultural connections; [Histography](https://histography.io/): dense browsable historical timelines.

---PAGE---

## 2. User journeys and reference sections
### Home & discovery
Search by player, book, event, opening, city, year, country or alternate spelling. Browse A–Z or by subject; feature a different verified article periodically. Home, back/forward, bookmarks and reading history should work consistently. User can switch to a saved article without losing their place.

### Encyclopedia
Person articles: name variants, birth/death dates, countries or historical affiliations, biography, titles, career chronology, statistics with dated sources, notable games, books and relationships. Event articles: dates and locations, participants, format, standings, photographs, results, primary sources and replayable games. Opening/idea articles: explanation, game examples and references. Organization/place articles link relevant people and events. Display uncertainty and competing claims, not false precision.

### Game Archive
Import PGN from local files, validate, preview counts/errors, deduplicate, preserve raw originals and link to events and players. Search by player, opponent, date, color, event, opening, result. Provide board with notation, first/previous/next/last controls, flip, position export and optional comments/variations only where supported. A historical game is evidence, not a fabricated analysis. Engine evaluation is optional later, not required to replay.

### Time Machine & Atlas
Pan/zoom chronologically, select event, compare the world-history track and jump to article, standings or game. Date ranges and approximate dates must be represented honestly. Atlas locates tournaments, birthplace, clubs, venues and book publication places when known; filter by era and place, show former place names and historical boundary uncertainty. Use a local, licensed basemap or simple offline geography rather than a billable live maps API. Defer heavy 3D and map tiling.

### Reference Library & Living Newspaper
Catalog books, authors, publication year/edition, ISBN or archive identifier, publisher, subject, table of contents only where permitted, owned/available status, citation, edition and online link. Provide links to public-domain digital editions; do not include copyrighted full books without rights. Living Newspaper presents date-stamped stories and facsimiles of permitted original clippings, grouped by region/year and linked to the people and tournaments in them. Clearly distinguish modern summaries from original reporting.

### Personal exploration
Save bookmarks, notes and collections of related articles/games, with local export. Future graph view (Obsidian-like) shows typed relationships among people, places, books, games and historical events. Keep an accessible list alternative; no mandatory account or cloud syncing.

---PAGE---

## 3. Meanwhile, in the World…
A lightweight feature that ties chess to the eras in which it happened. It should invite exploration without overwhelming a chess article.

**Article:** a small, expandable context box, spatially secondary to the chess content. Each fact has a date, geography, source and optional linked image or reference. Avoid claiming a chess player personally witnessed or reacted to a world event unless a source documents that connection.

**Time Machine:** an optional second horizontal track beneath chess events. Toggle world topics (politics, science, inventions, culture, sports, economy, daily life). Selecting a world event shows a short sourced summary, date and related chess events from the time; users may follow the source.

**Atlas / newspaper:** a locality's period names, relevant headlines, contemporary institutions, travel and daily life; archive clips attributed to the outlet, issue date and page. A modern news summary is not a period headline.

### Example context for New York 1924
- Political leaders: Calvin Coolidge was US president; Ramsay MacDonald took office as Britain's prime minister on 22 January 1924. Sources: [White House](https://www.whitehouse.gov/presidents/calvin-coolidge/) and [UK government history](https://history.blog.gov.uk/2014/01/22/whats-the-context-britains-first-labour-government-takes-office-22-january-1924/).
- Sports: Chamonix hosted the first Winter Olympics, 25 January to 5 February 1924, before the chess tournament. [IOC history](https://www.olympics.com/ioc/history).
- Technology and science: look for documented 1924 inventions, scientific advances and changes in transportation; do not manufacture a sample event just to fill a category.
- In the news: retrieve real period newspapers published around the event dates. [Chronicling America, Library of Congress](https://www.loc.gov/collections/chronicling-america/) offers digitized newspapers, with source dates and issue pages.
- Culture and everyday life: research contemporary notable figures, literature, film, music titles, fashion and local cost examples. Record historical currency, location, date and units; do not silently translate today's prices or purchasing power.

### Context data fields
Title; summary; category; start/end and precision; location and historical place name; source citation plus URL; creation/refresh/reviewer date; one or more related chess entities; relationship basis (same year, overlapping dates, same place, or documented direct connection); asset and rights if any.

### Editorial policy
Only display facts with evidence. Distinguish "same year" from "during the event." Use exact date of office tenure, invention/public launch/recognition and newspaper publication; do not flatten these distinctions. Make topical notes optional; link to original sources. Keep music to text metadata and references, not embedded tracks.

---PAGE---

## 4. Content sources and acquisition strategy
**Start with an editorially curated seed collection; expand using repeatable imports.** Links below are research leads, not licenses to bulk copy material. Work must check use terms, download/API limits and item-level permissions before processing or distributing any source. Preserve original citations and separate licensed content from user-only imports.

### Chess history and biographical evidence
- [Bill Wall Chess Archive](https://sites.google.com/view/billwallchessarchive/) and [article index](https://billwallchess.blogspot.com/2021/02/list-of-walls-chess-blogs-and-stories.html): topic discovery, names, dates, chess history; verify important claims against primary evidence.
- [Edward Winter's Chess Notes archive](https://chesshistory.com/winter/archives.html): detailed historical research, corrections, original references. Link, cite and write original summaries; do not reproduce whole articles.
- [Batgirl's chess history articles](https://www.chess.com/article/member/batgirl): research leads and narratives; link and cite, respect publisher rights.
- [ChessSTOR](https://chessstor.org/): historical tournament records; verify record provenance and reuse conditions.
- [FIDE ratings](https://ratings.fide.com/profile/700070/top), [Judit Polgár official site](https://juditpolgar.com/): official/first-party profile facts. Titles and dates may reflect different milestones; preserve distinctions.
- [Wikidata data access](https://www.wikidata.org/wiki/Help:Data_access): structured CC0 discovery and cross-identifiers. Wikipedia is a useful index to citations, not a source of unqualified certainty. If reusing article text, comply with its license and attribution obligations.

### Games, books and original artifacts
- [PGN Mentor](https://www.pgnmentor.com/files.html): games by player and event, including Judit Polgár. Import user-selected PGN; check conditions before bundling a third-party collection. Preserve source and permissions for annotations.
- [Project Gutenberg's chess books](https://www.gutenberg.org/ebooks/subject/1677): check territorial public-domain status for each edition.
- [Cleveland Public Library John G. White collection](https://cplorg.contentdm.oclc.org/digital/collection/p4014coll20): books, manuscripts and catalog sources. Catalog only unless a digital object's rights allow use.
- [Judit Polgár book trilogy](https://webshop.juditpolgar.com/judit-polgar-trilogy-610): example linked book metadata, not permission to copy text.
- [Library of Congress](https://www.loc.gov/collections/chronicling-america/): period articles, newspapers and original archival photographs. [Wikimedia Commons](https://commons.wikimedia.org/): actual item-level rights and attribution; never assume every image is public domain.
- [New York 1924 research article](https://chesshistory.com/winter/extra/newyork1924.html) and [historical Hotel Alamac reference](https://www.loc.gov/item/2018664206/): verify venue and context; do not imply that a hotel interior photo is the actual playing room without evidence.

---PAGE---

## 4A. Annotated bibliography and provenance
The companion **Chessopedia - Annotated Bibliography and Provenance v1.4.md** is the authoritative starting register: primary tournament literature, historic periodicals, game databases, player biographies, library catalogs, period news and image credits. It distinguishes verified source pages, research leads and pending item-level evidence. Every claim must carry a citation with a precise locator and review/rights status. See the companion source-to-content checklist. Bibliography metadata is accessible offline; source links are tested separately online. No content scope is expanded.

## 4B. Built-in Bibliography & Sources (confirmed December 25)

The bibliography is a first-class, **in-app reference section**, not merely a companion document for the developers. In Stage 0 show a navigable Bibliography entry under the Reference Library and a representative source page. In Stage 1 deliver the working, read-only offline bibliography backed by the same database as the encyclopedia. Include the starter register of 41 reference entries and clearly mark research leads; only reviewed, properly located references may support verified assertions.

- Browse alphabetically by author or title; search author, title, publication, subject and source identifiers; filter by source category, date/edition and evidence or rights status.
- Open a full-page source record with author/editor, title, publication/edition, archive/publisher, identifiers, access date, exact link, notes, rights and citations. Display specific locators on linked citations, including pages, game scores, issues and asset identifiers.
- Cross-reference in both directions: article footnotes, game score sources, book metadata, photographs, and world-history notes open the corresponding internal source record; each source lists the encyclopedia items and individual claims it supports. Clearly separate further-reading leads from cited evidence.
- Show source metadata offline, and only open the external source when the reader requests it. Provide readable print/copy citation text; no account, API, or live network required for the basic bibliography.
- Keep navigation as a dedicated full-page library view, with a clear Sources & Bibliography entry; preserve the approved retro editorial visual system. Use source and claim IDs to avoid duplicate citations. Editing and bulk imports remain Stage 2.

**Stage 1 acceptance:** With network disabled, search for Edward Winter, PGN Mentor and Alekhine, open a source, navigate to a verified linked article or game, and return to its exact source record from the citation. Confirm the reverse links match the stored claims, sources lacking verification are flagged, and no missing citations or broken internal routes appear. The 41 source records are bibliography metadata, not additional full encyclopedia articles or permission to import protected content. All prior Stage 1 entity caps remain unchanged.

## 5. Architecture and data model
### Proposed local-first architecture
Use a portable local database with migrations and versioned content packages; choose the simplest maintainable desktop shell after a short technical spike. A local web UI backed by Go or another mature service and SQLite is a candidate because it can run on both Mac and Windows; a native wrapper can package it later. Work should document tradeoffs (installer size, offline behavior, maintenance, iPad reuse, native permissions) before committing. Avoid requiring Docker or a server account. No online AI or subscription is needed at runtime.

- **Storage:** SQLite plus FTS5 full-text search; normalized structured tables; assets stored in an organized directory with a hashed manifest, original filename, media metadata, license and attribution. Use stable IDs, transactional writes, migrations and local backup/export.
- **Core entities:** Person (aliases, dates, affiliations), Event (date range, place, format), Game (players, event, result, date, opening, PGN, source ID), Place (historic names, coordinates, precision), Book/Edition, Article, Organization, WorldEvent, Source, Asset, UserNote/Bookmark/Collection.
- **Relationship layer:** EntityLink(from_entity, to_entity, relation_type, valid time range, source, uncertainty). Article references should link to real IDs rather than relying on brittle text matches. Use explicit relationships such as participant, author, venue, opponent, related event.
- **Evidence:** Source(url, title, creator, date published, accessed, rights, stable accession); Claim(entity, field, value, precision, source, review status, reviewed date); Asset(source, checksum, caption, rights, required attribution, allowed usage). Support multiple claims, conflicts and resolution notes.
- **Date representation:** store exact date where known; year-only, month-only, interval or approximate values where appropriate. Never silently fill January 1 to force a complete date.
- **Content packages:** versioned JSON/CSV/PGN/assets with import manifest, rights metadata, checksums and validation report. Imports staged and previewed; duplicates detected by ID, aliases and game hash. Preserve originals and user annotations on update.
- **Search:** accent-insensitive alternate search names while displaying the historical spelling (Polgár/Polgar); topic/year/place/type filtering; full-text relevance and clear links to article sections.

### Source intake workflow
Discover → capture URL + evidence → classify rights → extract factual assertions/metadata → review conflicts and identities → validate/incremental import → publish local approved content. Unreviewed research remains draft; a batch preview reports invalid PGNs, unresolved links, duplicates, missing licenses and rejected rows. Log corrections and record it when a source disagrees. Never allow generated prose to become a verified fact automatically.

---PAGE---

## 6. Tools, plugins and cost control
**Required paid plugins: none.** A local reference app using curated factual metadata and permitted assets is achievable without paid APIs. Prioritize available tools and open-source dependencies. Work should verify current platform support and license terms before adopting any dependency.

### Implementation capabilities
- Local coding, shell, test runner and native Mac testing. Use the existing Work environment; no new app purchases assumed.
- [SQLite FTS5](https://www.sqlite.org/fts5.html) for an offline searchable library.
- [chess.js](https://jhlywa.github.io/chess.js/) is a possible chess rules/replay library; validate import handling, game variations, annotations and malformed PGNs before choosing a parser. Do not generate historical moves when records are incomplete.
- Simple offline vector atlas (licensed geography files), plus optional [Leaflet](https://leafletjs.com/) for interactive maps or [Cytoscape.js](https://js.cytoscape.org/) for a later relationship graph. Check all asset/library licenses and avoid live map fees.
- Stockfish optional for later local analysis; not essential for game replay. Check applicable distribution and source-code obligations before bundling an engine.
- Open-source font families with redistribution rights; original icons, authentic rights-cleared imagery, image resize/compression tooling. No custom generated scenes required.

### Optional ChatGPT/Work capabilities to evaluate
- **Web research / browser:** essential capability for evidence gathering, source inspection and verifying rights; not a new subscription by default.
- **GitHub** (if connected): version control, issue tracking, source releases and reproducible builds. A local Git repo is enough initially.
- **Design tools** (Figma or equivalent; optional): high-fidelity design iteration and handoff. Existing mockups are sufficient to start; install or subscribe only if Sara approves. Do not make these a runtime dependency.
- **Image tools** (ImageGen or Adobe-style editor; optional): design studies, permitted restoration/cropping; no need to generate historical portraits or buildings. Never confuse synthetic reconstruction with documentation.
- **Zotero or a reference manager** (optional): citation export/import and research organization; the app must retain its own source metadata. Google Drive/Dropbox or Library may carry handoff files; no live dependency.

### Installed plugin workflow (December 25)
The following plugins were installed or connected as of December 25, 2026. The directory and connection checks are not a guarantee of identical availability inside Work, free quotas, or permission to perform every action. Verify only the capabilities needed for each stage; do not sign up for anything or purchase credits.

| Plugin | Role in Chessopedia | Stage / limits |
|---|---|---|
| **Product Design** | Translate the existing approved mockups into a cohesive, reviewable interactive experience. Compare alternatives, review reading and discovery flow, and critique visual hierarchy. | Stage 0; use the brief, do not open a new generic design direction. |
| **Figma (Figma Design / FigJam)** | Editable native screens, original reusable toolbar controls, typography and palette tokens, clickable navigation, and development annotations. Create the three primary screens and link them together. | Stage 0; use current available capabilities, not a paid upgrade. Do not make Figma a runtime dependency. |
| **Superpowers** | Small implementation plans, failing acceptance tests first, systematic debugging and verified handoffs. | Every development stage; no unnecessary parallel builds or repeated speculative rewrites. |
| **Adobe Acrobat** | OCR permitted historic newspaper scans, extract captions and check PDF page numbers, crop/split reference packets as needed. | Research/Stage 1. Validate OCR against the original scan; store source URLs, page and rights. No upload of private organizational records. |
| **Adobe Express** | Produce original icons, presentation layout references, thumbnails, and simple editable visual materials. | Optional Stage 0/1. Not an authority for historical imagery; properly credit archived photographs. |
| **Explain Video Generator** | Optional short explainer about navigating the encyclopedia; later, a sourced educational explainer with captions and rights-cleared visuals. | After the first working slice. It is not required to read or replay games. No invented archival footage or unverified narration. |
| **OpenAI Developers** | Guidance for a possible optional AI research assistant or source review workflow, with explicit human checks. | Deferred; no API key, paid API calls, external prompts containing private records, or AI requirement at runtime. |
| **Cloudflare** | Potential future public static reference site or versioned permission-cleared content packages. | Connected to Jacksonville Chess. Do not use this SMCC account for an unrelated personal Chessopedia project; no DNS, Workers or deployment changes. |
| **Supabase** | Potential future optional sync, public metadata catalogue, or editorial collaboration, if separately justified. | Connected account has an existing project. Do not repurpose it, change schemas, create databases, or enable auth. SQLite remains the Stage 0–1 local database. |

**No new mandatory paid plugins or services.** External plugins support authoring and research; the final application must run without them, a login, or internet. If a specific tool requests an account, paid plan, credits or cloud workspace access, record the limitation and use local tools instead unless Sara chooses otherwise. No public sharing from Figma or a cloud service without approval.

### Usage strategy
Keep Work sessions small: finish one verifiable vertical slice before moving to the next. Use a local test suite and scripted data checks; reserve high-reasoning models for architecture, source conflicts and hard bugs, lower-cost options for routine data cleanup and code tasks where appropriate. Do not rely on ongoing AI calls, image generation, hosting, commercial maps or automatically purchased services. Installed status and connected accounts are recorded above; no claim about Work-session availability or model quotas is made.

---PAGE---

## 7. Staged build plan and acceptance tests
Each stage has a usable output. Stop at a review checkpoint with a reproducible build, test report, source, and data export. Stage numbers here are recommendations, not completed work.

### Stage 0 — Technical and visual feasibility
1. Read START-HERE.md, the original development brief, Amendment 01 v1.2, this amendment, and inspect all eight mockups. The three Multimedia Home, Multimedia Article, and Multimedia Timeline images are primary; the other five are references, not invitations to mix unrelated styles.
2. Create editable design studies using Product Design and Figma if available. Use the approved rich navy/bronze/parchment palette, tactile retro upper toolbar, original book/crest mark, generous reading typography, original bespoke icons, authentic imagery and varied editorial layouts. Avoid the standard card-grid dashboard, mandatory sidebar, gratuitous gradients, giant rounded cards, tiny text, and imitation branded Encarta/Britannica assets.
3. Build one compact Figma design system: text and color styles, scale and spacing, toolbar buttons (default, focus, selected, disabled), citation/source block, portrait and caption, article navigation, timeline marker and controls. Use real editable typography, not text baked into a screenshot. Check at actual MacBook window sizes and larger type settings. If Figma cannot create native files without new access, use a local HTML/CSS mockup with the same quality bar.
4. Wire the three primary frames and a fourth small game-view sample as a review-only interaction: Home → article → playable game mockup → Back; article → timeline → historical event → article. In Figma this is a design interaction, not evidence that PGN replay works. In Stage 0 local feasibility build, implement navigable shell only; real local PGN replay is a Stage 1 gate.
5. Compare the prototype side-by-side with the actual approved reference images. Provide screenshots at normal and increased text size, a short design critique, and specific deviations with proposed reasons. Do not declare design done just because the interface compiles. Sara's preferred reading experience takes precedence over visual gimmicks.
6. Use Superpowers or equivalent local development workflow for a limited technical spike: choose a portable Mac-first desktop shell; demonstrate local SQLite FTS5, path-safe storage, asset manifest and rollback. Document dependency licenses and offline behavior. No production service integration.
7. Stop for Sara’s review of the visual result before bulk development. Keep the editable sources and local prototype together. Avoid generating new scenes, videos or thousands of assets to fill the demo.


### Stage 1 — First complete encyclopedia slice
Stage 1 delivers a **local, offline, read-only encyclopedia vertical slice** on Sara's MacBook using the approved retro multimedia visual language (Appendices A–C). The seed dataset is intentionally capped so every claim, date, PGN file, and image license can be verified manually before expanding in Stages 2–4.

#### 1. Capped seed dataset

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

#### 2. In scope for Stage 1

- **Read-only article renderer:** Dominant serif heading, readable body typography, Article Contents box, inline cross-links resolved by stable entity IDs, collapsible *Meanwhile, in the World…* context box, and visible Sources & Credits block.
- **Top horizontal toolbar & navigation:** Home, Back/Forward history, A–Z Index, Games, and Library (including the searchable Bibliography) with persistent search field and keyboard access (no mandatory sidebar). Atlas and Time Machine tabs may show a minimal read-only seed list or a clean "Stage 3" placeholder.
- **Offline search (SQLite + FTS5):** Accent-insensitive matching (`Polgar` matches `Polgár`; `Reti` matches `Réti`) while displaying the proper historical diacritics.
- **Interactive PGN replay:** Board with notation, first/previous/next/last controls, board flip, and raw PGN view/copy. Do not invent commentary or fill missing moves.
- **Honest date schema:** Store dates with explicit precision (`start_iso`, `end_iso`, `precision`, `display_label` or equivalent EDTF format). Never silently insert `January 1` for partial dates.
- **Visible completeness flags:** Render an explicit **Unverified / Incomplete** label on stub entries or missing sections rather than hiding gaps or inventing prose.

#### 3. Explicitly deferred (out of scope for Stage 1)

- User-facing batch PGN import, staging preview, deduplication UI, and editorial review workflow (**Stage 2**).
- Bookmarks, user notes, collections, and backup/restore (**Stage 2 / Stage 4**).
- Dual-track Time Machine pan/zoom canvas, offline vector Atlas map, and Living Newspaper broadsheet view (**Stage 3**).
- Relationship graph view, Stockfish evaluation, Windows packaging, and iPad adaptation (**Stage 4**).

#### 4. Stage 1 acceptance checks (pass / fail)

1. **Offline operation (network disabled):** With Wi-Fi turned off, the app launches locally, renders Home, searches, opens all seed articles, displays local assets, and replays all 6 PGN games without errors or network prompts.
2. **Accent-insensitive search:** Searching `Polgar`, `Polgár`, `Reti`, and `Capablanca` returns the expected entries while displaying accented historical spellings.
3. **Cross-linked navigation:** From *New York 1924*, open a participant article, jump to a linked PGN game, and return using Back without losing context.
4. **Honest dates & relationship labels:** Every *Meanwhile, in the World…* entry explicitly labels its relationship basis (`same year`, `during the event`, or `same place`), and partial dates never default to `January 1`.
5. **External-source link verification (network enabled):** In a separate online pass, click every source URL in articles, *Meanwhile, in the World…* notes, and public-domain Reference Library records; confirm each opens the exact cited source page (no dead links, generic homepages, or mismatched references).
6. **Rights & PGN fidelity:** Every displayed photograph shows creator, archive, and license metadata on screen; every game's raw PGN matches its source file move-for-move with zero parser errors or invented annotations.

#### Additional plugin-supported checks
Use the precise dataset and acceptance checks from Amendment 01 v1.2. Web research and browser inspection are the evidence workflow: Bill Wall, Chess History Guy, Batgirl, Edward Winter, FIDE, PGN Mentor, Wikidata/Wikipedia citation leads, original archives, Library of Congress, Wikimedia Commons, and licensed/public-domain editions. Check terms and per-item rights before importing or including content. Do not scrape entire collections or reproduce protected books/articles.

Acrobat can assist with permitted scans; preserve the image and exact source/page, transcribe cautiously, and verify important facts manually. Express may prepare local media derivatives with original credit and license intact. Do not synthesize a person's photograph or mislabel a reconstruction. Treat all plugin outputs as research leads or drafts until a source supports them.

**Acceptance checks added by this amendment:**
- Every image, article claim, game and world event has traceable provenance and a rights status; no invented historical material. Underlying references remain usable offline through stored metadata; actual source URLs are checked online separately.
- The application opens, navigates, searches, reads and replays all six verified games with network disabled and without an account or API key. Preview and final local build have no unapproved external runtime dependency.
- The three primary screens share a visual system but retain distinct editorial compositions. Readability at larger text sizes is checked, not merely promised.
- The Work checkpoint includes editable Figma/design sources (if available), local source, fresh screenshots, a test summary with exact pass/fail/not tested results, and a reproducible run instruction. Never present Figma's visual replay as functioning chess code.


### Stage 2 — Data ingestion and editorial tools
Import user-selected PGN and metadata in a staging area, validate and deduplicate; report malformed lines and ambiguous identities without silently overwriting. Add rights ledger, per-claim source links, reviewer workflow, content versioning and backup/restore. Challenge: re-import identical PGN without duplicates; keep game moves intact and preserve bookmarks and notes after an update.

### Stage 3 — Exploration views
Add dual-track Time Machine with world-history toggles, Atlas with historic location filtering, and Living Newspaper / reference catalog. Challenge: select 1924, filter to sports vs political context, open verified source; select event from map and land on the same article; no implied direct relationship merely from temporal overlap.

### Stage 4 — Expand content and package
Scale using batch imports measured on realistic collections; support filters, offline asset packs, accessibility improvements, incremental source correction and native builds. Add optional user collections, relationship graph, and later offline mobile adaptation. Test local data integrity, orphaned links, corrupt packages and restoration. Do not label a platform supported until a native run is verified.

### Future plugin decisions (not part of Stage 0 or 1)
- Optional Figma-to-code handoff only after visual approval. Inspect actual design context and implement semantic, maintainable UI components rather than rasterizing the frames.
- Consider diagramming the EntityLink, Source and Claim relationships in FigJam without replacing the local data model.
- Consider a small introductory Explain video only after the local vertical slice works. Keep playback optional and avoid embedding network-hosted content as a requirement.
- Optional AI-assisted research, cloud sync and a public catalogue are independent future decisions. No changes to existing SMCC Cloudflare or Supabase resources, no new cloud billing, no automated source publication.

### Release criteria
- App opens, searches, reads articles and replays included games without network after installation.
- Sources, rights and photo credit are present for every distributed asset; unverified records are visibly flagged or excluded. No unauthorized copyrighted material.
- Data imports are recoverable; notes and reading history survive new builds; backup+restore is tested with a fictional or approved sample.
- No paid dependencies, credentials, live SMCC or Chess Nuts data, or features requiring the user to buy model usage to read the encyclopedia.

---PAGE---

## 8. Suggested first message to Work
> Please read the existing Chessopedia starter kit, its original 17-page brief and all eight mockups, Amendment 01 v1.2 (the precise Stage 1 scope), Amendment 02 v1.3, and the annotated bibliography/provenance register (Amendment 03 v1.4). I have added Figma, Product Design, Superpowers, Adobe Acrobat, Adobe Express, Explain Video Generator and OpenAI Developers. Use the right tool for each step, not every available plugin.
>
> My first priority is excellent visual design and usable reference content. Keep the 1990s multimedia encyclopedia feel I approved. Start with a small editable, clickable design and locally runnable visual shell of the three primary screens, then show me the side-by-side screenshots and a proposed local-first stack. Use actual source-cited photographs, readable text and original design assets. No standard dashboard look, expensive generation, accounts, hosted database, paid API, new deployment or large data import.
>
> Once I approve the design, proceed to the capped Stage 1 from Amendment 01, with six full person articles, one event, six verified replayable games and the specified supporting content. Work through reversible technical issues using test-first development and concise evidence. Stop at each meaningful checkpoint, not after every minor decision. Preserve source, assets, tests and rights evidence between builds. If a plugin or model isn't available or asks for payment, tell me clearly rather than substituting a paid service.


### What to consider before broader implementation
- Which installable desktop shell and future iPad strategy best suit Sara's devices and usage? This is open pending Stage 0.
- How much content can legally be included by default versus supplied via user imports? Confirm rights on each source and image before packaging.
- Which third-party data licenses allow redistribution for an eventual public app vs a private collection? Document both paths; do not assume a source is redistributable.
- What data review workflow and release cadence is practical? Design them so updates never erase user-created material.

### Appendix guide
A–C: primary approved design (retro multimedia home, reading, timeline). D–E: earlier approved editorial direction; retain readability and photo treatment. F–H: exploratory references for chronology, newspaper and atlas. Use the common toolbar and visual identity when adapting these screens, and do not revert to the earlier generic card-based concepts. Mockups are static, not shipped functionality.

---PAGE---

## Appendix A · Multimedia home (primary)
![Approved multimedia home](mockups/01-Chessopedia-Multimedia-Home.png)
Use the boldly framed authentic archival feature, clear section directory and tactile toolbar. Lead with discovery, not administration.

---PAGE---

## Appendix B · Illustrated encyclopedia (primary)
![Approved multimedia article](mockups/02-Chessopedia-Multimedia-Article.png)
Preserve editorial proportions, readable text, actual images, contents, related subjects and references. Add the small period-context feature without cutting into reading space.

---PAGE---

## Appendix C · Time Machine (primary)
![Approved multimedia chronology](mockups/03-Chessopedia-Multimedia-Timeline.png)
A distinct dark exploration mode with the common toolbar. Add a separate togglable world-events track and display precision and source evidence.

---PAGE---

## Appendix D · Editorial event reference
![Editorial event view](mockups/Chessopedia-Event-Entry.png)
Earlier approved reference for the visual hierarchy of an event entry. A real image, chronology, standings, source and games should be linked within one record.

---PAGE---

## Appendix E · Editorial person reference
![Editorial person view](mockups/Chessopedia-Player-Entry.png)
Earlier approved reference for biography, portrait, reference links, career and games. Use the primary retro navigation in the final design.

---PAGE---

## Appendix F · Original Time Machine concept
![Earlier dark timeline](mockups/01-Time-Machine.png)
The earlier dark, wide chronological interface remains a useful conceptual reference for a distinct exploration view.

---PAGE---

## Appendix G · Living Newspaper concept
![Living Newspaper](mockups/02-Living-Newspaper.png)
Use authentic newspaper records wherever possible. Layout can evoke print typography; original quotations, scans and art require source rights.

---PAGE---

## Appendix H · Chess Atlas concept
![Chess Atlas](mockups/03-Chess-Atlas.png)
Geographical exploration should link to the same article and event IDs. Avoid implying approximate historical boundaries are exact.

### Photograph provenance in the mockups
- [Savielly Tartakower and Edward Lasker](https://commons.wikimedia.org/wiki/File:Savielly_Tartakower_and_Edward_Lasker.jpg): Unknown photographer; Bain News Service (publisher) / Library of Congress, digital ID ggbain.36710; listed as public domain in the United States. Exact photograph date not established.
- [Judit Polgár, 2013](https://commons.wikimedia.org/wiki/File:Judit_Polg%C3%A1r_2013.jpg): Przemysław Jahr / Wikimedia Commons, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Embedded resized in mockups; original credit and license retained.
- Other exploratory views contain illustrative UI graphics and example text; they are design references, not historical source records. Do not treat illustrative numbers or labels as verified content.


---PAGE---

# Chessopedia | Annotated bibliography & provenance register
**Amendment 03 · v1.4 · December 25, 2026**

A research companion to the Work development brief. This lists sources for the initial encyclopedia slice and places to expand the collection later. It is not a claim that every game, photograph, or historical assertion has been verified already. The sources below were checked through their published pages/search records on December 25 unless marked as an unverified lead. The exact editions, pages, game scores, and asset permissions must be verified during content preparation.

## 1. Historical chess literature and archival evidence

| ID | Bibliographic reference | Purpose and limitations |
|---|---|---|
| CH-01 | Alekhine, Alexander (annotations); Hermann Helms (ed.). *The Book of the New York International Chess Tournament 1924: Containing the Authorized Account of the 110 Games Played March–April, 1924.* 1925. [Edition record and DOI](https://www.degruyterbrill.com/document/doi/10.1515/9783112601549/html). | Contemporary tournament account: dates, pairings, standings, games, participants and opening discussion. Locate the original 1925 edition, cite printed page and scan image number. US public-domain original; avoid modern introductions, typesetting and added annotations. |
| CH-02 | Helms, Hermann (ed.). *American Chess Bulletin*, January–March 1924, especially January pp. 1–2, February pp. 25, 27–28, March p. 49. | Contemporary documentation of the preparations and pairing rules identified by Winter [CH-03]; locate the original issues via ChessSTOR before directly citing them. Original pages not yet inspected. |
| CH-03 | Winter, Edward. “[New York, 1924](https://chesshistory.com/winter/extra/newyork1924.html).” *Chess Notes*. | Detailed historical research; identifies CH-02 and specific newspaper articles. Cite numbered Chess Notes entry plus the original item if inspected. Link and paraphrase; modern article not presumed redistributable. |
| CH-04 | Winter, Edward. [*Chess Notes* archives](https://www.chesshistory.com/winter/archives.html). | Historical corrections, rare documents, source leads and disputed claims. Use precise article, item number and book/page, not the archive landing page as support for every claim. |
| CH-05 | ChessSTOR. [*American Chess Archive*](https://chessstor.org/); [advanced search](https://chessstor.org/advanced). | Search historic chess periodicals, tournament files, photographs, biographical material and original pages. Record collection, issue, page and accession. Access is not a blanket reuse license. |
| CH-06 | Wall, Bill. [*Bill Wall Chess Archive*](https://sites.google.com/view/billwallchessarchive/). | Substantial index of players, events, openings, chess stories and books. Use as discovery and corroboration; follow references into original records and cite the specific article. |
| CH-07 | batgirl (published pen name). [Chess.com article index](https://www.chess.com/article/member/batgirl); [“Biographies”](https://www.chess.com/blog/batgirl/biographies). | Chess culture, lesser-known players, women's chess, clubs and historical anecdotes. Cite the individual article and any original publication it identifies; do not copy whole blog articles. |
| CH-08 | Cleveland Public Library, John G. White chess and checkers collection. [Digital collection lead](https://cplorg.contentdm.oclc.org/digital/collection/p4014coll20). | Rare chess books, catalog records and manuscripts. Collection link retained from the earlier brief, not independently confirmed in this pass; use only individual verified catalog records and rights. |
| CH-09 | The History Guy. “[A Brief History of the Game of Chess](https://www.youtube.com/watch?v=w2aCK1yT8Ms).” September 4, 2020. | Possible match for Sara's “chess history guy” reference; not confirmed to be the intended historian. Background lead only, not a definitive fact source. Record actual timestamp and cross-check any claim. |

## 2. Players, titles, results, games and openings

| ID | Bibliographic reference | Purpose and limitations |
|---|---|---|
| PL-01 | FIDE Commission for Women's Chess. “[Judit Polgar](https://wom.fide.com/judit-polgar/).” | Official federation biography; title milestones, career highlights. Cross-check exact event dates and title distinctions. |
| PL-02 | Judit Polgár Chess Foundation. “[Judit Polgar](https://www.thejpcf.com/judit-polgar/).” | First-party biographical source, education work and career milestones; distinguish self-reported from independent evidence. |
| PL-03 | Polgár, Judit. [Official website](https://juditpolgar.com/). | First-party profile and publications. Use individual underlying pages as article footnotes. |
| PL-04 | FIDE Commission for Women's Chess. “[Susan Polgar](https://wom.fide.com/susan-polgar/).” | Title, tournament and coaching history; cross-check with contemporary records. |
| PL-05 | FIDE Open Chess Museum. “[Susan Polgar](https://museum.fide.com/champions/susan-polgar).” | Championship chronology and historical context. Cite the relevant section. |
| PL-06 | Polgár, Sofia. “[About](https://sofiapolgar.com/about/).” | First-person career chronology, Olympiads, artistic work; corroborate competitive milestones. |
| PL-07 | FIDE. [Open Chess Museum: Champions](https://museum.fide.com/champions). | Federation biographies for Emanuel Lasker, José Raúl Capablanca, Alexander Alekhine, Kasparov and other champions. Follow each player's individual entry. |
| PL-08 | FIDE Open Chess Museum. “[Emanuel Lasker](https://museum.fide.com/champions/emanuel-lasker).” | World championship dates and major milestones; distinguish Emanuel from Edward Lasker. |
| PL-09 | FIDE Open Chess Museum. “[Jose Raul Capablanca](https://museum.fide.com/champions/jose-raul-capablanca).” | Championship chronology and career; cross-check numerical records. |
| GM-01 | PGN Mentor. “[Download PGN Files](https://www.pgnmentor.com/files.html).” | Identified player and event collections, including the Polgár sisters and New York 1924. Record which file, game header, date, event and exact game checksum; compare raw move score to CH-01 or another independent record. Check redistribution and annotation terms before bundling. A download link is not a license. |
| GM-02 | Chessage. [*New York 1924* tournament book](https://www.chessage.com/books/new-york-1924). | Modern transcription of the original tournament book, helpful for checking scores/printed page locations. Verify against CH-01; do not copy modern editorial additions or graphical assets. |
| GM-03 | Wiki contributors. “[Judit Polgár](https://en.wikipedia.org/wiki/Judit_Polg%C3%A1r).” *Wikipedia*. | Sara's original example; useful for discovery, name variants and bibliography. Cite original references rather than relying solely on the evolving article. |
| GM-04 | Wikidata contributors. [Help: Data access](https://www.wikidata.org/wiki/Help:Data_access). | Structured IDs and discovery; verify individual statements against their references. Store entity IDs and revision/access dates; retain applicable attribution and copyright notices for other Wikimedia content. |

## 3. Books and editions

These are the four proposed Stage 1 catalog records. Catalog entries describe books; they do not imply the app owns the book or can offer its full text.

| ID | Bibliographic reference | Rights and use |
|---|---|---|
| BK-01 | Polgár, Judit. *Judit Polgar Teaches Chess* trilogy. Quality Chess. [Publisher/author shop collection record](https://webshop.juditpolgar.com/judit-polgar-trilogy-610). Volumes: *How I Beat Fischer's Record*, *From GM to Top Ten*, *A Game of Queens*. | One series record, with three volume titles and edition-specific metadata to confirm. Link and original summaries only; no book text, diagrams, covers or annotations without permission. |
| BK-02 | Alekhine and Helms, *The Book of the New York International Chess Tournament 1924* (1925), CH-01. | One metadata-only record; retain the original edition's bibliographic details and a verified scan link when found. |
| BK-03 | Capablanca, José Raúl. *Chess Fundamentals* (originally 1921). Project Gutenberg, [ebook 33870](https://www.gutenberg.org/ebooks/33870), released 2010. | Catalog page marks public domain in the US; edition text includes a later copyright notice. Metadata/link only in Stage 1; inspect the exact edition and terms before future reproduction. |
| BK-04 | Lasker, Edward. *Chess Strategy*. Translated by J. du Mont. Project Gutenberg, [ebook 5614](https://www.gutenberg.org/ebooks/5614), released 2004. | Catalog page marks public domain in the US. Stage 1 metadata and external link only; obtain original edition year and page references from the edition itself. Edward, not Emanuel. |
| BK-05 | Project Gutenberg. [Books about Chess](https://www.gutenberg.org/ebooks/subject/1677). | Expansion catalog, not an additional seeded book. Check each individual edition and territory. |

## 4. Places, period news and the wider world

| ID | Bibliographic reference | Purpose and limitations |
|---|---|---|
| WH-01 | Library of Congress. [*Chronicling America: Historic American Newspapers*, about the collection](https://www.loc.gov/collections/chronicling-america/about-this-collection/). | Actual historic headlines, chess columns, society news, advertisements and local prices. Select date-specific issue/page; preserve masthead, publication city, printed page, permanent URL and rights. |
| WH-02 | Calvin Coolidge Presidential Foundation. “[A Biographical Sketch of Calvin Coolidge](https://coolidgefoundation.org/presidency/a-biographical-sketch-of-calvin-coolidge/).” | Source for US leadership in 1924. |
| WH-03 | UK Government, History of Government. “[What's the context? 22 January 1924: Britain's first Labour government takes office](https://history.blog.gov.uk/2014/01/22/whats-the-context-britains-first-labour-government-takes-office-22-january-1924/).” January 22, 2014. | 1924 political context; distinguish office-taking date from tournament dates. |
| WH-04 | International Olympic Committee. [“100 years of the Olympic Winter Games: celebrating mountain magic while looking to the future”](https://newsroom.olympics.com/r/1298). | Chamonix, Jan. 25–Feb. 5, 1924; sports context before New York 1924, not concurrent with it. |
| WH-05 | Library of Congress. [Blueprints for the Alamac Hotel, 71st St. and Broadway, New York, NY](https://www.loc.gov/item/2018664206/). 1923. | Venue/address evidence. Design drawings do not establish where games were played. Check item restrictions before reproduction. |
| WH-06 | Library of Congress. [Designs for Alamac Hotel Congo Room](https://www.loc.gov/item/2018662846/). 1923. | Period design context. Do not caption this as the tournament room; image rights must be reviewed separately. |
| WH-07 | CERN. “[A short history of the Web](https://home.cern/science/computing/the-birth-of-the-web/short-history-web/).” | 1991 science/technology context: public announcement of WWW software in August; first US web server in December. Distinguish invention in 1989/1990, public announcement, and subsequent open release. |
| WH-08 | U.S. Department of State, Office of the Historian. “[The Collapse of the Soviet Union](https://history.state.gov/milestones/1989-1992/collapse-soviet-union).” | 1991 world/political context. This historical essay is part of a retired series; cite as an archived institutional account, cross-check dates with diplomatic documents. |
| WH-09 | European Central Bank. “[Initial changeover (2002)](https://www.ecb.europa.eu/euro/changeover/2002/html/index.en.html).” | Jan. 1, 2002 introduction of euro cash in twelve countries. Do not imply Hungary used the euro then. |
| WH-10 | Academy of Motion Picture Arts and Sciences. “[The 74th Academy Awards](https://www.oscars.org/oscars/ceremonies/2002).” | March 2002 culture/people in the news; source for ceremony, awards, participants. Text factual summary only; no unlicensed film stills/music. |
| WH-11 | UK National Archives. “[Margaret Bondfield](https://www.nationalarchives.gov.uk/explore-the-collection/stories/margaret-bondfield/).” | Useful 1924 political/social-history lead; verify exact dates and records before making a context entry. |

## 5. Photographs and other visual sources

| ID | Bibliographic reference | Asset rights and provenance |
|---|---|---|
| IM-01 | Unknown photographer, published by Bain News Service. *Savielly Tartakower and Edward Lasker* (exact date unconfirmed; Commons describes New York 1924). Library of Congress, digital ID **ggbain.36710**, [original catalog link from Commons](https://hdl.loc.gov/loc.pnp/ggbain.36710), [Commons file record](https://commons.wikimedia.org/wiki/File:Savielly_Tartakower_and_Edward_Lasker.jpg). | Commons identifies public domain in US. Credit photographer as unknown, Bain News Service as publisher, and LOC as holding institution. Before publication, verify original catalog date/identification; preserve uncertainty and note any crop or resize. |
| IM-02 | Jahr, Przemysław. *Judit Polgár 2013.jpg*. November 8, 2013. European Chess Team Championship, Warsaw. [Commons file record](https://commons.wikimedia.org/wiki/File:Judit_Polg%C3%A1r_2013.jpg). | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) available; retain creator, link, license, and indicate resizing/cropping. Share-alike applies to adaptations of the licensed image. Do not present this as a portrait taken in 1991 or 2002. |
| IM-03 | Wikimedia Commons. [Licensing guidance](https://commons.wikimedia.org/wiki/Commons:Licensing). | Additional images only after exact file record, author, date, source and license are confirmed. Commons is a repository, not blanket permission for all works. |

These are candidate assets, not an instruction to collect or replicate every image. Select only 3–5 rights-verified images for Stage 1. Keep historical mockup images distinct from illustrative design visuals.

## 6. What to capture for every citation

The bibliography is a starting-point register; citations must be **at claim or asset level**, not just an end-of-article list of sites. Use a stable source ID, with a separate citation record for each referenced page or item. Recommended fields:

- Source ID, source type (primary/contemporary, authoritative institutional, first-person, scholarly secondary, discovery lead), creator/editor, title, publisher/archive, publication date/edition, original language.
- Exact URL, DOI/ISBN/accession where relevant, accessed date, archive permalink or revision where available.
- Locator: printed page and scan page, issue/volume, paragraph/section, game header/round, timestamp, or photograph identifier.
- Claim/entity ID and field/value supported; exact date precision; supporting excerpt or original factual note when lawful, and evidence review status.
- Rights/license code, rights territory, rights source URL, required credit, approved uses, and restriction/unknown reason. Keep access and redistribution independent.
- For PGNs and file assets: original filename/type/hash, extraction/transcription/translation details, modifications, and version. Preserve the source score verbatim; normalized derivatives are separate.
- For contradictory evidence: record both citations, independence (for example a blog repeating a book is not a second independent source), explanation, confidence and reviewer/date. Keep unresolved dates or claims visibly uncertain.

Recommended display: small numbered footnotes in the article, clickable in-app to the specific bibliography entry with source type, locator, date and credit. At bottom: **Sources & further reading** and **Image credits**. In a game, show the score source separately from modern annotations. In the library, offer linked metadata and a clear availability label. Allow bibliography text to be viewed offline; open external URLs only on request and test them in a separate online pass. Export citations in plain text and retain stable IDs so later Zotero/BibTeX/CSL JSON support is possible; do not require Zotero or an account for Stage 1.

### Example citation and evidence chain

**Example only; not a finished game verification.** For the New York 1924 pairings, the bibliographic entry is the *American Chess Bulletin*, February 1924, pp. 27–28 (CH-02). Winter CH-03, Chess Notes item 6608, identifies and quotes this original. Until the original page has been independently inspected, mark the citation “via Winter; primary page pending,” not “primary inspected.” Store the direct archive item/page when found. For the Réti–Capablanca game, record the original tournament book page, the individual raw PGN and its hash, both source IDs, and the comparison result. Neither a collection landing page nor a generated description is sufficient by itself.

## 7. Stage 1 source-to-content checklist

- Six people: PL-01–09, CH-01/03, exact PGN records, further contemporary sources as required; no unnamed or unsourced facts.
- New York 1924: CH-01–03 and WH-05; exact edition/pages for format, venue and standings; confirm final scores and dates. 
- Budapest: find and verify a city/municipal or official geographical source for the place record; do not invent period borders or coordinates. Hotel Alamac: WH-05 and tournament book.
- Réti Opening: CH-01 opening discussion and primary game records; verify the specific classification in a reputable opening reference. Avoid implying the 1924 game alone establishes origin.
- Six games: GM-01 and independent evidence; four New York 1924 including Réti–Capablanca, Judit–Kasparov (2002 rapid) and one classical Judit game. Confirm exact game/event, PGN/legal replay, game score and reuse conditions. No score has been imported or verified in this bibliography preparation.
- Four books: BK-01–04; verify edition metadata and links.
- Eight to ten world notes: WH-01–11, with dated evidence suitable for 1924, 1991, 2002; find a specific historic newspaper page for any headline. Avoid equating same year with direct connection.
- Three to five images: IM-01–03 and independently verified candidate files, including rights evidence; never assume a website's photographs inherit its text license.

**Acceptance requirement:** No published seed claim, game, book, image or world note lacks a resolvable citation, source locator appropriate to its medium, and recorded review/rights status. An unverified lead cannot silently become a verified entry. A rights-unclear asset remains link-only or excluded. Report missing evidence explicitly, not by inventing content. These additions refine documentation and acceptance only; Stage 0/1 caps and deferred features remain unchanged.
