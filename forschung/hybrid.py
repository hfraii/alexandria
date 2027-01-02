"""Hybridmodell nach VERSUCHSPLAN-HYBRID.md.

python forschung/hybrid.py filme <filmordner>                        MovieTweetings laden und aufbereiten
python forschung/hybrid.py wahl <buchordner>                         Regler an Entwicklungslesern der Bücher
python forschung/hybrid.py probe <buchordner> <filmordner>           Funktionsprobe der Filme an Entwicklungsnutzern
python forschung/hybrid.py test <buchordner> <filmordner>            einmaliger Endtest, schreibt ergebnisse/hybrid.json
"""
import json, math, sys, urllib.request
from pathlib import Path
import numpy as np
from teil_a import HIER, REGLER, interview, ki, neu, paare, top3, welt
T, S, F, MU, SMU = (REGLER[k] for k in ("tau", "sigma", "form", "mu", "smu"))
WERTE = {"C": 5, "fest": 2, "menge": (3, 1.5, 10), "person": (2, .5)}      # gewählt an 900 Entwicklungslesern der Bücher, seitdem fest, auch für Filme
STUFE = .25


def filme_laden(o: Path):
    o.mkdir(parents=True, exist_ok=True)
    for d in ("ratings.dat", "movies.dat"):
        if not (o / d).exists(): urllib.request.urlretrieve("https://raw.githubusercontent.com/sidooms/MovieTweetings/master/latest/" + d, o / d)
    genre = {}
    for z in open(o / "movies.dat", encoding="utf-8"):
        i, titel, g = z.rstrip("\n").rsplit("::", 1)[0].split("::", 1) + [z.rstrip("\n").rsplit("::", 1)[1]]
        if g: genre[int(i)] = g.split("|")
    namen = sorted({g for v in genre.values() for g in v}); ids = {i: k for k, i in enumerate(sorted(genre))}; X = np.zeros((len(ids), len(namen)))
    for i, v in genre.items():
        for g in v: X[ids[i], namen.index(g)] = 1
    R = np.loadtxt(o / "ratings.dat", delimiter=":", usecols=(0, 2, 4), dtype=np.int64); R = np.array([(u, ids[i], n) for u, i, n in R if i in ids and n > 0]); R = R[np.argsort(R[:, 0], kind="stable")]
    np.savez_compressed(o / "filme.npz", X=X, R=R, genres=np.array(namen)); print(len(ids), "Filme,", len(R), "Noten,", len(np.unique(R[:, 0])), "Nutzer, Genres je Film", X.sum(1).mean().round(2), "Mittel", R[:, 2].mean().round(2))


def daten(art, o, zweite=False):
    if art == "buch": X, R, g = welt(o, zweite); return X, np.column_stack([R[:, :2], R[:, 2] * 2]), g
    d = np.load(Path(o) / "filme.npz"); R = d["R"]; return d["X"], R, np.searchsorted(R[:, 0], np.arange(R[:, 0].max() + 2))


TEILE = {"buch": (30, 40, 60), "film": (20, 20, 40)}
def leute(art, g, test, zahl, same):
    viele = np.where(np.diff(g) >= sum(TEILE[art]))[0]
    if art == "buch" and test:      # wer schon einmal geprüft wurde, scheidet aus
        frueher = lambda schwelle, zahl, same: np.random.default_rng(same).choice((lambda v: v[v % 5 != 0])(np.where(np.diff(g) >= schwelle)[0]), zahl, replace=False)
        erste = frueher(130, 300, 2028); rest = (lambda v: v[v % 5 != 0])(np.where(np.diff(g) >= 130)[0])
        viele = np.setdiff1d(viele, np.concatenate([frueher(110, 4000, 2027), frueher(110, 4000, 2029), erste, np.random.default_rng(2030).choice(np.setdiff1d(rest, erste), 300, replace=False)]))
    viele = viele[(viele % 5 == 0) != test]; print(art, "verfügbar", len(viele)); return np.random.default_rng(same).choice(viele, min(zahl, len(viele)), replace=False)


def publikum(R, n, ohne, C, anteil=1.0, same=1):
    """Publikumsnote als Abweichung vom Mittel und Stimmenzahl, ohne die geprüften Leser."""
    r = R[~np.isin(R[:, 0], ohne)]
    if anteil < 1: r = r[np.random.default_rng(same).random(len(r)) < anteil]
    m = r[:, 2].mean(); z = np.bincount(r[:, 1], minlength=n); return np.bincount(r[:, 1], r[:, 2] - m, n) / np.maximum(1e-9, z + C), z


def gemeinsam(X, q, b, y, p, g0, sg):
    """Wie neu(), zusätzlich wird die Nähe zum Publikum (Startwert g0, Spielraum sg) aus den eigenen Noten mitgelernt. Gibt beide Teile getrennt zurück."""
    norm = lambda Z: Z / np.maximum(1, (Z > 0).sum(1, keepdims=True)) ** F
    A, w, gam = norm(X[b]), 1.0 * p, g0
    if len(b):
        K = T ** 2 * A @ A.T + SMU ** 2 + sg ** 2 * np.outer(q[b], q[b]) + S ** 2 * np.eye(len(b)); a = np.linalg.solve(K, y - MU - A @ w - g0 * q[b]); w = w + T ** 2 * A.T @ a; gam = g0 + sg ** 2 * float(q[b] @ a)
    def punkte(Z): B = Z * w; s = abs(B).sum(1); return B.sum(1) * np.minimum(1, np.sqrt((B ** 2).sum(1)) / np.maximum(s, 1e-12))
    return punkte, gam


def menge(n, w): oben, unten, k = w; return unten + (oben - unten) * k / (n + k)      # Gewicht ohne eigene Noten, Gewicht mit vielen, Halbwert


def masse(s, y, z):
    """Alle Maße eines Lesers. z: Stimmen der Prüfwerke."""
    nische = np.zeros(len(y), bool); nische[np.argsort(z + 1e-6 * np.random.default_rng(len(y)).random(len(z)))[:len(y) // 4]] = True
    oben = np.zeros(len(y), bool); oben[np.argsort(-s - 1e-9 * np.random.default_rng(len(s)).random(len(s)))[:10]] = True; lieb = (y > y.mean()) & (y >= 8)
    d = y[nische][:, None] - y[~nische][None]; e = np.round(s[nische][:, None] - s[~nische][None], 10); recht = lambda m: ((e[m] > 0) + .5 * (e[m] == 0)).mean() if m.any() else np.nan
    h = np.random.default_rng(5).permutation(len(y)); a, b = h[::2], h[1::2]; mi = lambda m: oben[m].mean() if m.any() else np.nan
    return [paare(s, y), top3(s, y), oben[nische].sum() / 10, mi(lieb & nische), mi(lieb & ~nische), recht(d > 0), 1 - recht(d < 0), paare(s[a], y[a]), paare(s[b], y[b])]
MASSE = ("paare", "drei", "nische_zehn", "nische_geliebt", "bekannt_geliebt", "nische_zu_recht_vorn", "nische_zu_unrecht_vorn", "haelfte1", "haelfte2")


def messen(art, D, wer, same, verfahren, ns, C, mit=(True,), anteil=1.0):
    X, R, g = D; q, z = publikum(R, len(X), wer, C, anteil); stimmen = publikum(R, len(X), wer, 0 + 1)[1]; ni, nl, np_ = TEILE[art]; aus = {(v, n, i): [] for v in verfahren for n in ns for i in mit}
    for u in wer:
        r = R[g[u]:g[u + 1]]; r = r[np.random.default_rng([same, int(u)]).permutation(len(r))]; b, y = r[:, 1], r[:, 2].astype(float); P = b[ni + nl:ni + nl + np_]; yp = y[ni + nl:ni + nl + np_]
        for i in mit:
            p = interview(X, b[:ni], y[:ni], np.random.default_rng([same, int(u), 1])) if i else np.zeros(X.shape[1])
            for n in ns:
                lb, ly = b[ni:ni + n], y[ni:ni + n]; pers = neu(X, lb, ly, p, **REGLER, wirksam=True)(X[P])
                for v, f in verfahren.items(): aus[v, n, i].append(masse(f(pers, q, P, n, lb, ly, p, X), yp, stimmen[P]))
    return {k: np.array(v) for k, v in aus.items()}


def fest(w): return lambda s, q, P, *_: s + w * q[P]
def personal(s, *_): return s
def nur_publikum(s, q, P, *_): return q[P]
def gleichstand(s, q, P, *_): return np.round(s / STUFE) * 100 + q[P]
def nach_menge(w): return lambda s, q, P, n, *_: s + menge(n, w) * q[P]
def je_person(g0, sg):
    def f(s, q, P, n, lb, ly, p, X): h, gam = gemeinsam(X, q, lb, ly, p, g0, sg); return h(X[P]) + gam * q[P]
    return f


def personen(a, b):
    """Gewinner und Verlierer: roh gezählt und um das Rauschen bereinigt (Übereinstimmung zweier Hälften)."""
    d = a[:, 0] - b[:, 0]; x, y = a[:, 7] - b[:, 7], a[:, 8] - b[:, 8]; ok = ~np.isnan(x + y); phi = lambda t: .5 * (1 + math.erf(t / math.sqrt(2)))
    def wahr(i): s = math.sqrt(max(1e-9, np.cov(x[i], y[i])[0, 1])); m = d[ok][i].mean(); return phi(-m / s), phi((-.01 - m) / s), phi((m - .01) / s), s
    x, y = x[ok], y[ok]; r = np.random.default_rng(7); B = np.array([wahr(r.integers(0, len(x), len(x))) for _ in range(1000)]); w = wahr(np.arange(len(x)))
    return {"roh_gewinnt": float((d > 0).mean()), "roh_verliert": float((d < 0).mean()), **{k: [float(w[j]), *map(float, np.percentile(B[:, j], [2.5, 97.5]))] for j, k in enumerate(("wahr_verliert", "wahr_verliert_ueber_1_punkt", "wahr_gewinnt_ueber_1_punkt", "streuung_zwischen_personen"))}}


if __name__ == "__main__":
    was, o = sys.argv[1], sys.argv[2]
    if was == "filme": filme_laden(Path(o)); sys.exit()
    if was == "wahl":
        D = daten("buch", o); wer = leute("buch", D[2], False, 900, 41); ns = (0, 3, 10, 20, 40); z = lambda e, v: np.mean([np.nanmean(e[v, n, True][:, 0]) for n in ns])
        for C in (0, 5, 20, 50): e = messen("buch", D, wer, 41, {"w1": fest(1)}, (10,), C, anteil=.01); f = messen("buch", D, wer, 41, {"w1": fest(1)}, (10,), C); print("C", C, "1 % der Stimmen", np.nanmean(e["w1", 10, True][:, 0]).round(4), "alle", np.nanmean(f["w1", 10, True][:, 0]).round(4), flush=True)
        vf = {"personal": personal, "publikum": nur_publikum, "gleichstand": gleichstand, **{f"fest {w}": fest(w) for w in (.25, .5, .75, 1, 1.5, 2, 3)}, **{f"menge {w}": nach_menge(w) for w in ((1, .5, 10), (2, .5, 10), (2, 1, 10), (3, 1, 10), (.5, 1.5, 10), (1, 2, 10), (1, 3, 20), (3, 1.5, 10), (3, 1.5, 20), (1.5, 2, 10), (3, 2, 10))}, **{f"person {a} {b}": je_person(a, b) for a in (1, 1.25, 1.5, 2) for b in (0, .25, .5, 1)}}
        e = messen("buch", D, wer, 41, vf, ns, 5)
        for v in sorted(vf, key=lambda v: -z(e, v)): print(f"{v:22}", round(z(e, v), 4), [round(np.nanmean(e[v, n, True][:, 0]), 4) for n in ns], "drei", round(np.mean([np.nanmean(e[v, n, True][:, 1]) for n in ns]), 3), "Nische", round(np.nanmean(e[v, 10, True][:, 2]), 3))
        sys.exit()
    V = {"persönlich": personal, "Publikum": nur_publikum, **{f"w {w}": fest(w) for w in (.25, .5, 1, 2)}, "fest": fest(WERTE["fest"]), "Gleichstand": gleichstand, "nach Menge": nach_menge(WERTE["menge"]), "je Person": je_person(*WERTE["person"])}; aus = {}
    laeufe = [("film", "film", sys.argv[3], False, 1.0)] if was == "probe" else [("buch", "buch", o, False, 1.0), ("film", "film", sys.argv[3], False, 1.0), ("buch_zweite_merkmale", "buch", o, True, 1.0), ("buch_1_prozent_stimmen", "buch", o, False, .01), ("film_10_prozent_stimmen", "film", sys.argv[3], False, .1)]
    for name, art, ordner, zweite, anteil in laeufe:
        D = daten(art, ordner, zweite); wer = leute(art, D[2], was == "test", 3000, 43); ns = (0, 3, 10, 20, 40) if art == "buch" else (0, 3, 10, 20); e = messen(art, D, wer, 43, V, ns, WERTE["C"], (True, False), anteil); aus[name] = {"leser": len(wer), "werte": {}}
        for n in ns:
            for i in (True, False):
                aus[name]["werte"][f"{n}|{'mit' if i else 'ohne'}"] = {v: {**{m: float(np.nanmean(e[v, n, i][:, j])) for j, m in enumerate(MASSE)}, **{f"gegen_{w}": {m: ki(e[v, n, i][:, j] - e[w, n, i][:, j]) for j, m in enumerate(MASSE[:7])} for w in ("persönlich", "Publikum", "fest") if w != v}, **({"personen": personen(e[v, n, i], e["persönlich", n, i]), "personen_gegen_publikum": personen(e[v, n, i], e["Publikum", n, i])} if v not in ("persönlich", "Publikum") and n in (10, 20) else {})} for v in V}
        aus[name]["ueber_alle_mengen"] = {v: {t: ki(np.nanmean([e[v, n, True][:, 0] - e["fest", n, True][:, 0] for n in m], axis=0)) for t, m in (("alle", ns), ("ab_10", [n for n in ns if n >= 10]))} for v in ("nach Menge", "je Person")}
        for n in ns:
            for v in V: w = aus[name]["werte"][f"{n}|mit"][v]; print(f"{name:12.12} n={n:2} {v:12}", " ".join(f"{m} {w[m]:.3f}" for m in MASSE[:7]), flush=True)
        print(name, "über alle Mengen gegen fest", aus[name]["ueber_alle_mengen"], flush=True)
    if was == "test": (HIER / "ergebnisse/hybrid.json").write_text(json.dumps({"regler": WERTE, "laeufe": aus}, indent=1, ensure_ascii=False))
