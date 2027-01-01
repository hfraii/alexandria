"""„Ich vermisse dieses Gefühl“: Empfehlungen nach ausgewählten Eigenschaften eines Werks, quer durch alle Medien.

Gezählt wird nur, was du auswählst. Seltene Eigenschaften wiegen mehr als häufige, denn sie machen das Gefühl aus.
Was bei einem Werk nicht vermerkt ist, gilt als unbekannt und nicht als „fehlt“. So steht es auch in der Begründung.
Dein allgemeiner Geschmack ordnet nur gleich gute Treffer. Bekanntheit spielt keine Rolle.
"""
from __future__ import annotations
import math, re
from saat.merkmale import ARTEN, DEFINITION, GRUPPEN, MERKMALE, NICHT_WAEHLBAR, STAERKEN
from . import empfehlung as E, fundus as F
from .quellen.basis import einfach

NAME = {k: n for k, n, _ in MERKMALE}
GRUPPE = {k: g for k, _, g in MERKMALE}
WAEHLBAR = [k for k, _, _ in MERKMALE if k not in NICHT_WAEHLBAR]
WOHER = {"redaktion": "einschaetzung", "genre": "belegt", "du": "du"}      # Genre und Thema stehen so in der Quelle, der Rest ist eine Einschätzung
MINDESTENS = .5


def stufe(gewicht) -> int: return min(STAERKEN, key=lambda n: abs(STAERKEN[n] - gewicht))


def herkunft(db, wid) -> dict: return {r["merkmal"]: WOHER.get(r["herkunft"], "einschaetzung") for r in db.alle("SELECT merkmal,herkunft FROM werk_merkmal WHERE werk_id=?", wid)}


def seltenheit(werke) -> dict:
    """Gewicht je Eigenschaft. Nur aus den von Hand gedeuteten Werken, weil Genredaten die feinen Eigenschaften gar nicht kennen."""
    fein = [w for w in werke if w["herkunft"] == "katalog"] or werke; n = len(fein) or 1; zahl = {}
    for w in fein:
        for m in w["merkmale"]: zahl[m] = zahl.get(m, 0) + 1
    return {k: round(math.log((n + 8) / (zahl.get(k, 0) + 4)), 3) for k in WAEHLBAR}


def auswahl(db, wid) -> dict:
    """Was an einem Werk auswählbar ist. Vorgeschlagen sind drei prägende Eigenschaften."""
    werke = E.werke_laden(db); w = next((w for w in werke if w["id"] == wid), None)
    if not w: raise LookupError("Titel nicht gefunden")
    s, her = seltenheit(werke), herkunft(db, wid)
    da = sorted((k for k in w["merkmale"] if k in s), key=lambda k: -w["merkmale"][k] * s[k])
    je = list({GRUPPE[k]: k for k in reversed(da)}.values())[::-1]; je.sort(key=da.index)      # aus drei verschiedenen Gruppen, sonst beschreibt man dreimal dasselbe
    return {"werk": {k: w[k] for k in ("id", "titel", "art", "jahr", "cover", "minuten", "folgen")}, "vorschlag": (je + [k for k in da if k not in je])[:3], "gruppen": GRUPPEN,
            "eigenschaften": [{"schluessel": k, "name": NAME[k], "gruppe": GRUPPE[k], "text": DEFINITION.get(k), "staerke": stufe(w["merkmale"][k]), "herkunft": her[k]} for k in da],
            "weitere": [{"schluessel": k, "name": NAME[k], "gruppe": GRUPPE[k], "text": DEFINITION.get(k)} for k in WAEHLBAR if k not in w["merkmale"]]}


def reihe(w) -> str:
    """Grober Name der Reihe, damit Fortsetzungen und Verfilmungen desselben Stoffs nicht als Entdeckung gelten."""
    t = re.split(r"[:(]|\s[–-]\s", w["titel"])[0]; t = re.sub(r"\s+(\d+|[IVX]+|Part \w+|Teil \w+|Staffel \d+)$", "", t.strip(), flags=re.I)
    return einfach(re.sub(r"^(der|die|das|the|a|an)\s+", "", t, flags=re.I))


def gleiche_reihe(a, b) -> bool:
    x, y = {reihe(a), einfach(a.get("original"))} - {""}, {reihe(b), einfach(b.get("original"))} - {""}
    return bool(x & y) or any(len(k) >= 5 and l.startswith(k) for p, q in ((x, y), (y, x)) for k in p for l in q)


def deckung(hat: dict, will: dict, ganz: float) -> float: return sum(will[k] * min(1, hat[k] / .75) for k in will if k in hat) / ganz


def finden(db, d: dict, fund: F.Fundus | None = None, hoechstens=12) -> dict:
    will = [k for k in dict.fromkeys(d.get("merkmale") or []) if k in NAME and k in WAEHLBAR][:8]
    ohne = {k for k in d.get("ohne") or [] if k in NAME}; arten = [a for a in d.get("arten") or [] if a in ARTEN]
    if not will: raise ValueError("Wähle mindestens eine Eigenschaft aus.")
    werke, g = E.werke_laden(db), E.geschmack(db)
    s = seltenheit(werke); w_ = {k: max(.35, s[k]) for k in will}; ganz = sum(w_.values())
    anker = next((w for w in werke if w["id"] == d.get("werk_id")), None)
    def erlaubt(w, hat): return (not arten or w["art"] in arten) and not any(hat.get(k, 0) >= STAERKEN[1] for k in ohne) and not (anker and gleiche_reihe(anker, w))
    fein, grob, bekannt, her = [], [], 0, {}
    for r in db.alle("SELECT DISTINCT werk_id,herkunft FROM werk_merkmal"): her.setdefault(r["werk_id"], []).append(WOHER.get(r["herkunft"], "einschaetzung"))
    for w in werke:
        if w["versteckt"] or anker and w["id"] == anker["id"] or not erlaubt(w, w["merkmale"]): continue
        c = deckung(w["merkmale"], w_, ganz)
        if c < MINDESTENS: continue
        e = w["e"]
        if e.get("zustand") in ("uninteressant", "abgebrochen") or e.get("neigung") == "negativ": continue
        if (e.get("zustand") == "fertig" or e.get("kenntnis") == "genannt") and not d.get("auch_bekanntes"): bekannt += 1; continue
        (fein if any(v != "belegt" for v in her[w["id"]]) else grob).append((c, w, None))
    if fund:
        regal = F.im_regal(fund, db); hat = {}
        for r in fund.alle(f"SELECT qid,merkmal,staerke FROM eigenschaft WHERE merkmal IN ({','.join('?' * len(will))})", *will): hat.setdefault(r["qid"], {})[r["merkmal"]] = STAERKEN[r["staerke"]]
        gut = sorted(((deckung(h, w_, ganz), q) for q, h in hat.items() if q not in regal), key=lambda t: (-t[0], t[1])); gut = [x for x in gut if x[0] >= MINDESTENS][:400]
        for i in range(0, len(gut), 200):
            teil = dict((q, c) for c, q in gut[i:i + 200]); frage = ",".join("?" * len(teil)); alles = {}
            for r in fund.alle(f"SELECT qid,merkmal,staerke FROM eigenschaft WHERE qid IN ({frage})", *teil): alles.setdefault(r["qid"], {})[r["merkmal"]] = STAERKEN[r["staerke"]]
            for w in fund.alle(f"SELECT * FROM werk WHERE qid IN ({frage})", *teil):
                if erlaubt(w, alles[w["qid"]]): grob.append((teil[w["qid"]], {**w, "merkmale": alles[w["qid"]], "e": {}}, w["qid"]))
    def rang(t): return t[0] + .06 * (E.geschmack_punkte(t[1], E.lage_pruefen({}), g)[0] - .5)
    def bunt(l, n):
        """Verschiedene Medien bevorzugen und je Reihe nur ein Werk."""
        l, aus = sorted(l, key=lambda t: (-rang(t), t[1]["titel"]))[:120], []
        while l and len(aus) < n:
            t = max(l, key=lambda t: rang(t) - .05 * sum(x[1]["art"] == t[1]["art"] for x in aus)); l = [x for x in l if x is not t and not gleiche_reihe(x[1], t[1])]; aus.append(t)
        return aus
    def karte(t):
        c, w, qid = t
        teilt, offen = [k for k in will if k in w["merkmale"]], [k for k in will if k not in w["merkmale"]]
        return {"id": None if qid else w["id"], "qid": qid, **{k: w.get(k) for k in ("titel", "original", "art", "jahr", "minuten", "folgen", "cover", "satz")}, "deckung": round(c, 2), "teilt": [{"name": NAME[k], "staerke": stufe(w["merkmale"][k])} for k in teilt],
                "offen": [NAME[k] for k in offen], "anders": unterschied(anker, w) if anker else [], "zustand": w["e"].get("zustand"), "merken": bool(w["e"].get("merken"))}
    return {"will": [{"schluessel": k, "name": NAME[k]} for k in will], "treffer": [karte(t) for t in bunt(fein, hoechstens)], "grob": [karte(t) for t in bunt(grob, 8)], "bekannt": bekannt, "gesamt": len(fein) + len(grob)}


def unterschied(a, b) -> list[str]:
    """Woran man merkt, dass es trotzdem etwas anderes ist. Nur wo beide Werte vorliegen."""
    aus = []
    for k, mehr, weniger in (("schwere", "schwerer", "leichter"), ("anspruch", "fordernder", "zugänglicher")):
        x, y = a.get(k), b.get(k)
        if x and y and x != y: aus.append(mehr if y > x else weniger)
    return aus
