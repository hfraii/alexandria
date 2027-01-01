"""Teil A des Versuchsplans: Lernen aus wenigen Bewertungen an echten Lesern.

python forschung/teil_a.py <datenordner> wahl    Regler an Entwicklungsnutzern wählen
python forschung/teil_a.py <datenordner> test    einmaliger Vergleich an Prüfnutzern, schreibt ergebnisse/teil_a.json
python forschung/teil_a.py <datenordner> test2   dasselbe mit der Form, die ins Programm kam, andere Ziehung, schreibt teil_a2.json
"""
import json, sys, itertools
from pathlib import Path
import numpy as np
NS, STAERKE = (0, 1, 3, 5, 10, 20, 40), np.array([0, .4, .75, 1.])
HIER = Path(__file__).resolve().parent


def welt(o, zweite=False):
    d = np.load(Path(o) / "daten.npz"); R = d["R"]
    X = d["auto"].astype(float) if zweite else STAERKE[d["stufe"]]
    if zweite: X = np.where(X >= .5, X, 0)       # wenige, deutliche Schlagworte je Buch wie in Alexandria
    grenze = np.searchsorted(R[:, 0], np.arange(R[:, 0].max() + 2)); return X, R, grenze


def leser(R, grenze, test, zahl, same):
    viele = np.where(np.diff(grenze) >= 110)[0]; viele = viele[(viele % 5 == 0) != test]; rng = np.random.default_rng(same)
    for u in rng.choice(viele, zahl, replace=False):
        z = R[grenze[u]:grenze[u + 1]]; z = z[np.random.default_rng([same, u]).permutation(len(z))]; note = z[:, 2] * 2.0      # 1..5 Sterne auf die Skala 1..10
        yield u, (z[:30, 1], note[:30]), (z[30:70, 1], note[30:70]), (z[70:110, 1], note[70:110])


def interview(X, b, y, rng):
    """Grobe Selbstauskunft: vier Vorlieben, zwei Abneigungen, 30 % vergessen, 10 % falsch herum. Aus Büchern, die sonst nirgends vorkommen."""
    A = X[b]; n = (A > 0).sum(0); m = (A * (y - y.mean())[:, None]).sum(0) / (A.sum(0) + 3); m[n < 2] = 0; p = np.zeros(X.shape[1]); r = np.argsort(-m)
    for i, s in zip(list(r[:4]) + list(r[::-1][:2]), (1, .7, .7, .4, -.9, -.6)):
        if m[i] * s > 0 and rng.random() > .3: p[i] = s * (-1 if rng.random() < .1 else 1)
    return p


def alt(X, b, y, p):
    """Bisherige Formel, Zeile für Zeile wie forschung/alt_empfehlung.py (Gleichheit prüft tests/test_forschung.py)."""
    A = X[b]; n = (A > 0).sum(0); g = np.clip(p + .8 * (((y - 5.5) / 4.5)[:, None] * A).sum(0) / (n + 4), -1.2, 1.2)
    def punkte(Z): B = Z * g; B = np.where(B < -.8, 2 * B, B); return B.sum(1) / (1 + .45 * np.maximum(0, (abs(B) > .05).sum(1) - 2))
    return punkte


def mittel(X, b, y, p, k=4):
    """Nur der Nullpunkt korrigiert: persönlicher Durchschnitt statt 5,5."""
    return alt(X, b, y - ((y.sum() + 7 * k) / (len(y) + k) if len(y) else 0) + 5.5, p)


REGLER = {"tau": 1.5, "sigma": 2., "start": 1., "form": .5, "mu": 7., "smu": 1.5}      # gewählt an 800 Entwicklungsnutzern, seitdem fest
def neu(X, b, y, p, tau, sigma, start, form, mu, smu, wirksam=False):
    """Bayes'sche lineare Regression. Startwert ist das Interview, alle Eigenschaften werden gemeinsam geschätzt."""
    norm = lambda Z: Z / np.maximum(1, (Z > 0).sum(1, keepdims=True)) ** form
    A, w = norm(X[b]), start * p
    if len(b):
        K = tau ** 2 * A @ A.T + smu ** 2 + sigma ** 2 * np.eye(len(b)); w = w + tau ** 2 * A.T @ np.linalg.solve(K, y - mu - A @ w)
    if not wirksam: return lambda Z: norm(Z) @ w
    def punkte(Z): B = Z * w; a = abs(B).sum(1); return B.sum(1) * np.minimum(1, np.sqrt((B ** 2).sum(1)) / np.maximum(a, 1e-12))
    return punkte


def paare(s, y):
    d, e = np.sign(y[:, None] - y[None]), np.sign(np.round(s[:, None] - s[None], 10)); i = d > 0; return ((e[i] > 0) + .5 * (e[i] == 0)).mean() if i.any() else np.nan


def top3(s, y): return y[np.argsort(-s - 1e-9 * np.random.default_rng(len(s)).random(len(s)))[:3]].mean() / 2 - y.mean() / 2


def messen(X, R, grenze, verfahren, test, zahl, same, ns=NS, mit=(False, True)):
    aus = {(v, n, i): [] for v in verfahren for n in ns for i in mit}
    for u, iv, lern, pruef in leser(R, grenze, test, zahl, same):
        P = {True: interview(X, *iv, np.random.default_rng([same, u, 1])), False: np.zeros(X.shape[1])}
        for n in ns:
            for i in mit:
                for v, f in verfahren.items(): s = f(X, lern[0][:n], lern[1][:n], P[i])(X[pruef[0]]); aus[v, n, i].append((paare(s, pruef[1]), top3(s, pruef[1])))
    return {k: np.array(v) for k, v in aus.items()}


def ki(d, same=7):
    d = d[~np.isnan(d)]; r = np.random.default_rng(same); m = np.array([d[r.integers(0, len(d), len(d))].mean() for _ in range(2000)]); return [float(d.mean()), *map(float, np.percentile(m, [2.5, 97.5]))]


if __name__ == "__main__":
    o, was = sys.argv[1:3]; X, R, g = welt(o)
    if was == "wahl":
        gitter = [dict(REGLER, tau=t, sigma=s, start=c, form=f) for t, s, c, f in itertools.product((.3, .6, 1., 1.5), (2., ), (.5, 1., 2.), (0, .5, 1))]
        vf = {"alt": alt, "mittel": mittel, **{json.dumps(c): (lambda *a, c=c: neu(*a, **c)) for c in gitter}}
        e = messen(X, R, g, vf, False, 800, 11, ns=(0, 3, 10, 20, 40)); z = lambda v: np.mean([np.nanmean(x[:, 0]) for k, x in e.items() if k[0] == v and k[1]])
        for v in sorted(vf, key=lambda v: -z(v))[:12] + ["alt", "mittel"]: print(round(z(v), 4), [(n, round(np.nanmean(e[v, n, False][:, 0]), 3), round(np.nanmean(e[v, n, True][:, 0]), 3)) for n in (0, 3, 10, 20, 40)], v)
    else:
        aus = {}
        for zweite in (False, True):
            X = welt(o, zweite)[0]; vf = {"alt": alt, "mittel": mittel, "neu": lambda *a: neu(*a, **REGLER, wirksam=was == "test2"), "neu_gemischt": lambda X_, b, y, p: neu(X[np.random.default_rng(3).permutation(len(X))], b, y, p, **REGLER)}
            e = messen(X, R, g, vf, True, 4000, 2027 if was == "test" else 2029)
            for n in NS:
                for i in (False, True):
                    aus[f"{'zweite' if zweite else 'erste'}|{n}|{'mit' if i else 'ohne'}"] = {**{v: [float(np.nanmean(e[v, n, i][:, j])) for j in (0, 1)] for v in vf}, **{f"{a}-alt": [ki(e[a, n, i][:, j] - e["alt", n, i][:, j]) for j in (0, 1)] for a in ("neu", "mittel")}}
        (HIER / "ergebnisse").mkdir(exist_ok=True); (HIER / f"ergebnisse/teil_a{'2' if was == 'test2' else ''}.json").write_text(json.dumps({"regler": REGLER, "leser": 4000, "werte": aus}, indent=1))
        for k, v in aus.items(): print(k, {a: [round(x, 4) for x in b] for a, b in v.items() if "-" not in a}, [round(x, 4) for x in v["neu-alt"][0]], [round(x, 3) for x in v["neu-alt"][1]])
