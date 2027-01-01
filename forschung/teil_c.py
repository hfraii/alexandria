"""Teil C des Versuchsplans: Belastungsprobe für Stimmung und Lage auf Alexandrias eigenem Katalog. KEINE Validierung.

python forschung/teil_c.py [personen]
Die Personen sind erfunden. Ihr Geschmack hängt nur zu einem Drittel an Eigenschaften, die das Programm kennt. Der Rest ist ihm verborgen.
Wie Energie auf den Genuss wirkt, weiß niemand. Deshalb vier Welten, die einander widersprechen.
"""
import json, math, sys, tempfile
from collections import Counter
from datetime import timedelta
from pathlib import Path
from unittest import mock
import numpy as np
HIER = Path(__file__).resolve().parent; sys.path[:0] = [str(HIER), str(HIER.parent)]
import alt_empfehlung as ALT
import alexandria.empfehlung as NEU
from alexandria.dienst import Dienst
from teil_a import ki
from teil_b import ANFANG, Uhr
WELTEN = ("wie gedacht", "Lage egal", "umgekehrt", "jeder anders"); EN = ("leer", "mittel", "wach"); ABENDE = 30
G = NEU.GEWICHTE
def gew(f): r = (1 - G["situation"] * f) / (1 - G["situation"]); return {k: v * (f if k == "situation" else r) for k, v in G.items()}
VAR = {"alt": (ALT, {}), "neu": (NEU, {}), "neu, Lage halb": (NEU, {"GEWICHTE": gew(.5)}), "neu, Lage ohne Gewicht": (NEU, {"GEWICHTE": gew(0)})}


def person(db, ws, rng):
    """Verborgener Geschmack je Werk (Mittel 0, Streuung 1), Bewertungen für 15 Werke, lückenhaftes Interview."""
    keys = [m["schluessel"] for m in db.alle("SELECT schluessel FROM merkmal")]; echt = dict(zip(keys, rng.normal(size=len(keys))))
    sicht = np.array([sum(echt[m] * g for m, g in w["merkmale"].items() if m in echt) / math.sqrt(max(1, len(w["merkmale"]))) for w in ws]); sicht = (sicht - sicht.mean()) / sicht.std()
    nutzen = math.sqrt(1 / 3) * sicht + math.sqrt(2 / 3) * rng.normal(size=len(ws)); db.tu("DELETE FROM eintrag"); db.tu("DELETE FROM empfohlen"); db.tu("UPDATE merkmal SET start=0")
    for i in rng.choice(len(ws), 15, replace=False): db.tu("INSERT INTO eintrag(werk_id,zustand,bewertung,geaendert) VALUES(?,'fertig',?,'2027-01-01')", ws[i]["id"], int(np.clip(round(7.3 + 1.7 * nutzen[i]), 1, 10)))
    for k in rng.choice(keys, 12, replace=False): db.tu("UPDATE merkmal SET start=? WHERE schluessel=?", float(np.clip(round(echt[k] * .6, 1), -1, 1)), str(k))
    return {w["id"]: n for w, n in zip(ws, nutzen)}


def genuss(w, n, energie, welt, eigen):
    """Nutzen am Abend. Der Lageanteil ist so groß wie der Geschmack streut (Annahme)."""
    e, a = EN.index(energie) + 1, w["anspruch"] or 2; nah = 1 - abs(a - e)
    return n + {"wie gedacht": nah, "Lage egal": 0, "umgekehrt": -nah, "jeder anders": eigen[e - 1, a - 1]}[welt]


if __name__ == "__main__":
    zahl = int(sys.argv[1]) if len(sys.argv) > 1 else 40; d = Dienst(Path(tempfile.mkdtemp()), None); db = d.db; ws = NEU.werke_laden(db); nach = {w["id"]: w for w in ws}; aus = {}
    for p in range(zahl):
        for v, (modul, patch) in VAR.items():
            rng = np.random.default_rng([77, p]); n = person(db, ws, rng); eigen = rng.normal(size=(3, 3)) * .8; abende = [(EN[rng.integers(3)], ("neutral", "gereizt", "rastlos", "neugierig")[rng.integers(4)]) for _ in range(ABENDE)]; gez = []
            ps = [mock.patch.object(modul, "datetime", Uhr)] + [mock.patch.object(modul, a, b) for a, b in patch.items()] + ([mock.patch.object(ALT, "jetzt", lambda: Uhr.t.isoformat(timespec="seconds"))] if modul is ALT else [])
            for q in ps: q.start()
            try:
                for tag, (e, s) in enumerate(abende): Uhr.t = ANFANG + timedelta(days=tag); gez.append((e, [x["werk_id"] for x in modul.empfehlen(db, {"zeit": 120, "energie": e, "stimmung": s}, heute=Uhr.t)["vorschlaege"]]))
            finally:
                for q in ps: q.stop()
            alle = [i for _, l in gez for i in l]; z = np.array(list(Counter(nach[i]["art"] for i in alle).values())) / len(alle)
            k = {w: float(np.mean([genuss(nach[i], n[i], e, w, eigen) for e, l in gez for i in l])) for w in WELTEN}; k |= {"titel": len(set(alle)), "medien_wirksam": float(np.exp(-(z * np.log(z)).sum())), "eigenschaften": len({m for i in alle for m in nach[i]["merkmale"]})}
            aus.setdefault(v, []).append(k)
    t = {v: {k: {"mittel": float(np.mean([x[k] for x in l])), "gegen_alt": ki(np.array([x[k] - y[k] for x, y in zip(l, aus["alt"])]))} for k in l[0]} for v, l in aus.items()}
    (HIER / "ergebnisse/teil_c.json").write_text(json.dumps({"personen": zahl, "abende": ABENDE, "werte": t}, indent=1, ensure_ascii=False))
    for v, x in t.items(): print(f"{v:24}", " ".join(f"{k}={y['mittel']:.3f} ({y['gegen_alt'][1]:+.2f}..{y['gegen_alt'][2]:+.2f})" for k, y in x.items()))
