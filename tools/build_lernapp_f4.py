#!/usr/bin/env python3
"""Erzeugt die Lern-App fürs Handy (lernapp/) zur Märchenreihe, Fassung 4.

Vorbild: tools/build_lernapp.py im Repo d5ur2-zootiere (gleiche Vorlage, gleiche Prüfungen).
Eine HTML-Datei mit allen Inhalten, Schrift und Bild (offline nutzbar), dazu Manifest,
Service Worker und Icons für „Zum Startbildschirm“.

Quellen: app-eigene Texte und Übungen aus inhalt/f4/lernapp.json; Lesetexte aus
inhalt/texte.json mit den Stopps aus inhalt/f4/lesestrang.json; Strategiekarten,
Märchen-Check, Projekte und Förder-Merkkarten aus den übrigen F4-Dateien.

Prüft vor dem Schreiben: Sperrliste und Textstellen aus der Klassenarbeit und den
Gelingensnachweisen (GN1, GN2) dürfen nicht vorkommen, Kiosk-Lösungen nicht in
app-eigenen Texten; Stimmigkeit der Übungen. Danach Browsertest bei 390 × 844
(Playwright): kein seitliches Scrollen, Tippflächen, keine Netzanfragen, jede Übung
lösbar (normal und einfach), Spiele, Speichern, offline nach dem ersten Laden.

Aufruf: python3 tools/build_lernapp_f4.py                 (erzeugen und prüfen)
        python3 tools/build_lernapp_f4.py --ohne-test
        python3 tools/build_lernapp_f4.py --bilder=ausgabe/f4/lernapp   (Screenshots)
"""
import base64
import hashlib
import io
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "lernapp"
VORLAGE = ROOT / "tools" / "vorlagen" / "lernapp_vorlage.html"
MARK = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")
# Texte aus Klassenarbeit und Gelingensnachweisen: keine Stelle darf in der App stehen
GESPERRT = ["goldene-gans", "weisse-schlange", "drei-federn", "laemmchen", "suesser-brei", "gn1a", "gn1b", "drei-brueder", "drei-faule"]


def j(name):
    return json.loads((ROOT / "inhalt" / name).read_text(encoding="utf-8"))


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def font_css() -> str:
    out = []
    for weight, style in [(400, "normal"), (700, "normal"), (400, "italic")]:
        f = ROOT / "assets" / "fonts" / f"andika-latin-{weight}-{style}.woff2"
        out.append("@font-face{font-family:'Andika';font-weight:%d;font-style:%s;font-display:swap;"
                   "src:url(data:font/woff2;base64,%s) format('woff2');}" % (weight, style, b64(f.read_bytes())))
    for weight in (400, 700):
        f = ROOT / "assets" / "fonts" / f"andika-latin-ext-{weight}-normal.woff2"
        out.append("@font-face{font-family:'Andika';font-weight:%d;font-style:normal;font-display:swap;unicode-range:U+0100-024F,U+1E00-1EFF;"
                   "src:url(data:font/woff2;base64,%s) format('woff2');}" % (weight, b64(f.read_bytes())))
        f = ROOT / "assets" / "fonts" / f"andika-cyrillic-{weight}-normal.woff2"
        out.append("@font-face{font-family:'Andika';font-weight:%d;font-style:normal;font-display:swap;unicode-range:U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116;"
                   "src:url(data:font/woff2;base64,%s) format('woff2');}" % (weight, b64(f.read_bytes())))
    f = ROOT / "assets" / "fonts" / "noto-sans-arabic-arabic-400-normal.woff2"
    out.append("@font-face{font-family:'Noto Sans Arabic';font-weight:400;font-style:normal;font-display:swap;"
               "src:url(data:font/woff2;base64,%s) format('woff2');}" % b64(f.read_bytes()))
    return "\n".join(out)


# ------------------------------------------------------------------ Bilder
def bilder(data: dict) -> dict:
    from PIL import Image
    quellen = json.loads((ROOT / "assets/bilder/quellen.json").read_text(encoding="utf-8"))
    out = {}
    for t in data["lesen"]["texte"]:
        key = t.get("bild")
        if not key:
            continue
        im = Image.open(ROOT / quellen[key]["datei"]).convert("L")
        im.thumbnail((640, 640))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80, progressive=True)
        out[key] = {"src": "data:image/jpeg;base64," + b64(buf.getvalue()),
                    "alt": "Zeichnung zu „%s“" % t["titel"], "cred": "Zeichnung: " + quellen[key]["nachweis"]}
    return out


# ------------------------------------------------------------------ Daten
def mische_optionen(uebungen):
    """Antworten mit eigener Optionsliste stehen in der Datei richtig an Stelle 0; hier fest gemischt."""
    for u in uebungen:
        if u["typ"] != "auswahl":
            continue
        for it in u["items"]:
            if "optionen" in it:
                rnd = random.Random(hashlib.sha1((u["id"] + it["text"]).encode()).hexdigest())
                richtig = it["optionen"][it["richtig"]]
                opts = it["optionen"][:]
                while True:
                    rnd.shuffle(opts)
                    if len(opts) < 2 or opts.index(richtig) != 0 or rnd.random() < .3:
                        break
                it["optionen"], it["richtig"] = opts, opts.index(richtig)


def lesetexte(app, texte, strat_titel):
    lese = j("f4/lesestrang.json")
    out = []
    for w in lese["wochen"]:
        if w["text"] in app["lesen"]["ausnahmen"]:
            continue
        t = texte[w["text"]]
        absaetze = [{"text": a["absatz"], "stopps": []} if "absatz" in a else {"text": "\n".join(a["vers"]), "vers": True, "stopps": []} for a in t["text"]]
        for st in w["stopps"]:
            treffer = [a for a in absaetze if st["nach"] in a["text"]]
            if len(treffer) != 1:
                raise SystemExit(f"Lesestrang {w['text']}: Stopp „{st['nach']}“ {len(treffer)}-mal gefunden")
            treffer[0]["stopps"].append({"symbol": st["symbol"], "frage": st["frage"]})
        out.append({"id": t["id"], "titel": t["titel"], "kurz": "Du übst: %s" % ", ".join(strat_titel[s] for s in w["strategien"]),
                    "absaetze": absaetze, "stopps": [s["frage"] for s in w["stopps"]], "abschluss": w.get("abschluss", ""),
                    "woerter": [[f["stelle"], f["erklaerung"]] for f in t.get("fussnoten", [])],
                    "quelle": t["quelle"].replace("nach den Brüdern Grimm", "Nach den Brüdern Grimm") + ".",
                    "vollstaendig": t.get("vollstaendig", False), "bild": t.get("bild")})
    return out


def daten() -> dict:
    app = j("f4/lernapp.json")
    texte = {t["id"]: t for t in j("texte.json")["texte"]}
    e = {1: j("f4/etappe1.json"), 2: j("f4/etappe2.json")}
    strat = [k for k in j("f4/strategien.json")["karten"] if k["id"] != "zeit"]  # F4 hat keine Zeitvorgabe
    strat_titel = {k["id"]: k["titel"] for k in strat}
    check = j("f4/maerchen_check.json")
    na = j("f4/nach_der_abgabe.json")
    ka = j("f4/klassenarbeit.json")
    karten = j("f4/spiele.json")["karten"]
    mische_optionen(app["uebungen"])

    wissen_et = []
    for w in app["wissen"]["etappen"]:
        c = e[w["etappe"]]
        wissen_et.append({"etappe": w["etappe"], "titel": c["titel"], "ziel": c["ziel"], "abschnitte": [dict(a, bild=None) for a in w["abschnitte"]],
                          "abschluss": w["abschluss"], "merkkarte_einfach": {"titel": "Merkkarte %dF" % w["etappe"], "punkte": c["foerder"]["merkkarte"]}})

    W = app["weg"]
    weg = [W["lesen"]]
    for n in (1, 2):
        c, fc = e[n], e[n]["foerder"]
        pf = ["Input %d gehört oder Merkkarte %dF gelesen" % (n, n)] + ["Blatt %s · %s" % (b["nr"], b["titel"]) for b in fc["blaetter"]]
        pf.append(fc["nachweis"]["titel"] if fc.get("nachweis") else "Gelingensnachweis %d" % n)
        weg.append({"id": "e%d" % n, "titel": "Etappe %d · %s" % (n, c["titel"]), "text": W["etappe_text"],
                    "punkte": W["e%d" % n]["punkte"], "punkte_einfach": pf, "wissen": "e%d" % n, "ueben": n})
    projekte = {p["nr"]: p["titel"] for p in na["projekte"]}
    for s in W["stationen"]:
        s = json.loads(json.dumps(s).replace("{abgabe}", ka["abgabe"]))
        for pk in s["punkte"]:
            m = re.match(r"(P\d) · (.+)", pk)
            if m and projekte.get(m.group(1)) != m.group(2):
                raise SystemExit(f"Lernapp: Projekttitel passt nicht zu nach_der_abgabe.json: {pk}")
        weg.append(s)

    checkliste = [{"titel": "%s · %s" % (p["k"], p["name"]), "teile": [{"titel": f, "text": ""} for f in p["fragen"]]}
                  for p in check["punkte"] + [app["wissen"]["check_zusatz"]]]
    v = app["wissen"]["verben"]
    woerter = {"titel": v["titel"], "hinweis": v["hinweis"], "tabelle": {"zeilen": [["Grundform", "Präteritum"]] + v["zeilen"]},
               "listen": v["listen"], "achtung": v["achtung"]}

    lesen = dict(app["lesen"], texte=lesetexte(app, texte, strat_titel))

    beispiele = {}
    for u in app["uebungen"]:
        if u["typ"] != "beispiel":
            continue
        q = u["quelle"]
        b = app["beispiele"][q]
        if "schritte" in b:
            beispiele[q] = {"id": q, "schritte": b["schritte"]}
            continue
        t = texte[q]
        schritte = [{"titel": "Den Anfang lesen", "bloecke": [{"art": "text", "titel": t["titel"], "text": "\n\n".join(a.get("absatz") or "\n".join(a["vers"]) for a in t["text"])},
                                                             {"art": "text", "titel": "", "text": "*%s. Schwierige Wörter erklärt dir **Wissen → Märchen lesen**.*" % lesen_quelle(t)}]}]
        for titel, frage, antwort in b["fragen"]:
            if schritte[-1]["titel"] != titel:
                schritte.append({"titel": titel, "bloecke": []})
            schritte[-1]["bloecke"].append({"art": "frage", "text": frage, "antwort": antwort})
        schritte.append({"titel": "Dein Plan: D – D – A – A", "bloecke": [
            {"art": "text", "titel": "Erst du", "text": "Plane zuerst selbst auf einem Zettel, in Stichwörtern. Vergleiche dann Teil für Teil. Dein Plan darf anders sein."},
            {"art": "plan", "teile": b["plan"]}]})
        beispiele[q] = {"id": q, "schritte": schritte}

    spiele = app["spiele"]
    spiele["wuerfel"]["karten"] = karten

    nachweise = ["Märchentexte: nach den Brüdern Grimm (Kinder- und Hausmärchen), für Jahrgang 5 bearbeitet. Übungsmärchen in Übungen und Training: für diese App ausgedacht."]
    quellen = json.loads((ROOT / "assets/bilder/quellen.json").read_text(encoding="utf-8"))
    for t in lesen["texte"]:
        if t.get("bild"):
            nachweise.append("Zeichnung „%s“: %s." % (t["titel"], quellen[t["bild"]]["nachweis"]))

    return {
        "app": app["app"], "start": app["start"], "elterninfo": app["elterninfo"], "stand": date.today().strftime("%d.%m.%Y"),
        "weg": weg,
        "wissen": {"etappen": wissen_et, "strategien": strat, "strategien_intro": app["wissen"]["strategien_intro"],
                   "checkliste": checkliste, "check_intro": app["wissen"]["check_intro"], "woerter": woerter, "nogo": app["wissen"]["nogo"]},
        "lesen": lesen,
        "uebungen": app["uebungen"], "detektiv_rueckmeldung": app["detektiv_rueckmeldung"],
        "etappen_namen": app["etappen_namen"], "etappen_zusatz": app["etappen_zusatz"],
        "interviews": app["detektiv_texte"], "beispiele": beispiele,
        "einfach": app["einfach"], "raetsel": app["raetsel"], "zuhause": app["zuhause"], "start_hinweis": app["start_hinweis"],
        "spiele": spiele, "nachweise": nachweise,
    }


def lesen_quelle(t):
    return t["quelle"][0].upper() + t["quelle"][1:]


# ------------------------------------------------------------------ Prüfungen
def saetze(text, minlen):
    text = re.sub(r"\{Z:[^}]*\}", "", MARK.sub(r"\1", text))
    return [s.strip(" „“\"–") for s in re.split(r"(?<=[.!?“])\s+|\n", text) if len(s.strip(" „“\"–")) >= minlen]


def pruefe_inhalt(data: dict):
    fehler = []
    text = json.dumps(data, ensure_ascii=False)
    app = j("f4/lernapp.json")
    eigen = json.dumps({k: app[k] for k in ("uebungen", "beispiele", "detektiv_texte", "wissen", "raetsel", "spiele", "zuhause")}, ensure_ascii=False)

    # 1 Sperrliste: Namen und Begriffe aus Klassenarbeit und Gelingensnachweisen
    for w in app["sperrliste"]:
        if re.search(r"(?<![\wäöüß])" + re.escape(w) + r"(?![\wäöüß])", text):
            fehler.append(f"Sperrwort in der App: {w}")

    # 2 Texte der Klassenarbeit und der Gelingensnachweise: kein Satz darf vorkommen
    texte = {t["id"]: t for t in j("texte.json")["texte"]}
    for tid in GESPERRT:
        for a in texte[tid]["text"]:
            for s in saetze(a.get("absatz") or " ".join(a["vers"]), 25):
                if s in text:
                    fehler.append(f"Prüfungs-/GN-Text ({tid}) in der App: {s[:50]}")
    for f in ("f4/klassenarbeit.json", "f4/gn1_digital.json"):
        for s in saetze(json.dumps(j(f), ensure_ascii=False).replace("\\n", "\n").replace("\\\"", "\""), 30):
            if s in eigen:
                fehler.append(f"Satz aus {f} in eigenen App-Texten: {s[:50]}")
    for n in (1, 2):
        nw = json.dumps(j(f"f4/etappe{n}.json")["nachweis"], ensure_ascii=False).replace("\\n", "\n")
        for s in saetze(nw, 30):
            if s in eigen:
                fehler.append(f"GN{n}-Satz in eigenen App-Texten: {s[:50]}")

    # 3 Kiosk-Lösungen
    for nr, k in j("f4/kiosk.json")["blaetter"].items():
        for feld in ("solution", "extra"):
            for s in saetze(k.get(feld, ""), 30):
                if s in eigen:
                    fehler.append(f"Kiosk-Lösung Blatt {nr} in der App: {s[:50]}")

    # 4 Stimmigkeit der Übungen
    ids = set()
    for u in data["uebungen"]:
        if u["id"] in ids:
            fehler.append(f"Übungs-ID doppelt: {u['id']}")
        ids.add(u["id"])
        if str(u["etappe"]) not in data["etappen_namen"]:
            fehler.append(f"{u['id']}: unbekannte Etappe {u['etappe']}")
        if u["typ"] == "auswahl":
            for it in u["items"]:
                if "optionen" in it:
                    if not (0 <= it["richtig"] < len(it["optionen"])) or len(set(it["optionen"])) != len(it["optionen"]):
                        fehler.append(f"{u['id']}: Antworten prüfen: {it['text'][:40]}")
                elif it["richtig"] not in [o[0] for o in u["optionen"]]:
                    fehler.append(f"{u['id']}: unbekannte Antwort {it['richtig']}")
        elif u["typ"] == "detektiv":
            for key in ("interview", "interview_einfach"):
                iv = data["interviews"][u[key]]
                ks = [k for _q, a in iv["paare"] for _s, k in MARK.findall(a)]
                for k in set(ks):
                    if k not in u["kuerzel"] or k not in {o[0] for o in u["optionen"]} or k not in data["detektiv_rueckmeldung"]:
                        fehler.append(f"{u['id']}: Kürzel {k} ohne Option oder Rückmeldung")
                if key == "interview" and len(ks) < 8:
                    fehler.append(f"{u['id']}: zu wenige Stellen")
        elif u["typ"] == "fehlerjagd":
            for it in u["items"]:
                if len(it["falsch"].split()) != len(it["richtig"].split()):
                    fehler.append(f"{u['id']}: Wortzahl falsch/richtig verschieden: {it['falsch']}")
        elif u["typ"] == "quiz":
            titel = {a["titel"] for e in data["wissen"]["etappen"] if e["etappe"] == u["etappe"] for a in e["abschnitte"]}
            fr = [f["frage"] for f in u["fragen"]]
            if len(set(fr)) != len(fr) or len(fr) < u["pro_runde"]:
                fehler.append(f"{u['id']}: Fragen doppelt oder zu wenige")
            for f in u["fragen"]:
                if f["thema"] not in titel:
                    fehler.append(f"{u['id']}: Thema „{f['thema']}“ ist kein Wissen-Abschnitt")
                if f["richtig"] != 0 or len(set(f["optionen"])) != len(f["optionen"]) or len(f["optionen"]) < 3:
                    fehler.append(f"{u['id']}: Antworten prüfen: {f['frage'][:40]}")
        elif u["typ"] == "beispiel":
            if u["quelle"] not in data["beispiele"] or not u.get("fertig"):
                fehler.append(f"{u['id']}: Beispiel oder Abschlusstext fehlt")
        elif u["typ"] != "saetze":
            fehler.append(f"{u['id']}: unbekannter Typ {u['typ']}")
    # Lesen: Symbole bekannt
    for t in data["lesen"]["texte"]:
        for a in t["absaetze"]:
            for st in a["stopps"]:
                if st["symbol"] not in data["lesen"]["symbole"]:
                    fehler.append(f"Lesen {t['id']}: Symbol {st['symbol']} ohne Namen")
    # Elterninfo
    sp = data["elterninfo"]["sprachen"]
    if sp[0]["code"] != "de":
        fehler.append("Elterninfo: Deutsch muss die erste Sprache sein")
    for x in sp:
        if len(x["absaetze"]) not in (len(sp[0]["absaetze"]), len(sp[0]["absaetze"]) + 1):
            fehler.append(f"Elterninfo {x['code']}: Zahl der Absätze passt nicht zu Deutsch")
        if not any(k in x["absaetze"][-1] for k in ("KI", "AI", "IA", "ШІ", "YZ", "الذكاء الاصطناعي")):
            fehler.append(f"Elterninfo {x['code']}: KI-Hinweis fehlt am Ende")
        if (x["code"] != "de") != bool(x.get("hinweis_uebersetzung")):
            fehler.append(f"Elterninfo {x['code']}: Hinweis auf KI-Übersetzung fehlt oder ist zu viel")
    # Spiele
    s_ = data["spiele"]
    for silben, _h in s_["silben"]["woerter"]:
        if not all(re.fullmatch(r"[A-Za-zÄÖÜäöüß]+", x) for x in silben) or len(silben) < 2:
            fehler.append(f"Silbenrätsel: ungültige Silben {silben}")
    if len({"".join(x) for x, _ in s_["silben"]["woerter"]}) != len(s_["silben"]["woerter"]):
        fehler.append("Silbenrätsel: Wort doppelt")
    for w in s_["suchsel"]["woerter"]:
        if not re.fullmatch(r"[A-ZÄÖÜ]+", w) or len(w) > s_["suchsel"]["groesse"]:
            fehler.append(f"Wörtersuche: Wort passt nicht ins Gitter: {w}")
    if len(data["raetsel"]["woerter"]) < s_["memory"]["paare"]:
        fehler.append("Memory: zu wenige Wortpaare")
    namen = [t["name"] for t in s_["werbinich"]["figuren"]]
    if len(namen) < 4 or len(set(namen)) != len(namen):
        fehler.append("Wer bin ich?: mindestens vier verschiedene Figuren nötig")
    for t in s_["werbinich"]["figuren"]:
        if len(t["hinweise"]) != 4 or any(h[0] not in s_["werbinich"]["arten"] for h in t["hinweise"]):
            fehler.append(f"Wer bin ich? {t['name']}: vier Hinweise mit bekannter Art")
    for g in s_["liste"]:
        if g["id"] not in ("buchstaben", "silben", "memory", "suchsel", "werbinich", "wuerfel"):
            fehler.append(f"Spiele: unbekanntes Spiel {g['id']}")
    for a in ("figuren", "orte", "gegenstaende", "merkmale"):
        if len(s_["wuerfel"]["karten"].get(a, [])) < 5:
            fehler.append(f"Märchenwürfel: zu wenige Karten {a}")
    for w, _h in data["raetsel"]["woerter"]:
        if not re.fullmatch(r"[A-Za-zÄÖÜäöü]+", w):
            fehler.append(f"Rätselwort mit Sonderzeichen: {w}")
    if fehler:
        raise SystemExit("Lernapp – Inhaltsprüfung fehlgeschlagen:\n  " + "\n  ".join(fehler))
    print("ok: Inhaltsprüfung (Sperrliste, Klassenarbeit/GN-Texte, Kiosk-Lösungen, Übungen, Lesestopps, Spiele, Elterninfo)")


# ------------------------------------------------------------------ Ausgabe
MANIFEST = {
    "name": "Märchen",
    "short_name": "Märchen",
    "description": "Lernbegleiter zur Deutsch-Reihe Märchen, Jahrgang 5",
    "lang": "de",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#F7F3E8",
    "theme_color": "#23453C",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}

SW = """/* Service Worker der Lern-App: speichert die App für die Offline-Nutzung. */
const CACHE = "maerchen-lernapp-%s";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put("./index.html", copy)); return r; }).catch(() => caches.match("./index.html")));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
"""

ICON_HTML = """<!doctype html><html><head><style>%s
html,body{margin:0}
.i{width:512px;height:512px;background:#23453C;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:Andika;color:#fff}
.i svg{width:190px;height:150px}
.i span{display:block;width:220px;height:22px;border-radius:11px;background:#B23A48;margin-top:30px}
.i em{font-style:normal;font-size:60px;margin-top:22px;color:#D3E3DD}
</style></head><body><div class="i">
<svg viewBox="0 0 120 96" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"><path d="M10 80V30l25 22 25-40 25 40 25-22v50z"/><circle cx="60" cy="12" r="1" fill="#fff"/></svg>
<span></span><em>Märchen</em></div></body></html>"""


def icons(fonts: str):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 512, "height": 512})
        pg.set_content(ICON_HTML % fonts)
        pg.wait_for_timeout(200)
        png = pg.screenshot()
        br.close()
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im.save(OUT / "icon-512.png")
    im.resize((192, 192), Image.LANCZOS).save(OUT / "icon-192.png")


def schreiben(data: dict):
    OUT.mkdir(exist_ok=True)
    fonts = font_css()
    html = VORLAGE.read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    imgs = json.dumps(bilder(data), ensure_ascii=False, separators=(",", ":"))
    html = html.replace("__FONTS__", fonts).replace("__DATA__", payload).replace("__IMAGES__", imgs)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    (OUT / "manifest.webmanifest").write_text(json.dumps(MANIFEST, ensure_ascii=False, indent=2), encoding="utf-8")
    version = hashlib.sha1(html.encode("utf-8")).hexdigest()[:10]
    (OUT / "sw.js").write_text(SW % version, encoding="utf-8")
    icons(fonts)
    kb = (OUT / "index.html").stat().st_size / 1024
    print(f"ok: lernapp/index.html ({kb:.0f} KB), manifest, sw.js (Version {version}), Icons")


# ------------------------------------------------------------------ Browsertest
def browsertest(data: dict, shots: Path | None = None):
    import http.server
    import socketserver
    import threading
    from functools import partial
    from playwright.sync_api import sync_playwright

    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/"
    fehler, fremd = [], []

    def shot(pg, name):
        if shots:
            pg.screenshot(path=str(shots / f"{name}.png"), full_page=True)

    def overflow(pg, wo):
        w = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        if w[0] > w[1]:
            fehler.append(f"{wo}: seitliches Scrollen ({w[0]} > {w[1]})")
        klein = pg.evaluate("""() => [...document.querySelectorAll('main button, main a, main input, nav a')]
            .filter(e => e.offsetParent && !e.classList.contains('seg'))
            .map(e => { const t = e.type === 'checkbox' ? e.closest('label').getBoundingClientRect() : e.getBoundingClientRect();
                        return [t.width, t.height, (e.innerText || e.getAttribute('aria-label') || e.type).slice(0, 30)]; })
            .filter(x => x[0] < 44 || x[1] < 44)""")
        for k in klein[:5]:
            fehler.append(f"{wo}: Tippfläche zu klein {k[0]:.0f}×{k[1]:.0f} ({k[2]})")

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="de-DE")
        ctx.on("request", lambda r: fremd.append(r.url) if not r.url.startswith(base) and not r.url.startswith("data:") else None)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base)
        pg.locator("#popup").wait_for(state="visible", timeout=3000)
        if "Schultasche" not in pg.inner_text("#popup"):
            fehler.append("Hinweis beim Öffnen: Text fehlt")
        shot(pg, "popup")
        pg.locator("#popOk").click()
        pg.evaluate("navigator.serviceWorker.ready")
        pg.wait_for_timeout(300)

        lese_ids = [t["id"] for t in data["lesen"]["texte"]]
        for tab in ["weg", "wissen/e1", "wissen/e2", "wissen/lesen"] + ["wissen/lesen/" + i for i in lese_ids] + [
                "wissen/nogo", "wissen/strategien", "wissen/pruefen", "wissen/woerter", "ueben", "raetsel", "raetsel/buchstaben", "raetsel/silben",
                "raetsel/memory", "raetsel/suchsel", "raetsel/werbinich", "raetsel/wuerfel", "zuhause", "info"]:
            geh(pg, base + "#/" + tab)
            pg.wait_for_timeout(120)
            overflow(pg, tab)
            shot(pg, "tab_" + tab.replace("/", "_"))
        # Wissen: Antworten aufdecken
        geh(pg, base + "#/wissen/e1")
        n = pg.locator("[data-reveal]").count()
        if n != sum(1 for a in data["wissen"]["etappen"][0]["abschnitte"] for b in a["bloecke"] if b[0] == "Gesicherte Antwort"):
            fehler.append("Wissen: Zahl der Antwort-Knöpfe stimmt nicht")
        pg.locator("[data-reveal]").first.click()
        # Lesen: Stopps, Wörterhilfe, Speichern
        t0 = data["lesen"]["texte"][0]
        geh(pg, base + "#/wissen/lesen/" + t0["id"])
        if pg.locator(".stopp input[data-lk]").count() != len(t0["stopps"]):
            fehler.append("Lesen: Zahl der Stopps stimmt nicht")
        if pg.locator(".absatz").count() != len(t0["absaetze"]):
            fehler.append("Lesen: Zahl der Absätze stimmt nicht")
        pg.locator(".stopp input[data-lk]").first.check()
        pg.reload()
        weg_mit_hinweis(pg)
        if not pg.locator(".stopp input[data-lk]").first.is_checked():
            fehler.append("Lesen: Stopp-Haken wird nicht gespeichert")
        for t in data["lesen"]["texte"]:
            if not t["vollstaendig"]:
                geh(pg, base + "#/wissen/lesen/" + t["id"])
                if data["lesen"]["anfang_label"].upper() not in pg.inner_text("main").upper():
                    fehler.append(f"Lesen {t['id']}: Hinweis „Anfang“ fehlt")
        # Lernweg: Haken setzen und behalten
        geh(pg, base + "#/weg")
        pg.locator("input[data-k]").first.check()
        pg.reload()
        weg_mit_hinweis(pg)
        pg.wait_for_timeout(200)
        if not pg.locator("input[data-k]").first.is_checked():
            fehler.append("Mein Weg: Haken wird nicht gespeichert")
        if "13.01." not in pg.inner_text("main") and "{abgabe}" in pg.inner_text("main"):
            fehler.append("Mein Weg: Abgabetermin fehlt")

        for u in data["uebungen"]:
            geh(pg, base + "#/ueben/" + u["id"])
            pg.wait_for_timeout(100)
            overflow(pg, u["id"])
            shot(pg, "ex_" + u["id"] + "_start")
            try:
                spiele(pg, u, data)
            except Exception as e:  # noqa: BLE001
                fehler.append(f"{u['id']}: nicht lösbar ({e})")
                continue
            if not pg.locator(".done-card").count():
                fehler.append(f"{u['id']}: Abschluss erscheint nicht")
            shot(pg, "ex_" + u["id"] + "_ende")

        geh(pg, base + "?einfach=1#/weg")
        if "Blatt 1F" not in pg.text_content("main") or "Einfache Fassung" not in pg.inner_text("header"):
            fehler.append("Einfache Fassung: Lernweg ohne F-Blätter oder ohne Kennzeichnung")
        shot(pg, "einfach_weg")
        geh(pg, base + "#/wissen/e1")
        if not pg.locator("details.mehr").count():
            fehler.append("Einfache Fassung: Merkkarte F fehlt")
        shot(pg, "einfach_wissen")
        for u in data["uebungen"]:
            geh(pg, base + "#/ueben/" + u["id"])
            pg.wait_for_timeout(80)
            try:
                spiele(pg, u, data, einfach=True)
            except Exception as e:  # noqa: BLE001
                fehler.append(f"{u['id']} (einfach): nicht lösbar ({e})")
                continue
            if not pg.locator(".done-card").count():
                fehler.append(f"{u['id']} (einfach): Abschluss erscheint nicht")
            if u["id"] in ("e1-detektiv", "e1-quiz"):
                shot(pg, "einfach_" + u["id"])
        geh(pg, base + "?einfach=0#/info")
        if pg.locator("#einfach").is_checked():
            fehler.append("Einfache Fassung: ?einfach=0 schaltet nicht aus")

        spiele_testen(pg, data, fehler, shot)
        geh(pg, base + "#/raetsel/buchstaben")
        for _ in range(2):
            hinweis = pg.locator(".card .label + div").first.inner_text()
            wort = next(w for w, h in data["raetsel"]["woerter"] if h.replace("*", "") == hinweis)
            for ch in wort.upper():
                pg.locator(f".letter:not([disabled]):text-is('{ch}')").first.click()
            if not pg.locator(".fb.ok").count():
                fehler.append(f"Rätsel {wort}: nicht lösbar")
            pg.locator("#next").click()

        geh(pg, base + "#/info")
        for sp in data["elterninfo"]["sprachen"]:
            pg.locator(f"[data-lang='{sp['code']}']").click()
            box = pg.locator(".elterninfo")
            if box.get_attribute("lang") != sp["code"] or len(sp["absaetze"]) + bool(sp.get("hinweis_uebersetzung")) != box.locator("p").count():
                fehler.append(f"Elterninfo {sp['code']}: Text fehlt")
            if box.get_attribute("dir") != ("rtl" if sp.get("rtl") else "ltr"):
                fehler.append(f"Elterninfo {sp['code']}: Schreibrichtung falsch")
            overflow(pg, "info_" + sp["code"])
            shot(pg, "info_" + sp["code"])
        pg.locator("[data-lang='de']").click()

        geh(pg, base + "#/zuhause")
        pg.fill("[data-pf=titel]", "Der goldene Fisch")
        pg.reload()
        weg_mit_hinweis(pg)
        if pg.input_value("[data-pf=titel]") != "Der goldene Fisch":
            fehler.append("Zuhause: Plan wird nicht gespeichert")

        ctx.set_offline(True)
        geh(pg, base + "#/wissen/e2")
        pg.wait_for_timeout(300)
        if "Spannungsbogen" not in pg.inner_text("main"):
            fehler.append("Offline: App lädt nicht")
        ctx.set_offline(False)
        if errs:
            fehler += ["JS-Fehler: " + e for e in errs[:5]]
        br.close()
    srv.shutdown()
    if fremd:
        fehler.append("Netzanfragen nach außen: " + ", ".join(sorted(set(fremd))[:5]))
    if fehler:
        raise SystemExit("Lernapp – Browsertest fehlgeschlagen:\n  " + "\n  ".join(fehler))
    print(f"ok: Browsertest 390×844 ({len(data['uebungen'])} Übungen normal und einfach, 6 Spiele, {len(data['lesen']['texte'])} Lesetexte, Speichern, offline, keine Netzanfragen)")


def spiele_testen(pg, data, fehler, shot):
    sp = data["spiele"]
    root = pg.url.split("#")[0]
    geh(pg, root + "#/raetsel/silben")
    for h in pg.locator("ol.hints li").all_inner_texts():
        silben = next(x for x, hh in sp["silben"]["woerter"] if hh.replace("*", "") == h.strip())
        for sil in silben:
            pg.locator(".pool .tile", has_text=re.compile("^" + re.escape(sil) + "$")).first.click()
        if not pg.locator("#fb .fb.ok").count():
            fehler.append(f"Silbenrätsel {''.join(silben)}: nicht lösbar")
            break
    if not pg.locator("#neu").count():
        fehler.append("Silbenrätsel: Runde endet nicht")
    shot(pg, "spiel_silben")
    geh(pg, root + "#/raetsel/memory")
    pg.locator(".mcard").first.wait_for()
    for k in range(sp["memory"]["paare"]):
        for b in pg.locator(f".mcard[data-pair='{k}']").all():
            b.click()
    pg.locator("#neu").wait_for(timeout=3000)
    shot(pg, "spiel_memory")
    geh(pg, root + "#/raetsel/suchsel")
    n = sp["suchsel"]["groesse"]
    zellen = pg.locator(".scell").all_inner_texts()
    g = [zellen[r * n:(r + 1) * n] for r in range(n)]
    for w in pg.locator("#wlist span").evaluate_all("els => els.map(e => e.dataset.word)"):
        L = len(w)
        ziel = None
        for r in range(n):
            for c in range(n):
                if c + L <= n and "".join(g[r][c:c + L]) == w:
                    ziel = ((r, c), (r, c + L - 1))
                if r + L <= n and "".join(g[r + i][c] for i in range(L)) == w:
                    ziel = ziel or ((r, c), (r + L - 1, c))
        if not ziel:
            fehler.append(f"Wörtersuche: {w} nicht im Gitter")
            break
        for rr, cc in ziel:
            pg.locator(f".scell[data-r='{rr}'][data-c='{cc}']").click()
    if not pg.locator("#neu").count():
        fehler.append("Wörtersuche: Runde endet nicht")
    shot(pg, "spiel_suchsel")
    geh(pg, root + "#/raetsel/werbinich")
    erster = pg.locator("ol.hints li").first.inner_text()
    fig = next(t for t in sp["werbinich"]["figuren"] if t["hinweise"][0][1] in erster)
    pg.locator(".opt").filter(has_not_text=fig["name"]).first.click()
    if pg.locator("ol.hints li").count() != 2:
        fehler.append("Wer bin ich?: kein neuer Hinweis nach falscher Antwort")
    pg.locator(f".opt[data-t='{fig['name']}']").click()
    if not pg.locator("#fb .fb.ok").count():
        fehler.append("Wer bin ich?: richtige Antwort wird nicht erkannt")
    shot(pg, "spiel_werbinich")
    # Märchenwürfel: ★ drei Karten, ★★★ vier Karten und Spannungsbogen
    geh(pg, root + "#/raetsel/wuerfel")
    pg.locator("#wurf").click()
    if pg.locator(".wkarte").count() != 3:
        fehler.append("Märchenwürfel ★: drei Karten erwartet")
    pg.locator("[data-st='2']").click()
    pg.locator("#wurf").click()
    if pg.locator(".wkarte").count() != 4 or pg.locator(".bogenliste li").count() != 7:
        fehler.append("Märchenwürfel ★★★: vier Karten und sieben Schritte erwartet")
    shot(pg, "spiel_wuerfel")
    pg.locator("[data-st='0']").click()


def geh(pg, url):
    pg.goto(url)
    if pg.locator("#popup").is_visible():
        pg.locator("#popOk").click()


def weg_mit_hinweis(pg):
    pg.locator("#popup").wait_for(state="visible", timeout=3000)
    pg.locator("#popOk").click()


def loese_detektiv(pg, u, iv):
    ks = [k for _q, a in iv["paare"] for _s, k in MARK.findall(a) if k in u["kuerzel"]]
    if pg.locator(".seg").count() != len(ks):
        raise RuntimeError("Zahl der Stellen stimmt nicht")
    for i, sk in enumerate(ks):
        pg.locator(f".seg[data-s='{i}']").click()
        if i == 0:
            falsch = next(o[0] for o in u["optionen"] if o[0] != sk)
            pg.locator(f"#sheetBody .opt[data-o='{falsch}']").click()
            pg.locator("#sfb .fb.no").wait_for(timeout=2000)
        pg.locator(f"#sheetBody .opt[data-o='{sk}']").click()
        if i < len(ks) - 1:
            pg.locator("#sfb [data-close]").click()
            pg.wait_for_timeout(30)


def spiele(pg, u, data, einfach=False):
    typ = u["typ"]
    E = data["einfach"]
    if typ == "auswahl":
        items = u["items"][:E["max_karten"]] if einfach else u["items"]
        for it in items:
            if einfach and "optionen" in it and pg.locator(".opt").count() > E["max_optionen"]:
                raise RuntimeError("zu viele Antworten in der einfachen Fassung")
            pg.locator(f".opt[data-o='{it['richtig']}']").click()
            pg.locator(".fb.ok").wait_for(timeout=2000)
            pg.locator("#weiter").click()
    elif typ == "detektiv":
        loese_detektiv(pg, u, data["interviews"][u["interview_einfach"] if einfach else u["interview"]])
    elif typ == "quiz":
        n = min(len(u["fragen"]), E["quiz_fragen"] if einfach else u["pro_runde"])
        for _ in range(n):
            if einfach and pg.locator(".opt").count() != 2:
                raise RuntimeError("Quiz: in der einfachen Fassung zwei Antworten erwartet")
            pg.locator(".opt[data-o='0']").click()
            pg.locator(".fb.ok").wait_for(timeout=2000)
            pg.locator("#weiter").click()
    elif typ == "beispiel":
        b = data["beispiele"][u["quelle"]]
        for st in b["schritte"]:
            arten = [bl["art"] for bl in st["bloecke"]]
            pg.locator("h2", has_text=st["titel"]).wait_for(timeout=2000)
            if "plan" in arten:
                pg.locator("[data-plan]").click()
                pg.locator("[data-planall]").click()
            while pg.locator("[data-reveal]").count():
                pg.locator("[data-reveal]").first.click()
            pg.locator("#vor").click()
    elif typ == "fehlerjagd":
        for it in u["items"]:
            f, r = it["falsch"].split(), it["richtig"].split()
            for k, (a, b) in enumerate(zip(f, r)):
                if a.rstrip(".") != b.rstrip("."):
                    pg.locator(f"[data-w='{k}']").click()
            pg.locator("#pruefen").click()
            pg.locator(".fb.ok").wait_for(timeout=2000)
            pg.locator("#weiter").click()
    elif typ == "saetze":
        for k, s in enumerate(u["saetze"]):
            if s["ja"]:
                pg.locator(f"[data-s='{k}']").click()
        pg.locator("#pruefen").click()
        pg.locator(".fb.ok").wait_for(timeout=2000)
        pg.locator("#weiter").click()


def main():
    data = daten()
    pruefe_inhalt(data)
    schreiben(data)
    if "--ohne-test" not in sys.argv:
        shots = None
        for a in sys.argv:
            if a.startswith("--bilder="):
                shots = Path(a.split("=", 1)[1])
                shots.mkdir(parents=True, exist_ok=True)
        browsertest(data, shots)


if __name__ == "__main__":
    main()
