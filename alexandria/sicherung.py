"""Sicherungen, Wiederherstellung, Export und Import."""
from __future__ import annotations
import json, re, shutil, sqlite3, tempfile, uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from . import buch, db as D, migration
from .db import Datenbank, GERAETEEIGEN, SCHEMA_VERSION, TABELLEN, TABELLEN_V1, jetzt

NAME = re.compile(r"^alexandria_\d{8}-\d{6}(?:-\d+)?_(auto|hand|vorher|migration)\.db$")


def sichern(db: Datenbank, ordner: Path, anlass="hand") -> Path:
    """Konsistente Kopie im laufenden Betrieb, wird vor dem Umbenennen geprüft."""
    ordner.mkdir(parents=True, exist_ok=True)
    stempel, n = datetime.now().strftime("%Y%m%d-%H%M%S"), 0
    while True:
        ziel = ordner / f"alexandria_{stempel}{f'-{n}' if n else ''}_{anlass}.db"
        if not ziel.exists(): break
        n += 1
    roh = ziel.with_suffix(".teil")
    with closing(sqlite3.connect(roh)) as k:
        with db.schloss: db.v.backup(k)
        if k.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise RuntimeError("Sicherung ist beschädigt")
    roh.replace(ziel)
    if anlass == "auto": aufraeumen(ordner, db.hole("sicherungen_behalten"))
    return ziel


def aufraeumen(ordner: Path, behalten: int):
    """Behält die neuesten automatischen plus je eine pro Monat (12 Monate). Handgemachte bleiben immer."""
    autos = sorted(ordner.glob("alexandria_*_auto.db"), reverse=True)
    monate, schutz = {}, set(autos[:max(3, behalten)])
    for p in autos: monate.setdefault(p.name[11:17], p)
    schutz |= set(list(monate.values())[:12])
    for p in autos:
        if p not in schutz: p.unlink(missing_ok=True)
    for p in sorted(ordner.glob("alexandria_*_vorher.db"), reverse=True)[10:]: p.unlink(missing_ok=True)


def taeglich(db, ordner: Path):
    """Beim Start und danach stündlich aufgerufen: höchstens eine automatische Sicherung pro Tag."""
    heute = datetime.now().strftime("%Y%m%d")
    return None if list(ordner.glob(f"alexandria_{heute}-*_auto.db")) else sichern(db, ordner, "auto")


def liste(ordner: Path):
    return [{"name": p.name, "bytes": p.stat().st_size, "anlass": NAME.match(p.name)[1],
             "am": datetime.strptime(p.name[11:26], "%Y%m%d-%H%M%S").isoformat()}
            for p in sorted(ordner.glob("alexandria_*.db"), reverse=True) if NAME.match(p.name)]


def _einsetzen(db: Datenbank, neu: Path):
    """Ersetzt den Inhalt der laufenden Datenbank durch eine geprüfte Datei.

    Gerätebezogenes bleibt: Zugangsschlüssel, Freigaben, gekoppelte Geräte (ein entferntes Handy soll nicht zurückkommen).
    Das Gerät bekommt eine neue Kennung. Sonst würde es Nummern doppelt vergeben, die ein anderes Gerät schon kennt.
    """
    with db.schloss:
        eigen = {k: db.hole(k) for k in GERAETEEIGEN - {"geraet_id"} if db.eine("SELECT 1 x FROM einstellung WHERE schluessel=?", k)}
        geraete = db.alle("SELECT * FROM geraet")
        with closing(D.verbinden(neu)) as q:
            h = Datenbank.um(q)
            q.execute("BEGIN")
            for k in GERAETEEIGEN: q.execute("DELETE FROM einstellung WHERE schluessel=?", (k,))
            for k, v in eigen.items(): h.setze(k, v)
            q.execute("DELETE FROM geraet")
            for g in geraete: q.execute("INSERT INTO geraet(id,name,schluessel_hash,seit,zuletzt) VALUES(:id,:name,:schluessel_hash,:seit,:zuletzt)", g)
            h.setze("geraet_id", "g" + uuid.uuid4().hex[:16])
            q.execute("COMMIT")
            if q.execute("PRAGMA foreign_key_check").fetchone(): raise ValueError("Die Daten enthalten Verweise ins Leere.")
            q.backup(db.v)
    buch.katalog_einspielen(db)


def _werkstatt(): return tempfile.TemporaryDirectory(prefix="alexandria-")


def zurueck(db: Datenbank, ordner: Path, name: str, ueberall=False) -> str:
    """Stellt eine Sicherung wieder her, auch eine aus einer älteren Programmversion. Der jetzige Stand wird vorher gesichert.

    ueberall=False: Dieses Gerät kehrt genau auf den alten Stand zurück. Ein später angeschlossenes Zweitgerät bringt seine neueren Änderungen wieder mit.
    ueberall=True:  Der alte Stand wird als neue Änderung eingetragen und gilt nach dem Abgleich auf allen Geräten.
    """
    if not NAME.match(name) or not (ordner / name).is_file(): raise LookupError("Sicherung nicht gefunden")
    with _werkstatt() as t:
        kopie = Path(t) / "alt.db"; shutil.copyfile(ordner / name, kopie)
        try:
            with closing(sqlite3.connect(kopie)) as q:
                if q.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise ValueError("Diese Sicherung ist beschädigt.")
                if not 0 < q.execute("PRAGMA user_version").fetchone()[0] <= SCHEMA_VERSION: raise ValueError("Diese Sicherung stammt aus einer neueren Programmversion.")
        except sqlite3.DatabaseError as f: raise ValueError("Diese Sicherung ist beschädigt.") from f
        migration.heben(kopie)
        vorher = sichern(db, ordner, "vorher")
        if ueberall: _als_aenderung(db, kopie)
        else: _einsetzen(db, kopie)
    return vorher.name


def _als_aenderung(db: Datenbank, kopie: Path):
    """Vergleicht das heutige Buch mit dem alten Stand und schreibt jeden Unterschied als neue Änderung."""
    def sieger(d):
        je = {}
        for o in d.alle("SELECT * FROM aenderung WHERE geraet<>?", buch.LOKAL): je.setdefault((o["objekt"], o["uid"], o["feld"]), []).append(o)
        return {k: buch.gewinner(v) for k, v in je.items()}
    with closing(D.verbinden(kopie)) as q:
        h = Datenbank.um(q); alt, alt_weg = sieger(h), {r["uid"] for r in h.alle("SELECT uid FROM werk WHERE geloescht=1")}; alt_da = {r["uid"] for r in h.alle("SELECT uid FROM werk WHERE geloescht=0")}
    with buch.buendel(db):
        jetzt_ = sieger(db)
        for k, o in jetzt_.items():
            if k[2] == "geloescht": continue
            soll = alt.get(k)
            if soll is None and k[0] in ("einstellung", "merkmal", "aussage", "zuordnung", "gleich", "werk"): continue      # kam später dazu, Werke regelt die Löschmarke
            wert = json.loads(soll["wert"]) if soll else None
            if o["wert"] != json.dumps(wert, ensure_ascii=False, sort_keys=True): buch.schreiben(db, *k, wert, rang=max(o["rang"], soll["rang"] if soll else 0), beleg=json.loads(soll["beleg"]) if soll and soll["beleg"] else None)
        for k, o in alt.items():
            if k not in jetzt_ and k[2] != "geloescht": buch.schreiben(db, *k, json.loads(o["wert"]), rang=o["rang"], beleg=json.loads(o["beleg"]) if o["beleg"] else None)
        buch.abschliessen(db)
        for w in db.alle("SELECT uid,geloescht FROM werk"):
            if w["uid"] in alt_da and w["geloescht"]: buch.zurueckholen(db, w["uid"])
            elif not w["geloescht"] and (w["uid"] in alt_weg or w["uid"] not in alt_da) and not buch.ist_entdeckung(db, w["uid"]): buch.loeschen(db, w["uid"])


def exportieren(db: Datenbank) -> dict:
    with db.schloss:
        daten = {t: db.alle(f"SELECT * FROM {t}") for t in TABELLEN}
    daten["einstellung"] = [e for e in daten["einstellung"] if e["schluessel"] not in GERAETEEIGEN]
    return {"format": "alexandria-export", "format_version": 1, "schema": db.version(), "erstellt": jetzt(), "daten": daten}


def importieren(db: Datenbank, paket: dict, ordner: Path) -> dict:
    """Ersetzt den gesamten Bestand. Wird erst vollständig in einer eigenen Datei aufgebaut, gehoben und geprüft."""
    if not isinstance(paket, dict) or paket.get("format") != "alexandria-export": raise ValueError("Das ist keine Alexandria-Exportdatei.")
    schema = paket.get("schema")
    if not isinstance(schema, int) or isinstance(schema, bool) or not 0 < schema <= SCHEMA_VERSION: raise ValueError("Der Export stammt aus einer neueren Programmversion.")
    daten, tabellen = paket.get("daten"), TABELLEN_V1 if schema == 1 else TABELLEN
    if not isinstance(daten, dict) or set(tabellen) - set(daten) or not all(isinstance(daten[t], list) for t in tabellen): raise ValueError("Der Export ist unvollständig.")
    with _werkstatt() as ordner_neu:
        neu = Path(ordner_neu) / "neu.db"
        try:
            with closing(D.verbinden(neu)) as v:
                D.schema_heben(v, schema); v.execute("BEGIN")
                for t in tabellen:
                    spalten = {s["name"] for s in v.execute(f"PRAGMA table_info({t})")}
                    for z in daten[t]:
                        if not isinstance(z, dict) or set(z) - spalten: raise ValueError(f"Unbekannte Felder in „{t}“.")
                        if t == "werk" and z.get("cover") and not re.fullmatch(r"[\w-]+\.(jpg|png|webp)", str(z["cover"])): raise ValueError("Ungültiger Covername.")
                        v.execute(f"INSERT INTO {t}({','.join(z)}) VALUES({','.join('?' * len(z))})", tuple(z.values()))
                if v.execute("PRAGMA foreign_key_check").fetchone(): raise ValueError("Der Export enthält Verweise ins Leere.")
                v.execute("COMMIT")
            migration.heben(neu)
        except (sqlite3.Error, TypeError, KeyError, migration.MigrationFehler) as f: raise ValueError(f"Der Export ist fehlerhaft: {f}") from f
        vorher = sichern(db, ordner, "vorher")
        _einsetzen(db, neu)
    return {"werke": len(daten["werk"]), "vorher": vorher.name}
