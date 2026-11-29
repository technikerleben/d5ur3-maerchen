#!/usr/bin/env python3
"""Fassung 4 · Spiele für den offenen Start, digital → apps/spannungsbogen-puzzle/, apps/verben-memory/.

    python3 tools/build_f4_spiele_digital.py

Inhalt: inhalt/f4/spiele.json (dieselben Daten wie die Druckfassung aus build_f4_spiele.py):
Spiel 4 Spannungsbogen-Puzzle (puzzle, legeplan) und Spiel 5 Verben-Memory (verben).
Vorlagen: tools/vorlagen/spiel_puzzle.html, tools/vorlagen/spiel_memory.html. Andika eingebettet, offline, ohne Kinderdaten.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from satz import font_css  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "inhalt" / "f4" / "spiele.json").read_text("utf-8"))
VORL = ROOT / "tools" / "vorlagen"


def pruefen() -> None:
    for m in S["puzzle"]:
        assert len(m["saetze"]) == 7 == len(m["wort"]), m["titel"]
    assert len(S["legeplan"]) == 7
    assert len(S["verben"]) >= 8


def baue(vorlage: str, daten, ziel: str) -> Path:
    html = (VORL / vorlage).read_text("utf-8")
    html = html.replace("__FONTS__", font_css()).replace("__DATA__", json.dumps(daten, ensure_ascii=False))
    out = ROOT / "apps" / ziel / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, "utf-8")
    return out


if __name__ == "__main__":
    pruefen()
    for p in (baue("spiel_puzzle.html", {"puzzle": S["puzzle"], "legeplan": S["legeplan"]}, "spannungsbogen-puzzle"),
              baue("spiel_memory.html", S["verben"], "verben-memory")):
        print("geschrieben:", p.relative_to(ROOT), "(%d KB)" % (p.stat().st_size // 1024))
