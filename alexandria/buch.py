"""Das Änderungsbuch. Einzige Stelle, an der etwas dauerhaft geändert wird.

Jede Änderung ist ein Eintrag in `aenderung` (Gerät, laufende Nummer, Uhr, Ziel, Wert). Die Tabellen werk, eintrag,
verlauf usw. sind nur die daraus und aus dem mitgelieferten Katalog berechnete Ansicht. Darum lassen sich zwei
Geräte zusammenführen, ohne dass eines das andere überschreibt: Man vereinigt die Bücher und rechnet neu.

Wer gewinnt: Eine Änderung ersetzt alles, was das Gerät beim Schreiben schon kannte (`basis`). Das hängt an keiner
Uhr. Nur wenn zwei Geräte unabhängig voneinander geändert haben, entscheidet erst der Rang der Angabe und dann die Uhr.
"""
from __future__ import annotations
import hashlib, json, time, uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import saat      # unter Android werden die Daten des Pakets erst beim Import entpackt
from saat.merkmale import STAERKEN
from .db import Datenbank, VORGABEN, jetzt

ANLAGE, KATALOG, ONLINE, DU = 0, 1, 2, 3
START = "0"                       # Uhr von Startwerten: verliert gegen jede echte Änderung
LOKAL = "lokal"                   # noch nicht angefasste Entdeckungen, bleiben auf diesem Gerät
TAG = 86_400_000
ZAHLEN = ("jahr", "minuten", "folgen", "staffeln", "anspruch", "schwere", "bild")
TEXTE = ("titel", "original", "art", "status", "ende", "ton_de", "sprache", "satz", "huerde", "beschreibung", "herkunft", "angelegt")
LISTEN = ("wirkungen", "genres")
WERK = ZAHLEN + TEXTE + LISTEN + ("versteckt",)
SCHALTER = ("merken", "favorit", "komfort", "mit_untertiteln")
EINTRAG = ("zustand", "kenntnis", "gewaehlt", "bewertung", "neigung", "neigung_grund", "staffel", "folge", "fortschritt", "notiz") + SCHALTER
WERKOBJEKTE = ("werk", "eintrag", "fremd", "angebot", "verlauf", "rueckmeldung", "deutung")
GETEILT = ("region", "tonsprachen", "anbieter", "neues_zeigen", "profil", "kinos")     # Einstellungen, die auf allen Geräten gelten
STREITBAR = {("eintrag", f) for f in ("bewertung", "notiz", "zustand", "fortschritt")} | {("werk", f) for f in ("titel", "jahr", "art", "ton_de", "minuten")}
KATALOGPFAD = Path(saat.__file__).resolve().parent / "katalog.json"
_katalog: dict = {}


def katalog() -> dict:
    """Uid -> Werk aus dem mitgelieferten Startkatalog. Wird einmal gelesen."""
    if not _katalog:
        k = json.loads(KATALOGPFAD.read_text(encoding="utf-8"))
        for w in k["werke"]: _katalog[w["uid"]] = {**w, "stand": k["stand"]}
    return _katalog


def neue_uid() -> str: return "u" + uuid.uuid4().hex
def _ms() -> int: return int(time.time() * 1000)


# ---------- Gerät und Uhr ----------
def geraet(db) -> str:
    g = db.hole("geraet_id")
    if not g: g = "g" + uuid.uuid4().hex[:16]; db.setze("geraet_id", g)
    return g


def uhr_stellen(db, fremd: str | None = None) -> str:
    """Hybride logische Uhr. Steigt auch, wenn die Systemuhr steht oder zurückspringt.

    Eine fremde Uhr, die über einen Tag vorgeht, wird nicht übernommen. Sonst würde ein falsch gestelltes Handy
    alle künftigen Zeitangaben verderben. Die Reihenfolge bleibt trotzdem richtig, weil sie an `basis` hängt.
    """
    ms, alt = _ms(), db.hole("uhr") or "0-0"
    a = tuple(int(x) for x in alt.split("-"))
    if a[0] > ms + TAG: a = (0, 0)          # die eigene Uhr ging früher einmal vor und stimmt jetzt wieder
    b = (0, 0)
    if fremd and fremd != START:
        b = tuple(int(x) for x in fremd.split("-"))
        if b[0] > ms + TAG: b = (0, 0)
    m = max(a[0], b[0], ms)
    z = 1 + max([x[1] for x in (a, b) if x[0] == m], default=-1)
    if z > 9999: m, z = m + 1, 0
    neu = f"{m:013d}-{z:04d}"
    db.setze("uhr", neu)
    return neu


def zeit_aus(uhr: str) -> str | None:
    if uhr == START: return None
    try: return datetime.fromtimestamp(int(uhr.split("-")[0]) / 1000).isoformat(timespec="seconds")
    except (ValueError, OverflowError, OSError): return None


# ---------- Bündeln ----------
@contextmanager
def buendel(db):
    """Alles in diesem Block gehört zusammen. Die Ansicht wird am Ende einmal neu berechnet."""
    with db.aenderung():
        if db.buendel is not None: yield; return
        db.buendel = {"uids": set(), "gruppen": False, "rest": set()}
        try: yield; abschliessen(db)
        finally: db.buendel = None


def abschliessen(db):
    b = db.buendel
    if b["gruppen"]: b["gruppen"] = False; b["uids"] |= gruppen_neu(db)
    uids, b["uids"] = b["uids"], set()
    for u in {ziel(db, u) for u in uids}: bauen(db, u)
    rest, b["rest"] = b["rest"], set()
    for o in rest: _rest_bauen(db, o)


def _merken(db, objekt, uid, feld):
    b = db.buendel
    if objekt in WERKOBJEKTE: b["uids"].add(uid)
    else: b["rest"].add(objekt)
    if objekt in ("fremd", "gleich") or (objekt, feld) == ("werk", "art"): b["gruppen"] = True


# ---------- Gewinner ----------
def koepfe(ops: list) -> list:
    ersetzt = {b for o in ops for b in json.loads(o["basis"])}
    return [o for o in ops if o["id"] not in ersetzt] or ops


def gewinner(ops: list): return max(koepfe(ops), key=lambda o: (o["rang"], o["uhr"], o["geraet"], o["nr"])) if ops else None


def _ops(db, objekt, uids, feld):
    return db.alle(f"SELECT * FROM aenderung WHERE objekt=? AND feld=? AND uid IN ({','.join('?' * len(uids))})", objekt, feld, *uids)


# ---------- Schreiben ----------
def schreiben(db, objekt: str, uid: str, feld: str, wert, rang=DU, beleg=None, uhr=None, lokal=None):
    """Hält eine Änderung fest. Schreibt nichts, wenn der Wert schon gilt."""
    with buendel(db):
        if objekt in WERKOBJEKTE:
            uid = ziel(db, uid)
            uids = mitglieder(db, uid)
            ist_lokal = lokal if lokal is not None else ist_entdeckung(db, uid)
            if ist_lokal and (rang >= DU or objekt not in ("werk", "fremd", "angebot")): befoerdern(db, uid); ist_lokal = False
        else: uids, ist_lokal = [uid], False
        ops = _ops(db, objekt, uids, feld); kopf = koepfe(ops) if ops else []
        roh = json.dumps(wert, ensure_ascii=False, sort_keys=True)
        b = json.dumps(beleg, ensure_ascii=False, sort_keys=True) if beleg else None
        if len(kopf) == 1 and kopf[0]["wert"] == roh and kopf[0]["rang"] >= rang and (kopf[0]["rang"] > rang or not beleg or (json.loads(kopf[0]["beleg"] or "{}").get("quelle") == beleg.get("quelle"))): return
        if not ops and wert is None and objekt in ("eintrag", "verlauf", "rueckmeldung", "fremd"): return
        g = LOKAL if ist_lokal else geraet(db)
        nr = 1 + (db.eine("SELECT MAX(nr) n FROM aenderung WHERE geraet=?", g)["n"] or 0)
        db.tu("INSERT INTO aenderung(id,geraet,nr,uhr,objekt,uid,feld,wert,rang,basis,beleg) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
              f"{g}:{nr}", g, nr, uhr or uhr_stellen(db), objekt, uid, feld, roh, rang, json.dumps(sorted(o["id"] for o in kopf)), b)
        _merken(db, objekt, uid, feld)


def ist_entdeckung(db, uid) -> bool: return bool(db.eine("SELECT 1 x FROM aenderung WHERE geraet=? AND uid=? LIMIT 1", LOKAL, uid))


def befoerdern(db, uid):
    """Eine Entdeckung wird angefasst und gehört ab jetzt fest zur Bibliothek, also auch in den Abgleich."""
    g = geraet(db); nr = db.eine("SELECT MAX(nr) n FROM aenderung WHERE geraet=?", g)["n"] or 0
    ops = db.alle("SELECT * FROM aenderung WHERE geraet=? AND uid=? ORDER BY nr", LOKAL, uid)
    neu = {o["id"]: f"{g}:{nr + i}" for i, o in enumerate(ops, 1)}
    for i, o in enumerate(ops, 1):
        db.tu("UPDATE aenderung SET id=?,geraet=?,nr=?,basis=? WHERE id=?", neu[o["id"]], g, nr + i, json.dumps(sorted(neu.get(b, b) for b in json.loads(o["basis"]))), o["id"])
    db.buendel["gruppen"] = True; db.buendel["uids"].add(uid)


def entdeckung_verwerfen(db, uid):
    """Entfernt eine nie angefasste Entdeckung spurlos."""
    with buendel(db):
        db.tu("DELETE FROM aenderung WHERE geraet=? AND uid=?", LOKAL, uid)
        db.tu("DELETE FROM werk WHERE uid=?", uid); db.tu("DELETE FROM gleich WHERE uid=? OR ziel=?", uid, uid)


def anlegen(db, w: dict, herkunft: str, rang=ANLAGE, uhr=None, lokal=False, uid=None) -> str:
    """Neues Werk. Titel, Jahr und Art sind nur Angaben, die Kennung ist zufällig und bleibt für immer."""
    uid = uid or neue_uid()
    with buendel(db):
        for f, v in {**{k: w.get(k) for k in WERK}, "herkunft": herkunft, "angelegt": w.get("angelegt") or jetzt()}.items():
            if v not in (None, "", []): schreiben(db, "werk", uid, f, v, rang, uhr=uhr, lokal=lokal)
        if w.get("merkmale"): schreiben(db, "werk", uid, "merkmale", {"liste": list(w["merkmale"]), "herkunft": w.get("merkmal_herkunft", "redaktion"), **({"staerken": w["staerken"]} if w.get("staerken") else {})}, rang, uhr=uhr, lokal=lokal)
    return uid


def ereignis(db, uid, was, detail=None): schreiben(db, "verlauf", uid, "e" + uuid.uuid4().hex[:20], {"ereignis": was, "detail": detail, "am": jetzt()})


def einstellen(db, schluessel, wert):
    """Einstellung setzen. Was auf allen Geräten gelten soll, geht über das Buch."""
    if schluessel in GETEILT: schreiben(db, "einstellung", schluessel, "wert", wert)
    else: db.setze(schluessel, wert)


# ---------- Löschen ----------
def loeschen(db, uid):
    """Löschmarke. Sie merkt sich, was dieses Gerät zu dem Zeitpunkt kannte: Eine Bearbeitung, die es nicht kannte, rettet den Titel."""
    with buendel(db):
        if ist_entdeckung(db, uid): befoerdern(db, uid)
        schreiben(db, "werk", uid, "geloescht", {"kannte": versionen(db)})


def zurueckholen(db, uid): schreiben(db, "werk", uid, "geloescht", None)


def _geloescht(ops: list) -> bool:
    marke = gewinner([o for o in ops if (o["objekt"], o["feld"]) == ("werk", "geloescht")])
    if not marke or marke["wert"] == "null": return False
    kannte = json.loads(marke["wert"])["kannte"]
    return not any(o["rang"] == DU and o["uhr"] != START and o["feld"] != "geloescht" and o["nr"] > kannte.get(o["geraet"], 0) for o in ops)


def versionen(db) -> dict:
    """Je Gerät die höchste Nummer. Lückenlos, weil der Abgleich nichts anderes annimmt."""
    return {r["geraet"]: r["n"] for r in db.alle("SELECT geraet, MAX(nr) n FROM aenderung WHERE geraet<>? GROUP BY geraet", LOKAL)}


# ---------- Dubletten ----------
def ziel(db, uid) -> str:
    r = db.eine("SELECT ziel FROM gleich WHERE uid=?", uid)
    return r["ziel"] if r else uid


def mitglieder(db, kanon) -> list: return [kanon, *(r["uid"] for r in db.alle("SELECT uid FROM gleich WHERE ziel=? ORDER BY uid", kanon))]


def _art(db, uid):
    k = katalog().get(uid); g = gewinner(_ops(db, "werk", [uid], "art"))
    return json.loads(g["wert"]) if g and (not k or g["rang"] > KATALOG) else k["art"] if k else None


def gruppen_neu(db) -> set:
    """Welche Kennungen meinen dasselbe Werk? Nur aus dem Buch berechnet, darum auf jedem Gerät gleich und umkehrbar.

    Automatisch nur bei gleicher externer Kennung und gleicher Art. Ähnliche Titel sind nur ein Vorschlag.
    Zwei Katalogwerke verschmelzen nie, und ein ausdrückliches „verschieden“ geht immer vor.
    """
    alt = {r["uid"]: r["ziel"] for r in db.alle("SELECT * FROM gleich")}
    je, kanten, trennen = {}, [], set()
    for o in db.alle("SELECT * FROM aenderung WHERE objekt='fremd' ORDER BY nr"): je.setdefault((o["uid"], o["feld"]), []).append(o)
    bei = {}
    for (u, f), ops in je.items():
        if gewinner(ops)["wert"] != "null": bei.setdefault(f, set()).add(u)
    for us in bei.values():
        if len(us) > 1:
            us = sorted(us); arten = {u: _art(db, u) for u in us}
            kanten += [(a, b) for i, a in enumerate(us) for b in us[i + 1:] if arten[a] and arten[a] == arten[b]]
    je = {}
    for o in db.alle("SELECT * FROM aenderung WHERE objekt='gleich'"): je.setdefault((o["uid"], o["feld"]), []).append(o)
    fest = []
    for (a, b), ops in je.items():
        w = json.loads(gewinner(ops)["wert"])
        if w == "gleich": fest.append((a, b))
        elif w == "verschieden": trennen.add(frozenset((a, b)))
    lokale = {r["uid"] for r in db.alle("SELECT DISTINCT uid FROM aenderung WHERE geraet=?", LOKAL)}
    menge = {}
    for a, b in sorted(fest) + sorted(set(kanten)):
        x, y = menge.setdefault(a, {a}), menge.setdefault(b, {b})
        if x is y: continue
        if any(frozenset((i, j)) in trennen for i in x for j in y): continue
        if (a, b) not in fest and sum(u[0] == "k" for u in x | y) > 1: continue
        x |= y
        for u in y: menge[u] = x
    neu = {}
    for m in {id(x): x for x in menge.values()}.values():
        k = min(m, key=lambda u: (u in lokale, u))
        neu.update({u: k for u in m if u != k})
    if neu == alt: return set()
    db.tu("DELETE FROM gleich")
    for u, k in sorted(neu.items()): db.tu("INSERT INTO gleich VALUES(?,?)", u, k)
    return {x for u in alt.keys() | neu.keys() if alt.get(u) != neu.get(u) for x in (u, alt.get(u), neu.get(u)) if x}


def entscheiden(db, a: str, b: str, wert: str):
    """„gleich“ oder „verschieden“ für ein Paar."""
    a, b = sorted((a, b))
    if wert not in ("gleich", "verschieden") or a == b: raise ValueError("Unbekannte Entscheidung")
    schreiben(db, "gleich", a, b, wert)


# ---------- Ansicht berechnen ----------
def _leer(v): return v in (None, "", "unbekannt", [])


def bauen(db, uid) -> int | None:
    """Berechnet ein Werk mit allem, was daran hängt, aus Katalog und Buch."""
    uids, kat = mitglieder(db, uid), katalog().get(uid)
    ops = db.alle(f"SELECT * FROM aenderung WHERE uid IN ({','.join('?' * len(uids))}) AND objekt IN ({','.join('?' * len(WERKOBJEKTE))})", *uids, *WERKOBJEKTE)
    felder = {}
    for o in ops: felder.setdefault((o["objekt"], o["feld"]), []).append(o)
    sieger = {k: gewinner(v) for k, v in felder.items()}
    w, belege = {}, []
    for f in WERK:
        o = sieger.get(("werk", f)); wert = json.loads(o["wert"]) if o else None
        if kat and not (o and o["rang"] > KATALOG) and not _leer(kat.get(f)):
            wert, url = kat[f], kat["belege"].get(f)
            if f == "ton_de" and wert == "ja" and not url: wert = "wahrscheinlich"     # Einschätzung ist kein Nachweis
            if f in ("jahr", "minuten", "folgen", "staffeln", "status", "ende", "ton_de"): belege.append((f, "recherche" if url else "redaktion", url, kat["stand"] if url else None))
        elif o and o["beleg"]: b = json.loads(o["beleg"]); belege.append((f, b["quelle"], b.get("url"), b.get("geprueft")))
        w[f] = wert
    if kat: w["herkunft"] = "katalog"; w["angelegt"] = w["angelegt"] or kat["stand"]
    zeile = db.eine("SELECT * FROM werk WHERE uid=?", uid)
    for a in uids[1:]:       # Dublette: Nummer, Cover und Anzeigeverlauf gehen auf das gemeinsame Werk über
        z = db.eine("SELECT * FROM werk WHERE uid=?", a)
        if not z: continue
        if not zeile: db.tu("UPDATE werk SET uid=? WHERE id=?", uid, z["id"]); zeile = {**z, "uid": uid}; continue
        if z["cover"] and not zeile["cover"]: db.tu("UPDATE werk SET cover=?,cover_quelle=? WHERE id=?", z["cover"], z["cover_quelle"], zeile["id"])
        db.tu("UPDATE empfohlen SET werk_id=? WHERE werk_id=?", zeile["id"], z["id"]); db.tu("UPDATE zuordnung SET werk_id=? WHERE werk_id=?", zeile["id"], z["id"])
        db.tu("DELETE FROM werk WHERE id=?", z["id"])
    if not w["titel"] or not w["art"]:       # Angaben zu einem Werk, dessen Anlage noch nicht angekommen ist
        if zeile: db.tu("DELETE FROM werk WHERE id=?", zeile["id"])
        return None
    weg = _geloescht(ops)
    daten = {**{f: w[f] for f in WERK}, "wirkungen": json.dumps(w["wirkungen"] or []), "genres": json.dumps(w["genres"] or [], ensure_ascii=False),
             "versteckt": int(bool(w["versteckt"])), "geloescht": int(weg), "herkunft": w["herkunft"] or "du", "angelegt": w["angelegt"] or jetzt()}
    if zeile: wid = zeile["id"]; db.tu(f"UPDATE werk SET {','.join(f'{k}=?' for k in daten)} WHERE id=?", *daten.values(), wid)
    else: wid = db.tu(f"INSERT INTO werk(uid,{','.join(daten)}) VALUES(?{',?' * len(daten)})", uid, *daten.values()).lastrowid
    for t in ("werk_merkmal", "beleg", "fremd_id", "eintrag", "angebot"): db.tu(f"DELETE FROM {t} WHERE werk_id=?", wid)
    for t, objekt, spalten in (("verlauf", "verlauf", ("ereignis", "detail", "am")), ("rueckmeldung", "rueckmeldung", ("art", "lage", "am", "bis"))):
        leb = {} if weg else {k[1]: json.loads(o["wert"]) for k, o in sieger.items() if k[0] == objekt and o["wert"] != "null"}
        for r in db.alle(f"SELECT id,uid FROM {t} WHERE werk_id=?", wid):
            if r["uid"] not in leb: db.tu(f"DELETE FROM {t} WHERE id=?", r["id"])
        for u, d in sorted(leb.items(), key=lambda x: (x[1].get("am") or "", x[0])):
            db.tu(f"INSERT INTO {t}(werk_id,uid,{','.join(spalten)}) VALUES(?,?{',?' * len(spalten)}) ON CONFLICT(uid) DO UPDATE SET werk_id=excluded.werk_id", wid, u, *(d.get(s) for s in spalten))
    if weg: return wid
    m = sieger.get(("werk", "merkmale")); md = json.loads(m["wert"]) if m and not kat else {"liste": kat["merkmale"], "herkunft": "redaktion", "staerken": kat["staerken"]} if kat else {"liste": [], "herkunft": ""}
    deutung = {x: (STAERKEN[(md.get("staerken") or {}).get(x, 3)], md["herkunft"]) for x in md["liste"]}
    for (objekt, f), o in sieger.items():      # eigene Deutung geht vor, 0 heißt „trifft nicht zu“
        if objekt == "deutung" and o["wert"] != "null": n = json.loads(o["wert"]); deutung[f] = (STAERKEN[n], "du") if n else None
    for x, v in deutung.items():
        if v: db.tu("INSERT OR IGNORE INTO werk_merkmal VALUES(?,?,?,?)", wid, x, *v)
    for b in belege: db.tu("INSERT INTO beleg VALUES(?,?,?,?,?)", wid, *b)
    for (objekt, f), o in sorted(sieger.items()):
        if objekt == "fremd" and o["wert"] != "null":
            q, kennung = f.split(":", 1); db.tu("INSERT INTO fremd_id VALUES(?,?,?,?)", wid, q, kennung, json.loads(o["wert"]).get("url"))
    angebote = {}
    if kat and kat["anbieter"]: angebote["DE|" + kat["anbieter"][0] + "|abo"] = {"url": kat["anbieter"][1], "quelle": kat["belege"].get("anbieter", "recherche"), "geprueft": kat["stand"]}
    for (objekt, f), o in sorted(sieger.items()):
        if objekt == "angebot": angebote[f] = json.loads(o["wert"])
    for f, a in angebote.items():
        if a: region, anbieter, form = f.split("|"); db.tu("INSERT INTO angebot(werk_id,region,anbieter,form,url,quelle,geprueft,ton_de) VALUES(?,?,?,?,?,?,?,?)", wid, region, anbieter, form, a.get("url"), a["quelle"], a.get("geprueft"), a.get("ton_de"))
    e = {f: json.loads(o["wert"]) for (objekt, f), o in sieger.items() if objekt == "eintrag"}
    if any(v not in (None, 0) for v in e.values()):       # zurückgenommen heißt: wieder wie unberührt
        stand = max((o["uhr"] for (objekt, _), o in sieger.items() if objekt == "eintrag"), default=START)
        for s in SCHALTER: e[s] = int(bool(e.get(s)))
        db.tu(f"INSERT INTO eintrag(werk_id,{','.join(e)},geaendert) VALUES(?{',?' * len(e)},?)", wid, *e.values(), zeit_aus(stand) or daten["angelegt"])
    return wid


def _rest_bauen(db, objekt):
    """Alles, was nicht an einem einzelnen Werk hängt."""
    je = {}
    for o in db.alle("SELECT * FROM aenderung WHERE objekt=? ORDER BY uid,feld,nr", objekt): je.setdefault((o["uid"], o["feld"]), []).append(o)
    werte = {k: json.loads(gewinner(v)["wert"]) for k, v in je.items()}
    if objekt == "einstellung":
        for (k, _), v in werte.items(): db.setze(k, v)
    elif objekt == "merkmal":
        from saat.merkmale import MERKMALE
        for k, name, gruppe in MERKMALE:
            p = werte.get((k, "profil")) or {"stufe": "neutral", "start": 0, "beleg": None}
            db.tu("INSERT INTO merkmal VALUES(?,?,?,?,?,?,?) ON CONFLICT(schluessel) DO UPDATE SET name=excluded.name,gruppe=excluded.gruppe,stufe=excluded.stufe,start=excluded.start,beleg=excluded.beleg,eigen=excluded.eigen",
                  k, name, gruppe, p["stufe"], p["start"], p["beleg"], werte.get((k, "eigen")))
    elif objekt == "termin":
        db.tu("DELETE FROM termin")
        for (u, _), v in werte.items():
            if v: db.tu("INSERT INTO termin(uid,art,datum,titel,text,werk,url,erledigt) VALUES(?,?,?,?,?,?,?,?)", u, v["art"], v["datum"], v["titel"], v["text"], v["werk"], v["url"], int(bool(v["erledigt"])))
    elif objekt == "aussage":
        db.tu("DELETE FROM aussage")
        for v in sorted((v for v in werte.values() if v), key=lambda v: (v["platz"], v["text"])): db.tu("INSERT INTO aussage(bereich,art,text) VALUES(?,?,?)", v["bereich"], v["art"], v["text"])
    elif objekt == "zuordnung":
        nr = {w["uid"]: w["id"] for w in db.alle("SELECT uid,id FROM werk")}
        for (name, _), v in werte.items():
            if ziel(db, v["werk"]) not in nr: continue
            db.tu("INSERT INTO zuordnung(name,werk_id,alternativen,bestaetigt) VALUES(?,?,?,?) ON CONFLICT(name) DO UPDATE SET werk_id=excluded.werk_id,alternativen=excluded.alternativen,bestaetigt=excluded.bestaetigt",
                  name, nr[ziel(db, v["werk"])], json.dumps([nr[ziel(db, a)] for a in v["alternativen"] if ziel(db, a) in nr]), int(v["bestaetigt"]))


def neu_aufbauen(db):
    """Berechnet die ganze Ansicht neu. Ergebnis muss immer gleich den vorhandenen Tabellen sein (wird getestet)."""
    with buendel(db):
        b = db.buendel; b["gruppen"] = True
        b["uids"] |= set(katalog()) | {r["uid"] for r in db.alle(f"SELECT DISTINCT uid FROM aenderung WHERE objekt IN ({','.join('?' * len(WERKOBJEKTE))})", *WERKOBJEKTE)}
        b["rest"] |= {"merkmal", "einstellung", "aussage", "zuordnung", "termin"}


def katalog_einspielen(db):
    """Bringt die Ansicht auf den Stand des mitgelieferten Katalogs, wenn sich dieser geändert hat."""
    from saat import merkmale
    marke = hashlib.sha256(KATALOGPFAD.read_bytes() + repr(merkmale.MERKMALE).encode()).hexdigest()
    if db.hole("katalog_stand") == marke: return
    with buendel(db): neu_aufbauen(db); abschliessen(db); _katalog_verbinden(db); db.setze("katalog_stand", marke)


def _katalog_verbinden(db):
    """Ein neues Katalogwerk, das du schon selbst aufgenommen hattest: gleicher Name, gleiche Art, Jahr passt. Dann ist es dasselbe.

    Deine Angaben bleiben am Werk. Ein ausdrückliches „verschieden“ von dir geht vor und verhindert die Verbindung dauerhaft."""
    from .quellen.basis import einfach
    nach, entschieden = {}, {(r["uid"], r["feld"]) for r in db.alle("SELECT uid,feld FROM aenderung WHERE objekt='gleich'")}
    for u, k in katalog().items():
        for n in {einfach(k["titel"]), einfach(k["original"])} - {""}: nach.setdefault((n, k["art"]), []).append((u, k["jahr"]))
    for w in db.alle("SELECT uid,titel,original,art,jahr FROM werk WHERE geloescht=0 AND uid LIKE 'u%'"):
        k = {u for n in {einfach(w["titel"]), einfach(w["original"])} - {""} for u, j in nach.get((n, w["art"]), []) if j and w["jahr"] and abs(j - w["jahr"]) <= 1}
        if len(k) == 1 and (min(*k, w["uid"]), max(*k, w["uid"])) not in entschieden: schreiben(db, "gleich", min(*k, w["uid"]), max(*k, w["uid"]), "gleich", rang=KATALOG)


# ---------- Widersprüche ----------
def widersprueche(db) -> list:
    """Dasselbe Feld wurde auf zwei Geräten unabhängig voneinander verschieden gesetzt. Ein Wert gilt, der andere geht nicht verloren."""
    aus = []
    for r in db.alle("SELECT objekt, feld, uid FROM aenderung WHERE geraet<>? GROUP BY objekt,feld,uid HAVING COUNT(*)>1 UNION SELECT a.objekt,a.feld,a.uid FROM aenderung a JOIN gleich g ON a.uid IN (g.uid,g.ziel)", LOKAL):
        if (r["objekt"], r["feld"]) not in STREITBAR: continue
        u = ziel(db, r["uid"]); ops = _ops(db, r["objekt"], mitglieder(db, u), r["feld"])
        k = [o for o in koepfe(ops) if o["uhr"] != START and o["rang"] == DU]
        if len({o["wert"] for o in k}) < 2: continue
        g = gewinner(ops)
        x = {"uid": u, "objekt": r["objekt"], "feld": r["feld"], "gilt": json.loads(g["wert"]),
             "auch": [{"wert": json.loads(o["wert"]), "am": zeit_aus(o["uhr"]), "geraet": o["geraet"]} for o in sorted(k, key=lambda o: (o["uhr"], o["geraet"], o["nr"])) if o["wert"] != g["wert"]]}
        if x not in aus: aus.append(x)
    return sorted(aus, key=lambda x: (x["uid"], x["objekt"], x["feld"]))      # unabhängig davon, was zuerst ankam


def schlichten(db, objekt, uid, feld, wert):
    """Legt den gültigen Wert fest. Erlaubt ist nur einer, der wirklich zur Wahl stand."""
    w = next((w for w in widersprueche(db) if (w["objekt"], w["uid"], w["feld"]) == (objekt, uid, feld)), None)
    if not w or wert not in [w["gilt"], *(a["wert"] for a in w["auch"])]: raise LookupError("Dieser Widerspruch besteht nicht mehr.")
    schreiben(db, objekt, uid, feld, wert, beleg={"quelle": "du", "url": None, "geprueft": jetzt()[:10]} if objekt == "werk" else None)
