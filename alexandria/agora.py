"""Agora: worüber gerade gesprochen wird.

Vier Fragen, vier getrennte Werte, nie zusammengerechnet und nie mit deinem Geschmack vermischt:
  Popularität  Wie viele schauen hin?            Wikipedia-Abrufe, Plätze bei AniList und TMDB
  Wachstum     Wird es gerade mehr?              letzte 7 Tage gegen die 90 davor, nur Wikipedia
  Resonanz     Mögen es die, die es kennen?      Durchschnittsnoten mit Zahl der Stimmen, AniList und TMDB
  Streit       Gehen die Meinungen auseinander?  Streuung der Einzelnoten, nur AniList
Fehlt eine Messung, steht dort „keine Daten“. Der Anlass eines Anstiegs geht aus keiner der Zahlen hervor.
"""
from __future__ import annotations
import math, re
from datetime import date, timedelta
from saat.merkmale import NICHT_WAEHLBAR, STAERKEN
from . import empfehlung as E, fundus as F
from .db import jetzt
from .quellen.basis import QuelleFehler, einfach

TAGE, VERGLEICH, NACHFRAGEN = 7, 90, 45
# Grenzen sind gesetzt, nicht gemessen. Sie stehen deshalb hier an einer Stelle und in docs/AGORA.md.
WACHSTUM = ((3, "schnellt hoch"), (1.5, "wächst"), (.7, "gleichbleibend"), (0, "lässt nach"))
RESONANZ = ((80, "sehr gut"), (70, "gut"), (60, "gemischt"), (0, "verhalten"))
STREIT = ((21, "gespalten"), (17, "uneinig"), (0, "einig"))
ZIEHEN, MITTE = 200, 70          # bei wenigen Stimmen wird der Schnitt zur Mitte gezogen
MINDEST_STIMMEN = 50
ZUSATZ = {"film": r"film", "serie": r"(fernseh)?serie|tv series|miniseries|television", "anime": r"anime|fernsehserie|tv series", "manga": r"manga", "buch": r"roman|novel|buch|book", "spiel": r"(computer|video)?spiel|video game"}


def zuordner(db, f):
    """Findet zu einem Artikel das Werk. Über den Fundus eindeutig, sonst nur mit Klammerzusatz wie „(Film)“. Geraten wird nicht."""
    regal, nach = F.im_regal(f, db), {}
    for w in db.alle("SELECT id,titel,original,art,jahr FROM werk WHERE geloescht=0 AND versteckt=0"):
        for n in {einfach(w["titel"]), einfach(w["original"])} - {""}: nach.setdefault(n, []).append(w)
    def finde(sprache, artikel):
        r = f.eine(f"SELECT qid,art,titel,jahr FROM werk WHERE {'dewiki' if sprache == 'de' else 'enwiki'}=?", artikel)
        if r: return {"qid": r["qid"], "id": regal.get(r["qid"]), "art": r["art"], "titel": r["titel"], "jahr": r["jahr"]}
        m = re.fullmatch(r"(.+?) \((.+)\)", artikel)
        if not m: return None
        jahr = re.search(r"\b(1[89]|20)\d\d\b", m[2])
        l = [w for w in nach.get(einfach(m[1]), []) if re.search(ZUSATZ.get(w["art"], "$^"), m[2], re.I) and (not jahr or not w["jahr"] or abs(int(jahr[0]) - w["jahr"]) <= 1)]
        return {"qid": None, **{k: l[0][k] for k in ("id", "art", "titel", "jahr")}} if len(l) == 1 else None
    def name(t):
        """Für AniList und TMDB: erst die Kennung, dann Name, Art und Jahr."""
        r = f.eine("SELECT w.qid,w.art,w.titel,w.jahr FROM fremd x JOIN werk w USING(qid) WHERE x.quelle=? AND x.kennung=?", t["quelle"], str(t["kennung"]))
        if r: return {"qid": r["qid"], "id": regal.get(r["qid"]), "art": r["art"], "titel": r["titel"], "jahr": r["jahr"]}
        r = db.eine("SELECT w.id,w.art,w.titel,w.jahr FROM fremd_id x JOIN werk w ON w.id=x.werk_id WHERE x.quelle=? AND x.kennung=? AND w.geloescht=0", t["quelle"], str(t["kennung"]))
        if r: return {"qid": None, **r}
        for n in {einfach(x) for x in (t["titel"], t.get("original"))} - {""}:
            l = [w for w in nach.get(n, []) if F.verwandt(w["art"], t["art"]) and w["jahr"] and t.get("jahr") and abs(w["jahr"] - t["jahr"]) <= 1]
            if len(l) == 1: return {"qid": None, **{k: l[0][k] for k in ("id", "art", "titel", "jahr")}}
        return {"qid": None, "id": None, "art": t["art"], "titel": t["titel"], "jahr": t.get("jahr")}
    return finde, name


def schluessel(w, fremd=None): return f"q:{w['qid']}" if w["qid"] else f"w:{w['id']}" if w["id"] else f"x:{fremd}"


def holen(db, f, quellen_, stand, halt, heute: date | None = None) -> dict:
    q = {x.schluessel: x for x in quellen_}; finde, name = zuordner(db, f); aus, gut = {}, 0
    def nimm(w, fremd=None): return aus.setdefault(schluessel(w, fremd), {**w, "messung": {}, "genres": []})
    def versuch(tu):
        nonlocal gut
        try: r = tu(); gut += 1; return r
        except QuelleFehler as e:
            if str(e) not in stand["fehler"]: stand["fehler"].append(str(e))
    stand["gesamt"] = (2 * TAGE + NACHFRAGEN if "wikipedia" in q else 0) + ("anilist" in q) + ("tmdb" in q)
    if "wikipedia" in q: _wikipedia(q["wikipedia"], finde, nimm, versuch, stand, halt, heute or date.today())
    for k in ("anilist", "tmdb"):
        if k in q and not halt():
            for t in versuch(q[k].gespraech) or []:
                w = nimm(name(t), f"{k}:{t['kennung']}"); w["genres"] = w["genres"] or t.get("genres") or []; w["minuten"] = w.get("minuten") or t.get("minuten"); w["folgen"] = w.get("folgen") or t.get("folgen")
                w["messung"][k] = {"platz": t["platz"], "schnitt": t.get("schnitt"), "stimmen": sum(t["verteilung"].values()) if t.get("verteilung") else t.get("stimmen"), "verteilung": t.get("verteilung"), "url": t.get("url")}
            stand["fertig"] += 1
    if halt() or not gut: return {"gespraech": len(aus), "abgebrochen": True}      # lieber der alte vollständige Stand als ein halber
    f.merke("agora", list(aus.values()))
    return {"gespraech": len(aus)}


def _wikipedia(wp, finde, nimm, versuch, stand, halt, heute):
    funde, letzter = {}, {}
    for s in ("de", "en"):
        tag, n, leer = heute - timedelta(days=1), 0, 0
        while n < TAGE and leer < 4:
            if halt(): return
            top = versuch(lambda: wp.top(s, tag))
            if not top: leer += 1; tag -= timedelta(days=1); continue       # der jüngste Tag ist oft noch nicht ausgewertet
            letzter.setdefault(s, tag); n += 1; stand["fertig"] += 1
            for artikel, zahl in top.items(): funde[(s, artikel)] = funde.get((s, artikel), 0) + zahl
            tag -= timedelta(days=1)
    passend = [(z, s, a, w) for (s, a), z in funde.items() if (w := finde(s, a))]
    summe = {s: sum(z for (x, _), z in funde.items() if x == s) or 1 for s in ("de", "en")}
    passend.sort(key=lambda t: -t[0] / summe[t[1]])      # jede Sprache an sich selbst gemessen, sonst verdrängt Englisch alles
    stand["gesamt"] -= max(0, NACHFRAGEN - len(passend[:NACHFRAGEN]))
    for _, s, artikel, w in passend[:NACHFRAGEN]:
        if halt(): return
        v = versuch(lambda: wp.verlauf(s, artikel, letzter[s], TAGE + VERGLEICH)); stand["fertig"] += 1
        if not v: continue
        grenze = (letzter[s] - timedelta(days=TAGE - 1)).isoformat(); neu = [x for t, x in v.items() if t >= grenze]; alt = [x for t, x in v.items() if t < grenze]
        nimm(w)["messung"].setdefault("wikipedia", {})[s] = {"artikel": artikel, "abrufe": sum(neu), "tage": len(neu), "mittel_alt": round(sum(alt) / len(alt), 1) if len(alt) >= 60 else None, "von": grenze, "bis": letzter[s].isoformat()}


# ---------- Deuten ----------
def _stufe(wert, tafel): return next(t for g, t in tafel if wert >= g)


def deuten(m: dict) -> dict:
    """Aus Messungen werden vier Aussagen. Jede nennt ihre Quelle. None heißt: keine Daten."""
    wp = m.get("wikipedia") or {}; aus = {"popularitaet": [], "wachstum": None, "resonanz": None, "streit": None}
    for s, x in sorted(wp.items()): aus["popularitaet"].append({"quelle": f"Wikipedia {'deutsch' if s == 'de' else 'englisch'}", "wert": x["abrufe"], "text": f"{x['abrufe']:,} Abrufe in {x['tage']} Tagen".replace(",", "."), "bis": x["bis"]})
    for k, n in (("anilist", "AniList"), ("tmdb", "TMDB")):
        if k in m: aus["popularitaet"].append({"quelle": n, "wert": None, "text": f"Platz {m[k]['platz']} der Trends"})
    f = {s: x["abrufe"] / x["tage"] / x["mittel_alt"] for s, x in wp.items() if x["mittel_alt"] and x["tage"] >= 5}
    if f:
        s = max(f, key=lambda s: wp[s]["abrufe"]); aus["wachstum"] = {"faktor": round(f[s], 2), "text": _stufe(f[s], WACHSTUM), "quelle": f"Wikipedia {'deutsch' if s == 'de' else 'englisch'}", "offen": f[s] >= 2}
    q = max((k for k in ("anilist", "tmdb") if (m.get(k) or {}).get("schnitt") and (m[k].get("stimmen") or 0) >= MINDEST_STIMMEN), key=lambda k: m[k]["stimmen"], default=None)
    if q:
        x = m[q]; w = (x["schnitt"] * x["stimmen"] + MITTE * ZIEHEN) / (x["stimmen"] + ZIEHEN)
        aus["resonanz"] = {"wert": round(w), "text": _stufe(w, RESONANZ), "stimmen": x["stimmen"], "quelle": {"anilist": "AniList", "tmdb": "TMDB"}[q]}
    v = {float(k): n for k, n in ((m.get("anilist") or {}).get("verteilung") or {}).items()}; n = sum(v.values())
    if n >= MINDEST_STIMMEN:
        mittel = sum(k * x for k, x in v.items()) / n; streuung = math.sqrt(sum(x * (k - mittel) ** 2 for k, x in v.items()) / n)
        aus["streit"] = {"wert": round(streuung, 1), "text": _stufe(streuung, STREIT), "stimmen": n, "quelle": "AniList"}
    # Hype nur, wenn zwei unabhängige Quellen dasselbe sagen und es wächst. Eine allein ist ein Hinweis
    steigt = bool(aus["wachstum"] and aus["wachstum"]["faktor"] >= 1.5)
    aus["hype"] = "hype" if steigt and ("anilist" in m or "tmdb" in m) else "hinweis" if steigt or "anilist" in m or "tmdb" in m else None
    return aus


def passung(merkmale: dict, g: dict) -> dict:
    """Eigene Skala neben den vier Werten. Ohne bekannte Eigenschaften steht „unbekannt“."""
    teile = [(k, g[k]["gesamt"] * n) for k, n in merkmale.items() if k in g and abs(g[k]["gesamt"] * n) > .05]
    if not teile: return {"text": "unbekannt", "gruende": []}
    p, _ = E.geschmack_punkte({"merkmale": merkmale}, E.lage_pruefen({}), dict(g))      # dict: hier zählt das Gespräch für sich, nicht der Vergleich mit der Bibliothek
    gut = p >= .5; l = sorted((t for t in teile if (t[1] > 0) == gut and t[0] not in NICHT_WAEHLBAR), key=lambda t: -abs(t[1]))[:2]
    return {"text": "hoch" if p >= .8 else "mittel" if p >= .54 else "niedrig", "gruende": [g[k]["name"] for k, _ in l], "dafuer": gut}


def einstieg(w) -> str | None:
    """Der kleinste sinnvolle Anfang, um mitreden zu können."""
    m = w.get("minuten")
    if w["art"] == "film": return f"Ein Film, {E.dauer(m)}." if m else "Ein Film."
    if w["art"] in ("serie", "anime"): return "Die erste Folge" + (f", rund {E.dauer(m)}." if m else ".")
    return {"buch": "Die ersten Kapitel.", "manga": "Der erste Band.", "spiel": "Die erste Stunde."}.get(w["art"])


def zeigen(db, f) -> dict:
    roh, stand = f.gemerkt("agora"); g, werke = E.geschmack(db), {w["id"]: w for w in E.werke_laden(db)}; regal = F.im_regal(f, db) if roh else {}; aus = []
    for w in roh or []:
        wid = regal.get(w["qid"]) if w["qid"] else w["id"]; da = werke.get(wid); fw = f.eine("SELECT * FROM werk WHERE qid=?", w["qid"]) if w["qid"] else None
        if da and da["versteckt"]: continue
        if da: m = da["merkmale"]
        elif fw: m = {r["merkmal"]: STAERKEN[r["staerke"]] for r in f.alle("SELECT merkmal,staerke FROM eigenschaft WHERE qid=?", w["qid"])}
        else: m = {k: STAERKEN[n] for k, n in F.eigenschaften(w["genres"]).items()}
        x = {**(fw or {}), **w, **({k: da[k] for k in ("titel", "art", "jahr", "minuten", "cover", "satz")} if da else {})}
        link = next((v.get("url") for v in (w["messung"].get("anilist"), w["messung"].get("tmdb")) if v and v.get("url")), None)
        aus.append({**{k: x.get(k) for k in ("titel", "art", "jahr", "cover", "satz")}, "id": da["id"] if da else None, "qid": w["qid"], "url": link, "zustand": da["e"].get("zustand") if da else None, "merken": bool(da and da["e"].get("merken")),
                    **deuten(w["messung"]), "passung": passung(m, g), "einstieg": einstieg(x)})
    abrufe = lambda x: max((p["wert"] or 0 for p in x["popularitaet"]), default=0)
    aus.sort(key=lambda x: (-len(x["popularitaet"]), -abrufe(x), x["titel"]))
    return {"stand": stand, "gespraech": aus}
