"""Einordnung zu Teil A: Wie gut wäre die Durchschnittsnote aller anderen Leser? Alexandria nutzt sie absichtlich nicht.

python forschung/einordnung.py <datenordner>      schreibt ergebnisse/einordnung.json
"""
import json, sys
from teil_a import *
if __name__ == "__main__":
    X, R, g = welt(sys.argv[1]); s = np.bincount(R[:, 1], R[:, 2] * 2.0, len(X)); n = np.bincount(R[:, 1], minlength=len(X)); e = {"andere": [], "neu_20_mit": [], "beides": []}
    for u, iv, lern, (b, y) in leser(R, g, True, 4000, 2029):
        and_ = (s[b] - y) / (n[b] - 1); p = interview(X, *iv, np.random.default_rng([2029, u, 1])); ich = neu(X, lern[0][:20], lern[1][:20], p, **REGLER, wirksam=True)(X[b])      # eigene Note herausgerechnet
        for k, w in (("andere", and_), ("neu_20_mit", ich), ("beides", and_ + ich / 2)): e[k].append((paare(w, y), top3(w, y)))
    a = {k: [float(np.nanmean(np.array(v)[:, j])) for j in (0, 1)] for k, v in e.items()}; print(a); (HIER / "ergebnisse/einordnung.json").write_text(json.dumps(a, indent=1))
