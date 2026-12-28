(() => {
  const state = {
    history: [{ route: "#/home", scrollTop: 0, label: "Home" }],
    index: 0,
    textSize: localStorage.getItem("chessopedia-text") || "normal",
    timelineYearStart: 1900,
    selectedEvent: "new-york-1924",
    timelineEra: "all",
    timelineCategory: "all",
    viewModes: {
      books: localStorage.getItem("chessopedia-view-books") || "cards",
      index: localStorage.getItem("chessopedia-view-index") || "cards",
      games: localStorage.getItem("chessopedia-view-games") || "cards",
      timeline: localStorage.getItem("chessopedia-view-timeline") || "cards",
      library: localStorage.getItem("chessopedia-view-library") || "cards",
    },
    entries: [],
    typeahead: {
      open: false,
      items: [],
      active: -1,
      timer: 0,
      request: 0,
    },
    citation: {
      open: false,
      trigger: null,
    },
    historyMenuOpen: false,
    lightbox: {
      open: false,
      trigger: null,
      zoom: 1,
      panX: 0,
      panY: 0,
      dragging: false,
      dragStartX: 0,
      dragStartY: 0,
      originPanX: 0,
      originPanY: 0,
    },
    shortcutHelp: {
      open: false,
      trigger: null,
    },
    listening: {
      trackId: "AUD-01",
      playing: false,
    },
    restoreConfirm: {
      open: false,
      trigger: null,
      backupId: "",
    },
    recoveryMode: false,
    backupListRequest: 0,
    articleSpy: null,
    game: {
      id: "",
      ply: 0,
      flipped: false,
      showPgn: false,
      playing: false,
      playTimer: 0,
      scoreCollapsed: localStorage.getItem("chessopedia-score-collapsed") === "1",
      metaCollapsed: localStorage.getItem("chessopedia-meta-collapsed") === "1",
    },
    gameFilter: "",
    playlist: null,
    activeGame: null,
    importDialog: {
      open: false,
      preview: null,
      preset: null,
      trigger: null,
    },
    board: {
      theme: localStorage.getItem("chessopedia-board-theme") || "slate",
      pieceSet: localStorage.getItem("chessopedia-piece-set") || "classic",
      size: Number(localStorage.getItem("chessopedia-board-size")) || 328,
    },
  };

  function cite(id) {
    return `<button type="button" class="cite-btn" data-cite="${id}" data-testid="cite-${id}" aria-haspopup="dialog" aria-expanded="false" aria-controls="citation-popover">[${id}]</button>`;
  }

  let TIMELINE_EVENTS = [];
  let ARTICLES = {};
  let STUBS = {};
  let SOURCES = {};
  let CITATIONS = {};
  let CONTENT = {
    entities: {},
    images: {},
    world_notes: {},
    games: {},
    books: [],
    bibliography: { sources: [] },
  };

  function completenessFlag(status) {
    if (status === "stub" || status === "unverified") {
      return `<div class="stub-flag" data-testid="completeness-flag">UNVERIFIED / INCOMPLETE</div>`;
    }
    return "";
  }

  function sourcePageHref(sourceId) {
    const slug = String(sourceId || "").toLowerCase();
    return SOURCES[slug] ? `#/source/${slug}` : "";
  }

  function renderSourceRefs(sourceIds) {
    return (sourceIds || [])
      .map((id) => {
        const record = CITATIONS[id] || { id, citation: id, status: "" };
        const href = sourcePageHref(id);
        const link = href ? ` <a href="${href}">Open source record</a>` : "";
        return `<div class="ref-entry" id="ref-${escapeHtml(id)}"><strong>${escapeHtml(id)}</strong> ${escapeHtml(record.citation)} ${escapeHtml(record.status || "")}${link}</div>`;
      })
      .join("");
  }

  function routeForSlug(slug) {
    const entity = Object.values(CONTENT.entities || {}).find((item) => String(item.route || "").endsWith(`/${slug}`));
    if (entity && entity.route) return entity.route;
    const game = Object.values(CONTENT.games || {}).find((item) => String(item.route || "").endsWith(`/${slug}`) || item.slug === slug);
    if (game && game.route) return game.route;
    const book = (CONTENT.books || []).find((item) => item.slug === slug);
    if (book) return "#/library";
    if ((CONTENT.world_notes && CONTENT.world_notes[slug]) || String(slug || "").startsWith("mw-")) return "#/timeline";
    if (STUBS[slug] || ARTICLES[slug]) return `#/article/${slug}`;
    return `#/article/${slug}`;
  }

  function titleForSlug(slug) {
    const entity = Object.values(CONTENT.entities || {}).find((item) => String(item.route || "").endsWith(`/${slug}`));
    if (entity && entity.title) return entity.title;
    if (ARTICLES[slug] && ARTICLES[slug].title) return ARTICLES[slug].title;
    if (STUBS[slug] && STUBS[slug].title) return STUBS[slug].title;
    const game = Object.values(CONTENT.games || {}).find((item) => item.slug === slug);
    if (game && game.title) return game.title;
    const book = (CONTENT.books || []).find((item) => item.slug === slug);
    if (book && book.title) return book.title;
    const note = CONTENT.world_notes && CONTENT.world_notes[slug];
    if (note && note.title) return note.title;
    return slug.replace(/-/g, " ");
  }

  function formatRichText(text) {
    let html = escapeHtml(text || "");
    const codeSpans = [];
    html = html.replace(/`([^`]+)`/g, (_, code) => {
      const idx = codeSpans.push(`<code class="inline-code">${code}</code>`) - 1;
      return `\u0000CODE${idx}\u0000`;
    });
    html = html.replace(/\[\[([a-z0-9-]+)\]\]/g, (_, slug) => {
      const href = routeForSlug(slug);
      return `<a href="${escapeHtml(href)}" data-testid="crosslink-${escapeHtml(slug)}">${escapeHtml(titleForSlug(slug))}</a>`;
    });
    html = html.replace(/\[((?:CH|PL|GM|BK|WH|IM)-\d+|CIT-[A-Z0-9-]+)\]/g, (_, id) => cite(id));
    html = html.replace(/\[((?:CIT-[A-Z0-9-]+)(?:\s*,\s*CIT-[A-Z0-9-]+)+)\]/g, (_, group) =>
      group.split(/\s*,\s*/).map((id) => cite(id)).join(" ")
    );
    html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/(^|[^*])\*([^*]+)\*/g, "$1<em>$2</em>");
    html = html.replace(/\u0000CODE(\d+)\u0000/g, (_, idx) => codeSpans[Number(idx)] || "");
    return html;
  }

  function renderMarkdownBlock(text) {
    const lines = String(text || "").split("\n").map((line) => line.trim()).filter(Boolean);
    if (lines.length && lines.every((line) => line.startsWith("|"))) {
      const rows = lines.filter((line) => !/^\|\s*:?-{3,}/.test(line.replace(/\|/g, "|")));
      const body = rows
        .map((line, index) => {
          const cells = line.split("|").slice(1, -1).map((cell) => formatRichText(cell.trim()));
          const tag = index === 0 ? "th" : "td";
          return `<tr>${cells.map((cell) => `<${tag}>${cell}</${tag}>`).join("")}</tr>`;
        })
        .join("");
      return `<table class="article-table">${body}</table>`;
    }
    if (lines.length && lines.every((line) => /^[-*]\s+/.test(line))) {
      return `<ul>${lines.map((line) => `<li>${formatRichText(line.replace(/^[-*]\s+/, ""))}</li>`).join("")}</ul>`;
    }
    return `<p>${formatRichText(text)}</p>`;
  }

  function renderParagraph(paragraph) {
    const text = paragraph.text || "";
    const inlineCited = /\[(?:(?:CH|PL|GM|BK|WH|IM)-\d+|CIT-[A-Z0-9-]+)\]/.test(text);
    const cites = inlineCited ? "" : (paragraph.citations || []).map((id) => cite(id)).join(" ");
    if (paragraph.format === "markdown" || text.trim().startsWith("|") || /^[-*]\s+/m.test(text)) {
      return `${renderMarkdownBlock(text)}${cites ? `<p>${cites}</p>` : ""}`;
    }
    return `<p>${formatRichText(text)}${cites ? ` ${cites}` : ""}</p>`;
  }

  function kindFromEntityId(entityId) {
    return String(entityId || "").split(".")[0] || "";
  }

  function kindLabel(kind) {
    const labels = {
      person: "Person",
      event: "Event",
      opening: "Opening",
      place: "Place",
      book: "Book",
      game: "Game",
      topic: "Topic",
      image: "Image",
      source: "Source",
      press: "Press",
      achievement: "Achievement",
      media: "Media",
    };
    return labels[kind] || (kind ? kind.charAt(0).toUpperCase() + kind.slice(1) : "Entry");
  }

  function gamesForEntity(entityId, kind) {
    const games = Object.values(CONTENT.games || {});
    if (!entityId) return [];
    if (kind === "person") {
      return games.filter((game) => game.white_id === entityId || game.black_id === entityId);
    }
    if (kind === "event") {
      return games.filter((game) => game.event_id === entityId);
    }
    if (kind === "opening") {
      return games.filter((game) => game.opening_id === entityId);
    }
    if (kind === "place") {
      return games.filter((game) => game.site_id === entityId);
    }
    return games.filter((game) => game.id === entityId);
  }

  function renderMeanwhileCards(notes, testid) {
    const list = (notes || []).filter(Boolean);
    if (!list.length) return "";
    const cards = list
      .map((note) => {
        const date = note.date || {};
        const cites = (note.citations || []).map((id) => cite(id)).join(" ");
        const year = date.display_label || date.start_iso || "Date pending";
        const precision = date.precision || "unspecified";
        return `<article class="meanwhile-card" data-testid="meanwhile-card-${escapeHtml(note.id)}">
          <div class="meanwhile-meta">
            <span class="meanwhile-year">${escapeHtml(year)}</span>
            <span class="meanwhile-precision">${escapeHtml(precision)} precision</span>
            <span class="meanwhile-basis" data-testid="meanwhile-basis-${escapeHtml(note.id)}">${escapeHtml(note.relationship_basis || "relationship pending")}</span>
          </div>
          <p>${escapeHtml(note.text)}${cites ? ` ${cites}` : ""}</p>
        </article>`;
      })
      .join("");
    return `<section class="meanwhile" data-testid="${escapeHtml(testid || "meanwhile-cards")}">
      <div class="meanwhile-title">Meanwhile, in the World…</div>
      <div class="meanwhile-grid">${cards}</div>
    </section>`;
  }

  function renderMeanwhile(noteIds) {
    const notes = (noteIds || []).map((id) => CONTENT.world_notes[id]).filter(Boolean);
    return renderMeanwhileCards(notes, "meanwhile-cards");
  }

  function renderLinkedGameCards(games) {
    const list = (games || []).filter(Boolean);
    if (!list.length) return "";
    const cards = list
      .map((game) => {
        const date = (game.date && game.date.display_label) || "Date pending";
        const eco = game.eco || "ECO pending";
        return `<a class="linked-game-card" href="${escapeHtml(game.route)}" data-testid="linked-game-${escapeHtml(game.id)}">
          <strong>${escapeHtml(game.white_name)} vs. ${escapeHtml(game.black_name)}</strong>
          <span>${escapeHtml(game.event_name || "Event pending")}</span>
          <span>${escapeHtml(date)}</span>
          <span>Result ${escapeHtml(game.result || "*")}</span>
          <span>ECO ${escapeHtml(eco)}</span>
          <span class="replay-link">Replay game →</span>
        </a>`;
      })
      .join("");
    return `<div class="linked-game-grid" data-testid="linked-game-cards">${cards}</div>`;
  }

  function placesForArticle(article) {
    const ids = new Set(article.related_ids || []);
    const entity = CONTENT.entities[article.entity_id];
    ((entity && entity.related_ids) || []).forEach((id) => ids.add(id));
    gamesForEntity(article.entity_id, article.kind).forEach((game) => {
      if (game.site_id) ids.add(game.site_id);
    });
    return [...ids]
      .map((id) => CONTENT.entities[id])
      .filter((item) => item && item.kind === "place");
  }

  function booksForArticle(article) {
    const sourceIds = new Set(article.source_ids || []);
    return (CONTENT.books || []).filter((book) => {
      const entity = CONTENT.entities[book.entity_id] || {};
      if ((entity.related_ids || []).includes(article.entity_id)) return true;
      return (book.citations || []).some((id) => sourceIds.has(id));
    });
  }

  function renderCrossLinks(article) {
    const places = placesForArticle(article);
    const books = booksForArticle(article);
    const libraryIds = (article.source_ids || []).filter((id) => /^(BK|PL|CH|WH|GM|IM)-/.test(id));
    if (!places.length && !books.length && !libraryIds.length) return "";
    const placeLinks = places
      .map((place) => `<a href="${escapeHtml(place.route)}" data-testid="place-link-${escapeHtml(place.id)}">${escapeHtml(place.title)}</a>`)
      .join("");
    const bookLinks = books
      .map((book) => {
        const citeId = (book.citations || [])[0] || "";
        return `<a href="#/library" data-testid="library-link-${escapeHtml(book.id)}">${escapeHtml(book.title)}${citeId ? ` (${escapeHtml(citeId)})` : ""}</a>`;
      })
      .join("");
    const sourceLinks = libraryIds
      .map((id) => {
        const href = sourcePageHref(id) || "#/library/bibliography";
        return `<a href="${href}" data-testid="source-link-${escapeHtml(id)}">${escapeHtml(id)}</a>`;
      })
      .join("");
    return `<div class="cross-link-bar" data-testid="article-cross-links">
      ${places.length ? `<div class="cross-link-group"><div class="label">LINKED PLACES</div><div class="links">${placeLinks}</div></div>` : ""}
      ${books.length || sourceLinks ? `<div class="cross-link-group"><div class="label">REFERENCE LIBRARY</div><div class="links">${bookLinks}${sourceLinks}</div></div>` : ""}
    </div>`;
  }

  function hydrateContent(payload) {
    CONTENT = payload;
    CITATIONS = {};
    (payload.bibliography.sources || []).forEach((source) => {
      CITATIONS[source.id] = source;
    });
    SOURCES = payload.source_pages || {};
    ARTICLES = {};
    (payload.articles.articles || []).forEach((article) => {
      const image = payload.images[article.image_id] || {};
      const related = (article.related_ids || [])
        .map((id) => payload.entities[id])
        .filter(Boolean)
        .map((entity) => [entity.title, entity.route]);
      const articleGames = gamesForEntity(article.entity_id, article.kind);
      const sections = (article.sections || []).map((section) => {
        let html;
        if (section.id === "sources" || section.id === "sources-credits") {
          html = `${(section.paragraphs || []).map(renderParagraph).join("")}${renderSourceRefs(article.source_ids)}`;
        } else if (section.id === "related-people") {
          const links = related
            .filter((item) => item[1].startsWith("#/article/"))
            .map(([label, href]) => `<a href="${href}">${escapeHtml(label)}</a>`);
          const cites = ((section.paragraphs || [])[0] || {}).citations || [];
          html = `<p>${links.join(", ")}${cites.length ? ` ${cites.map((id) => cite(id)).join(" ")}` : ""}</p>`;
        } else if (
          section.id === "selected-games" ||
          section.id === "games" ||
          section.id === "notable-games-in-chessopedia" ||
          section.id === "featured-games-in-chessopedia" ||
          section.id === "featured-game-in-chessopedia"
        ) {
          html = `${(section.paragraphs || []).map(renderParagraph).join("")}${renderLinkedGameCards(articleGames)}`;
        } else {
          html = (section.paragraphs || []).map(renderParagraph).join("");
        }
        return { id: section.id, heading: section.heading, html };
      });
      ARTICLES[article.slug] = {
        kind: article.kind,
        entityId: article.entity_id,
        relatedIds: article.related_ids || [],
        sourceIds: article.source_ids || [],
        title: article.title,
        deck: formatRichText(article.deck),
        crumb: article.crumb,
        completeness: article.completeness,
        image: {
          id: image.id,
          src: image.src,
          alt: image.alt,
          caption: image.caption,
          credit: image.credit,
          source: image.source_route,
          creator: image.creator,
          archive: image.archive,
          license: image.license,
          rights: image.rights_status,
          date: image.date && image.date.display_label,
          sourceUrl: image.source_url,
          locAdvisory: image.loc_advisory || (image.loc_no_warranty_advisory ? "A Library of Congress rights statement is not a legal warranty of public domain." : ""),
        },
        sections,
        contents: (article.contents || []).map(([num, label, target]) => [num, escapeHtml(label), target]),
        related,
        sourceLine: article.source_line,
        gamesHref: (payload.games[article.game_id] || {}).route || "#/games",
        worldNoteIds: article.world_note_ids || [],
      };
    });
    STUBS = {};
    (payload.articles.stubs || []).forEach((stub) => {
      STUBS[stub.slug] = stub;
    });
    TIMELINE_EVENTS = payload.timeline || [];
  }

  async function loadContent() {
    const response = await fetch("/api/content");
    if (!response.ok) throw new Error("content pack unavailable");
    hydrateContent(await response.json());
  }

  const $ = (sel, root = document) => root.querySelector(sel);
  const main = $("#main");

  function currentEntry() {
    return state.history[state.index] || { route: "#/home", scrollTop: 0, label: "Home" };
  }

  function currentRoute() {
    return currentEntry().route;
  }

  function labelForRoute(route) {
    const { parts, query } = parseRoute(route);
    const view = parts[0] || "home";
    if (view === "home") return "Home";
    if (view === "article") {
      const slug = parts[1] || "";
      if (ARTICLES[slug]) return ARTICLES[slug].title;
      if (STUBS[slug]) return STUBS[slug].title;
      return "Article";
    }
    if (view === "timeline") return "Tempo & Time";
    if (view === "game") return "Open File — Game";
    if (view === "index") return "Grand Register";
    if (view === "atlas") return "Long Diagonal";
    if (view === "games") return "Open File";
    if (view === "library" && parts[1] === "bibliography") return "Bibliography";
    if (view === "library") return "Rook & Quill";
    if (view === "cabinet") return "Caïssa’s Cabinet";
    if (view === "backups") return "Backups & Settings";
    if (view === "books") return "The Reading Room";
    if (view === "newspapers") return "The Clippings Desk (Newspapers)";
    if (view === "magazines") return "The Clippings Desk (Magazines)";
    if (view === "achievements") return "The Roll of Honor";
    if (view === "catalog") return "The Tournament Hall";
    if (view === "source") return `Source ${(parts[1] || "").toUpperCase()}`;
    if (view === "search") return `Search: ${query.get("q") || ""}`.trim();
    return "Caïssa’s Almanac";
  }

  function makeHistoryEntry(route, scrollTop = 0) {
    return { route, scrollTop, label: labelForRoute(route) };
  }

  function saveScroll() {
    const entry = state.history[state.index];
    if (entry) entry.scrollTop = main.scrollTop;
  }

  function applyScroll(top) {
    const restore = () => {
      main.scrollTop = top;
    };
    restore();
    requestAnimationFrame(() => {
      restore();
      requestAnimationFrame(restore);
    });
  }

  function parseRoute(hash) {
    const raw = (hash || "#/home").replace(/^#/, "");
    const [path, query] = raw.split("?");
    const parts = path.split("/").filter(Boolean);
    return { parts, query: new URLSearchParams(query || "") };
  }

  function setStatus(text) {
    $("#status-left").textContent = text;
  }

  function setVolume(text) {
    $("#volume-label").textContent = text;
  }

  function applyTextSize(size) {
    state.textSize = size === "large" ? "large" : "normal";
    document.documentElement.dataset.text = state.textSize;
    localStorage.setItem("chessopedia-text", state.textSize);
    $("#btn-text-normal").setAttribute("aria-pressed", String(state.textSize === "normal"));
    $("#btn-text-large").setAttribute("aria-pressed", String(state.textSize === "large"));
    if (document.querySelector("[data-view=game]")) {
      const stored = Number(localStorage.getItem("chessopedia-board-size"));
      if (Number.isFinite(stored) && stored > 0) state.board.size = clampBoardSize(stored);
      document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
      fitBoardToViewport();
      syncPlayerBarWidth();
      syncScoresheetHeight();
    }
  }

  function updateChrome() {
    $("#btn-back").disabled = state.index <= 0;
    $("#btn-forward").disabled = state.index >= state.history.length - 1;
    const route = currentRoute();
    const map = {
      home: route.startsWith("#/home") || route === "#/" || route === "#",
      index: route.startsWith("#/index") || route.startsWith("#/article/"),
      atlas: route.startsWith("#/atlas"),
      timeline: route.startsWith("#/timeline"),
      games: route.startsWith("#/games") || route.startsWith("#/game/"),
      library: route.startsWith("#/library") || route.startsWith("#/source/"),
      more: /^#\/(books|newspapers|magazines|achievements|catalog)/.test(route),
    };
    document.querySelectorAll(".tb-btn[data-nav]").forEach((btn) => {
      const key = btn.dataset.nav;
      if (key === "back" || key === "forward") {
        btn.classList.remove("is-selected");
        btn.removeAttribute("aria-current");
        return;
      }
      const active = Boolean(map[key]);
      btn.classList.toggle("is-selected", active);
      if (active) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
      btn.removeAttribute("aria-pressed");
    });
  }

  function navigate(hash, { replace = false } = {}) {
    const next = hash.startsWith("#") ? hash : `#${hash}`;
    saveScroll();
    closeCitationPopover(false);
    closeHistoryMenu(false);
    closeMoreMenu();
    if (state.importDialog && state.importDialog.open) closeImportDialog();
    if (replace) {
      state.history[state.index] = makeHistoryEntry(next, 0);
    } else if (currentRoute() !== next) {
      state.history = state.history.slice(0, state.index + 1);
      state.history.push(makeHistoryEntry(next, 0));
      state.index = state.history.length - 1;
    }
    if (location.hash !== next) {
      history.replaceState(null, "", next);
    }
    render({ restoreScroll: false });
  }

  function goBack() {
    if (state.index > 0) {
      saveScroll();
      closeCitationPopover(false);
      closeHistoryMenu(false);
      state.index -= 1;
      history.replaceState(null, "", currentRoute());
      render({ restoreScroll: true });
    }
  }

  function goForward() {
    if (state.index < state.history.length - 1) {
      saveScroll();
      closeCitationPopover(false);
      closeHistoryMenu(false);
      state.index += 1;
      history.replaceState(null, "", currentRoute());
      render({ restoreScroll: true });
    }
  }

  function jumpToHistory(index) {
    if (index < 0 || index >= state.history.length) return;
    saveScroll();
    closeCitationPopover(false);
    closeHistoryMenu(false);
    state.index = index;
    history.replaceState(null, "", currentRoute());
    render({ restoreScroll: true });
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function titleCaseLabel(key) {
    return String(key || "")
      .replace(/_/g, " ")
      .replace(/\b\w/g, (char) => char.toUpperCase());
  }

  function renderHome() {
    setVolume("VOL. 01 • START HERE");
    setStatus("Welcome to Caïssa’s Almanac  |  Browse freely, or search for a subject.");
    main.innerHTML = `
      <section class="home-view" data-view="home">
        <div class="home-frame">
          <div>
            <div class="kicker">THE WORLD OF CHESS</div>
            <h1 class="home-title">A history worth exploring.</h1>
            <p class="home-deck">People, places, games and ideas from across the centuries.</p>
            <a class="feature-link" href="#/article/new-york-1924" data-testid="home-feature">
              <figure class="feature-photo">
                <img src="/assets/im-01-tartakower-edward-lasker.jpg" alt="Savielly Tartakower and Edward Lasker at a chess table" />
                <figcaption class="feature-caption">
                  <div class="from">FROM THE ARCHIVES</div>
                  <h2>Tartakower and Edward Lasker</h2>
                  <div class="credit-line">Dr. S. Tartakower &amp; Ed. Lasker, 4/12/24 • Bain News Service • Library of Congress ggbain.36710 • No known restrictions on publication</div>
                </figcaption>
              </figure>
            </a>
            <aside class="featured-callout" data-testid="home-featured-callout">
              <div class="from">FEATURED ARTICLE</div>
              <a href="#/article/judit-polgar" data-testid="home-featured-article">Judit Polgár</a>
              <p>Hungarian grandmaster who changed expectations at the highest level of chess.</p>
            </aside>
          </div>
          <aside class="collection-panel">
            <h2>Explore the collection</h2>
            <ul class="dir-list">
              <li><button class="dir-item" data-go="#/index"><span class="dir-icon">A–Z</span><span class="dir-copy"><strong>Grand Register</strong><span>Read about players, events, openings and ideas (A–Z Index).</span></span></button></li>
              <li><button class="dir-item" data-go="#/atlas"><span class="dir-icon" aria-hidden="true"><svg viewBox="0 0 32 32"><circle cx="16" cy="16" r="11" fill="none" stroke="#CFAD66" stroke-width="1.6"/><ellipse cx="16" cy="16" rx="5" ry="11" fill="none" stroke="#CFAD66" stroke-width="1.4"/><path d="M5 16h22M8 10.5h16M8 21.5h16" fill="none" stroke="#CFAD66" stroke-width="1.3"/></svg></span><span class="dir-copy"><strong>Long Diagonal</strong><span>Interactive map &amp; atlas of places that shaped chess history.</span></span></button></li>
              <li><button class="dir-item" data-go="#/timeline"><span class="dir-icon" aria-hidden="true"><svg viewBox="0 0 32 32"><path d="M6 16h20M11 11l-5 5 5 5M21 11l5 5-5 5" fill="none" stroke="#CFAD66" stroke-width="1.8" stroke-linecap="square"/></svg></span><span class="dir-copy"><strong>Tempo &amp; Time</strong><span>Travel through tournaments, eras and world events.</span></span></button></li>
              <li><button class="dir-item" data-go="#/games"><span class="dir-icon">PGN</span><span class="dir-copy"><strong>Open File</strong><span>Replay playable games and compare tournament results.</span></span></button></li>
              <li><button class="dir-item" data-go="#/library"><span class="dir-icon">§</span><span class="dir-copy"><strong>Rook &amp; Quill</strong><span>Browse the library, books, press clippings and sources.</span></span></button></li>
            </ul>
            <div class="featured-game-row" data-testid="home-featured-game">
              <div class="label">FEATURED GAME</div>
              <button class="dir-item" data-go="#/game/polgar-kasparov-moscow2002">
                <span class="dir-icon">PGN</span>
                <span class="dir-copy"><strong>Polgár – Kasparov, Moscow 2002</strong><span>Open the verified score in the Game Archive.</span></span>
              </button>
            </div>
            <p class="choose-line">Select a section above to begin.</p>
          </aside>
        </div>
        ${renderCabinetTeaser()}
      </section>`;
  }

  function renderCabinetTeaser() {
    const plates = CONTENT.plates || [];
    if (!plates.length) return "";
    return `<section class="cabinet-teaser" data-testid="home-cabinet-teaser">
      <div class="cabinet-teaser-copy">
        <div class="kicker">LEVEL 4 • TREASURY &amp; GALLERIES</div>
        <h2>Caïssa’s Cabinet</h2>
        <p>Inspect ${plates.length} cleared archival plates and chess artworks with interactive zoom and pan.</p>
      </div>
      <a class="tb-btn" href="#/cabinet" data-testid="open-cabinet">Open Caïssa’s Cabinet</a>
    </section>`;
  }

  function renderCabinetArtShelf() {
    const artEntries = [
      ["anguissola-the-chess-game-1555", "Sofonisba Anguissola — The Chess Game (1555)", "Renaissance", "Oil on canvas", false],
      ["lucas-van-leyden-the-chess-players-1508", "Lucas van Leyden — The Chess Players (1508)", "N. Renaissance", "Panel painting", false],
      ["daumier-the-chess-players-1863", "Honoré Daumier — The Chess Players (1863)", "Realism", "Painting", false],
      ["eakins-the-chess-players-1876", "Thomas Eakins — The Chess Players (1876)", "Am. Realism", "Oil on wood", false],
      ["duchamp-portrait-of-chess-players-1911", "Marcel Duchamp — Portrait of Chess Players (1911)", "Modernist · HOLD", "Rights HOLD", true],
      ["man-ray-modernist-chess-sets", "Man Ray — Modernist Chess Sets & Photography", "Modernist · HOLD", "Rights HOLD", true],
    ].filter(([slug]) => ARTICLES[slug]);
    if (!artEntries.length) return "";
    const links = artEntries
      .map(([slug, label, tag, eyebrow, isHold]) => `<a class="cabinet-art-link" href="#/article/${escapeHtml(slug)}" data-testid="cabinet-art-${escapeHtml(slug)}">
        <span class="cabinet-art-eyebrow">${isHold ? `<span class="cabinet-art-dot" aria-hidden="true"></span>` : ""}${escapeHtml(eyebrow)}</span>
        <span class="cabinet-art-title">${escapeHtml(label)}</span>
        <span class="entity-pill entity-pill-topic">${escapeHtml(tag)}</span>
      </a>`)
      .join("");
    return `<section class="cabinet-art-shelf" data-testid="cabinet-art-shelf">
      <h2>Chess in Art</h2>
      <p class="source-note">Six iconic depictions of chess from Renaissance painting to modernism. Modernist entries remain metadata &amp; original summary only under Clio rights HOLD.</p>
      <div class="cabinet-art-grid">${links}</div>
    </section>`;
  }

  function renderCabinet(restorePlateId) {
    setVolume("VOL. 01 • CAÏSSA’S CABINET");
    const plates = CONTENT.plates || [];
    if (!plates.length) {
      main.innerHTML = `<section class="paper-view" data-view="cabinet"><h1>Caïssa’s Cabinet</h1><p>No archival plates are bundled yet.</p></section>`;
      return;
    }
    if (!state.cabinet) {
      state.cabinet = { plateId: plates[0].id, zoom: 1, panX: 0, panY: 0, dragging: false, startX: 0, startY: 0, originX: 0, originY: 0 };
    }
    const active = plates.find((p) => p.id === state.cabinet.plateId) || plates[0];
    state.cabinet.plateId = active.id;
    setStatus(`Caïssa’s Cabinet  |  ${active.title || active.id}  •  Use +, −, wheel, or drag to inspect details.`);
    const thumbs = plates
      .map((p) => `<button type="button" class="cabinet-thumb${p.id === active.id ? " is-active" : ""}" data-cabinet-plate="${escapeHtml(p.id)}" data-testid="cabinet-thumb-${escapeHtml(p.id)}" aria-pressed="${p.id === active.id}">
        <img src="${escapeHtml(p.src || "")}" alt="${escapeHtml(p.title || p.id)}" />
        <span>${escapeHtml(p.title || p.id)}</span>
      </button>`)
      .join("");
    main.innerHTML = `<section class="paper-view cabinet-view" data-view="cabinet" data-testid="cabinet-view">
      <div class="view-head-row">
        <div>
          <div class="kicker">LEVEL 4 • TREASURY &amp; GALLERIES</div>
          <h1>Caïssa’s Cabinet</h1>
          <p>Cleared Metropolitan Museum of Art Open Access plates. Zoom and pan to examine historical craftsmanship up close.</p>
        </div>
        <div class="cabinet-zoom-controls" role="group" aria-label="Plate zoom controls">
          <button type="button" class="tb-btn" data-cabinet-zoom="out" data-testid="cabinet-zoom-out" aria-label="Zoom out"${state.cabinet.zoom <= 1 ? " disabled" : ""}>−</button>
          <span class="cabinet-zoom-readout" data-testid="cabinet-zoom-readout" role="status" aria-live="polite">${Math.round(state.cabinet.zoom * 100)}%</span>
          <button type="button" class="tb-btn" data-cabinet-zoom="in" data-testid="cabinet-zoom-in" aria-label="Zoom in"${state.cabinet.zoom >= 4 ? " disabled" : ""}>+</button>
          <button type="button" class="tb-btn" data-cabinet-zoom="reset" data-testid="cabinet-zoom-reset">Fit / 100%</button>
          <button type="button" class="tb-btn" data-open-lightbox data-plate-id="${escapeHtml(active.id)}" aria-haspopup="dialog" aria-controls="archival-lightbox">Fullscreen</button>
        </div>
      </div>
      <div class="cabinet-stage" id="cabinet-stage" data-testid="cabinet-stage" role="region" tabindex="0" aria-label="Zoomable archival plate viewer" aria-describedby="cabinet-viewer-hint">
        <img id="cabinet-image" data-testid="cabinet-image" src="${escapeHtml(active.src || "")}" alt="${escapeHtml(active.title || active.id)}" draggable="false" />
      </div>
      <div class="cabinet-stage-caption" id="cabinet-viewer-hint">Use +, −, 0, or arrow keys to zoom and pan. Drag when zoomed past 100%.</div>
      <div class="cabinet-meta">
        <h2>${escapeHtml(active.title || active.id)}</h2>
        <p>${escapeHtml(active.creator || "")}${active.date ? ` · ${escapeHtml(active.date)}` : ""}${active.accession_number ? ` · Accession ${escapeHtml(active.accession_number)}` : ""}</p>
        <p class="source-note">${escapeHtml(active.caption || "")}</p>
        <p class="source-note">${escapeHtml(active.credit_line || active.license || "CC0 / Open Access")}</p>
      </div>
      <div class="cabinet-thumbs" aria-label="Available plates">${thumbs}</div>
      ${renderCabinetArtShelf()}
    </section>`;

    const stageEl = $("#cabinet-stage");
    const imgEl = $("#cabinet-image");
    const readout = $("[data-testid='cabinet-zoom-readout']");
    const zoomOutBtn = $("[data-testid='cabinet-zoom-out']");
    const zoomInBtn = $("[data-testid='cabinet-zoom-in']");
    const applyCabinetTransform = () => {
      const z = state.cabinet.zoom;
      if (z <= 1) { state.cabinet.panX = 0; state.cabinet.panY = 0; }
      if (imgEl) {
        imgEl.style.transform = `translate(${state.cabinet.panX}px, ${state.cabinet.panY}px) scale(${z})`;
        imgEl.style.cursor = z > 1 ? (state.cabinet.dragging ? "grabbing" : "grab") : "zoom-in";
      }
      if (readout) readout.textContent = `${Math.round(z * 100)}%`;
      if (zoomOutBtn) zoomOutBtn.disabled = z <= 1;
      if (zoomInBtn) zoomInBtn.disabled = z >= 4;
    };
    const setCabZoom = (next) => {
      state.cabinet.zoom = Math.max(1, Math.min(4, Math.round(next * 100) / 100));
      applyCabinetTransform();
    };
    applyCabinetTransform();
    if (restorePlateId) {
      const targetThumb = main.querySelector(`[data-cabinet-plate="${CSS.escape ? CSS.escape(restorePlateId) : restorePlateId}"]`);
      if (targetThumb) targetThumb.focus();
    }
    main.querySelectorAll("[data-cabinet-plate]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextId = btn.dataset.cabinetPlate;
        state.cabinet.plateId = nextId;
        state.cabinet.zoom = 1;
        state.cabinet.panX = 0;
        state.cabinet.panY = 0;
        renderCabinet(nextId);
      });
    });
    main.querySelectorAll("[data-cabinet-zoom]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.dataset.cabinetZoom;
        if (act === "in") setCabZoom(state.cabinet.zoom + 0.5);
        else if (act === "out") setCabZoom(state.cabinet.zoom - 0.5);
        else setCabZoom(1);
      });
    });
    if (stageEl) {
      stageEl.addEventListener("wheel", (ev) => {
        ev.preventDefault();
        setCabZoom(state.cabinet.zoom + (ev.deltaY < 0 ? 0.25 : -0.25));
      }, { passive: false });
      stageEl.addEventListener("click", (ev) => {
        if (state.cabinet.moved) { state.cabinet.moved = false; return; }
        if (ev.target === imgEl && state.cabinet.zoom === 1) setCabZoom(2);
      });
      stageEl.addEventListener("pointerdown", (ev) => {
        if (state.cabinet.zoom <= 1) return;
        state.cabinet.dragging = true;
        state.cabinet.moved = false;
        state.cabinet.startX = ev.clientX;
        state.cabinet.startY = ev.clientY;
        state.cabinet.originX = state.cabinet.panX;
        state.cabinet.originY = state.cabinet.panY;
        applyCabinetTransform();
      });
      stageEl.addEventListener("pointermove", (ev) => {
        if (!state.cabinet.dragging) return;
        const dx = ev.clientX - state.cabinet.startX;
        const dy = ev.clientY - state.cabinet.startY;
        if (Math.abs(dx) > 4 || Math.abs(dy) > 4) state.cabinet.moved = true;
        state.cabinet.panX = state.cabinet.originX + dx;
        state.cabinet.panY = state.cabinet.originY + dy;
        applyCabinetTransform();
      });
      const stopDrag = () => { if (state.cabinet.dragging) { state.cabinet.dragging = false; applyCabinetTransform(); } };
      stageEl.addEventListener("pointerup", stopDrag);
      stageEl.addEventListener("pointerleave", stopDrag);
      stageEl.addEventListener("keydown", (ev) => {
        if (ev.key === "+" || ev.key === "=") { ev.preventDefault(); setCabZoom(state.cabinet.zoom + 0.5); }
        else if (ev.key === "-") { ev.preventDefault(); setCabZoom(state.cabinet.zoom - 0.5); }
        else if (ev.key === "0") { ev.preventDefault(); setCabZoom(1); }
        else if (state.cabinet.zoom > 1) {
          if (ev.key === "ArrowLeft") { ev.preventDefault(); state.cabinet.panX += 48; applyCabinetTransform(); }
          if (ev.key === "ArrowRight") { ev.preventDefault(); state.cabinet.panX -= 48; applyCabinetTransform(); }
          if (ev.key === "ArrowUp") { ev.preventDefault(); state.cabinet.panY += 48; applyCabinetTransform(); }
          if (ev.key === "ArrowDown") { ev.preventDefault(); state.cabinet.panY -= 48; applyCabinetTransform(); }
        }
      });
    }
  }

  function plateById(id) {
    return (CONTENT.plates || []).find((item) => item.id === id) || null;
  }

  function renderPlateCard(plate) {
    if (!plate) return "";
    return `<figure class="archival-plate" data-testid="plate-${escapeHtml(plate.id)}">
      <button type="button" class="plate-open" data-open-lightbox data-plate-id="${escapeHtml(plate.id)}" data-testid="view-plate-${escapeHtml(plate.id)}" aria-haspopup="dialog" aria-controls="archival-lightbox">
        <img src="${escapeHtml(plate.src)}" alt="${escapeHtml(plate.alt || plate.caption || plate.title)}" />
      </button>
      <figcaption>
        <strong>${escapeHtml(plate.title || plate.id)}</strong>
        <div>${escapeHtml(plate.creator || "")}${plate.date ? ` · ${escapeHtml(plate.date)}` : ""}</div>
        <div class="source-note">${escapeHtml(plate.caption || "")}</div>
        <button type="button" class="tb-btn" data-open-lightbox data-plate-id="${escapeHtml(plate.id)}" aria-haspopup="dialog" aria-controls="archival-lightbox">View plate</button>
      </figcaption>
    </figure>`;
  }

  function renderPlateGallery(context) {
    const plates = CONTENT.plates || [];
    if (!plates.length) return "";
    return `<section class="plate-gallery" data-testid="archival-plates" data-plate-context="${escapeHtml(context)}">
      <h2>Archival Plates</h2>
      <p>Cleared Metropolitan Museum of Art Open Access plates. Open a plate for the accession record, CC0 license, and credit line.</p>
      <div class="plate-grid">${plates.map(renderPlateCard).join("")}</div>
    </section>`;
  }

  function formatClock(seconds) {
    const total = Math.max(0, Math.floor(Number(seconds) || 0));
    const mins = Math.floor(total / 60);
    const secs = String(total % 60).padStart(2, "0");
    return `${mins}:${secs}`;
  }

  function currentListeningTrack() {
    const tracks = CONTENT.audio || [];
    return tracks.find((item) => item.id === state.listening.trackId) || tracks[0] || null;
  }

  function renderListeningStrip(context) {
    const tracks = CONTENT.audio || [];
    if (!tracks.length) return "";
    const track = currentListeningTrack() || tracks[0];
    const duration = Number(track.duration_seconds) || 0;
    return `<section class="listening-strip" data-testid="era-listening-strip" data-listening-context="${escapeHtml(context)}">
      <div class="listening-label">LISTENING PLATE · NEW YORK, 1914–1916</div>
      <p class="listening-caption" data-testid="listening-context-caption">Period atmosphere (1914–1916) — not a recording of the 1924 tournament or Hotel Alamac.</p>
      <p class="listening-track" data-testid="listening-track-title">${escapeHtml(track.title)} · ${escapeHtml(track.performer || "")} · ${escapeHtml(String(track.recording_year || ""))}</p>
      <div class="listening-controls">
        <button type="button" class="tb-btn listening-btn" data-listening-action="toggle" data-testid="listening-play" aria-label="${state.listening.playing ? "Pause" : "Play"} ${escapeHtml(track.title)}">${state.listening.playing ? "Pause" : "Play"}</button>
        <button type="button" class="tb-btn listening-btn" data-listening-action="primary" data-testid="listening-primary" aria-pressed="${track.role === "primary" ? "true" : "false"}">Castle's Lame Duck</button>
        <button type="button" class="tb-btn listening-btn" data-listening-action="alternate" data-testid="listening-alternate" aria-pressed="${track.role === "alternate" ? "true" : "false"}">Money Blues</button>
        <label class="listening-scrub">Scrub
          <input type="range" min="0" max="${Math.max(1, Math.floor(duration))}" step="1" value="0" data-testid="listening-scrub" aria-label="Seek recording" aria-valuetext="0 seconds of ${Math.floor(duration)} seconds" />
        </label>
        <span class="listening-time" data-testid="listening-time">0:00 / ${formatClock(duration)}</span>
        <button type="button" class="tb-btn listening-btn" data-listening-action="mute" data-testid="listening-mute" aria-pressed="false">Mute</button>
        <label class="listening-volume">Volume
          <input type="range" min="0" max="100" step="10" value="80" data-testid="listening-volume" aria-label="Volume" />
        </label>
      </div>
      <audio data-testid="listening-audio" preload="none" src="${escapeHtml(track.src)}"></audio>
      <div class="listening-live" data-testid="listening-status" aria-live="polite"></div>
      <details class="listening-notes">
        <summary data-testid="listening-notes">Program Notes &amp; Rights</summary>
        <p>${escapeHtml(track.attribution || "")}</p>
        <p>${escapeHtml(track.caption || "")}</p>
        <p>Composition: ${escapeHtml(track.composition_rights || "")}</p>
        <p>Sound recording: ${escapeHtml(track.recording_rights || "")}</p>
        <p>Source: ${escapeHtml(track.source_url || "")}</p>
        ${track.provenance_note ? `<p class="source-note">${escapeHtml(track.provenance_note)}</p>` : ""}
      </details>
    </section>`;
  }

  function stopListening() {
    const audio = document.querySelector("[data-testid=listening-audio]");
    if (audio) {
      audio.pause();
      audio.removeAttribute("src");
      audio.load();
    }
    state.listening.playing = false;
  }

  function announceListening(message) {
    const live = document.querySelector("[data-testid=listening-status]");
    if (live) live.textContent = message;
  }

  function bindListeningStrip() {
    const strip = document.querySelector("[data-testid=era-listening-strip]");
    const audio = document.querySelector("[data-testid=listening-audio]");
    if (!strip || !audio) return;
    audio.volume = 0.8;
    audio.addEventListener("play", () => {
      state.listening.playing = true;
      const track = currentListeningTrack();
      announceListening(`Playing: ${track ? track.title : "recording"}`);
      const button = strip.querySelector("[data-testid=listening-play]");
      if (button && track) {
        button.textContent = "Pause";
        button.setAttribute("aria-label", `Pause ${track.title}`);
      }
    });
    audio.addEventListener("pause", () => {
      if (audio.ended) return;
      state.listening.playing = false;
      announceListening("Paused");
      const button = strip.querySelector("[data-testid=listening-play]");
      const track = currentListeningTrack();
      if (button && track) {
        button.textContent = "Play";
        button.setAttribute("aria-label", `Play ${track.title}`);
      }
    });
    audio.addEventListener("ended", () => {
      state.listening.playing = false;
      announceListening("Ended");
    });
    audio.addEventListener("error", () => {
      announceListening("Recording unavailable in this build.");
    });
    audio.addEventListener("timeupdate", () => {
      const scrub = strip.querySelector("[data-testid=listening-scrub]");
      const time = strip.querySelector("[data-testid=listening-time]");
      const duration = audio.duration || Number((currentListeningTrack() || {}).duration_seconds) || 0;
      if (scrub) {
        scrub.max = String(Math.max(1, Math.floor(duration)));
        scrub.value = String(Math.floor(audio.currentTime || 0));
        scrub.setAttribute("aria-valuetext", `${Math.floor(audio.currentTime || 0)} seconds of ${Math.floor(duration)} seconds`);
      }
      if (time) time.textContent = `${formatClock(audio.currentTime)} / ${formatClock(duration)}`;
    });
  }

  function selectListeningTrack(role) {
    const tracks = CONTENT.audio || [];
    const next = tracks.find((item) => item.role === role) || tracks[0];
    if (!next) return;
    stopListening();
    state.listening.trackId = next.id;
    const route = currentRoute();
    render({ restoreScroll: true });
    announceListening(`Selected: ${next.title}`);
    void route;
  }

  function renderExLibrisSvg(article) {
    const kind = article.kind || "topic";
    const title = String(article.title || "");
    const words = title.replace(/[^A-Za-zÀ-ÿ0-9\s-]/g, " ").trim().split(/\s+/).filter(Boolean);
    const initials = kind === "person" && words.length >= 2
      ? `${words[0][0]}.${words[words.length - 1][0]}.`
      : (words[0] || "C").slice(0, 2).toUpperCase();
    const dates = escapeHtml((article.dates || article.born_died || "").replace(/^b\.\s*/i, "").slice(0, 22));
    const safeInitials = escapeHtml(initials);
    if (kind === "person") {
      return `<svg class="ex-libris-svg" viewBox="0 0 180 156" role="img" aria-label="Ex Libris bookplate for ${escapeHtml(title)}" data-testid="ex-libris-svg">
        <rect x="6" y="6" width="168" height="144" rx="3" fill="none" stroke="#cfad66" stroke-width="1.2" opacity="0.85"/>
        <rect x="11" y="11" width="158" height="134" rx="2" fill="none" stroke="#cfad66" stroke-width="0.6" opacity="0.5"/>
        <text x="90" y="29" text-anchor="middle" fill="#e6cc8a" font-size="8.5" letter-spacing="2.6" font-family="Georgia, serif">EX LIBRIS</text>
        <g transform="translate(90,68)" fill="#e6cc8a" opacity="0.88">
          <rect x="-2.2" y="-26" width="4.4" height="11" rx="0.8"/>
          <rect x="-6.5" y="-22.5" width="13" height="3.8" rx="0.8"/>
          <path d="M-12 -13 C-12 -17 -6 -19 0 -19 C6 -19 12 -17 12 -13 L8 2 L-8 2 Z"/>
          <rect x="-11" y="3" width="22" height="3.5" rx="1"/>
          <path d="M-14 8 L14 8 L17 16 L-17 16 Z"/>
        </g>
        <line x1="38" y1="95" x2="142" y2="95" stroke="#cfad66" stroke-width="0.7" opacity="0.55"/>
        <text x="90" y="115" text-anchor="middle" fill="#f4efe0" font-size="18" font-style="italic" font-family="Georgia, serif" letter-spacing="1.2">${safeInitials}</text>
        ${dates ? `<text x="90" y="132" text-anchor="middle" fill="#d5dee8" font-size="9" font-family="Georgia, serif" letter-spacing="0.8">${dates}</text>` : `<text x="90" y="132" text-anchor="middle" fill="#d5dee8" font-size="8.5" font-family="Georgia, serif" letter-spacing="1.4">CAÏSSA’S ALMANAC</text>`}
      </svg>`;
    }
    const plateCaption = kind === "event" ? "EVENT FOLIO" : "PLATE PENDING";
    return `<svg class="ex-libris-svg" viewBox="0 0 180 156" role="img" aria-label="Archival folio plate for ${escapeHtml(title)}" data-testid="ex-libris-svg">
      <rect x="6" y="6" width="168" height="144" rx="3" fill="none" stroke="#cfad66" stroke-width="1.2" opacity="0.85"/>
      <rect x="11" y="11" width="158" height="134" rx="2" fill="none" stroke="#cfad66" stroke-width="0.6" opacity="0.5"/>
      <text x="90" y="29" text-anchor="middle" fill="#e6cc8a" font-size="8.5" letter-spacing="2.4" font-family="Georgia, serif">EX LIBRIS • FOLIO</text>
      <g transform="translate(90,71)" fill="none" stroke="#e6cc8a" stroke-width="1.4" opacity="0.88">
        <rect x="-28" y="-22" width="56" height="40" rx="1.5"/>
        <rect x="-22" y="-16" width="44" height="28" rx="1" stroke-width="0.8" opacity="0.7"/>
        <path d="M-12 6 L-3 -4 L5 3 L12 -5 L16 6" stroke-width="1.1"/>
        <circle cx="-10" cy="-8" r="2.2" fill="#e6cc8a"/>
      </g>
      <line x1="38" y1="101" x2="142" y2="101" stroke="#cfad66" stroke-width="0.7" opacity="0.55"/>
      <text x="90" y="121" text-anchor="middle" fill="#f4efe0" font-size="11" font-style="italic" font-family="Georgia, serif" letter-spacing="1.2">${plateCaption}</text>
      <text x="90" y="135" text-anchor="middle" fill="#d5dee8" font-size="8" font-family="Georgia, serif" letter-spacing="1.3">RIGHTS REVIEW</text>
    </svg>`;
  }

  async function renderArticle(slug) {
    const article = ARTICLES[slug];
    if (!article) {
      await renderStub(slug);
      return;
    }
    setVolume(article.kind === "event" ? "VOL. 01 • ENCYCLOPEDIA" : "VOL. 01 • ENCYCLOPEDIA");
    setStatus(`Article  •  ${article.title}  |  Games and citations are linked in this local edition.`);
    const pressItems = pressCoverageForSlug(slug);
    const tocSections = pressItems.length
      ? [...article.sections, { id: "contemporary-press", heading: "Contemporary & Press Coverage" }]
      : article.sections;
    const contents = tocSections
      .map((section, index) => {
        const num = String(index + 1).padStart(2, "0");
        return `<li><a href="#/article/${slug}" data-scroll="${section.id}" data-testid="toc-${section.id}"><span>${num}</span> ${escapeHtml(section.heading)}</a></li>`;
      })
      .join("");
    const sections = article.sections
      .map((section) => `<section id="${section.id}"><h2>${escapeHtml(section.heading)}</h2>${section.html}</section>`)
      .join("");
    const related = article.related
      .map(([label, href]) => `<a href="${href}">${label} ↗</a>`)
      .join("");
    main.innerHTML = `
      <article class="article-view" data-view="article" data-article="${slug}">
        <div class="crumb-row" data-testid="article-utility-strip">
          <div>
            <nav class="article-context" data-testid="article-context" aria-label="Article location">
              <a href="#/index">A–Z Index</a>
              <span aria-hidden="true"> / </span>
              <span aria-current="page">${escapeHtml(article.title)}</span>
            </nav>
            <div>${article.crumb}</div>
          </div>
          <nav class="az-strip" aria-label="A to Z">${"ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("").map((ch) => `<a href="#/index?letter=${ch}" data-testid="az-${ch}">${ch}</a>`).join("")}</nav>
        </div>
        <h1 class="article-title">${article.title}</h1>
        <p class="article-deck">${article.deck}</p>
        ${article.completeness === "unverified" ? `<div class="draft-notice" data-testid="draft-notice">Staged research draft &middot; Source pages pending direct verification.</div>` : completenessFlag(article.completeness)}
        <hr class="gold-rule" />
        <div class="article-grid">
          <figure class="portrait-block">
            ${article.image && article.image.src ? `<button type="button" class="portrait-open" data-testid="portrait-open" data-open-lightbox aria-haspopup="dialog" aria-controls="archival-lightbox">
              <img src="${article.image.src}" alt="${article.image.alt}" />
            </button>
            <figcaption>
              <div>${escapeHtml(article.image.caption || "")}</div>
              <div>${escapeHtml(article.image.credit || "")}</div>
              ${article.image.license ? `<div class="source-note">${escapeHtml(article.image.license)}</div>` : ""}
              ${article.image.sourceUrl && !(article.image.credit || "").includes(article.image.sourceUrl) && !(article.image.caption || "").includes(article.image.sourceUrl) ? `<div class="source-note">${escapeHtml(article.image.sourceUrl)}</div>` : ""}
              ${article.image.locAdvisory && !(article.image.credit || "").includes(article.image.locAdvisory) && !(article.image.caption || "").includes(article.image.locAdvisory) ? `<div class="source-note" data-testid="loc-advisory">${escapeHtml(article.image.locAdvisory)}</div>` : ""}
              <div><button type="button" class="image-record-btn" data-testid="image-record" data-open-lightbox aria-haspopup="dialog" aria-controls="archival-lightbox">Image record</button></div>
            </figcaption>` : `<div class="portrait-placeholder has-ex-libris" data-testid="portrait-placeholder">
              ${renderExLibrisSvg(article)}
              <div class="portrait-placeholder-label">${article.kind === "event" ? "Archival photograph<br />pending rights verification" : article.kind === "topic" ? "Archival photograph or illustration<br />pending rights verification" : "Portrait pending<br />rights verification"}</div>
            </div>
            <figcaption><div class="source-note">${article.kind === "event" ? "No archival photograph is bundled until item-level rights are cleared." : article.kind === "topic" ? "No archival image is bundled until item-level rights are cleared." : "No portrait is bundled until item-level rights are cleared."}</div></figcaption>`}
          </figure>
          <div class="article-body">
            ${sections}
            ${slug === "new-york-1924" ? renderListeningStrip("new-york-1924") : ""}
            ${slug === "new-york-1924" ? renderPlateCard(plateById("ART-06")) : ""}
            ${renderMeanwhile(article.worldNoteIds)}
            ${renderArticlePressCoverage(slug, pressItems)}
            <div class="citation-block">
              <strong>Sources &amp; credits</strong>
              <p>${escapeHtml(article.sourceLine || "")}</p>
              ${article.image && article.image.credit ? `<p>${escapeHtml(article.image.credit)}</p>` : ""}
            </div>
          </div>
          <aside class="contents-box" data-testid="article-contents">
            <h2>ARTICLE CONTENTS</h2>
            <ol>${contents}</ol>
            <div class="ref-tools">
              <div class="label">REFERENCE TOOLS</div>
              <div class="row">
                <a class="ref-link" href="${article.gamesHref}" data-testid="go-to-games">Go to games</a>
                <a class="ref-link" href="#/timeline" data-testid="open-timeline">Open timeline</a>
              </div>
              <div class="source-note">${article.sourceLine}</div>
            </div>
          </aside>
        </div>
        <div class="related-bar">
          <div class="label">RELATED SUBJECTS</div>
          <div class="links">${related}</div>
        </div>
        ${renderCrossLinks({
          entity_id: article.entityId,
          kind: article.kind,
          related_ids: article.relatedIds,
          source_ids: article.sourceIds,
        })}
      </article>`;
        bindArticleChrome();
    bindListeningStrip();
    await attachCollectionSections({ slug, kind: article.kind, entityId: article.entityId });
  }

  function unbindArticleChrome() {
    if (state.articleSpy) {
      main.removeEventListener("scroll", state.articleSpy);
      state.articleSpy = null;
    }
  }

  function bindArticleChrome() {
    unbindArticleChrome();
    const sections = [...document.querySelectorAll(".article-body section[id]")];
    const links = [...document.querySelectorAll(".contents-box a[data-scroll]")];
    if (!sections.length || !links.length) return;
    const update = () => {
      const marker = main.getBoundingClientRect().top + 36;
      let current = sections[0];
      sections.forEach((section) => {
        if (section.getBoundingClientRect().top <= marker) current = section;
      });
      if (main.scrollTop + main.clientHeight >= main.scrollHeight - 6) {
        current = sections[sections.length - 1];
      }
      links.forEach((link) => {
        const active = Boolean(current && link.dataset.scroll === current.id);
        link.classList.toggle("is-active", active);
        if (active) link.setAttribute("aria-current", "true");
        else link.removeAttribute("aria-current");
      });
    };
    state.articleSpy = update;
    main.addEventListener("scroll", update);
    update();
  }

  function lightboxRoot() {
    return $("#archival-lightbox");
  }

  function lightboxFocusable() {
    const card = lightboxRoot().querySelector(".lightbox-card");
    if (!card) return [];
    return [...card.querySelectorAll("a[href], button:not([disabled]), [tabindex]:not([tabindex='-1'])")];
  }

  function setLightboxBackgroundInert(inert) {
    ["#app", ".skip-link", "#shortcut-help", "#citation-popover", "#restore-confirm", "#pgn-import-dialog"].forEach((selector) => {
      document.querySelectorAll(selector).forEach((node) => {
        if (inert) node.setAttribute("inert", "");
        else node.removeAttribute("inert");
      });
    });
  }

  function applyLightboxTransform() {
    const root = lightboxRoot();
    const viewport = root.querySelector(".lightbox-viewport");
    const img = root.querySelector(".lightbox-viewport img");
    const readout = root.querySelector("[data-testid=lightbox-zoom-level]");
    if (!viewport || !img) return;
    const zoom = Math.max(1, Math.min(4, state.lightbox.zoom || 1));
    state.lightbox.zoom = zoom;
    const maxPan = zoom > 1 ? Math.round((zoom - 1) * 420) : 0;
    state.lightbox.panX = zoom > 1 ? Math.max(-maxPan, Math.min(maxPan, state.lightbox.panX || 0)) : 0;
    state.lightbox.panY = zoom > 1 ? Math.max(-maxPan, Math.min(maxPan, state.lightbox.panY || 0)) : 0;
    img.style.transform = `translate(${state.lightbox.panX}px, ${state.lightbox.panY}px) scale(${zoom})`;
    viewport.classList.toggle("is-zoomed", zoom > 1);
    viewport.classList.toggle("is-dragging", Boolean(state.lightbox.dragging && zoom > 1));
    if (readout) readout.textContent = `${Math.round(zoom * 100)}%`;
  }

  function setLightboxZoom(nextZoom) {
    state.lightbox.zoom = Math.max(1, Math.min(4, Number(nextZoom) || 1));
    if (state.lightbox.zoom <= 1) {
      state.lightbox.panX = 0;
      state.lightbox.panY = 0;
    }
    applyLightboxTransform();
  }

  function panLightboxBy(dx, dy) {
    if (!state.lightbox.open || state.lightbox.zoom <= 1) return;
    state.lightbox.panX += dx;
    state.lightbox.panY += dy;
    applyLightboxTransform();
  }

  function bindLightboxInteractions(card) {
    const viewport = card.querySelector(".lightbox-viewport");
    card.querySelectorAll("[data-lightbox-zoom]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mode = btn.dataset.lightboxZoom;
        if (mode === "in") setLightboxZoom(state.lightbox.zoom + 0.25);
        else if (mode === "out") setLightboxZoom(state.lightbox.zoom - 0.25);
        else setLightboxZoom(1);
      });
    });
    if (!viewport) return;
    viewport.addEventListener(
      "wheel",
      (event) => {
        event.preventDefault();
        const delta = event.deltaY < 0 ? 0.25 : -0.25;
        setLightboxZoom(state.lightbox.zoom + delta);
      },
      { passive: false }
    );
    viewport.addEventListener("pointerdown", (event) => {
      if (state.lightbox.zoom <= 1) return;
      state.lightbox.dragging = true;
      state.lightbox.dragStartX = event.clientX;
      state.lightbox.dragStartY = event.clientY;
      state.lightbox.originPanX = state.lightbox.panX;
      state.lightbox.originPanY = state.lightbox.panY;
      if (viewport.setPointerCapture) viewport.setPointerCapture(event.pointerId);
      applyLightboxTransform();
    });
    viewport.addEventListener("pointermove", (event) => {
      if (!state.lightbox.dragging) return;
      state.lightbox.panX = state.lightbox.originPanX + (event.clientX - state.lightbox.dragStartX);
      state.lightbox.panY = state.lightbox.originPanY + (event.clientY - state.lightbox.dragStartY);
      applyLightboxTransform();
    });
    const endDrag = () => {
      if (!state.lightbox.dragging) return;
      state.lightbox.dragging = false;
      applyLightboxTransform();
    };
    viewport.addEventListener("pointerup", endDrag);
    viewport.addEventListener("pointercancel", endDrag);
  }

  function closeArchivalLightbox(restoreFocus = true) {
    const root = lightboxRoot();
    const trigger = state.lightbox.trigger;
    root.hidden = true;
    root.querySelector(".lightbox-card").innerHTML = "";
    setLightboxBackgroundInert(false);
    state.lightbox.open = false;
    state.lightbox.trigger = null;
    state.lightbox.zoom = 1;
    state.lightbox.panX = 0;
    state.lightbox.panY = 0;
    state.lightbox.dragging = false;
    if (restoreFocus && trigger && document.contains(trigger)) trigger.focus();
  }

  function openArchivalLightbox(trigger) {
    const plate = trigger && trigger.dataset.plateId ? plateById(trigger.dataset.plateId) : null;
    const article = ARTICLES[(parseRoute(currentRoute()).parts[1] || "")];
    if (!plate && (!article || !article.image)) return;
    closeCitationPopover(false);
    closeHistoryMenu(false);
    closeTypeahead();
    const image = plate
      ? {
          id: plate.id,
          src: plate.src,
          alt: plate.alt || plate.caption,
          title: plate.title || plate.id,
          caption: plate.caption || plate.title,
          credit: plate.credit,
          creator: plate.creator,
          archive: plate.institution,
          license: plate.license,
          date: plate.date,
          accession: plate.accession,
          sourceUrl: plate.source_url,
          museum: plate.museum_no_endorsement,
        }
      : {
          ...article.image,
          title: article.image.alt || article.title || "Archival photograph",
        };
    const card = lightboxRoot().querySelector(".lightbox-card");
    card.innerHTML = `
      <div class="lightbox-head">
        <h2 id="lightbox-title">${escapeHtml(image.title || "Archival plate")}</h2>
        <div class="lightbox-controls" role="group" aria-label="Image zoom controls">
          <button type="button" class="tb-btn" data-lightbox-zoom="out" data-testid="lightbox-zoom-out" aria-label="Zoom out">&minus;</button>
          <span class="lightbox-zoom-level" data-testid="lightbox-zoom-level" aria-live="polite">100%</span>
          <button type="button" class="tb-btn" data-lightbox-zoom="in" data-testid="lightbox-zoom-in" aria-label="Zoom in">+</button>
          <button type="button" class="tb-btn" data-lightbox-zoom="reset" data-testid="lightbox-zoom-reset">Fit</button>
        </div>
        <button type="button" class="tb-btn" data-testid="lightbox-close" data-close-lightbox>Close</button>
      </div>
      <div class="lightbox-viewport" data-testid="lightbox-viewport" tabindex="0" aria-label="Zoomable archival image. Use plus, minus, zero, or arrow keys when zoomed.">
        <img src="${escapeHtml(image.src)}" alt="${escapeHtml(image.alt || image.caption || "Archival plate")}" draggable="false" />
      </div>
      ${image.caption ? `<p class="lightbox-caption" data-testid="lightbox-caption">${escapeHtml(image.caption)}</p>` : ""}
      <dl class="lightbox-meta" data-testid="lightbox-provenance">
        <div><dt>Creator</dt><dd>${escapeHtml(image.creator || "Creator pending")}</dd></div>
        <div><dt>Archive</dt><dd>${escapeHtml(image.archive || "Archive pending")}</dd></div>
        <div><dt>License</dt><dd>${escapeHtml(image.license || "License pending")}</dd></div>
        <div><dt>Date</dt><dd>${escapeHtml(image.date || "Date pending")}</dd></div>
        ${image.accession ? `<div class="span-2"><dt>Accession</dt><dd>${escapeHtml(image.accession)}</dd></div>` : ""}
        <div class="span-2"><dt>Provenance</dt><dd>${escapeHtml(image.credit || "Provenance pending")}${image.id ? ` · ${escapeHtml(image.id)}` : ""}</dd></div>
        ${image.sourceUrl ? `<div class="span-2"><dt>Source</dt><dd>${escapeHtml(image.sourceUrl)}</dd></div>` : ""}
        ${image.locAdvisory ? `<div class="span-2"><dt>Library of Congress notice</dt><dd>${escapeHtml(image.locAdvisory)}</dd></div>` : ""}
        ${image.museum ? `<div class="span-2"><dt>Museum notice</dt><dd>The Metropolitan Museum of Art does not endorse Caïssa’s Almanac. The plate is shown under the museum's CC0 Open Access policy.</dd></div>` : ""}
      </dl>
      ${image.source ? `<p class="lightbox-source"><a href="${escapeHtml(image.source)}" data-testid="lightbox-source-link">Open full image record</a></p>` : ""}
    `;
    state.lightbox.open = true;
    state.lightbox.trigger = trigger;
    state.lightbox.zoom = 1;
    state.lightbox.panX = 0;
    state.lightbox.panY = 0;
    state.lightbox.dragging = false;
    setLightboxBackgroundInert(true);
    lightboxRoot().hidden = false;
    bindLightboxInteractions(card);
    applyLightboxTransform();
    const closeBtn = card.querySelector("[data-close-lightbox]");
    if (closeBtn) closeBtn.focus();
  }

  function trapLightboxFocus(event) {
    if (!state.lightbox.open || event.key !== "Tab") return;
    const items = lightboxFocusable();
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (!items.includes(active)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
      return;
    }
    if (event.shiftKey && active === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  async function renderStub(slug) {
    const stub = STUBS[slug];
    setVolume("VOL. 01 • ENCYCLOPEDIA");
    if (!stub) {
      setStatus("Article not found.");
      main.innerHTML = `<section class="paper-view"><h1>Article not found</h1><p>No encyclopedia entry exists for this route.</p></section>`;
      return;
    }
    setStatus(`Article  •  ${stub.title}  |  Stub entry.`);
    const cites = (stub.citations || []).map((id) => cite(id)).join(" ");
    const kind = kindFromEntityId(stub.entity_id);
    const stubArticle = {
      entity_id: stub.entity_id,
      kind,
      related_ids: ((CONTENT.entities[stub.entity_id] || {}).related_ids) || [],
      source_ids: stub.citations || [],
    };
    const games = ["person", "event", "opening"].includes(kind) ? gamesForEntity(stub.entity_id, kind) : [];
    main.innerHTML = `
      <article class="article-view" data-view="article" data-article="${slug}">
        <div class="crumb-row"><div>ENCYCLOPEDIA / STUB</div></div>
        <h1 class="article-title">${escapeHtml(stub.title)}</h1>
        <p class="article-deck">${escapeHtml(stub.deck)}</p>
        ${completenessFlag(stub.completeness)}
        <p>This short stub keeps internal links from dead-ending. A fuller sourced article is still being prepared.${cites ? ` ${cites}` : ""}</p>
        ${games.length ? `<section id="selected-games"><h2>Selected games</h2>${renderLinkedGameCards(games)}</section>` : ""}
        ${renderArticlePressCoverage(slug)}
        ${renderCrossLinks(stubArticle)}
        <p><a href="#/index">Return to the A–Z Index</a></p>
      </article>`;
    await attachCollectionSections({ slug, kind, entityId: stub.entity_id });
  }

  function getViewMode(screen) {
    return (state.viewModes && state.viewModes[screen]) === "list" ? "list" : "cards";
  }

  function setViewMode(screen, mode) {
    const clean = mode === "list" ? "list" : "cards";
    if (!state.viewModes) state.viewModes = {};
    state.viewModes[screen] = clean;
    try { localStorage.setItem(`chessopedia-view-${screen}`, clean); } catch (_) {}
  }

  function renderViewToggle(screen, labels = ["Cards", "List"]) {
    const active = getViewMode(screen);
    return `<div class="view-toggle" role="group" aria-label="Display mode" data-testid="view-toggle-${escapeHtml(screen)}">
      <button type="button" class="tb-btn view-toggle-btn${active === "cards" ? " is-active" : ""}" data-view-toggle-screen="${escapeHtml(screen)}" data-view-toggle-mode="cards" data-testid="view-toggle-${escapeHtml(screen)}-cards" aria-pressed="${active === "cards"}">${escapeHtml(labels[0])}</button>
      <button type="button" class="tb-btn view-toggle-btn${active === "list" ? " is-active" : ""}" data-view-toggle-screen="${escapeHtml(screen)}" data-view-toggle-mode="list" data-testid="view-toggle-${escapeHtml(screen)}-list" aria-pressed="${active === "list"}">${escapeHtml(labels[1])}</button>
    </div>`;
  }

  function yearToPercent(year, start) {
    return Math.max(4, Math.min(96, ((year - start) / 40) * 92 + 4));
  }

  function timelineEraMatch(year) {
    if (state.timelineEra === "origins") return year < 1900;
    if (state.timelineEra === "1900-1945") return year >= 1900 && year <= 1945;
    if (state.timelineEra === "1946-1999") return year >= 1946 && year <= 1999;
    if (state.timelineEra === "2000-2026") return year >= 2000 && year <= 2026;
    if (state.timelineEra === "1900s") return year >= 1900 && year <= 1909;
    if (state.timelineEra === "1910s") return year >= 1910 && year <= 1919;
    if (state.timelineEra === "1920s") return year >= 1920 && year <= 1929;
    if (state.timelineEra === "1930s") return year >= 1930 && year <= 1939;
    return true;
  }

  function timelineCategoryMatch(item) {
    if (state.timelineCategory === "article") return String(item.article_route || "").startsWith("#/article/");
    return true;
  }

  function timelineNotes(selected, start, end) {
    const notes = Object.values(CONTENT.world_notes || {});
    const selectedId = selected && selected.entity_id;
    const matched = notes.filter((note) => (note.entity_ids || []).includes(selectedId));
    if (matched.length) return matched;
    return notes.filter((note) => {
      const year = Number(String((note.date && note.date.start_iso) || "").slice(0, 4));
      return Number.isFinite(year) && year >= start && year <= end;
    });
  }

  function renderTimeline() {
    setVolume("VOL. 01 • CHRONOLOGY");
    const mode = getViewMode("timeline");
    const isOriginsAxis = state.timelineEra === "origins";
    const isAllErasAxis = state.timelineEra === "all";
    const isEvenAxis = isOriginsAxis || isAllErasAxis;
    const start = state.timelineYearStart;
    const end = start + 40;
    const eraFiltered = TIMELINE_EVENTS.filter(
      (item) => timelineEraMatch(item.year) && timelineCategoryMatch(item)
    ).sort((a, b) => a.year - b.year || a.id.localeCompare(b.id));
    const visible = mode === "list" || isEvenAxis
      ? eraFiltered
      : eraFiltered.filter((item) => item.year >= start && item.year <= end);
    const selected =
      visible.find((item) => item.id === state.selectedEvent) ||
      visible[0] ||
      (mode === "list" ? eraFiltered[0] : null) ||
      null;
    setStatus(
      selected
        ? `Tempo & Time  |  ${eraFiltered.length} matching milestones  •  Selected: ${selected.label}`
        : `Tempo & Time  |  0 matching milestones in this window and filter.`
    );
    const yearMarks = [];
    const gridlines = [];
    const eraBands = [];
    const evenLeft = (idx, total) => (total > 1 ? 7 + (idx / (total - 1)) * 86 : 50);
    if (isEvenAxis) {
      let lastEra = "";
      visible.forEach((item, idx) => {
        const pct = evenLeft(idx, visible.length);
        const yrLbl = item.year < 1000 ? `c. ${item.year}` : String(item.year);
        yearMarks.push(`<span class="origins-year-tick" style="position:absolute;left:${pct}%;transform:translateX(-50%)">${yrLbl}</span>`);
        gridlines.push(`<span class="track-gridline" style="left:${pct}%" data-testid="timeline-grid-${item.year}"></span>`);
        if (isAllErasAxis && item.era && item.era !== lastEra) {
          lastEra = item.era;
          const eraTitle = item.era === "origins" ? "PRE-1900" : String(item.era).replace("-", "–").toUpperCase();
          eraBands.push(`<span class="timeline-era-band" style="left:${Math.max(0.5, pct - 1.2)}%">${escapeHtml(eraTitle)}</span>`);
        }
      });
    } else {
      for (let year = start; year <= end; year += 5) {
        yearMarks.push(`<span>${year}</span>`);
        gridlines.push(`<span class="track-gridline" style="left:${yearToPercent(year, start)}%" data-testid="timeline-grid-${year}"></span>`);
      }
    }
    // Kit [TM-01] + Sara 0.5.9 polish: wider staggered vertical lanes with year ticks moved cleanly below the axis
    const laneLastPct = { top: [-999, -999, -999], bottom: [-999, -999, -999] };
    const topLanes = ["34%", "20%", "6%"];
    const bottomLanes = ["57%", "71%", "85%"];
    const markers = [...visible]
      .sort((a, b) => a.year - b.year || a.id.localeCompare(b.id))
      .map((item, idx, arr) => {
        const left = isEvenAxis ? evenLeft(idx, arr.length) : yearToPercent(item.year, start);
        const side = isEvenAxis ? (idx % 2 === 0 ? "top" : "bottom") : (item.place === "above" ? "top" : "bottom");
        const minGap = isAllErasAxis ? 5.5 : Math.max(13, Math.min(24, String(item.label || "").length * 0.92));
        let laneIdx = laneLastPct[side].findIndex((prev) => left - prev >= minGap);
        if (laneIdx === -1) {
          laneIdx = laneLastPct[side].reduce((best, val, idx2, arr2) => (val < arr2[best] ? idx2 : best), 0);
        }
        laneLastPct[side][laneIdx] = left;
        const top = side === "top" ? topLanes[laneIdx] : bottomLanes[laneIdx];
        const selectedClass = selected && item.id === selected.id ? " is-selected" : "";
        return `<button class="marker marker-stagger marker-${side}${selectedClass}" style="left:${left}%;top:${top}" data-event="${escapeHtml(item.id)}" data-testid="marker-${escapeHtml(item.id)}">
          <span class="dot" aria-hidden="true"></span><span class="marker-label">${escapeHtml(item.label)}</span>
        </button>`;
      })
      .join("");
    const showNy = selected && selected.id === "new-york-1924";
    const hasArticle = selected && String(selected.article_route || "").startsWith("#/article/");
    const panel = showNy
      ? `<section class="event-panel" data-testid="event-panel">
          <figure>
            <img src="/assets/im-01-tartakower-edward-lasker.jpg" alt="Savielly Tartakower and Edward Lasker" />
            <figcaption class="credit-line" style="color:#3a4a5a">Unknown photographer • Bain News Service / Library of Congress • PD-US</figcaption>
          </figure>
          <div>
            <div class="kicker" style="color:#3f5d78">MARCH 16 – APRIL 18, 1924</div>
            <h2>New York 1924</h2>
            <p>Hotel Alamac • Manhattan, New York</p>
            <p>Eleven masters played a double round-robin. Emanuel Lasker won with 16 points from 20 games, ahead of Capablanca and Alekhine.</p>
            <div class="event-actions">
              <a class="tb-btn" href="#/article/new-york-1924" data-testid="read-event-article">Read event article</a>
              <a class="tb-btn" href="#/article/new-york-1924" data-scroll="standings">View standings</a>
              <a class="tb-btn" href="#/game/reti-capablanca-ny1924">Replay games</a>
            </div>
          </div>
        </section>`
      : selected && hasArticle
        ? `<section class="event-panel" data-testid="event-panel">
            <div class="event-panel-year">${escapeHtml(String(selected.year < 1000 ? `c. ${selected.year}` : selected.year))}</div>
            <div>
              <div class="kicker" style="color:#3f5d78">${escapeHtml(String(selected.era || "CHRONOLOGY").toUpperCase())}</div>
              <h2>${escapeHtml(selected.label)}</h2>
              <p>Compiled Caïssa’s Almanac milestone linked directly to its full encyclopedia entry.</p>
              <div class="event-actions">
                <a class="tb-btn" href="${escapeHtml(selected.article_route)}" data-testid="read-event-article">Read article</a>
                <button class="tb-btn" data-event="new-york-1924">Return to New York 1924</button>
              </div>
            </div>
          </section>`
        : `<section class="event-panel" data-testid="event-panel">
            <div></div>
            <div>
              <h2>${escapeHtml(selected ? selected.label : "No matching milestones")}</h2>
              <p>${selected ? "Timeline marker. A sourced event article for this stop is still being prepared." : "No milestones match the active era, category, and display window. Try another era or switch to List view."}</p>
              ${selected ? `<div class="stub-flag">UNVERIFIED / INCOMPLETE</div>` : ""}
              <div class="event-actions">
                <button type="button" class="tb-btn" data-timeline-era="all">Show all eras</button>
              </div>
            </div>
          </section>`;
    const eraButtons = [
      ["all", "All eras"],
      ["origins", "Pre-1900"],
      ["1900-1945", "1900–1945"],
      ["1946-1999", "1946–1999"],
      ["2000-2026", "2000–2026"],
    ]
      .map(
        ([value, label]) =>
          `<button type="button" class="tb-btn" data-timeline-era="${value}" data-testid="timeline-era-${value}" aria-pressed="${state.timelineEra === value}">${label}</button>`
      )
      .join("");
    const categoryButtons = [
      ["all", "All events"],
      ["article", "With article"],
      ["world", "World notes"],
    ]
      .map(
        ([value, label]) =>
          `<button type="button" class="tb-btn" data-timeline-category="${value}" data-testid="timeline-category-${value}" aria-pressed="${state.timelineCategory === value}">${label}</button>`
      )
      .join("");
    const listViewHtml = `<div class="timeline-list" data-testid="timeline-list">
      ${eraFiltered.map((item) => {
        const hasArt = String(item.article_route || "").startsWith("#/article/");
        const selCls = selected && item.id === selected.id ? " is-selected" : "";
        return `<div class="timeline-list-row${selCls}">
          <span class="tl-year">${escapeHtml(item.year < 1000 ? `c. ${item.year}` : String(item.year))}</span>
          <span class="tl-era">${escapeHtml(item.era || "1900-1945")}</span>
          <span class="tl-label">${hasArt ? `<a href="${escapeHtml(item.article_route)}">${escapeHtml(item.label)}</a>` : `<button type="button" class="link-btn" data-event="${escapeHtml(item.id)}">${escapeHtml(item.label)}</button>`}</span>
          <span class="tl-status">${hasArt ? `<a class="tb-btn" href="${escapeHtml(item.article_route)}">Open</a>` : `<span class="source-note">Marker</span>`}</span>
        </div>`;
      }).join("") || `<p class="empty-note">No milestones match the selected era and filter.</p>`}
    </div>`;
    const notes = selected ? timelineNotes(selected, start, end) : [];
    const meanwhile =
      state.timelineCategory === "article" || !selected
        ? ""
        : notes.length
          ? renderMeanwhileCards(notes, "timeline-meanwhile-cards")
          : `<section class="meanwhile-section" data-testid="timeline-meanwhile-cards"><h2>Meanwhile, in the World…</h2><p class="source-note">No sourced world-history notes are linked to this milestone yet. (Tip: select 1924 New York for 5 rich cards.)</p></section>`;
    main.innerHTML = `
      <section class="timeline-view paper-view" data-view="timeline">
        <div class="timeline-head">
          <div>
            <div class="kicker">THE TIME MACHINE</div>
            <h1>Step through chess history</h1>
            <p class="deck">Explore from c. 600 CE to 2026. Open an event. Follow its people and games.</p>
          </div>
          <div class="period-box">
            <div class="label">${isAllErasAxis ? "FULL-SPAN TIMELINE (SCROLL →)" : isOriginsAxis ? "NON-LINEAR ORIGINS AXIS" : "DISPLAY PERIOD"}</div>
            <div class="row">
              <button class="tb-btn" id="period-prev"${isOriginsAxis || isAllErasAxis ? " disabled" : ""}>${isAllErasAxis ? "c. 600" : isOriginsAxis ? "c. 600" : `&lt; ${start}`}</button>
              <button class="tb-btn" id="period-next"${isAllErasAxis ? ` aria-label="Jump to 2026"` : ""}>${isAllErasAxis ? "2026" : isOriginsAxis ? "1900 &gt;" : `${end} &gt;`}</button>
            </div>
          </div>
        </div>
        <div class="timeline-filters" data-testid="timeline-filters">
          <div class="filter-group" role="group" aria-label="Era filters">${eraButtons}</div>
          <div class="filter-group" role="group" aria-label="Category filters">${categoryButtons}</div>
          ${renderViewToggle("timeline", ["Timeline", "List"])}
        </div>
        ${mode === "list"
          ? listViewHtml
          : isAllErasAxis
            ? `<div class="track-scroll-wrap" data-testid="timeline-all-eras-scroll"><div class="track is-all-eras-axis" style="width:${Math.max(100, visible.length * 10.5)}rem;min-width:100%" aria-label="Full chess chronology c. 600 CE to 2026" data-testid="timeline-track">
                <div class="era-bands-row">${eraBands.join("")}</div>
                <div class="track-grid" aria-hidden="true">${gridlines.join("")}</div>
                <div class="track-line"></div>
                ${markers}
                <div class="year-row year-row-bottom is-origins-years">${yearMarks.join("")}</div>
              </div></div>`
            : `<div class="track${isOriginsAxis ? " is-origins-axis" : ""}" aria-label="Chess chronology" data-testid="timeline-track">
                <div class="track-grid" aria-hidden="true">${gridlines.join("")}</div>
                <div class="track-line"></div>
                ${markers}
                <div class="year-row year-row-bottom${isOriginsAxis ? " is-origins-years" : ""}">${yearMarks.join("")}</div>
              </div>`}
        ${meanwhile}
        ${panel}
      </section>`;
  }

  const START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
  const PIECE_FILE = {
    K: "wk", Q: "wq", R: "wr", B: "wb", N: "wn", P: "wp",
    k: "bk", q: "bq", r: "br", b: "bb", n: "bn", p: "bp",
  };
  const BOARD_THEMES = ["slate", "walnut", "green", "contrast"];
  const PIECE_SETS = ["classic", "bold", "editorial"];
  const BOARD_MIN = 280;
  const BOARD_MAX = 640;
  const BOARD_PRESETS = { s: 320, m: 420, l: 560 };
  const BOARD_DEFAULT = 328;

  function persistBoardPrefs() {
    localStorage.setItem("chessopedia-board-theme", state.board.theme);
    localStorage.setItem("chessopedia-piece-set", state.board.pieceSet);
    localStorage.setItem("chessopedia-board-size", String(state.board.size));
  }

  function preferredBoardSize() {
    const stored = Number(localStorage.getItem("chessopedia-board-size"));
    return Number.isFinite(stored) && stored > 0 ? stored : BOARD_DEFAULT;
  }

  function availableBoardLimit() {
    const layout = document.querySelector(".game-layout");
    const mainEl = document.querySelector("#main");
    const width = (layout && layout.clientWidth) || (mainEl && mainEl.clientWidth) || window.innerWidth;
    const stacked = window.matchMedia("(max-width: 1100px)").matches;
    const scoreReserve = stacked
      ? 0
      : (state.game.scoreCollapsed ? 4.6 : 18) * 16 + (state.game.metaCollapsed ? 4.6 : 16) * 16 + 28;
    const gutter = 36;
    return Math.max(160, width - scoreReserve - gutter);
  }

  function heightBoardLimit() {
    const column = document.querySelector(".board-column");
    const frame = document.querySelector(".board-frame");
    const board = document.querySelector("[data-testid=chess-board]");
    if (!column || !frame || !board) return BOARD_MAX;
    const chrome = Math.max(0, frame.getBoundingClientRect().height - board.getBoundingClientRect().height);
    const extras = [...column.children]
      .filter((node) => !node.classList.contains("board-stack"))
      .reduce((sum, node) => sum + node.getBoundingClientRect().height, 0);
    return Math.max(BOARD_MIN, Math.floor(column.clientHeight - extras - chrome - 8));
  }

  function syncBoardSizeForLayout() {
    if (!document.querySelector("[data-view=game]")) return;
    const collapsed = Boolean(state.game.scoreCollapsed || state.game.metaCollapsed);
    const desktop = !window.matchMedia("(max-width: 1100px)").matches;
    const largeText = document.documentElement.dataset.text === "large";
    let next = preferredBoardSize();
    if (collapsed && desktop && !largeText) {
      next = Math.max(next, Math.min(BOARD_MAX, availableBoardLimit(), heightBoardLimit()));
    }
    state.board.size = clampBoardSize(next);
    document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
    syncBoardSizeButtons();
  }

  function clampBoardSize(px) {
    const requested = Number(px);
    const safe = Number.isFinite(requested) ? requested : BOARD_DEFAULT;
    const max = Math.min(BOARD_MAX, availableBoardLimit());
    const min = Math.min(BOARD_MIN, max);
    return Math.round(Math.max(min, Math.min(max, safe)));
  }

  function nearestBoardPreset(size) {
    let active = "s";
    let best = Infinity;
    Object.entries(BOARD_PRESETS).forEach(([key, value]) => {
      const delta = Math.abs(size - value);
      if (delta < best) {
        active = key;
        best = delta;
      }
    });
    return active;
  }

  function syncBoardSizeButtons() {
    const active = nearestBoardPreset(state.board.size);
    Object.keys(BOARD_PRESETS).forEach((key) => {
      const button = document.querySelector(`[data-testid=board-size-${key}]`);
      if (button) button.setAttribute("aria-pressed", String(key === active));
    });
  }

  function syncPlayerBarWidth() {
    const board = document.querySelector("[data-testid=chess-board]");
    const ranks = document.querySelector(".board-ranks");
    if (!board) return;
    const width = Math.round(board.getBoundingClientRect().width + (ranks ? ranks.getBoundingClientRect().width : 0) + 4);
    document.querySelectorAll(".player-bar, .board-status").forEach((node) => {
      node.style.width = `${width}px`;
    });
  }

  function applyBoardPrefs() {
    if (!BOARD_THEMES.includes(state.board.theme)) state.board.theme = "slate";
    if (!PIECE_SETS.includes(state.board.pieceSet)) state.board.pieceSet = "classic";
    state.board.size = clampBoardSize(state.board.size);
    document.documentElement.dataset.boardTheme = state.board.theme;
    document.documentElement.dataset.pieceSet = state.board.pieceSet;
    document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
    const themeSelect = document.querySelector("[data-testid=board-theme-select]");
    const pieceSelect = document.querySelector("[data-testid=piece-set-select]");
    if (themeSelect) themeSelect.value = state.board.theme;
    if (pieceSelect) pieceSelect.value = state.board.pieceSet;
    syncBoardSizeButtons();
    fitBoardToViewport();
    syncPlayerBarWidth();
    syncScoresheetHeight();
  }

  function fitBoardToViewport() {
    const largeText = document.documentElement.dataset.text === "large";
    const shortViewport = window.innerHeight <= 820 || window.innerWidth <= 1280;
    if (largeText && !shortViewport) {
      if (state.board.size < BOARD_MIN) {
        state.board.size = BOARD_MIN;
        document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
        syncBoardSizeButtons();
      }
      syncPlayerBarWidth();
      return;
    }
    if (largeText && shortViewport && nearestBoardPreset(state.board.size) === "s" && state.board.size > BOARD_MIN) {
      state.board.size = BOARD_MIN;
      document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
      syncBoardSizeButtons();
    }
    if (largeText && state.board.size < BOARD_MIN) {
      state.board.size = BOARD_MIN;
      document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
      syncBoardSizeButtons();
    }
    if (!shortViewport) return;
    const stack = document.querySelector(".board-stack");
    const frame = document.querySelector(".board-frame");
    if (!stack || !frame) return;
    const floor = largeText ? BOARD_MIN : 160;
    const shrink = () => {
      const overflow = Math.max(0, frame.getBoundingClientRect().height - stack.clientHeight);
      if (overflow <= 1) return;
      const fitted = Math.floor(state.board.size - overflow - 2);
      const maxBoard = Math.max(floor, fitted);
      if (state.board.size > maxBoard) {
        state.board.size = maxBoard;
        document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
        syncBoardSizeButtons();
      }
    };
    shrink();
    shrink();
    const transport = document.querySelector("[data-testid=game-transport]");
    if (transport) {
      const overflow = transport.getBoundingClientRect().bottom - window.innerHeight + 10;
      if (overflow > 1 && state.board.size > floor) {
        state.board.size = Math.max(floor, Math.floor(state.board.size - overflow));
        document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
        syncBoardSizeButtons();
      }
    }
    syncPlayerBarWidth();
  }

  function setBoardSize(px, { persist = true } = {}) {
    state.board.size = clampBoardSize(px);
    document.documentElement.style.setProperty("--board-size", `${state.board.size}px`);
    syncBoardSizeButtons();
    fitBoardToViewport();
    syncPlayerBarWidth();
    syncScoresheetHeight();
    if (persist) persistBoardPrefs();
  }

  function syncScoresheetHeight() {
    const board = document.querySelector(".board-frame");
    const sheet = document.querySelector(".scoresheet-wrap");
    const column = document.querySelector(".score-column");
    if (!board || !sheet) return;
    const boardHeight = Math.round(board.getBoundingClientRect().height);
    if (document.documentElement.dataset.text === "large") {
      sheet.style.height = `${Math.max(boardHeight, BOARD_MIN)}px`;
      return;
    }
    const stack = document.querySelector(".board-stack");
    const visibleBoard = stack ? Math.round(stack.clientHeight) : boardHeight;
    let next = Math.min(boardHeight, Math.max(visibleBoard, 160));
    if (column) {
      const heading = column.querySelector("h2");
      const tools = column.querySelector(".game-tools");
      const raw = column.querySelector(".raw-pgn");
      const reserved =
        (heading ? heading.getBoundingClientRect().height + 8 : 0) +
        (tools ? tools.getBoundingClientRect().height + 8 : 0) +
        (raw ? Math.min(raw.getBoundingClientRect().height + 8, 120) : 0);
      const available = Math.max(160, column.clientHeight - reserved);
      next = Math.min(next, available);
    }
    sheet.style.height = `${next}px`;
  }

  function pieceSrc(piece) {
    return `/pieces/${state.board.pieceSet}/${PIECE_FILE[piece]}.svg`;
  }

  function boardCustomBarHtml() {
    const themeOptions = [
      ["slate", "Slate &amp; Parchment"],
      ["walnut", "Classic Walnut"],
      ["green", "Tournament Green"],
      ["contrast", "High-Contrast"],
    ]
      .map(([value, label]) => `<option value="${value}"${state.board.theme === value ? " selected" : ""}>${label}</option>`)
      .join("");
    const pieceOptions = [
      ["classic", "Classic Staunton"],
      ["bold", "Bold Staunton"],
      ["editorial", "Editorial Outline"],
    ]
      .map(([value, label]) => `<option value="${value}"${state.board.pieceSet === value ? " selected" : ""}>${label}</option>`)
      .join("");
    return `<div class="board-custom" data-testid="board-custom-bar">
      <label class="board-custom-field">Board
        <select data-testid="board-theme-select" aria-label="Board color theme">${themeOptions}</select>
      </label>
      <label class="board-custom-field">Pieces
        <select data-testid="piece-set-select" aria-label="Piece set">${pieceOptions}</select>
      </label>
      <div class="board-size-snaps" role="group" aria-label="Board size">
        <span class="board-custom-label">Size</span>
        <button type="button" class="tb-btn" data-testid="board-size-s" data-board-preset="s" aria-pressed="false">S</button>
        <button type="button" class="tb-btn" data-testid="board-size-m" data-board-preset="m" aria-pressed="false">M</button>
        <button type="button" class="tb-btn" data-testid="board-size-l" data-board-preset="l" aria-pressed="false">L</button>
      </div>
    </div>`;
  }

  function bindBoardResize() {
    const handle = main.querySelector("[data-testid=board-resize-handle]");
    if (!handle) return;
    handle.addEventListener("pointerdown", (event) => {
      if (event.pointerType === "mouse" && event.button !== 0) return;
      event.preventDefault();
      handle.setPointerCapture(event.pointerId);
      document.body.classList.add("is-resizing-board");
      const startX = event.clientX;
      const startY = event.clientY;
      const startSize = state.board.size;
      const onMove = (moveEvent) => {
        const delta = ((moveEvent.clientX - startX) + (moveEvent.clientY - startY)) / 2;
        setBoardSize(startSize + delta, { persist: false });
      };
      const onUp = (upEvent) => {
        try {
          handle.releasePointerCapture(upEvent.pointerId);
        } catch (_error) {
          /* capture may already be released */
        }
        handle.removeEventListener("pointermove", onMove);
        handle.removeEventListener("pointerup", onUp);
        handle.removeEventListener("pointercancel", onUp);
        document.body.classList.remove("is-resizing-board");
        persistBoardPrefs();
        syncBoardSizeButtons();
      };
      handle.addEventListener("pointermove", onMove);
      handle.addEventListener("pointerup", onUp);
      handle.addEventListener("pointercancel", onUp);
    });
  }

  function currentGameRecord(id) {
    if (state.activeGame && (state.activeGame.slug === id || state.activeGame.id === id)) {
      return state.activeGame;
    }
    return Object.values(CONTENT.games).find((item) => (item.route || "").endsWith(`/${id}`)) || {};
  }

  function tournamentSidecarFor(slug, entityId) {
    return (CONTENT.tournaments || []).find((item) => (
      item.article_slug === slug
      || item.catalog_slug === slug
      || item.tournament_id === entityId
      || item.catalog_id === entityId
      || item.id === entityId
    )) || null;
  }

  function personCatalogId(slug, entityId) {
    const catalog = (CONTENT.catalog || []).find((item) => item.slug === slug || item.id === entityId);
    if (catalog && catalog.kind === "person") return catalog.id;
    if (String(entityId || "").startsWith("catalog.") || String(entityId || "").startsWith("person.")) {
      const match = (CONTENT.catalog || []).find((item) => item.slug === slug);
      return match ? match.id : entityId;
    }
    const match = (CONTENT.catalog || []).find((item) => item.slug === slug && item.kind === "person");
    return match ? match.id : "";
  }

  function playlistQueryFromRoute() {
    return parseRoute(currentRoute()).query;
  }

  function playlistActive(query) {
    return Boolean(query && query.get("c"));
  }

  function playlistSearch(query, extras = {}) {
    const params = new URLSearchParams();
    ["c", "t", "kind", "p", "round", "section", "player", "year", "opponent", "color", "eco", "result", "sort", "q"].forEach((key) => {
      const value = extras[key] != null ? extras[key] : query.get(key);
      if (value) params.set(key, value);
    });
    return params.toString();
  }

  function playlistGameHref(row, query) {
    const id = row.linked_game_slug || row.game_id;
    const search = playlistSearch(query);
    return `#/game/${id}${search ? `?${search}` : ""}`;
  }

  async function fetchJson(url, options) {
    const response = await fetch(url, options);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "request failed");
    return payload;
  }

  async function loadPlaylist(query) {
    const collectionId = query.get("c");
    if (!collectionId) return null;
    const kind = query.get("kind") || "";
    const params = new URLSearchParams(query);
    if (kind) params.set("kind", kind);
    const payload = await fetchJson(`/api/collections/${encodeURIComponent(collectionId)}/playlist?${params.toString()}`);
    state.playlist = payload;
    return payload;
  }

  function gameStripHtml(query, playlist, currentId) {
    if (!playlist || !playlist.games) return "";
    const games = playlist.games;
    const index = games.findIndex((row) => row.game_id === currentId || row.linked_game_slug === currentId);
    const current = index >= 0 ? games[index] : null;
    const playerMode = (query.get("kind") || "") === "player" || (playlist.collection && playlist.collection.collection_kind === "player");
    const prev = index > 0 ? playlistGameHref(games[index - 1], query) : "";
    const next = index >= 0 && index < games.length - 1 ? playlistGameHref(games[index + 1], query) : "";
    const title = playerMode
      ? `${playlist.collection.dominant_player_name || playlist.collection.title} · Player archive · ${playlist.sort === "reverse" ? "Reverse chronological" : "Chronological"}`
      : `${playlist.collection.title} · ${playlist.order_label || "Source file order"}`;
    const filters = playerMode ? playerStripFilters(query, playlist) : tournamentStripFilters(query, playlist);
    const picker = games.map((row) => {
      const label = playerMode
        ? `${row.year || "Year not recorded"} · ${row.played_as === "black" ? "Black" : "White"} vs ${row.opponent_name || ""} · ${row.result || "*"}`
        : `${row.round_source === "unknown" ? `#${row.game_index}` : `R${row.round_label}`} · ${row.white} – ${row.black} · ${row.result || "*"}`;
      const href = playlistGameHref(row, query);
      const selected = row.game_id === currentId || row.linked_game_slug === currentId;
      return `<option value="${escapeHtml(href)}"${selected ? " selected" : ""}>${escapeHtml(label)}</option>`;
    }).join("");
    const back = playerMode
      ? `#/article/${escapeHtml(query.get("p") ? ((CONTENT.catalog || []).find((item) => item.id === query.get("p")) || {}).slug || "" : "")}`
      : (playlist.sidecar && playlist.sidecar.article_slug
        ? `#/article/${playlist.sidecar.article_slug}`
        : `#/catalog/${(playlist.sidecar && playlist.sidecar.catalog_slug) || ""}`);
    return `<section class="game-strip" data-testid="game-strip">
      <div class="game-strip-head"><strong>${escapeHtml(title)}</strong></div>
      <div class="game-strip-row">
        <button type="button" class="tb-btn" data-testid="prev-game" data-playlist-step="-1" aria-label="${playerMode ? "Previous game in player archive" : "Previous game in tournament"}"${prev ? "" : " disabled"}>◀ Prev Game</button>
        <span class="game-strip-count" data-testid="game-strip-count" aria-live="polite">Game ${index >= 0 ? index + 1 : "–"} of ${games.length}${current ? `, ${current.white} – ${current.black}` : ""}</span>
        <button type="button" class="tb-btn" data-testid="next-game" data-playlist-step="1" aria-label="${playerMode ? "Next game in player archive" : "Next game in tournament"}"${next ? "" : " disabled"}>Next Game ▶</button>
        ${filters}
      </div>
      <div class="game-strip-row">
        <label>Jump to game
          <input type="search" data-testid="playlist-picker-filter" placeholder="Search this playlist" />
        </label>
        <select data-testid="playlist-picker" aria-label="Jump to a game in this playlist">${picker}</select>
        <button type="button" class="tb-btn" data-testid="playlist-picker-go">Go</button>
        <a href="${escapeHtml(back)}" data-testid="playlist-back">${playerMode ? "Back to player" : "Back to tournament"}</a>
      </div>
    </section>`;
  }

  function tournamentStripFilters(query, playlist) {
    const rounds = [`<option value="">All Rounds</option>`]
      .concat((playlist.rounds || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("round") === item ? " selected" : ""}>${escapeHtml(item)}</option>`));
    if (playlist.unknown_rounds) {
      rounds.push(`<option value="unrecorded"${query.get("round") === "unrecorded" ? " selected" : ""}>Round not recorded</option>`);
    }
    const sections = (playlist.sections || []).length > 1
      ? `<label>Section <select data-testid="playlist-section" data-playlist-filter="section">
          <option value="">Main event</option>
          <option value="all"${query.get("section") === "all" ? " selected" : ""}>All sections</option>
          ${(playlist.sections || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("section") === item ? " selected" : ""}>${escapeHtml(item)}</option>`).join("")}
        </select></label>`
      : "";
    const players = [`<option value="">All players</option>`]
      .concat((playlist.players || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("player") === item ? " selected" : ""}>${escapeHtml(item)}</option>`));
    return `<label>Round <select data-testid="playlist-round" data-playlist-filter="round">${rounds.join("")}</select></label>
      ${sections}
      <label>Player <select data-testid="playlist-player" data-playlist-filter="player">${players.join("")}</select></label>`;
  }

  function playerStripFilters(query, playlist) {
    const years = [`<option value="">All years</option>`]
      .concat((playlist.years || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("year") === item ? " selected" : ""}>${escapeHtml(item)}</option>`));
    if (playlist.unknown_years) years.push(`<option value="unrecorded"${query.get("year") === "unrecorded" ? " selected" : ""}>Year not recorded</option>`);
    const opponents = [`<option value="">All opponents</option>`]
      .concat((playlist.opponents || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("opponent") === item ? " selected" : ""}>${escapeHtml(item)}</option>`));
    const ecos = [`<option value="">All ECO</option>`]
      .concat((playlist.ecos || []).map((item) => `<option value="${escapeHtml(item)}"${query.get("eco") === item ? " selected" : ""}>${escapeHtml(item)}</option>`));
    return `<label>Year <select data-testid="playlist-year" data-playlist-filter="year">${years.join("")}</select></label>
      <label>Opponent <select data-testid="playlist-opponent" data-playlist-filter="opponent">${opponents.join("")}</select></label>
      <label>Color <select data-testid="playlist-color" data-playlist-filter="color">
        <option value="">All</option>
        <option value="white"${query.get("color") === "white" ? " selected" : ""}>White</option>
        <option value="black"${query.get("color") === "black" ? " selected" : ""}>Black</option>
      </select></label>
      <label>ECO <select data-testid="playlist-eco" data-playlist-filter="eco">${ecos.join("")}</select></label>
      <label>Result <select data-testid="playlist-result" data-playlist-filter="result">
        <option value="">All</option>
        <option value="win"${query.get("result") === "win" ? " selected" : ""}>Won</option>
        <option value="draw"${query.get("result") === "draw" ? " selected" : ""}>Drew</option>
        <option value="loss"${query.get("result") === "loss" ? " selected" : ""}>Lost</option>
        <option value="unfinished"${query.get("result") === "unfinished" ? " selected" : ""}>Unfinished</option>
      </select></label>
      <label>Sort <select data-testid="playlist-sort" data-playlist-filter="sort">
        <option value="chrono"${query.get("sort") !== "reverse" ? " selected" : ""}>Chronological</option>
        <option value="reverse"${query.get("sort") === "reverse" ? " selected" : ""}>Reverse chronological</option>
      </select></label>`;
  }

  function collectionMetaHtml(game) {
    if (!game || !game.collection) return "";
    const collection = game.collection;
    const stripped = game.stripped || {};
    return `<dl class="game-header" data-testid="collection-metadata">
      <div class="span-2"><dt>Collection</dt><dd>${escapeHtml(collection.title)} · ${escapeHtml(collection.source_type === "user_local_import" ? "Imported by you" : "Bundled archive")} · ${escapeHtml(collection.collection_kind || "tournament")}</dd></div>
      <div class="span-2"><dt>Source SHA-256</dt><dd>${escapeHtml(collection.source_sha256 || "")}</dd></div>
      <div><dt>File position</dt><dd>${game.game_index ? `Game ${escapeHtml(String(game.game_index))} in source file` : "Position not recorded"}</dd></div>
      <div><dt>Round source</dt><dd>${escapeHtml(game.round_source === "pgn_header" ? "PGN header" : game.round_source === "stage1_record" ? "Stage 1 record" : game.round_source === "curated_overlay" ? "Curated source" : "Not recorded")}</dd></div>
      <div class="span-2"><dt>Rights note</dt><dd>${escapeHtml(collection.rights_note || game.banner || "")}</dd></div>
      <div class="span-2"><dt>Removed content</dt><dd>Comments ${stripped.comments || 0}, variations ${stripped.variations || 0}, NAGs ${stripped.nags || 0}, glyphs ${stripped.glyphs || 0}, tags ${stripped.tags || 0}</dd></div>
      ${game.played_as ? `<div><dt>Played as</dt><dd>${escapeHtml(game.played_as === "white" ? "White" : "Black")}</dd></div>` : ""}
      ${game.opponent_name ? `<div><dt>Opponent</dt><dd>${escapeHtml(game.opponent_name)}</dd></div>` : ""}
      ${game.year ? `<div><dt>Year</dt><dd>${escapeHtml(game.year)}</dd></div>` : ""}
      ${game.player_outcome ? `<div><dt>Player result</dt><dd>${escapeHtml(game.player_outcome)}</dd></div>` : ""}
    </dl>`;
  }

  function tournamentTableHtml(playlist, query, sidecar) {
    const rows = (playlist.games || []).map((row) => {
      const href = playlistGameHref(row, query);
      return `<tr>
        <td>${escapeHtml(String(row.game_index))}</td>
        <td>${escapeHtml(row.round_display || "Round not recorded")}</td>
        <td><a href="${escapeHtml(href)}" data-testid="tournament-game-${escapeHtml(row.game_id)}">${escapeHtml(row.white)}</a></td>
        <td>${escapeHtml(row.black)}</td>
        <td>${escapeHtml(row.result || "*")}</td>
        <td>${escapeHtml(row.eco || "")}</td>
        <td>${row.linked_game_slug ? `<span class="stage1-pill">Verified Stage 1</span>` : ""}</td>
      </tr>`;
    }).join("");
    const sha = (sidecar && sidecar.source_sha256) || (playlist.collection && playlist.collection.source_sha256) || "";
    return `<section class="tournament-games" data-testid="tournament-games" id="tournament-games">
      <h2>Tournament games — ${playlist.count} games from ${escapeHtml((sidecar && sidecar.filename) || playlist.collection.source_filename || "PGN")}</h2>
      <p class="source-note">${escapeHtml((sidecar && sidecar.rights_note) || "Moves and factual headers only; annotations removed.")} SHA-256 ${escapeHtml(sha.slice(0, 16))}…</p>
      ${(sidecar && sidecar.notes || []).map((note) => `<p class="source-note">${escapeHtml(note)}</p>`).join("")}
      <div class="tournament-filters">
        ${tournamentStripFilters(query, playlist)}
        <label>Search <input type="search" data-testid="tournament-search" data-playlist-filter="q" value="${escapeHtml(query.get("q") || "")}" /></label>
        <button type="button" class="tb-btn" data-testid="import-tournament-pgn" data-import-preset="tournament">Import tournament PGN…</button>
      </div>
      <table class="tournament-table" data-testid="tournament-table">
        <thead><tr><th>#</th><th>Round</th><th>White</th><th>Black</th><th>Result</th><th>ECO</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </section>`;
  }

  function playerArchiveHtml(collections, playlist, query, playerId) {
    if (!collections.length) {
      return `<section class="player-archive" data-testid="player-archive" id="player-archive">
        <h2>Games / PGN Archive</h2>
        <p>No player PGN archive imported yet.</p>
        <button type="button" class="tb-btn" data-testid="import-player-pgn" data-import-preset="player" data-player-id="${escapeHtml(playerId)}">Import Player .pgn</button>
      </section>`;
    }
    const collection = collections[0];
    const rows = ((playlist && playlist.games) || []).map((row) => {
      const href = playlistGameHref(row, query);
      return `<tr>
        <td>${escapeHtml(String(row.game_index))}</td>
        <td>${escapeHtml(row.year || "Year not recorded")}</td>
        <td>${escapeHtml(row.white)}</td>
        <td>${escapeHtml(row.black)}</td>
        <td>${escapeHtml(row.played_as === "black" ? "Black" : "White")}</td>
        <td>${escapeHtml(row.opponent_name || "")}</td>
        <td>${escapeHtml(row.event_label || "")}</td>
        <td>${escapeHtml(row.result || "*")}</td>
        <td>${escapeHtml(row.eco || "")}</td>
        <td><a href="${escapeHtml(href)}" data-testid="player-game-${escapeHtml(row.game_id)}">Open</a>${row.linked_game_slug ? ` <span class="stage1-pill">Verified Stage 1</span>` : ""}</td>
      </tr>`;
    }).join("");
    return `<section class="player-archive" data-testid="player-archive" id="player-archive">
      <h2>Games / PGN Archive — ${collection.game_count} games from ${escapeHtml(collection.source_filename)}</h2>
      <p class="source-note">${collection.source_type === "user_local_import" ? "Imported by you from a local file; not reviewed. UNVERIFIED / INCOMPLETE." : escapeHtml(collection.rights_note || "")} SHA-256 ${escapeHtml((collection.source_sha256 || "").slice(0, 16))}…</p>
      <div class="player-filters">${playlist ? playerStripFilters(query, playlist) : ""}</div>
      <table class="tournament-table" data-testid="player-archive-table">
        <thead><tr><th>#</th><th>Year</th><th>White</th><th>Black</th><th>Color</th><th>Opponent</th><th>Event</th><th>Result</th><th>ECO</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <p><button type="button" class="tb-btn" data-testid="import-player-pgn" data-import-preset="player" data-player-id="${escapeHtml(playerId)}">Import Player .pgn</button></p>
    </section>`;
  }

  async function attachCollectionSections({ slug, kind, entityId }) {
    const host = main.querySelector(".article-view, .paper-view, article");
    if (!host) return;
    const query = parseRoute(currentRoute()).query;
    const sidecar = tournamentSidecarFor(slug, entityId);
    if (sidecar && (kind === "event" || sidecar.catalog_slug === slug || sidecar.article_slug === slug)) {
      const params = new URLSearchParams();
      params.set("collection", sidecar.id);
      ["round", "section", "player", "q"].forEach((key) => {
        if (query.get(key)) params.set(key, query.get(key));
      });
      try {
        const playlist = await fetchJson(`/api/tournaments/${encodeURIComponent(sidecar.tournament_id)}/playlist?${params.toString()}`);
        const routeQuery = new URLSearchParams();
        routeQuery.set("c", sidecar.id);
        routeQuery.set("t", sidecar.tournament_id);
        ["round", "section", "player", "q"].forEach((key) => {
          if (query.get(key)) routeQuery.set(key, query.get(key));
        });
        host.insertAdjacentHTML("beforeend", tournamentTableHtml(playlist, routeQuery, sidecar));
      } catch (_error) {
        host.insertAdjacentHTML("beforeend", `<section class="tournament-games"><h2>Tournament games</h2><p>The local tournament collection could not be loaded.</p></section>`);
      }
    }
    const playerId = personCatalogId(slug, entityId);
    if (playerId && (kind === "person" || (CONTENT.catalog || []).some((item) => item.slug === slug && item.kind === "person"))) {
      try {
        const listing = await fetchJson(`/api/players/${encodeURIComponent(playerId)}/collections`);
        const collections = listing.collections || [];
        let playlist = null;
        const routeQuery = new URLSearchParams();
        if (collections[0]) {
          routeQuery.set("c", collections[0].id);
          routeQuery.set("kind", "player");
          routeQuery.set("p", playerId);
          ["year", "opponent", "color", "eco", "result", "sort", "q"].forEach((key) => {
            if (query.get(key)) routeQuery.set(key, query.get(key));
          });
          playlist = await fetchJson(`/api/collections/${encodeURIComponent(collections[0].id)}/playlist?${routeQuery.toString()}`);
        }
        host.insertAdjacentHTML("beforeend", playerArchiveHtml(collections, playlist, routeQuery, playerId));
      } catch (_error) {
        host.insertAdjacentHTML("beforeend", playerArchiveHtml([], null, new URLSearchParams(), playerId));
      }
    }
  }

  function importDialogRoot() {
    let root = document.getElementById("pgn-import-dialog");
    if (root) return root;
    root = document.createElement("div");
    root.id = "pgn-import-dialog";
    root.className = "import-dialog";
    root.hidden = true;
    root.innerHTML = `<div class="import-card" role="dialog" aria-modal="true" aria-labelledby="import-title" data-testid="pgn-import-dialog">
      <h2 id="import-title">Import .pgn</h2>
      <div data-testid="import-body"></div>
    </div>`;
    document.body.appendChild(root);
    return root;
  }

  function importDialogFocusable() {
    const root = importDialogRoot();
    if (!root) return [];
    return [...root.querySelectorAll("button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href], [tabindex]:not([tabindex='-1'])")];
  }

  function setImportBackgroundInert(inert) {
    ["#app", ".skip-link", "#shortcut-help", "#citation-popover", "#archival-lightbox", "#restore-confirm"].forEach((selector) => {
      document.querySelectorAll(selector).forEach((node) => {
        if (inert) node.setAttribute("inert", "");
        else node.removeAttribute("inert");
      });
    });
  }

  function trapImportDialogFocus(event) {
    if (!state.importDialog || !state.importDialog.open || event.key !== "Tab") return;
    const items = importDialogFocusable();
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (!items.includes(active)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
      return;
    }
    if (event.shiftKey && active === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function closeImportDialog(restoreFocus = true) {
    const preview = state.importDialog.preview;
    const trigger = state.importDialog.trigger;
    if (preview && preview.preview_id) {
      fetch("/api/pgn-import/cancel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ preview_id: preview.preview_id }),
      }).catch(() => {});
    }
    state.importDialog = { open: false, preview: null, preset: state.importDialog.preset, trigger: null };
    importDialogRoot().hidden = true;
    setImportBackgroundInert(false);
    if (restoreFocus && trigger && document.contains(trigger)) trigger.focus();
  }

  function openImportDialog(preset, trigger) {
    state.importDialog = { open: true, preview: null, preset: preset || {}, trigger: trigger || document.activeElement };
    const root = importDialogRoot();
    setImportBackgroundInert(true);
    root.hidden = false;
    root.querySelector("[data-testid=import-body]").innerHTML = `
      <p>Choose a local <code>.pgn</code> file. Caïssa’s Almanac reads it on this machine only.</p>
      <p><input type="file" accept=".pgn" data-testid="pgn-file-input" /></p>
      <label class="import-check"><input type="checkbox" data-testid="strip-annotations" /> <span>Strip third-party annotations (comments, variations, and move symbols) from the copy used for viewing</span></label>
      <div class="import-actions">
        <button type="button" class="tb-btn" data-testid="import-cancel">Cancel</button>
      </div>`;
    const first = importDialogFocusable()[0];
    if (first) first.focus();
  }

  function renderImportPreview(preview) {
    const preset = state.importDialog.preset || {};
    const dominant = preview.dominant_player || {};
    const suggestedKind = preset.kind || preview.dominant_player && preview.dominant_player.suggested_kind || "tournament";
    const rounds = preview.rounds_recorded ? (preview.rounds || []).join(", ") : "Rounds not recorded in this file";
    rootImportBody(`
      <p><strong>${escapeHtml(preview.filename)}</strong> · ${preview.source_bytes} bytes · ${escapeHtml(preview.encoding)} · ${escapeHtml(preview.line_endings)}</p>
      <p>SHA-256 ${escapeHtml(preview.source_sha256)}</p>
      <p>Games found: ${preview.game_count}. Replayable: ${preview.replayable}. Could not be replayed: ${preview.unreplayable}.</p>
      <p>Rounds: ${escapeHtml(rounds)}</p>
      <p>Players: ${preview.player_count}. Sections: ${escapeHtml((preview.sections || []).join(", ") || "One event label")}.</p>
      <p>Annotations: comments ${preview.stripped.stripped_comment_count || 0}, variations ${preview.stripped.stripped_variation_count || 0}, NAGs ${preview.stripped.stripped_nag_count || 0}.</p>
      ${preview.already_imported ? `<p data-testid="import-duplicate">This file is already imported (${preview.already_imported.game_count} games). Nothing to add.</p>` : ""}
      <div class="import-disclaimer" data-testid="local-import-disclaimer">${escapeHtml(preview.disclaimer)}</div>
      <label class="import-check"><input type="checkbox" data-testid="strip-annotations" ${preview.strip_annotations ? "checked" : ""} /> <span>Strip third-party annotations (comments, variations, and move symbols) from the copy used for viewing</span></label>
      <p>Detected collection kind: ${escapeHtml(dominant.suggested_kind || "tournament")}. Dominant player: ${escapeHtml(dominant.display_name || "not detected")}.</p>
      <fieldset>
        <legend>Assign this collection</legend>
        <label><input type="radio" name="import-kind" value="tournament"${suggestedKind !== "player" ? " checked" : ""} /> Tournament / event collection</label>
        <label><input type="radio" name="import-kind" value="player"${suggestedKind === "player" ? " checked" : ""} /> Player collection</label>
        <label><input type="radio" name="import-kind" value="custom" /> Keep as unassigned collection</label>
      </fieldset>
      <div class="import-assign-fields">
        <label>Tournament title <input type="text" data-testid="import-title-field" value="${escapeHtml((preview.sections || [])[0] || preview.filename)}" /></label>
        <label>Link player <input type="text" data-testid="import-player-field" value="${escapeHtml(preset.playerId || dominant.player_id || "")}" /></label>
      </div>
      <label class="import-check"><input type="checkbox" data-testid="import-disclaimer-accept" /> <span>I understand this local-import notice</span></label>
      ${(preview.warnings || []).length ? `<ul>${preview.warnings.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : ""}
      <table class="tournament-table"><thead><tr><th>#</th><th>White</th><th>Black</th><th>Round</th><th>Result</th></tr></thead>
      <tbody>${(preview.first_games || []).map((game) => `<tr><td>${game.game_index}</td><td>${escapeHtml(game.white)}</td><td>${escapeHtml(game.black)}</td><td>${escapeHtml(game.round)}</td><td>${escapeHtml(game.result)}</td></tr>`).join("")}</tbody></table>
      <div class="import-actions">
        <button type="button" class="tb-btn" data-testid="confirm-import"${preview.already_imported ? " disabled" : ""}>Confirm Import</button>
        <button type="button" class="tb-btn" data-testid="import-cancel">Cancel</button>
      </div>`);
  }

  function rootImportBody(html) {
    importDialogRoot().querySelector("[data-testid=import-body]").innerHTML = html;
  }

  async function previewSelectedPgn(file, strip) {
    const buffer = await file.arrayBuffer();
    const preview = await fetchJson(`/api/pgn-import/preview?strip_annotations=${strip ? "1" : "0"}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/octet-stream",
        "X-Chessopedia-Filename": file.name,
        "X-Chessopedia-Strip-Annotations": strip ? "1" : "0",
      },
      body: buffer,
    });
    state.importDialog.preview = preview;
    renderImportPreview(preview);
  }

  async function confirmCurrentImport() {
    const preview = state.importDialog.preview;
    if (!preview) return;
    const kind = (document.querySelector("input[name=import-kind]:checked") || {}).value || "custom";
    const title = (document.querySelector("[data-testid=import-title-field]") || {}).value || preview.filename;
    const playerField = (document.querySelector("[data-testid=import-player-field]") || {}).value || "";
    const strip = Boolean((document.querySelector("[data-testid=strip-annotations]") || {}).checked);
    const accepted = Boolean((document.querySelector("[data-testid=import-disclaimer-accept]") || {}).checked);
    const preset = state.importDialog.preset || {};
    const target = {
      collection_kind: kind,
      title,
      tournament_id: preset.tournamentId || "",
      player_id: kind === "player" ? (playerField || preset.playerId || "") : "",
      dominant_player_name: preview.dominant_player && preview.dominant_player.display_name,
      create_tournament: kind === "tournament" && !preset.tournamentId,
      create_player: kind === "player" && !(playerField || preset.playerId),
    };
    const result = await fetchJson("/api/pgn-import/confirm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        preview_id: preview.preview_id,
        target,
        strip_annotations: strip,
        local_import_disclaimer_accepted: accepted,
      }),
    });
    state.importDialog.preview = null;
    rootImportBody(`<p data-testid="import-success">${escapeHtml(result.message)}</p>
      <div class="import-actions"><button type="button" class="tb-btn" data-testid="import-cancel">Close</button></div>`);
  }

  function stepPlaylist(delta) {
    const query = playlistQueryFromRoute();
    const playlist = state.playlist;
    if (!playlist || !playlist.games || !playlist.games.length) return;
    const currentId = state.game.id;
    const index = playlist.games.findIndex((row) => row.game_id === currentId || row.linked_game_slug === currentId);
    const next = playlist.games[index + delta];
    if (!next) return;
    stopGamePlay();
    navigate(playlistGameHref(next, query));
  }

  function applyPlaylistFilter(key, value) {
    const query = playlistQueryFromRoute();
    const onGame = (parseRoute(currentRoute()).parts[0] || "") === "game";
    const params = new URLSearchParams(query);
    if (value) params.set(key, value);
    else params.delete(key);
    if (onGame) {
      navigate(`#/game/${state.game.id}?${params.toString()}`);
      return;
    }
    const { parts } = parseRoute(currentRoute());
    navigate(`#/${parts.join("/")}?${params.toString()}`);
  }

  function fenPlacement(fen) {
    const squares = [];
    for (const row of String(fen || START_FEN).split(" ")[0].split("/")) {
      for (const char of row) {
        if (/\d/.test(char)) {
          for (let i = 0; i < Number(char); i += 1) squares.push(null);
        } else {
          squares.push(char);
        }
      }
    }
    return squares;
  }

  function pieceAt(placement, file, rank) {
    return placement[(8 - rank) * 8 + file] || null;
  }

  function renderBoard(fen, lastMove) {
    const placement = fenPlacement(fen);
    const files = state.game.flipped ? [7, 6, 5, 4, 3, 2, 1, 0] : [0, 1, 2, 3, 4, 5, 6, 7];
    const ranks = state.game.flipped ? [1, 2, 3, 4, 5, 6, 7, 8] : [8, 7, 6, 5, 4, 3, 2, 1];
    const rankLabels = ranks
      .map((rank) => `<span data-testid="board-coord-rank">${rank}</span>`)
      .join("");
    const fileLabels = files
      .map((file) => `<span data-testid="board-coord-file">${"abcdefgh"[file]}</span>`)
      .join("");
    const squares = [];
    ranks.forEach((rank) => {
      files.forEach((file) => {
        const dark = (file + rank) % 2 === 1;
        const name = `${"abcdefgh"[file]}${rank}`;
        const piece = pieceAt(placement, file, rank);
        const lastClass = lastMove && lastMove.from === name
          ? " last-from"
          : lastMove && lastMove.to === name
            ? " last-to"
            : "";
        const img = piece
          ? `<img class="piece" data-testid="piece-svg" src="${pieceSrc(piece)}" alt="${piece}" />`
          : "";
        squares.push(`<div class="sq ${dark ? "dark" : "light"}${lastClass}" data-square="${name}">${img}</div>`);
      });
    });
    return `<div class="board-frame">
      <div class="board-ranks" aria-hidden="true">${rankLabels}</div>
      <div class="board" data-testid="chess-board" data-piece-set="${escapeHtml(state.board.pieceSet)}" aria-label="Chess board">${squares.join("")}</div>
      <div class="board-files" aria-hidden="true">${fileLabels}</div>
      <div class="board-handle-slot">
        <button type="button" class="board-resize-handle" data-testid="board-resize-handle" aria-label="Resize board" title="Drag to resize board"></button>
      </div>
    </div>`;
  }

  function replayFor(game) {
    return game.replay && Array.isArray(game.replay.plies) ? game.replay : null;
  }

  function stopGamePlay() {
    if (state.game.playTimer) {
      window.clearInterval(state.game.playTimer);
      state.game.playTimer = 0;
    }
    state.game.playing = false;
  }

  function setGamePly(ply) {
    const game = currentGameRecord(state.game.id);
    const replay = replayFor(game);
    const maxPly = replay ? replay.plies.length - 1 : 0;
    state.game.ply = Math.max(0, Math.min(maxPly, ply));
    if (state.game.ply >= maxPly) stopGamePlay();
    renderGame(state.game.id);
  }

  function startGamePlay() {
    const game = currentGameRecord(state.game.id);
    const replay = replayFor(game);
    const maxPly = replay ? replay.plies.length - 1 : 0;
    if (!replay || state.game.ply >= maxPly) return;
    stopGamePlay();
    state.game.playing = true;
    state.game.playTimer = window.setInterval(() => {
      const current = replayFor(currentGameRecord(state.game.id));
      const end = current ? current.plies.length - 1 : 0;
      if (state.game.ply >= end) {
        stopGamePlay();
        renderGame(state.game.id);
        return;
      }
      setGamePly(state.game.ply + 1);
    }, 700);
    renderGame(state.game.id);
  }

  const PIECE_VALUE = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 0 };
  const START_COUNTS = { p: 8, n: 2, b: 2, r: 2, q: 1, k: 1 };

  function countPieces(fen) {
    const counts = { P: 0, N: 0, B: 0, R: 0, Q: 0, K: 0, p: 0, n: 0, b: 0, r: 0, q: 0, k: 0 };
    for (const piece of fenPlacement(fen)) {
      if (piece) counts[piece] += 1;
    }
    return counts;
  }

  function capturedAndMaterial(fen) {
    const counts = countPieces(fen);
    const whiteCaptured = [];
    const blackCaptured = [];
    let whiteMat = 0;
    let blackMat = 0;
    ["q", "r", "b", "n", "p"].forEach((kind) => {
      const missing = Math.max(0, START_COUNTS[kind] - counts[kind]);
      for (let i = 0; i < missing; i += 1) whiteCaptured.push(kind);
    });
    ["Q", "R", "B", "N", "P"].forEach((kind) => {
      const missing = Math.max(0, START_COUNTS[kind.toLowerCase()] - counts[kind]);
      for (let i = 0; i < missing; i += 1) blackCaptured.push(kind);
    });
    Object.entries(counts).forEach(([piece, n]) => {
      const value = PIECE_VALUE[piece.toLowerCase()] * n;
      if (piece === piece.toUpperCase()) whiteMat += value;
      else blackMat += value;
    });
    return {
      whiteCaptured,
      blackCaptured,
      diff: whiteMat - blackMat,
    };
  }

  const PIECE_NAME = { p: "pawn", n: "knight", b: "bishop", r: "rook", q: "queen", k: "king" };

  function capturedLabel(color, pieces) {
    const side = color === "white" ? "White" : "Black";
    if (!pieces.length) return `${side} has captured no pieces`;
    const names = pieces.map((piece) => PIECE_NAME[piece.toLowerCase()] || piece);
    return `${side} captured ${names.join(", ")}`;
  }

  function capturedHtml(pieces) {
    if (!pieces.length) return `<span class="captured-empty" aria-hidden="true">—</span>`;
    return pieces
      .map((piece) => `<img class="captured-piece" data-testid="captured-piece" src="${pieceSrc(piece)}" alt="" />`)
      .join("");
  }

  function entityAnchor(entityId, label, testid) {
    const entity = entityId ? CONTENT.entities[entityId] : null;
    const text = escapeHtml(label || (entity && entity.title) || "");
    if (entity && entity.route) {
      return `<a href="${escapeHtml(entity.route)}" data-testid="${testid}">${text}</a>`;
    }
    return `<span data-testid="${testid}">${text}</span>`;
  }

  function formatResult(result) {
    if (result === "1-0") return "1–0";
    if (result === "0-1") return "0–1";
    if (result === "1/2-1/2") return "½–½";
    return result || "*";
  }

  function renderPlayerBar(game, color, fen, position) {
    const material = capturedAndMaterial(fen);
    const isWhite = color === "white";
    const name = isWhite ? game.white_name : game.black_name;
    const entityId = isWhite ? game.white_id : game.black_id;
    const title = isWhite ? game.white_title : game.black_title;
    const rating = isWhite ? game.white_rating : game.black_rating;
    const captured = isWhite ? material.whiteCaptured : material.blackCaptured;
    const advantage = isWhite ? material.diff : -material.diff;
    const meta = [title, rating].filter(Boolean).join(" · ");
    const colorLabel = isWhite ? "White" : "Black";
    return `<div class="player-bar" data-testid="player-bar-${isWhite ? "white" : "black"}" data-color="${color}">
      <span class="color-chip ${color}" aria-hidden="true"></span>
      <div class="player-copy">
        <span class="player-color-label">${colorLabel}</span>
        <span class="player-name" title="${escapeHtml(name || colorLabel)}">${entityAnchor(entityId, name || colorLabel, `player-name-${color}`)}</span>${meta ? `<span class="player-meta">${escapeHtml(meta)}</span>` : ""}
      </div>
      <div class="player-captured" data-testid="captured-${color}" role="img" aria-label="${escapeHtml(capturedLabel(color, captured))}">${capturedHtml(captured)}</div>
      <div class="player-diff" data-testid="material-${color}">${advantage > 0 ? `+${advantage}` : ""}</div>
    </div>`;
  }

  function renderGameHeader(game) {
    const eco = game.eco
      ? `${escapeHtml(game.eco)}${game.opening_name ? ` — ${entityAnchor(game.opening_id, game.opening_name, "meta-opening")}` : ""}`
      : (game.opening_name ? entityAnchor(game.opening_id, game.opening_name, "meta-opening") : "Opening pending verification");
    const dateLabel = (game.date && game.date.display_label) || "Date pending";
    return `<dl class="game-header" data-testid="game-header">
      <div><dt>White</dt><dd>${entityAnchor(game.white_id, game.white_name || "White", "meta-white")}</dd></div>
      <div><dt>Black</dt><dd>${entityAnchor(game.black_id, game.black_name || "Black", "meta-black")}</dd></div>
      <div><dt>Event</dt><dd>${entityAnchor(game.event_id, game.event_name || "Event pending", "meta-event")}</dd></div>
      ${game.round || game.round_display ? `<div><dt>Round</dt><dd data-testid="meta-round">${escapeHtml(game.round || game.round_display)}</dd></div>` : ""}
      <div><dt>Site</dt><dd>${entityAnchor(game.site_id, game.site_name || "Site pending", "meta-site")}</dd></div>
      <div><dt>Date</dt><dd data-testid="meta-date">${escapeHtml(dateLabel)}</dd></div>
      <div><dt>Result</dt><dd data-testid="meta-result">${escapeHtml(formatResult(game.result))}</dd></div>
      <div class="span-eco"><dt>ECO</dt><dd data-testid="meta-eco">${eco}</dd></div>
      <div class="span-2"><dt>Source</dt><dd data-testid="meta-provenance">${escapeHtml(game.provenance || "Provenance pending")}</dd></div>
    </dl>`;
  }

  function scoresheetHtml(replay, ply) {
    const rows = [];
    const plies = replay.plies.slice(1);
    for (let i = 0; i < plies.length; i += 2) {
      const moveNo = i / 2 + 1;
      const white = plies[i];
      const black = plies[i + 1];
      const whiteBtn = `<button type="button" class="move-btn${white.ply === ply ? " is-active" : ""}" data-ply="${white.ply}" data-testid="move-ply-${white.ply}">${escapeHtml(white.san)}</button>`;
      const blackBtn = black
        ? `<button type="button" class="move-btn${black.ply === ply ? " is-active" : ""}" data-ply="${black.ply}" data-testid="move-ply-${black.ply}">${escapeHtml(black.san)}</button>`
        : "";
      rows.push(`<tr class="${moveNo % 2 ? "odd" : "even"}"><th>${moveNo}</th><td>${whiteBtn}</td><td>${blackBtn}</td></tr>`);
    }
    return `<div class="scoresheet-wrap" data-testid="move-list">
      <table class="scoresheet">
        <thead><tr><th aria-label="Move number">#</th><th>White</th><th>Black</th></tr></thead>
        <tbody>${rows.join("")}</tbody>
      </table>
    </div>`;
  }

  function statusLine(replay, ply, canReplay) {
    if (!canReplay) return "Historical score pending · Starting position";
    if (!ply) return "Starting position";
    const item = replay.plies[ply];
    const moveNo = Math.ceil(ply / 2);
    const dots = ply % 2 === 0 ? "…" : ".";
    const side = ply % 2 === 0 ? "White" : "Black";
    return `Ply ${ply} · ${moveNo}${dots}${item.san} · ${side} to move`;
  }

  function gameYear(game) {
    return String((game.date && (game.date.start_iso || game.date.display_label)) || "");
  }

  function gameMatchesFilter(game, query) {
    const needle = String(query || "").trim().toLowerCase();
    if (!needle) return true;
    const hay = [
      game.title,
      game.white_name,
      game.black_name,
      game.event_name,
      game.eco,
      gameYear(game),
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return hay.includes(needle);
  }

  function gameSwitcherOptionsHtml(currentId) {
    const games = Object.values(CONTENT.games).filter((game) => gameMatchesFilter(game, state.gameFilter));
    if (!games.length) {
      return `<option value="">No games match this filter</option>`;
    }
    return games
      .map((game) => {
        const id = (game.route || "").split("/").pop();
        const year = gameYear(game);
        const label = `${game.white_name || "White"} – ${game.black_name || "Black"} · ${game.event_name || "Event"} · ${game.eco || "ECO"} · ${year}`;
        return `<option value="${escapeHtml(game.route || "")}" data-testid="game-switch-${escapeHtml(id)}"${id === currentId ? " selected" : ""}>${escapeHtml(label)}</option>`;
      })
      .join("");
  }

  function gameSwitcherHtml(currentId) {
    return `<div class="game-switcher" data-testid="game-switcher">
      <label class="game-switcher-label">Switch Game / Filter
        <input type="search" data-testid="game-filter" value="${escapeHtml(state.gameFilter)}" placeholder="Player, event, ECO, or year" aria-label="Filter games by player, event, ECO, or year" />
      </label>
      <label class="game-switcher-label">Game
        <select data-testid="game-switch-select" aria-label="Jump to a verified historical game">${gameSwitcherOptionsHtml(currentId)}</select>
      </label>
      <button type="button" class="tb-btn" data-testid="game-switch-go" aria-label="Open selected game">Go</button>
    </div>`;
  }

  function jumpToSelectedGame() {
    const select = document.querySelector("[data-testid=game-switch-select]");
    const route = select && select.value;
    if (route) navigate(route);
  }

  function refreshGameSwitcher() {
    const select = document.querySelector("[data-testid=game-switch-select]");
    if (!select) return;
    select.innerHTML = gameSwitcherOptionsHtml(state.game.id);
  }

  function copyText(value) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(value).catch(() => {});
    }
  }

  async function renderGame(id) {
    setVolume("VOL. 01 • GAME ARCHIVE");
    const query = playlistQueryFromRoute();
    let game = currentGameRecord(id);
    if (playlistActive(query)) {
      try {
        await loadPlaylist(query);
      } catch (_error) {
        state.playlist = null;
      }
      if (String(id).startsWith("tg.")) {
        try {
          game = await fetchJson(`/api/tournament-games/${encodeURIComponent(id)}?c=${encodeURIComponent(query.get("c") || "")}`);
          state.activeGame = game;
        } catch (_error) {
          game = {};
        }
      } else {
        state.activeGame = null;
        game = currentGameRecord(id);
      }
      const playlistGames = (state.playlist && state.playlist.games) || [];
      const inPlaylist = playlistGames.some((row) => row.game_id === id || row.linked_game_slug === id);
      if (playlistGames.length && !inPlaylist) {
        navigate(playlistGameHref(playlistGames[0], query), { replace: true });
        return;
      }
    } else {
      state.playlist = null;
      state.activeGame = null;
      game = currentGameRecord(id);
    }
    if (state.game.id !== id) {
      const flipped = state.game.flipped;
      stopGamePlay();
      state.game = {
        id,
        ply: 0,
        flipped: Boolean(flipped && playlistActive(query)),
        showPgn: false,
        playing: false,
        playTimer: 0,
        scoreCollapsed: localStorage.getItem("chessopedia-score-collapsed") === "1",
        metaCollapsed: localStorage.getItem("chessopedia-meta-collapsed") === "1",
      };
    }
    const title = game.title || "Game";
    const historicalPending = Boolean(
      game.pgn_pending || (!game.pgn_file && !game.pgn_text && game.historical !== false)
    );
    const replay = replayFor(game);
    const canReplay = Boolean(replay && replay.ok && replay.plies.length);
    const ply = canReplay ? Math.min(state.game.ply, replay.plies.length - 1) : 0;
    state.game.ply = ply;
    const position = canReplay ? replay.plies[ply] : { fen: START_FEN, from: null, to: null };
    const lastMove = ply > 0 ? { from: position.from, to: position.to } : null;
    const banner = historicalPending
      ? "Historical PGN pending verification. No moves have been invented for this game."
      : (game.banner || "Verified historical score. Raw PGN preserved verbatim; no moves have been edited.");
    setStatus(historicalPending
      ? "Game view  |  Historical PGN pending verification. No moves have been invented."
      : "Game view  |  Offline PGN replay. Arrow keys step one ply.");
    const disabled = canReplay ? "" : " disabled";
    const topColor = state.game.flipped ? "white" : "black";
    const bottomColor = state.game.flipped ? "black" : "white";
    const error = replay && !replay.ok ? `<p class="game-error" data-testid="pgn-error">${escapeHtml(replay.error || "PGN could not be replayed.")}</p>` : "";
    const raw = state.game.showPgn && game.pgn_text
      ? `<pre class="raw-pgn" data-testid="raw-pgn">${escapeHtml(game.pgn_text)}</pre>`
      : "";
    const status = statusLine(replay, ply, canReplay);
    main.innerHTML = `
      <section class="paper-view" data-view="game" data-game="${escapeHtml(id)}">
        ${playlistActive(query) ? "" : gameSwitcherHtml(id)}
        <p class="game-banner" data-testid="game-mockup-banner">${escapeHtml(banner)}</p>
        <h1>${escapeHtml(title)}</h1>
        ${historicalPending ? `<div class="stub-flag" data-testid="completeness-flag">UNVERIFIED / INCOMPLETE — Historical PGN pending verification</div>` : completenessFlag(game.completeness || "unverified")}
        ${playlistActive(query) ? gameStripHtml(query, state.playlist, id) : ""}
        ${error}
        ${boardCustomBarHtml()}
        <div class="game-layout${state.game.scoreCollapsed ? " is-score-collapsed" : ""}${state.game.metaCollapsed ? " is-meta-collapsed" : ""}">
          <div class="board-column">
            <p class="board-status" data-testid="game-status-line">${escapeHtml(status)}</p>
            <div data-testid="player-bar-top">${renderPlayerBar(game, topColor, position.fen, position)}</div>
            <div class="board-stack">
              ${renderBoard(position.fen, lastMove)}
            </div>
            <div data-testid="player-bar-bottom">${renderPlayerBar(game, bottomColor, position.fen, position)}</div>
            <div class="game-controls" data-testid="game-transport">
              <button type="button" class="tb-btn" data-testid="btn-first" data-game-action="first" aria-label="Go to start"${disabled}>|&lt;</button>
              <button type="button" class="tb-btn" data-testid="btn-prev" data-game-action="prev" aria-label="Previous move"${disabled}>&lt;</button>
              <button type="button" class="tb-btn" data-testid="btn-play" data-game-action="play" aria-label="${state.game.playing ? "Pause" : "Play"}"${disabled}>${state.game.playing ? "Pause" : "Play"}</button>
              <button type="button" class="tb-btn" data-testid="btn-next" data-game-action="next" aria-label="Next move"${disabled}>&gt;</button>
              <button type="button" class="tb-btn" data-testid="btn-last" data-game-action="last" aria-label="Go to end"${disabled}>&gt;|</button>
              <button type="button" class="tb-btn" data-testid="btn-flip" data-game-action="flip" aria-label="Flip board">Flip</button>
            </div>
          </div>
          <div class="score-column">
            <div class="panel-head">
              <h2>Scoresheet</h2>
              <button type="button" class="tb-btn" data-testid="toggle-scoresheet" data-game-action="toggle-score" aria-controls="scoresheet-panel" aria-expanded="${state.game.scoreCollapsed ? "false" : "true"}" aria-label="${state.game.scoreCollapsed ? "Show scoresheet" : "Hide scoresheet"}">${state.game.scoreCollapsed ? "Show" : "Hide"}</button>
            </div>
            <div class="panel-body" id="scoresheet-panel"${state.game.scoreCollapsed ? " hidden" : ""}>
            ${canReplay ? scoresheetHtml(replay, ply) : `<p>No verified move list is available for this game.</p>`}
            <div class="game-tools" data-testid="game-utilities">
              <button class="tb-btn" data-testid="toggle-raw-pgn" data-game-action="toggle-pgn"${game.pgn_text ? "" : " disabled"}>Raw PGN</button>
              <button class="tb-btn" data-testid="copy-raw-pgn" data-game-action="copy-pgn"${game.pgn_text ? "" : " disabled"}>Copy PGN</button>
              <button class="tb-btn" data-testid="copy-fen" data-game-action="copy-fen">Copy FEN</button>
              <button class="tb-btn" id="game-back" data-testid="game-back">Back</button>
            </div>
            ${raw}
            </div>
          </div>
          <aside class="meta-column" data-testid="game-metadata">
            <div class="panel-head">
              <h2>Metadata</h2>
              <button type="button" class="tb-btn" data-testid="toggle-metadata" data-game-action="toggle-meta" aria-controls="metadata-panel" aria-expanded="${state.game.metaCollapsed ? "false" : "true"}" aria-label="${state.game.metaCollapsed ? "Show metadata" : "Hide metadata"}">${state.game.metaCollapsed ? "Show" : "Hide"}</button>
            </div>
            <div class="panel-body" id="metadata-panel"${state.game.metaCollapsed ? " hidden" : ""}>
              ${renderGameHeader(game)}
              ${collectionMetaHtml(game)}
              ${game.local_view_pgn ? `<p class="source-note">Annotations kept in your local viewing copy.</p><pre class="raw-pgn" data-testid="local-view-pgn">${escapeHtml(game.local_view_pgn)}</pre>` : ""}
              ${game.summary ? `<p>${escapeHtml(game.summary)}</p>` : ""}
            </div>
          </aside>
        </div>
        <div class="visually-hidden" data-testid="move-announcer" aria-live="polite">${escapeHtml(status)}</div>
      </section>`;
    const wrap = main.querySelector(".scoresheet-wrap");
    const active = main.querySelector(".move-btn.is-active");
    if (wrap && active) {
      const wrapBox = wrap.getBoundingClientRect();
      const box = active.getBoundingClientRect();
      if (box.top < wrapBox.top) wrap.scrollTop -= wrapBox.top - box.top + 4;
      else if (box.bottom > wrapBox.bottom) wrap.scrollTop += box.bottom - wrapBox.bottom + 4;
    }
    applyBoardPrefs();
    bindBoardResize();
    fitBoardToViewport();
    syncBoardSizeForLayout();
    fitBoardToViewport();
    syncPlayerBarWidth();
    syncScoresheetHeight();
    window.requestAnimationFrame(() => {
      syncBoardSizeForLayout();
      fitBoardToViewport();
      syncPlayerBarWidth();
      syncScoresheetHeight();
    });
  }

  async function loadEntries() {
    if (state.entries.length) return state.entries;
    const response = await fetch("/api/entries");
    const data = await response.json();
    state.entries = data.entries || [];
    return state.entries;
  }

  async function renderIndex(letter) {
    setVolume("VOL. 01 • GRAND REGISTER");
    setStatus("Grand Register (A–Z Index)  |  Choose a name or subject. Stub entries are flagged cleanly.");
    const entries = await loadEntries();
    const groups = {};
    const allItems = [];
    const seenSlugs = new Set();
    const stubSlugs = new Set(((CONTENT.articles && CONTENT.articles.stubs) || []).map((s) => s && s.slug).filter(Boolean));
    // Reconcile duplicate #/timeline stub markers when full article exists (AVRO 1938, St. Petersburg 1914)
    const duplicateTimelineIds = new Set(["event.avro-1938", "event.st-petersburg-1914"]);
    entries.forEach((entry) => {
      if (String(entry.route || "").startsWith("#/catalog/")) return;
      if (duplicateTimelineIds.has(entry.id)) return;
      if (entry.route === "#/timeline" && (entry.title === "AVRO 1938" || entry.title === "St. Petersburg 1914")) return;
      const slug = String(entry.route || "").split("/").pop();
      if (slug) seenSlugs.add(slug);
      const item = stubSlugs.has(slug) ? { ...entry, isStub: true } : entry;
      allItems.push(item);
    });
    ((CONTENT.articles && CONTENT.articles.stubs) || []).forEach((stub) => {
      if (!stub || !stub.slug || seenSlugs.has(stub.slug)) return;
      seenSlugs.add(stub.slug);
      const display = stub.sort_name || stub.title || stub.slug;
      const rawLetter = String(display).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").charAt(0).toUpperCase();
      const key = /[A-Z]/.test(rawLetter) ? rawLetter : "#";
      allItems.push({
        route: `#/article/${stub.slug}`,
        kind: stub.kind || "person",
        title: stub.title || stub.slug,
        sort_name: stub.sort_name || stub.title || stub.slug,
        letter: key,
        isStub: true,
      });
    });

    const idxType = state.indexType || "all";
    const idxSort = state.indexSort || "az";
    const idxQuery = (state.indexQuery || "").trim().toLowerCase();
    const filteredItems = allItems.filter((entry) => {
      if (idxType === "stubs" && !entry.isStub) return false;
      if (idxType !== "all" && idxType !== "stubs" && entry.kind !== idxType) return false;
      if (idxQuery) {
        const hay = `${entry.title || ""} ${entry.sort_name || ""} ${entry.kind || ""}`.toLowerCase();
        if (!hay.includes(idxQuery)) return false;
      }
      return true;
    });
    filteredItems.forEach((entry) => {
      const key = idxSort === "type" ? kindLabel(entry.kind) : (entry.letter || "#");
      (groups[key] ||= []).push(entry);
    });

    const active = letter ? String(letter).toUpperCase() : "";
    const strip = ["All", ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("")]
      .map((ch) => {
        const href = ch === "All" ? "#/index" : `#/index?letter=${ch}`;
        const pressed = ch === "All" ? !active : active === ch;
        const testid = ch === "All" ? "index-letter-all" : `index-letter-${ch}`;
        return `<a href="${href}" class="index-letter${pressed ? " is-active" : ""}" data-testid="${testid}" aria-current="${pressed ? "true" : "false"}">${ch}</a>`;
      })
      .join("");
    const typePills = [
      ["all", "All"],
      ["person", "People"],
      ["event", "Events"],
      ["topic", "Topics"],
      ["game", "Games"],
      ["place", "Places"],
      ["opening", "Openings"],
      ["stubs", "Stubs only"],
    ]
      .map(([val, lbl]) => `<button type="button" class="tb-btn idx-type-btn${idxType === val ? " is-active" : ""}" data-index-type="${val}" data-testid="index-type-${val}" aria-pressed="${idxType === val}">${lbl}</button>`)
      .join("");
    const mode = getViewMode("index");
    const rawLetters = active && idxSort !== "type" ? [active] : Object.keys(groups).sort((a, b) => (idxSort === "za" ? b.localeCompare(a) : a.localeCompare(b)));
    const html = rawLetters
      .map((ch) => {
        const sortedItems = [...(groups[ch] || [])].sort((a, b) => {
          const ka = String(a.kind === "person" ? (a.sort_name || a.title) : a.title);
          const kb = String(b.kind === "person" ? (b.sort_name || b.title) : b.title);
          return idxSort === "za" ? kb.localeCompare(ka, undefined, { sensitivity: "base" }) : ka.localeCompare(kb, undefined, { sensitivity: "base" });
        });
        const isStubsOnly = idxType === "stubs";
        const groupList = sortedItems;
        const items = groupList
          .map((entry) => {
            const label = kindLabel(entry.kind);
            const displayTitle = entry.kind === "person" ? (entry.sort_name || entry.title) : entry.title;
            const stubBadge = entry.isStub ? `<span class="entity-pill entity-pill-stub" data-testid="entity-pill-stub">Stub</span>` : "";
            if (isStubsOnly && mode !== "list") {
              return `<div class="index-entry is-stub-card">
                <a href="${entry.route}">${escapeHtml(displayTitle)}</a>
                <span class="stub-card-meta">${escapeHtml(label)} · <span class="entity-pill entity-pill-stub" data-testid="entity-pill-stub">Stub</span></span>
              </div>`;
            }
            return `<div class="index-entry${mode === "list" ? " is-list-row" : ""}">
              <a href="${entry.route}">${escapeHtml(displayTitle)}</a>
              <span class="entity-pill-group"><span class="entity-pill entity-pill-${escapeHtml(entry.kind)}" data-testid="entity-pill-${escapeHtml(entry.kind)}">${escapeHtml(label)}</span>${stubBadge}</span>
            </div>`;
          })
          .join("");
        const gridCls = mode === "list" ? "index-list-rows" : (isStubsOnly ? "index-card-grid is-stubs-grid" : "index-card-grid");
        return `<section class="letter-block"><h2>${escapeHtml(ch)}<span class="letter-count">· ${groupList.length}</span></h2><div class="${gridCls}">${items || "<p>No entries.</p>"}</div></section>`;
      })
      .join("");
    main.innerHTML = `<section class="paper-view" data-view="index">
      <div class="view-head-row">
        <div>
          <h1>Grand Register <span class="source-note">(A–Z Index)</span></h1>
          <p>Historical spellings are preserved. Showing ${filteredItems.length} entries.</p>
        </div>
        ${renderViewToggle("index")}
      </div>
      <div class="index-controls" data-testid="index-controls">
        <div class="index-type-pills" role="group" aria-label="Filter by type">${typePills}</div>
        <div class="index-sort-search">
          <input type="search" id="index-quick-filter" data-testid="index-quick-filter" placeholder="Quick filter…" value="${escapeHtml(state.indexQuery || "")}" aria-label="Quick filter Grand Register" />
          <select id="index-sort" data-testid="index-sort" aria-label="Sort order">
            <option value="az"${idxSort === "az" ? " selected" : ""}>Sort: A–Z</option>
            <option value="za"${idxSort === "za" ? " selected" : ""}>Sort: Z–A</option>
            <option value="type"${idxSort === "type" ? " selected" : ""}>Grouped by Type</option>
          </select>
        </div>
      </div>
      <nav class="index-letter-strip" aria-label="A to Z letter filter" data-testid="index-letter-strip">${strip}</nav>
      <div class="index-groups${mode === "list" ? " is-list" : ""}">${html || "<p>No entries match this filter.</p>"}</div>
    </section>`;
    main.querySelectorAll("[data-index-type]").forEach((btn) => {
      btn.addEventListener("click", () => { state.indexType = btn.dataset.indexType; renderIndex(letter); });
    });
    const sortEl = $("#index-sort");
    if (sortEl) sortEl.addEventListener("change", () => { state.indexSort = sortEl.value; renderIndex(letter); });
    const qEl = $("#index-quick-filter");
    if (qEl) {
      qEl.addEventListener("input", () => {
        state.indexQuery = qEl.value;
        renderIndex(letter);
        const again = $("#index-quick-filter");
        if (again) { again.focus(); again.setSelectionRange(again.value.length, again.value.length); }
      });
    }
  }

  function relatedLinksForPlace(place) {
    const related = (place.related_ids || [])
      .map((id) => CONTENT.entities[id])
      .filter(Boolean);
    const games = gamesForEntity(place.id, "place");
    games.forEach((game) => {
      const entity = CONTENT.entities[game.id];
      if (entity && !related.some((item) => item.id === entity.id)) related.push(entity);
    });
    return related
      .map((item) => {
        const href = item.kind === "game" ? (CONTENT.games[item.id] || {}).route || item.route : item.route;
        return `<a href="${escapeHtml(href)}">${escapeHtml(item.title)}</a>`;
      })
      .join("");
  }

  function cleanPlainProse(text, { preserveParagraphs = false } = {}) {
    let out = String(text || "");
    out = out.replace(/^[ \t]*#{1,6}[ \t]+/gm, "");
    out = out.replace(/\[\[([a-z0-9-]+)\]\]/g, (_, slug) => titleForSlug(slug));
    out = out.replace(/\[(?:(?:CH|PL|GM|BK|WH|IM)-\d+|CIT-[A-Z0-9-]+)\]/g, "");
    let prev;
    do {
      prev = out;
      out = out.replace(/`([^`]+)`/g, "$1");
      out = out.replace(/\*\*([\s\S]+?)\*\*/g, "$1");
      out = out.replace(/\*([^*\n]+)\*/g, "$1");
    } while (out !== prev);
    out = out.replace(/`|\*\*|\*/g, "");
    if (preserveParagraphs) {
      return out
        .split(/\n{2,}/)
        .map((block) => block.replace(/\s+([.,;:])/g, "$1").replace(/[ \t\r\n]+/g, " ").trim())
        .filter(Boolean)
        .join("\n\n");
    }
    out = out.replace(/\s+([.,;:])/g, "$1");
    out = out.replace(/\s+/g, " ").trim();
    return out;
  }

  function renderAtlas() {
    setVolume("VOL. 01 • THE LONG DIAGONAL");
    const allPlaces = Object.values(CONTENT.entities || {}).filter((item) => item.kind === "place");
    const query = (state.atlasQuery || "").trim().toLowerCase();
    const region = state.atlasRegion || "all";
    const sort = state.atlasSort || "az";
    const mode = localStorage.getItem("chessopedia-view-atlas") || "cards";

    const placeLinks = (place) => {
      const slugs = place.linked_articles || [];
      if (slugs.length) {
        return slugs.map((slug) => ({
          href: routeForSlug(slug),
          label: titleForSlug(slug),
        }));
      }
      const related = (place.related_ids || []).map((id) => CONTENT.entities[id]).filter(Boolean);
      gamesForEntity(place.id, "place").forEach((game) => {
        const entity = CONTENT.entities[game.id];
        if (entity && !related.some((item) => item.id === entity.id)) related.push(entity);
      });
      return related.map((item) => ({
        href: item.kind === "game" ? (CONTENT.games[item.id] || {}).route || item.route : item.route,
        label: item.title,
      }));
    };

    const parseEraYear = (place) => {
      const m = String(place.era_span || "").match(/(\d{3,4})/);
      return m ? Number(m[1]) : 9999;
    };

    const filtered = allPlaces.filter((place) => {
      if (region !== "all" && (place.region || "Other") !== region) return false;
      if (query) {
        const hay = `${place.title || ""} ${place.country || ""} ${place.region || ""} ${place.era_span || ""} ${place.summary || ""}`.toLowerCase();
        if (!hay.includes(query)) return false;
      }
      return true;
    }).sort((a, b) => {
      if (sort === "linked") return placeLinks(b).length - placeLinks(a).length || String(a.title).localeCompare(String(b.title));
      if (sort === "era") return parseEraYear(a) - parseEraYear(b) || String(a.title).localeCompare(String(b.title));
      return String(a.title || "").localeCompare(String(b.title || ""));
    });

    setStatus(`The Long Diagonal  |  ${filtered.length} of ${allPlaces.length} chess places.`);

    const regionPills = ["all", "Historic Centers", "Europe", "Americas", "Asia & Middle East"]
      .map((r) => {
        const label = r === "all" ? "All regions" : r;
        const tid = r === "all" ? "all" : r.toLowerCase().replace(/[^a-z0-9]+/g, "-");
        return `<button type="button" class="tb-btn idx-type-btn${region === r ? " is-active" : ""}" data-atlas-region="${escapeHtml(r)}" data-testid="atlas-region-${tid}" aria-pressed="${region === r}">${escapeHtml(label)}</button>`;
      })
      .join("");

    const modeToggle = `<div class="view-toggle" role="group" aria-label="Atlas display mode" data-testid="view-toggle-atlas">
      <button type="button" class="tb-btn view-toggle-btn${mode === "cards" ? " is-active" : ""}" data-atlas-mode="cards" aria-pressed="${mode === "cards"}">Cards</button>
      <button type="button" class="tb-btn view-toggle-btn${mode === "list" ? " is-active" : ""}" data-atlas-mode="list" aria-pressed="${mode === "list"}">List</button>
    </div>`;

    const bodyContent = !filtered.length
      ? `<p class="empty-note">No places match the current search and region filter.</p>`
      : mode === "list"
        ? `<div class="atlas-list" data-testid="atlas-place-list">
            <div class="atlas-list-head" aria-hidden="true"><span>Place</span><span>Country</span><span>Region</span><span>Date</span><span class="atlas-link-count">Linked</span></div>
            ${filtered.map((place) => {
            const links = placeLinks(place);
            return `<div class="atlas-list-row" data-testid="place-card-${escapeHtml(place.id)}">
              <strong>${escapeHtml(place.title)}</strong>
              <span class="source-note">${escapeHtml(place.country || "")}</span>
              <span class="entity-pill entity-pill-place">${escapeHtml(place.region || "Place")}</span>
              <span class="source-note">${escapeHtml(place.era_span || "")}</span>
              <span class="source-note atlas-link-count">${links.length} linked</span>
            </div>`;
          }).join("")}</div>`
        : `<div class="atlas-card-grid" data-testid="atlas-place-grid">${filtered.map((place) => {
            const links = placeLinks(place);
            const linksHtml = links.map((l) => `<a href="${escapeHtml(l.href)}">${escapeHtml(l.label)}</a>`).join("");
            const rawSummary = cleanPlainProse(place.summary || "");
            const shortSummary = rawSummary.length > 180 ? `${rawSummary.slice(0, 177).trim()}…` : rawSummary;
            const fullSummaryHtml = escapeHtml(cleanPlainProse(place.summary || ""));
            const detailBodyHtml = place.body
              ? escapeHtml(cleanPlainProse(place.body || "", { preserveParagraphs: true }))
                  .split(/\n{2,}/)
                  .map((b) => {
                    const t = b.trim();
                    if (!t) return "";
                    return t.length <= 48 && !/[.!?]$/.test(t) ? `<h3 class="place-subheading">${t}</h3>` : `<p class="source-note">${t}</p>`;
                  })
                  .join("")
              : `<p class="source-note">${fullSummaryHtml}</p>`;
            const cites = (place.citations || []).map((id) => cite(id)).join(" ");
            return `<article class="atlas-card" data-testid="place-card-${escapeHtml(place.id)}">
              <div class="atlas-card-head">
                <span class="entity-pill entity-pill-place">${escapeHtml(place.region || "Place")}</span>
                ${place.country ? `<span class="atlas-country">${escapeHtml(place.country)}</span>` : ""}
              </div>
              <h2>${escapeHtml(place.title)}</h2>
              ${place.era_span ? `<p class="atlas-era">${escapeHtml(place.era_span)}</p>` : ""}
              <p class="atlas-summary">${escapeHtml(shortSummary)}</p>
              <div class="atlas-card-foot">
                <span class="source-note">${links.length} linked article${links.length === 1 ? "" : "s"}</span>
                ${place.coordinates === null ? `<span class="source-note">Coords pending</span>` : ""}
              </div>
              <details class="atlas-details">
                <summary>Open details</summary>
                ${detailBodyHtml}
                ${cites ? `<p class="source-note">${cites}</p>` : ""}
                ${linksHtml ? `<div class="place-related"><div class="label">LINKED ARTICLES</div><div class="links">${linksHtml}</div></div>` : ""}
              </details>
            </article>`;
          }).join("")}</div>`;

    main.innerHTML = `<section class="paper-view atlas-view" data-view="atlas">
      <div class="view-head-row">
        <div>
          <div class="kicker">LONG DIAGONAL • WORLD ATLAS</div>
          <h1>The Long Diagonal <span class="source-note">(World Atlas)</span></h1>
          <p>Explore ${allPlaces.length} historic chess centers across the globe. Interactive offline map tiles remain deferred until licensed map data is cleared, and coordinates stay omitted until verified.</p>
        </div>
        ${modeToggle}
      </div>
      <div class="index-controls" data-testid="atlas-controls">
        <div class="index-type-pills" role="group" aria-label="Filter by region">${regionPills}</div>
        <div class="index-sort-search">
          <input type="search" id="atlas-search" data-testid="atlas-search" placeholder="Search places…" value="${escapeHtml(state.atlasQuery || "")}" aria-label="Search atlas places" />
          <select id="atlas-sort" data-testid="atlas-sort" aria-label="Sort places">
            <option value="az"${sort === "az" ? " selected" : ""}>Sort: A–Z</option>
            <option value="linked"${sort === "linked" ? " selected" : ""}>Sort: Most linked</option>
            <option value="era"${sort === "era" ? " selected" : ""}>Sort: Earliest era</option>
          </select>
        </div>
      </div>
      ${bodyContent}
    </section>`;

    main.querySelectorAll("[data-atlas-region]").forEach((btn) => {
      btn.addEventListener("click", () => { state.atlasRegion = btn.dataset.atlasRegion; renderAtlas(); });
    });
    main.querySelectorAll("[data-atlas-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        try { localStorage.setItem("chessopedia-view-atlas", btn.dataset.atlasMode); } catch (_) {}
        renderAtlas();
      });
    });
    const as = $("#atlas-search");
    if (as) as.addEventListener("input", () => { state.atlasQuery = as.value; renderAtlas(); const a = $("#atlas-search"); if (a) { a.focus(); a.setSelectionRange(a.value.length, a.value.length); } });
    const aso = $("#atlas-sort");
    if (aso) aso.addEventListener("change", () => { state.atlasSort = aso.value; renderAtlas(); });
  }

  function safeExternalUrl(url) {
    const raw = String(url || "").trim();
    return /^https?:\/\/\S+$/i.test(raw) ? raw : "";
  }

  function pressCoverageForSlug(slug) {
    const press = CONTENT.press || {};
    const all = [...(press.newspaper_coverage || []), ...(press.magazine_coverage || [])];
    return all
      .filter((item) => (item.related_subjects || []).some((sub) => sub && sub.slug === slug))
      .sort((a, b) => String(a.date || "").localeCompare(String(b.date || "")));
  }

  function pressHeadlineInfo(raw, item) {
    const text = String(raw || "").trim();
    const isPending = !text || /^\[.*pending.*\]$/i.test(text);
    if (!isPending) {
      return { html: escapeHtml(text), isPending: false };
    }
    // Extract descriptive subject after em-dash/hyphen inside bracketed placeholder
    const inner = text.replace(/^\[|\]$/g, "").trim();
    const dashMatch = inner.match(/[—–-]\s*(.+)$/);
    if (dashMatch && dashMatch[1].trim() && !/^pending/i.test(dashMatch[1].trim())) {
      return { html: escapeHtml(dashMatch[1].trim()), isPending: true };
    }
    // Fallback for bare "[exact headline pending direct fetch]": derive from related_subjects or summary
    const subs = ((item && item.related_subjects) || []).map((s) => (s && (s.name || s.slug)) || "").filter(Boolean);
    if (subs.length) {
      const label = subs.length <= 2 ? subs.join(" & ") : `${subs[0]}, ${subs[1]} (+${subs.length - 2})`;
      return { html: escapeHtml(label), isPending: true };
    }
    const summary = String((item && item.original_summary) || "").trim();
    if (summary) {
      const firstClause = summary.split(/[.!?]/)[0].trim();
      const short = firstClause.length > 76 ? `${firstClause.slice(0, 73).replace(/\s+\S*$/, "")}…` : firstClause;
      return { html: escapeHtml(short), isPending: true };
    }
    return { html: `<em>Archival report</em>`, isPending: true };
  }

  function pressHeadlineHtml(raw, item) {
    return pressHeadlineInfo(raw, item).html;
  }

  function pressPublicationHtml(raw) {
    const text = String(raw || "").trim();
    if (!text || /^\[.*pending.*\]$/i.test(text)) {
      return `<em>Archival publication pending confirmation</em>`;
    }
    return escapeHtml(text);
  }

  function pressRightsInfo(status) {
    if (status === "public_domain_us") {
      return { label: "US Public Domain", cls: " is-pd" };
    }
    if (status === "public_domain_us_candidate" || status === "HOLD_non_us_pre_1931_pending_scan") {
      return { label: "PD Candidate · Pending Scan", cls: " is-pending-scan" };
    }
    return { label: "Citation & Summary Only", cls: "" };
  }

  function renderArticlePressCoverage(slug, prefiltered) {
    const items = Array.isArray(prefiltered) ? prefiltered : pressCoverageForSlug(slug);
    if (!items.length) return "";
    const cards = items
      .map((item) => {
        const isPd = item.rights_status === "public_domain_us";
        const rights = pressRightsInfo(item.rights_status);
        const pendingPill = !item.access_date
          ? `<span class="rights-pill is-pending-check">Pending direct check</span>`
          : "";
        const safeUrl = safeExternalUrl(item.source_url);
        const excerpt = isPd && item.public_domain_excerpt
          ? `<blockquote class="article-press-excerpt">${escapeHtml(item.public_domain_excerpt)}</blockquote>`
          : "";
        const link = safeUrl
          ? `<p class="article-press-link"><a href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">Source record ↗</a></p>`
          : "";
        const hInfo = pressHeadlineInfo(item.headline, item);
        const headlinePendingPill = hInfo.isPending
          ? `<span class="rights-pill is-pending-check">Headline pending scan</span>`
          : "";
        return `<article class="article-press-item" data-testid="article-press-${escapeHtml(item.id || "")}">
          <div class="article-press-meta">
            <strong>${pressPublicationHtml(item.publication)}</strong>
            <span>${escapeHtml(item.date || "Date pending")}</span>
            <span class="rights-pill${rights.cls}">${escapeHtml(rights.label)}</span>
            ${pendingPill}
            ${headlinePendingPill}
          </div>
          <h3>${hInfo.html}</h3>
          <p>${escapeHtml(item.original_summary || "")}</p>
          ${excerpt}
          ${link}
        </article>`;
      })
      .join("");
    return `<section id="contemporary-press" class="article-press" data-testid="article-press-coverage">
      <h2>Contemporary &amp; Press Coverage</h2>
      <p class="source-note">Verified newspaper and magazine records linked to this entry. Excerpts appear only for verified U.S. public-domain items.</p>
      <div class="article-press-list">${cards}</div>
    </section>`;
  }

  function coverageRightsLabel(status) {
    return pressRightsInfo(status).label;
  }

  function renderCoverage(kind) {
    const newspaper = kind === "newspaper";
    const view = newspaper ? "newspapers" : "magazines";
    const title = newspaper ? "The Clippings Desk — Newspapers" : "The Clippings Desk — Magazines";
    const rows = ((CONTENT.press || {})[newspaper ? "newspaper_coverage" : "magazine_coverage"] || []);
    const queryKey = newspaper ? "newspaperQuery" : "magazineQuery";
    const subjectKey = newspaper ? "newspaperSubject" : "magazineSubject";
    const eraKey = newspaper ? "newspaperEra" : "magazineEra";
    const pubKey = newspaper ? "newspaperPub" : "magazinePub";
    const rightsKey = newspaper ? "newspaperRights" : "magazineRights";
    const sortKey = newspaper ? "newspaperSort" : "magazineSort";
    const query = (state[queryKey] || "").trim().toLowerCase();
    const subject = state[subjectKey] || "";
    const era = state[eraKey] || "";
    const pub = state[pubKey] || "";
    const rightsFilter = state[rightsKey] || "";
    const sortOrder = state[sortKey] || "oldest";
    const yearOf = (d) => { const m = String(d || "").match(/\d{4}/); return m ? Number(m[0]) : 9999; };
    const filtered = rows.filter((item) => {
      const hay = [item.publication, item.headline, item.author, item.date, item.original_summary]
        .concat((item.related_subjects || []).map((subjectRow) => subjectRow.name || subjectRow.slug))
        .join(" ")
        .toLowerCase();
      if (query && !hay.includes(query)) return false;
      if (subject && !(item.related_subjects || []).some((subjectRow) => subjectRow.slug === subject)) return false;
      if (pub && item.publication !== pub) return false;
      if (rightsFilter && pressRightsInfo(item.rights_status).label !== rightsFilter) return false;
      if (era) {
        const y = yearOf(item.date);
        if (era === "pre1900" && !(y < 1900)) return false;
        if (era === "1900-1945" && !(y >= 1900 && y <= 1945)) return false;
        if (era === "1946-1999" && !(y >= 1946 && y <= 1999)) return false;
        if (era === "2000-2026" && !(y >= 2000 && y <= 2026)) return false;
      }
      return true;
    }).sort((a, b) => {
      const da = String(a.date || "");
      const db = String(b.date || "");
      return sortOrder === "newest" ? db.localeCompare(da) : da.localeCompare(db);
    });
    const subjects = [];
    const pubOptionLabel = (p) => {
      const text = String(p || "").trim();
      if (/^\[.*pending direct fetch.*\]$/i.test(text)) {
        return `${text.replace(/^\[|\]$/g, "").split(/\s*[—–-]\s*exact contemporary issue/i)[0].trim()} (Pending)`;
      }
      return text;
    };
    const pubs = [...new Set(rows.map((item) => item.publication).filter(Boolean))].sort((a, b) => pubOptionLabel(a).localeCompare(pubOptionLabel(b)));
    const rightsLabels = [...new Set(rows.map((item) => pressRightsInfo(item.rights_status).label).filter(Boolean))].sort();
    rows.forEach((item) => {
      (item.related_subjects || []).forEach((subjectRow) => {
        if (subjectRow.slug && !subjects.some((entry) => entry.slug === subjectRow.slug)) subjects.push(subjectRow);
      });
    });
    setVolume("VOL. 01 • THE CLIPPINGS DESK");
    setStatus(`${title}  |  ${filtered.length} of ${rows.length} entries.`);
    main.innerHTML = `<section class="paper-view" data-view="${view}">
      <h1>${title}</h1>
      <p>Verified coverage records. Copyrighted articles are cited and summarized in original prose. Public-domain excerpts appear only when a verified excerpt is present.</p>
      <form class="coverage-filters" data-testid="${view}-filters">
        <label>Search <input type="search" data-testid="${view}-search" value="${escapeHtml(state[queryKey] || "")}" /></label>
        <label>Subject
          <select data-testid="${view}-subject">
            <option value="">All subjects</option>
            ${subjects.map((item) => `<option value="${escapeHtml(item.slug)}"${item.slug === subject ? " selected" : ""}>${escapeHtml(item.name || item.slug)}</option>`).join("")}
          </select>
        </label>
        <label>Era
          <select data-testid="${view}-era">
            <option value="">All eras</option>
            <option value="pre1900"${era === "pre1900" ? " selected" : ""}>Pre-1900</option>
            <option value="1900-1945"${era === "1900-1945" ? " selected" : ""}>1900–1945</option>
            <option value="1946-1999"${era === "1946-1999" ? " selected" : ""}>1946–1999</option>
            <option value="2000-2026"${era === "2000-2026" ? " selected" : ""}>2000–2026</option>
          </select>
        </label>
        <label>Publication
          <select data-testid="${view}-publication">
            <option value="">All publications</option>
            ${pubs.map((p) => `<option value="${escapeHtml(p)}"${p === pub ? " selected" : ""}>${escapeHtml(pubOptionLabel(p))}</option>`).join("")}
          </select>
        </label>
        <label>Rights
          <select data-testid="${view}-rights">
            <option value="">All statuses</option>
            ${rightsLabels.map((lbl) => `<option value="${escapeHtml(lbl)}"${lbl === rightsFilter ? " selected" : ""}>${escapeHtml(lbl)}</option>`).join("")}
          </select>
        </label>
        <label>Sort
          <select data-testid="${view}-sort">
            <option value="oldest"${sortOrder === "oldest" ? " selected" : ""}>Oldest first</option>
            <option value="newest"${sortOrder === "newest" ? " selected" : ""}>Newest first</option>
          </select>
        </label>
      </form>
      <div class="coverage-list">
        ${filtered.map((item) => {
          const rights = pressRightsInfo(item.rights_status);
          const pendingPill = !item.access_date ? `<span class="rights-pill is-pending-check">Pending direct check</span>` : "";
          const excerpt = item.rights_status === "public_domain_us" && item.public_domain_excerpt
            ? `<blockquote>${escapeHtml(item.public_domain_excerpt)}</blockquote>`
            : "";
          const hInfo = pressHeadlineInfo(item.headline, item);
          const headlinePendingPill = hInfo.isPending ? `<span class="rights-pill is-pending-check">Headline pending scan</span>` : "";
          return `<article class="coverage-card" data-testid="coverage-${escapeHtml(item.id)}">
          <div class="coverage-meta">
            <strong>${pressPublicationHtml(item.publication)}</strong>
            <span>${escapeHtml(item.date || "Date pending")}</span>
            <span class="rights-pill${rights.cls}">${escapeHtml(rights.label)}</span>
            ${pendingPill}
            ${headlinePendingPill}
          </div>
          <h2>${hInfo.html}</h2>
          <p class="source-note">${escapeHtml(item.author || "Author pending")}</p>
          <p>${escapeHtml(item.original_summary || "")}</p>
          ${excerpt}
          <div class="links">${(item.related_subjects || []).map((subjectRow) => `<a href="${escapeHtml(routeForSlug(subjectRow.slug))}">${escapeHtml(subjectRow.name || subjectRow.slug)}</a>`).join("")}</div>
        </article>`;
        }).join("") || "<p>No coverage records match this filter.</p>"}
      </div>
    </section>`;
    const search = main.querySelector(`[data-testid="${view}-search"]`);
    const bindSelect = (tid, key) => {
      const el = main.querySelector(`[data-testid="${view}-${tid}"]`);
      if (el) el.addEventListener("change", () => { state[key] = el.value; renderCoverage(kind); });
    };
    if (search) {
      search.addEventListener("input", () => {
        state[queryKey] = search.value;
        renderCoverage(kind);
        const again = main.querySelector(`[data-testid="${view}-search"]`);
        if (again) {
          again.focus();
          again.setSelectionRange(again.value.length, again.value.length);
        }
      });
    }
    bindSelect("subject", subjectKey);
    bindSelect("era", eraKey);
    bindSelect("publication", pubKey);
    bindSelect("rights", rightsKey);
    bindSelect("sort", sortKey);
  }

  function renderAchievements() {
    const rows = CONTENT.achievements || [];
    const scope = state.achievementScope || "all";
    const category = state.achievementCategory || "";
    const filtered = rows.filter((item) => {
      const institutional = item.category === "institutional_milestone";
      if (scope === "individual" && institutional) return false;
      if (scope === "institutional" && !institutional) return false;
      if (category && item.category !== category) return false;
      return true;
    });
    const categories = [...new Set(rows.map((item) => item.category).filter(Boolean))];
    setVolume("VOL. 01 • ACHIEVEMENTS");
    setStatus(`Achievements  |  ${filtered.length} of ${rows.length} verified entries.`);
    main.innerHTML = `<section class="paper-view" data-view="achievements">
      <h1>Achievements</h1>
      <p>Verified individual achievements and institutional milestones. Dates and figures are shown only when the source record includes them.</p>
      <form class="coverage-filters" data-testid="achievements-filters">
        <label>Scope
          <select data-testid="achievements-scope">
            <option value="all"${scope === "all" ? " selected" : ""}>All</option>
            <option value="individual"${scope === "individual" ? " selected" : ""}>Individual</option>
            <option value="institutional"${scope === "institutional" ? " selected" : ""}>Institutional</option>
          </select>
        </label>
        <label>Category
          <select data-testid="achievements-category">
            <option value="">All categories</option>
            ${categories.map((item) => `<option value="${escapeHtml(item)}"${item === category ? " selected" : ""}>${escapeHtml(item.replace(/_/g, " "))}</option>`).join("")}
          </select>
        </label>
      </form>
      <div class="coverage-list">
        ${filtered.map((item) => {
          const subject = item.person_or_subject || {};
          const figures = item.verified_figures || {};
          const figureBits = Object.entries(figures)
            .filter(([, value]) => value !== null && typeof value !== "object")
            .slice(0, 6)
            .map(([key, value]) => `<span class="figure-pill">${escapeHtml(titleCaseLabel(key))}: ${escapeHtml(String(value))}</span>`)
            .join("");
          const cites = (item.citations || [])
            .map((citation) => `<li id="achievement-cite-${escapeHtml(citation.id || "")}" data-testid="achievement-cite-${escapeHtml(citation.id || "")}">${citation.id ? cite(citation.id) : ""} ${escapeHtml(citation.author || "")}. ${escapeHtml(citation.title || "")}. ${escapeHtml(citation.publication || "")}${citation.date ? `, ${escapeHtml(citation.date)}` : ""}.</li>`)
            .join("");
          return `<article class="coverage-card" data-testid="achievement-${escapeHtml(item.slug)}">
            <div class="coverage-meta">
              <span>${escapeHtml(item.date || String(item.year || "Date pending"))}</span>
              <span class="rights-pill">${escapeHtml((item.category || "").replace(/_/g, " "))}</span>
            </div>
            <h2>${escapeHtml(item.title || item.slug)}</h2>
            <p>${subject.slug ? `<a href="${escapeHtml(routeForSlug(subject.slug))}">${escapeHtml(subject.name || subject.slug)}</a>` : ""}</p>
            ${figureBits ? `<p class="achievement-figures">${figureBits}</p>` : ""}
            <p>${formatRichText(item.summary || "")}</p>
            ${item.historical_significance ? `<p>${formatRichText(item.historical_significance)}</p>` : ""}
            ${cites ? `<ul class="achievement-cites">${cites}</ul>` : ""}
          </article>`;
        }).join("")}
      </div>
    </section>`;
    const scopeEl = main.querySelector("[data-testid=achievements-scope]");
    const categoryEl = main.querySelector("[data-testid=achievements-category]");
    if (scopeEl) scopeEl.addEventListener("change", () => {
      state.achievementScope = scopeEl.value;
      renderAchievements();
    });
    if (categoryEl) categoryEl.addEventListener("change", () => {
      state.achievementCategory = categoryEl.value;
      renderAchievements();
    });
  }

  function catalogStatusPill(item) {
    if (item.full_article) return `<span class="rights-pill">Full article</span>`;
    if (item.encyclopedia_stub || item.overlap) {
      if (item.verified_stub) return `<span class="rights-pill">Verified stub</span>`;
      return `<span class="rights-pill">Stub</span>`;
    }
    if (item.verified_stub) return `<span class="rights-pill">Verified stub</span>`;
    return `<span class="catalog-lead-pill">Index lead · Awaiting dossier</span>`;
  }

  async function renderCatalog(slug) {
    const rows = CONTENT.catalog || [];
    if (slug) {
      const item = rows.find((entry) => entry.slug === slug);
      setVolume("VOL. 01 • CATALOG");
      setStatus(`The Tournament Hall (Catalog)  |  ${item ? item.title : "Entry not found"}`);
      if (!item) {
        main.innerHTML = `<section class="paper-view"><h1>Catalog entry not found</h1></section>`;
        return;
      }
      const flag = item.full_article
        ? `<span class="rights-pill" data-testid="catalog-full-flag">Full article</span>`
        : item.verified_stub
          ? `<div class="stub-flag catalog-verified" data-testid="catalog-verified-flag">Verified stub</div>`
          : `<span class="catalog-lead-pill">Index lead · Awaiting dossier</span>`;
      const targetArtSlug = item.article_slug || item.slug;
      main.innerHTML = `<article class="article-view" data-view="catalog" data-catalog="${escapeHtml(slug)}">
        <h1>${escapeHtml(item.title)}</h1>
        ${flag}
        <p>${escapeHtml(item.notes || item.pgnmentor_label || "")}</p>
        <p class="source-note">${escapeHtml(item.kind)} · ${item.full_article ? "Full encyclopedia article available" : item.verified_stub ? "Verified PGN Mentor stub" : "Index lead awaiting dossier verification"}</p>
        ${(item.full_article || item.overlap) ? `<p><a href="#/article/${escapeHtml(targetArtSlug)}">Open the encyclopedia article</a></p>` : ""}
        <p><a href="#/catalog">Back to the catalog</a></p>
      </article>`;
      await attachCollectionSections({ slug, kind: item.kind, entityId: item.id });
      return;
    }
    const kind = state.catalogKind || "all";
    const tier = state.catalogTier || "all";
    const query = (state.catalogQuery || "").trim().toLowerCase();
    let catMode = "cards";
    try {
      const stored = localStorage.getItem("chessopedia-view-catalog");
      if (stored === "cards" || stored === "list") catMode = stored;
    } catch (_) {}
    const filtered = rows
      .filter((item) => {
        if (kind !== "all" && item.kind !== kind) return false;
        if (tier === "verified" && !item.verified_stub) return false;
        if (tier === "catalog" && item.verified_stub) return false;
        if (query && !`${item.title} ${item.sort_name || ""} ${(item.aliases || []).join(" ")}`.toLowerCase().includes(query)) return false;
        return true;
      })
      .sort((a, b) => {
        const ka = String(a.kind === "person" ? (a.sort_name || a.title) : a.title);
        const kb = String(b.kind === "person" ? (b.sort_name || b.title) : b.title);
        return ka.localeCompare(kb, undefined, { sensitivity: "base" });
      });
    setVolume("VOL. 01 • CATALOG");
    setStatus(`PGN Mentor Catalog  |  ${filtered.length} of ${rows.length} entries.`);
    const shown = filtered.slice(0, 200);
    const catToggle = `<div class="view-toggle" role="group" aria-label="Catalog display mode" data-testid="view-toggle-catalog">
      <button type="button" class="tb-btn view-toggle-btn${catMode === "cards" ? " is-active" : ""}" data-catalog-mode="cards" data-testid="view-toggle-catalog-cards" aria-pressed="${catMode === "cards"}">Cards</button>
      <button type="button" class="tb-btn view-toggle-btn${catMode === "list" ? " is-active" : ""}" data-catalog-mode="list" data-testid="view-toggle-catalog-list" aria-pressed="${catMode === "list"}">List</button>
    </div>`;
    const bodyHtml = catMode === "list"
      ? `<div class="catalog-list" data-testid="catalog-list-rows">
          ${shown.map((item) => `<p class="catalog-row" data-testid="catalog-${escapeHtml(item.slug)}">
            <a href="${escapeHtml(item.route)}">${escapeHtml(item.kind === "person" ? (item.sort_name || item.title) : item.title)}</a>
            <span class="entity-pill">${escapeHtml(item.kind === "person" ? "Player" : "Event")}</span>
            ${catalogStatusPill(item)}
          </p>`).join("")}
        </div>`
      : `<div class="catalog-card-grid" data-testid="catalog-card-grid">
          ${shown.map((item) => `<article class="catalog-card" data-testid="catalog-${escapeHtml(item.slug)}">
            <a class="catalog-card-title" href="${escapeHtml(item.route)}">${escapeHtml(item.kind === "person" ? (item.sort_name || item.title) : item.title)}</a>
            <div class="catalog-card-meta">
              <span class="entity-pill">${escapeHtml(item.kind === "person" ? "Player" : "Event")}</span>
              ${catalogStatusPill(item)}
            </div>
          </article>`).join("")}
        </div>`;
    main.innerHTML = `<section class="paper-view" data-view="catalog">
      <div class="view-head-row">
        <div>
          <h1>PGN Mentor Catalog</h1>
          <p>Full encyclopedia articles, verified stubs, and index leads awaiting dossiers are marked clearly.</p>
        </div>
        ${catToggle}
      </div>
      <form class="coverage-filters" data-testid="catalog-filters">
        <label>Search <input type="search" data-testid="catalog-search" value="${escapeHtml(state.catalogQuery || "")}" /></label>
        <label>Kind
          <select data-testid="catalog-kind">
            <option value="all"${kind === "all" ? " selected" : ""}>Players and events</option>
            <option value="person"${kind === "person" ? " selected" : ""}>Players</option>
            <option value="event"${kind === "event" ? " selected" : ""}>Events</option>
          </select>
        </label>
        <label>Status
          <select data-testid="catalog-tier">
            <option value="all"${tier === "all" ? " selected" : ""}>All records</option>
            <option value="verified"${tier === "verified" ? " selected" : ""}>Verified stubs</option>
            <option value="catalog"${tier === "catalog" ? " selected" : ""}>Index leads</option>
          </select>
        </label>
      </form>
      <p class="source-note">Showing ${shown.length} of ${filtered.length} matching records.</p>
      ${bodyHtml}
    </section>`;
    main.querySelectorAll("[data-catalog-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        try { localStorage.setItem("chessopedia-view-catalog", btn.dataset.catalogMode); } catch (_) {}
        renderCatalog("");
      });
    });
    const search = main.querySelector("[data-testid=catalog-search]");
    const kindEl = main.querySelector("[data-testid=catalog-kind]");
    const tierEl = main.querySelector("[data-testid=catalog-tier]");
    if (search) search.addEventListener("input", () => {
      state.catalogQuery = search.value;
      renderCatalog("");
      const again = main.querySelector("[data-testid=catalog-search]");
      if (again) {
        again.focus();
        again.setSelectionRange(again.value.length, again.value.length);
      }
    });
    if (kindEl) kindEl.addEventListener("change", () => {
      state.catalogKind = kindEl.value;
      renderCatalog("");
    });
    if (tierEl) tierEl.addEventListener("change", () => {
      state.catalogTier = tierEl.value;
      renderCatalog("");
    });
  }

  function renderGames() {
    setVolume("VOL. 01 • GAME ARCHIVE");
    setStatus("Game Archive  |  Six verified historical games with PGN Mentor scores.");
    const mode = getViewMode("games");
    const gamesList = Object.values(CONTENT.games);
    const itemsHtml = mode === "list"
      ? `<div class="games-list" data-testid="games-list">${gamesList
          .map((game) => {
            const note = game.pgn_file ? "verified PGN" : "historical PGN pending";
            return `<div class="games-list-row">
              <a href="${escapeHtml(game.route)}" data-testid="game-link-${escapeHtml(game.id)}">${escapeHtml(game.title)}</a>
              <span class="source-note">${note}</span>
              ${game.pgn_pending ? `<span class="stub-flag">UNVERIFIED / INCOMPLETE</span>` : completenessFlag(game.completeness)}
            </div>`;
          })
          .join("")}</div>`
      : `<div class="games-card-grid" data-testid="games-cards">${gamesList
          .map((game) => {
            const note = game.pgn_file ? "verified PGN" : "historical PGN pending";
            return `<article class="game-archive-card">
              <h3><a href="${escapeHtml(game.route)}" data-testid="game-link-${escapeHtml(game.id)}">${escapeHtml(game.title)}</a></h3>
              <p class="source-note">${note}</p>
              ${game.pgn_pending ? `<span class="stub-flag">UNVERIFIED / INCOMPLETE</span>` : completenessFlag(game.completeness)}
            </article>`;
          })
          .join("")}</div>`;
    main.innerHTML = `<section class="paper-view" data-view="games">
      <div class="view-head-row">
        <div>
          <h1>Game Archive</h1>
          <p class="game-banner">Six verified historical games. Raw PGN Mentor scores are preserved verbatim; no moves have been edited.</p>
        </div>
        ${renderViewToggle("games")}
      </div>
      <p><button type="button" class="tb-btn" data-testid="import-pgn-collection" data-import-preset="custom">Import PGN collection…</button></p>
      <div data-testid="imported-collections"></div>
      ${itemsHtml}
    </section>`;
    fetchJson("/api/collections").then((payload) => {
      const host = main.querySelector("[data-testid=imported-collections]");
      if (!host) return;
      const extras = (payload.collections || []).filter((item) => item.source_type === "user_local_import");
      if (!extras.length) return;
      host.innerHTML = `<h2>Imported collections</h2>${extras.map((item) => `<p data-testid="imported-${escapeHtml(item.id)}">${escapeHtml(item.title)} · ${item.game_count} games · Imported by you from a local file; not reviewed</p>`).join("")}`;
    }).catch(() => {});
  }

  function extractCitationAuthor(citation) {
    const text = String(citation || "").trim();
    if (!text) return "Author pending";
    const alwaysAbbrevs = new Set(["ed", "eds", "cf", "ca", "st", "dr", "mr", "mrs", "ms", "vol", "no", "pp", "p", "u.s", "u.k"]);
    const personSuffixes = new Set(["jr", "sr"]);
    for (let i = 0; i < text.length; i += 1) {
      if (text[i] !== ".") continue;
      let end = i + 1;
      while (end < text.length && (text[end] === ")" || text[end] === '"' || text[end] === "”" || text[end] === "'")) {
        end += 1;
      }
      if (end >= text.length || !/\s/.test(text[end])) continue;
      const before = text.slice(0, i);
      const tokenMatch = before.match(/([A-Za-z.]+)$/);
      const token = tokenMatch ? tokenMatch[1].toLowerCase() : "";
      const isInitial = token.length === 1 && /^[a-z]$/.test(token);
      if (alwaysAbbrevs.has(token)) continue;
      if (personSuffixes.has(token) || isInitial) {
        const after = text.slice(end).trimStart();
        if (/^[(,;]|^(?:and\b|&)|^(?:[A-Z]|Jr|Sr)\.(?:,)?(?:\s|$)/.test(after)) continue;
      }
      const keepDot = personSuffixes.has(token) || isInitial;
      return (keepDot ? text.slice(0, end) : text.slice(0, end).replace(/\.$/, "")).trim() || "Author pending";
    }
    return text.replace(/\.$/, "").trim() || "Author pending";
  }

  function citationMeta(citation, source) {
    const text = String(citation || "");
    const yearMatch = text.match(/\b(1[0-9]{3}|20[0-9]{2})\b/);
    const creator = source && source.creator ? String(source.creator).trim() : "";
    const author = creator || extractCitationAuthor(text);
    return {
      author,
      year: yearMatch ? yearMatch[1] : "Year pending",
      publisher: text.includes("Quality Chess")
        ? "Quality Chess"
        : text.includes("Project Gutenberg")
          ? "Project Gutenberg"
          : "Publisher pending",
    };
  }

  function humanRightsLabel(status) {
    const map = {
      public_domain_us_candidate: "PD Candidate · Scan Pending",
      HOLD_non_us_pre_1931_pending_scan: "HOLD · Pre-1931 (Scan Pending)",
      metadata_and_summary_only: "Citation & Summary Only",
      copyrighted_citation_and_summary_only: "Citation & Summary Only",
      pending_direct_verification: "Pending direct check",
      original_factual_summary: "Original Factual Summary",
    };
    return map[status] || (status ? String(status).replace(/_/g, " ") : "Catalog Record");
  }

  function renderBackups() {
    setVolume("VOL. 01 • MAINTENANCE");
    setStatus("Backups & Settings  |  Create or restore local offline library snapshots.");
    main.innerHTML = `<section class="paper-view backups-view" data-view="backups" data-testid="backups-view">
      <div class="kicker">MAINTENANCE</div>
      <h1>Backups &amp; Settings</h1>
      <p>Create a local backup before major edits or restore a previously verified snapshot. All data stays strictly offline on this computer.</p>
      <div class="backup-meta-strip" data-testid="backup-meta-strip">
        <span data-testid="backup-count-summary">Snapshots: checking…</span>
        <span data-testid="backup-last-summary">Last backup: —</span>
        <span>Storage: Local offline app directory</span>
      </div>
      <div class="backups-grid">
        <section class="backup-card" aria-labelledby="backup-create-h">
          <h2 id="backup-create-h">Create Snapshot</h2>
          <p>Save your preferences, reading notes, and imported PGN collections into a timestamped local archive.</p>
          <button type="button" class="tb-btn" data-testid="create-local-backup">Create Local Backup</button>
          <p class="source-note" data-testid="backup-status" hidden></p>
        </section>
        <section class="backup-card" aria-labelledby="backup-restore-h">
          <h2 id="backup-restore-h">Restore Snapshot</h2>
          <p>Choose a verified local snapshot to replace your current working state.</p>
          <label class="visually-hidden" for="restore-backup-select">Restore from Backup</label>
          <select id="restore-backup-select" data-testid="restore-backup-select" aria-label="Choose a local backup to restore" disabled>
            <option value="">No local backups yet</option>
          </select>
          <button type="button" class="tb-btn" data-testid="restore-local-backup" disabled>Restore from Backup</button>
          <p class="source-note" data-testid="backup-empty-hint">No local snapshots exist yet. Create one first to enable restore.</p>
        </section>
      </div>
      <p><a href="#/library">Return to Rook &amp; Quill</a></p>
    </section>`;
    loadBackupList();
  }

  function renderLibrary() {
    setVolume("VOL. 01 • ROOK & QUILL");
    setStatus("Rook & Quill (Reference Library)  |  Bibliography metadata is stored locally.");
    const libMode = (state.viewModes && state.viewModes.library) || "cards";
    const libToggle = `<div class="view-toggle" role="group" aria-label="Library display mode" data-testid="view-toggle-library">
      <button type="button" class="tb-btn view-toggle-btn${libMode === "cards" ? " is-active" : ""}" data-library-mode="cards" data-testid="view-toggle-library-cards" aria-pressed="${libMode === "cards"}">Cards</button>
      <button type="button" class="tb-btn view-toggle-btn${libMode === "list" ? " is-active" : ""}" data-library-mode="list" data-testid="view-toggle-library-list" aria-pressed="${libMode === "list"}">Compact List</button>
      <button type="button" class="tb-btn view-toggle-btn${libMode === "table" ? " is-active" : ""}" data-library-mode="table" data-testid="view-toggle-library-table" aria-pressed="${libMode === "table"}">Table</button>
    </div>`;
    const books = CONTENT.books || [];
    const bookDisplayYear = (book) => {
      if (book.first_year) return String(book.first_year);
      const entity = CONTENT.entities[book.entity_id] || {};
      if (entity.date && entity.date.display_label) return String(entity.date.display_label);
      const citeId = (book.citations || [])[0] || "";
      const source = CITATIONS[citeId] || {};
      const m = citationMeta(source.citation || "", source);
      return m.year && m.year !== "Year pending" ? m.year : "n.d.";
    };
    const bookRowsHtml = libMode === "table"
      ? `<div class="library-table-wrap"><table class="library-table" data-testid="library-book-table"><thead><tr><th>Year</th><th>Title</th><th>Author</th><th>Rights</th></tr></thead><tbody>${books.map((book) => {
          const author = book.author_name || book.author || "Unknown";
          return `<tr><td>${escapeHtml(bookDisplayYear(book))}</td><td><strong>${escapeHtml(book.title)}</strong></td><td>${escapeHtml(author)}</td><td><span class="book-badge ${bookRightsMeta(book.rights_status).cls}">${escapeHtml(humanRightsLabel(book.rights_status))}</span></td></tr>`;
        }).join("")}</tbody></table></div>`
      : libMode === "list"
        ? `<div class="library-compact-list" data-testid="library-book-list">${books.map((book) => {
            const author = book.author_name || book.author || "Unknown";
            return `<div class="library-compact-row"><span class="book-year">${escapeHtml(bookDisplayYear(book))}</span><strong>${escapeHtml(book.title)}</strong><span class="source-note">${escapeHtml(author)}</span><span class="book-badge ${bookRightsMeta(book.rights_status).cls}">${escapeHtml(humanRightsLabel(book.rights_status))}</span></div>`;
          }).join("")}</div>`
        : `<div class="library-grid" data-testid="library-book-grid">${books.map((book) => {
            const yr = bookDisplayYear(book);
            const author = book.author_name || book.author || "Unknown";
            const citeId = (book.citations || [])[0] || "";
            return `<article class="library-card" data-testid="library-card-${escapeHtml(citeId || book.id)}">
              <div class="library-card-head">
                <span class="book-year">${escapeHtml(yr)}</span>
                <span class="entity-pill entity-pill-book">Book</span>
              </div>
              <h2>${escapeHtml(book.title)}</h2>
              <p>${escapeHtml(author)}</p>
              <p class="source-note">${escapeHtml(book.publisher || book.edition_history || "Catalog record")}</p>
              <p><span class="book-badge ${bookRightsMeta(book.rights_status).cls}">${escapeHtml(humanRightsLabel(book.rights_status))}</span></p>
              ${completenessFlag(book.completeness)}
            </article>`;
          }).join("")}</div>`;

    // Tamed Citation Register (573 sources): search, prefix group, status, sort, Cards/Compact List/Table (default table), pagination (50/page)
    const citMode = localStorage.getItem("chessopedia-view-citations") || "table";
    const citQuery = (state.citQuery || "").trim().toLowerCase();
    const citPrefix = state.citPrefix || "all";
    const citStatus = state.citStatus || "all";
    const citSort = state.citSort || "code";
    const citLimit = Number(state.citLimit) || 50;
    const prefixOf = (id) => {
      if (/^CH-/.test(id)) return "CH";
      if (/^CIT-P\d+/.test(id)) return "CIT-P";
      if (/^CIT-E\d+/.test(id)) return "CIT-EV";
      if (/^CIT-V2-/.test(id)) return "CIT-V2";
      if (/^CIT-MB-/.test(id)) return "CIT-MB";
      if (/^CIT-MW-/.test(id)) return "CIT-MW";
      return "Other";
    };
    const allSources = CONTENT.bibliography.sources || [];
    const filteredSources = allSources.filter((source) => {
      const sid = String(source.id || "");
      if (citPrefix !== "all" && prefixOf(sid) !== citPrefix) return false;
      const st = source.status || (source.access_date ? "verified" : "pending_direct_verification");
      if (citStatus !== "all" && st !== citStatus) return false;
      if (citQuery) {
        const hay = `${sid} ${source.citation || ""} ${source.creator || ""} ${source.title || ""} ${source.publisher || ""}`.toLowerCase();
        if (!hay.includes(citQuery)) return false;
      }
      return true;
    }).sort((a, b) => {
      if (citSort === "year") {
        const ya = (citationMeta(a.citation || "", a).year || "9999");
        const yb = (citationMeta(b.citation || "", b).year || "9999");
        return String(ya).localeCompare(String(yb));
      }
      if (citSort === "author") {
        const aa = citationMeta(a.citation || "", a).author || "";
        const ab = citationMeta(b.citation || "", b).author || "";
        return aa.localeCompare(ab);
      }
      return String(a.id || "").localeCompare(String(b.id || ""));
    });
    const pagedSources = filteredSources.slice(0, citLimit);
    const hasMoreCit = filteredSources.length > pagedSources.length;

    const citToggle = `<div class="view-toggle" role="group" aria-label="Citation register display mode" data-testid="view-toggle-citations">
      <button type="button" class="tb-btn view-toggle-btn${citMode === "cards" ? " is-active" : ""}" data-cit-mode="cards" aria-pressed="${citMode === "cards"}">Cards</button>
      <button type="button" class="tb-btn view-toggle-btn${citMode === "list" ? " is-active" : ""}" data-cit-mode="list" aria-pressed="${citMode === "list"}">Compact List</button>
      <button type="button" class="tb-btn view-toggle-btn${citMode === "table" ? " is-active" : ""}" data-cit-mode="table" aria-pressed="${citMode === "table"}">Table</button>
    </div>`;

    const citHtml = citMode === "table"
      ? `<div class="library-table-wrap"><table class="library-table" data-testid="citation-register-table"><thead><tr><th>Code</th><th>Author / Creator</th><th>Citation / Title</th><th>Year</th></tr></thead><tbody>${pagedSources.map((source) => {
          const meta = citationMeta(source.citation, source);
          const href = sourcePageHref(source.id) || "#/library/bibliography";
          const titleTxt = source.title || source.citation || source.id;
          return `<tr><td><a class="citation-id" href="${href}">${escapeHtml(source.id)}</a></td><td>${escapeHtml(meta.author)}</td><td>${escapeHtml(titleTxt)}</td><td>${escapeHtml(meta.year)}</td></tr>`;
        }).join("")}</tbody></table></div>`
      : citMode === "list"
        ? `<div class="library-compact-list" data-testid="citation-register-list">${pagedSources.map((source) => {
            const meta = citationMeta(source.citation, source);
            const href = sourcePageHref(source.id) || "#/library/bibliography";
            return `<div class="library-compact-row"><a class="citation-id" href="${href}">${escapeHtml(source.id)}</a><span>${escapeHtml(source.title || source.citation || "")}</span><span class="source-note">${escapeHtml(meta.author)}</span><span class="source-note">${escapeHtml(meta.year)}</span></div>`;
          }).join("")}</div>`
        : `<div class="library-grid" data-testid="library-source-grid">${pagedSources.map((source) => {
            const meta = citationMeta(source.citation, source);
            const href = sourcePageHref(source.id) || "#/library/bibliography";
            return `<article class="library-card" data-testid="library-source-${escapeHtml(source.id)}">
              <div class="library-card-head">
                <a class="citation-id" href="${href}">${escapeHtml(source.id)}</a>
                <span class="entity-pill">${escapeHtml(prefixOf(source.id))}</span>
              </div>
              <p><strong>${escapeHtml(meta.author)}</strong></p>
              <p class="source-note">${escapeHtml(meta.publisher)} · ${escapeHtml(meta.year)}</p>
              <p class="source-note">${escapeHtml(source.citation || source.title || "")}</p>
            </article>`;
          }).join("")}</div>`;

    main.innerHTML = `<section class="paper-view" data-view="library">
      <div class="library-head">
        <div>
          <h1>Rook &amp; Quill <span class="source-note">(Reference Library)</span></h1>
          <p>Books are catalog records. Caïssa’s Almanac does not claim to own or reproduce the texts. Manage backups anytime under <a href="#/backups">More → Backups &amp; Settings</a>.</p>
        </div>
      </div>
      <div class="view-head-row">
        <div>
          <h2>Sources &amp; Bibliography</h2>
          <p><a href="#/library/bibliography" data-testid="open-bibliography">Open the bibliography</a> &nbsp;·&nbsp; <a href="#/books" data-testid="open-books-catalog">Open The Reading Room (Books)</a></p>
        </div>
        ${libToggle}
      </div>
      ${bookRowsHtml}
      <div class="view-head-row">
        <h2>Citation register <span class="source-note">(${filteredSources.length} of ${allSources.length})</span></h2>
        ${citToggle}
      </div>
      <div class="citation-controls" data-testid="citation-controls">
        <input type="search" id="cit-search" data-testid="citation-search" placeholder="Search citations…" value="${escapeHtml(state.citQuery || "")}" />
        <select id="cit-prefix" data-testid="citation-prefix" aria-label="Filter by prefix group">
          <option value="all"${citPrefix === "all" ? " selected" : ""}>All groups</option>
          <option value="CH"${citPrefix === "CH" ? " selected" : ""}>CH (Core)</option>
          <option value="CIT-P"${citPrefix === "CIT-P" ? " selected" : ""}>CIT-P* (People)</option>
          <option value="CIT-EV"${citPrefix === "CIT-EV" ? " selected" : ""}>CIT-E* (Events)</option>
          <option value="CIT-V2"${citPrefix === "CIT-V2" ? " selected" : ""}>CIT-V2* (Vol. 02)</option>
          <option value="CIT-MB"${citPrefix === "CIT-MB" ? " selected" : ""}>CIT-MB* (Murray &amp; Bird)</option>
          <option value="CIT-MW"${citPrefix === "CIT-MW" ? " selected" : ""}>CIT-MW* (Meanwhile)</option>
          <option value="Other"${citPrefix === "Other" ? " selected" : ""}>Other</option>
        </select>
        <select id="cit-status" data-testid="citation-status" aria-label="Filter by status">
          <option value="all"${citStatus === "all" ? " selected" : ""}>All statuses</option>
          <option value="verified"${citStatus === "verified" ? " selected" : ""}>Verified</option>
          <option value="pending_direct_verification"${citStatus === "pending_direct_verification" ? " selected" : ""}>Pending direct check</option>
        </select>
        <select id="cit-sort" data-testid="citation-sort" aria-label="Sort citations">
          <option value="code"${citSort === "code" ? " selected" : ""}>Sort: Code</option>
          <option value="year"${citSort === "year" ? " selected" : ""}>Sort: Year</option>
          <option value="author"${citSort === "author" ? " selected" : ""}>Sort: Author</option>
        </select>
      </div>
      ${citHtml}
      ${hasMoreCit ? `<p class="citation-more-wrap"><button type="button" class="tb-btn" id="cit-show-more" data-testid="citation-show-more">Show more (${filteredSources.length - pagedSources.length} remaining)</button></p>` : ""}
      ${renderPlateGallery("library")}
      <section class="library-audio" data-testid="library-audio">
        <h2>Audio</h2>
        <p>Period recordings for the New York 1924 era. Playback starts only when you press Play.</p>
        ${renderListeningStrip("library")}
      </section>
    </section>`;
    main.querySelectorAll("[data-library-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = btn.dataset.libraryMode;
        if (!state.viewModes) state.viewModes = {};
        state.viewModes.library = next;
        try { localStorage.setItem("chessopedia-view-library", next); } catch (_) {}
        renderLibrary();
      });
    });
    main.querySelectorAll("[data-cit-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        try { localStorage.setItem("chessopedia-view-citations", btn.dataset.citMode); } catch (_) {}
        renderLibrary();
      });
    });
    const cs = $("#cit-search");
    if (cs) cs.addEventListener("input", () => { state.citQuery = cs.value; state.citLimit = 50; renderLibrary(); const a = $("#cit-search"); if (a) { a.focus(); a.setSelectionRange(a.value.length, a.value.length); } });
    const cp = $("#cit-prefix");
    if (cp) cp.addEventListener("change", () => { state.citPrefix = cp.value; state.citLimit = 50; renderLibrary(); });
    const cst = $("#cit-status");
    if (cst) cst.addEventListener("change", () => { state.citStatus = cst.value; state.citLimit = 50; renderLibrary(); });
    const cso = $("#cit-sort");
    if (cso) cso.addEventListener("change", () => { state.citSort = cso.value; renderLibrary(); });
    const cmore = $("#cit-show-more");
    if (cmore) cmore.addEventListener("click", () => { state.citLimit = citLimit + 50; renderLibrary(); });
    bindListeningStrip();
  }

  function parseBookSortYear(firstYear) {
    const match = String(firstYear || "").match(/\d{4}/);
    return match ? Number(match[0]) : 9999;
  }

  function bookRightsMeta(status) {
    if (status === "public_domain_us_candidate") {
      return { label: "PD Candidate · Pending Scan", cls: "book-badge-pd" };
    }
    if (status === "HOLD_non_us_pre_1931_pending_scan") {
      return { label: "HOLD · Non-US Pre-1931", cls: "book-badge-hold" };
    }
    return { label: "Metadata & Summary Only", cls: "book-badge-meta" };
  }

  function bookCategoryLabel(cat) {
    const labels = {
      manuscript: "Manuscript",
      treatise: "Treatise",
      tournament_book: "Tournament Book",
      endgame: "Endgame",
      anthology: "Anthology",
      history: "History",
      rules: "Rules",
    };
    return labels[cat] || String(cat || "Book");
  }

  function filterAndSortBooks(books, opts = {}) {
    const q = String(opts.query || "").trim().toLowerCase();
    const category = opts.category || "all";
    const rights = opts.rights || "all";
    const sort = opts.sort || "year-asc";
    const filtered = (books || []).filter((book) => {
      if (category !== "all" && book.category !== category) return false;
      if (rights !== "all" && book.rights_status !== rights) return false;
      if (!q) return true;
      const hay = [
        book.title,
        book.original_title,
        book.author_name || book.author,
        book.original_summary || book.summary,
        book.first_year,
        book.language,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
    const sorted = filtered.slice();
    sorted.sort((a, b) => {
      if (sort === "year-desc") return parseBookSortYear(b.first_year) - parseBookSortYear(a.first_year) || String(a.title).localeCompare(String(b.title));
      if (sort === "title-asc") return String(a.title || "").localeCompare(String(b.title || ""));
      if (sort === "author-asc") return String(a.author_name || a.author || "").localeCompare(String(b.author_name || b.author || ""));
      return parseBookSortYear(a.first_year) - parseBookSortYear(b.first_year) || String(a.title).localeCompare(String(b.title));
    });
    return sorted;
  }

  function renderBooks() {
    setVolume("VOL. 02 • BOOK CATALOG");
    setStatus("Book Catalog  |  Foundational chess works (metadata & rights status only — zero copied text).");
    const books = CONTENT.books || [];
    const query = state.booksQuery || "";
    const category = state.booksCategory || "all";
    const rights = state.booksRights || "all";
    const sort = state.booksSort || "year-asc";

    function renderBookCards() {
      const mode = getViewMode("books");
      const items = filterAndSortBooks(books, { query: state.booksQuery, category: state.booksCategory, rights: state.booksRights, sort: state.booksSort });
      if (!items.length) {
        return `<p class="empty-note" data-testid="books-empty">No cataloged books match the current search and filters.</p>`;
      }
      if (mode === "list") {
        return `<div class="books-list" data-testid="books-list">${items
          .map((book) => {
            const rMeta = bookRightsMeta(book.rights_status);
            const authorText = escapeHtml(book.author_name || book.author || "Unknown");
            const authorHtml =
              book.author_slug && ARTICLES[book.author_slug]
                ? `<a href="#/article/${escapeHtml(book.author_slug)}">${authorText}</a>`
                : authorText;
            return `<div class="books-list-row" data-testid="book-row-${escapeHtml(book.id)}">
              <span class="book-year">${escapeHtml(book.first_year || "n.d.")}</span>
              <span class="book-list-title"><strong>${escapeHtml(book.title)}</strong></span>
              <span class="book-list-author">${authorHtml}</span>
              <span class="entity-pill entity-pill-book">${escapeHtml(bookCategoryLabel(book.category))}</span>
              <span class="book-badge ${rMeta.cls}">${escapeHtml(rMeta.label)}</span>
            </div>`;
          })
          .join("")}</div>`;
      }
      return items
        .map((book) => {
          const rMeta = bookRightsMeta(book.rights_status);
          const authorText = escapeHtml(book.author_name || book.author || "Unknown");
          const authorHtml =
            book.author_slug && ARTICLES[book.author_slug]
              ? `<a href="#/article/${escapeHtml(book.author_slug)}">${authorText}</a>`
              : authorText;
          const orig =
            book.original_title && book.original_title !== book.title
              ? `<p class="book-orig">Original title: <em>${escapeHtml(book.original_title)}</em></p>`
              : "";
          const subjectLinks = (book.related_subjects || [])
            .filter((s) => s && s.slug && (ARTICLES[s.slug] || (CONTENT.articles.stubs || []).some((st) => st.slug === s.slug)))
            .map((s) => `<a href="${escapeHtml(routeForSlug(s.slug))}">${escapeHtml(s.name || s.slug)}</a>`)
            .join(" · ");
          const safeUrl = safeExternalUrl(book.archive_url || book.external_url || "");
          const linkHtml = safeUrl
            ? `<a href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">Reference link ↗</a>`
            : "";
          const pendingBadge = !book.access_date
            ? `<span class="book-badge book-badge-pending">Pending direct check</span>`
            : "";
          return `<article class="book-card" data-testid="book-card-${escapeHtml(book.id)}">
            <div class="book-card-head">
              <span class="book-year">${escapeHtml(book.first_year || "n.d.")}</span>
              <span class="entity-pill entity-pill-book">${escapeHtml(bookCategoryLabel(book.category))}</span>
              <span class="book-badge ${rMeta.cls}">${escapeHtml(rMeta.label)}</span>
              ${pendingBadge}
            </div>
            <h2>${escapeHtml(book.title)}</h2>
            ${orig}
            <p class="book-author">${authorHtml} · <span>${escapeHtml(book.language || "")}</span></p>
            <p class="book-summary">${escapeHtml(book.original_summary || book.summary || "")}</p>
            ${book.edition_history ? `<p class="source-note"><strong>Edition history:</strong> ${escapeHtml(book.edition_history)}</p>` : ""}
            ${book.verification_notes ? `<p class="source-note"><strong>Rights note:</strong> ${escapeHtml(book.verification_notes)}</p>` : ""}
            ${subjectLinks || linkHtml ? `<p class="book-links">${subjectLinks}${subjectLinks && linkHtml ? " &nbsp;|&nbsp; " : ""}${linkHtml}</p>` : ""}
          </article>`;
        })
        .join("");
    }

    main.innerHTML = `<section class="paper-view books-view" data-view="books">
      <div class="books-head">
        <div>
          <h1>Book Catalog</h1>
          <p class="lead">Foundational chess manuscripts, treatises, tournament books, endgame references, and histories (1283–2014). Catalog metadata &amp; original summaries only — zero copyrighted prose, diagrams, annotations, or covers reproduced.</p>
        </div>
        <div class="books-head-right">
          <div class="books-meta-count" data-testid="books-count">${books.length} works cataloged</div>
          ${renderViewToggle("books")}
        </div>
      </div>
      <div class="books-controls" role="region" aria-label="Filter and sort books">
        <label class="bib-control">Search <input type="search" id="books-search" data-testid="books-search" value="${escapeHtml(query)}" placeholder="Title, author, original title…" /></label>
        <label class="bib-control">Category
          <select id="books-category" data-testid="books-category">
            <option value="all"${category === "all" ? " selected" : ""}>All categories</option>
            <option value="manuscript"${category === "manuscript" ? " selected" : ""}>Manuscript</option>
            <option value="treatise"${category === "treatise" ? " selected" : ""}>Treatise</option>
            <option value="tournament_book"${category === "tournament_book" ? " selected" : ""}>Tournament Book</option>
            <option value="endgame"${category === "endgame" ? " selected" : ""}>Endgame</option>
            <option value="anthology"${category === "anthology" ? " selected" : ""}>Anthology</option>
            <option value="history"${category === "history" ? " selected" : ""}>History</option>
            <option value="rules"${category === "rules" ? " selected" : ""}>Rules</option>
          </select>
        </label>
        <label class="bib-control">Rights
          <select id="books-rights" data-testid="books-rights">
            <option value="all"${rights === "all" ? " selected" : ""}>All rights statuses</option>
            <option value="public_domain_us_candidate"${rights === "public_domain_us_candidate" ? " selected" : ""}>PD Candidate · Pending Scan</option>
            <option value="HOLD_non_us_pre_1931_pending_scan"${rights === "HOLD_non_us_pre_1931_pending_scan" ? " selected" : ""}>HOLD · Non-US Pre-1931</option>
            <option value="metadata_and_summary_only"${rights === "metadata_and_summary_only" ? " selected" : ""}>Metadata &amp; Summary Only</option>
          </select>
        </label>
        <label class="bib-control">Sort
          <select id="books-sort" data-testid="books-sort">
            <option value="year-asc"${sort === "year-asc" ? " selected" : ""}>Earliest year</option>
            <option value="year-desc"${sort === "year-desc" ? " selected" : ""}>Latest year</option>
            <option value="title-asc"${sort === "title-asc" ? " selected" : ""}>Title A–Z</option>
            <option value="author-asc"${sort === "author-asc" ? " selected" : ""}>Author A–Z</option>
          </select>
        </label>
      </div>
      <div class="${getViewMode("books") === "list" ? "books-grid is-list" : "books-grid"}" id="books-grid" data-testid="books-grid">${renderBookCards()}</div>
    </section>`;

    const update = () => {
      const grid = $("#books-grid");
      const countEl = $("[data-testid='books-count']");
      const matched = filterAndSortBooks(books, {
        query: state.booksQuery,
        category: state.booksCategory,
        rights: state.booksRights,
        sort: state.booksSort,
      });
      if (grid) grid.innerHTML = renderBookCards();
      if (countEl) countEl.textContent = `${matched.length} of ${books.length} works`;
    };
    const searchEl = $("#books-search");
    const catEl = $("#books-category");
    const rightsEl = $("#books-rights");
    const sortEl = $("#books-sort");
    if (searchEl) searchEl.addEventListener("input", () => { state.booksQuery = searchEl.value; update(); });
    if (catEl) catEl.addEventListener("change", () => { state.booksCategory = catEl.value; update(); });
    if (rightsEl) rightsEl.addEventListener("change", () => { state.booksRights = rightsEl.value; update(); });
    if (sortEl) sortEl.addEventListener("change", () => { state.booksSort = sortEl.value; update(); });
  }

  function currentPreferences() {
    return {
      "chessopedia-text": localStorage.getItem("chessopedia-text") || state.textSize || "normal",
      "chessopedia-board-theme": localStorage.getItem("chessopedia-board-theme") || state.board.theme || "slate",
      "chessopedia-piece-set": localStorage.getItem("chessopedia-piece-set") || state.board.pieceSet || "classic",
      "chessopedia-board-size": localStorage.getItem("chessopedia-board-size") || String(state.board.size || 328),
    };
  }

  function sanitizePreferences(preferences) {
    const prefs = preferences || {};
    const clean = {};
    const text = String(prefs["chessopedia-text"] || "");
    if (text === "normal" || text === "large") clean["chessopedia-text"] = text;
    const theme = String(prefs["chessopedia-board-theme"] || "");
    if (BOARD_THEMES.includes(theme)) clean["chessopedia-board-theme"] = theme;
    const pieces = String(prefs["chessopedia-piece-set"] || "");
    if (PIECE_SETS.includes(pieces)) clean["chessopedia-piece-set"] = pieces;
    const size = Number(prefs["chessopedia-board-size"]);
    if (Number.isInteger(size) && size >= BOARD_MIN && size <= BOARD_MAX) {
      clean["chessopedia-board-size"] = String(size);
    }
    return clean;
  }

  function applyPreferences(preferences) {
    const prefs = sanitizePreferences(preferences);
    Object.entries(prefs).forEach(([key, value]) => {
      localStorage.setItem(key, value);
    });
    if (prefs["chessopedia-text"]) applyTextSize(prefs["chessopedia-text"]);
    if (prefs["chessopedia-board-theme"]) state.board.theme = prefs["chessopedia-board-theme"];
    if (prefs["chessopedia-piece-set"]) state.board.pieceSet = prefs["chessopedia-piece-set"];
    if (prefs["chessopedia-board-size"]) state.board.size = Number(prefs["chessopedia-board-size"]);
    applyBoardPrefs();
  }

  async function loadBackupList(selectedId) {
    const select = document.querySelector("[data-testid=restore-backup-select]");
    if (!select) return;
    const requestId = ++state.backupListRequest;
    try {
      const response = await fetch("/api/backups");
      const payload = await response.json();
      if (requestId !== state.backupListRequest) return;
      const current = document.querySelector("[data-testid=restore-backup-select]");
      if (!current) return;
      const backups = payload.backups || [];
      const restoreBtn = document.querySelector("[data-testid=restore-local-backup]");
      const countEl = document.querySelector("[data-testid=backup-count-summary]");
      const lastEl = document.querySelector("[data-testid=backup-last-summary]");
      const emptyHint = document.querySelector("[data-testid=backup-empty-hint]");
      if (countEl) countEl.textContent = `Snapshots: ${backups.length}`;
      if (lastEl) lastEl.textContent = backups.length && backups[0].timestamp ? `Last backup: ${backups[0].timestamp}` : "Last backup: None yet";
      if (!backups.length) {
        current.innerHTML = `<option value="">No local backups yet</option>`;
        current.disabled = true;
        if (restoreBtn) restoreBtn.disabled = true;
        if (emptyHint) emptyHint.hidden = false;
        return;
      }
      current.disabled = false;
      if (restoreBtn) restoreBtn.disabled = false;
      if (emptyHint) emptyHint.hidden = true;
      current.innerHTML = backups
        .map((item) => {
          const verified = item.verified ? "verified" : "unverified";
          const stamp = item.timestamp ? ` · ${item.timestamp}` : "";
          return `<option value="${escapeHtml(item.id)}">${escapeHtml(item.id)}${escapeHtml(stamp)} · ${verified}</option>`;
        })
        .join("");
      if (selectedId) current.value = selectedId;
    } catch (error) {
      if (requestId !== state.backupListRequest) return;
      const current = document.querySelector("[data-testid=restore-backup-select]");
      if (current) current.innerHTML = `<option value="">Backups could not be listed</option>`;
    }
  }

  async function createLocalBackup() {
    const status = document.querySelector("[data-testid=backup-status]");
    const button = document.querySelector("[data-testid=create-local-backup]");
    if (button) button.disabled = true;
    try {
      const response = await fetch("/api/backup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ preferences: currentPreferences() }),
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok) throw new Error(payload.error || "backup failed");
      await loadBackupList(payload.backup);
      const select = document.querySelector("[data-testid=restore-backup-select]");
      if (select) select.value = payload.backup;
      if (status) {
        status.hidden = false;
        status.textContent = `Local backup saved as ${payload.backup}.`;
      }
      setStatus(`Reference Library  |  Local backup ${payload.backup} saved.`);
    } catch (error) {
      if (status) {
        status.hidden = false;
        status.textContent = "Local backup could not be created.";
      }
    } finally {
      if (button) button.disabled = false;
    }
  }

  async function restoreLocalBackup() {
    const status = document.querySelector("[data-testid=backup-status]");
    const select = document.querySelector("[data-testid=restore-backup-select]");
    const button = document.querySelector("[data-testid=restore-local-backup]");
    const backupId = select && select.value;
    if (!backupId) {
      if (status) {
        status.hidden = false;
        status.textContent = "Choose a local backup before restoring.";
      }
      return;
    }
    openRestoreConfirm(backupId, button);
  }

  function restoreConfirmRoot() {
    return $("#restore-confirm");
  }

  function restoreConfirmFocusable() {
    const root = restoreConfirmRoot();
    if (!root) return [];
    return [...root.querySelectorAll("button:not([disabled])")];
  }

  function setRestoreBackgroundInert(inert) {
    ["#app", ".skip-link", "#shortcut-help", "#citation-popover", "#archival-lightbox", "#pgn-import-dialog"].forEach((selector) => {
      document.querySelectorAll(selector).forEach((node) => {
        if (inert) node.setAttribute("inert", "");
        else node.removeAttribute("inert");
      });
    });
  }

  function openRestoreConfirm(backupId, trigger) {
    const root = restoreConfirmRoot();
    if (!root) return;
    state.restoreConfirm.open = true;
    state.restoreConfirm.trigger = trigger;
    state.restoreConfirm.backupId = backupId;
    const copy = root.querySelector("[data-testid=restore-confirm-copy]");
    if (copy) {
      copy.textContent = `Restore local backup ${backupId}? The current library store will be replaced.`;
    }
    setRestoreBackgroundInert(true);
    root.hidden = false;
    const cancelBtn = root.querySelector("[data-testid=restore-confirm-cancel]");
    if (cancelBtn) cancelBtn.focus();
  }

  function closeRestoreConfirm(restoreFocus = true) {
    const root = restoreConfirmRoot();
    const trigger = state.restoreConfirm.trigger;
    if (root) root.hidden = true;
    setRestoreBackgroundInert(false);
    state.restoreConfirm.open = false;
    state.restoreConfirm.backupId = "";
    state.restoreConfirm.trigger = null;
    if (restoreFocus && trigger && document.contains(trigger)) trigger.focus();
  }

  function trapRestoreConfirmFocus(event) {
    if (!state.restoreConfirm.open || event.key !== "Tab") return;
    const items = restoreConfirmFocusable();
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (!items.includes(active)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
      return;
    }
    if (event.shiftKey && active === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  async function confirmRestoreLocalBackup() {
    const status = document.querySelector("[data-testid=backup-status]");
    const button = document.querySelector("[data-testid=restore-local-backup]");
    const backupId = state.restoreConfirm.backupId;
    closeRestoreConfirm(false);
    if (!backupId) return;
    if (button) button.disabled = true;
    try {
      const response = await fetch("/api/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ backup_id: backupId }),
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok) throw new Error(payload.error || "restore failed");
      applyPreferences(payload.preferences || {});
      window.location.reload();
    } catch (error) {
      if (status) {
        status.hidden = false;
        status.textContent = "Local backup could not be restored.";
      }
      if (button) button.disabled = false;
    }
  }

  async function refreshRecoveryBanner() {
    const banner = $("#recovery-banner");
    if (!banner) return;
    try {
      const response = await fetch("/api/health");
      const payload = await response.json();
      state.recoveryMode = Boolean(payload.recovery_mode);
      banner.hidden = !state.recoveryMode;
      const copy = banner.querySelector("[data-testid=recovery-banner-copy]");
      if (copy && payload.message) copy.textContent = payload.message;
    } catch (error) {
      banner.hidden = true;
    }
  }

  function foldForFilter(text) {
    return String(text || "")
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function sourcePrefixOf(id) {
    return String(id || "").split("-")[0].toUpperCase();
  }

  function sourceIsPending(statusText) {
    return /pending|lead|403|unverified|timed out|incomplete/i.test(String(statusText || ""));
  }

  function formatSourceStatusBadge(statusText) {
    const raw = String(statusText || "").trim();
    if (!raw) {
      return `<span class="bib-status-badge is-pending" data-testid="bib-status-badge">UNVERIFIED / PENDING</span>`;
    }
    if (sourceIsPending(raw)) {
      return `<span class="bib-status-badge is-pending" data-testid="bib-status-badge">UNVERIFIED / PENDING</span>`;
    }
    return `<span class="bib-status-badge is-verified" data-testid="bib-status-badge">Verified</span>`;
  }

  function filterAndSortBibliography(rows, { query = "", kind = "all", status = "all", sort = "id" } = {}) {
    const q = foldForFilter(query).trim();
    const filtered = (rows || []).filter((row) => {
      if (kind && kind !== "all" && sourcePrefixOf(row.id) !== kind) return false;
      const pending = sourceIsPending(row.status);
      if (status === "verified" && pending) return false;
      if (status === "pending" && !pending) return false;
      if (q) {
        const hay = foldForFilter(
          [row.id, row.title, row.creator, row.archive, row.citation, row.notes, row.status, row.rights_code]
            .filter(Boolean)
            .join(" ")
        );
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    const yearOf = (row) => {
      const m = String(row.date || row.citation || "").match(/\b(1[0-9]{3}|20[0-9]{2})\b/);
      return m ? Number(m[1]) : 9999;
    };
    return [...filtered].sort((a, b) => {
      if (sort === "author") {
        return foldForFilter(a.creator || a.title).localeCompare(foldForFilter(b.creator || b.title)) || String(a.id).localeCompare(String(b.id));
      }
      if (sort === "title") {
        return foldForFilter(a.title || a.id).localeCompare(foldForFilter(b.title || b.id)) || String(a.id).localeCompare(String(b.id));
      }
      if (sort === "year") {
        return yearOf(a) - yearOf(b) || String(a.id).localeCompare(String(b.id));
      }
      return String(a.id || "").localeCompare(String(b.id || ""), undefined, { numeric: true });
    });
  }

  function bibliographyRows() {
    const byId = {};
    (CONTENT.bibliography && CONTENT.bibliography.sources ? CONTENT.bibliography.sources : []).forEach((item) => {
      byId[String(item.id || "").toLowerCase()] = item;
    });
    return Object.values(SOURCES).map((page) => {
      const citeRow = byId[String(page.id || "").toLowerCase()] || {};
      return {
        ...page,
        status: citeRow.status || page.status || "",
        citation: citeRow.citation || "",
        rights_code: citeRow.rights_code || page.license || "",
        linked_entities: citeRow.linked_entities || [],
        access_date: citeRow.access_date || page.access_date || "",
        locator: citeRow.locator || page.locator || "",
      };
    });
  }

  function renderBibliography() {
    setVolume("VOL. 01 • LIBRARY");
    setStatus("Bibliography  |  Searchable offline source register.");
    const allRows = bibliographyRows();
    main.innerHTML = `<section class="paper-view" data-view="bibliography">
      <h1>Bibliography</h1>
      <p>Source records for this local edition. Metadata is browsable offline; external links open only on request.</p>
      <div class="bib-controls" role="region" aria-label="Filter bibliography">
        <label class="bib-control">Search <input type="search" id="bib-search" data-testid="bib-search" placeholder="Author, title, ID, archive…" /></label>
        <label class="bib-control">Category
          <select id="bib-filter-kind" data-testid="bib-filter-kind">
            <option value="all">All categories</option>
            <option value="CH">CH — Chess history</option>
            <option value="PL">PL — Players</option>
            <option value="GM">GM — Games / PGN</option>
            <option value="BK">BK — Books</option>
            <option value="WH">WH — World history</option>
            <option value="IM">IM — Images</option>
            <option value="CIT">CIT — Achievements</option>
          </select>
        </label>
        <label class="bib-control">Status
          <select id="bib-filter-status" data-testid="bib-filter-status">
            <option value="all">All statuses</option>
            <option value="verified">Verified</option>
            <option value="pending">Unverified / Pending / Lead</option>
          </select>
        </label>
        <label class="bib-control">Sort
          <select id="bib-sort" data-testid="bib-sort">
            <option value="id">ID</option>
            <option value="author">Author / Creator</option>
            <option value="year">Year</option>
            <option value="title">Title</option>
          </select>
        </label>
      </div>
      <p class="source-note" id="bib-count" data-testid="bib-count" aria-live="polite"></p>
      <ul class="bib-list" id="bib-list" data-testid="bib-list"></ul>
    </section>`;

    const draw = () => {
      const rows = filterAndSortBibliography(allRows, {
        query: ($("#bib-search") || {}).value || "",
        kind: ($("#bib-filter-kind") || {}).value || "all",
        status: ($("#bib-filter-status") || {}).value || "all",
        sort: ($("#bib-sort") || {}).value || "id",
      });
      const count = $("#bib-count");
      if (count) count.textContent = `Showing ${rows.length} of ${allRows.length} sources.`;
      const list = $("#bib-list");
      if (!list) return;
      list.innerHTML = rows.length
        ? rows
            .map((row) => {
              const href = `#/source/${escapeHtml(String(row.id || "").toLowerCase())}`;
              const authorLine = row.creator ? ` · ${escapeHtml(row.creator)}` : "";
              const dateLine = row.date ? ` (${escapeHtml(row.date)})` : "";
              return `<li class="bib-item" data-testid="bib-item-${escapeHtml(row.id)}">
                <div class="bib-item-head">
                  <a href="${href}"><strong>${escapeHtml(row.id)}</strong> — ${escapeHtml(row.title || row.id)}</a>
                  ${formatSourceStatusBadge(row.status)}
                </div>
                <div class="source-note">${escapeHtml(row.rights_code || row.license || "Rights pending")}${authorLine}${dateLine}</div>
              </li>`;
            })
            .join("")
        : `<li>No bibliography sources match your filter.</li>`;
    };
    ["#bib-search", "#bib-filter-kind", "#bib-filter-status", "#bib-sort"].forEach((sel) => {
      const el = $(sel);
      if (el) el.addEventListener(sel === "#bib-search" ? "input" : "change", draw);
    });
    draw();
  }

  function renderSource(id) {
    const source = SOURCES[id];
    setVolume("VOL. 01 • LIBRARY");
    if (!source) {
      main.innerHTML = `<section class="paper-view"><h1>Source not found</h1></section>`;
      return;
    }
    const record = CITATIONS[source.id] || {};
    const statusText = record.status || source.status || "";
    const rightsCode = record.rights_code || source.license || "";
    const accessDate = record.access_date || source.access_date || "";
    const locator = record.locator || source.locator || "";
    const citationText =
      record.citation ||
      [source.creator, source.title, source.archive, source.date].filter(Boolean).join(". ");
    const linked = Array.isArray(record.linked_entities) ? record.linked_entities : [];
    const reverseLinksHtml = linked.length
      ? `<ul class="source-reverse-links" data-testid="source-reverse-links">${linked
          .map((slug) => `<li><a href="${escapeHtml(routeForSlug(slug))}">${escapeHtml(titleForSlug(slug))}</a></li>`)
          .join("")}</ul>`
      : `<p class="source-note" data-testid="source-reverse-links-empty">No encyclopedia items link directly to this source yet.</p>`;
    const safeUrl = source.url && /^https?:\/\//i.test(String(source.url)) ? String(source.url) : "";
    setStatus(`Source  •  ${source.id}`);
    main.innerHTML = `<section class="paper-view" data-view="source">
      <h1>${escapeHtml(source.title || source.id)}</h1>
      <div class="citation-block">
        <p><strong>ID:</strong> ${escapeHtml(source.id)} ${formatSourceStatusBadge(statusText)}</p>
        ${statusText ? `<p><strong>Verification status:</strong> ${escapeHtml(statusText)}</p>` : ""}
        <p><strong>Creator:</strong> ${escapeHtml(source.creator || "Creator pending")}</p>
        <p><strong>Archive:</strong> ${escapeHtml(source.archive || "Archive pending")}</p>
        <p><strong>Date:</strong> ${escapeHtml(source.date || "Date pending")}</p>
        <p><strong>License / Rights:</strong> ${escapeHtml(rightsCode || "Rights pending")}</p>
        ${accessDate ? `<p><strong>Access date:</strong> ${escapeHtml(accessDate)}</p>` : ""}
        ${locator ? `<p><strong>Locator:</strong> ${escapeHtml(locator)}</p>` : ""}
        <p><strong>Formatted citation:</strong> <span data-testid="formatted-citation">${escapeHtml(citationText)}</span></p>
        <p class="source-copy-row">
          <button type="button" class="tb-btn" data-testid="copy-citation-btn">Copy citation</button>
          <span class="source-note" data-testid="copy-citation-status" aria-live="polite"></span>
        </p>
        ${source.notes ? `<p>${escapeHtml(source.notes)}</p>` : ""}
        ${safeUrl ? `<p>External source (opens only on request): <a href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(safeUrl)}</a></p>` : ""}
      </div>
      <h2>Cited by / Linked entries</h2>
      ${reverseLinksHtml}
      <p><a href="#/library/bibliography">Back to bibliography</a></p>
    </section>`;
    const copyBtn = document.querySelector("[data-testid=copy-citation-btn]");
    const copyStatus = document.querySelector("[data-testid=copy-citation-status]");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard
            .writeText(citationText)
            .then(() => {
              if (copyStatus) copyStatus.textContent = "Citation copied.";
            })
            .catch(() => {
              if (copyStatus) copyStatus.textContent = "Copy unavailable — select text above.";
            });
        } else if (copyStatus) {
          copyStatus.textContent = "Copy unavailable — select text above.";
        }
      });
    }
  }

  async function renderSearch(query) {
    setVolume("VOL. 01 • SEARCH");
    setStatus(`Search  |  ${query}`);
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
    const data = await response.json();
    const hits = (data.results || [])
      .map((hit) => {
        const alias = hit.matched_alias
          ? `<span class="search-alias">matched alias: ${escapeHtml(hit.matched_alias)}</span>`
          : "";
        return `<button class="search-hit" data-go="${escapeHtml(hit.route)}">
          <strong>${escapeHtml(hit.title)}</strong>
          <span>${escapeHtml(kindLabel(hit.kind))} — ${escapeHtml(hit.summary || "")}</span>
          ${alias}
        </button>`;
      })
      .join("");
    main.innerHTML = `<section class="paper-view" data-view="search">
      <h1>Search results</h1>
      <p>Query: <strong>${escapeHtml(query)}</strong>. Accent-insensitive matching keeps historical spellings in the titles.</p>
      ${hits || "<p>No local matches.</p>"}
    </section>`;
  }

  function typeaheadBox() {
    return $("#search-typeahead");
  }

  function typeaheadField() {
    return $("#search-field");
  }

  function closeTypeahead() {
    if (state.typeahead && state.typeahead.timer) {
      clearTimeout(state.typeahead.timer);
      state.typeahead.timer = null;
    }
    const box = typeaheadBox();
    const field = typeaheadField();
    state.typeahead.open = false;
    state.typeahead.items = [];
    state.typeahead.active = -1;
    box.hidden = true;
    box.innerHTML = "";
    field.setAttribute("aria-expanded", "false");
    field.removeAttribute("aria-activedescendant");
  }

  function setActiveTypeahead(index) {
    const options = [...typeaheadBox().querySelectorAll("[role=option]")];
    if (!options.length) {
      state.typeahead.active = -1;
      typeaheadField().removeAttribute("aria-activedescendant");
      return;
    }
    const next = (index + options.length) % options.length;
    state.typeahead.active = next;
    options.forEach((option, i) => {
      const active = i === next;
      option.classList.toggle("is-active", active);
      option.setAttribute("aria-selected", active ? "true" : "false");
    });
    typeaheadField().setAttribute("aria-activedescendant", options[next].id);
    options[next].scrollIntoView({ block: "nearest" });
  }

  function openTypeaheadRoute(route) {
    closeTypeahead();
    navigate(route);
  }

  function splitSourceTitle(title) {
    const text = String(title || "");
    const match = text.match(/^([A-Z]{2,4}-\d+[A-Z0-9-]*|CIT-[A-Z0-9-]+)\s+[—–-]\s+(.+)$/);
    if (!match) return { code: "", title: text };
    return { code: match[1], title: match[2] };
  }

  function sortTypeaheadGroups(groups, rankedResults) {
    const list = (groups || []).filter((group) => group && group.results && group.results.length);
    if (!Array.isArray(rankedResults) || !rankedResults.length) return list;
    const rankById = new Map();
    rankedResults.forEach((row, idx) => {
      if (row && row.id != null && !rankById.has(row.id)) {
        rankById.set(row.id, idx);
      }
    });
    return list
      .map((group, originalIndex) => {
        let bestRank = Number.POSITIVE_INFINITY;
        group.results.forEach((hit) => {
          const r = hit && hit.id != null && rankById.has(hit.id) ? rankById.get(hit.id) : Number.POSITIVE_INFINITY;
          if (r < bestRank) bestRank = r;
        });
        return { group, bestRank, originalIndex };
      })
      .sort((a, b) => (a.bestRank - b.bestRank) || (a.originalIndex - b.originalIndex))
      .map((entry) => entry.group);
  }

  function renderTypeahead(query, groups, rankedResults = []) {
    const box = typeaheadBox();
    const field = typeaheadField();
    const items = [];
    const html = [];
    sortTypeaheadGroups(groups, rankedResults).forEach((group) => {
      if (!group.results || !group.results.length) return;
      html.push(`<div class="typeahead-group" role="group" aria-label="${escapeHtml(group.label)}" data-group="${escapeHtml(group.kind)}">`);
      html.push(`<div class="typeahead-label">${escapeHtml(group.label)}</div>`);
      group.results.forEach((hit) => {
        const index = items.length;
        const id = `typeahead-opt-${index}`;
        items.push(hit);
        const alias = hit.matched_alias
          ? `<span class="typeahead-alias">matched alias: ${escapeHtml(hit.matched_alias)}</span>`
          : "";
        let titleHtml = `<strong>${escapeHtml(hit.title)}</strong>`;
        if (group.kind === "source" || hit.kind === "source") {
          const parsed = splitSourceTitle(hit.title);
          if (parsed.code) {
            titleHtml = `<span class="typeahead-title-row"><strong>${escapeHtml(parsed.title)}</strong><span class="typeahead-code">${escapeHtml(parsed.code)}</span></span>`;
          }
        }
        html.push(`<button type="button" class="typeahead-option" role="option" id="${id}" data-index="${index}" data-route="${escapeHtml(hit.route)}" aria-selected="false">
          ${titleHtml}
          <span class="typeahead-summary">${escapeHtml(hit.summary || "")}</span>
          ${alias}
        </button>`);
      });
      html.push("</div>");
    });
    state.typeahead.items = items;
    state.typeahead.active = -1;
    if (!items.length) {
      box.innerHTML = `<p class="typeahead-empty">No local matches for “${escapeHtml(query)}”.</p>`;
    } else {
      box.innerHTML = html.join("");
    }
    box.hidden = false;
    state.typeahead.open = true;
    field.setAttribute("aria-expanded", "true");
    field.removeAttribute("aria-activedescendant");
  }

  async function refreshTypeahead() {
    const query = typeaheadField().value.trim();
    if (!query) {
      closeTypeahead();
      return;
    }
    const request = ++state.typeahead.request;
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}&limit=20`);
    const data = await response.json();
    if (request !== state.typeahead.request) return;
    if (typeaheadField().value.trim() !== query) return;
    renderTypeahead(query, data.groups || [], data.results || []);
  }

  function scheduleTypeahead() {
    window.clearTimeout(state.typeahead.timer);
    state.typeahead.timer = window.setTimeout(() => {
      refreshTypeahead().catch(() => closeTypeahead());
    }, 140);
  }

  function citationPopover() {
    return $("#citation-popover");
  }

  function closeCitationPopover(restoreFocus = true) {
    const popover = citationPopover();
    const trigger = state.citation.trigger;
    popover.hidden = true;
    popover.innerHTML = "";
    state.citation.open = false;
    state.citation.trigger = null;
    document.querySelectorAll(".cite-btn[aria-expanded='true']").forEach((btn) => {
      btn.setAttribute("aria-expanded", "false");
    });
    if (restoreFocus && trigger && document.contains(trigger)) {
      trigger.focus();
    }
  }

  function placeCitationPopover(anchor) {
    const popover = citationPopover();
    const rect = anchor.getBoundingClientRect();
    const width = popover.offsetWidth;
    const height = popover.offsetHeight;
    const contents = document.querySelector("[data-testid=article-contents]");
    const contentsLeft = contents ? contents.getBoundingClientRect().left : window.innerWidth;
    let left = rect.left;
    let top = rect.bottom + 8;
    if (left + width > contentsLeft - 8) left = Math.max(8, contentsLeft - width - 8);
    if (left + width > window.innerWidth - 8) left = Math.max(8, window.innerWidth - width - 8);
    if (left < 8) left = 8;
    if (top + height > window.innerHeight - 8) top = rect.top - height - 8;
    if (top < 8) top = 8;
    popover.style.left = `${left}px`;
    popover.style.top = `${top}px`;
  }

  function openCitationPopover(button) {
    const id = button.dataset.cite;
    const record = CITATIONS[id];
    if (!record) return;
    closeHistoryMenu(false);
    closeTypeahead();
    const popover = citationPopover();
    popover.innerHTML = `
      <h2 id="citation-popover-title">${escapeHtml(record.id)}</h2>
      <p>${escapeHtml(record.citation)}</p>
      <p class="citation-status">${escapeHtml(record.status)}</p>
      <p class="citation-jump"><a href="#sources-credits" data-jump-sources="${escapeHtml(record.id)}" data-testid="jump-to-sources">Jump to Sources &amp; notes</a></p>
    `;
    popover.hidden = false;
    state.citation.open = true;
    state.citation.trigger = button;
    button.setAttribute("aria-expanded", "true");
    placeCitationPopover(button);
    const jump = popover.querySelector("[data-jump-sources]");
    if (jump) jump.focus();
  }

  function jumpToSources(sourceId) {
    closeCitationPopover(false);
    const entry = document.getElementById(`ref-${sourceId}`) || document.getElementById(`achievement-cite-${sourceId}`);
    const section = document.getElementById("sources") || document.getElementById("sources-credits");
    const target = section || entry;
    if (!target) return;
    document.querySelectorAll(".ref-entry.is-target").forEach((node) => node.classList.remove("is-target"));
    if (entry) entry.classList.add("is-target");
    target.scrollIntoView({ block: "start" });
  }

  function historyMenu() {
    return $("#history-menu");
  }

  function closeHistoryMenu(restoreFocus = true) {
    const menu = historyMenu();
    menu.hidden = true;
    menu.innerHTML = "";
    state.historyMenuOpen = false;
    $("#btn-history").setAttribute("aria-expanded", "false");
    if (restoreFocus) $("#btn-history").focus();
  }

  function renderHistoryMenu() {
    const menu = historyMenu();
    const items = state.history
      .map((entry, index) => {
        const current = index === state.index ? " is-current" : "";
        return `<button type="button" class="history-item${current}" data-history-index="${index}" data-testid="history-item-${index}">
          ${escapeHtml(entry.label)}
        </button>`;
      })
      .join("");
    menu.innerHTML = `<h2>Reading history</h2>${items || "<p>No earlier stops.</p>"}`;
  }

  function openHistoryMenu() {
    closeCitationPopover(false);
    closeTypeahead();
    renderHistoryMenu();
    historyMenu().hidden = false;
    state.historyMenuOpen = true;
    $("#btn-history").setAttribute("aria-expanded", "true");
    const current = historyMenu().querySelector(".history-item.is-current") || historyMenu().querySelector(".history-item");
    if (current) current.focus();
  }

  async function render({ restoreScroll = false } = {}) {
    const { parts, query } = parseRoute(currentRoute());
    const view = parts[0] || "home";
    const scrollTop = restoreScroll ? currentEntry().scrollTop || 0 : 0;
    updateChrome();
    closeTypeahead();
    unbindArticleChrome();
    if (state.lightbox.open) closeArchivalLightbox(false);
    stopListening();
    main.classList.toggle("is-game-view", view === "game");
    if (view === "home") renderHome();
    else if (view === "article") await renderArticle(parts[1] || "");
    else if (view === "timeline") renderTimeline();
    else if (view === "game") await renderGame(parts[1] || "");
    else if (view === "index") await renderIndex(query.get("letter"));
    else if (view === "atlas") renderAtlas();
    else if (view === "games") renderGames();
    else if (view === "library" && parts[1] === "bibliography") renderBibliography();
    else if (view === "library") renderLibrary();
    else if (view === "backups") renderBackups();
    else if (view === "cabinet") renderCabinet();
    else if (view === "books") renderBooks();
    else if (view === "source") renderSource(parts[1] || "");
    else if (view === "search") await renderSearch(query.get("q") || "");
    else if (view === "newspapers") renderCoverage("newspaper");
    else if (view === "magazines") renderCoverage("magazine");
    else if (view === "achievements") renderAchievements();
    else if (view === "catalog") await renderCatalog(parts[1] || "", query);
    else renderHome();
    if (view !== "game") stopGamePlay();
    main.focus({ preventScroll: true });
    if (restoreScroll) applyScroll(scrollTop);
    else main.scrollTop = 0;
  }

  document.addEventListener("click", (event) => {
    const go = event.target.closest("[data-go]");
    if (go) {
      event.preventDefault();
      navigate(go.dataset.go);
      return;
    }
    const link = event.target.closest("a[href^='#/']");
    if (link) {
      event.preventDefault();
      const scrollId = link.dataset.scroll;
      navigate(link.getAttribute("href"));
      if (scrollId) {
        requestAnimationFrame(() => {
          const target = document.getElementById(scrollId);
          if (target) target.scrollIntoView({ block: "start" });
        });
      }
      return;
    }
    const eraBtn = event.target.closest("[data-timeline-era]");
    if (eraBtn) {
      state.timelineEra = eraBtn.dataset.timelineEra;
      if (state.timelineEra === "origins") state.timelineYearStart = 1850;
      else if (state.timelineEra === "1900-1945" || state.timelineEra === "1920s") state.timelineYearStart = 1900;
      else if (state.timelineEra === "1946-1999") state.timelineYearStart = 1946;
      else if (state.timelineEra === "2000-2026") state.timelineYearStart = 1986;
      renderTimeline();
      updateChrome();
      return;
    }
    const categoryBtn = event.target.closest("[data-timeline-category]");
    if (categoryBtn) {
      state.timelineCategory = categoryBtn.dataset.timelineCategory;
      renderTimeline();
      updateChrome();
      return;
    }
    const backupBtn = event.target.closest("[data-testid=create-local-backup]");
    if (backupBtn) {
      createLocalBackup();
      return;
    }
    const restoreBtn = event.target.closest("[data-testid=restore-local-backup]");
    if (restoreBtn) {
      restoreLocalBackup();
      return;
    }
    if (event.target.closest("[data-testid=restore-confirm-accept]")) {
      confirmRestoreLocalBackup();
      return;
    }
    if (event.target.closest("[data-testid=restore-confirm-cancel]") || event.target.id === "restore-confirm") {
      closeRestoreConfirm(true);
      return;
    }
    const marker = event.target.closest("[data-event]");
    if (marker) {
      state.selectedEvent = marker.dataset.event;
      renderTimeline();
      updateChrome();
    }
  });

  $("#btn-home").addEventListener("click", () => navigate("#/home"));
  $("#btn-back").addEventListener("click", goBack);
  $("#btn-forward").addEventListener("click", goForward);
  $("#btn-history").addEventListener("click", (event) => {
    event.stopPropagation();
    if (state.historyMenuOpen) closeHistoryMenu(true);
    else openHistoryMenu();
  });
  $("#history-menu").addEventListener("click", (event) => {
    const item = event.target.closest("[data-history-index]");
    if (!item) return;
    jumpToHistory(Number(item.dataset.historyIndex));
  });
  $("#history-menu").addEventListener("keydown", (event) => {
    const items = [...historyMenu().querySelectorAll(".history-item")];
    const current = items.indexOf(document.activeElement);
    if (event.key === "ArrowDown" && items.length) {
      event.preventDefault();
      items[(current + 1) % items.length].focus();
    }
    if (event.key === "ArrowUp" && items.length) {
      event.preventDefault();
      items[(current - 1 + items.length) % items.length].focus();
    }
  });
  $("#btn-index").addEventListener("click", () => navigate("#/index"));
  $("#btn-atlas").addEventListener("click", () => navigate("#/atlas"));
  $("#btn-timeline").addEventListener("click", () => navigate("#/timeline"));
  $("#btn-games").addEventListener("click", () => navigate("#/games"));
  $("#btn-library").addEventListener("click", () => navigate("#/library"));
  function moreMenuItems() {
    const menu = $("#more-menu");
    if (!menu) return [];
    return [...menu.querySelectorAll("[role=menuitem], a[href], button:not([disabled])")];
  }

  function closeMoreMenu(restoreFocus = false) {
    const menu = $("#more-menu");
    if (!menu) return;
    menu.hidden = true;
    const trigger = $("#btn-more");
    if (trigger) {
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) trigger.focus();
    }
  }

  function openMoreMenu(focusPosition = null) {
    const menu = $("#more-menu");
    const trigger = $("#btn-more");
    if (!menu || !trigger) return;
    menu.hidden = false;
    trigger.setAttribute("aria-expanded", "true");
    const items = moreMenuItems();
    if (focusPosition === "first" && items.length) items[0].focus();
    else if (focusPosition === "last" && items.length) items[items.length - 1].focus();
  }

  $("#btn-more").addEventListener("click", () => {
    const menu = $("#more-menu");
    if (menu.hidden) openMoreMenu("first");
    else closeMoreMenu(false);
  });
  $("#btn-more").addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      openMoreMenu("first");
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      openMoreMenu("last");
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeMoreMenu(true);
    }
  });
  $("#more-menu").addEventListener("keydown", (event) => {
    const items = moreMenuItems();
    if (!items.length) return;
    const index = items.indexOf(document.activeElement);
    if (event.key === "ArrowDown") {
      event.preventDefault();
      items[(index + 1) % items.length].focus();
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      items[(index - 1 + items.length) % items.length].focus();
    } else if (event.key === "Home") {
      event.preventDefault();
      items[0].focus();
    } else if (event.key === "End") {
      event.preventDefault();
      items[items.length - 1].focus();
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeMoreMenu(true);
    }
  });
  $("#btn-text-normal").addEventListener("click", () => applyTextSize("normal"));
  $("#btn-text-large").addEventListener("click", () => applyTextSize("large"));
  $("#search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    if (state.typeahead.open && state.typeahead.active >= 0) {
      const hit = state.typeahead.items[state.typeahead.active];
      if (hit) {
        openTypeaheadRoute(hit.route);
        return;
      }
    }
    const q = $("#search-field").value.trim();
    closeTypeahead();
    if (q) navigate(`#/search?q=${encodeURIComponent(q)}`);
  });
  $("#search-field").addEventListener("input", () => {
    scheduleTypeahead();
  });
  $("#search-field").addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!state.typeahead.open) {
        refreshTypeahead().then(() => {
          if (state.typeahead.items.length) setActiveTypeahead(0);
        });
        return;
      }
      if (state.typeahead.items.length) {
        setActiveTypeahead(state.typeahead.active < 0 ? 0 : state.typeahead.active + 1);
      }
      return;
    }
    if (event.key === "ArrowUp") {
      if (!state.typeahead.open || !state.typeahead.items.length) return;
      event.preventDefault();
      setActiveTypeahead(state.typeahead.active < 0 ? state.typeahead.items.length - 1 : state.typeahead.active - 1);
      return;
    }
    if (event.key === "Enter" && state.typeahead.open && state.typeahead.active >= 0) {
      event.preventDefault();
      const hit = state.typeahead.items[state.typeahead.active];
      if (hit) openTypeaheadRoute(hit.route);
      return;
    }
    if (event.key === "Escape") {
      const boxEl = typeaheadBox();
      if (state.typeahead.open || (boxEl && !boxEl.hidden)) {
        event.preventDefault();
        event.stopPropagation();
        closeTypeahead();
      }
      return;
    }
  });
  $("#search-typeahead").addEventListener("mousedown", (event) => {
    const option = event.target.closest("[role=option]");
    if (!option) return;
    event.preventDefault();
    openTypeaheadRoute(option.dataset.route);
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".search-combo")) closeTypeahead();
    const listeningAction = event.target.closest("[data-listening-action]");
    if (listeningAction) {
      event.preventDefault();
      const audio = document.querySelector("[data-testid=listening-audio]");
      const action = listeningAction.dataset.listeningAction;
      if (action === "toggle" && audio) {
        if (audio.paused) audio.play().catch(() => announceListening("Recording unavailable in this build."));
        else audio.pause();
      } else if (action === "primary") {
        selectListeningTrack("primary");
      } else if (action === "alternate") {
        selectListeningTrack("alternate");
      } else if (action === "mute" && audio) {
        audio.muted = !audio.muted;
        listeningAction.setAttribute("aria-pressed", audio.muted ? "true" : "false");
        listeningAction.textContent = audio.muted ? "Unmute" : "Mute";
      }
      return;
    }
    const lightboxOpen = event.target.closest("[data-open-lightbox]");
    if (lightboxOpen) {
      event.preventDefault();
      openArchivalLightbox(lightboxOpen);
      return;
    }
    if (event.target.closest("[data-close-lightbox]") || event.target.id === "archival-lightbox") {
      closeArchivalLightbox(true);
      return;
    }
    const citeBtn = event.target.closest(".cite-btn");
    if (citeBtn) {
      event.preventDefault();
      if (state.citation.open && state.citation.trigger === citeBtn) closeCitationPopover(true);
      else openCitationPopover(citeBtn);
      return;
    }
    const jump = event.target.closest("[data-jump-sources]");
    if (jump) {
      event.preventDefault();
      jumpToSources(jump.dataset.jumpSources);
      return;
    }
    if (state.citation.open && !event.target.closest("#citation-popover")) {
      closeCitationPopover(true);
    }
    if (state.historyMenuOpen && !event.target.closest(".history-combo")) {
      closeHistoryMenu(false);
    }
    if (!event.target.closest(".more-combo")) {
      closeMoreMenu();
    }
  });
  window.addEventListener("resize", () => {
    if (state.citation.open && state.citation.trigger) placeCitationPopover(state.citation.trigger);
    if (document.querySelector("[data-view=game]")) {
      const stored = Number(localStorage.getItem("chessopedia-board-size"));
      if (Number.isFinite(stored) && stored > 0) state.board.size = stored;
      setBoardSize(state.board.size, { persist: false });
      window.requestAnimationFrame(() => {
        syncBoardSizeForLayout();
        fitBoardToViewport();
        syncPlayerBarWidth();
        syncScoresheetHeight();
      });
    }
  });
  document.addEventListener("input", (event) => {
    const audio = document.querySelector("[data-testid=listening-audio]");
    if (!audio) return;
    if (event.target.matches("[data-testid=listening-scrub]")) {
      audio.currentTime = Number(event.target.value) || 0;
    }
    if (event.target.matches("[data-testid=listening-volume]")) {
      audio.volume = Math.max(0, Math.min(1, Number(event.target.value) / 100));
    }
  });
  document.addEventListener("change", (event) => {
    if (event.target.matches("[data-testid=board-theme-select]")) {
      state.board.theme = event.target.value;
      applyBoardPrefs();
      persistBoardPrefs();
      return;
    }
    if (event.target.matches("[data-testid=piece-set-select]")) {
      state.board.pieceSet = event.target.value;
      persistBoardPrefs();
      if (state.game.id) renderGame(state.game.id);
      return;
    }
    if (event.target.matches("[data-testid=game-switch-select]")) {
      const route = event.target.value;
      if (route) navigate(route);
    }
    if (event.target.matches("[data-playlist-filter]")) {
      applyPlaylistFilter(event.target.dataset.playlistFilter, event.target.value);
    }
    if (event.target.matches("[data-testid=pgn-file-input]") && event.target.files && event.target.files[0]) {
      const strip = Boolean((document.querySelector("[data-testid=strip-annotations]") || {}).checked);
      previewSelectedPgn(event.target.files[0], strip).catch((error) => {
        rootImportBody(`<p>${escapeHtml(error.message)}</p><button type="button" class="tb-btn" data-testid="import-cancel">Close</button>`);
      });
    }
  });
  main.addEventListener("input", (event) => {
    if (event.target.matches("[data-testid=game-filter]")) {
      state.gameFilter = event.target.value;
      refreshGameSwitcher();
    }
    if (event.target.matches("[data-testid=tournament-search]")) {
      applyPlaylistFilter("q", event.target.value);
    }
    if (event.target.matches("[data-testid=playlist-picker-filter]")) {
      const needle = event.target.value.trim().toLowerCase();
      const select = document.querySelector("[data-testid=playlist-picker]");
      if (!select) return;
      [...select.options].forEach((option) => {
        option.hidden = Boolean(needle) && !option.textContent.toLowerCase().includes(needle);
      });
    }
  });
  main.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.matches("[data-testid=game-filter]")) {
      event.preventDefault();
      const matches = Object.values(CONTENT.games).filter((game) => gameMatchesFilter(game, state.gameFilter));
      if (matches.length === 1 && matches[0].route) navigate(matches[0].route);
      else jumpToSelectedGame();
    }
  });
  main.addEventListener("scroll", () => {
    if (state.citation.open && state.citation.trigger) placeCitationPopover(state.citation.trigger);
  });
  function shortcutHelpFocusable() {
    const help = $("#shortcut-help");
    if (!help) return [];
    return [...help.querySelectorAll("button:not([disabled]), a[href], [tabindex]:not([tabindex='-1'])")];
  }

  function setShortcutHelpBackgroundInert(inert) {
    ["#app", ".skip-link", "#citation-popover", "#archival-lightbox", "#restore-confirm", "#pgn-import-dialog"].forEach((selector) => {
      document.querySelectorAll(selector).forEach((node) => {
        if (inert) node.setAttribute("inert", "");
        else node.removeAttribute("inert");
      });
    });
  }

  function openShortcutHelp(trigger) {
    const help = $("#shortcut-help");
    if (!help) return;
    state.shortcutHelp = { open: true, trigger: trigger || document.activeElement };
    setShortcutHelpBackgroundInert(true);
    help.hidden = false;
    const closeBtn = $("#help-close");
    if (closeBtn) closeBtn.focus();
  }

  function closeShortcutHelp(restoreFocus = true) {
    const help = $("#shortcut-help");
    const trigger = state.shortcutHelp && state.shortcutHelp.trigger;
    if (help) help.hidden = true;
    setShortcutHelpBackgroundInert(false);
    state.shortcutHelp = { open: false, trigger: null };
    if (restoreFocus && trigger && document.contains(trigger)) trigger.focus();
  }

  function trapShortcutHelpFocus(event) {
    if (!state.shortcutHelp || !state.shortcutHelp.open || event.key !== "Tab") return;
    const items = shortcutHelpFocusable();
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    if (!items.includes(active)) {
      event.preventDefault();
      (event.shiftKey ? last : first).focus();
      return;
    }
    if (event.shiftKey && active === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  }

  $("#help-close").addEventListener("click", () => {
    closeShortcutHelp(true);
  });

  document.addEventListener("click", (event) => {
    if (event.target.closest("[data-import-preset]")) {
      const button = event.target.closest("[data-import-preset]");
      const sidecar = tournamentSidecarFor(parseRoute(currentRoute()).parts[1] || "", "");
      openImportDialog({
        kind: button.dataset.importPreset,
        playerId: button.dataset.playerId || "",
        tournamentId: sidecar ? sidecar.tournament_id : "",
      }, button);
      return;
    }
    if (event.target.closest("[data-testid=import-cancel]")) {
      closeImportDialog();
      return;
    }
    if (event.target.closest("[data-testid=confirm-import]")) {
      confirmCurrentImport().catch((error) => {
        rootImportBody(`<p>${escapeHtml(error.message)}</p><button type="button" class="tb-btn" data-testid="import-cancel">Close</button>`);
      });
      return;
    }
    if (event.target.closest("[data-playlist-step]")) {
      stepPlaylist(Number(event.target.closest("[data-playlist-step]").dataset.playlistStep));
      return;
    }
    if (event.target.closest("[data-testid=playlist-picker-go]")) {
      const select = document.querySelector("[data-testid=playlist-picker]");
      if (select && select.value) navigate(select.value);
      return;
    }
    if (event.target.id === "game-back") goBack();
    if (event.target.closest("[data-testid=game-switch-go]")) {
      jumpToSelectedGame();
      return;
    }
    const gameAction = event.target.closest("[data-game-action]");
    if (gameAction) {
      const action = gameAction.dataset.gameAction;
      const game = currentGameRecord(state.game.id);
      const replay = replayFor(game);
      const maxPly = replay && replay.plies ? replay.plies.length - 1 : 0;
      if (action === "first") {
        stopGamePlay();
        setGamePly(0);
      }
      if (action === "prev") {
        stopGamePlay();
        setGamePly(state.game.ply - 1);
      }
      if (action === "next") {
        stopGamePlay();
        setGamePly(state.game.ply + 1);
      }
      if (action === "last") {
        stopGamePlay();
        setGamePly(maxPly);
      }
      if (action === "play") {
        if (state.game.playing) {
          stopGamePlay();
          renderGame(state.game.id);
        } else {
          startGamePlay();
        }
      }
      if (action === "flip") {
        state.game.flipped = !state.game.flipped;
        renderGame(state.game.id);
      }
      if (action === "toggle-pgn") {
        state.game.showPgn = !state.game.showPgn;
        renderGame(state.game.id);
      }
      if (action === "toggle-score") {
        state.game.scoreCollapsed = !state.game.scoreCollapsed;
        localStorage.setItem("chessopedia-score-collapsed", state.game.scoreCollapsed ? "1" : "0");
        renderGame(state.game.id);
        const button = document.querySelector("[data-testid=toggle-scoresheet]");
        if (button) button.focus();
      }
      if (action === "toggle-meta") {
        state.game.metaCollapsed = !state.game.metaCollapsed;
        localStorage.setItem("chessopedia-meta-collapsed", state.game.metaCollapsed ? "1" : "0");
        renderGame(state.game.id);
        const button = document.querySelector("[data-testid=toggle-metadata]");
        if (button) button.focus();
      }
      if (action === "copy-pgn") copyText(game.pgn_text || "");
      if (action === "copy-fen") {
        const ply = replay && replay.plies ? replay.plies[state.game.ply] : null;
        copyText((ply && ply.fen) || START_FEN);
      }
      return;
    }
    const preset = event.target.closest("[data-board-preset]");
    if (preset) {
      setBoardSize(BOARD_PRESETS[preset.dataset.boardPreset] || BOARD_DEFAULT);
      return;
    }
    const moveBtn = event.target.closest("[data-ply]");
    if (moveBtn) {
      stopGamePlay();
      setGamePly(Number(moveBtn.dataset.ply));
      return;
    }
    const viewToggle = event.target.closest("[data-view-toggle-screen]");
    if (viewToggle) {
      const screen = viewToggle.dataset.viewToggleScreen;
      const mode = viewToggle.dataset.viewToggleMode;
      setViewMode(screen, mode);
      if (screen === "books") renderBooks();
      else if (screen === "index") renderIndex((location.hash.match(/[?&]letter=([A-Za-z])/) || [])[1] || "");
      else if (screen === "games") renderGames();
      else if (screen === "timeline") renderTimeline();
      return;
    }
    if (event.target.id === "period-prev") {
      if (state.timelineEra !== "origins" && state.timelineYearStart <= 1900) {
        state.timelineEra = "origins";
        state.timelineYearStart = 600;
      } else {
        state.timelineYearStart = Math.max(1850, state.timelineYearStart - 40);
      }
      renderTimeline();
    }
    if (event.target.id === "period-next") {
      if (state.timelineEra === "origins") {
        state.timelineEra = "1900-1945";
        state.timelineYearStart = 1900;
      } else {
        state.timelineYearStart = Math.min(1986, state.timelineYearStart + 40);
      }
      renderTimeline();
    }
  });

  document.addEventListener("keydown", (event) => {
    const help = $("#shortcut-help");
    const typing = Boolean(
      event.target &&
      (event.target.tagName === "INPUT" ||
        event.target.tagName === "TEXTAREA" ||
        event.target.tagName === "SELECT" ||
        event.target.isContentEditable)
    );
    if (state.restoreConfirm.open) {
      trapRestoreConfirmFocus(event);
      if (event.key === "Escape") {
        event.preventDefault();
        closeRestoreConfirm(true);
      }
      return;
    }
    if (state.importDialog && state.importDialog.open) {
      trapImportDialogFocus(event);
      if (event.key === "Escape") {
        event.preventDefault();
        closeImportDialog(true);
      }
      return;
    }
    if (state.shortcutHelp && state.shortcutHelp.open) {
      trapShortcutHelpFocus(event);
      if (event.key === "Escape") {
        event.preventDefault();
        closeShortcutHelp(true);
      }
      return;
    }
    if (state.lightbox.open) {
      trapLightboxFocus(event);
      if (event.key === "Escape") {
        event.preventDefault();
        closeArchivalLightbox(true);
        return;
      }
      if (event.key === "+" || event.key === "=") {
        event.preventDefault();
        setLightboxZoom(state.lightbox.zoom + 0.25);
        return;
      }
      if (event.key === "-") {
        event.preventDefault();
        setLightboxZoom(state.lightbox.zoom - 0.25);
        return;
      }
      if (event.key === "0") {
        event.preventDefault();
        setLightboxZoom(1);
        return;
      }
      if (state.lightbox.zoom > 1) {
        if (event.key === "ArrowLeft") { event.preventDefault(); panLightboxBy(48, 0); return; }
        if (event.key === "ArrowRight") { event.preventDefault(); panLightboxBy(-48, 0); return; }
        if (event.key === "ArrowUp") { event.preventDefault(); panLightboxBy(0, 48); return; }
        if (event.key === "ArrowDown") { event.preventDefault(); panLightboxBy(0, -48); return; }
      }
      return;
    }
    if (event.key === "Escape") {
      const moreMenu = $("#more-menu");
      if (moreMenu && !moreMenu.hidden) {
        event.preventDefault();
        closeMoreMenu(true);
        return;
      }
      if (state.citation.open) {
        closeCitationPopover(true);
        return;
      }
      if (state.historyMenuOpen) {
        closeHistoryMenu(true);
        return;
      }
      const boxEl = typeaheadBox();
      if (state.typeahead.open || (boxEl && !boxEl.hidden)) {
        event.preventDefault();
        closeTypeahead();
        return;
      }
      if (help && !help.hidden) closeShortcutHelp(true);
      return;
    }
    if (event.key === "?" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault();
      openShortcutHelp(document.activeElement);
      return;
    }
    if (
      (event.key === "/" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey) ||
      ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k")
    ) {
      event.preventDefault();
      $("#search-field").focus();
      return;
    }
    const onGame = (parseRoute(currentRoute()).parts[0] || "") === "game";
    if (onGame && !typing && !event.altKey && !event.ctrlKey && !event.metaKey) {
      const game = currentGameRecord(state.game.id);
      const replay = replayFor(game);
      const maxPly = replay && replay.plies ? replay.plies.length - 1 : 0;
      if (event.shiftKey && (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
        event.preventDefault();
        if (playlistActive(playlistQueryFromRoute())) stepPlaylist(event.key === "ArrowLeft" ? -1 : 1);
        return;
      }
      if ((event.key === "[" || event.key === "]") && !event.shiftKey) {
        event.preventDefault();
        if (playlistActive(playlistQueryFromRoute())) stepPlaylist(event.key === "[" ? -1 : 1);
        return;
      }
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        stopGamePlay();
        setGamePly(state.game.ply - 1);
        return;
      }
      if (event.key === "ArrowRight") {
        event.preventDefault();
        stopGamePlay();
        setGamePly(state.game.ply + 1);
        return;
      }
      if (event.key === "Home") {
        event.preventDefault();
        stopGamePlay();
        setGamePly(0);
        return;
      }
      if (event.key === "End") {
        event.preventDefault();
        stopGamePlay();
        setGamePly(maxPly);
        return;
      }
      if (event.key === "f" || event.key === "F") {
        event.preventDefault();
        state.game.flipped = !state.game.flipped;
        renderGame(state.game.id);
        return;
      }
    }
    if (!event.altKey || event.metaKey || event.ctrlKey) return;
    const key = event.key.toLowerCase();
    const code = event.code || "";
    let handled = true;
    const blurIfInput = () => {
      if (typing && document.activeElement && typeof document.activeElement.blur === "function") {
        document.activeElement.blur();
      }
    };
    if (key === "h" || code === "KeyH") { blurIfInput(); navigate("#/home"); }
    else if (event.key === "ArrowLeft" || code === "ArrowLeft") { blurIfInput(); goBack(); }
    else if (event.key === "ArrowRight" || code === "ArrowRight") { blurIfInput(); goForward(); }
    else if (key === "1" || code === "Digit1") { blurIfInput(); navigate("#/index"); }
    else if (key === "2" || code === "Digit2") { blurIfInput(); navigate("#/atlas"); }
    else if (key === "3" || code === "Digit3") { blurIfInput(); navigate("#/timeline"); }
    else if (key === "4" || code === "Digit4") { blurIfInput(); navigate("#/games"); }
    else if (key === "5" || code === "Digit5") { blurIfInput(); navigate("#/library"); }
    else if (event.key === "+" || event.key === "=" || code === "Equal") applyTextSize("large");
    else if (event.key === "-" || event.key === "_" || code === "Minus") applyTextSize("normal");
    else handled = false;
    if (handled) event.preventDefault();
  });

  window.addEventListener("hashchange", () => {
    closeTypeahead();
    const hash = location.hash || "#/home";
    if (!hash.startsWith("#/")) return;
    if (hash !== currentRoute()) navigate(hash);
  });

  applyTextSize(state.textSize);
  applyBoardPrefs();
  Promise.all([refreshRecoveryBanner(), loadContent()])
    .then(() => {
      if (location.hash && location.hash !== "#/home") {
        state.history = [makeHistoryEntry("#/home"), makeHistoryEntry(location.hash)];
        state.index = 1;
      } else {
        history.replaceState(null, "", "#/home");
      }
      render();
    })
    .catch((error) => {
      main.innerHTML = `<section class="paper-view"><h1>Content pack unavailable</h1><p>${escapeHtml(error.message)}</p></section>`;
    });
})();
