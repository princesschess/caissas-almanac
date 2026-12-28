# Chessopedia — Amendment 02: Plugin workflow and visual quality gate

**Status:** Draft addendum to the Work development brief (v1.0, December 24, 2026)  
**Date:** December 25, 2026  
**Amendment version:** v1.3 (proposed)

## Scope and precedence

This addendum updates **Section 6, Tools, plugins and cost control**, and the **Stage 0** implementation workflow and first message to Work. It supplements, rather than replaces, the original eight mockups, source list, visual system and data architecture. **Amendment 01 v1.2 still controls Stage 1**, including its exact six full person articles, one event, six playable games, four book records, 8–10 world-history notes, three to five rights-cleared photographs, and separate offline and online tests. Do not expand the initial dataset.

Chessopedia is an encyclopedia first: a local-first, offline, well-sourced multimedia reference library in the spirit of Encarta and Britannica CD-ROM, not an administrative dashboard or a mystery game.

## 1. Which plugins to use and when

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

## 2. Stage 0 — visual production workflow

1. Read START-HERE.md, the original development brief, Amendment 01 v1.2, this amendment, and inspect all eight mockups. The three Multimedia Home, Multimedia Article, and Multimedia Timeline images are primary; the other five are references, not invitations to mix unrelated styles.
2. Create editable design studies using Product Design and Figma if available. Use the approved rich navy/bronze/parchment palette, tactile retro upper toolbar, original book/crest mark, generous reading typography, original bespoke icons, authentic imagery and varied editorial layouts. Avoid the standard card-grid dashboard, mandatory sidebar, gratuitous gradients, giant rounded cards, tiny text, and imitation branded Encarta/Britannica assets.
3. Build one compact Figma design system: text and color styles, scale and spacing, toolbar buttons (default, focus, selected, disabled), citation/source block, portrait and caption, article navigation, timeline marker and controls. Use real editable typography, not text baked into a screenshot. Check at actual MacBook window sizes and larger type settings. If Figma cannot create native files without new access, use a local HTML/CSS mockup with the same quality bar.
4. Wire the three primary frames and a fourth small game-view sample as a review-only interaction: Home → article → playable game mockup → Back; article → timeline → historical event → article. In Figma this is a design interaction, not evidence that PGN replay works. In Stage 0 local feasibility build, implement navigable shell only; real local PGN replay is a Stage 1 gate.
5. Compare the prototype side-by-side with the actual approved reference images. Provide screenshots at normal and increased text size, a short design critique, and specific deviations with proposed reasons. Do not declare design done just because the interface compiles. Sara's preferred reading experience takes precedence over visual gimmicks.
6. Use Superpowers or equivalent local development workflow for a limited technical spike: choose a portable Mac-first desktop shell; demonstrate local SQLite FTS5, path-safe storage, asset manifest and rollback. Document dependency licenses and offline behavior. No production service integration.
7. Stop for Sara’s review of the visual result before bulk development. Keep the editable sources and local prototype together. Avoid generating new scenes, videos or thousands of assets to fill the demo.

## 3. Stage 1 — a small, real reference library

Use the precise dataset and acceptance checks from Amendment 01 v1.2. Web research and browser inspection are the evidence workflow: Bill Wall, Chess History Guy, Batgirl, Edward Winter, FIDE, PGN Mentor, Wikidata/Wikipedia citation leads, original archives, Library of Congress, Wikimedia Commons, and licensed/public-domain editions. Check terms and per-item rights before importing or including content. Do not scrape entire collections or reproduce protected books/articles.

Acrobat can assist with permitted scans; preserve the image and exact source/page, transcribe cautiously, and verify important facts manually. Express may prepare local media derivatives with original credit and license intact. Do not synthesize a person's photograph or mislabel a reconstruction. Treat all plugin outputs as research leads or drafts until a source supports them.

**Acceptance checks added by this amendment:**
- Every image, article claim, game and world event has traceable provenance and a rights status; no invented historical material. Underlying references remain usable offline through stored metadata; actual source URLs are checked online separately.
- The application opens, navigates, searches, reads and replays all six verified games with network disabled and without an account or API key. Preview and final local build have no unapproved external runtime dependency.
- The three primary screens share a visual system but retain distinct editorial compositions. Readability at larger text sizes is checked, not merely promised.
- The Work checkpoint includes editable Figma/design sources (if available), local source, fresh screenshots, a test summary with exact pass/fail/not tested results, and a reproducible run instruction. Never present Figma's visual replay as functioning chess code.

## 4. Later-stage decisions, not current deliverables

- Optional Figma-to-code handoff only after visual approval. Inspect actual design context and implement semantic, maintainable UI components rather than rasterizing the frames.
- Consider diagramming the EntityLink, Source and Claim relationships in FigJam without replacing the local data model.
- Consider a small introductory Explain video only after the local vertical slice works. Keep playback optional and avoid embedding network-hosted content as a requirement.
- Optional AI-assisted research, cloud sync and a public catalogue are independent future decisions. No changes to existing SMCC Cloudflare or Supabase resources, no new cloud billing, no automated source publication.

## 5. Copy into Work when Chessopedia is next

Please read the existing Chessopedia starter kit, its original 17-page brief and all eight mockups, Amendment 01 v1.2 (the precise Stage 1 scope), and this Amendment 02 v1.3. I have added Figma, Product Design, Superpowers, Adobe Acrobat, Adobe Express, Explain Video Generator and OpenAI Developers. Use the right tool for each step, not every available plugin.

My first priority is excellent visual design and usable reference content. Keep the 1990s multimedia encyclopedia feel I approved. Start with a small editable, clickable design and locally runnable visual shell of the three primary screens, then show me the side-by-side screenshots and a proposed local-first stack. Use actual source-cited photographs, readable text and original design assets. No standard dashboard look, expensive generation, accounts, hosted database, paid API, new deployment or large data import.

Once I approve the design, proceed to the capped Stage 1 from Amendment 01, with six full person articles, one event, six verified replayable games and the specified supporting content. Work through reversible technical issues using test-first development and concise evidence. Stop at each meaningful checkpoint, not after every minor decision. Preserve source, assets, tests and rights evidence between builds. If a plugin or model isn't available or asks for payment, tell me clearly rather than substituting a paid service.

**Draft only.** No Work session, design generation, hosting, API setup or implementation has been started by this amendment.
