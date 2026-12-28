# Deutsch 5 · Reihe 3 · Märchen

Material für den ganzen Jahrgang plus Apps, statische Seite auf Vercel (https://d5ur3-maerchen.vercel.app). Verbindliche Produktionsregeln:

@skill.md

## Es gilt Fassung 4

Zuerst `planung/Fassung4.md` lesen. Sie geht vor, wo `skill.md` oder ältere Planungen (fünf Etappen, Blatt 1–11, LEK V1/V2) anderes sagen. Fassung 1 bis 3 sind Archiv: `inhalt/f2/`, `inhalt/f3/`, `ausgabe/f2/`, `ausgabe/f3/`, `ausgabe/etappe*/` nicht weiterentwickeln.

## Quelle und Erzeugtes

`ausgabe/` und `lernapp/` nie von Hand ändern. Inhalte liegen in `inhalt/f4/`, Vorlagen in `tools/vorlagen/`.

| Was | Befehl |
|---|---|
| Material Fassung 4 | `python3 tools/build_f4.py alles` |
| Lern-App | `python3 tools/build_lernapp_f4.py` |
| Kiosk | `python3 tools/build_kiosk_f4.py` |
| Auswertung Klassenarbeit | `python3 tools/build_auswertung_f4.py` |
| QR-Elternzettel | `python3 tools/build_qrzettel_f4.py` |
| Druckpakete (nur lokal, braucht `extern/`) | `python3 tools/build_f4_pakete.py` |

Voraussetzungen: Python 3, `playwright` mit Chromium, `pymupdf`; für den QR-Zettel zusätzlich `segno` und `zxing-cpp`.

## Prüfen

Prüfausgabe des Generators lesen, geänderte Seiten als Bild ansehen, Apps im Browser durchspielen (Lern-App bei 390 × 844).

## Vorsicht

- **Öffentliches Repo:** keine Namen, Noten oder Förderangaben zu Kindern. Vor dem Committen von Klassenarbeitsmaterial und Erwartungshorizonten nachfragen, solange die Arbeit noch läuft
- `extern/` ist Material der Kollegin und bleibt aus dem Repo
- `inhalt/texte.json` ist gesperrt: Änderungen nur nach Rücksprache, danach `python3 tools/build_texte.py` und alle Zeilenverweise prüfen
- Texte mit `sperre_pruefung: true` nie in Übungen, Inputs, Kiosk oder Lern-App
- Auswertungs-App: Export lesbar halten, `d5-jahresplanung/apps/statistik` liest ihn
- Keine Vercel-Einstellungen ändern
