# polemarxos · Apps for Windows and Android

A simple launcher page for all my public apps: pick an app, see what it does, its screenshots and download the
latest version.

**Site:** https://polemarxos.github.io/

## Pages and search engines

`tools/build_pages.py` writes a real HTML page for every app, in Greek (`/app/<id>/`) and English
(`/en/app/<id>/`), plus both home pages, `sitemap.xml` and `robots.txt`. Each page has its title, description,
features, screenshots and download link in the HTML, with Open Graph tags (link previews) and schema.org
data (SoftwareApplication), so search engines can read it without JavaScript. `app.js` only adds search,
filters, the screenshot viewer and a live check for newer releases. The hourly workflow rebuilds the pages,
so don't edit `index.html`, `app/` or `en/` by hand: change `data/apps.json` instead.

## How it works

- `data/apps.json`: the list of apps (name, repo, platform, category, description, features, screenshots), in
  Greek and English. Add an app here and it shows up on the site.
- `data/live.json`: latest version, download file and size for every app. The **Update app info** workflow
  rebuilds it from each repo's GitHub Releases every 6 hours, on every change to `apps.json`, and when run by
  hand from the Actions tab. If it's missing, the page asks GitHub's API directly.
- Screenshots are loaded straight from each app's repo, so new screenshots there appear here by themselves.
  If an app lists none, the workflow looks in `docs/screenshots`, `store/screenshots`, `screenshots` and
  `hub/screens`.
  With `screenshots_el` in its entry, an app shows those pictures on its Greek page instead.
- Icons live in `icons/`. Apps without an icon get a coloured tile with their initials.

Only public repos are listed.

## New apps are found automatically

Every hour the workflow also looks through all public `polemarxos` repos. A repo with a release that has a
Windows file (.exe, .msi, .zip) or an APK, and that isn't in `apps.json`, is added to `data/auto.json` and shows
up on the site with the repo's description, the start of its README, its icon (`docs/icon.png`,
`store/icon-512.png`, `assets/icon.png` …) and its screenshots. Writing a proper entry for it in `apps.json`
(Greek text, features, category) replaces the automatic one.

Repos that must never appear go in the `hidden` list at the top of `apps.json`.

## Adding an app

1. Add an entry to `data/apps.json` (copy an existing one; `platform` is `windows` or `android`).
   For a web page (the **Web pages** tab) use `platform` `web` and a `url` (e.g. `/adbait/`): its tile opens that page directly, with `?lang=en` from the English site, and it gets no app page or download stats.
2. Put its icon in `icons/` as a PNG (256×256 is enough).
3. Push. The workflow fills in the version and download link.

## Run locally

```
python -m http.server 8000
```
then open http://localhost:8000.
