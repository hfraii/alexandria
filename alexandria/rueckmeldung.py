"""Rückmeldungen. Vier Arten, von denen nur "uninteressant" den Geschmack verändert."""
from __future__ import annotations
import json, uuid
from datetime import datetime, timedelta
from . import buch
from .db import Datenbank, jetzt
from .profil import eintrag_setzen

ARTEN = {"heute_nicht", "untertitel_spaeter", "schon_gesehen", "uninteressant", "angenommen"}
FELDER = ("zustand", "merken", "mit_untertiteln", "gewaehlt", "kenntnis")


def naechster_morgen(wann: datetime) -> datetime:
    m = wann.replace(hour=5, minute=0, second=0, microsecond=0)
    return m if wann < m else m + timedelta(days=1)


def geben(db: Datenbank, werk_id: int, art: str, lage=None, wann: datetime | None = None) -> dict:
    if art not in ARTEN: raise ValueError("Unbekannte Rückmeldung")
    w = db.eine("SELECT uid FROM werk WHERE id=? AND geloescht=0", werk_id)
    if not w: raise LookupError("Titel nicht gefunden")
    wann = wann or datetime.now()
    with buch.buendel(db):
        vorher = db.eine(f"SELECT {','.join(FELDER)} FROM eintrag WHERE werk_id=?", werk_id)
        bis = naechster_morgen(wann).isoformat(timespec="seconds") if art == "heute_nicht" else None
        rid = "r" + uuid.uuid4().hex[:20]
        buch.schreiben(db, "rueckmeldung", w["uid"], rid, {"art": art, "lage": json.dumps({"lage": lage, "vorher": vorher}, ensure_ascii=False), "am": jetzt(), "bis": bis})
        if art == "untertitel_spaeter": eintrag_setzen(db, werk_id, mit_untertiteln=1, merken=1)
        elif art == "schon_gesehen": eintrag_setzen(db, werk_id, zustand="fertig", merken=0, kenntnis=None, gewaehlt=None)
        elif art == "uninteressant": eintrag_setzen(db, werk_id, zustand="uninteressant", merken=0)
        # Auswählen heißt nicht schauen. Was daraus wurde, fragt Alexandria beim nächsten Mal.
        elif art == "angenommen": eintrag_setzen(db, werk_id, gewaehlt=jetzt())
        if art != "heute_nicht": buch.ereignis(db, w["uid"], art)
    return {"id": db.eine("SELECT id FROM rueckmeldung WHERE uid=?", rid)["id"]}


def zuruecknehmen(db: Datenbank, rid: int):
    """Macht genau diese Rückmeldung ungeschehen."""
    r = db.eine("SELECT r.*, w.uid wuid FROM rueckmeldung r JOIN werk w ON w.id=r.werk_id WHERE r.id=?", rid)
    if not r: raise LookupError("Rückmeldung nicht gefunden")
    v = {k: None for k in FELDER} | (json.loads(r["lage"] or "{}").get("vorher") or {})
    with buch.buendel(db):
        if r["art"] != "heute_nicht":
            eintrag_setzen(db, r["werk_id"], **{k: v[k] for k in FELDER})
            e = db.eine("SELECT uid FROM verlauf WHERE werk_id=? AND ereignis=? ORDER BY am DESC, id DESC LIMIT 1", r["werk_id"], r["art"])
            if e: buch.schreiben(db, "verlauf", r["wuid"], e["uid"], None)
        buch.schreiben(db, "rueckmeldung", r["wuid"], r["uid"], None)


def nachfragen(db: Datenbank, heute: datetime | None = None) -> dict | None:
    """Der letzte ausgewählte Titel, zu dem noch offen ist, was daraus wurde. Frühestens nach zwei Stunden, höchstens zwei Wochen lang."""
    heute = heute or datetime.now()
    return db.eine("SELECT w.id,w.titel,w.art,e.gewaehlt FROM eintrag e JOIN werk w ON w.id=e.werk_id WHERE w.geloescht=0 AND e.gewaehlt<? AND e.gewaehlt>? ORDER BY e.gewaehlt DESC LIMIT 1",
                   (heute - timedelta(hours=2)).isoformat(), (heute - timedelta(days=14)).isoformat())
