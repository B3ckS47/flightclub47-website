#!/usr/bin/env python3
"""Baut die öffentliche Website des DC Flight Club 47 nach _site/.

Liga-Daten (Spielplan, Ergebnisse, Tabelle, Bestleistungen) kommen live aus
Supabase. Ist Supabase nicht erreichbar, wird data/snapshot.json genutzt.
Mannschaft und Vereinsangaben stehen in data/team.json und data/club.json.

Aufruf:  python build.py            (live, sonst Snapshot)
         python build.py --offline  (nur Snapshot)
"""
import datetime as dt
import html
import json
import shutil
import sys
import os
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
TZ = ZoneInfo("Europe/Berlin")
SUPABASE_URL = "https://daejfzypbnwtucwftkzn.supabase.co"
SUPABASE_KEY = "sb_publishable_xajv6XFl28cNrdMSohDhjg_aDyMT3Bl"  # öffentlicher Schlüssel, nur Lesen
WARN = []
LIVE = bool(os.environ.get("GITHUB_ACTIONS"))  # online: Platzhalter neutral statt gelb
E = lambda s: html.escape(str(s), quote=True)
WD = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
WD_LONG = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


# ── Daten ────────────────────────────────────────────────────────────────
def fetch(path):
    req = urllib.request.Request(f"{SUPABASE_URL}/rest/v1/{path}",
                                 headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load_league(offline):
    if not offline:
        try:
            data = {
                "league_matches": fetch("league_matches?select=id,round_name,date_planned,is_home,opponent,sets_for,sets_against&order=date_planned"),
                "league_table": fetch("league_table?select=team_id,position,name,played,won,drawn,lost,points_for,points_against,sets_for,sets_against&order=position"),
                "league_squad": fetch("league_squad?select=pass_nr,name"),
                "league_performances": fetch("league_performances?select=pass_nr,type,value,count"),
            }
            print("Liga-Daten live aus Supabase geladen.")
            return data, "live"
        except Exception as ex:  # noqa: BLE001
            WARN.append(f"Supabase nicht erreichbar ({ex}) – nutze data/snapshot.json")
    return json.loads((ROOT / "data/snapshot.json").read_text("utf-8")), "snapshot"


def local(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ)


def todo(value, label):
    """Gibt den Wert aus oder einen gelb markierten Platzhalter."""
    if value:
        return E(value)
    WARN.append(f"Angabe fehlt: {label}")
    if LIVE:
        return '<span class="pending">wird ergänzt</span>'
    return f'<span class="todo">[{E(label)}]</span>'


# ── Bausteine ────────────────────────────────────────────────────────────
LOCK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
MENU = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'


def page(C, *, path, title, desc, body, active="", jsonld=None, head_dark=True):
    url = C["domain"] + path
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (jsonld or []))
    nav = [("Verein", "/#verein", "verein"), ("Aktuelles", "/aktuelles/", "aktuelles"), ("Mannschaft", "/mannschaft/", "mannschaft"), ("Liga", "/liga/", "liga"),
           ("Spielstätte", "/#spielstaette", "spielstaette"), ("Mitmachen", "/#mitmachen", "mitmachen")]
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{u}"{cur if k == active else ""}>{t}</a>' for t, u, k in nav)
    header = f'''<header class="site-head" id="kopf">
<div class="wrap">
<a class="brand" href="/" aria-label="{E(C["name"])}, zur Startseite"><img src="/assets/img/crest-120.png" alt="" width="40" height="47"><span><b>FLIGHT CLUB 47</b><small>Dartclub Duisburg</small></span></a>
<nav class="nav" id="hauptmenue" aria-label="Hauptmenü">{links}<a class="nav-login" href="{E(C["app_url"])}">Mitglieder-Login</a></nav>
<a class="btn btn-ghost btn-login" href="{E(C["app_url"])}">{LOCK}Mitglieder-Login</a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="hauptmenue" aria-label="Menü öffnen">{MENU}</button>
</div></header>'''
    sp = C["spielstaette"]
    footer = f'''<footer class="site-foot">
<div class="wrap foot-grid">
<div class="foot-brand"><img src="/assets/img/crest-120.png" alt="" width="56" height="66"><b>DC FLIGHT CLUB 47</b><span>Steeldart in Duisburg-{E(sp["stadtteil"])}, Mitglied im {E(C["verband"])}.</span></div>
<div><b>Spielstätte</b><span>{E(sp["name"])}<br>{E(sp["strasse"])}<br>{E(sp["plz"])} {E(sp["ort"])}</span></div>
<div><b>Verein</b><a href="/mannschaft/">Mannschaft</a><a href="/liga/">Liga und Tabelle</a><a href="/#mitmachen">Probetraining</a><a href="{E(C["app_url"])}">Mitglieder-Login</a></div>
<div><b>Kontakt</b>{mail_link(C)}<a href="/impressum/">Impressum</a><a href="/datenschutz/">Datenschutz</a></div>
</div>
<div class="wrap foot-base"><span>© {dt.date.today().year} {E(C["name"])}</span><span>Spielplan, Ergebnisse und Tabelle: 3K Darts, NWDV. Stand {BUILT:%d.%m.%Y, %H:%M} Uhr</span></div>
</footer>'''
    return f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.add("js")</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(url)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="{E(C["name"])}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(url)}">
<meta property="og:image" content="{E(C["domain"])}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0E0F12">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/archivo-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={VERSION}">
{ld}
</head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
{body.replace("{{HEADER}}", header)}
{footer}
<script src="/assets/site.js?v={VERSION}" defer></script>
</body>
</html>
'''


def mail_link(C, label=None):
    if C.get("email"):
        return f'<a href="mailto:{E(C["email"])}">{E(label or C["email"])}</a>'
    return todo(None, "E-Mail-Adresse")


def flap_row(m, i):
    d = local(m["date_planned"])
    home = m["is_home"]
    cells = [
        ("y", f"{WD[d.weekday()]} {d:%d.%m.}", ""),
        ("y", f"{d:%H:%M}", ""),
        ("", m["opponent"], "opp"),
        ("g", m["round_name"], "rnd"),
        ("c home" if home else "c", "Heim" if home else "Auswärts", "where"),
    ]
    spans = "".join(f'<span class="flap {c} {k}" style="--j:{j}"><span class="flap-text">{E(t)}</span></span>' for j, (c, t, k) in enumerate(cells))
    label = f'{WD_LONG[d.weekday()]}, {d:%d.%m.%Y}, {d:%H:%M} Uhr: {"Heimspiel gegen" if home else "Auswärtsspiel bei"} {m["opponent"]}, {m["round_name"]}'
    return f'<li class="board-row" style="--i:{i}" aria-label="{E(label)}">{spans}</li>'


def result_items(ms):
    out = []
    for m in ms:
        d = local(m["date_planned"])
        sf, sa = m["sets_for"], m["sets_against"]
        cls, lbl = ("w", "S") if sf > sa else (("l", "N") if sf < sa else ("d", "U"))
        word = {"w": "Sieg", "l": "Niederlage", "d": "Unentschieden"}[cls]
        out.append(f'''<li><span class="date">{WD[d.weekday()]} {d:%d.%m.}</span>
<span class="opp"><b>{E(m["opponent"])}</b><small>{"Heimspiel" if m["is_home"] else "Auswärts"}, {E(m["round_name"])}</small></span>
<span class="score"><span class="num">{sf}:{sa}</span><span class="badge {cls}" title="{word}"><span aria-hidden="true">{lbl}</span><span class="sr" style="position:absolute;left:-9999px">{word}</span></span></span></li>''')
    return "".join(out)


def table_rows(T, team_id, compact=False):
    rows = []
    for t in T:
        us = ' class="us"' if t["team_id"] == team_id else ""
        cells = f'<td class="b">{t["position"]}</td><td>{E(t["name"])}</td><td class="r m">{t["played"]}</td>'
        if not compact:
            diff = int(t["sets_for"]) - int(t["sets_against"])
            cells += (f'<td class="r m">{t["won"]}</td><td class="r m">{t["drawn"]}</td><td class="r m">{t["lost"]}</td>'
                      f'<td class="r m nw">{t["sets_for"]}:{t["sets_against"]}</td><td class="r m">{diff:+d}</td>')
        cells += f'<td class="r b nw">{t["points_for"]}:{t["points_against"]}</td>'
        rows.append(f"<tr{us}>{cells}</tr>")
    return "".join(rows)


def player_card(p, i=0):
    if p.get("foto") and (ROOT / "assets/img/team" / p["foto"]).exists():
        pic = f'<img src="/assets/img/team/{E(p["foto"])}" alt="{E(p["name"])} im Trikot des DC Flight Club 47" width="600" height="1067" loading="lazy">'
    else:
        if p.get("foto"):
            WARN.append(f'Foto fehlt: assets/img/team/{p["foto"]}')
        pic = f'<div class="ph" role="img" aria-label="Foto von {E(p["name"])} folgt"><img src="/assets/img/crest-240.png" alt=""><span>Foto folgt</span></div>'
    return f'<li class="player" data-anim="fly" style="--k:{i}">{pic}<b>{E(p["name"])}</b></li>'


def org_ld(C):
    sp = C["spielstaette"]
    return {
        "@context": "https://schema.org", "@type": "SportsClub", "name": C["name"], "alternateName": C["kurzname"],
        "url": C["domain"] + "/", "logo": C["domain"] + "/assets/img/icon-512.png", "image": C["domain"] + "/assets/img/og.jpg",
        "sport": "Darts", "description": f"Steeldart-Verein aus Duisburg-{sp['stadtteil']}, {C['liga']} im {C['verband']}.",
        "address": {"@type": "PostalAddress", "streetAddress": sp["strasse"], "postalCode": sp["plz"], "addressLocality": sp["ort"], "addressCountry": "DE"},
        "location": {"@type": "Place", "name": sp["name"], "address": {"@type": "PostalAddress", "streetAddress": sp["strasse"], "postalCode": sp["plz"], "addressLocality": sp["ort"], "addressCountry": "DE"}},
        **({"email": C["email"]} if C.get("email") else {}),
        **({"foundingDate": str(C["gruendungsjahr"])} if C.get("gruendungsjahr") else {}),
    }


def events_ld(C, upcoming):
    sp = C["spielstaette"]
    out = []
    for m in upcoming[:6]:
        d = local(m["date_planned"])
        us, them = {"@type": "SportsTeam", "name": C["name"]}, {"@type": "SportsTeam", "name": m["opponent"]}
        ev = {"@context": "https://schema.org", "@type": "SportsEvent", "name": f'{C["liga"]}, {m["round_name"]}: ' + (f'{C["name"]} gegen {m["opponent"]}' if m["is_home"] else f'{m["opponent"]} gegen {C["name"]}'),
              "sport": "Darts", "startDate": d.isoformat(), "eventStatus": "https://schema.org/EventScheduled",
              "homeTeam": us if m["is_home"] else them, "awayTeam": them if m["is_home"] else us}
        if m["is_home"]:
            ev["location"] = {"@type": "Place", "name": sp["name"], "address": {"@type": "PostalAddress", "streetAddress": sp["strasse"], "postalCode": sp["plz"], "addressLocality": sp["ort"], "addressCountry": "DE"}}
        else:
            ev["location"] = {"@type": "Place", "name": f'Spielort von {m["opponent"]}'}
        out.append(ev)
    return out


def news_list(C, played, T, team_id):
    """Spielberichte aus den Ergebnissen plus eigene News aus data/news.json, neueste zuerst."""
    items = []
    pos = next((t["position"] for t in T if t["team_id"] == team_id), None)
    leader = T[0]["name"] if T else ""
    last_id = played[-1]["id"] if played else None
    for m in played:
        d = local(m["date_planned"])
        sf, sa, opp, home = m["sets_for"], m["sets_against"], m["opponent"], m["is_home"]
        ort = "zu Hause" if home else f"bei {opp}"
        art = "Heimsieg" if home else "Auswärtssieg"
        if sf > sa and sf - sa >= 7:
            title, text = f"Deutlicher {art} gegen {opp}", f"Mit {sf}:{sa} Sets setzt sich der Flight Club {ort} klar durch."
        elif sf > sa and sf - sa == 1:
            title, text = f"Knapper {art} gegen {opp}", f"Bis zum Schluss offen: Am Ende steht {ort} ein {sf}:{sa} und zwei Punkte für uns."
        elif sf > sa:
            title, text = f"{art} gegen {opp}", f"{sf}:{sa} Sets {ort}, die nächsten zwei Punkte sind eingesammelt."
        elif sf < sa:
            extra = " Gegen den Tabellenführer war diesmal nichts zu holen." if opp == leader else ""
            title, text = f"Niederlage gegen {opp}", f"{ort[0].upper() + ort[1:]} reicht es diesmal nicht, das Spiel endet {sf}:{sa}.{extra}"
        else:
            title, text = f"Unentschieden gegen {opp}", f"Punkteteilung {ort}: {sf}:{sa} Sets."
        if m["id"] == last_id and pos:
            text += f" Damit steht der Verein auf Platz {pos} der {C['liga']}."
        items.append({"date": d, "tag": f"Spielbericht, {m['round_name']}", "title": title, "text": text,
                      "score": f"{sf}:{sa}", "won": (sf > sa) if sf != sa else None, "home": home})
    try:
        own = json.loads((ROOT / "data/news.json").read_text("utf-8")).get("news", [])
    except FileNotFoundError:
        own = []
    for n in own:
        items.append({"date": dt.datetime.fromisoformat(n["datum"]).replace(tzinfo=TZ), "tag": n.get("kategorie", "Verein"),
                      "title": n["titel"], "text": n["text"], "score": None, "image": n.get("bild")})
    return sorted(items, key=lambda x: x["date"], reverse=True)


def news_card(n, i=0):
    if n.get("score"):
        cls = "w" if n["won"] else ("l" if n["won"] is False else "d")
        visual = f'<div class="news-visual {cls}"><span class="num">{E(n["score"])}</span><small>{"Heimspiel" if n["home"] else "Auswärts"}</small></div>'
    elif n.get("image"):
        visual = f'<div class="news-visual img" style="background-image:url(/assets/img/news/{E(n["image"])})"></div>'
    else:
        visual = '<div class="news-visual club"><img src="/assets/img/crest-240.png" alt=""></div>'
    return (f'<li class="news-card" data-anim="up" style="--k:{i % 3}">{visual}<div class="news-body">'
            f'<small>{n["date"]:%d.%m.%Y}, {E(n["tag"])}</small><h3>{E(n["title"])}</h3><p>{E(n["text"])}</p></div></li>')


def sponsor_band(C):
    real = "".join(f'<li class="sponsor real" data-anim="up" style="--k:{i}"><span class="sp-name">{E(s["name"])}</span><small>{E(s.get("zusatz", ""))}</small></li>'
                   for i, s in enumerate(C.get("sponsoren", [])))
    ask = (f'<a href="mailto:{E(C["email"])}?subject=Sponsoring">Sponsor werden</a>' if C.get("email")
           else "<small>Sponsor werden? Sprich uns beim Training an.</small>")
    n0 = len(C.get("sponsoren", []))
    free = "".join(f'<li class="sponsor free" data-anim="up" style="--k:{n0 + i}"><span class="sp-plus" aria-hidden="true">+</span><span class="sp-name">Dein Logo hier</span>{ask}</li>'
                   for i in range(C.get("sponsor_platzhalter", 0)))
    return f'''<section class="sponsors" aria-labelledby="spons"><div class="wrap">
<h2 id="spons" class="sp-title">Unterstützt von</h2>
<ul class="sponsor-row">{real}{free}</ul>
</div></section>'''


# ── Seiten ───────────────────────────────────────────────────────────────
def build(C, TEAM, D):
    team_id = C["threek_team_id"]
    M = sorted(D["league_matches"], key=lambda m: m["date_planned"])
    played = [m for m in M if m["sets_for"] is not None]
    upcoming = [m for m in M if m["sets_for"] is None and local(m["date_planned"]) > NOW - dt.timedelta(hours=6)]
    T = sorted(D["league_table"], key=lambda t: t["position"])
    us = next((t for t in T if t["team_id"] == team_id), None)
    sp = C["spielstaette"]
    training = f'{C["training"]["tag"]}s, {todo(C["training"].get("uhrzeit"), "Uhrzeit Training")}'
    members = sorted(TEAM["mitglieder"], key=lambda p: (p["name"].split()[-1], p["name"]))
    founded = f'gegründet {C["gruendungsjahr"]}' if C.get("gruendungsjahr") else f'gegründet {todo(None, "Gründungsjahr")}'
    addr = f'{sp["name"]}, {sp["strasse"]}, {sp["plz"]} {sp["ort"]}'
    tag = C["training"]["tag"]
    uhr = C["training"].get("uhrzeit") or ""
    ab = (" ab " + uhr.split(" ")[0] + " Uhr") if uhr else ""

    board = "".join(flap_row(m, i) for i, m in enumerate(upcoming[:4])) or '<li class="board-empty">Die nächsten Spieltage werden bald veröffentlicht.</li>'
    nxt = upcoming[0] if upcoming else None
    countdown = ""
    if nxt:
        d = local(nxt["date_planned"])
        cells = "".join(f'<span class="cd-unit"><span class="flap y cd-num" data-cd="{k}">--</span><small>{lbl}</small></span>' for k, lbl in (("d", "Tage"), ("h", "Std"), ("m", "Min"), ("s", "Sek")))
        countdown = f'''<div class="countdown" data-target="{d.isoformat()}">
<div class="cd-label"><span>Nächster Anwurf</span><b>{"Heimspiel gegen" if nxt["is_home"] else "Auswärts bei"} {E(nxt["opponent"])}</b><small>{WD_LONG[d.weekday()]}, {d:%d.%m.%Y}, {d:%H:%M} Uhr</small></div>
<div class="cd-flaps" role="timer" aria-label="Zeit bis zum Anwurf">{cells}</div>
</div>'''
    tiles = ""
    if us:
        tiles = f'''<div class="tiles">
<div class="tile" data-anim="up" style="--k:0"><b class="num">{us["points_for"]}:{us["points_against"]}</b><small>Punkte nach {us["played"]} Spielen</small></div>
<div class="tile" data-anim="up" style="--k:1"><b class="num">{us["won"]} : {us["lost"]}</b><small>Siege und Niederlagen</small></div>
<div class="tile" data-anim="up" style="--k:2"><b class="num">{us["sets_for"]}:{us["sets_against"]}</b><small>Sets</small></div>
<div class="tile" data-anim="up" style="--k:3"><b class="num">{local(nxt["date_planned"]):%d.%m.}</b><small>nächstes Spiel</small></div>
</div>''' if nxt else ""
    cta_btn = (f'<a class="btn btn-white" href="mailto:{E(C["email"])}?subject=Probetraining">Probetraining anfragen</a><span>oder schreib uns an {E(C["email"])}</span>'
               if C.get("email") else f'<a class="btn btn-white" href="#spielstaette">So findest du uns</a><span>Komm einfach {E(tag.lower())}s{E(ab)} vorbei.</span>')
    NEWS = news_list(C, played, T, team_id)
    news_cards = "".join(news_card(n, i) for i, n in enumerate(NEWS[:3]))

    start_body = f'''<div class="hero"><div class="hero-shade">
{{{{HEADER}}}}
<main id="inhalt">
<div class="wrap hero-body">
<span class="kicker" data-anim="left">Steeldart-Verein, {founded}</span>
<h1 data-anim="left" style="--k:1">Darts in Duisburg-{E(sp["stadtteil"])}.</h1>
<p data-anim="left" style="--k:2">Eine Mannschaft in der {E(C["liga"])} des NWDV, Training jeden {E(tag)} im {E(sp["name"])} und Platz für alle, die das Board lieber von vorne sehen.</p>
<div class="actions" data-anim="left" style="--k:3"><a class="btn btn-primary" href="#mitmachen">Probetraining vereinbaren</a><a class="btn btn-ghost" href="/liga/">Spielplan und Tabelle</a></div>
</div></div></div>

<section class="board" aria-labelledby="abflug"><div class="wrap">
<div class="board-head"><h2 id="abflug">Nächste Spieltage</h2><span>{E(C["liga"])}, Saison {E(C["saison"])}</span></div>
{countdown}
<div class="board-cols" aria-hidden="true"><span>Datum</span><span>Anwurf</span><span>Gegner</span><span>Runde</span><span>Spielort</span></div>
<ol class="board-list">{board}</ol>
</div></section>

<section class="wrap section" id="verein" aria-labelledby="saison">
<div class="split-head">
<div class="stack" data-anim="left"><span class="kicker">Saison {E(C["saison"])}</span>
<h2 id="saison" class="h-xl">{f'Platz {us["position"]}' if us else 'Saison läuft'}<br><span class="h-sub">in der {E(C["liga"])}</span></h2></div>
{tiles}
</div>
<div class="two">
<div class="card" data-anim="up"><h3 class="h-card">Letzte Ergebnisse</h3><ul class="results">{result_items(list(reversed(played))[:5]) or '<li>Noch keine Ergebnisse in dieser Saison.</li>'}</ul></div>
<div class="card flush" data-anim="up" style="--k:1"><h3 class="h-card">Tabelle</h3><div class="scroll-x"><table class="tbl compact"><thead><tr><th>Pl.</th><th>Team</th><th class="r">Sp.</th><th class="r">Pkt.</th></tr></thead><tbody>{table_rows(T[:6], team_id, True)}</tbody></table></div></div>
</div>
<a class="more" href="/liga/">Alle Ergebnisse und die ganze Tabelle</a>
</section>

<section class="wrap section-tight" id="aktuelles" aria-labelledby="news">
<div class="strip-head"><div class="stack" data-anim="left"><span class="kicker">Aktuelles</span><h2 id="news" class="h-l">Vom Board</h2></div><a href="/aktuelles/" style="font-weight:700;font-size:15px">Alle Beiträge</a></div>
<ul class="news-grid">{news_cards}</ul>
</section>

<section class="wrap section-tight" aria-labelledby="team">
<div class="strip-head"><div class="stack" data-anim="left"><span class="kicker">Mannschaft</span><h2 id="team" class="h-l">Die 47er</h2></div><a href="/mannschaft/" style="font-weight:700;font-size:15px">Alle aktiven Mitglieder</a></div>
<ul class="team-grid strip">{"".join(player_card(p, i) for i, p in enumerate([m for m in members if m.get("foto")][:6]))}</ul>
</section>

<section class="wrap venue" id="spielstaette" aria-labelledby="ort">
<div class="venue-img" role="img" aria-label="Darts mit Flight-Club-Flights im Board" data-anim="left"></div>
<div class="stack" style="gap:20px" data-anim="right">
<span class="kicker">Spielstätte</span>
<h2 id="ort" class="h-l">{E(sp["name"])}</h2>
<p>{E(sp["strasse"])}, {E(sp["plz"])} {E(sp["ort"])}. Hier trainieren wir und hier tragen wir unsere Heimspiele aus.</p>
<dl class="facts"><dt>Training</dt><dd>{training}</dd><dt>Heimspiele</dt><dd>{E(C["heimspiele"])}</dd><dt>Boards</dt><dd>{todo(C.get("boards"), "Anzahl Boards")} Steeldart-Boards</dd></dl>
<div><button class="btn btn-outline copy-addr" type="button" data-addr="{E(addr)}">Adresse kopieren</button></div>
</div></section>

{sponsor_band(C)}

<section class="cta" id="mitmachen" aria-labelledby="mit"><div class="wrap">
<div class="stack" style="gap:16px" data-anim="left"><h2 id="mit">Einfach mal mitwerfen.</h2>
<p>Komm {E(tag.lower())}s{E(ab)} zum Probetraining vorbei, egal ob du gerade anfängst oder schon Liga gespielt hast. Leihdarts liegen bereit, Mitglied werden kannst du später.</p></div>
<div class="side" data-anim="right">{cta_btn}</div>
</div></section>
</main>'''
    write("index.html", page(C, path="/", title=f'{C["name"]} – Dartverein in Duisburg-{sp["stadtteil"]}',
                             desc=f'Steeldart in Duisburg: Der {C["name"]} spielt in der {C["liga"]} des NWDV. Training {C["training"]["tag"].lower()}s im {sp["name"]}, Spielplan, Tabelle und Probetraining.',
                             body=start_body, jsonld=[org_ld(C)] + events_ld(C, upcoming)))

    # Liga
    perf_names = {s["pass_nr"]: s["name"] for s in D["league_squad"]}
    def leaders(kind, key, fmt, n=5):
        rows = sorted([p for p in D["league_performances"] if p["type"] == kind and p["pass_nr"] in perf_names], key=key)[:n]
        return "".join(f'<li><span>{E(perf_names[p["pass_nr"]])}</span><b>{fmt(p)}</b></li>' for p in rows) or "<li><span>Noch keine Einträge</span></li>"
    sched = []
    for m in M:
        d = local(m["date_planned"])
        if m["sets_for"] is None:
            res = f'<td class="r m nw">{d:%H:%M} Uhr</td>'
        else:
            c = "res-w" if m["sets_for"] > m["sets_against"] else ("res-l" if m["sets_for"] < m["sets_against"] else "m")
            res = f'<td class="r nw"><span class="num {c}" style="font-size:18px">{m["sets_for"]}:{m["sets_against"]}</span></td>'
        sched.append(f'<tr><td class="m nw">{WD[d.weekday()]} {d:%d.%m.}<span class="yr">{d:%Y}</span></td><td class="m nw rnd">{E(m["round_name"])}</td><td style="font-weight:600">{E(m["opponent"])}</td><td class="m where">{"Heim" if m["is_home"] else "Auswärts"}</td>{res}</tr>')
    stats = f'''<div class="head-stats"><div><b class="num">{us["position"]}.</b><small>Platz</small></div><div><b class="num">{us["points_for"]}:{us["points_against"]}</b><small>Punkte</small></div><div><b class="num">{us["sets_for"]}:{us["sets_against"]}</b><small>Sets</small></div></div>''' if us else ""
    liga_body = f'''<div class="dark">{{{{HEADER}}}}
<div class="wrap page-head"><div class="stack"><span class="kicker">NWDV, Saison {E(C["saison"])}</span><h1>{E(C["liga"])}</h1></div>{stats}</div></div>
<main id="inhalt" class="wrap liga-layout">
<div class="stack" style="gap:32px;min-width:0">
<section class="card flush" aria-labelledby="tab"><h2 id="tab" class="h-m" style="margin-bottom:10px">Tabelle</h2><div class="scroll-x"><table class="tbl full"><thead><tr><th>Pl.</th><th>Team</th><th class="r">Sp.</th><th class="r">S</th><th class="r">U</th><th class="r">N</th><th class="r">Sets</th><th class="r">Diff.</th><th class="r">Pkt.</th></tr></thead><tbody>{table_rows(T, team_id)}</tbody></table></div></section>
<section class="card flush" aria-labelledby="plan"><h2 id="plan" class="h-m" style="margin-bottom:10px">Spielplan und Ergebnisse</h2><div class="scroll-x"><table class="tbl sched"><tbody>{"".join(sched)}</tbody></table></div></section>
</div>
<aside class="stack" style="gap:24px">
<section class="card"><h2 class="h-card">Meiste 180er</h2><ul class="leaders">{leaders("HS", lambda p: -(p["count"] or 0), lambda p: p["count"])}</ul></section>
<section class="card"><h2 class="h-card">Höchste Finishes</h2><ul class="leaders">{leaders("HF", lambda p: -(p["value"] or 0), lambda p: p["value"])}</ul></section>
<p class="note">Alle Ergebnisse kommen aus dem Spielbetrieb des NWDV bei 3K Darts und werden automatisch aktualisiert. Stand {BUILT:%d.%m.%Y}.</p>
</aside>
</main>'''
    write("liga/index.html", page(C, path="/liga/", title=f'{C["liga"]}: Tabelle und Spielplan – {C["name"]}',
                                  desc=f'Tabelle, Spielplan und Ergebnisse des {C["name"]} in der {C["liga"]} des NWDV, Saison {C["saison"]}.',
                                  body=liga_body, active="liga", jsonld=[org_ld(C)] + events_ld(C, upcoming)))

    # Mannschaft
    team_body = f'''<div class="dark">{{{{HEADER}}}}
<div class="wrap page-head"><div class="stack"><span class="kicker">{E(C["liga"])}, Saison {E(C["saison"])}</span><h1>Unsere Mannschaft</h1>
<p>{len(members)} aktive Mitglieder, eine Mannschaft in der {E(C["liga"])}. Gespielt wird samstags, zu Hause im {E(sp["name"])}.</p></div></div></div>
<main id="inhalt" class="wrap" style="padding-top:56px;padding-bottom:88px">
<h2 class="h-m" style="margin-bottom:24px">Aktive Mitglieder</h2>
<ul class="team-grid">{"".join(player_card(p, i) for i, p in enumerate(members))}</ul>
</main>'''
    write("mannschaft/index.html", page(C, path="/mannschaft/", title=f'Mannschaft – {C["name"]}',
                                        desc=f'Die aktiven Mitglieder des {C["name"]}, Steeldart in Duisburg-{sp["stadtteil"]}.',
                                        body=team_body, active="mannschaft", jsonld=[org_ld(C)]))

    # Aktuelles
    NEWS = news_list(C, played, T, team_id)
    akt_body = f'''<div class="dark">{{{{HEADER}}}}
<div class="wrap page-head"><div class="stack"><span class="kicker">Spielberichte und Vereinsnews</span><h1>Aktuelles</h1></div></div></div>
<main id="inhalt" class="wrap" style="padding-top:56px;padding-bottom:88px">
<ul class="news-grid list">{"".join(news_card(n, i) for i, n in enumerate(NEWS)) or "<li>Noch keine Beiträge.</li>"}</ul>
</main>'''
    write("aktuelles/index.html", page(C, path="/aktuelles/", title=f'Aktuelles – {C["name"]}',
                                       desc=f'Spielberichte und Neuigkeiten vom {C["name"]} aus Duisburg.', body=akt_body, active="aktuelles"))

    # Impressum
    I = C["impressum"]
    imp_body = f'''<div class="dark">{{{{HEADER}}}}<div class="wrap page-head"><h1>Impressum</h1></div></div>
<main id="inhalt" class="wrap prose">
<h2>Angaben gemäß § 5 DDG</h2>
<p>{E(C["name"])}<br>{todo(I.get("vereinsanschrift"), "Vereinsanschrift: Straße, PLZ, Ort")}</p>
<h2>Vertreten durch</h2>
<p>{todo(I.get("vertreten_durch"), "Vorstand nach § 26 BGB, Vor- und Nachname mit Funktion")}</p>
<h2>Registereintrag</h2>
<p>Eingetragen im Vereinsregister.<br>Registergericht: {todo(I.get("registergericht"), "Amtsgericht")}<br>Registernummer: {todo(I.get("registernummer"), "VR-Nummer")}</p>
<h2>Kontakt</h2>
<p>E-Mail: {mail_link(C)}{"<br>Telefon: " + E(I["telefon"]) if I.get("telefon") else ""}</p>
<h2>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h2>
<p>{todo(I.get("verantwortlich"), "Name und Anschrift einer verantwortlichen Person")}</p>
<h2>Ergebnisse und Tabellen</h2>
<p>Spielplan, Ergebnisse, Tabelle und Bestleistungen stammen aus dem Spielbetrieb des NWDV bei 3K Darts.</p>
</main>'''
    write("impressum/index.html", page(C, path="/impressum/", title=f'Impressum – {C["name"]}', desc=f'Impressum des {C["name"]}.', body=imp_body))

    # Datenschutz
    ds_body = f'''<div class="dark">{{{{HEADER}}}}<div class="wrap page-head"><h1>Datenschutz</h1></div></div>
<main id="inhalt" class="wrap prose">
<h2>Verantwortlich</h2>
<p>{E(C["name"])}, {todo(I.get("vereinsanschrift"), "Vereinsanschrift")}, vertreten durch {todo(I.get("vertreten_durch"), "Vorstand")}. E-Mail: {mail_link(C)}</p>
<h2>Hosting</h2>
<p>Diese Website wird bei GitHub Pages (GitHub Inc., USA) gehostet. Beim Aufruf verarbeitet GitHub technisch notwendige Daten wie IP-Adresse, Zeitpunkt und aufgerufene Seite, um die Seite auszuliefern und die Sicherheit zu gewährleisten. Rechtsgrundlage ist unser berechtigtes Interesse an einer sicheren und zuverlässigen Bereitstellung (Art. 6 Abs. 1 lit. f DSGVO). GitHub ist unter dem EU-US Data Privacy Framework zertifiziert.</p>
<h2>Keine Cookies, kein Tracking</h2>
<p>Wir setzen keine Cookies, keine Analyse- oder Werbedienste und binden keine Inhalte von Drittanbietern ein. Schriften und Bilder werden direkt von dieser Website geladen. Spielplan und Tabelle werden beim Erstellen der Seite übernommen, dein Browser ruft dafür keine fremden Server auf.</p>
<h2>Kontakt per E-Mail</h2>
<p>Wenn du uns schreibst, verwenden wir deine Angaben nur, um deine Anfrage zu beantworten, und löschen sie, wenn sie nicht mehr gebraucht werden (Art. 6 Abs. 1 lit. b und f DSGVO).</p>
<h2>Fotos und Namen der Mitglieder</h2>
<p>Fotos und Namen unserer Mitglieder zeigen wir nur mit deren Einwilligung (Art. 6 Abs. 1 lit. a DSGVO). Die Einwilligung kann jederzeit mit Wirkung für die Zukunft widerrufen werden.</p>
<h2>Mitglieder-Login</h2>
<p>Der Mitglieder-Login führt in die Vereins-App für unsere Mitglieder. Für die App gelten eigene Datenschutzhinweise, die dort angezeigt werden.</p>
<h2>Deine Rechte</h2>
<p>Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch sowie das Recht, dich bei einer Datenschutz-Aufsichtsbehörde zu beschweren, in Nordrhein-Westfalen bei der Landesbeauftragten für Datenschutz und Informationsfreiheit NRW.</p>
<p class="note">Stand: {MONATE[BUILT.month - 1]} {BUILT:%Y}</p>
</main>'''
    write("datenschutz/index.html", page(C, path="/datenschutz/", title=f'Datenschutz – {C["name"]}', desc=f'Datenschutzerklärung des {C["name"]}.', body=ds_body))

    nf_body = f'''<div class="dark">{{{{HEADER}}}}<main id="inhalt" class="wrap page-head" style="padding-bottom:120px"><div class="stack"><span class="kicker">Fehler 404</span><h1>Daneben geworfen.</h1><p>Diese Seite gibt es nicht. Zurück zur <a href="/" style="color:#fff">Startseite</a> oder direkt zu <a href="/liga/" style="color:#fff">Spielplan und Tabelle</a>.</p></div></main></div>'''
    write("404.html", page(C, path="/404.html", title=f'Seite nicht gefunden – {C["name"]}', desc="Diese Seite gibt es nicht.", body=nf_body))

    pages = ["/", "/aktuelles/", "/liga/", "/mannschaft/", "/impressum/", "/datenschutz/"]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f'<url><loc>{C["domain"]}{p}</loc><lastmod>{BUILT:%Y-%m-%d}</lastmod></url>\n' for p in pages) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {C['domain']}/sitemap.xml\n")
    write("CNAME", C["domain"].split("//")[1] + "\n")


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, "utf-8")


def make_og(C):
    """Vorschaubild für WhatsApp & Co. (1200×630), nur wenn Pillow vorhanden ist."""
    target = ROOT / "assets/img/og.jpg"
    if target.exists():
        return
    try:
        from PIL import Image
    except ImportError:
        WARN.append("assets/img/og.jpg fehlt (Pillow nicht installiert)")
        return
    bg = Image.open(ROOT / "assets/img/hero-1920.jpg").convert("RGB")
    w, h = bg.size
    bg = bg.crop((0, (h - w * 630 // 1200) // 2, w, (h - w * 630 // 1200) // 2 + w * 630 // 1200)).resize((1200, 630))
    shade = Image.new("RGB", bg.size, (14, 15, 18))
    bg = Image.blend(bg, shade, 0.35)
    crest = Image.open(ROOT / "assets/img/crest-240.png").convert("RGBA")
    crest.thumbnail((300, 360))
    bg.paste(crest, (90, (630 - crest.size[1]) // 2), crest)
    bg.save(target, quality=85)


if __name__ == "__main__":
    offline = "--offline" in sys.argv
    NOW = dt.datetime.now(TZ)
    BUILT = NOW
    VERSION = NOW.strftime("%Y%m%d%H%M")
    C = json.loads((ROOT / "data/club.json").read_text("utf-8"))
    TEAM = json.loads((ROOT / "data/team.json").read_text("utf-8"))
    D, source = load_league(offline)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    make_og(C)
    shutil.copytree(ROOT / "assets", OUT / "assets", ignore=shutil.ignore_patterns("*.txt"))
    for f in (ROOT / "assets/fonts").glob("*.txt"):
        (OUT / "assets/fonts" / f.name).write_bytes(f.read_bytes())
    build(C, TEAM, D)
    print(f"Fertig: {OUT} (Liga-Daten: {source})")
    seen = set()
    for w in WARN:
        if w not in seen:
            seen.add(w)
            print("  Hinweis:", w)
