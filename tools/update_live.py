"""Builds data/live.json: latest release, download file and screenshots of every app in data/apps.json.

Runs in GitHub Actions (see .github/workflows/update.yml) with GITHUB_TOKEN, so the site never hits
GitHub's API rate limit in visitors' browsers.
"""
import json
import re
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get("GITHUB_TOKEN", "")
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp")
SHOT_DIRS = ("docs/screenshots", "store/screenshots", "screenshots", "hub/screens", "hub/shots")
MAX_SHOTS = 8


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "windows-apps-launcher")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    import time
    for attempt in range(4):  # GitHub sometimes answers 502/503 for a moment: try again
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code < 500 or attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
        time.sleep(3 * (attempt + 1))


def natural(path):
    """1.png, 2.png, 10.png instead of 1.png, 10.png, 2.png."""
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", path)]


def pick_asset(assets, platform, app_name):
    """The one file a visitor should get: Android the universal APK, Windows an installer, then a
    standalone exe, then a Windows zip."""
    compact = re.sub(r"[^a-z0-9]", "", app_name.lower())

    def score(a):
        n = a["name"].lower()
        if platform == "android":
            if not n.endswith(".apk"):
                return -1
            s = 50
        else:
            if n.endswith((".sha256", ".sig", ".txt", ".json", ".apk", ".aab", ".png", ".jpg")):
                return -1
            if re.search(r"(^|[-_. ])(linux|mac|macos|osx)([-_. ]|$)", n):
                return -1
            if n.endswith(".exe"):
                s = 50 + (30 if "setup" in n or "install" in n else 0) + (10 if "standalone" in n else 0)
            elif n.endswith(".msi"):
                s = 70
            elif n.endswith(".zip"):
                s = 30 + (10 if "win" in n else 0)
            else:
                return -1
        if re.search(r"arm64|armeabi|x86|v7a|v8a|test", n):
            s -= 20  # per-CPU or test builds: the universal one is the safe pick
        if compact and n.startswith(compact[:8]):
            s += 5  # e.g. MediaDownloader.apk over the old MusicDownloader.apk
        return s

    ranked = sorted((a for a in assets if score(a) > 0), key=score, reverse=True)
    return ranked[0] if ranked else None


ICON_PATHS = ("docs/icon.png", "docs/icon-256.png", "store/icon-512.png", "assets/icon.png", "assets/icon-256.png", "icon.png")
GAME_WORDS = ("game", "roguelike", "arcade", "puzzle", "rpg", "shooter", "racing", "deckbuilder", "co-op", "survivors")


def find_icon(owner, repo):
    for path in ICON_PATHS:
        if api(f"/repos/{owner}/{repo}/contents/{path}"):
            return f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{path}"
    tree = api(f"/repos/{owner}/{repo}/git/trees/HEAD?recursive=1") or {}
    for item in tree.get("tree", []):
        if re.fullmatch(r"Assets/[^/]+/Icon/icon\.png", item["path"]):
            return f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{item['path']}"
    return ""


def readme_intro(owner, repo):
    """First real paragraph of the README, as plain text."""
    data = api(f"/repos/{owner}/{repo}/readme")
    if not data or "content" not in data:
        return ""
    import base64
    text = base64.b64decode(data["content"]).decode("utf-8", "replace")
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if not b or b.startswith(("#", "<", "!", "[!", "|", "```", ">")):
            continue
        b = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", b)  # links and images
        b = re.sub(r"[*_`]", "", b)
        b = re.sub(r"\s+", " ", b).strip()
        if len(b) > 40:
            return b[:600]
    return ""


def clean_notes(body):
    """Release notes as written on GitHub, minus boilerplate lines."""
    keep = []
    for line in (body or "").replace("\r", "").split("\n"):
        low = line.lower()
        if re.search(r"claude|anthropic|full changelog|generated with|co-authored-by", low):
            continue
        keep.append(line.rstrip())
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()
    return text[:4000]


def b64file(owner, repo, path):
    import base64
    data = api(f"/repos/{owner}/{repo}/contents/{path}")
    if isinstance(data, dict) and data.get("content"):
        return base64.b64decode(data["content"]).decode("utf-8", "replace")
    return ""


def min_sdk(owner, repo):
    """Lowest Android API level the app installs on, from its Gradle or Unity project."""
    for path in ("app/build.gradle.kts", "app/build.gradle", "build.gradle.kts", "build.gradle"):
        m = re.search(r"minSdk(?:Version)?\s*(?:=\s*|\s+)(\d{2})\b", b64file(owner, repo, path))
        if m:
            return int(m.group(1))
    m = re.search(r"AndroidMinSdkVersion:\s*(\d{2})", b64file(owner, repo, "ProjectSettings/ProjectSettings.asset"))
    return int(m.group(1)) if m else None


def total_downloads(owner, repo, platform, app_name):
    """Every download of every file in every release (GitHub keeps one counter per file),
    the downloads of each release, and the history of the app's releases (newest first)."""
    total, page, per, history, first = 0, 1, [], [], None
    while True:
        rels = api(f"/repos/{owner}/{repo}/releases?per_page=100&page={page}") or []
        for r in rels:
            if r.get("draft"):
                continue
            n = sum(a.get("download_count", 0) for a in r.get("assets", []))
            total += n
            tag = r.get("tag_name") or r.get("name")
            per.append({"v": tag, "d": r.get("published_at"), "n": n})
            a = pick_asset(r.get("assets", []), platform, app_name)
            if a and r.get("published_at") and (first is None or r["published_at"] < first):
                first = r["published_at"]  # the app's first release (for "New apps")
            if a and len(history) < 60:  # only releases of the app itself (not tool bundles)
                history.append({"v": tag, "d": r.get("published_at"), "pre": bool(r.get("prerelease")),
                                "url": a["browser_download_url"], "file": a["name"], "size": a["size"],
                                "notes": clean_notes(r.get("body"))[:2500]})
        if len(rels) < 100:
            return total, per, history, first
        page += 1


def discover(owner, known, hidden):
    """Public repos of the owner that have a release with a Windows or Android download but aren't
    listed in apps.json yet. They show up on the site until a proper entry is written for them."""
    found = []
    page = 1
    while True:
        repos = api(f"/users/{owner}/repos?type=owner&per_page=100&page={page}") or []
        if not repos:
            break
        for r in repos:
            name = r["name"]
            # "unlisted" or "wip" topic on GitHub = not finished yet, keep it off the site
            if set(t.lower() for t in r.get("topics") or []) & {"unlisted", "wip"}:
                continue
            if r.get("private") or r.get("fork") or r.get("archived") or name in known or name in hidden:
                continue
            rel = api(f"/repos/{owner}/{name}/releases/latest")
            if rel is None:
                rels = api(f"/repos/{owner}/{name}/releases?per_page=1") or []
                rel = rels[0] if rels else None
            if not rel:
                continue
            names = [a["name"].lower() for a in rel.get("assets", [])]
            has_apk = any(n.endswith(".apk") for n in names)
            has_win = any(n.endswith((".exe", ".msi", ".zip")) for n in names)
            if not (has_apk or has_win):
                continue
            platform = "android" if has_apk and (name.lower().startswith("android") or not has_win) else "windows"
            desc = (r.get("description") or "").strip()
            intro = readme_intro(owner, name)
            words = " ".join([desc, intro, " ".join(r.get("topics") or [])]).lower()
            icon = find_icon(owner, name)
            pretty = re.sub(r"^Android[- ]", "", name).replace("-", " ").replace("_", " ")
            tagline = desc or (intro.split(". ")[0].rstrip(".") + "." if intro else pretty)
            found.append({
                "id": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                "repo": name,
                "name": pretty,
                "platform": platform,
                "category": "games" if any(w in words for w in GAME_WORDS) else "tools",
                "icon": icon,
                "tagline": {"el": tagline, "en": tagline},
                "description": {"el": intro or desc, "en": intro or desc},
                "features": {"el": [], "en": []},
                "screenshots": [],
                "auto": True,
            })
            print("new app found:", name, platform)
        page += 1
    return found


def main():
    with open(os.path.join(ROOT, "data", "apps.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    owner = cfg["owner"]
    known = {a["repo"] for a in cfg["apps"]}
    auto = discover(owner, known, set(cfg.get("hidden", [])))
    with open(os.path.join(ROOT, "data", "auto.json"), "w", encoding="utf-8") as f:
        json.dump(auto, f, ensure_ascii=False, indent=1)
        f.write("\n")
    out, history = {}, {}
    for app in cfg["apps"] + auto:
        if app.get("platform") == "web":  # web pages have no release of their own
            continue
        repo = app["repo"]
        info = {}
        meta = api(f"/repos/{owner}/{repo}")
        if meta is None:  # the repo was deleted (or made private): the site drops the app
            out[app["id"]] = {"gone": True}
            continue
        for k_api, k_out in (("stargazers_count", "stars"), ("forks_count", "forks"), ("open_issues_count", "issues")):
            if k_api in meta:
                info[k_out] = meta[k_api]
        if meta.get("archived"):  # archived on GitHub: shown on the site as "development on hold"
            info["archived"] = True
        if info.get("issues"):  # GitHub's count includes pull requests (e.g. Dependabot): keep real issues only
            items = api(f"/repos/{owner}/{repo}/issues?state=open&per_page=100") or []
            info["issues"] = sum(1 for i in items if "pull_request" not in i)
        if meta.get("created_at"):
            info["created"] = meta["created_at"]  # when the app first appeared (for "New apps")
        rel = api(f"/repos/{owner}/{repo}/releases/latest")
        if rel is None:  # only pre-releases, or none at all
            rels = api(f"/repos/{owner}/{repo}/releases?per_page=1") or []
            rel = rels[0] if rels else None
        if rel:
            info["version"] = rel.get("tag_name") or rel.get("name")
            info["date"] = rel.get("published_at")
            info["releaseUrl"] = rel.get("html_url")
            info["prerelease"] = bool(rel.get("prerelease"))
            notes = clean_notes(rel.get("body"))
            if notes:
                info["notes"] = notes
            info["downloadsLatest"] = sum(x.get("download_count", 0) for x in rel.get("assets", []))
            info["downloads"], per, hist_list, first = total_downloads(owner, repo, app.get("platform", "windows"), app["name"])
            info["versions"] = per[:40]
            if first:
                info["first"] = first
            history[app["id"]] = hist_list
            a = pick_asset(rel.get("assets", []), app.get("platform", "windows"), app["name"])
            if a:
                info["download"] = a["browser_download_url"]
                info["file"] = a["name"]
                info["size"] = a["size"]
        shots = []
        for d in SHOT_DIRS:  # the first folder that has pictures wins
            if shots:
                break
            items = api(f"/repos/{owner}/{repo}/contents/{d}")
            if isinstance(items, list):
                shots += [i["path"] for i in items if i["name"].lower().endswith(IMAGE_EXT)]
        info["screenshots"] = sorted(shots, key=natural)[:MAX_SHOTS]
        if not app.get("icon"):
            info["icon"] = find_icon(owner, repo)
        if app.get("platform") == "android":
            sdk = min_sdk(owner, repo)
            if sdk:
                info["minSdk"] = sdk
        out[app["id"]] = info
        print(repo, info.get("version"), info.get("file"), len(shots), "screenshots")

    # One snapshot of the totals per day, so the stats page can show the last 7 / 30 days.
    from datetime import datetime, timezone, timedelta
    hist_path = os.path.join(ROOT, "data", "stats-history.json")
    try:
        with open(hist_path, encoding="utf-8") as f:
            hist = json.load(f)
    except (FileNotFoundError, ValueError):
        hist = {}
    today = datetime.now(timezone.utc).date()
    hist[today.isoformat()] = {k: v["downloads"] for k, v in out.items() if "downloads" in v}
    oldest = (today - timedelta(days=120)).isoformat()
    hist = {d: v for d, v in sorted(hist.items()) if d >= oldest}
    with open(hist_path, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=1, sort_keys=True)
        f.write("\n")

    with open(os.path.join(ROOT, "data", "history.json"), "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")

    path = os.path.join(ROOT, "data", "live.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    sys.exit(main())
