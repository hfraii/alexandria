"""Der Fundus: viele tausend Werke aus Wikidata (CC0), die noch nicht zur Bibliothek gehören.

Eigene Datei `fundus.db`. Sie enthält nichts Persönliches, steht in keiner Sicherung und lässt sich jederzeit neu holen.
Ein Werk kommt erst in die Bibliothek, wenn du es auswählst oder wenn es als Fundstück vorgeschlagen wird.

Gesammelt wird in Abschnitten (Art und Zeitraum). Jeder fertige Abschnitt bleibt, auch wenn danach abgebrochen wird.
Die Auswahl richtet sich nach der Zahl der Wikipedia-Sprachen, mit festem Anteil je Zeitraum. So verdrängt Neues nicht das Alte.
Diese Zahl entscheidet nur, was aufgenommen wird. In Empfehlungen und Punkte geht sie nirgends ein.
"""
from __future__ import annotations
import hashlib, json, re, sqlite3, threading
from datetime import date, datetime, timedelta
from pathlib import Path
from saat.merkmale import REGELN, STAERKEN
from . import buch
from .db import jetzt
from .quellen.basis import GENRE_WIRKUNG, QuelleFehler, einfach, jahr_aus

VERSION = 1
SCHEMA = """
CREATE TABLE werk(qid TEXT PRIMARY KEY, art TEXT NOT NULL, titel TEXT NOT NULL, original TEXT, jahr INTEGER, minuten INTEGER, folgen INTEGER, staffeln INTEGER,
  sprache TEXT, ende INTEGER, genres TEXT NOT NULL DEFAULT '[]', dewiki TEXT, enwiki TEXT, stand TEXT NOT NULL) WITHOUT ROWID;
CREATE INDEX werk_art ON werk(art, jahr);
CREATE INDEX werk_dewiki ON werk(dewiki);
CREATE INDEX werk_enwiki ON werk(enwiki);
CREATE TABLE eigenschaft(qid TEXT NOT NULL REFERENCES werk(qid) ON DELETE CASCADE, merkmal TEXT NOT NULL, staerke INTEGER NOT NULL, PRIMARY KEY(qid, merkmal)) WITHOUT ROWID;
CREATE INDEX eigenschaft_merkmal ON eigenschaft(merkmal);
CREATE TABLE name(einfach TEXT NOT NULL, qid TEXT NOT NULL REFERENCES werk(qid) ON DELETE CASCADE, PRIMARY KEY(einfach, qid)) WITHOUT ROWID;
CREATE TABLE fremd(quelle TEXT NOT NULL, kennung TEXT NOT NULL, qid TEXT NOT NULL REFERENCES werk(qid) ON DELETE CASCADE, PRIMARY KEY(quelle, kennung, qid)) WITHOUT ROWID;
CREATE INDEX fremd_qid ON fremd(qid);
CREATE TABLE folgt(qid TEXT NOT NULL REFERENCES werk(qid) ON DELETE CASCADE, auf TEXT NOT NULL, PRIMARY KEY(qid, auf)) WITHOUT ROWID;
CREATE INDEX folgt_auf ON folgt(auf);
CREATE TABLE reihe(qid TEXT NOT NULL REFERENCES werk(qid) ON DELETE CASCADE, reihe TEXT NOT NULL, PRIMARY KEY(qid, reihe)) WITHOUT ROWID;
CREATE TABLE begriff(qid TEXT PRIMARY KEY, en TEXT, de TEXT, code TEXT) WITHOUT ROWID;
CREATE TABLE abschnitt(schluessel TEXT PRIMARY KEY, stand TEXT NOT NULL, zahl INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE merker(schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL, stand TEXT NOT NULL) WITHOUT ROWID;
"""
# Art -> (Klassen, Ziel, Mindestzahl an Wikipedia-Sprachen). Reihenfolge: das Speziellere zuerst, damit ein Anime nicht als Serie landet.
# Die Wörter dienen der Selbstprüfung: Heißt eine Klasse bei Wikidata anders als erwartet, wird sie nicht benutzt.
PLAN = {
    "anime": ({"Q63952888": "anime", "Q20650540": "anime", "Q1107": "anime"}, 1500, 4),
    "manga": ({"Q21198342": "manga", "Q8274": "manga"}, 1100, 4),
    "spiel": ({"Q7889": "video game"}, 2600, 7),
    "serie": ({"Q5398426": "television series", "Q1259759": "miniseries|mini-series|limited series", "Q581714": "animated"}, 2800, 7),
    "film": ({"Q11424": "film", "Q202866": "animat", "Q29168811": "animat"}, 5000, 12),
    "buch": ({"Q7725634": "literary work|written work", "Q8261": "novel"}, 3400, 7),
}
GRENZEN = {"anime": (1960, 1985, 1995, 2003, 2009, 2014, 2018, 2022), "manga": (1950, 1980, 1990, 1998, 2005, 2012, 2018), "spiel": (1975, 1990, 1996, 2001, 2005, 2009, 2013, 2017, 2021),
           "serie": (1950, 1975, 1988, 1997, 2003, 2008, 2012, 2015, 2018, 2021), "film": (1915, 1935, 1950, 1960, 1970, 1980, 1987, 1993, 1998, 2002, 2006, 2010, 2013, 2016, 2019, 2022),
           "buch": (1500, 1800, 1860, 1900, 1930, 1950, 1970, 1985, 1997, 2006, 2014)}
NICHT = re.compile(r"porn|hentai|erotic|sexploitation|eroge|lolicon|shotacon|propaganda", re.I)
KEIN_BUCH = re.compile(r"poe(m|try)|play\b|song|hymn|scripture|religious text|sacred|treatise|essay|dictionary|encyclop|textbook|speech|libretto|epic poem|non-?fiction|biograph|memoir|manifesto|pamphlet|diary", re.I)
BUCH = re.compile(r"novel|novella|fiction|fairy tale|short stor|graphic", re.I)
NEBENBEI = re.compile(r"^(film|feature film|television series|anime|manga|literary work|written work|book|video game)$", re.I)


class Fundus:
    """Zugriff auf die Datei. Ist sie beschädigt oder veraltet, wird sie weggelegt und neu begonnen: Es hängt nichts Persönliches daran."""

    def __init__(self, pfad: Path):
        self.pfad, self.schloss = Path(pfad), threading.RLock()
        try: self._oeffnen()
        except sqlite3.DatabaseError:
            if getattr(self, "v", None): self.v.close()
            for e in ("", "-wal", "-shm", "-journal"): Path(str(pfad) + e).unlink(missing_ok=True)
            self._oeffnen()

    def _oeffnen(self):
        self.v = sqlite3.connect(str(self.pfad), check_same_thread=False, isolation_level=None, timeout=15); self.v.row_factory = sqlite3.Row
        n = self.v.execute("PRAGMA user_version").fetchone()[0]
        if n not in (0, VERSION): raise sqlite3.DatabaseError("anderer Stand")
        self.v.execute("PRAGMA foreign_keys=ON"); self.v.execute("PRAGMA synchronous=NORMAL")
        if n == 0:
            self.v.execute("BEGIN")
            for s in SCHEMA.split(";"):
                if s.strip(): self.v.execute(s)
            self.v.execute(f"PRAGMA user_version={VERSION}"); self.v.execute("COMMIT")

    def alle(self, sql, *p):
        with self.schloss: return [dict(r) for r in self.v.execute(sql, p)]

    def eine(self, sql, *p):
        with self.schloss: r = self.v.execute(sql, p).fetchone(); return dict(r) if r else None

    def zusammen(self, f):
        with self.schloss:
            self.v.execute("BEGIN IMMEDIATE")
            try: r = f(self.v.execute); self.v.execute("COMMIT"); return r
            except BaseException: self.v.execute("ROLLBACK"); raise

    def merke(self, k, wert):
        with self.schloss: self.v.execute("INSERT OR REPLACE INTO merker VALUES(?,?,?)", (k, json.dumps(wert, ensure_ascii=False), jetzt()))

    def gemerkt(self, k):
        r = self.eine("SELECT wert,stand FROM merker WHERE schluessel=?", k)
        return (json.loads(r["wert"]), r["stand"]) if r else (None, None)

    def zahl(self) -> dict: return {r["art"]: r["n"] for r in self.alle("SELECT art, COUNT(*) n FROM werk GROUP BY art")}
    def schliessen(self):
        with self.schloss: self.v.close()


# ---------- Deuten: nur aus Genre- und Themennamen ----------
def eigenschaften(genres, themen=()) -> dict:
    """Eigenschaft -> Stärke. Ein Thema zählt nie stärker als 2, denn es sagt nur, dass etwas vorkommt."""
    aus = {}
    for liste, hoechstens in ((genres, 3), (themen, 2)):
        for g in liste:
            for muster, m in REGELN:
                if re.search(muster, g, re.I):
                    for k, n in m.items(): aus[k] = max(aus.get(k, 0), min(n, hoechstens))
    return aus


def wirkungen(genres) -> list:
    return list(dict.fromkeys(w for g in genres for k, w in GENRE_WIRKUNG.items() if re.search(rf"\b{re.escape(k)}\b", g, re.I)))[:3]


# ---------- Sammeln ----------
def abschnitte(heute: date) -> list[tuple]:
    """(Schlüssel, Art, von, bis, Quote). Die neuesten Jahre zuerst, denn die fehlen im Startkatalog am meisten."""
    aus = []
    for art, (_, ziel, _) in PLAN.items():
        g = [*GRENZEN[art], heute.year + 2]
        aus += [(f"{art}|{a}-{b}", art, a, b, -(-ziel // (len(g) - 1))) for a, b in zip(g, g[1:])]
    return sorted(aus, key=lambda x: (-x[2] // 10, list(PLAN).index(x[1])))


def sammeln(f: Fundus, q, stand: dict, halt, heute: date | None = None, nur_neues=False) -> dict:
    """Holt alles, was noch fehlt. `q` ist die freigegebene Quelle Wikidata, `halt()` sagt, ob abgebrochen wurde."""
    heute, neu, fehler = heute or date.today(), 0, []
    klassen = q.klassen({k: w for a, (ks, _, _) in PLAN.items() for k, w in ks.items()})
    da = {r["schluessel"] for r in f.alle("SELECT schluessel FROM abschnitt")}
    arbeit = [(f"{a}|neu", a, heute.year - 1, heute.year + 2, 250) for a in PLAN] if nur_neues else [x for x in abschnitte(heute) if x[0] not in da]
    stand["gesamt"] = len(arbeit)
    for s, art, von, bis, quote in arbeit:
        if halt(): break
        stand["schritt"] = f"{art}|{von}|{bis}"
        try:
            ks = [k for k in PLAN[art][0] if k in klassen]
            if not ks: raise QuelleFehler(f"Wikidata kennt die erwarteten Klassen für „{art}“ nicht mehr.")
            ids = q.kennungen(ks, von, bis, PLAN[art][2], int(quote * 1.3) + 10)
            bekannt = {r["qid"]: r["art"] for r in f.alle("SELECT qid,art FROM werk")}
            fehlt = [i for i in ids if i not in bekannt][:max(0, int(quote * 1.3) + 10)]
            n = 0
            for i in range(0, len(fehlt), 120):
                if halt(): break
                n += einlagern(f, q, fehlt[i:i + 120], art)
                stand["werke"] = f.eine("SELECT COUNT(*) n FROM werk")["n"]
            if halt(): break
            neu += n; f.zusammen(lambda tu: tu("INSERT OR REPLACE INTO abschnitt VALUES(?,?,?)", (s, jetzt(), n)))
            fehler = []
        except QuelleFehler as e:
            fehler.append(str(e))
            if str(e) not in stand["fehler"]: stand["fehler"].append(str(e))
            if len(fehler) >= 3: break      # dreimal hintereinander: die Quelle will gerade nicht
        stand["fertig"] += 1
    if not halt() and not fehler: f.merke("aktualisiert", jetzt())
    offen = 0 if nur_neues else len([x for x in abschnitte(heute) if x[0] not in {r["schluessel"] for r in f.alle("SELECT schluessel FROM abschnitt")}])
    return {"neu": neu, "werke": f.eine("SELECT COUNT(*) n FROM werk")["n"], "offen": offen}


def einlagern(f: Fundus, q, ids: list, art: str) -> int:
    roh = q.angaben(ids)
    fehlend = {v for w in roh.values() for p in ("genre", "thema", "form", "sprache") for v in w.get(p, ())} - {r["qid"] for r in f.alle("SELECT qid FROM begriff")}
    namen = q.begriffe(sorted(fehlend)) if fehlend else {}
    def tun(tu):
        for k in fehlend: b = namen.get(k, {}); tu("INSERT OR REPLACE INTO begriff VALUES(?,?,?,?)", (k, b.get("en"), b.get("de"), b.get("code")))
        b, n = {r["qid"]: dict(r) for r in tu("SELECT * FROM begriff")}, 0
        deutsch = {x["en"]: x["de"] for x in b.values() if x["en"] and x["de"]}
        for qid in ids:
            w = aufbereiten(roh.get(qid) or {}, art, b, deutsch)
            if not w: continue
            tu("INSERT OR REPLACE INTO werk VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (qid, art, *(w[k] for k in ("titel", "original", "jahr", "minuten", "folgen", "staffeln", "sprache", "ende")), json.dumps(w["genres"], ensure_ascii=False), w["dewiki"], w["enwiki"], jetzt()[:10]))
            for k, s in w["eigenschaften"].items(): tu("INSERT OR REPLACE INTO eigenschaft VALUES(?,?,?)", (qid, k, s))
            for x in w["namen"]: tu("INSERT OR IGNORE INTO name VALUES(?,?)", (x, qid))
            for quelle, kennung in w["fremd"]: tu("INSERT OR IGNORE INTO fremd VALUES(?,?,?)", (quelle, kennung, qid))
            for x in w["folgt"]: tu("INSERT OR IGNORE INTO folgt VALUES(?,?)", (qid, x))
            for x in w["reihe"]: tu("INSERT OR IGNORE INTO reihe VALUES(?,?)", (qid, x))
            n += 1
        return n
    return f.zusammen(tun)


def eindeutig(l): return l[0] if len(set(l)) == 1 else None


def aufbereiten(w: dict, art: str, b: dict, deutsch: dict) -> dict | None:
    """Macht aus Rohwerten ein Werk. Mehrdeutiges bleibt leer. None heißt: gehört nicht hierher."""
    name = lambda k: (b.get(k) or {}).get("en") or ""
    genres, themen, formen = ([name(x) for x in w.get(p, ()) if name(x)] for p in ("genre", "thema", "form"))
    titel = w.get("de") or w.get("en") or w.get("mul")
    jahre = [j for j in (jahr_aus(x) for x in w.get("datum", ())) if j]
    if not titel or not jahre or any(NICHT.search(g) for g in genres): return None
    if art == "buch" and (any(KEIN_BUCH.search(x) for x in formen + genres) or not any(BUCH.search(x) for x in formen + genres)): return None
    genres = [g for g in dict.fromkeys(genres) if not NEBENBEI.match(g)]
    minuten, folgen, staffeln = ([int(float(x)) for x in w.get(p, ())] for p in ("minuten", "folgen", "staffeln"))
    dauer = eindeutig(minuten) if art in ("film", "serie", "anime") else None
    codes = [c for c in ((b.get(x) or {}).get("code") for x in w.get("sprache", ())) if c]
    original = eindeutig(w.get("original", [])) or (w.get("en") if w.get("en") != titel else None)
    return {"titel": titel[:300], "original": (original or "")[:300] or None, "jahr": min(jahre), "minuten": dauer if dauer and 1 <= dauer <= 900 else None,
            "folgen": max(folgen) if folgen and art in ("serie", "anime") else None, "staffeln": max(staffeln) if staffeln and art in ("serie", "anime") else None, "sprache": eindeutig(codes), "ende": max((j for j in (jahr_aus(x) for x in w.get("ende", ())) if j), default=None),
            "genres": [deutsch.get(g, g) for g in genres][:8], "eigenschaften": eigenschaften(genres, themen), "dewiki": w.get("dewiki"), "enwiki": w.get("enwiki"),
            "namen": {einfach(x) for x in (titel, w.get("en"), w.get("mul"), *w.get("original", ()))} - {""}, "fremd": w.get("fremd", []), "folgt": set(w.get("folgt", ())), "reihe": set(w.get("reihe", ())), "wirkungen": wirkungen(genres)}


# ---------- Lesen ----------
def verwandt(a: str, b: str) -> bool: return a == b or {a, b} <= {"serie", "anime"} or {a, b} <= {"film", "anime"}


def im_regal(f: Fundus, db) -> dict:
    """qid -> Nummer des Werks in der Bibliothek. Gleich heißt: dieselbe externe Kennung oder Name, Art und Jahr passen."""
    aus, werke = {}, db.alle("SELECT id,titel,original,art,jahr FROM werk")
    fremd = {(r["quelle"], r["kennung"]): r["werk_id"] for r in db.alle("SELECT quelle,kennung,werk_id FROM fremd_id")}
    for (q, k), wid in fremd.items():
        if q == "wikidata": aus[k] = wid
        else:
            for r in f.alle("SELECT qid FROM fremd WHERE quelle=? AND kennung=?", q, k): aus.setdefault(r["qid"], wid)
    for w in werke:
        for n in {einfach(w["titel"]), einfach(w["original"])} - {""}:
            for r in f.alle("SELECT n.qid, x.art, x.jahr FROM name n JOIN werk x USING(qid) WHERE n.einfach=?", n):
                if verwandt(w["art"], r["art"]) and w["jahr"] and abs(w["jahr"] - r["jahr"]) <= 1: aus.setdefault(r["qid"], w["id"])
    return aus


def suchen(f: Fundus, db, text="", art=None, merkmale=(), von=None, bis=None, hoechstens=60) -> dict:
    """Sucht ohne Netz. Leerer Text ist erlaubt, wenn nach Eigenschaften gefiltert wird."""
    wo, p = ["1"], []
    if text:
        k = einfach(text)
        if not k: return {"treffer": [], "gesamt": 0}
        wo.append("w.qid IN (SELECT qid FROM name WHERE einfach LIKE ?)"); p.append(f"%{k}%")
    if art: wo.append("w.art=?"); p.append(art)
    if von: wo.append("w.jahr>=?"); p.append(von)
    if bis: wo.append("w.jahr<=?"); p.append(bis)
    for m in merkmale: wo.append("EXISTS(SELECT 1 FROM eigenschaft e WHERE e.qid=w.qid AND e.merkmal=?)"); p.append(m)
    w = " AND ".join(wo); regal = im_regal(f, db)
    l = f.alle(f"SELECT w.* FROM werk w WHERE {w} ORDER BY (w.qid IN (SELECT qid FROM name WHERE einfach=?)) DESC, w.titel COLLATE NOCASE LIMIT ?", *p, einfach(text), hoechstens)
    return {"treffer": [zeigen(x, regal) for x in l], "gesamt": f.eine(f"SELECT COUNT(*) n FROM werk w WHERE {w}", *p)["n"]}


def zeigen(w, regal) -> dict:
    return {**{k: w[k] for k in ("qid", "art", "titel", "original", "jahr", "minuten", "folgen")}, "genres": json.loads(w["genres"]), "id": regal.get(w["qid"]), "url": f"https://www.wikidata.org/wiki/{w['qid']}"}


def uid_von(qid) -> str: return "u" + hashlib.sha256(f"wikidata:{qid}".encode()).hexdigest()[:32]      # aus der festen externen Kennung, nie aus Titel oder Jahr


def aufnehmen(f: Fundus, db, qid: str, lokal=False) -> int:
    """Stellt ein Werk aus dem Fundus ins Regal. `lokal` heißt: nur als Fundstück, noch nicht von dir gewählt."""
    w = f.eine("SELECT * FROM werk WHERE qid=?", qid)
    if not w: raise LookupError("Dieses Werk ist nicht im Fundus.")
    da = im_regal(f, db).get(qid)
    if da: return da
    e, genres = {r["merkmal"]: r["staerke"] for r in f.alle("SELECT * FROM eigenschaft WHERE qid=?", qid)}, json.loads(w["genres"])
    en = [r["en"] for g in genres for r in f.alle("SELECT en FROM begriff WHERE de=? OR en=? LIMIT 1", g, g) if r["en"]]
    beleg, uid = {"quelle": "wikidata", "url": f"https://www.wikidata.org/wiki/{qid}", "geprueft": w["stand"]}, uid_von(qid)
    with buch.buendel(db):
        buch.anlegen(db, {**{k: w[k] for k in ("titel", "original", "art")}, "genres": genres, "wirkungen": wirkungen(en), "merkmale": list(e), "staerken": e, "merkmal_herkunft": "genre"}, "entdeckt" if lokal else "online", lokal=lokal, uid=uid)
        for k in ("jahr", "minuten", "folgen", "staffeln", "sprache"):
            if w[k]: buch.schreiben(db, "werk", uid, k, w[k], buch.ONLINE, beleg, lokal=lokal)
        buch.schreiben(db, "fremd", uid, f"wikidata:{qid}", {"url": beleg["url"]}, buch.ONLINE, lokal=lokal)
        for r in f.alle("SELECT quelle,kennung FROM fremd WHERE qid=? AND quelle IN ('tvmaze','tmdb','anilist')", qid): buch.schreiben(db, "fremd", uid, f"{r['quelle']}:{r['kennung']}", {"url": None}, buch.ONLINE, lokal=lokal)
    return db.eine("SELECT id FROM werk WHERE uid=?", buch.ziel(db, uid))["id"]


def fundstuecke(f: Fundus, db, hoechstens=24) -> int:
    """Stellt die passendsten Werke, die du noch nicht hast, als Fundstücke ins Regal. Popularität spielt dabei keine Rolle."""
    from . import empfehlung as E
    g, regal = E.geschmack(db), im_regal(f, db)
    mag = {k: v["gesamt"] for k, v in g.items() if abs(v["gesamt"]) > .05}
    if not any(v > 0 for v in mag.values()): return 0
    punkte, art = {}, {}
    for r in f.alle("SELECT e.qid,e.merkmal,e.staerke,w.art,w.jahr FROM eigenschaft e JOIN werk w USING(qid) WHERE w.jahr<=?", date.today().year):
        if r["qid"] in regal: continue
        art[r["qid"]] = r["art"]; b = mag.get(r["merkmal"], 0) * STAERKEN[r["staerke"]]; punkte.setdefault(r["qid"], []).append(b * 2 if b < -.8 else b)
    summe = {q: sum(l) / (1 + .45 * max(0, sum(abs(b) > .05 for b in l) - 2)) for q, l in punkte.items()}
    tag, je, n = date.today().isoformat()[:7], {}, 0
    for q in sorted(summe, key=lambda q: -summe[q] - hashlib.sha256(f"{tag}:{q}".encode()).digest()[0] / 1275):      # jeden Monat eine etwas andere Auswahl
        if n >= hoechstens or summe[q] <= .3: break
        if je.get(art[q], 0) >= -(-hoechstens // 5): continue
        aufnehmen(f, db, q, lokal=True); je[art[q]] = je.get(art[q], 0) + 1; n += 1
    return n


def fortsetzungen(f: Fundus, db) -> list[dict]:
    """Was auf etwas folgt, das du kennst und mochtest. Nur aus Wikidata-Verweisen, ohne Netz."""
    regal = im_regal(f, db); zurueck = {}
    for q, wid in regal.items(): zurueck.setdefault(wid, []).append(q)
    e = {r["werk_id"]: r for r in db.alle("SELECT e.*, w.titel FROM eintrag e JOIN werk w ON w.id=e.werk_id WHERE w.geloescht=0 AND (e.zustand IN ('fertig','aktiv') OR e.favorit=1 OR e.bewertung IS NOT NULL OR e.neigung='positiv')")}
    gut = {i: r for i, r in e.items() if not (r["bewertung"] and r["bewertung"] < 6) and r["neigung"] not in ("negativ",) and r["zustand"] != "uninteressant"}
    aus = []
    for wid, r in gut.items():
        for q in zurueck.get(wid, ()):
            for n in f.alle("SELECT w.* FROM folgt x JOIN werk w ON w.qid=x.qid WHERE x.auf=?", q):
                nid = regal.get(n["qid"])
                if nid in e or any(a["qid"] == n["qid"] for a in aus): continue
                aus.append({**zeigen(n, regal), "nach": {"id": wid, "titel": r["titel"]}, "kommt": n["jahr"] > date.today().year})
    return sorted(aus, key=lambda x: (-x["jahr"], x["titel"]))


def faellig(f: Fundus, tage=30) -> bool:
    _, s = f.gemerkt("aktualisiert")
    return bool(s) and datetime.now() - datetime.fromisoformat(s) > timedelta(days=tage)
