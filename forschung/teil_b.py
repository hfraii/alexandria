"""Teil B des Versuchsplans: viele Abende hintereinander, echter Programmcode, echte Urteile.

python forschung/teil_b.py <datenordner> wahl|test [leser]
Ein Leser bekommt eine Bibliothek aus Büchern, die er wirklich bewertet hat. Zehn davon kennt Alexandria schon, dazu ein grobes Interview.
Ein Viertel der übrigen gilt als „neu entdeckt“: Von ihnen sind nur ein bis zwei Hauptgenres bekannt, wie im großen Katalog.
"""
import json, sqlite3, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock
import numpy as np
HIER = Path(__file__).resolve().parent; sys.path[:0] = [str(HIER), str(HIER.parent)]
import alt_empfehlung as ALT
import alexandria.empfehlung as NEU
from teil_a import interview, ki, welt
ANFANG = datetime(2027, 1, 4, 20); REGELN = {"immer Platz 1": 30, "einer der drei": 30, "zwei von drei Abenden nichts": 60, "nie": 60}


class Speicher:
    """Kleinste Datenbank, mit der das echte empfehlen() läuft."""
    def __init__(self, X, keys, jahr, iv, p, kennt, rest, rng):
        self.v = sqlite3.connect(":memory:"); self.v.row_factory = sqlite3.Row
        self.v.executescript("""CREATE TABLE werk(id INTEGER PRIMARY KEY,titel,original,art,jahr,minuten,status,ende,ton_de,sprache,anspruch,schwere,bild,wirkungen DEFAULT '[]',satz,huerde,genres DEFAULT '[]',herkunft,versteckt DEFAULT 0,geloescht DEFAULT 0);
            CREATE TABLE werk_merkmal(werk_id,merkmal,gewicht); CREATE TABLE angebot(werk_id,anbieter); CREATE TABLE rueckmeldung(werk_id,art,bis); CREATE TABLE empfohlen(werk_id,lage,platz,punkte,am);
            CREATE TABLE eintrag(werk_id INTEGER PRIMARY KEY,zustand,merken DEFAULT 0,favorit DEFAULT 0,bewertung,neigung,komfort DEFAULT 0,mit_untertiteln DEFAULT 0,kenntnis); CREATE TABLE merkmal(schluessel,name,stufe,start,eigen);""")
        self.grob = set(map(int, rest[rng.random(len(rest)) < .25])); self.voll = {}
        for b in [*map(int, kennt), *map(int, rest)]:
            self.tu("INSERT INTO werk(id,titel,art,herkunft,anspruch,schwere,bild) VALUES(?,?,'buch',?,2,2,2)", b, str(b), "entdeckt" if b in self.grob else "startkatalog"); self.voll[b] = {keys[i] for i in np.where(X[b] >= .75)[0]}
            zeig = np.where(X[b] > 0)[0]
            if b in self.grob: zeig = [i for i in zeig if X[b][i] == 1][:2]
            for i in zeig: self.tu("INSERT INTO werk_merkmal VALUES(?,?,?)", b, keys[i], float(X[b][i]))
        for i, k in enumerate(keys): self.tu("INSERT INTO merkmal VALUES(?,?,'x',?,NULL)", k, k, float(p[i]))
    def alle(self, s, *a): return [dict(z) for z in self.v.execute(s, a)]
    def eine(self, s, *a): z = self.alle(s, *a); return z[0] if z else None
    def tu(self, s, *a): return self.v.execute(s, a)
    def einstellungen(self): return {"tonsprachen": ["de"], "anbieter": [], "neues_zeigen": True}
    def note(self, b, n): self.tu("INSERT OR REPLACE INTO eintrag(werk_id,zustand,bewertung) VALUES(?,'fertig',?)", b, int(n))


class Uhr(datetime):
    t = ANFANG
    @classmethod
    def now(c, tz=None): return c.t


VARIANTEN = {"alt": (ALT, {}), "neu": (NEU, {})}
def zusatz(): return {
    "ohne neues Lernen": (NEU, {"geschmack": ALT.geschmack, "geschmack_punkte": ALT.geschmack_punkte}),
    "ohne mehr Gewicht für Geschmack": (NEU, {"WEITE": 2.4}),
    "ohne langes Gedächtnis": (NEU, {"MUEDE_TAGE": 2, "MUEDE_JE": .06, "MUEDE_MAX": .18}),
    "ohne neue Ähnlichkeit": (NEU, {"aehnlich": ALT.aehnlich}),
    "ohne weniger Vielfaltsabzug": (NEU, {"VIELFALT": .22}),
}


def ein_leser(arg):
    u, z, p, regeln = arg; X, keys, varianten = WELT; b, y = z[:, 1], z[:, 2] * 2.0; kennt, rest = b[30:40], b[40:]; note = dict(zip(map(int, b), y)); m = y.mean(); aus = {}
    for vn, (modul, patch) in varianten.items():
        for regel in regeln:
            rng = np.random.default_rng([u, 5]); db = Speicher(X, keys, None, None, p, kennt, rest, rng); wahl = np.random.default_rng([u, 9])
            for k in kennt: db.note(int(k), note[int(k)])
            bekannt = set().union(*[db.voll[int(k)] for k in kennt]); gez, listen, treffer, grob = [], [], 0, []
            ps = [mock.patch.object(modul, k, v) for k, v in patch.items()] + [mock.patch.object(modul, "datetime", Uhr)] + ([mock.patch.object(modul, "jetzt", lambda: Uhr.t.isoformat(timespec="seconds"))] if modul is ALT else [])
            for q in ps: q.start()
            try:
                for tag in range(REGELN[regel]):
                    Uhr.t = ANFANG + timedelta(days=tag); ids = [v["werk_id"] for v in modul.empfehlen(db, {"zeit": 120, "energie": "mittel"}, heute=Uhr.t)["vorschlaege"]]
                    if not ids: break
                    listen.append(ids); treffer += sum(bool(db.voll[i] - bekannt) and note[i] > m and note[i] >= 8 for i in ids)
                    w = wahl.random(); nimm = ids[0] if regel.startswith("immer") else ids[int(w * len(ids))] if regel.startswith("einer") else ids[int(w * 3 * len(ids))] if regel.startswith("zwei") and w < 1 / 3 else None
                    if nimm: db.note(nimm, note[nimm]); bekannt |= db.voll[nimm]
            finally:
                for q in ps: q.stop()
            alle = [i for l in listen for i in l]; einmal = set(alle); haelfte = len(listen) // 2
            eig = lambda ls: len(set().union(*[db.voll[i] for l in ls for i in l]))
            innen = np.mean([len(db.voll[a] & db.voll[c]) / max(1, len(db.voll[a] | db.voll[c])) for l in listen for j, a in enumerate(l) for c in l[j + 1:]])
            aus[vn, regel] = {"titel": len(einmal), "platz1": len({l[0] for l in listen}), "note": np.mean([note[i] for i in alle]) / 2 - m / 2, "note_einmal": np.mean([note[i] for i in einmal]) / 2 - m / 2, "note_platz1": np.mean([note[l[0]] for l in listen]) / 2 - m / 2, "note_platz3": np.mean([note[l[-1]] for l in listen]) / 2 - m / 2,
                "eigenschaften": eig(listen), "eig_erste": eig(listen[:haelfte]), "eig_zweite": eig(listen[haelfte:]), "innen": innen, "unerwartet_gut": treffer / len(alle), "unerwartet_gut_titel": len({i for i in einmal if db.voll[i] - set().union(*[db.voll[int(k)] for k in kennt]) and note[i] > m and note[i] >= 8}),
                "grob": np.mean([i in db.grob for i in alle]), "schlecht": np.mean([note[i] <= 4 for i in alle])}
    return aus


def laufen(o, test, zahl, same, varianten, regeln=tuple(REGELN)):
    global WELT
    X, R, g = welt(o); keys = [str(k) for k in np.load(Path(o) / "daten.npz")["keys"]]; WELT = X, keys, varianten
    viele = np.where(np.diff(g) >= 130)[0]; viele = viele[(viele % 5 == 0) != test]; arg = []
    for u in np.random.default_rng(same).choice(viele, zahl, replace=False):
        z = R[g[u]:g[u + 1]]; z = z[np.random.default_rng([same, int(u)]).permutation(len(z))]; arg.append((int(u), z, interview(X, z[:30, 1], z[:30, 2] * 2.0, np.random.default_rng([same, int(u), 1])), regeln))
    with ProcessPoolExecutor(2) as pool: return list(pool.map(ein_leser, arg, chunksize=4))


def tafel(e, varianten, regeln, gegen="alt"):
    aus = {}
    for r in regeln:
        for v in varianten:
            aus[f"{r}|{v}"] = {k: {"mittel": float(np.mean([x[v, r][k] for x in e])), "gegen_" + gegen: ki(np.array([x[v, r][k] - x[gegen, r][k] for x in e]))} for k in e[0][v, r]}
    return aus


def zeigen(t):
    for k, v in t.items(): print(f"{k:58}", " ".join(f"{a}={b['mittel']:.3f}" for a, b in v.items()))


if __name__ == "__main__":
    o, was = sys.argv[1:3]; zahl = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    if was == "wahl": zeigen(tafel(laufen(o, False, zahl, 21, {**VARIANTEN, **zusatz()}), {**VARIANTEN, **zusatz()}, REGELN))
    else:
        V = {**VARIANTEN, **zusatz()}; t = tafel(laufen(o, True, zahl, 2028, V), V, REGELN); zeigen(t); (HIER / "ergebnisse/teil_b.json").write_text(json.dumps({"leser": zahl, "werte": t}, indent=1))
