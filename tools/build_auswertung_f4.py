#!/usr/bin/env python3
"""Fassung 4 · Auswertungs-App der Klassenarbeit „Ein Märchen zu Ende schreiben“ (Variante A, 13.12.2026).

    python3 tools/build_auswertung_f4.py          baut apps/auswertung-klassenarbeit/index.html und prüft sie
    python3 tools/build_auswertung_f4.py --ohne-test   nur bauen

Daten: inhalt/f4/klassenarbeit.json (bogen: K1–K7, Punkte, Zusatz, Notengrenzen; anfaenge: Anknüpfung, Erwartungen)
       inhalt/f4/auswertung.json (Stufenbeschreibungen, Rückmeldungen, Überarbeitungstipps)
Vorlage: tools/vorlagen/auswertung_ka.html (aus d5ur2-zootiere/apps/auswertung-klassenarbeit)
Prüfung: Rechenprüfung (Stufen steigen, Summe 100, Grenzen) und Durchlauf im Browser (Playwright) mit Screenshots
         des Bildschirms, der Rückmeldung und des Bewertungsbogens in ausgabe/f4/auswertung/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "inhalt" / "f4"
VORLAGE = ROOT / "tools" / "vorlagen" / "auswertung_ka.html"
ZIEL = ROOT / "apps" / "auswertung-klassenarbeit" / "index.html"
SHOTS = ROOT / "ausgabe" / "f4" / "auswertung"
KS = ["K1", "K2", "K3", "K4", "K5", "K6", "K7"]


def daten() -> tuple[dict, dict]:
    ka = json.loads((IN / "klassenarbeit.json").read_text("utf-8"))
    aw = json.loads((IN / "auswertung.json").read_text("utf-8"))
    return ka, aw


def pruefe_daten(ka: dict, aw: dict) -> list[str]:
    f = []
    krit = ka["bogen"]["kriterien"]
    if [k[0] for k in krit] != KS:
        f.append("Kriterien sind nicht K1–K7: %s" % [k[0] for k in krit])
    for k, _, _, p in krit:
        if len(p) != 5 or p[0] != 0 or any(b <= a for a, b in zip(p, p[1:])):
            f.append("%s: Stufenpunkte steigen nicht streng (%s)" % (k, p))
    summe = sum(k[3][4] for k in krit)
    if summe != 100:
        f.append("Höchstpunktzahl ist %d statt 100" % summe)
    grenzen = [p for _, p in ka["bogen"]["noten"]]
    if grenzen != sorted(grenzen, reverse=True):
        f.append("Notengrenzen nicht absteigend: %s" % grenzen)
    for teil in ("stufen", "rueckmeldung"):
        for k in KS:
            if len(aw[teil].get(k, [])) != 5:
                f.append("auswertung.json: %s.%s braucht 5 Einträge" % (teil, k))
    for k in KS:
        for teil in ("ueberarbeitung", "kurz"):
            if k not in aw[teil]:
                f.append("auswertung.json: %s.%s fehlt" % (teil, k))
    for a in ka["anfaenge"]:
        ks = [e[0][:2] for e in a.get("erwartung", [])]
        if ks != KS[:6]:
            f.append("Anfang %s: Erwartungen nicht K1–K6 (%s)" % (a["id"], ks))
    mindest = sum(k[3][2] for k in krit)
    print("Rechenprüfung: Summe %d · Mindeststandard überall %d · Grenzen %s" % (summe, mindest, grenzen[:5]))
    return f


def baue(ka: dict, aw: dict) -> Path:
    html = VORLAGE.read_text("utf-8")
    for platz, wert in (("/*KA_DATA*/null", ka), ("/*AW_DATA*/null", aw)):
        if html.count(platz) != 1:
            raise SystemExit("Platzhalter %s fehlt in der Vorlage" % platz)
        html = html.replace(platz, json.dumps(wert, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(html, "utf-8")
    print("gebaut:", ZIEL.relative_to(ROOT), "(%d KB)" % (len(html.encode()) // 1024))
    return ZIEL


def teste() -> list[str]:
    from playwright.sync_api import sync_playwright
    f: list[str] = []
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1366, "height": 1024})
        fehler: list[str] = []
        pg.on("pageerror", lambda e: fehler.append(str(e)))
        pg.on("console", lambda m: fehler.append(m.text) if m.type == "error" else None)
        pg.goto(ZIEL.as_uri())
        pg.click("#newStudent")
        pg.fill("#studentName", "Testkind")
        pg.fill("#studentDate", "2027-01-13")
        pg.dispatch_event("#studentDate", "input")
        pg.click("[data-variant='zwerge']")
        # Regelstandard überall → 14+17+11+14+8+5+8 = 77 → gut
        for k in KS:
            pg.click(f"[data-cid='{k}'][data-level='3']")
        pts = pg.inner_text("#corePoints")
        note = pg.inner_text("#gradeSuggestion")
        if not pts.startswith("77"):
            f.append("Regelstandard überall: erwartet 77 Punkte, angezeigt %s" % pts)
        if not note.startswith("2"):
            f.append("Regelstandard überall: erwartet Note 2, angezeigt %s" % note)
        # Mindeststandard überall → 51 → 4; mit Zusatz 10 → 61 → 3
        for k in KS:
            pg.click(f"[data-cid='{k}'][data-level='2']")
        if not pg.inner_text("#corePoints").startswith("51") or not pg.inner_text("#gradeSuggestion").startswith("4"):
            f.append("Mindeststandard überall: erwartet 51 / Note 4, angezeigt %s / %s" % (pg.inner_text("#corePoints"), pg.inner_text("#gradeSuggestion")))
        box = pg.inner_text("#retestBox")
        if "freiwillig" not in box:
            f.append("Note 4: Re-Test freiwillig erwartet, angezeigt: %s" % box[:80])
        vorschlag = pg.evaluate("retestAreas(current())")
        if vorschlag != ["K2", "K1", "K4"]:
            f.append("Re-Test-Vorschlag bei Mindeststandard überall: erwartet K2, K1, K4, erhalten %s" % vorschlag)
        for k in KS:
            pg.click(f"[data-cid='{k}'][data-level='1']")
        if "verpflichtend" not in pg.inner_text("#retestBox"):
            f.append("Note 5: Re-Test Pflicht erwartet")
        pg.fill("#retestDate", "26.01., 3. Std.")
        pg.dispatch_event("#retestDate", "input")
        pg.emulate_media(media="print")
        pg.evaluate("renderPrint(current(),document.getElementById('printSheet'))")
        pg.pdf(path=str(SHOTS / "rueckmeldung_retest.pdf"), format="A4", margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
        pg.emulate_media(media="screen")
        for k in KS:
            pg.click(f"[data-cid='{k}'][data-level='2']")
        pg.select_option("#bonus", "10")
        pg.fill("#bonusNote", "Der Zwerg kann nur noch reimen")
        pg.dispatch_event("#bonusNote", "input")
        if not pg.inner_text("#corePoints").startswith("61") or not pg.inner_text("#gradeSuggestion").startswith("3"):
            f.append("Mit Zusatz 10: erwartet 61 / Note 3, angezeigt %s" % pg.inner_text("#corePoints"))
        # Leistung überall + Zusatz → gekappt auf 100
        for k in KS:
            pg.click(f"[data-cid='{k}'][data-level='4']")
        if not pg.inner_text("#corePoints").startswith("100 "):
            f.append("Höchstwert nicht auf 100 gekappt: %s" % pg.inner_text("#corePoints"))
        for k, lv in zip(KS, [3, 2, 4, 1, 3, 2, 3]):
            pg.click(f"[data-cid='{k}'][data-level='{lv}']")
        pg.check("#helpPage")
        pg.dispatch_event("#helpPage", "change")
        pg.screenshot(path=str(SHOTS / "bildschirm.png"), full_page=False)
        # Druckansichten
        pg.emulate_media(media="print")
        pg.evaluate("renderPrint(current(),document.getElementById('printSheet'))")
        pg.pdf(path=str(SHOTS / "rueckmeldung.pdf"), format="A4", margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
        pg.evaluate("renderBogen(current(),document.getElementById('printBogenSheet'));document.body.classList.add('printing-bogen')")
        pg.pdf(path=str(SHOTS / "bewertungsbogen.pdf"), format="A4", margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
        pg.evaluate("document.body.classList.remove('printing-bogen');renderRaster();document.body.classList.add('printing-raster')")
        pg.pdf(path=str(SHOTS / "raster.pdf"), format="A4", margin={"top": "12mm", "bottom": "12mm", "left": "12mm", "right": "12mm"})
        br.close()
        f += ["Browserfehler: " + e for e in fehler]
    try:
        import pymupdf as fitz
        for name, maxs in (("rueckmeldung", 1), ("rueckmeldung_retest", 1), ("bewertungsbogen", 1), ("raster", 2)):
            d = fitz.open(SHOTS / f"{name}.pdf")
            print("  %-16s %d S." % (name, len(d)))
            if len(d) > maxs:
                f.append("%s.pdf hat %d Seiten (max. %d)" % (name, len(d), maxs))
            d[0].get_pixmap(dpi=70).save(SHOTS / f"{name}.png")
    except ImportError:
        pass
    return f


def main(argv: list[str]) -> int:
    ka, aw = daten()
    fehler = pruefe_daten(ka, aw)
    if fehler:
        print("FEHLER:\n  " + "\n  ".join(fehler))
        return 1
    baue(ka, aw)
    if "--ohne-test" not in argv:
        fehler = teste()
        if fehler:
            print("FEHLER:\n  " + "\n  ".join(fehler))
            return 1
        print("Browsertest bestanden · Screenshots in", SHOTS.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
