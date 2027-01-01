"""Empfehlungssystem. Regelbasiert, vollständig nachvollziehbar, ohne KI und ohne Netz.

Ablauf: 1. Tore (harte Gründe, etwas heute nicht zu zeigen)
        2. Punkte aus getrennten Teilen: Situation vor Geschmack vor Watchlist
        3. Auswahl von höchstens drei Titeln, die sich unterscheiden
        4. Begründung nur aus Daten, die wirklich vorliegen
Das Erscheinungsjahr geht nirgends in die Punkte ein (Profil: "Stil vor Alter").
"""
from __future__ import annotations
import hashlib, json, math
from datetime import date, datetime, timedelta
from saat.merkmale import ARTEN, WIRKUNGEN
from . import lernen
from .db import Datenbank, jetzt

GEWICHTE = {"situation": .42, "geschmack": .28, "watchlist": .10, "optik": .08, "mittendrin": .06, "verfuegbar": .04}
ENERGIE = {"leer": {1: 1, 2: .5, 3: 0}, "mittel": {1: .8, 2: 1, 3: .55}, "wach": {1: .6, 2: .9, 3: 1}}
SCHWERE = {"traurig": {1: 1, 2: .6, 3: .2}, "gereizt": {1: 1, 2: .7, 3: .35}, "rastlos": {1: .9, 2: .9, 3: .6},
           "neugierig": {1: .8, 2: 1, 3: .8}, "neutral": {1: .9, 2: 1, 3: .8}}
BILDSCHIRM = {"film", "serie", "anime"}
LESEN = {"buch", "manga"}
STIMMUNGEN = ["neutral", "gereizt", "traurig", "rastlos", "neugierig"]
FAVORIT, UNINTERESSANT = 9.5, 3.0          # was ein Stern ohne Note und ein „grundsätzlich nicht“ ungefähr bedeuten
# Gewählt an echten Lesern, siehe docs/EMPFEHLUNG-BERICHT.md. Nicht nach Gefühl ändern
MUEDE_TAGE, MUEDE_JE, MUEDE_MAX = 28, .08, .40   # Gedächtnis für Gezeigtes: verblasst alle 28 Tage um die Hälfte
WEITE = 1.2                                # Umrechnung der Notenpunkte in 0..1
VIELFALT = .15                             # Abzug für Ähnliches auf Platz 2 und 3


def lage_pruefen(l: dict | None) -> dict:
    """Macht aus beliebiger Eingabe eine gültige Lage. Unbekanntes wird ignoriert."""
    l = l or {}
    def eins(k, werte, sonst): return l.get(k) if l.get(k) in werte else sonst
    arten = [a for a in (l.get("arten") or []) if a in ARTEN]
    zeit = l.get("zeit")
    return {"zeit": zeit if isinstance(zeit, int) and not isinstance(zeit, bool) and 5 <= zeit <= 600 else None,
            "energie": eins("energie", ENERGIE, "mittel"), "modus": eins("modus", ("dabei", "nebenbei"), "dabei"),
            "stimmung": eins("stimmung", STIMMUNGEN, "neutral"), "wirkung": eins("wirkung", WIRKUNGEN, None), "arten": arten}


def lage_vorschlag(wann: datetime, letzte: dict | None = None) -> dict:
    """Startwerte, damit ein einziger Klick genügt. Abends wird Erschöpfung angenommen."""
    abend = wann.hour >= 18 or wann.hour < 5
    spaet = wann.hour >= 22 or wann.hour < 5
    return lage_pruefen({"energie": "leer" if abend else "mittel", "zeit": 60 if spaet else 120, "modus": "dabei",
                         "arten": (letzte or {}).get("arten")})


# ---------- Geschmack ----------
class Geschmack(dict):
    """Eigenschaft -> Stand. `mitte` ist der durchschnittliche Geschmackswert der Bibliothek.

    Wer im Interview viel Gutes nennt, findet fast alles gut. Ohne diesen Bezug drängen sich dann alle Titel am oberen Ende.
    """
    mitte = 0.0


def geschmack(db: Datenbank) -> Geschmack:
    """Startstufe aus dem Interview plus Gelerntes. Wird immer frisch berechnet, daher jederzeit umkehrbar.

    Gelernt wird nur aus Bewertungen, Favoriten und "grundsätzlich uninteressant".
    "Heute nicht", "mit Untertiteln später" und "schon gesehen" zählen ausdrücklich nicht.
    """
    werke = {}
    for r in db.alle("""SELECT m.werk_id, m.merkmal, m.gewicht, e.bewertung, e.favorit FROM eintrag e
                        JOIN werk_merkmal m USING(werk_id) WHERE e.bewertung IS NOT NULL OR e.favorit=1 OR e.zustand='uninteressant'"""):
        note = r["bewertung"] if r["bewertung"] is not None else 0 if r["favorit"] else UNINTERESSANT
        werke.setdefault(r["werk_id"], ({}, max(note, FAVORIT) if r["favorit"] else note, r["bewertung"] is not None))[0][r["merkmal"]] = r["gewicht"]
    merkmale = {m["schluessel"]: m for m in db.alle("SELECT * FROM merkmal")}
    start = {k: m["eigen"] if m["eigen"] is not None else m["start"] for k, m in merkmale.items()}
    gelernt = lernen.schaetzen(start, list(werke.values()))
    zahl = {}
    for x, _, _ in werke.values():
        for k in x: zahl[k] = zahl.get(k, 0) + 1
    g = Geschmack({k: {**m, "gelernt": round(gelernt.get(k, 0), 3), "belege": zahl.get(k, 0), "gesamt": round(start[k] + gelernt.get(k, 0), 3)}
                      for k, m in merkmale.items()})
    bibliothek = {}
    for r in db.alle("SELECT m.werk_id, m.merkmal, m.gewicht FROM werk_merkmal m JOIN werk w ON w.id=m.werk_id WHERE w.geloescht=0 AND w.versteckt=0"):
        bibliothek.setdefault(r["werk_id"], {})[r["merkmal"]] = r["gewicht"]
    if bibliothek: g.mitte = sum(rohwert([g[m]["gesamt"] * n for m, n in x.items() if m in g]) for x in bibliothek.values()) / len(bibliothek)
    return g


def rohwert(beitraege: list[float]) -> float:
    """Summe in Notenpunkten, geteilt durch die Wurzel der wirksamen Anzahl.

    Neutrales zählt nicht mit, und viele kleine Beiträge schlagen nicht einen großen."""
    betrag = sum(map(abs, beitraege))
    return sum(beitraege) * min(1, math.sqrt(sum(b * b for b in beitraege)) / betrag) if betrag else 0.0


# ---------- Laden ----------
def werke_laden(db: Datenbank, heute: datetime | None = None) -> list[dict]:
    heute = heute or datetime.now()
    ws = {w["id"]: w for w in db.alle("SELECT * FROM werk WHERE geloescht=0")}
    for w in ws.values():
        w.update(wirkungen=json.loads(w["wirkungen"]), genres=json.loads(w["genres"]), merkmale={}, angebote=[], e={}, sperren=[], gezeigt=0)
    for m in db.alle("SELECT werk_id,merkmal,gewicht FROM werk_merkmal"): ws[m["werk_id"]]["merkmale"][m["merkmal"]] = m["gewicht"]
    for a in db.alle("SELECT * FROM angebot"): ws[a["werk_id"]]["angebote"].append(a)
    for e in db.alle("SELECT * FROM eintrag"): ws[e["werk_id"]]["e"] = e
    for r in db.alle("SELECT werk_id,art,bis FROM rueckmeldung WHERE bis > ?", heute.isoformat(timespec="seconds")): ws[r["werk_id"]]["sperren"].append(r)
    for r in db.alle("SELECT DISTINCT werk_id, substr(am,1,10) tag FROM empfohlen WHERE am > ?", (heute - timedelta(days=6 * MUEDE_TAGE)).isoformat()):
        ws[r["werk_id"]]["gezeigt"] += .5 ** (max(0, (heute.date() - date.fromisoformat(r["tag"])).days) / MUEDE_TAGE)
    return list(ws.values())


# ---------- Tore ----------
def braucht_ton(lage): return lage["energie"] == "leer" or lage["modus"] == "nebenbei"


def ton_stand(w, sprachen) -> str:
    """ja / wahrscheinlich / nein / unbekannt: Ist das ohne Untertitel zu verstehen?

    „ja“ gibt es nur mit Nachweis oder eigener Bestätigung. Eine Einschätzung aus dem Startkatalog bleibt „wahrscheinlich“."""
    if w["art"] not in BILDSCHIRM: return "ja"
    if w["sprache"] and w["sprache"] in sprachen: return "ja"
    if "de" in sprachen and w["ton_de"] in ("ja", "wahrscheinlich"): return w["ton_de"]
    return "nein" if w["ton_de"] in ("nein", "teilweise") else "unbekannt"


def tor(w, lage, einst, heute: datetime) -> str | None:
    """Erster Grund, warum ein Titel heute nicht in Frage kommt, sonst None."""
    e = w["e"]
    if w["versteckt"]: return "versteckt"
    if e.get("zustand") == "uninteressant" or e.get("neigung") == "negativ": return "uninteressant"
    if w["jahr"] and w["jahr"] > heute.year or w["status"] == "angekuendigt": return "nicht_erschienen"
    if e.get("kenntnis") == "genannt" and not e.get("zustand") and not e.get("merken") or e.get("zustand") in ("fertig", "abgebrochen"):
        trost = lage["energie"] == "leer" or lage["stimmung"] == "traurig" or lage["wirkung"] == "geborgen"
        if e.get("zustand") == "abgebrochen" or not (e.get("komfort") and trost): return "schon_gesehen" if e.get("zustand") else "kenntnis_offen"
    if any(s["art"] == "heute_nicht" for s in w["sperren"]): return "heute_nicht"
    if lage["arten"]:
        if w["art"] not in lage["arten"]: return "art"
    elif w["art"] == "musik": return "art"
    if lage["modus"] == "nebenbei" and w["art"] in LESEN | {"spiel"}: return "nicht_nebenbei"
    if braucht_ton(lage):
        if e.get("mit_untertiteln"): return "untertitel_spaeter"
        t = ton_stand(w, einst["tonsprachen"])
        if t not in ("ja", "wahrscheinlich"): return "ton_" + t
    if lage["energie"] == "leer" and w["anspruch"] == 3 and e.get("zustand") != "aktiv": return "zu_anspruchsvoll"
    if lage["zeit"]:
        if w["minuten"] and w["art"] in BILDSCHIRM and w["minuten"] > lage["zeit"] + 5: return "zu_lang"
        if not w["minuten"] and w["art"] == "film" and lage["zeit"] < 120: return "laenge_unbekannt"
    return None


# ---------- Punkte ----------
def situation(w, lage) -> float:
    an, sw = w["anspruch"] or 2, w["schwere"] or 2
    energie = ENERGIE[lage["energie"]][an]
    schwer = SCHWERE[lage["stimmung"]][sw]
    if lage["energie"] == "leer" and lage["stimmung"] == "neutral": schwer = {1: 1, 2: .7, 3: .35}[sw]
    if lage["wirkung"] == "bewegt" and sw >= 2: schwer = max(schwer, .8)
    wi = w["wirkungen"]
    if lage["wirkung"]: wirk = 1 if wi[:1] == [lage["wirkung"]] else .8 if lage["wirkung"] in wi else .12
    else:
        wirk = .6
        if lage["stimmung"] == "neugierig" and "staunen" in wi: wirk = .9
        if lage["stimmung"] == "rastlos" and "spannung" in wi: wirk = .9
        if lage["stimmung"] in ("traurig", "gereizt") and {"geborgen", "lachen"} & set(wi): wirk = .9
    if w["art"] not in BILDSCHIRM or not lage["zeit"]: zeit = .7
    elif not w["minuten"]: zeit = .4
    else: zeit = .6 + .4 * min(1, w["minuten"] / lage["zeit"]) if w["art"] == "film" else .9
    return .3 * energie + .2 * schwer + .35 * wirk + .15 * zeit


def geschmack_punkte(w, lage, g) -> tuple[float, list]:
    """0..1 und die Liste (merkmal, beitrag). Romanze zählt bei gewünschter leichter Unterhaltung nicht negativ."""
    leicht_ok = "leicht" in w["merkmale"] and (lage["energie"] == "leer" or lage["wirkung"] in ("geborgen", "lachen"))
    teile = []
    for m, gew in w["merkmale"].items():
        if m not in g: continue
        b = g[m]["gesamt"] * gew
        if m == "romanze_dominant" and leicht_ok: b = max(b, 0)
        teile.append((m, round(b, 3)))
    return .5 + .5 * math.tanh((rohwert([b for _, b in teile]) - getattr(g, "mitte", 0)) / WEITE), sorted(teile, key=lambda t: -abs(t[1]))


def wuerfel(w, tag: str) -> float:
    """Kleine tägliche Abwechslung (höchstens ±0,03), am selben Tag stabil."""
    return (hashlib.sha256(f"{tag}:{w['id']}".encode()).digest()[0] / 255 - .5) * .06


def bewerten(w, lage, g, einst, heute: datetime) -> dict:
    e, tp = w["e"], geschmack_punkte(w, lage, g)
    meine = {a.lower() for a in einst["anbieter"]}
    hat = {a["anbieter"].lower() for a in w["angebote"]}
    verf = .5 if not meine or not hat else 1 if meine & hat else 0
    teile = {"situation": situation(w, lage), "geschmack": tp[0], "watchlist": float(bool(e.get("merken"))),
             "optik": ((w["bild"] or 2) - 1) / 2, "mittendrin": float(e.get("zustand") == "aktiv"), "verfuegbar": verf}
    punkte = {k: round(GEWICHTE[k] * v, 4) for k, v in teile.items()}
    abzug = {}
    if w["status"] == "abgesetzt" and w["ende"] == "offen" and e.get("zustand") is None: abzug["absetzung"] = -.06
    if w["gezeigt"]: abzug["wiederholung"] = -round(min(MUEDE_MAX, MUEDE_JE * w["gezeigt"]), 4)
    # Nebenbei ist eine falsche Annahme zur Tonspur teurer, deshalb gehen bestätigte Titel vor
    if braucht_ton(lage) and ton_stand(w, einst["tonsprachen"]) == "wahrscheinlich": abzug["ton_unbestaetigt"] = -.12 if lage["modus"] == "nebenbei" else -.03
    if w["herkunft"] == "entdeckt": abzug["wenig_bekannt"] = -.05
    abwechslung = round(wuerfel(w, heute.date().isoformat()), 4)
    return {"teile": punkte, "abzug": abzug, "abwechslung": abwechslung, "merkmale": tp[1],
            "summe": round(sum(punkte.values()) + sum(abzug.values()) + abwechslung, 4)}


# ---------- Auswahl ----------
def aehnlich(a, b) -> float:
    """Gemeinsames durch alles, nach Stärke gewogen: Was nur mitschwingt, macht zwei Werke nicht ähnlich."""
    x, y = a["merkmale"], b["merkmale"]; alle = x.keys() | y.keys()
    return sum(min(x.get(m, 0), y.get(m, 0)) for m in alle) / sum(max(x.get(m, 0), y.get(m, 0)) for m in alle) if alle else 0


def empfehlen(db: Datenbank, lage: dict, eine=False, heute: datetime | None = None, merken=True, ohne=()) -> dict:
    heute, lage, einst = heute or datetime.now(), lage_pruefen(lage), db.einstellungen()
    g, werke = geschmack(db), werke_laden(db, heute)
    raus, rein = {}, []
    for w in werke:
        grund = "schon_gezeigt" if w["id"] in ohne else tor(w, lage, einst, heute)
        if grund: raus.setdefault(grund, []).append(w)
        else: rein.append((w, bewerten(w, lage, g, einst, heute)))
    rein.sort(key=lambda t: -t[1]["summe"])
    gewaehlt = []
    if rein:
        gewaehlt.append((*rein[0], "favorit"))
    if not eine:
        def rest(): return [t for t in rein if all(t[0]["id"] != x[0]["id"] for x in gewaehlt)]
        def abstand(t): return t[1]["summe"] - sum(VIELFALT * aehnlich(t[0], x[0]) + .05 * (t[0]["art"] == x[0]["art"]) for x in gewaehlt)
        if rest(): gewaehlt.append((*max(rest(), key=abstand), "alternative"))
        # Dritter Platz: bewusster Seitenweg gegen die Filterblase, aber nur wenn er in die Lage passt
        neu = [t for t in rest() if not t[0]["e"].get("merken") and not t[0]["e"].get("neigung") and not t[0]["e"].get("zustand")
               and not t[0]["e"].get("komfort") and t[1]["summe"] > rein[0][1]["summe"] - .22]
        if neu and einst["neues_zeigen"]:
            gewaehlt.append((*max(neu, key=abstand), "seitenweg"))
        elif rest(): gewaehlt.append((*max(rest(), key=abstand), "alternative"))
    lieblinge = [w for w in werke if w["e"].get("neigung") == "positiv" or (w["e"].get("bewertung") or 0) >= 8]
    aus = []
    for platz, (w, p, rolle) in enumerate(gewaehlt, 1):
        aus.append({"werk_id": w["id"], "rolle": rolle, "punkte": p, "text": begruenden(w, p, lage, g, einst, lieblinge, rolle)})
        if merken:
            db.tu("INSERT INTO empfohlen(werk_id,lage,platz,punkte,am) VALUES(?,?,?,?,?)", w["id"], json.dumps(lage), platz, p["summe"], heute.isoformat(timespec="seconds"))
    zurueck = [w for w in raus.get("ton_unbekannt", []) + raus.get("ton_nein", []) + raus.get("untertitel_spaeter", []) if w["e"].get("merken")]
    return {"lage": lage, "vorschlaege": aus, "im_rennen": len(rein), "ausgeklammert": {k: len(v) for k, v in raus.items()},
            "zurueckgestellt": [{"werk_id": w["id"], "titel": w["titel"], "ton": ton_stand(w, einst["tonsprachen"])} for w in zurueck]}


def vertrautheit(werke) -> dict:
    """Wie oft ein Merkmal in bereits Gesehenem, Gemochtem oder Bewertetem vorkommt."""
    z = {}
    for w in werke:
        if w["e"].get("zustand") in ("fertig", "aktiv") or w["e"].get("bewertung"):
            for m in w["merkmale"]: z[m] = z.get(m, 0) + 1
    return z


# ---------- Begründung ----------
def aufzaehlung(t): return t[0] if len(t) == 1 else ", ".join(t[:-1]) + " und " + t[-1]


def dauer(m): return f"{m} Minuten" if m < 100 else f"{m // 60} Std. {m % 60} Min." if m % 60 else f"{m // 60} Stunden"


def begruenden(w, p, lage, g, einst, lieblinge, rolle) -> dict:
    """Nur Aussagen, die durch Daten gedeckt sind. Handlung kommt ausschließlich aus dem geprüften Satz."""
    e, jetzt_, du = w["e"], [], []
    # Situation
    leicht = {1: "verlangt dir wenig ab", 2: "will etwas Aufmerksamkeit", 3: "fordert volle Konzentration"}.get(w["anspruch"])
    if w["minuten"] and w["art"] in BILDSCHIRM:
        was = "Der Film dauert" if w["art"] == "film" else "Eine Folge dauert"
        jetzt_.append(f"{was} {'rund ' if w['art'] != 'film' else ''}{dauer(w['minuten'])}" + (f" und {leicht}." if leicht else "."))
    elif leicht: jetzt_.append({"buch": "Das Buch", "manga": "Der Manga", "spiel": "Das Spiel", "musik": "Die Musik"}.get(w["art"], "Der Titel") + f" {leicht}.")
    if lage["wirkung"] and lage["wirkung"] in w["wirkungen"]:
        jetzt_.append(f"Passt zu deinem Wunsch nach {WIRKUNGEN[lage['wirkung']] if lage['wirkung'] != 'bewegt' else 'etwas, das dich bewegt'}.")
    elif lage["stimmung"] == "traurig" and w["schwere"] == 1: jetzt_.append("Bleibt leicht, wenn der Tag es nicht war.")
    elif lage["stimmung"] == "gereizt" and w["schwere"] == 1: jetzt_.append("Ohne zusätzliche Anspannung.")
    # Geschmack
    gut = [g[m]["name"] for m, b in p["merkmale"] if b >= .4 and g[m]["stufe"] != "hypothese"][:3]
    if e.get("zustand") == "aktiv":
        du.append("Du bist schon mittendrin" + (f", zuletzt Folge {e['folge']}" + (f" in Staffel {e['staffel']}" if e.get("staffel") else "") if e.get("folge") else "") + ".")
    if e.get("merken"): du.append("Steht auf deiner Watchlist.")
    if e.get("zustand") == "fertig": du.append("Kennst du schon, und genau darum geht es heute.")
    elif e.get("kenntnis") == "genannt": du.append("Hast du als Beispiel genannt.")
    if len(gut) > 1: du.append(f"Hier treffen sich {aufzaehlung(gut)}, alles aus deinem Profil.")
    elif gut: du.append(f"Im Kern steht {gut[0]}, und das liegt dir laut Profil.")
    nah = sorted(((aehnlich(w, l), l["titel"]) for l in lieblinge if l["id"] != w["id"]), reverse=True)
    if nah and nah[0][0] >= .34: du.append(f"Am ehesten verwandt mit {nah[0][1]}.")
    if rolle == "seitenweg":
        hyp = [g[m]["name"] for m, _ in p["merkmale"] if g[m]["stufe"] == "hypothese"]
        du.append("Ein bewusster Seitenweg abseits deiner Liste." + (f" Nebenbei ein Test, ob dich {hyp[0]} reizt." if hyp else ""))
    if w["herkunft"] == "entdeckt": du.append("Neu entdeckt. Bekannt sind nur die Genres, die Einschätzung ist entsprechend grob.")
    if not du: du.append("Dein Profil sagt dazu wenig. Der Titel passt vor allem zu deiner Lage.")
    return {"satz": w["satz"] or "", "jetzt": " ".join(jetzt_), "du": " ".join(du), "huerden": huerden(w, lage, einst)}


def huerden(w, lage, einst) -> list[str]:
    h = [w["huerde"]] if w["huerde"] else []
    text = (w["huerde"] or "").lower()
    if w["status"] == "abgesetzt" and not any(x in text for x in ("abgesetzt", "beendet", "nicht fortgesetzt")): h.append("Die Serie wurde abgesetzt.")
    if w["art"] in BILDSCHIRM:
        t = ton_stand(w, einst["tonsprachen"])
        if t == "wahrscheinlich": h.append("Die deutsche Tonspur ist wahrscheinlich, aber nicht bestätigt.")
        if t == "unbekannt": h.append("Ob es eine deutsche Tonspur gibt, ist ungeprüft.")
        if t == "nein" and not braucht_ton(lage): h.append("Mit Untertiteln.")
        if not w["minuten"]: h.append("Die Laufzeit ist nicht bekannt.")
        if not w["angebote"]: h.append("Wo es gerade läuft, ist ungeprüft.")
        elif einst["anbieter"] and not {a["anbieter"].lower() for a in w["angebote"]} & {a.lower() for a in einst["anbieter"]}:
            h.append("Läuft nach letztem Stand nicht bei deinen Anbietern.")
    return h
