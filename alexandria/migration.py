"""Hebt eine ältere Datenbank auf die aktuelle Version, ohne das Original anzufassen.

1. geprüfte Sicherung (Anlass „migration“, wird nie automatisch gelöscht)
2. Umbau an einer Kopie   3. Vergleich Alt gegen Neu   4. erst dann ersetzt die geprüfte Kopie die alte Datei
Geht etwas schief, bleibt die alte Datenbank, wie sie war.
"""
from __future__ import annotations
import json, os, re, sqlite3, uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from . import buch, db as D
from .db import Datenbank, SCHEMA_VERSION

WERKIDS = buch.KATALOGPFAD.parent / "werk_ids.json"


class MigrationFehler(RuntimeError):
    pass


def _ganz(v):
    if v.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise MigrationFehler("Die Datenbank ist beschädigt.")


def _kopie(von, nach):
    with closing(sqlite3.connect(nach)) as k: von.backup(k); _ganz(k)


def oeffnen(pfad: Path, sicherungen: Path) -> Datenbank:
    """Einziger Weg, eine vorhandene Datenbank zu öffnen."""
    pfad = Path(pfad)
    if pfad.is_file():
        with closing(D.verbinden(pfad)) as v:
            ist = D.version(v)
            if 0 < ist < SCHEMA_VERSION:
                sicherungen.mkdir(parents=True, exist_ok=True)
                n = 0
                while (ziel := sicherungen / f"alexandria_{datetime.now():%Y%m%d-%H%M%S}{f'-{n}' if n else ''}_migration.db").exists(): n += 1
                _kopie(v, ziel.with_suffix(".teil")); ziel.with_suffix(".teil").replace(ziel)
                neu = pfad.with_suffix(".neu"); neu.unlink(missing_ok=True)
                _kopie(v, neu)
        if 0 < ist < SCHEMA_VERSION:
            try: bericht = heben(neu)
            except Exception as f:
                neu.unlink(missing_ok=True)
                raise MigrationFehler(f"Die Datenbank wurde nicht umgestellt und ist unverändert. Grund: {f}") from f
            for s in ("-journal", "-wal", "-shm"): Path(str(pfad) + s).unlink(missing_ok=True)
            os.replace(neu, pfad)
            (sicherungen / (ziel.stem + ".bericht.json")).write_text(json.dumps({**bericht, "sicherung": ziel.name}, ensure_ascii=False, indent=1), encoding="utf-8")
    return Datenbank(pfad)


def heben(pfad: Path) -> dict:
    """Hebt genau diese Datei (immer eine Kopie) und vergleicht vorher mit nachher."""
    with closing(D.verbinden(pfad)) as v:
        ist = D.version(v)
        if ist == SCHEMA_VERSION: return {"von": ist, "nach": ist}
        alt, vorher = (_bild_1(v), None) if ist == 1 else (None, _bild(v, D.TABELLEN_JE[ist]))
        D.schema_heben(v)
        _ganz(v)
        bericht = {"von": ist, "nach": SCHEMA_VERSION, "am": D.jetzt()}
        if alt: bericht |= vergleichen(alt, v)
        elif vorher != _bild(v, D.TABELLEN_JE[ist]): raise MigrationFehler("Nach der Umstellung stimmt der alte Inhalt nicht mehr.")
        return bericht


def _z(v, sql, *p): return [dict(r) for r in v.execute(sql, p)]
def _bild(v, tabellen): return {t: _z(v, f"SELECT * FROM {t} ORDER BY rowid") for t in tabellen}
def _bild_1(v): return {t: _z(v, f"SELECT * FROM {t}") for t in D.TABELLEN_V1}


def vergleichen(alt: dict, v) -> dict:
    """Jede persönliche Angabe muss hinterher noch da sein. Abweichungen sind nur die beabsichtigten und werden gezählt."""
    neu = {t: _z(v, f"SELECT * FROM {t}") for t in D.TABELLEN_V1}
    kanon = {r["uid"]: r["ziel"] for r in v.execute("SELECT * FROM gleich")}
    fehler, hinweis = [], {"werke": len(neu["werk"]), "konsum_offen": 0, "ton_wahrscheinlich": 0, "zusammengefuehrt": len(kanon)}
    nr = {r["id"] for r in neu["werk"]}
    if kanon: hinweis["hinweis"] = "Dubletten mit gleicher externer Kennung wurden zusammengeführt"
    if len(alt["werk"]) - len(kanon) > len(neu["werk"]): fehler.append("Werke fehlen")
    e = {x["werk_id"]: x for x in neu["eintrag"]}
    konsum = angenommene_historie(alt)
    for x in alt["eintrag"]:
        if x["werk_id"] not in nr: continue
        y = e.get(x["werk_id"]) or {}
        for k, w in x.items():
            if k in ("werk_id", "geaendert"): continue
            if k == "zustand" and x["werk_id"] in konsum:
                hinweis["konsum_offen"] += 1
                if y.get(k) is not None or y.get("kenntnis") != "genannt": fehler.append(f"Kenntnisstand von Werk {x['werk_id']}")
            elif (y.get(k) or None) != (w or None): fehler.append(f"{k} von Werk {x['werk_id']}")
    w = {x["id"]: x for x in neu["werk"]}
    if not kanon and {(x["werk_id"], x["merkmal"]) for x in alt["werk_merkmal"]} != {(x["werk_id"], x["merkmal"]) for x in neu["werk_merkmal"]}: fehler.append("Merkmale")
    for x in alt["werk"]:
        y = w.get(x["id"])
        if not y: continue
        for k in ("titel", "original", "art", "jahr", "minuten", "folgen", "staffeln", "status", "ende", "ton_de", "sprache", "satz", "huerde", "beschreibung", "cover", "versteckt", "herkunft"):
            if k == "ton_de" and x[k] == "ja" and y[k] == "wahrscheinlich": hinweis["ton_wahrscheinlich"] += 1
            elif (x[k] or None) != (y[k] or None): fehler.append(f"{k} von „{x['titel']}“")
    def menge(t, *s): return sorted(tuple(str(x[k]) for k in s) for x in t)
    for t, s in (("fremd_id", ("quelle", "kennung")), ("verlauf", ("ereignis", "detail", "am")), ("rueckmeldung", ("art", "am")), ("aussage", ("bereich", "art", "text")), ("zuordnung", ("name", "werk_id", "bestaetigt")),
                 ("merkmal", ("schluessel", "stufe", "start", "eigen")), ("empfohlen", ("werk_id", "am")), ("angebot", ("anbieter", "form", "url"))):
        if set(menge(alt[t], *s)) - set(menge(neu[t], *s)): fehler.append(f"Inhalt von {t}")
    ein = {x["schluessel"]: json.loads(x["wert"]) for x in neu["einstellung"]}
    for x in alt["einstellung"]:
        if ein.get(x["schluessel"]) != json.loads(x["wert"]): fehler.append(f"Einstellung {x['schluessel']}")
    if fehler: raise MigrationFehler("Vergleich gescheitert: " + "; ".join(fehler[:8]))
    return hinweis


def angenommene_historie(alt: dict) -> set:
    """Werke, die Version 1 nur deshalb „abgeschlossen“ nannte, weil sie im Interview vorkamen."""
    echt = {x["werk_id"] for x in alt["verlauf"] if x["ereignis"] in ("zustand", "schon_gesehen", "folge")}
    return {x["werk_id"] for x in alt["eintrag"] if x["zustand"] == "fertig" and x["neigung"] and x["werk_id"] not in echt and x["bewertung"] is None}


def nach_2(v, saetze):
    """Version 1 -> 2: gibt jedem Werk eine feste Kennung und schreibt alles Persönliche ins Änderungsbuch."""
    alt = _bild_1(v)
    # Die Verweise hängen an werk. Erst beiseitelegen, dann umbauen.
    empfohlen = alt["empfohlen"]
    for t in ("werk_merkmal", "beleg", "eintrag", "verlauf", "rueckmeldung", "empfohlen", "angebot", "zuordnung", "fremd_id", "aussage"): v.execute(f"DELETE FROM {t}")
    for s in saetze: v.execute(s)
    if not alt["werk"]: return
    db = Datenbank.um(v)
    ids = json.loads(WERKIDS.read_text(encoding="utf-8")); kat = buch.katalog()
    nach = lambda t: {w: [x for x in alt[t] if x["werk_id"] == w] for w in {x["werk_id"] for x in alt[t]}}
    belege, merkmale, eintraege, fremd, angebote, verlauf, rueck = (nach(t) for t in ("beleg", "werk_merkmal", "eintrag", "fremd_id", "angebot", "verlauf", "rueckmeldung"))
    konsum, uid = angenommene_historie(alt), {}
    with buch.buendel(db):
        for w in alt["werk"]:
            i = w["id"]; u = uid[i] = (ids.get(f"{w['art']}|{w['titel']}") if w["herkunft"] == "katalog" else None) or "u" + uuid.uuid4().hex
            # Zeile mit alter Nummer und Cover anlegen, den Rest berechnet das Buch
            v.execute("INSERT INTO werk(id,uid,titel,art,cover,cover_quelle,herkunft,angelegt) VALUES(?,?,?,?,?,?,?,?)", (i, u, w["titel"], w["art"], w["cover"], w["cover_quelle"], w["herkunft"], w["angelegt"]))
            k, b = kat.get(u), {x["feld"]: x for x in belege.get(i, [])}
            lokal = w["herkunft"] == "entdeckt" and not (i in eintraege or i in verlauf or i in rueck)
            def schreib(f, wert, rang, beleg=None): buch.schreiben(db, "werk", u, f, wert, rang, beleg, uhr=buch.START, lokal=lokal)
            for f in buch.WERK:
                wert = json.loads(w[f]) if f in buch.LISTEN else w[f]
                if f == "versteckt": wert = int(wert) or None
                q = b.get(f, {}).get("quelle"); rang = {"du": buch.DU, None: buch.ANLAGE, "redaktion": buch.ANLAGE, "recherche": buch.KATALOG}.get(q, buch.ONLINE)
                if k and f in ("herkunft", "angelegt"): continue
                if k and rang <= buch.KATALOG and not buch._leer(wert) and f != "versteckt":
                    if k.get(f) == wert: continue
                    rang = buch.ONLINE       # weicht vom Katalog ab, also später ergänzt: behalten
                if wert in (None, "", []): continue
                schreib(f, wert, rang, {"quelle": q, "url": b[f]["url"], "geprueft": b[f]["geprueft"]} if q else None)
            if not k and merkmale.get(i): schreib("merkmale", {"liste": [m["merkmal"] for m in merkmale[i]], "herkunft": merkmale[i][0]["herkunft"]}, buch.ANLAGE)
            for x in fremd.get(i, []): buch.schreiben(db, "fremd", u, f"{x['quelle']}:{x['kennung']}", {"url": x["url"]}, buch.ONLINE, uhr=buch.START, lokal=lokal)
            for x in angebote.get(i, []):
                if k and k["anbieter"] and k["anbieter"][0] == x["anbieter"] and k["anbieter"][1] == x["url"]: continue
                buch.schreiben(db, "angebot", u, f"{x['region']}|{x['anbieter']}|{x['form']}", {"url": x["url"], "quelle": x["quelle"], "geprueft": x["geprueft"]}, buch.DU if x["quelle"] == "du" else buch.ONLINE, uhr=buch.START, lokal=lokal)
            if k and k["anbieter"] and not any(x["anbieter"] == k["anbieter"][0] for x in angebote.get(i, [])) : buch.schreiben(db, "angebot", u, f"DE|{k['anbieter'][0]}|abo", None, buch.ONLINE, uhr=buch.START)
            for e in eintraege.get(i, []):
                # Nach dem Anlegen noch einmal geändert? Dann war sie es selbst und die Zeit zählt.
                try: selbst = (datetime.fromisoformat(e["geaendert"]) - datetime.fromisoformat(w["angelegt"])).total_seconds() > 5
                except (ValueError, TypeError): selbst = False
                uhr = f"{int(datetime.fromisoformat(e['geaendert']).timestamp() * 1000):013d}-0000" if selbst else buch.START
                if i in konsum: e = {**e, "zustand": None, "kenntnis": "genannt"}
                for f in buch.EINTRAG:
                    if e.get(f) not in (None, 0) or (f in ("folge", "staffel") and e.get(f) == 0): buch.schreiben(db, "eintrag", u, f, e[f], uhr=uhr, lokal=False)
            for x in verlauf.get(i, []): buch.schreiben(db, "verlauf", u, "e" + uuid.uuid4().hex[:20], {k: x[k] for k in ("ereignis", "detail", "am")}, uhr=buch.START, lokal=False)
            for x in rueck.get(i, []): buch.schreiben(db, "rueckmeldung", u, "r" + uuid.uuid4().hex[:20], {k: x[k] for k in ("art", "lage", "am", "bis")}, uhr=buch.START, lokal=False)
        db.buendel["uids"] |= set(uid.values()); db.buendel["rest"].add("merkmal")
        for m in alt["merkmal"]:
            buch.schreiben(db, "merkmal", m["schluessel"], "profil", {k: m[k] for k in ("stufe", "start", "beleg")}, uhr=buch.START)
            if m["eigen"] is not None: buch.schreiben(db, "merkmal", m["schluessel"], "eigen", m["eigen"])
        for n, a in enumerate(alt["aussage"]): buch.schreiben(db, "aussage", f"a{n:04d}", "text", {"bereich": a["bereich"], "art": a["art"], "text": a["text"], "platz": n}, uhr=buch.START)
        for z in alt["zuordnung"]:
            if z["werk_id"] in uid: buch.schreiben(db, "zuordnung", z["name"], "ziel", {"werk": uid[z["werk_id"]], "alternativen": [uid[a] for a in json.loads(z["alternativen"]) if a in uid], "bestaetigt": bool(z["bestaetigt"])}, uhr=buch.START)
        for e in alt["einstellung"]:
            if e["schluessel"] in buch.GETEILT: buch.schreiben(db, "einstellung", e["schluessel"], "wert", json.loads(e["wert"]))
    fest = {r["uid"]: r["id"] for r in v.execute("SELECT uid,id FROM werk")}
    for x in empfohlen:
        i = fest.get(buch.ziel(db, uid.get(x["werk_id"], "")))
        if i: v.execute("INSERT INTO empfohlen(id,werk_id,lage,platz,punkte,am) VALUES(?,?,?,?,?,?)", (x["id"], i, x["lage"], x["platz"], x["punkte"], x["am"]))
