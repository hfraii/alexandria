"""Datenbank: Schema, Migrationen, Zugriff. Nur Standardbibliothek.

Neue Schemaversion: Funktion _nach_N schreiben, in MIGRATIONEN eintragen, SCHEMA_VERSION erhöhen. Alte nie ändern.
Migriert wird nur über migration.oeffnen(), das vorher sichert und an einer Kopie probt.
"""
from __future__ import annotations
import json, sqlite3, threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

SCHEMA_VERSION = 3

V1 = """
CREATE TABLE werk(
  id INTEGER PRIMARY KEY, titel TEXT NOT NULL, original TEXT, art TEXT NOT NULL,
  jahr INTEGER, minuten INTEGER, folgen INTEGER, staffeln INTEGER,
  status TEXT, ende TEXT, ton_de TEXT, sprache TEXT,
  anspruch INTEGER, schwere INTEGER, bild INTEGER,
  wirkungen TEXT NOT NULL DEFAULT '[]', satz TEXT, huerde TEXT, beschreibung TEXT, genres TEXT NOT NULL DEFAULT '[]',
  cover TEXT, cover_quelle TEXT, herkunft TEXT NOT NULL, versteckt INTEGER NOT NULL DEFAULT 0,
  angelegt TEXT NOT NULL, UNIQUE(titel, art, jahr));
CREATE TABLE werk_merkmal(werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE,
  merkmal TEXT NOT NULL, gewicht REAL NOT NULL DEFAULT 1, herkunft TEXT NOT NULL, PRIMARY KEY(werk_id, merkmal));
CREATE TABLE beleg(werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE, feld TEXT NOT NULL,
  quelle TEXT NOT NULL, url TEXT, geprueft TEXT, PRIMARY KEY(werk_id, feld));
CREATE TABLE fremd_id(werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE, quelle TEXT NOT NULL,
  kennung TEXT NOT NULL, url TEXT, PRIMARY KEY(werk_id, quelle));
CREATE TABLE eintrag(werk_id INTEGER PRIMARY KEY REFERENCES werk(id) ON DELETE CASCADE,
  zustand TEXT, merken INTEGER NOT NULL DEFAULT 0, favorit INTEGER NOT NULL DEFAULT 0, bewertung INTEGER,
  neigung TEXT, neigung_grund TEXT, komfort INTEGER NOT NULL DEFAULT 0, mit_untertiteln INTEGER NOT NULL DEFAULT 0,
  staffel INTEGER, folge INTEGER, fortschritt TEXT, notiz TEXT, geaendert TEXT NOT NULL,
  CHECK(bewertung IS NULL OR bewertung BETWEEN 1 AND 10));
CREATE TABLE verlauf(id INTEGER PRIMARY KEY, werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE,
  ereignis TEXT NOT NULL, detail TEXT, am TEXT NOT NULL);
CREATE INDEX verlauf_werk ON verlauf(werk_id, am);
CREATE TABLE rueckmeldung(id INTEGER PRIMARY KEY, werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE,
  art TEXT NOT NULL, lage TEXT, am TEXT NOT NULL, bis TEXT);
CREATE TABLE empfohlen(id INTEGER PRIMARY KEY, werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE,
  lage TEXT NOT NULL, platz INTEGER NOT NULL, punkte REAL NOT NULL, am TEXT NOT NULL);
CREATE INDEX empfohlen_am ON empfohlen(am);
CREATE TABLE angebot(id INTEGER PRIMARY KEY, werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE,
  region TEXT NOT NULL DEFAULT 'DE', anbieter TEXT NOT NULL, form TEXT NOT NULL DEFAULT 'abo', url TEXT,
  quelle TEXT NOT NULL, geprueft TEXT, UNIQUE(werk_id, region, anbieter, form));
CREATE TABLE zuordnung(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, werk_id INTEGER REFERENCES werk(id) ON DELETE CASCADE,
  alternativen TEXT NOT NULL DEFAULT '[]', bestaetigt INTEGER NOT NULL DEFAULT 0);
CREATE TABLE merkmal(schluessel TEXT PRIMARY KEY, name TEXT NOT NULL, gruppe TEXT NOT NULL, stufe TEXT NOT NULL,
  start REAL NOT NULL, beleg TEXT, eigen REAL);
CREATE TABLE aussage(id INTEGER PRIMARY KEY, bereich TEXT NOT NULL, art TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE einstellung(schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL);
CREATE TABLE geraet(id INTEGER PRIMARY KEY, name TEXT, schluessel_hash TEXT NOT NULL UNIQUE, seit TEXT NOT NULL, zuletzt TEXT);
"""

# Version 2: unveränderliche Kennungen, Änderungsbuch, getrennte Kenntnis und Konsumhistorie
V2 = """
DROP TABLE werk;
CREATE TABLE werk(
  id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, titel TEXT NOT NULL, original TEXT, art TEXT NOT NULL,
  jahr INTEGER, minuten INTEGER, folgen INTEGER, staffeln INTEGER,
  status TEXT, ende TEXT, ton_de TEXT, sprache TEXT, anspruch INTEGER, schwere INTEGER, bild INTEGER,
  wirkungen TEXT NOT NULL DEFAULT '[]', satz TEXT, huerde TEXT, beschreibung TEXT, genres TEXT NOT NULL DEFAULT '[]',
  cover TEXT, cover_quelle TEXT, herkunft TEXT NOT NULL, versteckt INTEGER NOT NULL DEFAULT 0,
  geloescht INTEGER NOT NULL DEFAULT 0, angelegt TEXT NOT NULL);
CREATE TABLE fremd_neu(werk_id INTEGER NOT NULL REFERENCES werk(id) ON DELETE CASCADE, quelle TEXT NOT NULL,
  kennung TEXT NOT NULL, url TEXT, PRIMARY KEY(werk_id, quelle, kennung));
INSERT INTO fremd_neu SELECT werk_id,quelle,kennung,url FROM fremd_id;
DROP TABLE fremd_id;
ALTER TABLE fremd_neu RENAME TO fremd_id;
CREATE INDEX fremd_kennung ON fremd_id(quelle, kennung);
ALTER TABLE eintrag ADD COLUMN kenntnis TEXT;
ALTER TABLE eintrag ADD COLUMN gewaehlt TEXT;
ALTER TABLE verlauf ADD COLUMN uid TEXT;
ALTER TABLE rueckmeldung ADD COLUMN uid TEXT;
CREATE UNIQUE INDEX verlauf_uid ON verlauf(uid);
CREATE UNIQUE INDEX rueckmeldung_uid ON rueckmeldung(uid);
ALTER TABLE angebot ADD COLUMN ton_de TEXT;
CREATE TABLE aenderung(id TEXT PRIMARY KEY, geraet TEXT NOT NULL, nr INTEGER NOT NULL, uhr TEXT NOT NULL,
  objekt TEXT NOT NULL, uid TEXT NOT NULL, feld TEXT NOT NULL, wert TEXT, rang INTEGER NOT NULL DEFAULT 0, basis TEXT NOT NULL DEFAULT '[]', beleg TEXT);
CREATE INDEX aenderung_ziel ON aenderung(objekt, uid, feld);
CREATE UNIQUE INDEX aenderung_nr ON aenderung(geraet, nr);
CREATE TABLE gleich(uid TEXT PRIMARY KEY, ziel TEXT NOT NULL);
"""

# Version 3: Erinnerungen. Kommt nur dazu, ändert nichts Bestehendes
V3 = "CREATE TABLE termin(uid TEXT PRIMARY KEY, art TEXT NOT NULL, datum TEXT NOT NULL, titel TEXT NOT NULL, text TEXT, werk TEXT, url TEXT, erledigt INTEGER NOT NULL DEFAULT 0)"


def _nach_1(v): [v.execute(s) for s in _saetze(V1)]


def _nach_2(v):
    from . import migration
    migration.nach_2(v, _saetze(V2))


def _nach_3(v): v.execute(V3)


def _saetze(text): return [s for s in (x.strip() for x in text.split(";")) if s]


MIGRATIONEN = {1: _nach_1, 2: _nach_2, 3: _nach_3}

# Reihenfolge ist wichtig für den Import (Fremdschlüssel)
TABELLEN_V1 = ["werk", "werk_merkmal", "beleg", "fremd_id", "eintrag", "verlauf", "rueckmeldung", "empfohlen",
               "angebot", "zuordnung", "merkmal", "aussage", "einstellung"]
TABELLEN_V2 = [*TABELLEN_V1, "aenderung", "gleich"]
TABELLEN = [*TABELLEN_V2, "termin"]
TABELLEN_JE = {1: TABELLEN_V1, 2: TABELLEN_V2, 3: TABELLEN}
# Nie im Export, nie im Abgleich: Zugangsdaten und alles, was genau dieses Gerät beschreibt
GEHEIM = {"tmdb_schluessel", "kopplungen"}
GERAETEEIGEN = GEHEIM | {"geraet_id", "uhr", "uhr_warnung", "nachgesehen", "handy_zugriff", "quellen_erlaubt", "automatisch_nachsehen", "bewegung"}

VORGABEN = {
    "region": "DE", "tonsprachen": ["de"], "anbieter": [], "quellen_erlaubt": [], "sicherungen_behalten": 14,
    "handy_zugriff": False, "neues_zeigen": True, "letzte_lage": None, "einfuehrung_gesehen": False,
    "aktualisiert_am": None, "automatisch_nachsehen": False, "uhr_warnung": None, "bewegung": True, "kinos": [],
}


def jetzt() -> str:
    return datetime.now().isoformat(timespec="seconds")


class NeuereDatenbank(RuntimeError):
    pass


def verbinden(pfad) -> sqlite3.Connection:
    v = sqlite3.connect(str(pfad), check_same_thread=False, isolation_level=None, timeout=15)
    v.row_factory = sqlite3.Row
    v.execute("PRAGMA synchronous=FULL")
    return v


def version(v) -> int: return v.execute("PRAGMA user_version").fetchone()[0]


def schema_heben(v: sqlite3.Connection, ziel: int = SCHEMA_VERSION):
    """Hebt das Schema. Jeder Schritt ist eine eigene Transaktion: ganz oder gar nicht."""
    ist = version(v)
    if ist > SCHEMA_VERSION:
        raise NeuereDatenbank(f"Diese Datenbank (Version {ist}) stammt aus einer neueren Alexandria. Dieses Programm kennt nur Version {SCHEMA_VERSION}.")
    v.execute("PRAGMA foreign_keys=OFF")
    try:
        for n in range(ist + 1, ziel + 1):
            v.execute("BEGIN IMMEDIATE")
            try:
                MIGRATIONEN[n](v)
                v.execute(f"PRAGMA user_version={n}")
                if v.execute("PRAGMA foreign_key_check").fetchone(): raise RuntimeError("Verweise ins Leere nach der Migration")
                v.execute("COMMIT")
            except BaseException:
                v.execute("ROLLBACK"); raise
    finally: v.execute("PRAGMA foreign_keys=ON")


class Datenbank:
    """Eine Verbindung, ein Schloss. Für eine Person völlig ausreichend und einfach korrekt."""

    def __init__(self, pfad: Path | str):
        Path(pfad).parent.mkdir(parents=True, exist_ok=True)
        v = verbinden(pfad)
        try:
            if 0 < version(v) < SCHEMA_VERSION: raise RuntimeError("Ältere Datenbank: bitte über migration.oeffnen() öffnen, damit vorher gesichert wird.")
            schema_heben(v)
        except BaseException: v.close(); raise
        self._einrichten(v, str(pfad), 0)

    def _einrichten(self, v, pfad, tiefe): self.v, self.pfad, self._tiefe, self.schloss, self.buendel = v, pfad, tiefe, threading.RLock(), None

    @classmethod
    def um(cls, v):
        """Hülle um eine Verbindung, die schon in einer Transaktion steckt (nur für Migrationen)."""
        d = cls.__new__(cls); d._einrichten(v, "", 1); return d

    def version(self) -> int: return version(self.v)

    @contextmanager
    def aenderung(self):
        """Alles oder nichts. Verschachtelbar, die äußerste Ebene entscheidet."""
        with self.schloss:
            if self._tiefe == 0: self.v.execute("BEGIN IMMEDIATE")
            self._tiefe += 1
            try: yield self
            except BaseException:
                self._tiefe -= 1
                if self._tiefe == 0: self.v.execute("ROLLBACK")
                raise
            self._tiefe -= 1
            if self._tiefe == 0: self.v.execute("COMMIT")

    def alle(self, sql, *p):
        with self.schloss: return [dict(r) for r in self.v.execute(sql, p)]

    def eine(self, sql, *p):
        with self.schloss:
            r = self.v.execute(sql, p).fetchone()
            return dict(r) if r else None

    def tu(self, sql, *p):
        with self.schloss: return self.v.execute(sql, p)

    # Einstellungen
    def hole(self, schluessel):
        r = self.eine("SELECT wert FROM einstellung WHERE schluessel=?", schluessel)
        return json.loads(r["wert"]) if r else VORGABEN.get(schluessel)

    def setze(self, schluessel, wert):
        self.tu("INSERT INTO einstellung VALUES(?,?) ON CONFLICT(schluessel) DO UPDATE SET wert=excluded.wert",
                schluessel, json.dumps(wert, ensure_ascii=False))

    def einstellungen(self):
        e = {k: self.hole(k) for k in VORGABEN}
        e["tmdb_hinterlegt"] = bool(self.hole("tmdb_schluessel"))
        return e

    def schliessen(self):
        with self.schloss: self.v.close()
