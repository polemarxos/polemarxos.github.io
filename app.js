/* The pages are complete HTML built by tools/build_pages.py (good for search engines).
   This script only adds: search, Windows/Android switch, category filter, screenshot lightbox,
   a live check for the newest release on app pages, and redirects for old #/app/... links. */
(() => {
  "use strict";
  const $ = s => document.querySelector(s);
  const lang = document.body.dataset.lang || "el";
  const base = lang === "el" ? "/" : "/en/";
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } }
  };

  /* Old links (#/app/x, #/windows, #/android) from before the pages existed. */
  const old = location.hash.match(/^#\/(app\/([\w-]+)|windows|android)/);
  if (old) {
    if (old[2]) { location.replace(base + "app/" + old[2] + "/"); return; }
    store.set("platform", old[1]);
    history.replaceState(null, "", location.pathname);
  }

  /* ---------- Light / dark theme: follows the device until the button is pressed ---------- */
  const themeBtn = $("#theme");
  if (themeBtn) themeBtn.addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.classList.contains("dark") ||
      (!root.classList.contains("light") && !matchMedia("(prefers-color-scheme: light)").matches);
    const next = dark ? "light" : "dark";
    root.className = next;
    store.set("theme", next);
  });

  /* ---------- Home: search, platform switch, categories ---------- */
  const home = $("main.home");
  const q = $("#q");
  if (home) {
    let platform = (location.hash.match(/^#(windows|android|web)$/) || [])[1] || store.get("platform") || "windows";
    let category = "all";
    const tiles = [...home.querySelectorAll(".tile")];
    const apply = () => {
      const term = (q.value || "").trim().toLowerCase();
      const words = term.split(/\s+/).filter(Boolean);
      let shown = 0;
      tiles.forEach(t => {
        const ok = term
          ? words.every(w => t.dataset.words.includes(w))
          : t.dataset.platform === platform && (category === "all" || t.dataset.cat === category);
        t.hidden = !ok; if (ok) shown++;
      });
      home.querySelectorAll(".cat-block").forEach(b => { b.hidden = ![...b.querySelectorAll(".tile")].some(t => !t.hidden); });
      home.querySelectorAll("section.platform").forEach(s => {
        s.hidden = ![...s.querySelectorAll(".tile")].some(t => !t.hidden);
        s.classList.toggle("show-title", !!term);
      });
      home.querySelectorAll(".seg-btn").forEach(b => b.setAttribute("aria-pressed", String(!term && b.dataset.platform === platform)));
      const chips = home.querySelector(".chips");
      chips.hidden = !!term;
      chips.querySelectorAll(".chip").forEach(c => {
        c.hidden = !(c.dataset.cat === "all" || tiles.some(t => t.dataset.platform === platform && t.dataset.cat === c.dataset.cat));
        c.setAttribute("aria-pressed", String(c.dataset.cat === category));
      });
      $("#noresults").hidden = shown > 0;
      const fresh = $("#new"); if (fresh) fresh.hidden = !!term;
    };
    home.addEventListener("click", ev => {
      const seg = ev.target.closest(".seg-btn");
      if (seg) { platform = seg.dataset.platform; category = "all"; q.value = ""; store.set("platform", platform); history.replaceState(null, "", "#" + platform); apply(); return; }
      const chip = ev.target.closest(".chip");
      if (chip) { category = chip.dataset.cat; apply(); }
    });
    q.addEventListener("input", apply);
    const p = new URLSearchParams(location.search).get("q");
    if (p) q.value = p;
    home.classList.add("js");
    apply();
  } else if (q) {
    /* Search box on an app page: Enter goes to the home page with the search. */
    q.addEventListener("keydown", ev => { if (ev.key === "Enter" && q.value.trim()) location.href = base + "?q=" + encodeURIComponent(q.value.trim()); });
  }

  /* ---------- New apps row: arrows for mouse users ---------- */
  document.querySelectorAll(".new-row").forEach(row => {
    const mk = (cls, txt, dir) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "new-nav " + cls; b.textContent = txt; b.setAttribute("aria-label", cls);
      b.addEventListener("click", () => row.scrollBy({ left: dir * row.clientWidth * 0.8 }));
      row.parentNode.appendChild(b); return b;
    };
    const prev = mk("prev", "‹", -1), next = mk("next", "›", 1);
    const upd = () => { prev.hidden = row.scrollLeft < 4; next.hidden = row.scrollLeft + row.clientWidth >= row.scrollWidth - 4; };
    row.addEventListener("scroll", upd, { passive: true });
    addEventListener("resize", upd);
    upd();
  });
  /* Stats page: per-version downloads open under their row */
  document.querySelectorAll(".vers-btn").forEach(b => b.addEventListener("click", () => {
    const r = b.closest("tr").nextElementSibling, open = r.hidden;
    r.hidden = !open; b.setAttribute("aria-expanded", String(open));
  }));

  /* ---------- Lightbox ---------- */
  const lb = $("#lightbox"), lbImg = lb.querySelector("img"), lbCount = lb.querySelector(".lb-count");
  let list = [], idx = 0;
  const show = () => { lbImg.src = list[idx]; lbCount.textContent = `${idx + 1} / ${list.length}`; lb.querySelectorAll(".lb-nav").forEach(b => b.hidden = list.length < 2); };
  const close = () => { lb.hidden = true; lbImg.removeAttribute("src"); };
  const step = d => { idx = (idx + d + list.length) % list.length; show(); };
  document.querySelectorAll(".shot").forEach(b => b.addEventListener("click", () => {
    list = [...document.querySelectorAll(".shot")].map(s => s.dataset.full); idx = list.indexOf(b.dataset.full); show(); lb.hidden = false;
  }));
  document.querySelectorAll(".shot img").forEach(img => img.addEventListener("error", () => img.parentNode.remove()));
  lb.querySelector(".lb-close").onclick = close;
  lb.querySelector(".lb-prev").onclick = e => { e.stopPropagation(); step(-1); };
  lb.querySelector(".lb-next").onclick = e => { e.stopPropagation(); step(1); };
  lb.addEventListener("click", e => { if (e.target === lb) close(); });
  document.addEventListener("keydown", e => {
    if (lb.hidden) { if (e.key === "/" && q && document.activeElement !== q) { e.preventDefault(); q.focus(); } return; }
    if (e.key === "Escape") close(); else if (e.key === "ArrowLeft") step(-1); else if (e.key === "ArrowRight") step(1);
  });
  /* Phone games often have landscape screenshots: use the wide layout for them. */
  const phone = $(".shots.phone"), first = phone && phone.querySelector("img");
  if (first) {
    const check = () => { if (first.naturalWidth > first.naturalHeight) phone.classList.add("landscape"); };
    if (first.complete) check(); else first.addEventListener("load", check);
  }

  /* ---------- App page: check GitHub for a newer release than the page was built with ---------- */
  const page = $("main.app-page");
  if (!page) return;
  const T = lang === "el"
    ? { dl: "Λήψη", apk: "Λήψη APK", months: ["Ιαν", "Φεβ", "Μαρ", "Απρ", "Μαΐ", "Ιουν", "Ιουλ", "Αυγ", "Σεπ", "Οκτ", "Νοε", "Δεκ"] }
    : { dl: "Download", apk: "Download APK", months: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] };
  const repo = page.dataset.repo, android = page.dataset.platform === "android", name = page.dataset.name;
  if (!repo) return; /* a retired app: no release to look up */
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const size = b => b > 1e9 ? (b / 1e9).toFixed(1) + " GB" : b > 1e6 ? (b / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(b / 1e3)) + " KB";
  const date = s => { const d = new Date(s); return `${d.getUTCDate()} ${T.months[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const pick = assets => {
    const compact = name.toLowerCase().replace(/[^a-z0-9]/g, "");
    const score = a => {
      const n = a.name.toLowerCase(); let s;
      if (android) { if (!n.endsWith(".apk")) return -1; s = 50; }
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
  };
  const render = rel => {
    const a = pick(rel.assets || []);
    if (!a) return;
    const meta = [rel.tag_name, size(a.size), date(rel.published_at)].filter(Boolean).join(" · ");
    $("#dl").innerHTML = `<a class="btn primary" href="${esc(a.browser_download_url)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 20h14"/></svg>${esc(android ? T.apk : T.dl)}</a><span class="meta">${esc(meta)}<br>${esc(a.name)}</span>`;
  };
  const key = "rel:" + repo;
  (async () => {
    try { const c = JSON.parse(sessionStorage.getItem(key) || "null"); if (c && Date.now() - c.t < 600000) { render(c.rel); return; } } catch { /* no storage */ }
    try {
      let r = await fetch(`https://api.github.com/repos/polemarxos/${repo}/releases/latest`);
      let rel = r.ok ? await r.json() : null;
      if (!rel && r.status === 404) { r = await fetch(`https://api.github.com/repos/polemarxos/${repo}/releases?per_page=1`); rel = r.ok ? (await r.json())[0] : null; }
      if (!rel) return; /* rate-limited or no release: keep what the page already shows */
      const slim = { tag_name: rel.tag_name, published_at: rel.published_at, assets: (rel.assets || []).map(a => ({ name: a.name, size: a.size, browser_download_url: a.browser_download_url })) };
      try { sessionStorage.setItem(key, JSON.stringify({ t: Date.now(), rel: slim })); } catch { /* no storage */ }
      render(slim);
    } catch { /* offline */ }
  })();
})();
