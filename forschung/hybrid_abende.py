"""Zusatzprobe zum Hybridplan: viele Abende mit dem echten Programm, beschreibend.

python forschung/hybrid_abende.py <buchordner> [leser]      schreibt ergebnisse/hybrid_abende.json
Der Geschmackswert wird wie im Programm gebildet, dazu kommt w mal die Publikumsabweichung. Nische = Viertel der Bibliothek mit den wenigsten Stimmen.
"""
import json, math, sys
import teil_b as B
from teil_b import *
import hybrid as H
GEWICHTE = (0, .25, .5, 1, 2); R2 = ("einer der drei", "nie"); PUNKTE = NEU.geschmack_punkte


def mit(w, q, mitte):
    def f(werk, lage, g):
        p, gruende = PUNKTE(werk, lage, g); return .5 + .5 * math.tanh(math.atanh(min(.999999, max(-.999999, 2 * p - 1))) + w * (q[werk["id"]] - mitte) / NEU.WEITE), gruende
    return f


def einer(arg):
    u, z, p = arg; X, keys, q, stimmen = B.WELT; b, y = z[:, 1], z[:, 2] * 2.0; kennt, rest = b[30:40], b[40:]; note = dict(zip(map(int, b), y)); m = y.mean(); aus = {}; n = np.sort(stimmen[rest])[len(rest) // 4]
    for w in GEWICHTE:
        for regel in R2:
            db = Speicher(X, keys, None, None, p, kennt, rest, np.random.default_rng([u, 5])); wahl = np.random.default_rng([u, 9]); listen = []
            for k in kennt: db.note(int(k), note[int(k)])
            with mock.patch.object(NEU, "datetime", Uhr), mock.patch.object(NEU, "geschmack_punkte", mit(w, q, q[b[30:]].mean())):
                for tag in range(REGELN[regel]):
                    Uhr.t = ANFANG + timedelta(days=tag); ids = [v["werk_id"] for v in NEU.empfehlen(db, {"zeit": 120, "energie": "mittel"}, heute=Uhr.t)["vorschlaege"]]
                    if not ids: break
                    listen.append(ids); r = wahl.random()
                    if regel != "nie": i = ids[int(r * len(ids))]; db.note(i, note[i])
            alle = [i for l in listen for i in l]; einmal = set(alle); lieb = [int(i) for i in rest if stimmen[i] < n and note[int(i)] > m and note[int(i)] >= 8]
            aus[w, regel] = {"note": np.mean([note[i] for i in alle]) / 2 - m / 2, "schlecht": np.mean([note[i] <= 4 for i in alle]), "titel": len(einmal), "eigenschaften": len(set().union(*[db.voll[i] for i in alle])), "nische": np.mean([stimmen[i] < n for i in alle]), "geliebte_nische_gezeigt": np.mean([i in einmal for i in lieb]) if lieb else np.nan}
    return aus


if __name__ == "__main__":
    o = sys.argv[1]; zahl = int(sys.argv[2]) if len(sys.argv) > 2 else 300; D = H.daten("buch", o); X, R, g = D; leute = H.leute("buch", g, True, 3000, 43)[:zahl]; q, stimmen = H.publikum(R, len(X), leute, H.WERTE["C"]); keys = [str(k) for k in np.load(Path(o) / "daten.npz")["keys"]]; B.WELT = X, keys, q, stimmen; arg = []
    for u in leute: z = R[g[u]:g[u + 1]].copy(); z[:, 2] //= 2; z = z[np.random.default_rng([44, int(u)]).permutation(len(z))]; arg.append((int(u), z, interview(X, z[:30, 1], z[:30, 2] * 2.0, np.random.default_rng([44, int(u), 1]))))
    with ProcessPoolExecutor(2) as pool: e = list(pool.map(einer, arg, chunksize=4))
    t = {f"{r}|w {w}": {k: {"mittel": float(np.nanmean([x[w, r][k] for x in e])), "gegen_ohne": ki(np.array([x[w, r][k] - x[0, r][k] for x in e]))} for k in e[0][w, r]} for r in R2 for w in GEWICHTE}
    (HIER / "ergebnisse/hybrid_abende.json").write_text(json.dumps({"leser": zahl, "werte": t}, indent=1, ensure_ascii=False))
    for k, v in t.items(): print(f"{k:26}", " ".join(f"{a} {b['mittel']:.3f} [{b['gegen_ohne'][1]:+.3f},{b['gegen_ohne'][2]:+.3f}]" for a, b in v.items()))
