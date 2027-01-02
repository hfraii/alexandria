"""Nachauswertung zu H8: Entdeckungsqualität getrennt nach Platz 1, 2, 3 und gesamt. Anlass: Micas Prüfung.

python forschung/h8_plaetze.py <datenordner>      schreibt ergebnisse/h8_plaetze.json
Ein Treffer ist ein Buch mit mindestens einer deutlichen, bis dahin unbekannten Eigenschaft, das der Leser mit mindestens 4 Sternen
und über seinem Durchschnitt bewertet hat. Dieselbe Festlegung wie in teil_b.py, nur je Platz gezählt.
  je Anzeige:  Anteil an allen gezeigten Vorschlägen. Ein Titel, der zwanzigmal erscheint, zählt zwanzigmal
  je Titel:    jeder Titel zählt auf diesem Platz nur beim ersten Erscheinen
Gerechnet wird erst mit denselben 300 Lesern wie Teil B, dann mit 300 anderen, die in Teil B nicht vorkamen.
"""
import json, sys
import teil_b as B
from teil_b import *
STELLEN = ("Platz 1", "Platz 2", "Platz 3", "gesamt")


def leser_h8(arg):
    u, z, p, regeln = arg; X, keys, varianten = B.WELT; b, y = z[:, 1], z[:, 2] * 2.0; kennt, rest = b[30:40], b[40:]; note = dict(zip(map(int, b), y)); m = y.mean(); aus = {}
    for vn, (modul, _) in varianten.items():
        for regel in regeln:
            db = Speicher(X, keys, None, None, p, kennt, rest, np.random.default_rng([u, 5])); wahl = np.random.default_rng([u, 9])
            for k in kennt: db.note(int(k), note[int(k)])
            bekannt = set().union(*[db.voll[int(k)] for k in kennt]); zeilen, gesehen = [], set()
            ps = [mock.patch.object(modul, "datetime", Uhr)] + ([mock.patch.object(modul, "jetzt", lambda: Uhr.t.isoformat(timespec="seconds"))] if modul is ALT else [])
            for q in ps: q.start()
            try:
                for tag in range(REGELN[regel]):
                    Uhr.t = ANFANG + timedelta(days=tag); ids = [v["werk_id"] for v in modul.empfehlen(db, {"zeit": 120, "energie": "mittel"}, heute=Uhr.t)["vorschlaege"]]
                    if not ids: break
                    for platz, i in enumerate(ids): zeilen.append((platz, bool(db.voll[i] - bekannt), note[i] > m and note[i] >= 8, (platz, i) not in gesehen, i not in {g for _, g in gesehen})); 
                    gesehen |= set(enumerate(ids)); w = wahl.random()
                    nimm = ids[0] if regel.startswith("immer") else ids[int(w * len(ids))] if regel.startswith("einer") else ids[int(w * 3 * len(ids))] if regel.startswith("zwei") and w < 1 / 3 else None
                    if nimm: db.note(nimm, note[nimm]); bekannt |= db.voll[nimm]
            finally:
                for q in ps: q.stop()
            T = np.array(zeilen, dtype=int); aus[vn, regel] = {}
            for s, name in enumerate(STELLEN):
                t = T if s == 3 else T[T[:, 0] == s]; e = t[t[:, 4 if s == 3 else 3] == 1]; mi = lambda a: float(a.mean()) if len(a) else np.nan
                aus[vn, regel][name] = {"treffer_je_anzeige": mi(t[:, 1] * t[:, 2]), "treffer_je_titel": mi(e[:, 1] * e[:, 2]), "neuartig_je_titel": mi(e[:, 1]), "gut_wenn_neuartig": mi(e[e[:, 1] == 1][:, 2]), "gut_je_titel": mi(e[:, 2]), "treffertitel": float((e[:, 1] * e[:, 2]).sum())}
    return aus


def auswerten(e):
    return {r: {s: {k: {"alt": float(np.nanmean([x["alt", r][s][k] for x in e])), "neu": float(np.nanmean([x["neu", r][s][k] for x in e])), "differenz": ki(np.array([x["neu", r][s][k] - x["alt", r][s][k] for x in e]))} for k in e[0]["alt", r][s]} for s in STELLEN} for r in REGELN}


if __name__ == "__main__":
    o = sys.argv[1]; X, R, g = welt(o); keys = [str(k) for k in np.load(Path(o) / "daten.npz")["keys"]]; B.WELT = X, keys, VARIANTEN; aus = {}
    viele = np.where(np.diff(g) >= 130)[0]; viele = viele[viele % 5 != 0]; erste = np.random.default_rng(2028).choice(viele, 300, replace=False)
    for name, same, leute in (("leser_wie_teil_b", 2028, erste), ("andere_leser", 2030, np.random.default_rng(2030).choice(np.setdiff1d(viele, erste), 300, replace=False))):
        arg = []
        for u in leute: z = R[g[u]:g[u + 1]]; z = z[np.random.default_rng([same, int(u)]).permutation(len(z))]; arg.append((int(u), z, interview(X, z[:30, 1], z[:30, 2] * 2.0, np.random.default_rng([same, int(u), 1])), tuple(REGELN)))
        with ProcessPoolExecutor(2) as pool: aus[name] = auswerten(list(pool.map(leser_h8, arg, chunksize=4)))
        for r in REGELN:
            for s in STELLEN: print(f"{name[:6]} {r:29}{s:8}", " | ".join(f"{k} {v['alt']:.3f}>{v['neu']:.3f} [{v['differenz'][1]:+.3f},{v['differenz'][2]:+.3f}]" for k, v in aus[name][r][s].items()), flush=True)
    (HIER / "ergebnisse/h8_plaetze.json").write_text(json.dumps(aus, indent=1, ensure_ascii=False))
