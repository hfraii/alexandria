"""Liest ein Profil (JSON) und die zugehörige private Zuordnung einmalig in eine leere Datenbank.

Aussagen, Vorschläge und Hypothesen bleiben getrennt. Es werden weder Bewertungen noch Konsum erfunden:
Ein im Profil genannter Titel bekommt eine Neigung und den Kenntnisstand „genannt“, aber keine Punktzahl und kein „abgeschlossen“.
Ohne Profil startet Alexandria neutral.
"""
from __future__ import annotations
import json
from pathlib import Path
from saat.merkmale import STUFEN
from . import buch
from .db import Datenbank, jetzt

WURZEL = Path(__file__).resolve().parent.parent


def suchen() -> Path | None:
    """Das Profil liegt neben dem Programm oder in privat/. Der Name ist frei, nur das Muster zählt."""
    return next((p for o in (WURZEL, WURZEL / "privat") for p in sorted(o.glob("Alexandria_*_v*.json"))), None)


def _zuordnung(profil: Path) -> dict:
    for p in (profil.parent / "privat" / "zuordnung.json", profil.parent / "zuordnung.json"):
        if p.is_file(): return json.loads(p.read_text(encoding="utf-8"))
    return {}


def eintrag_setzen(db: Datenbank, wid: int, uhr=None, **felder):
    """Ändert einzelne persönliche Felder. Feldnamen kommen nie von außen."""
    uid = db.eine("SELECT uid FROM werk WHERE id=?", wid)["uid"]
    with buch.buendel(db):
        for k, v in felder.items(): buch.schreiben(db, "eintrag", uid, k, v, uhr=uhr)


def profil_laden(db: Datenbank, pfad: Path | None) -> dict:
    """Bricht ab, wenn schon etwas im Buch steht. Startwerte verlieren gegen jede spätere Änderung."""
    if db.eine("SELECT 1 x FROM aenderung LIMIT 1"): return {"schon_geladen": True}
    if not pfad or not Path(pfad).is_file(): return {"ohne_profil": True}
    p, z = json.loads(Path(pfad).read_text(encoding="utf-8-sig")), _zuordnung(Path(pfad))
    ids, offen, bsp = {w["titel"]: u for u, w in buch.katalog().items()}, [], p.get("beispiele", {})
    def eintrag(uid, **f):
        for k, v in f.items(): buch.schreiben(db, "eintrag", uid, k, v, uhr=buch.START)
    with buch.buendel(db):
        for k, (stufe, beleg) in z.get("stufen", {}).items(): buch.schreiben(db, "merkmal", k, "profil", {"stufe": stufe, "start": STUFEN[stufe], "beleg": beleg}, uhr=buch.START)
        saetze = [(b, "selbstauskunft", t) for b, ts in p.get("selbstauskunft", {}).items() for t in ts] + [("dynamiken", "selbstauskunft", t) for t in bsp.get("dynamiken", [])] \
            + [("hypothesen", "hypothese", t) for t in p.get("hypothesen_zum_testen", [])] + [("auswahl", "vorschlag", t) for t in p.get("vorschlag_fuer_claude", {}).get("auswahl", [])]
        for n, (b, a, t) in enumerate(saetze): buch.schreiben(db, "aussage", f"a{n:04d}", "text", {"bereich": b, "art": a, "text": t, "platz": n}, uhr=buch.START)
        for name in bsp.get("positiv", []):
            ziele = [t for t in z.get("beispiele", {}).get(name, [name]) if t in ids]
            if not ziele: offen.append(name)
            for t in ziele: eintrag(ids[t], kenntnis="genannt", neigung="positiv", neigung_grund="Im Interview als positives Beispiel genannt")
        # Eine genannte Reihenfolge ist kein Lob für beide
        for t, grund in z.get("gemischt_extra", {}).items():
            if t in ids: eintrag(ids[t], neigung="gemischt", neigung_grund=grund)
        for name, grund in bsp.get("gegenbeispiele", {}).items():
            if name in ids: eintrag(ids[name], kenntnis="genannt", neigung=z.get("gegen", {}).get(name, "gemischt"), neigung_grund=grund)
            else: offen.append(name)
        for name, art in z.get("erwaehnt", {}).items():
            if name in ids: eintrag(ids[name], neigung="positiv", neigung_grund="Im Interview genannt", **({"komfort": 1} if art == "komfort" else {}))
        for t in z.get("komfort", []):
            if t in ids: eintrag(ids[t], komfort=1)
        # Watchlist: Interesse, keine Bewertung
        for e in p.get("watchlist", {}).get("titel", []):
            ziel, alternativen = z.get("watchlist", {}).get(e["titel"], (e["titel"], []))
            if ziel not in ids:      # Neuer Name ohne Katalogeintrag: ehrlich als leere Karteikarte
                ids[ziel] = buch.anlegen(db, {"titel": e["titel"], "art": "film", "huerde": "Noch keine Angaben zu diesem Titel."}, "profil", uhr=buch.START); offen.append(e["titel"])
            eintrag(ids[ziel], merken=1)
            for a in alternativen: buch.schreiben(db, "werk", ids[a], "versteckt", 1, uhr=buch.START)
            buch.schreiben(db, "zuordnung", e["titel"], "ziel", {"werk": ids[ziel], "alternativen": [ids[a] for a in alternativen], "bestaetigt": not e.get("zuordnung_pruefen")}, uhr=buch.START)
        buch.schreiben(db, "einstellung", "region", "wert", p.get("region", "DE"), uhr=buch.START)
        buch.schreiben(db, "einstellung", "profil", "wert", {"name": p.get("profil"), "version": p.get("version"), "stand": p.get("stand"), "ziel": p.get("ziel")}, uhr=buch.START)
        buch.neu_aufbauen(db)
    return {"ohne_zuordnung": offen}
