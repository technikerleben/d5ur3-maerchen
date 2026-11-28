#!/usr/bin/env python3
"""Fassung 4 · Spiele für den offenen Start (nur Druck) → ausgabe/f4/spiele/.

    python3 tools/build_f4_spiele.py

Inhalt: inhalt/f4/spiele.json. Spiel 1–3 mit den Märchen-Sammelkarten, Spiel 4 Spannungsbogen-Puzzle
(Legeplan + Satzstreifen mit Lösungswort), Spiel 5 Verben-Memory (32 Karten + Kontrollkarte).
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_f4 as f4  # noqa: E402
from build_material import GN_CSS, doc, esc, md, verbinde  # noqa: E402

f2 = f4.f2
sym, kopf, F2_CSS = f2.sym, f2.kopf, f2.F2_CSS
S = json.loads((f4.ROOT / "inhalt" / "f4" / "spiele.json").read_text("utf-8"))
AUS = f4.AUS / "spiele"
CSS = F2_CSS + ".schritte li{margin-bottom:1.6mm}"
SCHNITT = "border:1.2pt dashed #555"


def anleitung_html(sp: dict) -> str:
    li = "".join("<li><span class=n>%d</span><span>%s</span></li>" % (n, md(t)) for n, t in enumerate(sp["schritte"], 1))
    extra = ""
    if sp.get("starter"):
        extra += "<div class=starter><b>So kannst du anfangen:</b> %s</div>" % " · ".join(esc(x) for x in sp["starter"])
    if sp.get("fragen"):
        extra += ("<div class=auf2><h2>Fragenkarte</h2><div style='columns:2;column-gap:6mm;font-size:14.5pt'>%s</div></div>"
                  % "".join("<div style='margin:.6mm 0'>❓ %s</div>" % esc(q) for q in sp["fragen"]))
    return doc(CSS, (
        kopf("Offener Start · Spiel %d · %s · %s" % (sp["nr"], sp["wer"], sp["zeit"]), sp["titel"], sp["icon"], sp["brauchst"])
        + "<div style='font-size:15pt;margin-bottom:2.5mm'><b>Ziel:</b> %s <span style='color:#444'>(%s)</span></div>" % (md(sp["ziel"]), esc(sp["ab"]))
        + "<div class=auf2><h2>So spielt ihr</h2><ol class=schritte>%s</ol></div>" % li + extra
        + "<div class=hilft><b>Schwerer machen:</b><br>%s</div>" % "<br>".join(md(x) for x in sp["stufen"])))


def legeplan_html() -> str:
    rows = "".join("<tr><td style='width:13mm;font-size:28pt;font-weight:700;text-align:center;padding:1mm'>%s</td><td style='width:33mm;line-height:1.15;padding:1.5mm 2mm'><b>%s</b><br><span style='font-size:14pt;color:#333'>%s</span></td>"
                   "<td style='height:25mm;width:146mm'></td></tr>" % (a, esc(b), esc(c)) for a, b, c in S["legeplan"])
    return doc(F2_CSS + "table.lp{width:100%;border-collapse:collapse}table.lp td{border:2pt solid #111;padding:2mm 3mm;vertical-align:middle}",
               kopf("Offener Start · Spiel 4", "Legeplan Spannungsbogen", "bogen")
               + "<div style='font-size:14.5pt;margin-bottom:2mm'>Leg die Satzstreifen in die leeren Felder rechts. Die Signalwörter helfen dir.</div>"
               + "<table class=lp>%s</table>" % rows
               + "<div class=hilft style='margin-top:3mm'><b>Prüfen:</b> Lies die kleinen Buchstaben rechts auf den Streifen von oben nach unten. Ergibt sich ein Märchenwort? Dann stimmt es!</div>")


def streifen_html() -> str:
    rnd = random.Random(7)
    teile = []
    for m in S["puzzle"]:
        st = list(zip(m["saetze"], m["wort"]))
        rnd.shuffle(st)
        teile.append("<div class=mk><div class=mt>%s %s <span>(in einen Umschlag)</span></div>%s</div>" % (
            m["symbol"], esc(m["titel"]),
            "".join("<div class=st><span class=sy>%s</span><span class=tx>%s</span><span class=bu>%s</span></div>" % (m["symbol"], esc(s), b) for s, b in st)))
    css = F2_CSS + ("@page{size:A4 portrait;margin:8mm 8mm 12mm 8mm}"
                    ".mk{margin-bottom:3mm;width:128mm;break-inside:avoid}.mt{font-size:14pt;font-weight:700;margin-bottom:1mm}.mt span{font-weight:400;color:#444}"
                    ".st{display:flex;align-items:center;gap:3mm;%s;border-bottom:none;padding:1.6mm 3mm;font-size:15pt;line-height:1.25;min-height:13mm}"
                    ".st:last-child{border-bottom:1.2pt dashed #555}.sy{font-size:16pt;width:6mm}.tx{flex:1}.bu{font-size:14pt;font-weight:700;border:1pt solid #333;border-radius:50%%;width:8mm;height:8mm;display:flex;align-items:center;justify-content:center}") % SCHNITT
    return doc(css, "".join(teile))


def memory_html(paare) -> str:
    karten = "".join("<div class=k><span>%s</span></div>" % esc(w) for p in paare for w in p)
    css = F2_CSS + ("@page{size:A4 portrait;margin:8mm 8mm 12mm 8mm}.g{display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:66mm}"
                    ".k{%s;display:flex;align-items:center;justify-content:center;font-size:24pt;font-weight:700;text-align:center;margin:-.6pt 0 0 -.6pt}"
                    ".k:nth-child(odd) span::before{content:'✦ ';font-size:14pt}") % SCHNITT
    return doc(css, "<div class=g>%s</div>" % karten)


def kontrolle_html() -> str:
    rows = "".join("<tr><td>%s</td><td><b>%s</b></td></tr>" % (esc(a), esc(b)) for a, b in S["verben"])
    return doc(F2_CSS + "table.st td{font-size:15pt;padding:1.2mm 3mm}",
               kopf("Offener Start · Spiel 5", "Kontrollkarte Verben-Memory", "haken")
               + "<table class=st style='table-layout:fixed'><tr><td><b>heute (Präsens)</b></td><td><b>im Märchen (Präteritum)</b></td></tr>%s</table>" % rows
               + "<div class=hilft style='margin-top:3mm'>✦ markiert die Karte mit dem Präsens.</div>")


def uebersicht_html() -> str:
    rows = "".join("<tr><td><b>%d %s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (sp["nr"], esc(sp["titel"]), esc(sp["wer"]), esc(sp["ab"]), esc(sp["brauchst"])) for sp in S["spiele"])
    druck = [("Anleitungen Spiel 1–5", "A4 → A5, einseitig, laminieren", "je Spiel 1–2"),
             ("Legeplan Spannungsbogen", "A4, laminieren", "2–3"),
             ("Satzstreifen (4 Märchen)", "A4 Originalgröße, ausschneiden", "2–3 Sätze; jedes Märchen in einen eigenen Umschlag mit seinem Symbol"),
             ("Memory-Karten", "A4 Originalgröße, dickes Papier, ausschneiden", "2–3 Sätze à 32 Karten"),
             ("Kontrollkarte Verben", "A4 → A5", "je Memory-Satz 1"),
             ("Märchen-Sammelkarten", "vorhanden", "2–3 Sätze in einer Kiste: Figuren, Orte, Gegenstände, Merkmale getrennt (Gummiband)")]
    return doc(GN_CSS + "body{font-size:11pt}table{font-size:11pt;width:100%;border-collapse:collapse}td{border:1pt solid #111;padding:1mm 1.6mm;vertical-align:top}", (
        "<div class=meta>Lehrkraft · Fassung 4</div><h1>Offener Start: Märchen-Spiele</h1>"
        "<p style='margin-bottom:3mm'>Für die ersten 5–10 Minuten, bis alle da sind. Alle Spiele laufen ohne Erklärung, die Anleitung liegt bei. "
        "Sie lassen sich jederzeit beenden. Spiel 1–3 nutzen die Märchen-Sammelkarten. In Gelingensnachweisen und der Klassenarbeit sind die Karten nicht erlaubt.</p>"
        "<table style='margin-bottom:4mm'><tr><td><b>Spiel</b></td><td><b>wer</b></td><td><b>wann</b></td><td><b>Material</b></td></tr>%s</table>"
        "<h2 style='font-size:14pt;margin-bottom:1.5mm'>Drucken</h2><table>%s</table>"
        "<p style='margin-top:3mm'>Lösungswörter Puzzle: %s</p>") % (
        rows, "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % tuple(map(esc, d)) for d in druck),
        " · ".join("%s %s = %s" % (m["symbol"], esc(m["titel"]), m["wort"]) for m in S["puzzle"])))


def main() -> int:
    for m in S["puzzle"]:
        assert len(m["saetze"]) == len(m["wort"]) == 7, m["titel"]
    AUS.mkdir(parents=True, exist_ok=True)
    b = f2.Bau()
    lk = b.mach(uebersicht_html(), AUS / "Spiele_0_Lehrkraft_A4.pdf", "Lehrkraft", 11, 1)
    an = [b.mach(anleitung_html(sp), AUS / ("Spiele_%d_%s_Anleitung_A4.pdf" % (sp["nr"], sp["titel"].replace(" ", "_").replace("?", "").replace("-", "_"))), "Spiel %d" % sp["nr"], 14, 1) for sp in S["spiele"]]
    lp = b.mach(legeplan_html(), AUS / "Spiele_4_Legeplan_A4.pdf", "Spiel 4", 14, 1)
    st = b.mach(streifen_html(), AUS / "Spiele_4_Satzstreifen_A4.pdf", "Spiel 4", 14, 3)
    mm = b.mach(memory_html(S["verben"][:8]), AUS / "_mem1.pdf", "Spiel 5", 14, 1)
    mm2 = b.mach(memory_html(S["verben"][8:]), AUS / "_mem2.pdf", "Spiel 5", 14, 1)
    verbinde([mm, mm2], AUS / "Spiele_5_Memorykarten_A4.pdf")
    mm.unlink(); mm2.unlink()
    ko = b.mach(kontrolle_html(), AUS / "Spiele_5_Kontrollkarte_A4.pdf", "Spiel 5", 14, 1)
    s = verbinde([lk, *an, lp, st, AUS / "Spiele_5_Memorykarten_A4.pdf", ko], AUS / "Paket_6_Spiele_offener_Start.pdf")
    b.bericht.append("%-40s %d S." % ("spiele/Paket_6_Spiele_offener_Start.pdf", s))
    f4.pruefe_seiten(b)
    return b.ende()


if __name__ == "__main__":
    sys.exit(main())
