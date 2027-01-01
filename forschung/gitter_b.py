"""Regler der Auswahl an Entwicklungsnutzern wählen (Teil B). Schreibt ergebnisse/gitter_b_1.json und _2.json (Runde als drittes Argument)."""
import sys, json
# NEUGIER (Bonus für unsichere Werke auf Platz 3) wurde nach Runde 1 verworfen und ist im Programm nicht mehr enthalten.
# Runde 1 lässt sich mit Commit „Auswahl: Gitter Runde 1“ nachrechnen.
from teil_b import *
if __name__ == "__main__":
    V = {"alt": (ALT, {})}
    runde = sys.argv[3] if len(sys.argv) > 3 else "1"
    if runde == "1":
        for weite in (2.4, 1.2, .6):
            for muede in (.04, .08):
                for viel, neug in ((.22, .2), (.15, .1), (.08, .05), (.15, 0)): V[f"W{weite} M{muede} V{viel} N{neug}"] = (NEU, {"WEITE": weite, "MUEDE_JE": muede, "VIELFALT": viel, "NEUGIER": neug})
    else:
        for weite, muede, tage, viel in ((1.2, .12, 14, .15), (1.2, .18, 14, .15), (1.2, .12, 28, .15), (1.2, .08, 28, .15), (1.2, .12, 14, .1), (.8, .12, 28, .15), (.8, .18, 14, .1), (.8, .18, 21, .1)):
            V[f"W{weite} M{muede} T{tage} V{viel}"] = (NEU, {"WEITE": weite, "MUEDE_JE": muede, "MUEDE_TAGE": tage, "MUEDE_MAX": .6, "VIELFALT": viel, "NEUGIER": 0})
    r = ("nie", "einer der drei"); t = tafel(laufen(sys.argv[1], False, int(sys.argv[2]), 33, V, r), V, r)
    (HIER / f"ergebnisse/gitter_b_{runde}.json").write_text(json.dumps({k: {a: round(b["mittel"], 4) for a, b in v.items()} for k, v in t.items()}, indent=1))
    for v in V: print(f"{v:26}", *[f"| {q[:5]} titel {t[f'{q}|{v}']['titel']['mittel']:.0f} note {t[f'{q}|{v}']['note']['mittel']:.3f} P1 {t[f'{q}|{v}']['note_platz1']['mittel']:.3f} P3 {t[f'{q}|{v}']['note_platz3']['mittel']:.3f} eig {t[f'{q}|{v}']['eigenschaften']['mittel']:.1f} innen {t[f'{q}|{v}']['innen']['mittel']:.2f} gut {t[f'{q}|{v}']['unerwartet_gut']['mittel']:.3f}/{t[f'{q}|{v}']['unerwartet_gut_titel']['mittel']:.1f} grob {t[f'{q}|{v}']['grob']['mittel']:.2f} schl {t[f'{q}|{v}']['schlecht']['mittel']:.3f}" for q in r])
