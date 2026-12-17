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
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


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


def main():
    with open(os.path.join(ROOT, "data", "apps.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    owner = cfg["owner"]
    out = {}
    for app in cfg["apps"]:
        repo = app["repo"]
        info = {}
        rel = api(f"/repos/{owner}/{repo}/releases/latest")
        if rel is None:  # only pre-releases, or none at all
            rels = api(f"/repos/{owner}/{repo}/releases?per_page=1") or []
            rel = rels[0] if rels else None
        if rel:
            info["version"] = rel.get("tag_name") or rel.get("name")
            info["date"] = rel.get("published_at")
            info["releaseUrl"] = rel.get("html_url")
            info["prerelease"] = bool(rel.get("prerelease"))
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
        out[app["id"]] = info
        print(repo, info.get("version"), info.get("file"), len(shots), "screenshots")

    path = os.path.join(ROOT, "data", "live.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    sys.exit(main())
