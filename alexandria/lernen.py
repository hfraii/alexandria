"""Geschmack aus wenigen Bewertungen schätzen. Nur Standardbibliothek, kein Netz, jederzeit neu berechenbar.

Bayes'sche lineare Regression: Note = persönlicher Durchschnitt + Summe der Eigenschaften + Zufall.
Ausgangspunkt jeder Eigenschaft ist das Interview. Bewertungen verschieben ihn, und zwar alle Eigenschaften gemeinsam:
Kommen zwei immer zusammen vor, teilen sie sich den Verdienst, statt ihn beide voll zu bekommen.
Die Regler stammen aus Versuchen an echten Lesern, siehe docs/EMPFEHLUNG-BERICHT.md. Nicht von Hand drehen.
"""
from __future__ import annotations
import math

TAU, SIGMA, FORM = 1.5, 2.0, .5            # Spielraum je Eigenschaft, Zufall je Note, Ausgleich für viele Eigenschaften
MITTE, MITTE_STREUUNG = 7.0, 1.5           # erwarteter persönlicher Durchschnitt, bevor es Noten gibt


def gleichen(merkmale: dict) -> float: return 1 / max(1, len(merkmale)) ** FORM


def schaetzen(start: dict, belege: list[tuple[dict, float, bool]]) -> dict:
    """belege: (merkmale eines Werks mit Stärke, Note 1 bis 10, echte Note?). Ergebnis: Abweichung vom Interview je Eigenschaft.

    Favorit ohne Note und „uninteressant“ sind keine echten Noten. Sie sagen etwas über Eigenschaften,
    aber nichts darüber, wie streng jemand bewertet. Deshalb verschieben sie den Durchschnitt nicht.
    """
    namen = sorted({m for x, _, _ in belege for m in x if m in start}); pos = {m: i for i, m in enumerate(namen)}; n = len(namen) + 1; mu = n - 1
    P = [[0.0] * n for _ in range(n)]; r = [0.0] * n
    for i in range(n - 1): P[i][i] = 1 / TAU ** 2
    P[mu][mu] = 1 / MITTE_STREUUNG ** 2
    for x, note, echt in belege:
        f = gleichen(x); z = [(pos[m], g * f) for m, g in x.items() if m in pos]
        rest = note - MITTE - sum(start[m] * g * f for m, g in x.items() if m in pos)
        if echt: z.append((mu, 1.0))
        for i, a in z:
            r[i] += a * rest / SIGMA ** 2
            for j, b in z: P[i][j] += a * b / SIGMA ** 2
    L = zerlegen(P); w = rueck(L, vor(L, r))
    return {m: w[pos[m]] for m in namen}


def zerlegen(P):
    """Cholesky-Zerlegung."""
    n = len(P); L = [[0.0] * (i + 1) for i in range(n)]
    for i in range(n):
        Li = L[i]
        for j in range(i + 1):
            Lj = L[j]; s = P[i][j] - sum(map(float.__mul__, Li[:j], Lj[:j]))
            Li[j] = math.sqrt(s) if i == j else s / Lj[j]
    return L


def vor(L, b):
    y = []
    for i, z in enumerate(L): y.append((b[i] - sum(map(float.__mul__, z[:i], y))) / z[i])
    return y


def rueck(L, y):
    n = len(L); x = [0.0] * n
    for i in range(n - 1, -1, -1): x[i] = (y[i] - sum(L[k][i] * x[k] for k in range(i + 1, n))) / L[i][i]
    return x
