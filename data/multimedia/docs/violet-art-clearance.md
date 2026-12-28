# Chessopedia Stage 1: Clearance Audit of Violet's Chess Art Candidates

**Prepared by:** Public Domain & Archival Rights specialist
**Date:** December 25, 2026 (America/New_York, UTC-5)
**Scope:** The 16 art candidates in `violet-multimedia-curation.md` (ART-01 to ART-16), plus `ggbain.36710` (`img-ny1924-tartakower-edward-lasker` in `images/manifest.json`).
**Policy baseline:** `public-domain-rights-guide.md` §3, §6, §7.
**Status:** Research audit only. Nothing was bundled, published, or deployed, and no source file other than this one was changed.

> **How this was verified.** Every Met record was pulled live today from the Met Collection API. The Met website itself returned HTTP 429 (Vercel Security Checkpoint) to every direct request today, so the Open Access badge on each object page was checked on Internet Archive captures of those pages dated 2024–2026 (listed in Check 1). The Rijksmuseum object pages and linked data (`id.rijksmuseum.nl`) were fetched live today. The LoC item JSON records were fetched live today, though LoC returned intermittent 520/522/525 errors and timeouts. The LoC collection rights statements come from the live LoC rights guide data file (`https://guides.loc.gov/ld.php?content_id=76336558`), because the old `/rr/print/res/076_nyw.html` URL now redirects to `https://guides.loc.gov/p-and-p-rights-and-restrictions/rights`, which loads its statements from that file.

**Count correction:** Violet's §1.1 and Izzy's brief both say "11 Met" candidates. The main set of 16 actually contains **10 Met objects**, plus 3 Rijksmuseum, 2 LoC, and 1 Rijksmuseum loan (ART-04 is one of the 3 Rijksmuseum items). All 10 Met objects were checked. Violet's 4 Met reserves (449000, 452204, 260988, 285657) were not audited here.

---

## 1. Executive Summary & Top Recommended Art Plates for the Next UI Pass

**Verdicts for ART-01 to ART-16:** 15 `SAFE_TO_BUNDLE_OFFLINE`, 0 `SAFE_WITH_ATTRIBUTION`, 1 `NEEDS_REVIEW` (ART-04), 0 `DO_NOT_BUNDLE`. `ggbain.36710` is also `SAFE_TO_BUNDLE_OFFLINE`.

All 10 Met objects are `isPublicDomain: true` in the live API, with an empty `rightsAndReproduction` field and a primary image that downloads (HTTP 200). Their archived object pages show the Public Domain / Open Access marking. The 3 non-loan Rijksmuseum objects are marked "Publiek domein" (Public Domain Mark) with CC0 on the metadata, and their images are downloadable. Both LoC photographs have rights statements that support public-domain use for local offline bundling. The one exception is **ART-04 (Humbert, SK-C-1862)**. It is marked public domain, but it is **on loan from a private collection** and the Rijksmuseum page sets its image to **not downloadable**. Hold it until the reason is confirmed.

No candidate carries a CC BY or CC BY-SA license, so none falls under `SAFE_WITH_ATTRIBUTION`. Courtesy credits are still recommended for all of them (rights guide §3.1, Rijksmuseum policy §3.8).

### Top 6 plates for Izzy's next UI pass

| # | ID | Plate | Verified source | Courtesy credit line |
|---|---|---|---|---|
| 1 | ART-01 | Thomas Eakins, *The Chess Players*, 1876 (Met 10813, acc. 81.14) | https://www.metmuseum.org/art/collection/search/10813 · image https://images.metmuseum.org/CRDImages/ad/original/DP-18074-001.jpg | Thomas Eakins, *The Chess Players*, 1876. The Metropolitan Museum of Art, Gift of the artist, 1881 (81.14). Public domain (Met Open Access, CC0). |
| 2 | ART-03 | "Buzurjmihr Masters the Hindu Game of Chess", Folio 639v, Shahnama of Shah Tahmasp, ca. 1530–35 (Met 452180, acc. 1970.301.71) | https://www.metmuseum.org/art/collection/search/452180 · image https://images.metmuseum.org/CRDImages/is/original/DP245149.jpg | "Buzurjmihr Masters the Hindu Game of Chess," folio 639v from the Shahnama of Shah Tahmasp, ca. 1530–35; painting attributed to 'Abd al-Vahhab. The Metropolitan Museum of Art, Gift of Arthur A. Houghton Jr., 1970 (1970.301.71). Public domain (Met Open Access, CC0). |
| 3 | ART-02 | Liberale da Verona, *The Chess Players*, ca. 1475 (Met 436884, acc. 43.98.8) | https://www.metmuseum.org/art/collection/search/436884 · image https://images.metmuseum.org/CRDImages/ep/original/DT226950.jpg | Liberale da Verona, *The Chess Players*, ca. 1475. The Metropolitan Museum of Art, Maitland F. Griggs Collection, Bequest of Maitland F. Griggs, 1943 (43.98.8). Public domain (Met Open Access, CC0). |
| 4 | ART-06 | Moriz Jung, *Viennese Café: The Chess Players*, 1911 (Met 649916, acc. WW.531) | https://www.metmuseum.org/art/collection/search/649916 · image https://images.metmuseum.org/CRDImages/dp/original/DP848965.jpg | Moriz Jung, *Viennese Café: The Chess Players (Wiener Café: Die Schachspieler)*, 1911; published by Wiener Werkstätte. The Metropolitan Museum of Art, Museum Accession, transferred from the Library (WW.531). Public domain (Met Open Access, CC0). |
| 5 | ART-13 | *Chess set and board with box*, 1767 (Met 199973, acc. 48.174.90a–p, aa–pp, q, r) | https://www.metmuseum.org/art/collection/search/199973 · image https://images.metmuseum.org/CRDImages/es/original/DP-37860-001.jpg | Chess set and board with box, 1767. The Metropolitan Museum of Art, Gift of Gustavus A. Pfeiffer, 1948 (48.174.90a–p, aa–pp, q, r). Public domain (Met Open Access, CC0). |
| 6 | ggbain.36710 | *Dr. S. Tartakower & Ed. Lasker*, New York 1924 (LoC, Bain Collection) | https://www.loc.gov/pictures/item/2014716859/ (also https://www.loc.gov/pictures/resource/ggbain.36710/) | Dr. S. Tartakower & Ed. Lasker, 1924. Bain News Service, publisher. Library of Congress, Prints & Photographs Division, LC-DIG-ggbain-36710. No known restrictions on publication. |

Alternates if a plate doesn't fit the layout: ART-07 (Met 749108, *The Book of Chess*, 1483), ART-10 (Rijksmuseum NG-1985-7-3-29), ART-16 (LoC Capablanca, ca. 1909), and ART-15 (LoC 1857 Chess Congress).

---

## 2. Master Clearance Table

| ID | Title & Creator | Date | Repository & Verified URL | Verified Rights / API Status | Clearance Status | Key Notes / Action |
|---|---|---|---|---|---|---|
| ART-01 | *The Chess Players*, Thomas Eakins (1844–1916) | 1876 | Met 10813 · https://www.metmuseum.org/art/collection/search/10813 | API `isPublicDomain: true`; `rightsAndReproduction` empty; archived page shows "Public Domain" OA badge + Download Image | `SAFE_TO_BUNDLE_OFFLINE` | Credit line: Gift of the artist, 1881. Top pick. |
| ART-02 | *The Chess Players*, Liberale da Verona (API: 1445–1529) | ca. 1475 | Met 436884 · https://www.metmuseum.org/art/collection/search/436884 | API `isPublicDomain: true`; rights empty; archived page (Jan 2026) shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | Top pick. |
| ART-03 | "Buzurjmihr Masters the Hindu Game of Chess", Folio 639v; author Abu'l Qasim Firdausi; **painting attributed to 'Abd al-Vahhab** | ca. 1530–35 | Met 452180 · https://www.metmuseum.org/art/collection/search/452180 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | Violet's card says the painter is "not named". The API `constituents` field does name one: "Painting attributed to 'Abd al-Vahhab". Credit the attribution that way, and don't credit Firdausi as painter. Top pick. |
| ART-04 | *Het schaakspel*, Jean Humbert (Rijksmuseum: "schilder: Jean Humbert, Nederland") | "voor 1792" / "before 1792" (timespan 1792) | Rijksmuseum SK-C-1862 · https://www.rijksmuseum.nl/nl/collectie/object/SK-C-1862--e326da78699aee5f5c7cd628cc21ec48 · https://id.rijksmuseum.nl/200911766 | Page "Copyright: Publiek domein" linked to PDM 1.0; image labeled Public Domain Mark; metadata CC0. **Credit line "Bruikleen van een particulier" / "On loan from a private collection". Image `isDownloadable: false`**, while the other 3 Rijksmuseum candidates are `true`. | `NEEDS_REVIEW` | Private loan plus a disabled download. The IIIF image still loads (HTTP 200), but don't bundle it until the Rijksmuseum confirms why download is off, or until a museum-owned substitute is chosen. Show the date as "before 1792". |
| ART-05 | *A Game at Chess*, James Bretherton (artist and publisher), after Henry William Bunbury | 1780 | Met 634337 · https://www.metmuseum.org/art/collection/search/634337 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | Optional credit: "after Henry William Bunbury". |
| ART-06 | *Viennese Café: The Chess Players*, Moriz Jung (1885–1915); publisher Wiener Werkstätte | 1911 | Met 649916 · https://www.metmuseum.org/art/collection/search/649916 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | Artist died 1915, so life+70 has expired. Small sheet, so use as an accent. Top pick. |
| ART-07 | *The Book of Chess*, Jacobus de Cessolis (author); publisher Heinrich Knoblochtzer | 1483 | Met 749108 · https://www.metmuseum.org/art/collection/search/749108 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | Don't pair it with a modern translation unless that translation's rights are checked. |
| ART-08 | *Steinitz, Chess*, Goodwin Champion series; issued by Goodwin & Company | 1888 | Met 400429 · https://www.metmuseum.org/art/collection/search/400429 | API `isPublicDomain: true`; rights empty; archived pages (2024, 2025) show "Public Domain / Open Access … freely copy, modify and distribute this image, even for commercial purposes." | `SAFE_TO_BUNDLE_OFFLINE` | Tobacco trade card. Caption it as a historical trade card and keep it out of promotion. Steinitz died in 1900, so no publicity issue. |
| ART-09 | *De schakers (Les échecs)*, Paul Gavarni | 1858 | Rijksmuseum RP-P-2022-173 · https://www.rijksmuseum.nl/nl/collectie/object/RP-P-2022-173--a256b5828fb7f2f7ee9a08c409410745 · https://id.rijksmuseum.nl/200836532 | "Copyright: Publiek domein" (PDM 1.0); image PDM; metadata CC0; downloadable | `SAFE_TO_BUNDLE_OFFLINE` | Credit line: Aankoop uit het F.G. Waller-Fonds (acquired 2022). |
| ART-10 | *Schaakspel bij kaarslicht*, Jan Brandes | 1788–1808 | Rijksmuseum NG-1985-7-3-29 · https://www.rijksmuseum.nl/nl/collectie/object/NG-1985-7-3-29--df743cb1fd29f8771a2f5bc3049ff93a · https://id.rijksmuseum.nl/200305246 | "Copyright: Publiek domein" (PDM 1.0); image PDM; metadata CC0; downloadable | `SAFE_TO_BUNDLE_OFFLINE` | Acquired 1985. |
| ART-11 | *Chess Piece in the Form of a Knight*, unnamed maker (Western European, possibly England) | ca. 1350–60 | Met 27389 · https://www.metmuseum.org/art/collection/search/27389 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | 3D object: use only the Met OA image. |
| ART-12 | *Bishop Chess Piece*, unnamed maker (Scandinavian) | 1150–1200 | Met 464231 · https://www.metmuseum.org/art/collection/search/464231 | API `isPublicDomain: true`; rights empty; archived page shows "Public Domain" OA badge | `SAFE_TO_BUNDLE_OFFLINE` | 3D object: use only the Met OA image. |
| ART-13 | *Chess set and board with box*, unnamed maker | 1767 | Met 199973 · https://www.metmuseum.org/art/collection/search/199973 | API `isPublicDomain: true`; rights empty; archived page (Dec 2024) shows "Public Domain / Open Access" | `SAFE_TO_BUNDLE_OFFLINE` | 3D object: use only the Met OA image. The archived page title gives "Austrian, Vienna". Top pick. |
| ART-14 | *Schaakspel* (chess set), anonymous (beeldhouwer: anoniem, Duitsland) | ca. 1550 | Rijksmuseum BK-NM-7402 · https://www.rijksmuseum.nl/nl/collectie/object/BK-NM-7402--97b357bdab2fd68cb5d5fbc84eb9133b · https://id.rijksmuseum.nl/200116268 | "Copyright: Publiek domein" (PDM 1.0); image PDM; metadata CC0; downloadable | `SAFE_TO_BUNDLE_OFFLINE` | 3D object: use only the Rijksmuseum PDM image. Acquired 1819. |
| ART-15 | [First American Chess Congress held in New York City, November 1857], unattributed | 1857 | LoC 2007675802 · https://www.loc.gov/pictures/item/2007675802/ · https://hdl.loc.gov/loc.pnp/cph.3a10917 | Live JSON: "No known restrictions on publication."; `unrestricted: true`; notes "Source unknown." | `SAFE_TO_BUNDLE_OFFLINE` | 1857 is well before the 1930 cutoff. Set `loc_no_warranty_advisory`. Credit: "Unattributed photographer, Library of Congress, Prints & Photographs Division, LC-USZ62-8305." |
| ART-16 | [Jose R. Capablanca, Cuban chess champion], "NYWT&S staff photograph." | [ca. 1909] | LoC 2020630083 · https://www.loc.gov/pictures/item/2020630083/ · https://hdl.loc.gov/loc.pnp/ds.13934 | Live JSON: "No known copyright restriction. For information see \"New York World-Telegram & ...,\" http://www.loc.gov/rr/print/res/076_nyw.html". Collection advisory: "NYWT&S staff photographs are in the public domain per the instrument of gift." | `SAFE_TO_BUNDLE_OFFLINE` | Staff-photo note, and no wire-service or studio credit in the record. The front of the high-res scan shows no agency stamp; the back isn't shown. Set `loc_no_warranty_advisory`. See Check 3. |
| ggbain.36710 | *Dr. S. Tartakower & Ed. Lasker*, Bain News Service (publisher) | "4/12/24 (date created or published later by Bain)" | LoC item 2014716859 · **https://www.loc.gov/pictures/item/2014716859/** · https://www.loc.gov/pictures/resource/ggbain.36710/ · https://hdl.loc.gov/loc.pnp/ggbain.36710 | Live JSON: "No known restrictions on publication. For more information, see George Grantham Bain Collection - Rights and Restrictions Information https://www.loc.gov/rr/print/res/274_bain.html"; `unrestricted: true` | `SAFE_TO_BUNDLE_OFFLINE` | The 404 came from `/pictures/item/ggbain.36710/`, which isn't a valid item path. The date is now confirmed as 1924. See Check 4. |

---

## 3. Deep-Dive Audit Notes on Izzy's 4 Priority Checks

### Check 1: Met Open Access candidates

There are **10** Met objects in the main set, not 11.

| ART | Met ID | `isPublicDomain` | `rightsAndReproduction` | Credit line (API) | Primary image HTTP | Object-page OA marking (archived capture) |
|---|---|---|---|---|---|---|
| ART-01 | 10813 | true | "" | Gift of the artist, 1881 | 200 | "Public Domain" badge + Download Image (Jun 14, 2026) |
| ART-02 | 436884 | true | "" | Maitland F. Griggs Collection, Bequest of Maitland F. Griggs, 1943 | 200 | "Public Domain" badge + Download Image (Jan 17, 2026) |
| ART-03 | 452180 | true | "" | Gift of Arthur A. Houghton Jr., 1970 | 200 | "Public Domain" badge + Download Image (Apr 11, 2026) |
| ART-05 | 634337 | true | "" | The Elisha Whittelsey Collection, The Elisha Whittelsey Fund, 1966 | 200 | "Public Domain" badge + Download Image (Apr 18, 2026) |
| ART-06 | 649916 | true | "" | Museum Accession, transferred from the Library | 200 | "Public Domain" badge + Download Image (Jan 14, 2026) |
| ART-07 | 749108 | true | "" | Pfeiffer Fund, 2018 | 200 | "Public Domain" badge + Download Image (Apr 20, 2026) |
| ART-08 | 400429 | true | "" | The Jefferson R. Burdick Collection, Gift of Jefferson R. Burdick | 200 | "Public Domain / Open Access … freely copy, modify and distribute this image, even for commercial purposes." (Sep 2025 and Sep 2024 captures, older page layout) |
| ART-11 | 27389 | true | "" | Pfeiffer Fund, 1968 | 200 | "Public Domain" badge + Download Image (Mar 16, 2026) |
| ART-12 | 464231 | true | "" | Gift of J. Pierpont Morgan, 1917 | 200 | "Public Domain" badge + Download Image (Oct 17, 2026) |
| ART-13 | 199973 | true | "" | Gift of Gustavus A. Pfeiffer, 1948 | 200 | "Public Domain / Open Access …" (Dec 9, 2024 capture, older page layout) |

**Discrepancies and surprises:**
- **No rights problems.** No object has `isPublicDomain: false`, a copyright notice, or a loan credit line.
- **Live pages not viewable today.** Every direct request to www.metmuseum.org returned HTTP 429 (Vercel Security Checkpoint), so the badge check relies on the archived captures above plus today's live API. Before release, QA should spot-check the live pages in a normal browser.
- **Badge wording.** On the newer page layout the badge reads "Public Domain". Its markup uses the Open Access classes (`oaWrapper`, `open-access-info-module`). The older layout spells out "Open Access". The archived Met FAQ (Jun 18, 2026) says Open Access images are identified by the OA icon and explains CC0 as "no rights reserved". It also warns that "other third-party rights, such as trademarks, patents, or the rights of publicity or privacy, may apply."
- **Contributor fields.** The API `constituents` field names extra contributors that Violet's cards leave out: ART-03 "Painting attributed to 'Abd al-Vahhab" (Artist), ART-05 "After Henry William Bunbury", ART-06 publisher Wiener Werkstätte, and ART-07 publisher Heinrich Knoblochtzer. None of these changes the rights status.
- **Verdict:** all 10 are `SAFE_TO_BUNDLE_OFFLINE`. For the 3D objects (ART-11, 12, 13), use only the Met OA image.

### Check 2: ART-04, Humbert's *Het schaakspel* (Rijksmuseum SK-C-1862)

- **Creator:** The live page says "schilder: Jean Humbert, Nederland". It gives no birth or death dates. A secondary source (Wikipedia) gives Jean Humbert de Superville, 1734–1794. That wasn't confirmed on the Rijksmuseum record, but either way the artist died long before any life+70 term could still run.
- **Dual date labeling, confirmed:** The page header and "Datering" field read **"voor 1792"** ("before 1792"). The linked-data timespan is normalized to 1792-01-01 through 1792-12-31, with the label "before 1792". **Use "before 1792" in the UI.** Violet's "1792" is only the normalized timespan.
- **Private loan, confirmed:** The credit line reads **"Bruikleen van een particulier"**, and the English linked data says **"On loan from a private collection"**.
- **Rights statement:** The page says **"Copyright: Publiek domein"**, linked to `https://creativecommons.org/publicdomain/mark/1.0/`. The linked data labels the image "Public Domain" (PDM 1.0). A CC0 1.0 URI also appears in the linked data, attached to the data record. The page does not say "Copyright".
- **Download restriction, new finding:** In the page data, the image model for SK-C-1862 has **`isDownloadable: false`**, and the page has no "Afbeelding downloaden" button. ART-09, ART-10, and ART-14 are all `isDownloadable: true` and show the download button. The IIIF image (`https://iiif.micr.io/ujqgK`) still loads (HTTP 200). The Rijksmuseum doesn't say why download is disabled. It may be a condition of the private loan, or something unrelated. That is **UNVERIFIED**.
- **Verdict: `NEEDS_REVIEW`.** The public-domain label is real, but the private loan plus the disabled download leave third-party or lender conditions unresolved. Don't bundle it in the next UI pass. Options: ask the Rijksmuseum (collectieinfo) why download is disabled, or substitute a museum-owned Met or Rijksmuseum plate. Before any public or commercial distribution, this needs IP-attorney review if it is still wanted. Set `museum_no_endorsement`.

### Check 3: ART-16, Capablanca photo (LoC NY World-Telegram & Sun)

- **Live record** (`https://www.loc.gov/pictures/item/2020630083/?fo=json`, HTTP 200 today):
  - Title: "[Jose R. Capablanca, Cuban chess champion]"
  - Date: **"[ca. 1909]"**
  - Notes: **"NYWT&S staff photograph."**; "Title devised by Library staff."; "Forms part of: New York World-Telegram and the Sun Newspaper Photograph Collection (Library of Congress)."
  - Creators field: empty. No photographer is named.
  - Rights: "No known copyright restriction. For information see \"New York World-Telegram & ...,\" http://www.loc.gov/rr/print/res/076_nyw.html"
  - Reproduction number: LC-DIG-ds-13934. `unrestricted: true`.
- **Collection rights advisory** (LoC rights guide data, statement id `076_nyw.html`, "Revised: Oct. 2007; March 2019; June 2026"):
  - The collection "includes original and copy photographs, artwork, and prints, created prior to 1968. The majority of the photographs were gathered from diverse sources including wire services, commercial photo studios, publicity photo distributors, and amateur photographers."
  - Category 3: **"NYWT&S staff photographs are in the public domain per the instrument of gift."**
  - Credit line: "Library of Congress, Prints and Photographs Division, NYWT&S Collection, [reproduction number …]"
- **Wire-service check:** The record credits the photo to NYWT&S staff. It names no wire service (AP, Acme, INP, UPI), studio, or freelancer. I viewed the high-resolution scan (`13934u.tif`, 3497×5144, including the mount border). The front shows **no agency or studio stamp**. The back of the print isn't included in the scan, so any stamp there is **UNVERIFIED**. The LoC staff-photo note is the best available evidence.
- **Date and publicity:** ca. 1909 is before the 1930 cutoff. Capablanca died in 1942.
- **Verdict: `SAFE_TO_BUNDLE_OFFLINE`** for local offline editorial use, on the basis of the LoC "NYWT&S staff photograph" note and the advisory's staff-photo clause. Set `loc_no_warranty_advisory`. Courtesy credit: "NYWT&S staff photograph. Library of Congress, Prints and Photographs Division, NYWT&S Collection, LC-DIG-ds-13934." If the photo is ever proposed for public or commercial release, a check of the print's back for stamps would settle the remaining doubt.

### Check 4: `ggbain.36710` canonical LoC URL

- **Why it 404'd:** Violet's saved file shows the failing request was `https://www.loc.gov/pictures/item/ggbain.36710/?fo=json`, which returned 404 "Unknown URL". A digital ID like `ggbain.36710` isn't an item control number, so that path doesn't resolve.
- **Working canonical URLs (live today):**
  - **Item record (recommended `source_url`): https://www.loc.gov/pictures/item/2014716859/** (HTML and `?fo=json` both HTTP 200)
  - Digital-ID resource: https://www.loc.gov/pictures/resource/ggbain.36710/ (`?fo=json` HTTP 200)
  - Permalink: https://hdl.loc.gov/loc.pnp/ggbain.36710 (this is what the manifest already stores; it returned 403 to curl today, probably bot filtering, and it redirects to `loc.gov/pictures/resource/ggbain.36710/`)
- **Verified metadata:**
  - Title: **"Dr. S. Tartakower & Ed. Lasker"**
  - Date: **"4/12/24 (date created or published later by Bain)"**
  - Summary: "Photograph shows Savielly Tartakower and Edward Lasker at the international chess championship that took place in New York in the Alamac hotel in March-April 1924. (Source: Flickr Commons project, 2022)"
  - Creator: Bain News Service (publisher). Medium: glass negative. Call number LC-B2- 6133-14. Reproduction number LC-DIG-ggbain-36710.
  - The image has "DR S TARTAKOWER" and "ED. LASKER" written on the negative.
- **Rights:** "No known restrictions on publication. For more information, see George Grantham Bain Collection - Rights and Restrictions Information https://www.loc.gov/rr/print/res/274_bain.html". The Bain statement says: "There are no known copyright restrictions on the photographs in the George Grantham Bain Collection. Publicity rights may apply." `unrestricted: true`.
- **Verdict: `SAFE_TO_BUNDLE_OFFLINE`** (1924 is before the 1930 cutoff). Set `loc_no_warranty_advisory`. Both players are long dead: Tartakower in 1956, and Edward Lasker in 1981 according to the Commons description quoted in search results. Update the manifest caption, which currently says "exact photograph date unconfirmed".

---

## 4. Suggested Updates to `images/manifest.json` & Attribution Strings

1. **`img-ny1924-tartakower-edward-lasker`:** add `"source_url": "https://www.loc.gov/pictures/item/2014716859/"` and `"loc_resource_url": "https://www.loc.gov/pictures/resource/ggbain.36710/"`. Keep `archive_permalink` as `https://hdl.loc.gov/loc.pnp/ggbain.36710`. Do **not** use `/pictures/item/ggbain.36710/`.
2. **Same entry, date:** change `display_label` to `4/12/24 (date created or published later by Bain)`, with LoC's note that the summary places it at the New York 1924 championship at the Hotel Alamac. Change the caption's "(exact photograph date unconfirmed; …)" to "(1924; …)".
3. **Same entry, rights fields:** add `rights_basis: "LoC: No known restrictions on publication (Bain Collection)"`, `loc_no_warranty_advisory: true`, `access_verified_date: "2026-12-25"`. The current `license_url` points to Commons licensing; point it to the LoC Bain statement instead, or add the LoC statement alongside it.
4. **ART-03 credit:** add "painting attributed to 'Abd al-Vahhab". Don't credit Firdausi as the painter.
5. **ART-04:** record the date as "before 1792", set `bundle_tier` to review/hold, and note "On loan from a private collection; Rijksmuseum image isDownloadable: false". Keep it out of the bundle until resolved.
6. **Violet's §1.1 count:** correct "Metropolitan Museum of Art 11" to 10.
7. **All LoC entries (ART-15, ART-16, ggbain.36710):** carry `loc_no_warranty_advisory: true`. Museum entries should carry courtesy credits and `museum_no_endorsement` where the guide requires it.
8. **Before any public or commercial distribution:** re-check the live Met object pages in a browser (they returned 429 today), and send ART-04 to IP-attorney review if it is still wanted.

*Audit files (raw API/page captures) are in `/workspace/pdar2-audit/`. No assets were downloaded into the app bundle.*
