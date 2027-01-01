"""Erfundenes Testprofil. Keine reale Person, keine Übernahme aus einem echten Profil.
Aufruf: python tests/daten/erzeugen.py"""
import json, random, sys
from pathlib import Path
O = Path(__file__).resolve().parent; sys.path.insert(0, str(O.parent.parent))
from saat.merkmale import MERKMALE, STUFEN
z = random.Random(4711); fest = {"romanze_dominant": "stoert", "wettkampf": "zieht_stark", "naturpanorama": "mag", "technik": "hypothese"}
stufen = {k: [fest.get(k) or z.choice(list(STUFEN)), f"Erfundener Beleg {i}"] for i, (k, _, _) in enumerate(MERKMALE)}
profil = {"profil": "Testperson", "version": 1, "stand": "2000-01-01", "region": "DE", "ziel": "Nur zum Testen",
  "selbstauskunft": {"allgemein": ["Erfundene Aussage eins.", "Erfundene Aussage zwei."]},
  "beispiele": {"positiv": ["Mindhunter", "Severance", "Sammelname"], "gegenbeispiele": {"Inception": "erfundener Grund", "Game of Thrones": "erfundener Grund"}, "dynamiken": ["Erfundene Dynamik."]},
  "hypothesen_zum_testen": ["Erfundene Hypothese."],
  "watchlist": {"titel": [{"titel": "Andor", "zuordnung_pruefen": False}, {"titel": "Cowboy Bebop", "zuordnung_pruefen": True}, {"titel": "Ein Titel, den es nicht gibt", "zuordnung_pruefen": True}]},
  "vorschlag_fuer_claude": {"auswahl": ["Erfundener Vorschlag."]}}
zuordnung = {"format": "alexandria-zuordnung", "version": 1, "stufen": stufen, "beispiele": {"Sammelname": ["Dune: Part One", "Dune: Part Two"]}, "gegen": {"Game of Thrones": "negativ"},
  "gemischt_extra": {}, "erwaehnt": {"Bridgerton": "positiv"}, "komfort": ["Thor: Tag der Entscheidung", "Mindhunter"], "watchlist": {"Cowboy Bebop": ["Cowboy Bebop", ["Cowboy Bebop (Realserie)"]]}}
for n, d in (("Alexandria_Test_v1.json", profil), ("zuordnung.json", zuordnung)): (O / n).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
