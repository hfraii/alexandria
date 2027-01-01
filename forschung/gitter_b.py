"""Regler der Auswahl an Entwicklungsnutzern wählen (Teil B). Schreibt ergebnisse/gitter_b_1.json und _2.json (Runde als drittes Argument)."""
import sys, json
# Runde 1 enthielt zusätzlich NEUGIER: Platz 3 = Punkte + NEUGIER * (Unsicherheit des Modells über das Werk, 0..1).
# Der Bonus wurde danach verworfen und aus dem Programm entfernt. Runde 1 ist deshalb nur mit NEUGIER 0 nachrechenbar,
# die übrigen Zeilen in gitter_b_1.json sind das damalige Protokoll.
from teil_b import *
if __name__ == "__main__":
    V = {"alt": (ALT, {})}
    runde = sys.argv[3] if len(sys.argv) > 3 else "1"
    if runde == "1":
        for weite in (2.4, 1.2, .6):
            for muede in (.04, .08):
                for viel, neug in ((.15, 0),): V[f"W{weite} M{muede} V{viel} N{neug}"] = (NEU, {"WEITE": weite, "MUEDE_JE": muede, "MUEDE_TAGE": 14, "MUEDE_MAX": .3, "VIELFALT": viel})
    elif runde == "3":      # nach dem Bezug auf die Bibliothek
        for weite in (.8, 1.2, 1.8, 2.4): V[f"W{weite}"] = (NEU, {"WEITE": weite})
    else:
        for weite, muede, tage, viel in ((1.2, .12, 14, .15), (1.2, .18, 14, .15), (1.2, .12, 28, .15), (1.2, .08, 28, .15), (1.2, .12, 14, .1), (.8, .12, 28, .15), (.8, .18, 14, .1), (.8, .18, 21, .1)):
            V[f"W{weite} M{muede} T{tage} V{viel}"] = (NEU, {"WEITE": weite, "MUEDE_JE": muede, "MUEDE_TAGE": tage, "MUEDE_MAX": .6, "VIELFALT": viel})
    r = ("nie", "einer der drei"); t = tafel(laufen(sys.argv[1], False, int(sys.argv[2]), 33, V, r), V, r)
    (HIER / f"ergebnisse/gitter_b_{runde}{'' if runde == '3' else '_neu'}.json").write_text(json.dumps({k: {a: round(b["mittel"], 4) for a, b in v.items()} for k, v in t.items()}, indent=1))
    for v in V: print(f"{v:26}", *[f"| {q[:5]} titel {t[f'{q}|{v}']['titel']['mittel']:.0f} note {t[f'{q}|{v}']['note']['mittel']:.3f} P1 {t[f'{q}|{v}']['note_platz1']['mittel']:.3f} P3 {t[f'{q}|{v}']['note_platz3']['mittel']:.3f} eig {t[f'{q}|{v}']['eigenschaften']['mittel']:.1f} innen {t[f'{q}|{v}']['innen']['mittel']:.2f} gut {t[f'{q}|{v}']['unerwartet_gut']['mittel']:.3f}/{t[f'{q}|{v}']['unerwartet_gut_titel']['mittel']:.1f} grob {t[f'{q}|{v}']['grob']['mittel']:.2f} schl {t[f'{q}|{v}']['schlecht']['mittel']:.3f}" for q in r])
