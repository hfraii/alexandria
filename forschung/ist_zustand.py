"""Ist-Analyse: altes und neues System auf Alexandrias Katalog mit dem erfundenen Testprofil (oder einem Profil als Argument).

python forschung/ist_zustand.py [profil.json]
"""
import sys, tempfile
from collections import Counter
from datetime import timedelta
from unittest import mock
from teil_c import ALT, ANFANG, Dienst, HIER, NEU, Path, Uhr
if __name__ == "__main__":
    profil = Path(sys.argv[1]) if len(sys.argv) > 1 else HIER.parent / "tests/daten/Alexandria_Test_v1.json"
    for name, modul in (("alt", ALT), ("neu", NEU)):
        for energie in ("leer", "mittel", "wach"):
            db = Dienst(Path(tempfile.mkdtemp()), profil).db; alle = []
            with mock.patch.object(modul, "datetime", Uhr), mock.patch.object(ALT, "jetzt", lambda: Uhr.t.isoformat(timespec="seconds")):
                for tag in range(60): Uhr.t = ANFANG + timedelta(days=tag); alle += [v["werk_id"] for v in modul.empfehlen(db, {"zeit": 120, "energie": energie}, heute=Uhr.t)["vorschlaege"]]
            z = Counter(alle); print(f"{name} {energie:7} 60 Abende ohne Auswahl: {len(z)} verschiedene Titel von {len(alle)} Plätzen, häufigster {z.most_common(1)[0][1]}-mal")
    d = Dienst(Path(tempfile.mkdtemp()), None)
    for w in sorted(NEU.werke_laden(d.db), key=lambda w: w["id"])[:40]: d.werk_aendern(w["id"], {"bewertung": 7})
    for name, modul in (("alt", ALT), ("neu", NEU)): g = modul.geschmack(d.db); print(name, "40-mal die Note 7:", sum(m["gelernt"] > .05 for m in g.values()), "von", sum(m["belege"] > 0 for m in g.values()), "Eigenschaften gelten als gemocht")
