"""Erinnerungen und was ansteht: Starts, neue Folgen, Fortsetzungen, Kinovorstellungen.

Eine Erinnerung gehört dir, steht im Änderungsbuch und kommt in Sicherung und Abgleich. Was die Quellen ankündigen,
ist nur zwischengespeichert und wird erst durch deinen Klick zur Erinnerung.
"""
from __future__ import annotations
import re, uuid
from datetime import date, datetime, timedelta
from . import buch
from .db import jetzt

ARTEN = ("start", "folge", "vorstellung", "eigen")


def pruefen(d: dict) -> dict:
    t = str(d.get("titel") or "").strip()
    if not 0 < len(t) <= 300: raise ValueError("Der Erinnerung fehlt ein Titel.")
    if d.get("art") not in ARTEN: raise ValueError("Unbekannte Art der Erinnerung.")
    datum = str(d.get("datum") or "")
    try: datetime.fromisoformat(datum)
    except ValueError: raise ValueError("Bitte ein gültiges Datum angeben.") from None
    if not re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\d)?", datum): raise ValueError("Bitte ein gültiges Datum angeben.")
    url = str(d.get("url") or "").strip() or None
    if url and (len(url) > 1000 or not re.fullmatch(r"https?://\S+", url)): raise ValueError("Der Link muss mit https:// beginnen.")
    return {"art": d["art"], "datum": datum, "titel": t, "text": (str(d.get("text") or "").strip() or None) and str(d["text"]).strip()[:1000], "url": url, "erledigt": 0}


def anlegen(db, d: dict) -> dict:
    w = None
    if d.get("werk_id") is not None:
        w = db.eine("SELECT uid FROM werk WHERE id=? AND geloescht=0", d["werk_id"])
        if not w: raise LookupError("Titel nicht gefunden")
    t = {**pruefen(d), "werk": w["uid"] if w else None}
    da = db.eine("SELECT uid FROM termin WHERE titel=? AND datum=? AND art=?", t["titel"], t["datum"], t["art"])
    if not da: buch.schreiben(db, "termin", "t" + uuid.uuid4().hex, "daten", t)
    return liste(db)


def aendern(db, uid: str, d: dict | None) -> dict:
    """Erledigt setzen, verschieben oder (None) löschen."""
    t = db.eine("SELECT * FROM termin WHERE uid=?", uid)
    if not t: raise LookupError("Diese Erinnerung gibt es nicht mehr.")
    t.pop("uid")
    if d is not None:
        if set(d) - {"erledigt", "datum", "titel", "text", "url"}: raise ValueError("Unbekanntes Feld")
        t = {**pruefen({**t, **d}), "werk": t["werk"], "erledigt": int(bool(d.get("erledigt", t["erledigt"])))}
    buch.schreiben(db, "termin", uid, "daten", t if d is not None else None)
    return liste(db)


def liste(db, heute: date | None = None) -> dict:
    """Aufgeteilt in: heute dran, kommt noch, verpasst (bis zwei Wochen), erledigt."""
    h = (heute or date.today()).isoformat(); alt = ((heute or date.today()) - timedelta(days=14)).isoformat()
    nr = {buch.ziel(db, w["uid"]): w["id"] for w in db.alle("SELECT uid,id FROM werk WHERE geloescht=0")}
    l = [{**t, "werk_id": nr.get(buch.ziel(db, t["werk"])) if t["werk"] else None, "erledigt": bool(t["erledigt"])} for t in db.alle("SELECT * FROM termin ORDER BY datum, titel")]
    return {"heute": [t for t in l if not t["erledigt"] and t["datum"][:10] == h], "kommend": [t for t in l if not t["erledigt"] and t["datum"][:10] > h],
            "verpasst": [t for t in l if not t["erledigt"] and alt <= t["datum"][:10] < h], "erledigt": [t for t in l if t["erledigt"]][-20:]}


# ---------- Kalenderdatei ----------
def _ics(s) -> str: return re.sub(r"\r?\n", r"\\n", str(s or "").replace("\\", "\\\\").replace(";", r"\;").replace(",", r"\,"))


def _falten(z: str) -> str:
    """Zeilen in Kalenderdateien dürfen höchstens 75 Byte lang sein, und kein Zeichen darf zerschnitten werden."""
    aus, teil = [], ""
    for c in z:
        if len((teil + c).encode()) > (75 if not aus else 74): aus.append(teil); teil = ""
        teil += c
    return "\r\n ".join([*aus, teil])


def kalender(db, uid: str | None = None) -> str:
    """Alle offenen Erinnerungen als .ics für die Kalender-App. Die Uhrzeit gilt so, wie sie dasteht, in der Zeitzone des Geräts."""
    z = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Alexandria//DE", "CALSCALE:GREGORIAN"]
    for t in db.alle("SELECT * FROM termin WHERE erledigt=0 AND (? IS NULL OR uid=?) ORDER BY datum", uid, uid):
        d = datetime.fromisoformat(t["datum"]); uhr = "T" in t["datum"]
        z += ["BEGIN:VEVENT", f"UID:{t['uid']}@alexandria", f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%S}",
              *([f"DTSTART:{d:%Y%m%dT%H%M%S}", f"DTEND:{d + timedelta(hours=2):%Y%m%dT%H%M%S}"] if uhr else [f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}"]),
              f"SUMMARY:{_ics(t['titel'])}", *([f"DESCRIPTION:{_ics(t['text'])}"] if t["text"] else []), *([f"URL:{t['url']}"] if t["url"] else []),
              "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics(t['titel'])}", f"TRIGGER:{'-PT2H' if uhr else '-PT6H'}", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(_falten(x) for x in [*z, "END:VCALENDAR"]) + "\r\n"


# ---------- Was kommt ----------
def verfolgte(db) -> list[dict]:
    """Serien und Mangas, bei denen neue Folgen dich angehen: laufend bei dir, auf der Watchlist, Favorit oder gut bewertet."""
    return db.alle("""SELECT w.id,w.uid,w.titel,w.art FROM werk w JOIN eintrag e ON e.werk_id=w.id WHERE w.geloescht=0 AND w.versteckt=0 AND w.art IN ('serie','anime')
                      AND COALESCE(e.zustand,'') NOT IN ('uninteressant','abgebrochen') AND (e.zustand IN ('aktiv','pausiert') OR e.merken=1 OR e.favorit=1 OR e.bewertung>=7) ORDER BY w.id""")


def kommendes_holen(db, f, quellen_, stand, halt) -> dict:
    """Fragt je Quelle nach nächsten Folgen der verfolgten Serien und nach Kinostarts. Gesendet werden nur Kennungen, Zeitraum und Region."""
    alt, _ = f.gemerkt("kommend"); aus, fehler = {(x["art"], x["schluessel"]): x for x in alt or [] if x["datum"] >= date.today().isoformat()}, 0
    v = {w["id"]: w for w in verfolgte(db)}
    ids = {}
    for r in db.alle("SELECT werk_id,quelle,kennung FROM fremd_id WHERE quelle IN ('tvmaze','anilist')"):
        if r["werk_id"] in v: ids.setdefault(r["quelle"], []).append((r["kennung"], r["werk_id"]))
    q = {x.schluessel: x for x in quellen_}; arbeit = []
    if "tvmaze" in q: arbeit += [lambda k=k, w=w: [{**n, "werk": w} for n in q["tvmaze"].naechste([k])] for k, w in ids.get("tvmaze", [])]
    if "anilist" in q and ids.get("anilist"):
        je = dict(ids["anilist"]); arbeit.append(lambda: [{**n, "werk": je[n["kennung"]]} for n in q["anilist"].naechste(list(je)) if n["kennung"] in je])
    if "tmdb" in q: arbeit.append(lambda: [{**n, "werk": None} for n in q["tmdb"].starts()])
    stand["gesamt"] = len(arbeit)
    from .quellen.basis import QuelleFehler
    for tu in arbeit:
        if halt(): break
        try:
            for n in tu():
                w = v.get(n["werk"]); k = f"{n['quelle']}:{n['kennung']}"
                aus[(n["art"], k)] = {"schluessel": k, "art": n["art"], "titel": w["titel"] if w else n["titel"], "datum": n["datum"], "text": n.get("text"), "url": n.get("url"), "quelle": n["quelle"], "werk": w["uid"] if w else None, "stand": jetzt(), "genres": n.get("genres", [])}
        except QuelleFehler as e:
            fehler += 1
            if str(e) not in stand["fehler"]: stand["fehler"].append(str(e))
            if fehler >= 3: break
        stand["fertig"] += 1
    f.merke("kommend", sorted(aus.values(), key=lambda x: (x["datum"], x["titel"])))
    return {"kommend": len(aus)}
