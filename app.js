/* App launcher: reads data/apps.json (descriptions) and data/live.json (versions, downloads,
   screenshots; refreshed by GitHub Actions). If live.json is missing, the app page asks the
   GitHub API directly. */
(() => {
  "use strict";

  const T = {
    el: {
      subtitle: "Εφαρμογές για Windows και Android",
      search: "Αναζήτηση…",
      heroTitle: "Οι εφαρμογές μου",
      heroText: "Διάλεξε μια εφαρμογή για να δεις τι κάνει, screenshots και το αρχείο λήψης. Όλες είναι δωρεάν και ανοιχτού κώδικα.",
      all: "Όλες",
      back: "Όλες οι εφαρμογές",
      download: "Λήψη",
      downloadApk: "Λήψη APK",
      releases: "Εκδόσεις",
      soon: "Σύντομα",
      source: "Κώδικας στο GitHub",
      about: "Τι κάνει",
      features: "Χαρακτηριστικά",
      noShots: "Δεν υπάρχουν ακόμη screenshots για αυτή την εφαρμογή.",
      noResults: "Δεν βρέθηκε εφαρμογή.",
      footer: "Όλες οι εφαρμογές είναι δωρεάν και ο κώδικάς τους είναι στο GitHub.",
      prerelease: "δοκιμαστική",
      alphaHint: "Έκδοση alpha: σε πρώιμη ανάπτυξη",
      alphaNote: "Έκδοση alpha: το παιχνίδι είναι σε πρώιμη ανάπτυξη, οπότε μπορεί να έχει bugs και να λείπουν πράγματα.",
      noteWin: "Οι εφαρμογές δεν έχουν ψηφιακή υπογραφή, οπότε τα Windows μπορεί να δείξουν «Τα Windows προστάτευσαν τον υπολογιστή σας». Πάτα «Περισσότερες πληροφορίες» → «Εκτέλεση οπωσδήποτε».",
      noteAndroid: "Για να εγκαταστήσεις το APK, άνοιξέ το από το κινητό και επίτρεψε την εγκατάσταση από αυτή την πηγή όταν σου το ζητήσει.",
      count: n => n === 1 ? "1 εφαρμογή" : `${n} εφαρμογές`
    },
    en: {
      subtitle: "Apps for Windows and Android",
      search: "Search…",
      heroTitle: "My apps",
      heroText: "Pick an app to see what it does, screenshots and the download. All of them are free and open source.",
      all: "All",
      back: "All apps",
      download: "Download",
      downloadApk: "Download APK",
      releases: "Releases",
      soon: "Coming soon",
      source: "Source on GitHub",
      about: "What it does",
      features: "Features",
      noShots: "No screenshots for this app yet.",
      noResults: "No app found.",
      footer: "All apps are free and their source code is on GitHub.",
      prerelease: "pre-release",
      alphaHint: "Alpha version: early development",
      alphaNote: "Alpha version: the game is in early development, so expect bugs and missing content.",
      noteWin: "The apps aren't code-signed, so Windows may say \"Windows protected your PC\". Click \"More info\" → \"Run anyway\".",
      noteAndroid: "To install the APK, open it on your phone and allow installs from that source when asked.",
      count: n => n === 1 ? "1 app" : `${n} apps`
    }
  };

  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } }
  };

  let cfg = null, live = {}, lang = store.get("lang") || "el";
  if (!T[lang]) lang = "en";
  let platform = store.get("platform") || "windows";
  let category = "all";
  const $ = s => document.querySelector(s);
  const view = $("#view"), q = $("#q");
  const t = k => T[lang][k];
  const L = o => (o && (o[lang] || o.el || o.en)) || "";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const raw = (repo, path) => `https://raw.githubusercontent.com/${cfg.owner}/${repo}/HEAD/${path.split("/").map(encodeURIComponent).join("/")}`;
  const repoUrl = app => `https://github.com/${cfg.owner}/${app.repo}`;
  const shotsOf = app => {
    const found = (live[app.id] || {}).screenshots || [];
    const list = found.length ? found : (app.screenshots || []);
    return list.map(p => /^https?:/.test(p) ? p : raw(app.repo, p));
  };
  const fmtSize = b => b > 1e9 ? (b / 1e9).toFixed(1) + " GB" : b > 1e6 ? (b / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(b / 1e3)) + " KB";
  const fmtDate = s => s ? new Date(s).toLocaleDateString(lang === "el" ? "el-GR" : "en-GB", { day: "numeric", month: "short", year: "numeric" }) : "";

  function hue(str) { let h = 0; for (const c of str) h = (h * 31 + c.charCodeAt(0)) % 360; return h; }
  function iconHtml(app, cls = "icon") {
    const src = app.icon || (live[app.id] || {}).icon;
    if (src) return `<img class="${cls}" src="${esc(src)}" alt="" loading="lazy">`;
    const h = hue(app.name), letters = app.name.split(/\s+/).slice(0, 2).map(w => w[0]).join("").toUpperCase();
    return `<div class="${cls} mono" style="background:linear-gradient(135deg,hsl(${h} 65% 48%),hsl(${(h + 50) % 360} 60% 32%))">${esc(letters)}</div>`;
  }

  function applyStatic() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach(e => e.textContent = t(e.dataset.i18n));
    document.querySelectorAll("[data-i18n-ph]").forEach(e => e.placeholder = t(e.dataset.i18nPh));
    $("#lang").textContent = lang === "el" ? "EN" : "ΕΛ";
    document.title = `polemarxos · ${t("subtitle")}`;
  }

  /* ---------- Home ---------- */
  function matches(app, term) {
    if (!term) return true;
    const hay = [app.name, app.repo, L(app.tagline), L(app.description), ...(app.features ? app.features[lang] || [] : [])].join(" ").toLowerCase();
    return term.toLowerCase().split(/\s+/).every(w => hay.includes(w));
  }

  const badgeHtml = app => app.badge ? ` <span class="badge" title="${esc(t("alphaHint"))}">${esc(app.badge)}</span>` : "";

  function tile(app) {
    const v = (live[app.id] || {}).version;
    return `<button class="tile" type="button" data-id="${esc(app.id)}">
      ${iconHtml(app)}
      <div><h3>${esc(app.name)}${badgeHtml(app)}</h3><p>${esc(L(app.tagline))}</p></div>
      ${v ? `<span class="ver">${esc(v)}</span>` : ""}
    </button>`;
  }

  function renderHome() {
    const term = q.value.trim();
    const pool = term ? cfg.apps : cfg.apps.filter(a => a.platform === platform);
    const apps = pool.filter(a => (term || category === "all" || a.category === category) && matches(a, term));
    const cats = cfg.categories.filter(c => cfg.apps.some(a => a.platform === platform && a.category === c.id));
    if (!cats.some(c => c.id === category)) category = "all";

    let body = "";
    if (!apps.length) body = `<p class="empty">${esc(t("noResults"))}</p>`;
    else if (term) {
      for (const p of cfg.platforms) {
        const list = apps.filter(a => a.platform === p.id);
        if (list.length) body += `<h2 class="section-title">${esc(L(p))}</h2><div class="grid">${list.map(tile).join("")}</div>`;
      }
    } else if (category === "all") {
      for (const c of cats) {
        const list = apps.filter(a => a.category === c.id);
        if (list.length) body += `<h2 class="section-title">${esc(L(c))}</h2><div class="grid">${list.map(tile).join("")}</div>`;
      }
    } else body = `<div class="grid">${apps.map(tile).join("")}</div>`;

    const plat = cfg.platforms.map(p => {
      const n = cfg.apps.filter(a => a.platform === p.id).length;
      return `<button type="button" class="seg-btn" data-platform="${p.id}" aria-pressed="${!term && p.id === platform}">
        ${p.id === "windows" ? WIN_SVG : DROID_SVG}<span>${esc(L(p))}</span><small>${n}</small></button>`;
    }).join("");

    view.innerHTML = `
      <section class="hero"><h1>${esc(t("heroTitle"))}</h1><p>${esc(t("heroText"))}</p></section>
      <div class="seg" role="group">${plat}</div>
      ${term ? "" : `<div class="chips">
        <button class="chip" type="button" data-cat="all" aria-pressed="${category === "all"}">${esc(t("all"))}</button>
        ${cats.map(c => `<button class="chip" type="button" data-cat="${c.id}" aria-pressed="${category === c.id}">${esc(L(c))}</button>`).join("")}
      </div>`}
      ${body}`;
  }

  const WIN_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5 10.5 4.4v7.1H3zm8.5-1.2L21 3v8.5h-9.5zM3 12.5h7.5v7.1L3 18.5zm8.5 0H21V21l-9.5-1.3z"/></svg>`;
  const DROID_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 10h12v7a1 1 0 0 1-1 1h-1v3h-2v-3h-4v3H8v-3H7a1 1 0 0 1-1-1zm-3 0h2v6H3zm16 0h2v6h-2zM7.2 9a4.9 4.9 0 0 1 2.3-3.7L8.4 3.6l.6-.4 1.2 1.8a5.7 5.7 0 0 1 3.6 0l1.2-1.8.6.4-1.1 1.7A4.9 4.9 0 0 1 16.8 9zm2.6-2a.7.7 0 1 0 0 1.4.7.7 0 0 0 0-1.4m4.4 0a.7.7 0 1 0 0 1.4.7.7 0 0 0 0-1.4"/></svg>`;
  const DL_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 20h14"/></svg>`;
  const GH_SVG = `<svg viewBox="0 0 24 24" aria-hidden="true" style="fill:currentColor;stroke:none"><path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.4-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.4 1.1 3 .8.1-.6.3-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.7 1a9.5 9.5 0 0 1 5 0c1.9-1.3 2.7-1 2.7-1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.9-2.3 4.7-4.6 5 .4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2"/></svg>`;

  /* ---------- App page ---------- */
  function downloadBlock(app) {
    const info = live[app.id];
    const isApk = app.platform === "android";
    if (info === undefined) return `<span class="btn disabled">…</span>`;
    if (info.download) {
      const meta = [info.version, info.prerelease ? t("prerelease") : "", info.size ? fmtSize(info.size) : "", fmtDate(info.date)].filter(Boolean).join(" · ");
      return `<a class="btn primary" href="${esc(info.download)}">${DL_SVG}${esc(t(isApk ? "downloadApk" : "download"))}</a>
        <span class="meta">${esc(meta)}<br>${esc(info.file || "")}</span>`;
    }
    if (info.releaseUrl) return `<a class="btn primary" href="${esc(repoUrl(app))}/releases/latest" rel="noopener">${DL_SVG}${esc(t(isApk ? "downloadApk" : "download"))}</a>
        <span class="meta">${esc([info.version, fmtDate(info.date)].filter(Boolean).join(" · "))}</span>`;
    return `<span class="btn disabled">${esc(t("soon"))}</span>`;
  }

  function pickAsset(assets, app) {
    const compact = app.name.toLowerCase().replace(/[^a-z0-9]/g, "");
    const score = a => {
      const n = a.name.toLowerCase();
      let s;
      if (app.platform === "android") { if (!n.endsWith(".apk")) return -1; s = 50; }
      else {
        if (/(^|[-_. ])(linux|mac|macos|osx)([-_. ]|$)/.test(n)) return -1;
        if (n.endsWith(".exe")) s = 50 + (/setup|install/.test(n) ? 30 : 0) + (n.includes("standalone") ? 10 : 0);
        else if (n.endsWith(".msi")) s = 70;
        else if (n.endsWith(".zip")) s = 30 + (n.includes("win") ? 10 : 0);
        else return -1;
      }
      if (/arm64|armeabi|x86|v7a|v8a|test/.test(n)) s -= 20;
      if (compact && n.startsWith(compact.slice(0, 8))) s += 5;
      return s;
    };
    return assets.filter(a => score(a) > 0).sort((x, y) => score(y) - score(x))[0];
  }

  async function fetchLive(app) {
    const key = "rel:" + app.repo;
    try { const c = JSON.parse(sessionStorage.getItem(key) || "null"); if (c && Date.now() - c.t < 600000) return c.info; } catch { /* no storage */ }
    const base = `https://api.github.com/repos/${cfg.owner}/${app.repo}`;
    const info = {};
    try {
      let r = await fetch(base + "/releases/latest");
      let rel = r.ok ? await r.json() : null;
      if (!rel && r.status === 404) { r = await fetch(base + "/releases?per_page=1"); const a = r.ok ? await r.json() : []; rel = a[0] || null; }
      if (rel) {
        Object.assign(info, { version: rel.tag_name || rel.name, date: rel.published_at, releaseUrl: rel.html_url, prerelease: !!rel.prerelease });
        const pick = pickAsset(rel.assets || [], app);
        if (pick) Object.assign(info, { download: pick.browser_download_url, file: pick.name, size: pick.size });
      } else if (r.ok || r.status === 404) {
        info.none = true; // no release yet
      } else if (!r.ok && r.status !== 404) {
        return {}; // rate-limited: keep what data/live.json says
      }
    } catch { return {}; }
    try { sessionStorage.setItem(key, JSON.stringify({ t: Date.now(), info })); } catch { /* no storage */ }
    return info;
  }

  function renderApp(app) {
    const shots = shotsOf(app);
    const cat = cfg.categories.find(c => c.id === app.category);
    const plat = cfg.platforms.find(p => p.id === app.platform);
    const feats = (app.features && (app.features[lang] || app.features.el)) || [];
    view.innerHTML = `
      <a class="back" href="#/${app.platform}">← ${esc(t("back"))}</a>
      <section class="app-head">
        ${iconHtml(app)}
        <div class="titles">
          <h1>${esc(app.name)}${badgeHtml(app)}</h1>
          <p class="tag">${esc(L(app.tagline))}</p>
          <span class="cat">${esc(L(plat))}${cat ? " · " + esc(L(cat)) : ""}</span>
        </div>
        <div class="actions">
          <div id="dl" class="actions">${downloadBlock(app)}</div>
          <div class="row-actions"><a class="btn ghost" href="${esc(repoUrl(app))}" rel="noopener">${GH_SVG}${esc(t("source"))}</a></div>
        </div>
      </section>
      <section class="gallery">
        ${shots.length
          ? `<div class="shots ${app.platform === "android" ? "phone" : ""} n${Math.min(shots.length, 4)}">${shots.map((s, i) => `<button type="button" class="shot ${shots.length === 1 ? "one" : ""}" data-i="${i}"><img src="${esc(s)}" alt="" loading="lazy" onerror="this.parentNode.remove()"></button>`).join("")}</div>`
          : `<div class="noshots">${iconHtml(app)}<span>${esc(t("noShots"))}</span></div>`}
      </section>
      <section class="cols">
        <div><h2>${esc(t("about"))}</h2><p>${esc(L(app.description))}</p></div>
        <div>${feats.length ? `<h2>${esc(t("features"))}</h2><ul class="features">${feats.map(f => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}</div>
      </section>
      ${app.badge === "alpha" ? `<p class="note alpha-note">${esc(t("alphaNote"))}</p>` : ""}
      <p class="note">${esc(t(app.platform === "android" ? "noteAndroid" : "noteWin"))}</p>`;
    view.querySelectorAll(".shot").forEach(b => b.addEventListener("click", () => openLightbox(shotsOf(app), +b.dataset.i)));
    // Phone games are often landscape: switch to the wide layout when the first picture is wider than tall.
    const grid = view.querySelector(".shots.phone"), first = grid && grid.querySelector("img");
    if (first) {
      const check = () => { if (first.naturalWidth > first.naturalHeight) grid.classList.add("landscape"); };
      if (first.complete) check(); else first.addEventListener("load", check);
    }
    document.title = `${app.name} · polemarxos`;

    fetchLive(app).then(info => {
      if (info.none) { live[app.id] = {}; const dl = $("#dl"); if (dl) dl.innerHTML = downloadBlock(app); return; }
      if (!info.version) { if (live[app.id] === undefined) { live[app.id] = { releaseUrl: repoUrl(app) + "/releases/latest" }; const dl = $("#dl"); if (dl) dl.innerHTML = downloadBlock(app); } return; }
      live[app.id] = Object.assign({}, live[app.id], info);
      {
        const dl = $("#dl");
        if (dl && location.hash === "#/app/" + app.id) dl.innerHTML = downloadBlock(app);
      }
    });
  }

  /* ---------- Lightbox ---------- */
  const lb = $("#lightbox"), lbImg = lb.querySelector("img"), lbCount = lb.querySelector(".lb-count");
  let lbList = [], lbI = 0;
  function showLb() {
    lbImg.src = lbList[lbI];
    lbCount.textContent = `${lbI + 1} / ${lbList.length}`;
    lb.querySelectorAll(".lb-nav").forEach(b => b.hidden = lbList.length < 2);
  }
  function openLightbox(list, i) { lbList = list; lbI = i; showLb(); lb.hidden = false; }
  function closeLb() { lb.hidden = true; lbImg.removeAttribute("src"); }
  const step = d => { lbI = (lbI + d + lbList.length) % lbList.length; showLb(); };
  lb.querySelector(".lb-close").onclick = closeLb;
  lb.querySelector(".lb-prev").onclick = e => { e.stopPropagation(); step(-1); };
  lb.querySelector(".lb-next").onclick = e => { e.stopPropagation(); step(1); };
  lb.addEventListener("click", e => { if (e.target === lb) closeLb(); });
  document.addEventListener("keydown", e => {
    if (lb.hidden) { if (e.key === "/" && document.activeElement !== q) { e.preventDefault(); q.focus(); } return; }
    if (e.key === "Escape") closeLb(); else if (e.key === "ArrowLeft") step(-1); else if (e.key === "ArrowRight") step(1);
  });

  /* ---------- Routing ---------- */
  function route() {
    if (!cfg) return;
    const h = location.hash.replace(/^#\/?/, "");
    const [kind, id] = h.split("/");
    if (kind === "app") {
      const app = cfg.apps.find(a => a.id === id);
      if (app) { platform = app.platform; renderApp(app); window.scrollTo(0, 0); return; }
    }
    if (cfg.platforms.some(p => p.id === kind)) { platform = kind; store.set("platform", kind); }
    applyStatic();
    renderHome();
  }

  view.addEventListener("click", e => {
    const tileEl = e.target.closest(".tile");
    if (tileEl) { location.hash = "#/app/" + tileEl.dataset.id; return; }
    const seg = e.target.closest("[data-platform]");
    if (seg) { q.value = ""; category = "all"; location.hash = "#/" + seg.dataset.platform; route(); return; }
    const chip = e.target.closest("[data-cat]");
    if (chip) { category = chip.dataset.cat; renderHome(); }
  });
  q.addEventListener("input", () => {
    if (location.hash.startsWith("#/app/")) history.replaceState(null, "", "#/" + platform);
    renderHome();
  });
  $("#lang").addEventListener("click", () => {
    lang = lang === "el" ? "en" : "el"; store.set("lang", lang); applyStatic(); route();
  });
  window.addEventListener("hashchange", route);

  applyStatic();
  Promise.all([
    fetch("data/apps.json", { cache: "no-cache" }).then(r => r.json()),
    fetch("data/live.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : {}).catch(() => ({})),
    fetch("data/auto.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : []).catch(() => [])
  ]).then(([c, l, auto]) => {
    const known = new Set(c.apps.map(a => a.repo)), hidden = new Set(c.hidden || []);
    c.apps = c.apps.concat((auto || []).filter(a => !known.has(a.repo) && !hidden.has(a.repo)));
    cfg = c; live = l; route();
  })
    .catch(() => { view.innerHTML = `<p class="empty">Could not load data/apps.json</p>`; });
})();
