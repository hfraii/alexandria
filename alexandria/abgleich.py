"""Abgleich zweier Änderungsbücher. Kennt kein Netz: Pakete hinein, Pakete heraus.

Ablauf: Gerät A nennt seine `versionen`. B schickt in Häppchen, was A fehlt. Danach umgekehrt.
Ein Häppchen gilt ganz oder gar nicht. Bricht die Verbindung ab, geht es beim nächsten Mal an derselben Stelle weiter.
"""
from __future__ import annotations
import hashlib, json, re, time
from saat.merkmale import ARTEN, WIRKUNGEN
from . import buch
from .db import VORGABEN, jetzt

FORMAT, VERSION, HAPPEN = "alexandria-abgleich", 1, 400
SPALTEN = ("id", "geraet", "nr", "uhr", "objekt", "uid", "feld", "wert", "rang", "basis", "beleg")


class AbgleichFehler(ValueError):
    pass


def _summe(a): return hashlib.sha256(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def paket(db, kennt: dict, hoechstens=HAPPEN) -> dict:
    """Was dem anderen Gerät fehlt, je Gerät lückenlos aufsteigend."""
    with db.schloss:
        aus, mehr = [], False
        for g, n in sorted(buch.versionen(db).items()):
            ab = int(kennt.get(g, 0))
            if n <= ab: continue
            frei = hoechstens - len(aus)
            if frei <= 0: mehr = True; break
            z = db.alle(f"SELECT {','.join(SPALTEN)} FROM aenderung WHERE geraet=? AND nr>? ORDER BY nr LIMIT ?", g, ab, frei)
            aus += z
            if z[-1]["nr"] < n: mehr = True; break
        return {"format": FORMAT, "version": VERSION, "von": buch.geraet(db), "aenderungen": aus, "mehr": mehr, "summe": _summe(aus)}


_t = lambda n: lambda v: v is None or isinstance(v, str) and len(v) <= n
_z = lambda a, b: lambda v: v is None or isinstance(v, int) and not isinstance(v, bool) and a <= v <= b
_aus = lambda *w: lambda v: v in w
_url = lambda v: v is None or isinstance(v, str) and len(v) <= 1000 and re.match(r"https?://\S+$", v) is not None
_dict = lambda pflicht, mehr=(): lambda v: v is None or isinstance(v, dict) and set(pflicht) <= set(v) <= {*pflicht, *mehr}
_liste = lambda ok: lambda v: isinstance(v, list) and len(v) <= 200 and all(isinstance(x, str) and ok(x) for x in v)
_schalter = lambda v: v in (None, 0, 1)
PRUEFEN = {
    "werk": {**{k: _t(300) for k in ("original", "herkunft", "angelegt", "sprache")}, "titel": lambda v: isinstance(v, str) and 0 < len(v) <= 300, "art": lambda v: isinstance(v, str) and v in ARTEN,
             "jahr": _z(1000, 2100), "minuten": _z(1, 5000), "folgen": _z(0, 99999), "staffeln": _z(0, 999), "anspruch": _z(1, 3), "schwere": _z(1, 3), "bild": _z(1, 3),
             "status": _aus(None, "fertig", "laufend", "abgesetzt", "unbekannt", "angekuendigt"), "ende": _aus(None, "rund", "offen", "unbekannt"),
             "ton_de": _aus(None, "ja", "nein", "teilweise", "unbekannt", "wahrscheinlich"), "satz": _t(1000), "huerde": _t(1000), "beschreibung": _t(50000),
             "wirkungen": _liste(lambda x: x in WIRKUNGEN), "genres": _liste(lambda x: len(x) < 100), "versteckt": _schalter,
             "merkmale": lambda v: _dict(("liste", "herkunft"), ("staerken",))(v) and (not isinstance(v, dict) or isinstance(v.get("staerken", {}), dict) and all(n in (1, 2, 3) for n in v.get("staerken", {}).values())) and v is not None and _liste(lambda x: re.fullmatch(r"\w{1,60}", x))(v["liste"]),
             "geloescht": lambda v: v is None or _dict(("kannte",))(v) and isinstance(v["kannte"], dict) and all(isinstance(n, int) for n in v["kannte"].values())},
    "eintrag": {"zustand": _aus(None, "aktiv", "fertig", "pausiert", "abgebrochen", "uninteressant"), "kenntnis": _aus(None, "genannt", "teilweise", "nein"), "gewaehlt": _t(40), "bewertung": _z(1, 10),
                "neigung": _aus(None, "positiv", "gemischt", "negativ"), "neigung_grund": _t(1000), "staffel": _z(0, 9999), "folge": _z(0, 9999), "fortschritt": _t(300), "notiz": _t(5000), **{s: _schalter for s in buch.SCHALTER}},
}
MUSTER = {"fremd": (r"[a-z_]{1,30}:[^\s]{1,120}", lambda v: _dict(("url",))(v) and (v is None or _url(v["url"]))),
          "angebot": (r"[A-Z]{2}\|[^|]{1,80}\|[a-z]{1,20}", lambda v: _dict(("url", "quelle", "geprueft"), ("ton_de",))(v) and (v is None or _url(v["url"]) and isinstance(v["quelle"], str))),
          "verlauf": (r"\w{1,64}", lambda v: _dict(("ereignis", "detail", "am"))(v) and (v is None or all(_t(500)(x) for x in v.values()) and v["ereignis"] and v["am"])),
          "rueckmeldung": (r"\w{1,64}", lambda v: _dict(("art", "lage", "am", "bis"))(v) and (v is None or all(_t(5000)(x) for x in v.values()) and v["art"] and v["am"])),
          "deutung": (r"\w{1,60}", _aus(None, 0, 1, 2, 3)),
          "termin": (r"daten", lambda v: v is None or _dict(("art", "datum", "titel", "text", "werk", "url", "erledigt"))(v) and v["art"] in ("start", "folge", "vorstellung", "eigen") and isinstance(v["titel"], str) and 0 < len(v["titel"]) <= 300
                     and isinstance(v["datum"], str) and re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\d)?", v["datum"]) is not None and _t(1000)(v["text"]) and _url(v["url"]) and (v["werk"] is None or isinstance(v["werk"], str) and re.fullmatch(r"[ku][0-9a-f]{32}", v["werk"]) is not None) and _schalter(v["erledigt"])),
          "gleich": (r"[ku][0-9a-f]{32}", _aus("gleich", "verschieden")),
          "einstellung": (r"wert", lambda v: True), "aussage": (r"text", lambda v: _dict(("bereich", "art", "text", "platz"))(v) and (v is None or isinstance(v["platz"], int) and all(isinstance(v[k], str) for k in ("bereich", "art", "text")))),
          "merkmal": (r"eigen|profil", lambda v: v is None or isinstance(v, (int, float)) and not isinstance(v, bool) and -1 <= v <= 1 or _dict(("stufe", "start", "beleg"))(v) and isinstance(v, dict) and isinstance(v["stufe"], str) and isinstance(v["start"], (int, float)) and -1 <= v["start"] <= 1),
          "zuordnung": (r"ziel", lambda v: v is not None and _dict(("werk", "alternativen", "bestaetigt"))(v) and isinstance(v["werk"], str) and isinstance(v["alternativen"], list) and all(isinstance(a, str) for a in v["alternativen"]))}
EINSTELLUNG = {"region": lambda v: isinstance(v, str) and re.fullmatch("[A-Z]{2}", v), "tonsprachen": _liste(lambda x: re.fullmatch("[a-z]{2}", x)), "anbieter": _liste(lambda x: len(x) < 80),
               "neues_zeigen": lambda v: isinstance(v, bool), "profil": lambda v: v is None or isinstance(v, dict),
               "kinos": lambda v: isinstance(v, list) and len(v) <= 50 and all(_dict(("name", "ort", "link", "feed"))(k) and k and _t(120)(k["name"]) and k["name"] and _t(120)(k["ort"]) and _url(k["link"]) and _url(k["feed"]) for k in v)}


def pruefen(o: dict):
    """Nichts Ungeprüftes in die Datenbank, auch nicht vom eigenen Zweitgerät."""
    def nein(was): raise AbgleichFehler(f"Ungültige Änderung ({was}).")
    if not isinstance(o, dict) or set(o) != set(SPALTEN): nein("Aufbau")
    if not isinstance(o["geraet"], str) or not re.fullmatch(r"g[0-9a-f]{16}", o["geraet"]) or not isinstance(o["nr"], int) or isinstance(o["nr"], bool) or o["nr"] < 1 or o["id"] != f"{o['geraet']}:{o['nr']}": nein("Kennung")
    if not isinstance(o["uhr"], str) or not (o["uhr"] == buch.START or re.fullmatch(r"\d{13}-\d{4}", o["uhr"])): nein("Uhr")
    if o["rang"] not in (0, 1, 2, 3) or isinstance(o["rang"], bool): nein("Rang")
    if not all(isinstance(o[k], str) for k in ("objekt", "uid", "feld", "wert", "basis")): nein("Typ")
    try: wert, basis, beleg = json.loads(o["wert"]), json.loads(o["basis"]), json.loads(o["beleg"]) if o["beleg"] is not None else None
    except (ValueError, TypeError): nein("unlesbar")
    if not isinstance(basis, list) or not all(isinstance(b, str) for b in basis): nein("Basis")
    if beleg is not None and not (_dict(("quelle", "url", "geprueft"))(beleg) and isinstance(beleg["quelle"], str) and _url(beleg["url"]) and _t(40)(beleg["geprueft"])): nein("Beleg")
    if (o["objekt"] in buch.WERKOBJEKTE or o["objekt"] == "gleich") and not re.fullmatch(r"[ku][0-9a-f]{32}", o["uid"]): nein("Werk")
    if o["objekt"] == "termin" and not re.fullmatch(r"t[0-9a-f]{32}", o["uid"]): nein("Termin")
    if o["objekt"] in PRUEFEN: ok = PRUEFEN[o["objekt"]].get(o["feld"])
    elif o["objekt"] in MUSTER: m, ok = MUSTER[o["objekt"]]; ok = ok if re.fullmatch(m, o["feld"]) else None
    else: ok = None
    if o["objekt"] == "einstellung": ok = EINSTELLUNG.get(o["uid"])
    try: gut = bool(ok and ok(wert))
    except TypeError: gut = False
    if not gut: nein(f"{o['objekt']}/{o['feld']}")


def annehmen(db, p: dict) -> dict:
    """Nimmt ein Häppchen an. Schon Bekanntes wird übergangen, eine Lücke abgelehnt."""
    if not isinstance(p, dict) or p.get("format") != FORMAT: raise AbgleichFehler("Das ist kein Abgleichspaket.")
    if p.get("version") != VERSION: raise AbgleichFehler("Die Geräte haben verschiedene Alexandria-Versionen. Bitte beide aktualisieren.")
    ops = p.get("aenderungen")
    if not isinstance(ops, list) or _summe(ops) != p.get("summe"): raise AbgleichFehler("Das Paket ist unvollständig angekommen.")
    neu, warnung = 0, None
    with buch.buendel(db):
        ich, stand = buch.geraet(db), buch.versionen(db)
        for o in ops:
            pruefen(o)
            hier = stand.get(o["geraet"], 0)
            if o["nr"] <= hier:
                alt = db.eine(f"SELECT {','.join(SPALTEN)} FROM aenderung WHERE id=?", o["id"])
                if alt != o: raise AbgleichFehler("Zwei Geräte benutzen dieselbe Kennung. Auf einem muss eine neue vergeben werden.")
                continue
            if o["geraet"] == ich: raise AbgleichFehler("Das andere Gerät kennt Änderungen dieses Geräts, die hier fehlen. Hier muss eine neue Kennung vergeben werden.")
            if o["nr"] != hier + 1: raise AbgleichFehler("Im Paket fehlt etwas dazwischen.")
            db.tu(f"INSERT INTO aenderung({','.join(SPALTEN)}) VALUES({','.join('?' * len(SPALTEN))})", *(o[s] for s in SPALTEN))
            stand[o["geraet"]] = o["nr"]; neu += 1
            buch._merken(db, o["objekt"], o["uid"], o["feld"])
            if o["uhr"] != buch.START and int(o["uhr"][:13]) > time.time() * 1000 + buch.TAG: warnung = o["geraet"]
        if ops: buch.uhr_stellen(db, max(o["uhr"] for o in ops))
        if warnung: db.setze("uhr_warnung", {"geraet": warnung, "am": jetzt()})
        # Eine Entdeckung, die auf dem anderen Gerät schon zur Bibliothek gehört, geht dort auf
        buch.abschliessen(db)
        for r in db.alle("SELECT g.uid FROM gleich g WHERE EXISTS(SELECT 1 FROM aenderung a WHERE a.geraet=? AND a.uid=g.uid)", buch.LOKAL):
            db.tu("DELETE FROM aenderung WHERE geraet=? AND uid=?", buch.LOKAL, r["uid"]); db.buendel["uids"].add(buch.ziel(db, r["uid"])); db.buendel["gruppen"] = True
    return {"neu": neu, "versionen": buch.versionen(db)}


def holen(db, leitung, hoechstens=HAPPEN) -> int:
    """Holt alles Fehlende. `leitung(versionen, hoechstens)` liefert ein Paket. Jedes angenommene Häppchen bleibt, auch wenn das nächste scheitert."""
    n = 0
    while True:
        p = leitung(buch.versionen(db), hoechstens)
        r = annehmen(db, p); n += r["neu"]
        if not p.get("mehr"): return n
        if not r["neu"]: raise AbgleichFehler("Der Abgleich kommt nicht voran.")
