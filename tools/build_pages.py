"""Builds the static, search-engine-friendly pages of the site from data/*.json.

  /                    home, Greek            /en/                 home, English
  /app/<id>/           app page, Greek        /en/app/<id>/        app page, English
  /sitemap.xml, /robots.txt

Every page carries its full text in the HTML (title, description, features, screenshots, download link)
plus Open Graph tags and schema.org structured data, so search engines and link previews can read it
without running JavaScript. app.js only adds search, filters, the lightbox and live version checks.
"""
import html
import json
import os
import re
import shutil
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://polemarxos.github.io"
LANGS = ("el", "en")

T = {
    "el": {
        "subtitle": "Εφαρμογές για Windows και Android",
        "home_title": "polemarxos · Δωρεάν εφαρμογές για Windows και Android",
        "home_desc": "Δωρεάν εφαρμογές για Windows και Android, χωρίς διαφημίσεις: {names} και άλλες. Δες τι κάνει η καθεμία, screenshots και κατέβασε την τελευταία έκδοση.",
        "hero_title": "Οι εφαρμογές μου",
        "hero_text": "Διάλεξε μια εφαρμογή για να δεις τι κάνει, screenshots και το αρχείο λήψης. Όλες είναι δωρεάν και ανοιχτού κώδικα.",
        "search": "Αναζήτηση…",
        "all": "Όλες",
        "back": "Όλες οι εφαρμογές",
        "download": "Λήψη",
        "download_apk": "Λήψη APK",
        "soon": "Σύντομα",
        "source": "Κώδικας στο GitHub",
        "about": "Τι κάνει",
        "features": "Χαρακτηριστικά",
        "no_shots": "Δεν υπάρχουν ακόμη screenshots για αυτή την εφαρμογή.",
        "moved_badge": "Τώρα στον {to}",
        "paused_badge": "Σε αναστολή",
        "paused_note": "Η ανάπτυξη {what} έχει ανασταλεί. Η τελευταία έκδοση παραμένει διαθέσιμη για λήψη, ωστόσο δεν προγραμματίζονται νέες ενημερώσεις προς το παρόν.",
        "paused_what": ("αυτής της εφαρμογής", "αυτού του παιχνιδιού"),
        "moved_btn": "Πήγαινε στον {to}",
        "no_results": "Δεν βρέθηκε εφαρμογή.",
        "free": "Δωρεάν",
        "for": "για",
        "note_win": "Οι εφαρμογές δεν έχουν ψηφιακή υπογραφή, οπότε τα Windows μπορεί να δείξουν «Τα Windows προστάτευσαν τον υπολογιστή σας». Πάτα «Περισσότερες πληροφορίες» → «Εκτέλεση οπωσδήποτε».",
        "note_android": "Για να εγκαταστήσεις το APK, άνοιξέ το από το κινητό και επίτρεψε την εγκατάσταση από αυτή την πηγή όταν σου το ζητήσει.",
        "portable_note": "Δεν έχει εγκατάσταση: βάλ' το σε δικό του φάκελο (π.χ. C:\\Programs\\{name}) και άνοιξέ το από εκεί, όχι από τις Λήψεις. Το πρόγραμμα φτιάχνει δίπλα του τα αρχεία και τους φακέλους που χρειάζεται.",
        "beta_note": "Έκδοση beta: το παιχνίδι δοκιμάζεται ακόμα, οπότε μπορεί να έχει bugs και να αλλάξουν πράγματα.",
        "beta_note_app": "Έκδοση beta: η εφαρμογή δοκιμάζεται ακόμα, οπότε μπορεί να έχει bugs και να αλλάξουν πράγματα.",
        "alpha_note": "Έκδοση alpha: το παιχνίδι είναι σε πρώιμη ανάπτυξη, οπότε μπορεί να έχει bugs και να λείπουν πράγματα.",
        "alpha_note_app": "Έκδοση alpha: η εφαρμογή είναι σε πρώιμη ανάπτυξη, οπότε μπορεί να έχει bugs και να λείπουν πράγματα.",
        "screenshot_of": "Screenshot του",
        "other_lang": "EN",
        "new_apps": "Νέες εφαρμογές",
        "support": "Υποστήριξε",
        "support_long": "Σου φάνηκε χρήσιμη; Υποστήριξέ με",
        "whats_new": "Τι νέο στην έκδοση",
        "all_versions": "Όλες οι εκδόσεις",
        "versions_title": "{name}: όλες οι εκδόσεις",
        "versions_desc": "Όλες οι εκδόσεις του {name} με ημερομηνία, τι άλλαξε σε καθεμία και αρχείο λήψης.",
        "back_app": "Πίσω στο {name}",
        "latest": "τελευταία",
        "pre": "δοκιμαστική",
        "report": "Αναφορά προβλήματος",
        "idea": "Πρόταση ιδέας",
        "report_note": "Ανοίγει στο GitHub (θέλει λογαριασμό GitHub).",
        "report_body": "**Έκδοση:** {v}\n**Σύστημα:** {os}\n\n**Τι έγινε:**\n\n\n**Τι περίμενα να γίνει:**\n\n\n**Πώς να το δεις κι εσύ (βήματα):**\n1. \n",
        "idea_title": "Ιδέα: ",
        "idea_body": "**Η ιδέα μου:**\n\n\n**Γιατί θα βοηθούσε:**\n",
        "os_win": "Windows 10 / 11",
        "os_android": "Android (μοντέλο κινητού:  )",
        "faq": "Συχνές ερωτήσεις",
        "q_free": "Είναι δωρεάν;",
        "a_free": "Ναι. Είναι δωρεάν, χωρίς διαφημίσεις, και ο κώδικάς της είναι ανοιχτός στο GitHub.",
        "q_install": "Πώς την εγκαθιστώ;",
        "a_install_setup": "Κατεβάζεις το {file}, το ανοίγεις και ακολουθείς τα βήματα του προγράμματος εγκατάστασης.",
        "a_install_zip": "Κατεβάζεις το {file}, το αποσυμπιέζεις σε έναν φάκελο και ανοίγεις το πρόγραμμα από εκεί. Δεν χρειάζεται εγκατάσταση. Βάλε τον φάκελο κάπου μόνιμα, π.χ. στο C:\\Programs, όχι στις Λήψεις: το πρόγραμμα φτιάχνει δίπλα του τα αρχεία και τους φακέλους που χρειάζεται.",
        "a_install_exe": "Κατεβάζεις το {file} και το ανοίγεις. Είναι ένα αρχείο, δεν χρειάζεται εγκατάσταση. Βάλ' το πρώτα σε δικό του φάκελο, π.χ. C:\\Programs\\{name}, όχι στις Λήψεις: το πρόγραμμα φτιάχνει δίπλα του τα αρχεία και τους φακέλους που χρειάζεται.",
        "a_install_apk": "Ανοίγεις αυτή τη σελίδα από το κινητό, πατάς «Λήψη APK» και ανοίγεις το αρχείο που κατέβηκε. Αν το κινητό ρωτήσει, επιτρέπεις την εγκατάσταση από αυτή την πηγή.",
        "q_smartscreen": "Γιατί τα Windows λένε «Τα Windows προστάτευσαν τον υπολογιστή σας»;",
        "a_smartscreen": "Γιατί το πρόγραμμα δεν έχει ψηφιακή υπογραφή, που κοστίζει. Πατάς «Περισσότερες πληροφορίες» και μετά «Εκτέλεση οπωσδήποτε». Ο κώδικας είναι δημόσιος στο GitHub για όποιον θέλει να τον ελέγξει.",
        "q_update": "Πώς παίρνω τις νέες εκδόσεις;",
        "a_update_self": "Η εφαρμογή ελέγχει μόνη της για νέα έκδοση και σου προτείνει να την εγκαταστήσεις. Σε αυτή τη σελίδα υπάρχει πάντα η τελευταία.",
        "a_update_manual": "Κατεβάζεις τη νέα έκδοση από αυτή τη σελίδα και την εγκαθιστάς πάνω από την παλιά.",
        "q_uninstall": "Πώς την απεγκαθιστώ;",
        "a_uninstall_setup": "Από τις Ρυθμίσεις των Windows → Εφαρμογές → Εγκατεστημένες εφαρμογές, βρίσκεις το {name} και πατάς «Κατάργηση εγκατάστασης».",
        "a_uninstall_portable": "Κλείνεις το πρόγραμμα και σβήνεις το αρχείο ή τον φάκελό του.",
        "a_uninstall_apk": "Κρατάς πατημένο το εικονίδιο και επιλέγεις «Απεγκατάσταση», όπως σε κάθε εφαρμογή.",
        "q_bug": "Βρήκα πρόβλημα ή έχω μια ιδέα. Πού το λέω;",
        "a_bug": "Πάτα «Αναφορά προβλήματος» ή «Πρόταση ιδέας» πιο πάνω σε αυτή τη σελίδα. Ανοίγει έτοιμη φόρμα στο GitHub.",
        "qr": "Σκάναρε με το κινητό για να κατεβάσεις το APK",
        "req": "Απαιτήσεις",
        "req_os": "Σύστημα",
        "req_size": "Μέγεθος λήψης",
        "req_install": "Εγκατάσταση",
        "req_other": "Χρειάζεται επίσης",
        "win_os": "Windows 10 ή 11 (64-bit)",
        "android_os": "Android {v} ή νεότερο",
        "android_any": "Android",
        "inst_setup": "Με πρόγραμμα εγκατάστασης",
        "inst_exe": "Δεν χρειάζεται, ένα αρχείο που το ανοίγεις. Βάλ' το σε δικό του φάκελο",
        "inst_zip": "Δεν χρειάζεται, αποσυμπιέζεις σε δικό του φάκελο και το ανοίγεις",
        "inst_apk": "Ανοίγεις το APK στο κινητό",
        "theme": "Αλλαγή θέματος",
        "rss_title": "polemarxos · νέες εφαρμογές και εκδόσεις",
        "rss_desc": "Νέες εφαρμογές και νέες εκδόσεις για Windows και Android.",
        "rss_new": "Νέα εφαρμογή",
        "months": ["Ιαν", "Φεβ", "Μαρ", "Απρ", "Μαΐ", "Ιουν", "Ιουλ", "Αυγ", "Σεπ", "Οκτ", "Νοε", "Δεκ"],
    },
    "en": {
        "subtitle": "Apps for Windows and Android",
        "home_title": "polemarxos · Free apps for Windows and Android",
        "home_desc": "Free Windows and Android apps with no ads: {names} and more. See what each one does, screenshots, and download the latest version.",
        "hero_title": "My apps",
        "hero_text": "Pick an app to see what it does, screenshots and the download. All of them are free and open source.",
        "search": "Search…",
        "all": "All",
        "back": "All apps",
        "download": "Download",
        "download_apk": "Download APK",
        "soon": "Coming soon",
        "source": "Source on GitHub",
        "about": "What it does",
        "features": "Features",
        "no_shots": "No screenshots for this app yet.",
        "moved_badge": "Now in {to}",
        "paused_badge": "On hold",
        "paused_note": "Development of {what} is currently on hold. The latest version remains available to download, but no further updates are planned at this time.",
        "paused_what": ("this app", "this game"),
        "moved_btn": "Go to {to}",
        "no_results": "No app found.",
        "free": "Free",
        "for": "for",
        "note_win": "The apps aren't code-signed, so Windows may say \"Windows protected your PC\". Click \"More info\" → \"Run anyway\".",
        "note_android": "To install the APK, open it on your phone and allow installs from that source when asked.",
        "portable_note": "No installer: put it in its own folder (e.g. C:\\Programs\\{name}) and run it from there, not from Downloads. The program creates the files and folders it needs next to itself.",
        "beta_note": "Beta version: the game is still being tested, so expect bugs and changes.",
        "beta_note_app": "Beta version: the app is still being tested, so expect bugs and changes.",
        "alpha_note": "Alpha version: the game is in early development, so expect bugs and missing content.",
        "alpha_note_app": "Alpha version: the app is in early development, so expect bugs and missing features.",
        "screenshot_of": "Screenshot of",
        "other_lang": "ΕΛ",
        "new_apps": "New apps",
        "support": "Support",
        "support_long": "Found it useful? Support me",
        "whats_new": "What's new in",
        "all_versions": "All versions",
        "versions_title": "{name}: all versions",
        "versions_desc": "Every version of {name} with its date, what changed and the download.",
        "back_app": "Back to {name}",
        "latest": "latest",
        "pre": "pre-release",
        "report": "Report a problem",
        "idea": "Suggest an idea",
        "report_note": "Opens on GitHub (needs a GitHub account).",
        "report_body": "**Version:** {v}\n**System:** {os}\n\n**What happened:**\n\n\n**What I expected:**\n\n\n**Steps to see it:**\n1. \n",
        "idea_title": "Idea: ",
        "idea_body": "**My idea:**\n\n\n**Why it would help:**\n",
        "os_win": "Windows 10 / 11",
        "os_android": "Android (phone model:  )",
        "faq": "Questions",
        "q_free": "Is it free?",
        "a_free": "Yes. It's free, with no ads, and its source code is open on GitHub.",
        "q_install": "How do I install it?",
        "a_install_setup": "Download {file}, open it and follow the setup steps.",
        "a_install_zip": "Download {file}, unzip it to a folder and run the program from there. No installation needed. Keep the folder somewhere permanent, e.g. C:\\Programs, not in Downloads: the program creates the files and folders it needs next to itself.",
        "a_install_exe": "Download {file} and run it. It's a single file, no installation needed. Put it in its own folder first, e.g. C:\\Programs\\{name}, not in Downloads: the program creates the files and folders it needs next to itself.",
        "a_install_apk": "Open this page on your phone, tap \"Download APK\" and open the downloaded file. If the phone asks, allow installs from that source.",
        "q_smartscreen": "Why does Windows say \"Windows protected your PC\"?",
        "a_smartscreen": "Because the program isn't code-signed, which costs money. Click \"More info\" and then \"Run anyway\". The source code is public on GitHub for anyone who wants to check it.",
        "q_update": "How do I get new versions?",
        "a_update_self": "The app checks for new versions by itself and offers to install them. This page always has the latest one.",
        "a_update_manual": "Download the new version from this page and install it over the old one.",
        "q_uninstall": "How do I uninstall it?",
        "a_uninstall_setup": "In Windows Settings → Apps → Installed apps, find {name} and click Uninstall.",
        "a_uninstall_portable": "Close the program and delete its file or folder.",
        "a_uninstall_apk": "Long-press its icon and choose Uninstall, like any app.",
        "q_bug": "I found a problem or have an idea. Where do I tell you?",
        "a_bug": "Use \"Report a problem\" or \"Suggest an idea\" above on this page. It opens a ready form on GitHub.",
        "qr": "Scan with your phone to download the APK",
        "req": "Requirements",
        "req_os": "System",
        "req_size": "Download size",
        "req_install": "Install",
        "req_other": "Also needs",
        "win_os": "Windows 10 or 11 (64-bit)",
        "android_os": "Android {v} or newer",
        "android_any": "Android",
        "inst_setup": "Setup program",
        "inst_exe": "Not needed, a single file you run. Put it in its own folder",
        "inst_zip": "Not needed, unzip it to its own folder and run it",
        "inst_apk": "Open the APK on your phone",
        "theme": "Switch theme",
        "rss_title": "polemarxos · new apps and releases",
        "rss_desc": "New apps and new releases for Windows and Android.",
        "rss_new": "New app",
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    },
}

SCHEMA_CATEGORY = {"games": "GameApplication", "media": "MultimediaApplication", "system": "SecurityApplication",
                   "ai": "UtilitiesApplication", "tools": "UtilitiesApplication"}

WIN_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5 10.5 4.4v7.1H3zm8.5-1.2L21 3v8.5h-9.5zM3 12.5h7.5v7.1L3 18.5zm8.5 0H21V21l-9.5-1.3z"/></svg>'
GLOBE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20m6.9 6h-2.9a15.7 15.7 0 0 0-1.4-3.6A8 8 0 0 1 18.9 8M12 4c.8 1.2 1.5 2.5 1.9 4h-3.8c.4-1.5 1.1-2.8 1.9-4M4.3 14a8.2 8.2 0 0 1 0-4h3.4a16.5 16.5 0 0 0 0 4zm.8 2h2.9c.3 1.3.8 2.5 1.4 3.6A8 8 0 0 1 5.1 16M8 8H5.1a8 8 0 0 1 4.3-3.6C8.8 5.5 8.3 6.7 8 8m4 12c-.8-1.2-1.5-2.5-1.9-4h3.8c-.4 1.5-1.1 2.8-1.9 4m2.3-6H9.7a14.7 14.7 0 0 1 0-4h4.6a14.7 14.7 0 0 1 0 4m.3 5.6c.6-1.1 1.1-2.3 1.4-3.6h2.9a8 8 0 0 1-4.3 3.6m1.7-5.6a16.5 16.5 0 0 0 0-4h3.4a8.2 8.2 0 0 1 0 4z"/></svg>'


def plat_svg(pid):
    return WIN_SVG if pid == "windows" else GLOBE_SVG if pid == "web" else DROID_SVG


DROID_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 10h12v7a1 1 0 0 1-1 1h-1v3h-2v-3h-4v3H8v-3H7a1 1 0 0 1-1-1zm-3 0h2v6H3zm16 0h2v6h-2zM7.2 9a4.9 4.9 0 0 1 2.3-3.7L8.4 3.6l.6-.4 1.2 1.8a5.7 5.7 0 0 1 3.6 0l1.2-1.8.6.4-1.1 1.7A4.9 4.9 0 0 1 16.8 9zm2.6-2a.7.7 0 1 0 0 1.4.7.7 0 0 0 0-1.4m4.4 0a.7.7 0 1 0 0 1.4.7.7 0 0 0 0-1.4"/></svg>'
DL_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 20h14"/></svg>'
THEME_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18z"/></svg>'
RSS_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="18" r="2"/><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/></svg>'
BUG_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 9h8v7a4 4 0 0 1-8 0zM9 9V7a3 3 0 0 1 6 0v2M4 13h4m8 0h4M5 8l3 2m11-2-3 2M5 19l3-2m11 2-3-2"/></svg>'
IDEA_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6m-5 3h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/></svg>'
SPONSOR_URL = "https://github.com/sponsors/polemarxos"
HEART_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.1C1.4 8 3.6 4.5 7 4.5c2 0 3.4 1.1 5 3 1.6-1.9 3-3 5-3 3.4 0 5.6 3.5 4.3 6.9-1.8 4.5-9.3 9.1-9.3 9.1z"/></svg>'
GH_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" style="fill:currentColor;stroke:none"><path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.4-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.5 2.4 1.1 3 .8.1-.6.3-1.1.6-1.3-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.7-.1-.3-.4-1.3.1-2.7 0 0 .8-.3 2.7 1a9.5 9.5 0 0 1 5 0c1.9-1.3 2.7-1 2.7-1 .5 1.4.2 2.4.1 2.7.6.7 1 1.6 1 2.7 0 3.9-2.3 4.7-4.6 5 .4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2"/></svg>'

e = lambda s: html.escape(str(s or ""), quote=True)


def load():
    with open(os.path.join(ROOT, "data", "apps.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    live, auto = {}, []
    try:
        with open(os.path.join(ROOT, "data", "live.json"), encoding="utf-8") as f:
            live = json.load(f)
    except FileNotFoundError:
        pass
    try:
        with open(os.path.join(ROOT, "data", "auto.json"), encoding="utf-8") as f:
            auto = json.load(f)
    except FileNotFoundError:
        pass
    known, hidden = {a["repo"] for a in cfg["apps"]}, set(cfg.get("hidden", []))
    cfg["apps"] += [a for a in auto if a["repo"] not in known and a["repo"] not in hidden]
    return cfg, live


def L(o, lang):
    return (o or {}).get(lang) or (o or {}).get("el") or (o or {}).get("en") or ""


def home_url(lang):
    return "/" if lang == "el" else "/en/"


def page_url(app, lang):
    """Where a tile leads: a web page entry opens the page itself, every other app its app page."""
    if app.get("url"):
        return app["url"] + ("" if lang == "el" else "?lang=en")
    return app_url(app, lang)


def app_url(app, lang):
    return f"/app/{app['id']}/" if lang == "el" else f"/en/app/{app['id']}/"


def raw(owner, repo, path):
    from urllib.parse import quote
    return path if path.startswith("http") else f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{quote(path)}"


def icon_src(app, live):
    src = app.get("icon") or (live.get(app["id"]) or {}).get("icon") or ""
    if src and not src.startswith("http"):
        src = "/" + src.lstrip("/")
    return src


def icon_html(app, live, cls="icon"):
    src = icon_src(app, live)
    if src:
        return f'<img class="{cls}" src="{e(src)}" alt="" width="96" height="96" loading="lazy">'
    h = sum(ord(c) * (i + 1) for i, c in enumerate(app["name"])) % 360
    letters = "".join(w[0] for w in app["name"].split()[:2]).upper()
    return (f'<div class="{cls} mono" style="background:linear-gradient(135deg,hsl({h} 65% 48%),'
            f'hsl({(h + 50) % 360} 60% 32%))">{e(letters)}</div>')


def shots_of(app, live, lang):
    if lang == "el" and app.get("screenshots_el"):
        return app["screenshots_el"]
    found = (live.get(app["id"]) or {}).get("screenshots") or []
    return found or app.get("screenshots") or []


def fmt_size(b):
    return f"{b / 1e9:.1f} GB" if b > 1e9 else f"{b / 1e6:.1f} MB" if b > 1e6 else f"{max(1, round(b / 1e3))} KB"


def fmt_date(s, lang):
    if not s:
        return ""
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return f"{d.day} {T[lang]['months'][d.month - 1]} {d.year}"


def head(lang, title, desc, path_el, path_en, image="", extra=""):
    canonical = SITE + (path_el if lang == "el" else path_en)
    img = image if image.startswith("http") else (SITE + image if image else SITE + "/icons/og.png")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="el" href="{SITE}{path_el}">
<link rel="alternate" hreflang="en" href="{SITE}{path_en}">
<link rel="alternate" hreflang="x-default" href="{SITE}{path_el}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="polemarxos">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{e(img)}">
<meta property="og:locale" content="{'el_GR' if lang == 'el' else 'en_US'}">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#0b0f15" media="(prefers-color-scheme: dark)">
<meta name="theme-color" content="#f4f6fa" media="(prefers-color-scheme: light)">
<meta name="google-site-verification" content="glbnHVYrClGuuJJnKZdQuSlWOegWVsXhx7QUwN4JB5E">
<meta name="color-scheme" content="dark light">
<script>try{{var t=localStorage.getItem("theme");if(t)document.documentElement.className=t}}catch(e){{}}</script>
<link rel="alternate" type="application/rss+xml" title="{e(T[lang]['rss_title'])}" href="{'/feed.xml' if lang == 'el' else '/en/feed.xml'}">
<link rel="icon" href="/icons/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
{extra}</head>"""


def header(lang, other_url):
    t = T[lang]
    return f"""<body data-lang="{lang}">
<header class="top">
  <a class="brand" href="{home_url(lang)}">
    <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
    <span class="brand-text"><b>polemarxos</b><small>{e(t['subtitle'])}</small></span>
  </a>
  <div class="top-actions">
    <label class="search">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input id="q" type="search" autocomplete="off" placeholder="{e(t['search'])}" aria-label="{e(t['search'])}">
    </label>
    <a class="sponsor" href="{SPONSOR_URL}" rel="noopener">{HEART_SVG}<span>{e(t['support'])}</span></a>
    <button id="theme" class="lang theme-btn" type="button" title="{e(t['theme'])}" aria-label="{e(t['theme'])}">{THEME_SVG}</button>
    <a id="lang" class="lang" href="{other_url}" hreflang="{'en' if lang == 'el' else 'el'}">{t['other_lang']}</a>
  </div>
</header>
"""


FOOT = """
<div id="lightbox" class="lightbox" hidden>
  <button class="lb-close" type="button" aria-label="Close">×</button>
  <button class="lb-nav lb-prev" type="button" aria-label="Previous">‹</button>
  <img alt="">
  <button class="lb-nav lb-next" type="button" aria-label="Next">›</button>
  <div class="lb-count"></div>
</div>
<script src="/app.js"></script>
</body>
</html>
"""


def moved_to(app, apps):
    """An app that became part of another one ("moved": {"to": id, "el": text, "en": text, "name": {el, en}})."""
    m = app.get("moved")
    if not m:
        return None
    return next((a for a in apps if a["id"] == m["to"]), None)


def moved_label(app, lang, key):
    m = app["moved"]
    return T[lang][key].format(to=L(m.get("name"), lang) or m["to"])


def paused(app, live):
    """Archived on GitHub (and not merged into another app): development on hold."""
    return bool((live.get(app["id"]) or {}).get("archived")) and not app.get("moved")


def paused_badge(lang):
    return f' <span class="badge paused">{e(T[lang]["paused_badge"])}</span>'


def tile(app, live, lang):
    v = (live.get(app["id"]) or {}).get("version")
    badge = f' <span class="badge">{e(app["badge"])}</span>' if app.get("badge") else ""
    if app.get("moved"):
        badge = f' <span class="badge">{e(moved_label(app, lang, "moved_badge"))}</span>'
        v = None
    elif paused(app, live):
        badge = paused_badge(lang)
    words = " ".join([app["name"], app["repo"], L(app["tagline"], "el"), L(app["tagline"], "en"),
                      L(app["description"], lang), " ".join((app.get("features") or {}).get(lang) or [])]).lower()
    return (f'<a class="tile" href="{page_url(app, lang)}" data-id="{e(app["id"])}" data-platform="{app["platform"]}" '
            f'data-cat="{app["category"]}" data-words="{e(words)}">'
            f'{icon_html(app, live)}<div><h3>{e(app["name"])}{badge}</h3><p>{e(L(app["tagline"], lang))}</p>'
            + (f'<span class="ver">{e(v)}</span>' if v else "") + "</div></a>")


NEW_COUNT = 10


def added_date(app, live):
    """When an app first appeared: "added" in apps.json if set, else its first release, else when its repo was created."""
    info = live.get(app["id"]) or {}
    return app.get("added") or info.get("first") or info.get("created") or ""


def new_apps_block(cfg, live, lang):
    t = T[lang]
    rss = "/feed.xml" if lang == "el" else "/en/feed.xml"
    blocks = []
    for p in cfg["platforms"]:
        have_release = [a for a in cfg["apps"] if a["platform"] == p["id"] and not a.get("moved")
                        and (live.get(a["id"]) or {}).get("version") and added_date(a, live)]
        newest = sorted(have_release, key=lambda a: added_date(a, live), reverse=True)[:NEW_COUNT]
        if newest:
            blocks.append(new_row(cfg, live, lang, p, newest, rss if not blocks else ""))
    return f'<section class="new-apps" id="new">{"".join(blocks)}</section>' if blocks else ""


def new_row(cfg, live, lang, plat, newest, rss):
    t = T[lang]
    cards = []
    for a in newest:
        badge = paused_badge(lang) if paused(a, live) else f' <span class="badge">{e(a["badge"])}</span>' if a.get("badge") else ""
        cards.append(
            f'<a class="new-card" href="{page_url(a, lang)}">{icon_html(a, live)}'
            f'<div><span class="new-date">{e(fmt_date(added_date(a, live), lang))}</span>'
            f'<h3>{e(a["name"])}{badge}</h3><p>{e(L(a["tagline"], lang))}</p></div></a>')
    icon = plat_svg(plat["id"])
    link = f'<a class="rss" href="{rss}" title="RSS">{RSS_SVG}RSS</a>' if rss else ""
    return (f'<div class="new-block" data-platform="{plat["id"]}"><h2 class="section-title new-title">{icon}'
            f'{e(t["new_apps"])} · {e(L(plat, lang))}{link}</h2>'
            f'<div class="new-row">{"".join(cards)}</div></div>')


def build_home(cfg, live, lang):
    t = T[lang]
    apps = cfg["apps"]
    names = ", ".join(a["name"] for a in apps[:8])
    desc = t["home_desc"].format(names=names)
    item_list = {
        "@context": "https://schema.org", "@type": "ItemList", "name": t["home_title"],
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + page_url(a, lang), "name": a["name"]}
                            for i, a in enumerate(apps)],
    }
    extra = f'<script type="application/ld+json">{json.dumps(item_list, ensure_ascii=False)}</script>\n'
    out = [head(lang, t["home_title"], desc, "/", "/en/", extra=extra), header(lang, home_url("en" if lang == "el" else "el"))]
    out.append(f'<main id="view" class="home">\n<section class="hero"><h1>{e(t["hero_title"])}</h1><p>{e(t["hero_text"])}</p></section>')
    seg = "".join(
        f'<button type="button" class="seg-btn" data-platform="{p["id"]}" aria-pressed="{str(p["id"] == "windows").lower()}">'
        f'{plat_svg(p["id"])}<span>{e(L(p, lang))}</span>'
        f'<small>{sum(1 for a in apps if a["platform"] == p["id"])}</small></button>' for p in cfg["platforms"])
    out.append(new_apps_block(cfg, live, lang))
    out.append(f'<div class="seg" role="group">{seg}</div>')
    chips = [f'<button class="chip" type="button" data-cat="all" aria-pressed="true">{e(t["all"])}</button>']
    chips += [f'<button class="chip" type="button" data-cat="{c["id"]}" aria-pressed="false">{e(L(c, lang))}</button>'
              for c in cfg["categories"]]
    out.append(f'<div class="chips">{"".join(chips)}</div>')
    for p in cfg["platforms"]:
        out.append(f'<section class="platform" data-platform="{p["id"]}"><h2 class="platform-title">{e(L(p, lang))}</h2>')
        for c in cfg["categories"]:
            lst = [a for a in apps if a["platform"] == p["id"] and a["category"] == c["id"]]
            if lst:
                out.append(f'<div class="cat-block" data-cat="{c["id"]}"><h3 class="section-title">{e(L(c, lang))}</h3>'
                           f'<div class="grid">{"".join(tile(a, live, lang) for a in lst)}</div></div>')
        out.append("</section>")
    out.append(f'<p class="empty" id="noresults" hidden>{e(t["no_results"])}</p>\n</main>')
    out.append(FOOT)
    return "\n".join(out)


def download_block(app, live, lang):
    t = T[lang]
    info = live.get(app["id"]) or {}
    label = t["download_apk"] if app["platform"] == "android" else t["download"]
    repo_url = f"https://github.com/{CFG_OWNER}/{app['repo']}"
    if info.get("download"):
        meta = " · ".join(x for x in [info.get("version"), fmt_size(info["size"]) if info.get("size") else "",
                                     fmt_date(info.get("date"), lang)] if x)
        return (f'<a class="btn primary" href="{e(info["download"])}">{DL_SVG}{e(label)}</a>'
                f'<span class="meta">{e(meta)}<br>{e(info.get("file", ""))}</span>')
    if info.get("version") or info.get("releaseUrl"):
        return f'<a class="btn primary" href="{repo_url}/releases/latest" rel="noopener">{DL_SVG}{e(label)}</a>'
    return f'<span class="btn disabled">{e(t["soon"])}</span>'


ANDROID_VERSION = {21: "5", 22: "5.1", 23: "6", 24: "7", 25: "7.1", 26: "8", 27: "8.1", 28: "9", 29: "10",
                   30: "11", 31: "12", 32: "12L", 33: "13", 34: "14", 35: "15", 36: "16"}


def inline_md(s):
    s = e(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def notes_html(md):
    """The small part of Markdown that release notes use: headings, lists, bold, code, links."""
    md = re.sub(r"<img\b[^>]*>|!\[[^\]]*\]\([^)]*\)", "", md)  # the page shows the pictures itself
    out, items, para = [], [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()
        if para:
            out.append("<p>" + " ".join(para) + "</p>")
            para.clear()
    for line in md.split("\n"):
        st = line.strip()
        if not st or st.startswith(("```", "<!--")) or re.fullmatch(r"[-*_=]{3,}", st):
            flush()
            continue
        m = re.match(r"#{1,6}\s+(.*)", st)
        if m:
            flush()
            out.append(f"<h3>{inline_md(m.group(1))}</h3>")
            continue
        m = re.match(r"(?:[-*+]|\d+[.)])\s+(.*)", st)
        if m:
            if para:
                flush()
            items.append(inline_md(m.group(1)))
        elif items and line.startswith(("  ", "\t")):
            items[-1] += " " + inline_md(st)
        else:
            if items:
                flush()
            para.append(inline_md(st))
    flush()
    return "".join(out)


def requirements_block(app, live, lang):
    t = T[lang]
    info = live.get(app["id"]) or {}
    rows = []
    if app["platform"] == "windows":
        rows.append((t["req_os"], t["win_os"]))
    else:
        v = ANDROID_VERSION.get(info.get("minSdk"))
        rows.append((t["req_os"], t["android_os"].format(v=v) if v else t["android_any"]))
    if info.get("size"):
        rows.append((t["req_size"], fmt_size(info["size"])))
    f = (info.get("file") or "").lower()
    if f:
        if f.endswith(".apk"):
            inst = t["inst_apk"]
        elif f.endswith(".msi") or "setup" in f or "install" in f:
            inst = t["inst_setup"]
        elif f.endswith(".zip"):
            inst = t["inst_zip"]
        else:
            inst = t["inst_exe"]
        rows.append((t["req_install"], inst))
    other = (app.get("requires") or {}).get(lang) or []
    if other:
        rows.append((t["req_other"], "<br>".join(e(o) for o in other)))
    body = "".join(f"<dt>{e(k)}</dt><dd>{v if k == t['req_other'] else e(v)}</dd>" for k, v in rows)
    return f'<section class="req"><h2>{e(t["req"])}</h2><dl>{body}</dl></section>'


def notes_block(app, live, lang):
    info = live.get(app["id"]) or {}
    if not info.get("notes"):
        return ""
    md = re.sub(r"^\s*#{1,6}\s*(what'?s new|τι νέο)[^\n]*\n+", "", info["notes"], flags=re.I)  # the page has its own heading
    md = re.sub(r"\s*(from|@)?\s*\b[0-9a-f]{40}\b", "", md)  # commit hashes mean nothing to visitors
    html_notes = notes_html(md)
    if not html_notes:
        return ""
    tail = " · ".join(x for x in [info.get("version", ""), fmt_date(info.get("date"), lang)] if x)
    return (f'<section class="notes"><h2>{e(T[lang]["whats_new"])}{f" <span>{e(tail)}</span>" if tail else ""}</h2>'
            f'<div class="notes-body">{html_notes}</div></section>')


def qr_block(app, live, lang):
    info = live.get(app["id"]) or {}
    if app["platform"] != "android" or not info.get("download"):
        return ""
    url = info["download"]
    if not info.get("prerelease") and info.get("file"):
        url = f"https://github.com/{CFG_OWNER}/{app['repo']}/releases/latest/download/{info['file']}"
    try:
        import io
        import segno
    except ImportError:
        return ""
    buf = io.BytesIO()
    segno.make(url, error="m").save(buf, kind="svg", scale=4, border=2, dark="#000", light="#fff", xmldecl=False,
                                     svgns=True, title=None, omitsize=True)
    svg = buf.getvalue().decode()
    return f'<div class="qr" title="{e(url)}">{svg}<span>{e(T[lang]["qr"])}</span></div>'


def versions_url(app, lang):
    return app_url(app, lang) + "versions/"


def issue_links(app, live, lang):
    from urllib.parse import urlencode
    t = T[lang]
    info = live.get(app["id"]) or {}
    base = f"https://github.com/{CFG_OWNER}/{app['repo']}/issues/new?"
    osname = t["os_win"] if app["platform"] == "windows" else t["os_android"]
    bug = base + urlencode({"title": f"{app['name']} {info.get('version', '')}: ".replace("  ", " "),
                            "body": t["report_body"].format(v=info.get("version", "?"), os=osname)})
    idea = base + urlencode({"title": t["idea_title"], "body": t["idea_body"]})
    return (f'<div class="report"><a class="btn ghost" href="{e(bug)}" rel="noopener">{BUG_SVG}{e(t["report"])}</a>'
            f'<a class="btn ghost" href="{e(idea)}" rel="noopener">{IDEA_SVG}{e(t["idea"])}</a>'
            f'<small>{e(t["report_note"])}</small></div>')


def faq_items(app, live, lang):
    t = T[lang]
    info = live.get(app["id"]) or {}
    f = (info.get("file") or "").lower()
    file = info.get("file") or ""
    win = app["platform"] == "windows"
    setup = f.endswith(".msi") or "setup" in f or "install" in f
    items = [(t["q_free"], t["a_free"])]
    if file:
        if not win:
            inst = t["a_install_apk"]
        elif setup:
            inst = t["a_install_setup"]
        elif f.endswith(".zip"):
            inst = t["a_install_zip"]
        else:
            inst = t["a_install_exe"]
        items.append((t["q_install"], inst.format(file=file, name=app["name"])))
    if win:
        items.append((t["q_smartscreen"], t["a_smartscreen"]))
    for qa in app.get("faq") or []:
        items.append((L(qa["q"], lang), L(qa["a"], lang)))
    items.append((t["q_update"], t["a_update_self"] if app.get("self_update") else t["a_update_manual"]))
    if not win:
        items.append((t["q_uninstall"], t["a_uninstall_apk"]))
    elif file:
        items.append((t["q_uninstall"], (t["a_uninstall_setup"] if setup else t["a_uninstall_portable"]).format(name=app["name"])))
    items.append((t["q_bug"], t["a_bug"]))
    return items


def faq_block(items, lang):
    body = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)
    return f'<section class="faq"><h2>{e(T[lang]["faq"])}</h2>{body}</section>'


def build_versions(cfg, live, history, app, lang):
    t = T[lang]
    rels = history.get(app["id"]) or []
    title = t["versions_title"].format(name=app["name"])
    desc = t["versions_desc"].format(name=app["name"])
    out = [head(lang, title, desc, versions_url(app, "el"), versions_url(app, "en"), icon_src(app, live)),
           header(lang, versions_url(app, "en" if lang == "el" else "el"))]
    out.append(f'''<main id="view" class="versions-page">
<a class="back" href="{app_url(app, lang)}">← {e(t["back_app"].format(name=app["name"]))}</a>
<section class="app-head">{icon_html(app, live)}<div class="titles"><h1>{e(app["name"])}</h1><p class="tag">{e(t["all_versions"])} · {len(rels)}</p></div></section>''')
    for i, r in enumerate(rels):
        tags = (f' <span class="vtag">{e(t["latest"])}</span>' if i == 0 else "") + \
               (f' <span class="vtag pre">{e(t["pre"])}</span>' if r.get("pre") else "")
        md = re.sub(r"^\s*#{1,6}\s*(what'?s new|τι νέο)[^\n]*\n+", "", r.get("notes") or "", flags=re.I)
        md = re.sub(r"\s*(from|@)?\s*\b[0-9a-f]{40}\b", "", md)
        notes = notes_html(md)
        meta = " · ".join(x for x in [fmt_date(r.get("d"), lang), fmt_size(r["size"]) if r.get("size") else ""] if x)
        out.append(f'<article class="ver-item" id="{e(r["v"])}"><header><h2>{e(r["v"])}{tags}</h2><span class="meta">{e(meta)}</span>'
                   f'<a class="btn ghost" href="{e(r["url"])}">{DL_SVG}{e(r["file"])}</a></header>'
                   + (f'<div class="notes-body">{notes}</div>' if notes else "") + "</article>")
    out.append("</main>")
    out.append(FOOT)
    return "\n".join(out)


def build_app(cfg, live, app, lang):
    t = T[lang]
    info = live.get(app["id"]) or {}
    plat = next(p for p in cfg["platforms"] if p["id"] == app["platform"])
    cat = next((c for c in cfg["categories"] if c["id"] == app["category"]), None)
    tagline, desc = L(app["tagline"], lang), L(app["description"], lang)
    feats = (app.get("features") or {}).get(lang) or (app.get("features") or {}).get("el") or []
    title = f"{app['name']}: {tagline.rstrip('.')} | {t['free']} {t['for']} {L(plat, lang)}"
    if lang == "en" and (app.get("seo") or {}).get("en"):
        title = f"{app['name']}: {app['seo']['en']}"
    meta_desc = (desc if len(desc) <= 300 else desc[:297].rsplit(" ", 1)[0] + "…")
    shots = [raw(CFG_OWNER, app["repo"], s) for s in shots_of(app, live, lang)]
    icon = icon_src(app, live)
    repo_url = f"https://github.com/{CFG_OWNER}/{app['repo']}"
    schema = {
        "@context": "https://schema.org",
        "@type": "VideoGame" if app["category"] == "games" else "SoftwareApplication",
        "name": app["name"],
        "description": desc,
        "url": SITE + app_url(app, lang),
        "applicationCategory": SCHEMA_CATEGORY.get(app["category"], "UtilitiesApplication"),
        "operatingSystem": "Windows 10, Windows 11" if app["platform"] == "windows" else "Android",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "author": {"@type": "Person", "name": "polemarxos", "url": "https://github.com/" + CFG_OWNER},
        "inLanguage": ["el", "en"],
        "isAccessibleForFree": True,
        "codeRepository": repo_url,
    }
    if app["category"] == "games":
        schema["gamePlatform"] = "PC" if app["platform"] == "windows" else "Android"
    if icon:
        schema["image"] = icon if icon.startswith("http") else SITE + icon
    if shots:
        schema["screenshot"] = shots[:8]
    if info.get("version"):
        schema["softwareVersion"] = info["version"]
    if info.get("download"):
        schema["downloadUrl"] = info["download"]
    if info.get("size"):
        schema["fileSize"] = fmt_size(info["size"])
    if info.get("date"):
        schema["dateModified"] = info["date"]
    if feats:
        schema["featureList"] = feats
    extra = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>\n'
    out = [head(lang, title, meta_desc, f"/app/{app['id']}/", f"/en/app/{app['id']}/", icon, extra),
           header(lang, app_url(app, "en" if lang == "el" else "el"))]
    badge = f' <span class="badge">{e(app["badge"])}</span>' if app.get("badge") else ""
    moved = moved_to(app, cfg["apps"]) if app.get("moved") else None
    if app.get("moved"):
        target = app_url(moved, lang) if moved else home_url(lang)
        actions_html = f'<div id="dl" class="actions"><a class="btn primary" href="{target}">{e(moved_label(app, lang, "moved_btn"))} →</a></div>'
    else:
        actions_html = (f'<div id="dl" class="actions">{download_block(app, live, lang)}</div>\n    {qr_block(app, live, lang)}\n'
                        f'    <div class="row-actions"><a class="btn ghost" href="{repo_url}" rel="noopener">{GH_SVG}{e(t["source"])}</a>'
                        f'<a class="btn ghost sponsor-btn" href="{SPONSOR_URL}" rel="noopener">{HEART_SVG}{e(t["support"])}</a></div>')
    if app.get("moved"):
        # Retired app: a button to the app it became part of instead of a download; no release lookups.
        badge = f' <span class="badge">{e(moved_label(app, lang, "moved_badge"))}</span>'
        shots = []
    elif paused(app, live):
        badge = paused_badge(lang)
    out.append(f'''<main id="view" class="app-page" data-id="{e(app["id"])}" data-repo="{"" if app.get("moved") else e(app["repo"])}" data-platform="{app["platform"]}" data-name="{e(app["name"])}">
<a class="back" href="{home_url(lang)}#{app["platform"]}">← {e(t["back"])}</a>
<section class="app-head">
  {icon_html(app, live)}
  <div class="titles">
    <h1>{e(app["name"])}{badge}</h1>
    <p class="tag">{e(tagline)}</p>
    <span class="cat">{e(L(plat, lang))}{" · " + e(L(cat, lang)) if cat else ""}</span>
  </div>
  <div class="actions">
    {actions_html}
  </div>
</section>''')
    if app.get("moved"):
        out.append(f'<p class="note moved-note">{e(L(app["moved"], lang))}</p>')
    elif paused(app, live):
        what = t["paused_what"][1 if app.get("category") == "games" else 0]
        out.append(f'<p class="note paused-note">{e(t["paused_note"].format(what=what))}</p>')
    vid = app.get("video")
    if vid and not app.get("moved"):
        v = vid.get(lang) or vid.get("el") if isinstance(vid.get("el"), dict) else vid
        vcls = "video" + (" tall" if v.get("tall") else "")
        out.append(f'<section class="{vcls}"><video controls playsinline preload="none" poster="/{e(v["poster"])}" '
                   f'aria-label="{e(app["name"])} video"><source src="/{e(v["src"])}" type="video/mp4"></video></section>')
    if app.get("moved"):
        pass
    elif shots:
        cls = "shots" + (" phone" if app["platform"] == "android" else "") + f" n{min(len(shots), 4)}"
        items = "".join(
            f'<button type="button" class="shot{" one" if len(shots) == 1 else ""}" data-i="{i}" data-full="{e(s)}">'
            f'<img src="{e(s)}" alt="{e(t["screenshot_of"])} {e(app["name"])} {i + 1}" loading="lazy"></button>'
            for i, s in enumerate(shots))
        out.append(f'<section class="gallery"><div class="{cls}">{items}</div></section>')
    else:
        out.append(f'<section class="gallery"><div class="noshots">{icon_html(app, live)}<span>{e(t["no_shots"])}</span></div></section>')
    fl = "".join(f"<li>{e(f)}</li>" for f in feats)
    out.append(f'''<section class="cols">
  <div><h2>{e(t["about"])}</h2><p>{e(desc)}</p></div>
  <div>{f'<h2>{e(t["features"])}</h2><ul class="features">{fl}</ul>' if feats else ""}</div>
</section>''')
    out.append(f'<div class="cols cols2">{notes_block(app, live, lang)}{requirements_block(app, live, lang)}</div>')
    if HISTORY.get(app["id"]) and not app.get("moved"):
        n = len(HISTORY[app["id"]])
        out.append(f'<p class="all-versions"><a href="{versions_url(app, lang)}">{e(t["all_versions"])} ({n}) →</a></p>')
    faq = faq_items(app, live, lang)
    out.append(faq_block(faq, lang))
    out.append(issue_links(app, live, lang))
    extra_faq = {"@context": "https://schema.org", "@type": "FAQPage",
                 "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    out[0] = out[0].replace("</head>", f'<script type="application/ld+json">{json.dumps(extra_faq, ensure_ascii=False)}</script>\n</head>', 1)
    pf = ((live.get(app["id"]) or {}).get("file") or "").lower()
    if app["platform"] == "windows" and pf and not (pf.endswith(".msi") or "setup" in pf or "install" in pf):
        out.append(f'<p class="note portable-note">{e(t["portable_note"].format(name=app["name"].split(" (")[0]))}</p>')
    if app.get("badge") in ("alpha", "beta"):
        note = app["badge"] + ("_note" if app.get("category") == "games" else "_note_app")
        out.append(f'<p class="note alpha-note">{e(t[note])}</p>')
    out.append(f'<p class="note">{e(t["note_android"] if app["platform"] == "android" else t["note_win"])}</p>\n</main>')
    out.append(FOOT)
    return "\n".join(out)


def rfc822(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d.strftime("%a, %d %b %Y %H:%M:%S +0000")


def build_feed(cfg, live, lang):
    t = T[lang]
    items = []
    for a in cfg["apps"]:
        info = live.get(a["id"]) or {}
        link = SITE + app_url(a, lang)
        if info.get("version") and info.get("date"):
            desc = (f"<p>{e(L(a['tagline'], lang))}</p>" + notes_html(info.get("notes", "")))
            items.append((info["date"], f"{a['name']} {info['version']}", link + "#" + info["version"], link, desc))
        if info.get("version") and added_date(a, live):
            items.append((added_date(a, live), f"{t['rss_new']}: {a['name']}", link + "#new", link,
                          f"<p>{e(L(a['tagline'], lang))}</p><p>{e(L(a['description'], lang))}</p>"))
    items.sort(key=lambda i: i[0], reverse=True)
    home = SITE + home_url(lang)
    self_url = SITE + ("/feed.xml" if lang == "el" else "/en/feed.xml")
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
           f"<title>{e(t['rss_title'])}</title><link>{home}</link><description>{e(t['rss_desc'])}</description>",
           f"<language>{lang}</language>",
           f'<atom:link href="{self_url}" rel="self" type="application/rss+xml"/>']
    for date, title, guid, link, desc in items[:50]:
        xml.append(f"<item><title>{e(title)}</title><link>{link}</link><guid isPermaLink=\"false\">{e(guid)}</guid>"
                   f"<pubDate>{rfc822(date)}</pubDate><description>{e(desc)}</description></item>")
    xml.append("</channel></rss>")
    return "\n".join(xml) + "\n"


def gh_cell(app, info, key):
    n = info.get(key)
    if n is None:
        return "—"
    path = {"stars": "stargazers", "forks": "forks", "issues": "issues"}[key]
    cls = ' class="hot"' if key == "issues" and n else ""
    return f'<a{cls} href="https://github.com/{CFG_OWNER}/{app["repo"]}/{path}" rel="noopener">{n}</a>'


def versions_cell(info):
    vs = info.get("versions") or []
    if not vs:
        return ""
    top = max(v["n"] for v in vs) or 1
    rows = "".join(
        f'<li><span>{e(v["v"])}</span><i style="width:{max(2, round(100 * v["n"] / top))}%"></i>'
        f'<b>{v["n"]}</b><small>{e(fmt_date(v["d"], "el"))}</small></li>' for v in vs)
    return (f'<button type="button" class="vers-btn" aria-expanded="false">{len(vs)} {"έκδοση" if len(vs) == 1 else "εκδόσεις"}</button>',
            f'<tr class="vers-row" hidden><td colspan="11"><ol class="vers">{rows}</ol></td></tr>')


def daily_chart(cfg, hist):
    """Bars of new downloads per day (Windows + Android stacked), from the daily snapshots."""
    days = sorted(hist)[-61:]
    if len(days) < 2:
        return ('<section class="chart"><h2 class="section-title">Λήψεις ανά μέρα</h2>'
                '<p class="muted">Το γράφημα θα εμφανιστεί από αύριο: χρειάζονται τουλάχιστον δύο μέρες ιστορικό.</p></section>')
    plat = {a["id"]: a["platform"] for a in cfg["apps"]}
    bars = []
    for prev, cur in zip(days, days[1:]):
        w = a_ = 0
        for k, v in hist[cur].items():
            d = max(0, v - hist[prev].get(k, v))
            if plat.get(k) == "android":
                a_ += d
            else:
                w += d
        bars.append((cur, w, a_))
    top = max(w + a for _, w, a in bars) or 1
    W, H, pad = 720, 200, 28
    bw = min((W - pad) / len(bars), 40)  # a few days of history shouldn't make huge bars
    parts = []
    for i, (d, w, a) in enumerate(bars):
        x = pad + i * bw + bw * 0.15
        hw, ha = (H - 30) * w / top, (H - 30) * a / top
        y = H - 20
        tip = f"{fmt_date(d + 'T00:00:00Z', 'el')}: Windows {w}, Android {a}"
        parts.append(f'<g><title>{e(tip)}</title>'
                     f'<rect x="{x:.1f}" y="{y - hw:.1f}" width="{bw * 0.7:.1f}" height="{hw:.1f}" class="bw"/>'
                     f'<rect x="{x:.1f}" y="{y - hw - ha:.1f}" width="{bw * 0.7:.1f}" height="{ha:.1f}" class="ba"/></g>')
    labels = "".join(
        f'<text x="{pad + i * bw + bw / 2:.1f}" y="{H - 4}" text-anchor="middle">{date.fromisoformat(d).day}/{date.fromisoformat(d).month}</text>'
        for i, (d, _, _) in enumerate(bars) if len(bars) <= 14 or i % max(1, len(bars) // 10) == 0)
    grid = f'<text x="0" y="14">{top}</text><line x1="{pad}" x2="{W}" y1="{H - 20 - (H - 30)}" y2="{H - 20 - (H - 30)}"/>' \
           f'<line x1="{pad}" x2="{W}" y1="{H - 20}" y2="{H - 20}"/>'
    return (f'<section class="chart"><h2 class="section-title">Λήψεις ανά μέρα '
            f'<span class="legend"><i class="bw"></i>Windows <i class="ba"></i>Android</span></h2>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Λήψεις ανά μέρα">{grid}{"".join(parts)}{labels}</svg></section>')


def build_stats(cfg, live):
    """Private stats page: not linked anywhere, not in the sitemap, noindex. Greek only."""
    from datetime import date, timedelta
    try:
        with open(os.path.join(ROOT, "data", "stats-history.json"), encoding="utf-8") as f:
            hist = json.load(f)
    except (FileNotFoundError, ValueError):
        hist = {}
    days = sorted(hist)

    def ago(n):
        """Totals of the newest snapshot that is at least n days old, if history reaches that far."""
        if not days:
            return None
        limit = (date.fromisoformat(days[-1]) - timedelta(days=n)).isoformat()
        older = [d for d in days if d <= limit]
        return hist[older[-1]] if older else None
    h7, h30 = ago(7), ago(30)
    chart = daily_chart(cfg, hist)
    week = h7
    if not week and len(days) > 1:  # less than a week of history: compare with the oldest day there is
        week = hist[days[0]]
    week_days = 7 if h7 else (len(days) - 1)
    fmt = lambda n: "—" if n is None else f"{n:,}".replace(",", ".")
    rows, sums = [], [0, 0, 0, 0]
    plat_tot = {"windows": [0, 0], "android": [0, 0]}  # total, gained this week
    gains = []
    apps = [a for a in cfg["apps"] if "downloads" in (live.get(a["id"]) or {})]
    apps.sort(key=lambda a: live[a["id"]]["downloads"], reverse=True)
    for a in apps:
        info = live[a["id"]]
        tot = info["downloads"]
        d7 = tot - h7[a["id"]] if h7 and a["id"] in h7 else None
        d30 = tot - h30[a["id"]] if h30 and a["id"] in h30 else None
        gain = tot - week[a["id"]] if week and a["id"] in week else None
        plat_tot[a["platform"]][0] += tot
        plat_tot[a["platform"]][1] += gain or 0
        if gain and not a.get("moved"):
            gains.append((gain, a))
        for i, v in enumerate([tot, info.get("downloadsLatest", 0), d7, d30]):
            sums[i] += v or 0
        plat = "Windows" if a["platform"] == "windows" else "Android"
        vc = versions_cell(info) or ("", "")
        moved = f' <small class="moved">→ {e(L(a["moved"]["name"], "el"))}</small>' if a.get("moved") else ""
        rows.append(f'<tr><td><a href="{app_url(a, "el")}">{icon_html(a, live)}{e(a["name"])}</a>{moved}</td><td>{plat}</td>'
                    f'<td>{e(info.get("version", ""))}</td><td class="n"><b>{fmt(tot)}</b></td>'
                    f'<td class="n">{fmt(info.get("downloadsLatest"))}</td><td class="n">{fmt(d7)}</td><td class="n">{fmt(d30)}</td>'
                    f'<td class="n">{gh_cell(a, info, "stars")}</td><td class="n">{gh_cell(a, info, "forks")}</td>'
                    f'<td class="n">{gh_cell(a, info, "issues")}</td>'
                    f'<td>{vc[0]}</td></tr>{vc[1]}')
    gains.sort(key=lambda g: g[0], reverse=True)
    if gains:
        g, ga = gains[0]
        fast = f'<b class="small">{e(ga["name"])}</b><em>+{fmt(g)} σε {week_days} {"μέρα" if week_days == 1 else "μέρες"}</em>'
    else:
        fast = '<b>—</b><em>θα φανεί από αύριο</em>'
    wk = (lambda n: f'<em>+{fmt(n)} σε {week_days} {"μέρα" if week_days == 1 else "μέρες"}</em>') if week else (lambda n: "<em>&nbsp;</em>")
    top_gain = "".join(f'<li><span>{e(a["name"])}</span><b>+{fmt(g)}</b></li>' for g, a in gains[:5])
    s7 = fmt(sums[2]) if h7 else "—"
    s30 = fmt(sums[3]) if h30 else "—"
    since = fmt_date(days[0] + "T00:00:00Z", "el") if days else ""
    upd = max((live[a["id"]].get("date") or "" for a in apps), default="")
    out = [head("el", "Στατιστικά λήψεων", "", "/stats/", "/stats/",
                extra='<meta name="robots" content="noindex, nofollow">\n'),
           header("el", "/stats/")]
    out.append(f'''<main id="view" class="stats-page">
<a class="back" href="/">← {e(T["el"]["back"])}</a>
<section class="hero"><h1>Στατιστικά λήψεων</h1>
<p>Όλα τα αρχεία, σε όλες τις εκδόσεις, από το GitHub. Ενημερώνεται κάθε ώρα. Μετράει κάθε κατέβασμα, και τις αυτόματες ενημερώσεις μέσα από τις εφαρμογές, οπότε είναι περισσότερα από τους ανθρώπους που τις έχουν.</p></section>
<div class="stat-cards">
  <div><span>Σύνολο λήψεων</span><b>{fmt(sums[0])}</b></div>
  <div><span>Τελευταίες 7 μέρες</span><b>{s7}</b></div>
  <div><span>Τελευταίες 30 μέρες</span><b>{s30}</b></div>
  <div><span>Εφαρμογές</span><b>{sum(1 for a in apps if not a.get("moved"))}</b></div>
</div>
<div class="stat-cards">
  <div><span>Windows</span><b>{fmt(plat_tot["windows"][0])}</b>{wk(plat_tot["windows"][1])}</div>
  <div><span>Android</span><b>{fmt(plat_tot["android"][0])}</b>{wk(plat_tot["android"][1])}</div>
  <div><span>Ανεβαίνει πιο γρήγορα</span>{fast}</div>
  <div><span>Αστέρια · ανοιχτά issues</span><b>{fmt(sum(live[a["id"]].get("stars", 0) for a in apps))} · {fmt(sum(live[a["id"]].get("issues", 0) for a in apps))}</b></div>
</div>
{f'<section class="gainers"><h2 class="section-title">Πιο πολλές λήψεις αυτή την εβδομάδα</h2><ol>{top_gain}</ol></section>' if top_gain else ""}
{chart}
<div class="stats-wrap"><table class="stats">
<thead><tr><th>Εφαρμογή</th><th>Πλατφόρμα</th><th>Έκδοση</th><th class="n">Σύνολο</th><th class="n">Τελευταία έκδοση</th><th class="n">7 μέρες</th><th class="n">30 μέρες</th><th class="n">Αστέρια</th><th class="n">Forks</th><th class="n">Issues</th><th>Ανά έκδοση</th></tr></thead>
<tbody>{"".join(rows)}</tbody>
<tfoot><tr><td>Σύνολο</td><td></td><td></td><td class="n"><b>{fmt(sums[0])}</b></td><td class="n">{fmt(sums[1])}</td><td class="n">{s7}</td><td class="n">{s30}</td><td class="n">{fmt(sum(live[a["id"]].get("stars", 0) for a in apps))}</td><td class="n">{fmt(sum(live[a["id"]].get("forks", 0) for a in apps))}</td><td class="n">{fmt(sum(live[a["id"]].get("issues", 0) for a in apps))}</td><td></td></tr></tfoot>
</table></div>
<p class="note">Οι στήλες 7 και 30 μέρες γεμίζουν όσο μαζεύεται ιστορικό (από {e(since)}). «Τελευταία έκδοση» είναι οι λήψεις όλων των αρχείων της τρέχουσας έκδοσης.</p>
</main>''')
    out.append(FOOT)
    return "\n".join(out)


def write(path, text):
    full = os.path.join(ROOT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    global CFG_OWNER
    global HISTORY
    cfg, live = load()
    # apps whose repo was deleted or made private are left out everywhere
    cfg["apps"] = [a for a in cfg["apps"] if not (live.get(a["id"]) or {}).get("gone")]
    CFG_OWNER = cfg["owner"]
    try:
        with open(os.path.join(ROOT, "data", "history.json"), encoding="utf-8") as f:
            HISTORY = json.load(f)
    except (FileNotFoundError, ValueError):
        HISTORY = {}
    # start clean, so removed apps disappear
    for d in ("app", "en"):
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    urls = []
    for lang in LANGS:
        write(home_url(lang) + "index.html", build_home(cfg, live, lang))
        urls.append(home_url(lang))
        for app in cfg["apps"]:
            if app.get("url"):  # web page: it is its own page
                if lang == "el":
                    urls.append(app["url"])
                continue
            write(app_url(app, lang) + "index.html", build_app(cfg, live, app, lang))
            urls.append(app_url(app, lang))
            if HISTORY.get(app["id"]):
                write(versions_url(app, lang) + "index.html", build_versions(cfg, live, HISTORY, app, lang))
                urls.append(versions_url(app, lang))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    web = {a["url"] for a in cfg["apps"] if a.get("url")}
    for u in urls:
        el = u[3:] if u.startswith("/en/") else u
        en = "/en" + el if el != "/" else "/en/"
        if u in web:  # one page for both languages, English by ?lang=en
            el, en = u, u + "?lang=en"
        sm.append(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod>"
                  f'<xhtml:link rel="alternate" hreflang="el" href="{SITE}{el}"/>'
                  f'<xhtml:link rel="alternate" hreflang="en" href="{SITE}{en}"/></url>')
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm) + "\n")
    write("/stats/index.html", build_stats(cfg, live))
    write("/feed.xml", build_feed(cfg, live, "el"))
    write("/en/feed.xml", build_feed(cfg, live, "en"))
    write("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(urls)} pages")


CFG_OWNER = "polemarxos"
HISTORY = {}

if __name__ == "__main__":
    main()
