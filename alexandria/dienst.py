"""Anwendungslogik hinter den Adressen in server.py. Kennt kein HTTP."""
from __future__ import annotations
import base64, hashlib, io, json, re, secrets, socket, time
from datetime import datetime
from pathlib import Path
from saat.merkmale import ARTEN, GRUPPEN, WIRKUNGEN
from . import __version__, agora, buch, empfehlung, fundus, gefuehl, katalogdienst, leitung, migration, quellen, rueckmeldung, sicherung, termine, theater
from .db import jetzt
from .profil import eintrag_setzen, profil_laden
from .quellen.basis import einfach

ZUSTAENDE = {None, "aktiv", "fertig", "pausiert", "abgebrochen", "uninteressant"}
STATUS = {None, "fertig", "laufend", "abgesetzt", "unbekannt", "angekuendigt"}


def ganz(v, von, bis, name):
    if v is None or v == "": return None
    if isinstance(v, bool) or not isinstance(v, int) or not von <= v <= bis: raise ValueError(f"„{name}“ muss zwischen {von} und {bis} liegen.")
    return v


def text(v, name, hoechstens=2000, pflicht=False):
    v = (v or "").strip() if isinstance(v, str) or v is None else None
    if v is None or len(v) > hoechstens: raise ValueError(f"„{name}“ ist zu lang oder kein Text.")
    if pflicht and not v: raise ValueError(f"„{name}“ fehlt.")
    return v or None


def https(v, name="Link"):
    v = text(v, name, 500)
    if v and not re.match(r"https?://[^\s]+$", v): raise ValueError("Der Link muss mit https:// beginnen.")
    return v


class Dienst:
    def __init__(self, daten: Path, profil: Path | None):
        self.daten, self.covers, self.sicherungen = daten, daten / "cover", daten / "sicherungen"
        self.db = migration.oeffnen(daten / "alexandria.db", self.sicherungen)
        self.geladen = profil_laden(self.db, profil)
        buch.katalog_einspielen(self.db)
        theater.kinos_laden(self.db, daten.parent / "privat", *([Path(profil).parent / "privat"] if profil else []))
        self.fund = fundus.Fundus(daten / "fundus.db")
        self.aufgabe = katalogdienst.Aufgabe(self.db, self.covers, self.fund)
        self._code, self._versuche, self.fern_port, self.app = None, 0, None, False
        self.leitung = leitung.Leitung(self.db, lambda: self.adressen())
        sicherung.taeglich(self.db, self.sicherungen)

    # ---------- Start ----------
    def start(self, fern=False):
        db = self.db
        z = lambda s: db.eine(s)["n"]
        return {"version": __version__, "fern": fern, "app": self.app, "arten": ARTEN, "wirkungen": WIRKUNGEN, "einstellungen": db.einstellungen(),
                "lage": empfehlung.lage_vorschlag(datetime.now(), db.hole("letzte_lage")), "name": (db.hole("profil") or {}).get("name"),
                "offene_zuordnungen": z("SELECT COUNT(*) n FROM zuordnung WHERE bestaetigt=0"),
                "zahl": z("SELECT COUNT(*) n FROM werk WHERE versteckt=0 AND geloescht=0"), "nachfrage": rueckmeldung.nachfragen(db), "klaeren": self.zu_klaeren(nur_zahl=True), "aufgabe": self.aufgabe.stand,
                "fundus": sum(self.fund.zahl().values()), "heute": termine.liste(db)["heute"]}

    # ---------- Empfehlen ----------
    def empfehlen(self, d):
        ohne = [i for i in d.get("ohne") or [] if isinstance(i, int)][:200]
        r = empfehlung.empfehlen(self.db, d.get("lage"), bool(d.get("eine")), ohne=ohne)
        self.db.setze("letzte_lage", r["lage"])
        alle = {w["id"]: w for w in self.werke()}
        for v in r["vorschlaege"]: v["werk"] = alle[v["werk_id"]]
        return r

    def rueckmelden(self, d):
        return rueckmeldung.geben(self.db, d.get("werk_id"), d.get("art"), empfehlung.lage_pruefen(d.get("lage")) if d.get("lage") else None)

    # ---------- Werke ----------
    def werke(self):
        aus = []
        for w in empfehlung.werke_laden(self.db):
            if w["versteckt"]: continue
            e = w["e"]
            aus.append({k: w[k] for k in ("id", "uid", "titel", "original", "art", "jahr", "minuten", "folgen", "staffeln", "status", "ende", "ton_de", "satz", "cover", "herkunft", "bild")}
                       | {k: e.get(k) for k in ("zustand", "kenntnis", "bewertung", "neigung", "staffel", "folge", "fortschritt")}
                       | {k: bool(e.get(k)) for k in ("merken", "favorit", "komfort", "mit_untertiteln")}
                       | {"angebote": [{k: a[k] for k in ("anbieter", "form", "url", "geprueft", "quelle")} for a in w["angebote"]], "geaendert": e.get("geaendert")})
        return aus

    def werk(self, wid: int):
        db = self.db
        w = next((w for w in empfehlung.werke_laden(db) if w["id"] == wid), None)
        if not w: raise LookupError("Titel nicht gefunden")
        g, einst, lage = empfehlung.geschmack(db), db.einstellungen(), empfehlung.lage_pruefen(db.hole("letzte_lage") or empfehlung.lage_vorschlag(datetime.now()))
        p, her = empfehlung.bewerten(w, lage, g, einst, datetime.now()), gefuehl.herkunft(db, wid)
        return {**{k: v for k, v in w.items() if k not in ("sperren", "gezeigt", "merkmale")},
                "merkmale": [{"schluessel": m, "name": g[m]["name"], "gruppe": g[m]["gruppe"], "gesamt": g[m]["gesamt"], "stufe": g[m]["stufe"], "staerke": gefuehl.stufe(n), "herkunft": her[m]} for m, n in w["merkmale"].items() if m in g],
                "belege": db.alle("SELECT feld,quelle,url,geprueft FROM beleg WHERE werk_id=?", wid),
                "verlauf": db.alle("SELECT ereignis,detail,am FROM verlauf WHERE werk_id=? ORDER BY am DESC, id DESC LIMIT 50", wid),
                "fremd": db.alle("SELECT quelle,url FROM fremd_id WHERE werk_id=?", wid),
                "punkte": p, "tor": empfehlung.tor(w, lage, einst, datetime.now()), "lage": lage, "huerden": empfehlung.huerden(w, {**lage, "energie": "wach", "modus": "dabei"}, einst)}

    def werk_neu(self, d):
        art = d.get("art")
        if art not in ARTEN: raise ValueError("Bitte eine Art wählen.")
        w = {"titel": text(d.get("titel"), "Titel", 300, True), "art": art, "jahr": ganz(d.get("jahr"), 1000, 2100, "Jahr")}
        if any(einfach(x["titel"]) == einfach(w["titel"]) and x["titel"].casefold() == w["titel"].casefold() for x in self.db.alle("SELECT titel FROM werk WHERE geloescht=0 AND art=? AND jahr IS ?", art, w["jahr"])): raise ValueError("Diesen Titel gibt es schon in der Bibliothek.")
        with buch.buendel(self.db):
            uid = buch.anlegen(self.db, w, "du"); buch.schreiben(self.db, "eintrag", uid, "merken", 1)
        return {"id": self._id(uid)}

    def _id(self, uid): return self.db.eine("SELECT id FROM werk WHERE uid=?", buch.ziel(self.db, uid))["id"]

    def _werk(self, wid, auch_geloescht=False):
        w = self.db.eine("SELECT * FROM werk WHERE id=?", wid)
        if not w or w["geloescht"] and not auch_geloescht: raise LookupError("Titel nicht gefunden")
        return w

    def werk_aendern(self, wid: int, d: dict):
        """Persönliche Angaben und Korrekturen. Eigene Angaben gelten als bestätigt und werden nie überschrieben."""
        db = self.db
        alt = {**self._werk(wid), **{k: None for k in ("zustand", "bewertung", "folge")}, **(db.eine("SELECT zustand,bewertung,folge FROM eintrag WHERE werk_id=?", wid) or {})}
        e, f = {}, {}
        for k, v in d.items():
            if k == "zustand":
                if v not in ZUSTAENDE: raise ValueError("Unbekannter Stand")
                e[k] = v; e["kenntnis"] = e["gewaehlt"] = None      # eigene Angabe ersetzt jede Vermutung
                if v in ("fertig", "uninteressant"): e["merken"] = 0
            elif k == "bewertung": e[k] = ganz(v, 1, 10, "Bewertung")
            elif k in ("merken", "favorit", "komfort", "mit_untertiteln"): e[k] = int(bool(v))
            elif k in ("staffel", "folge"): e[k] = ganz(v, 0, 9999, k.capitalize())
            elif k in ("fortschritt", "notiz"): e[k] = text(v, k.capitalize(), 300 if k == "fortschritt" else 5000)
            elif k == "ton_de":
                if v not in ("ja", "nein", "unbekannt"): raise ValueError("Unbekannte Angabe zur Tonspur")
                f[k] = v
            elif k == "titel": f[k] = text(v, "Titel", 300, True)
            elif k == "original": f[k] = text(v, "Originaltitel", 300)
            elif k == "jahr": f[k] = ganz(v, 1000, 2100, "Jahr")
            elif k == "art":
                if v not in ARTEN: raise ValueError("Unbekannte Art")
                f[k] = v
            elif k == "kenntnis":      # Antwort auf „kennst du das schon?“
                if v not in ("ganz", "teilweise", "nein"): raise ValueError("Unbekannte Antwort")
                e |= {"zustand": {"ganz": "fertig", "teilweise": "pausiert", "nein": None}[v], "kenntnis": None if v == "ganz" else v}
            elif k == "gewaehlt" and v is None: e[k] = None
            elif k == "minuten": f[k] = ganz(v, 1, 1000, "Minuten")
            elif k == "status":
                if v not in STATUS: raise ValueError("Unbekannter Status")
                f[k] = v
            elif k == "ende":
                if v not in (None, "rund", "offen", "unbekannt"): raise ValueError("Unbekannte Angabe zum Ende")
                f[k] = v
            elif k == "deutung":      # eigene Berichtigung einer Eigenschaft. 0 heißt „trifft nicht zu“, null nimmt die Berichtigung zurück
                if not isinstance(v, dict) or not all(x in gefuehl.NAME and (n is None or n in (0, 1, 2, 3) and not isinstance(n, bool)) for x, n in v.items()): raise ValueError("Unbekannte Eigenschaft")
            elif k not in ("angebot", "angebot_weg"): raise ValueError(f"Unbekanntes Feld „{k}“")
        with buch.buendel(db):
            if e:
                # Fortschritt eintragen heißt: läuft gerade
                if e.get("folge") and "zustand" not in e and alt["zustand"] in (None, "pausiert"): e["zustand"] = "aktiv"
                eintrag_setzen(db, wid, **e)
                for k in ("zustand", "bewertung", "folge"):
                    if k in e and e[k] != alt[k]: buch.ereignis(db, alt["uid"], k, None if e[k] is None else str(e[k]))
            for k, v in f.items():
                buch.schreiben(db, "werk", alt["uid"], k, v, beleg={"quelle": "du", "url": None, "geprueft": jetzt()[:10]})
            for k, v in (d.get("deutung") or {}).items(): buch.schreiben(db, "deutung", alt["uid"], k, v)
            if d.get("angebot"):
                a = d["angebot"]
                name = text(a.get("anbieter"), "Anbieter", 80, True).replace("|", " ")
                da = db.eine("SELECT url FROM angebot WHERE werk_id=? AND region='DE' AND anbieter=? AND form='abo'", wid, name) or {"url": None}
                buch.schreiben(db, "angebot", alt["uid"], f"DE|{name}|abo", {"url": https(a.get("url")) or da["url"], "quelle": "du", "geprueft": jetzt()[:10]})
            if d.get("angebot_weg"):
                for a in db.alle("SELECT region,anbieter,form FROM angebot WHERE werk_id=? AND anbieter=?", wid, d["angebot_weg"]): buch.schreiben(db, "angebot", alt["uid"], f"{a['region']}|{a['anbieter']}|{a['form']}", None)
        return self.werk(self._id(alt["uid"]))

    def werk_loeschen(self, wid):
        """Kommt in den Papierkorb. Nur so kann der Abgleich Löschen und Bearbeiten auseinanderhalten."""
        buch.loeschen(self.db, self._werk(wid)["uid"])
        return {"ok": True}

    def papierkorb(self): return self.db.alle("SELECT id,titel,art,jahr FROM werk WHERE geloescht=1 ORDER BY titel")

    def werk_zurueckholen(self, wid):
        buch.zurueckholen(self.db, self._werk(wid, True)["uid"])
        return {"id": wid}

    # ---------- Klären: Vermutungen, Dubletten, Widersprüche ----------
    def dubletten(self):
        """Nur Vorschläge. Gleicher Name und gleiche Art, aber nicht nachweislich dasselbe (Neuverfilmungen heißen auch so)."""
        nach, aus = {}, []
        for w in self.db.alle("SELECT id,uid,titel,original,art,jahr FROM werk WHERE geloescht=0 AND versteckt=0 ORDER BY id"):
            for n in {einfach(w["titel"]), einfach(w["original"])} - {""}: nach.setdefault((n, w["art"]), []).append(w)
        anders = {frozenset((r["uid"], r["feld"])) for r in self.db.alle("SELECT uid,feld FROM aenderung WHERE objekt='gleich' AND wert='\"verschieden\"'")}
        for l in nach.values():
            for i, a in enumerate(l):
                for b in l[i + 1:]:
                    if a["jahr"] and b["jahr"] and abs(a["jahr"] - b["jahr"]) > 1 or frozenset((a["uid"], b["uid"])) in anders or [a, b] in aus: continue
                    aus.append([a, b])
        return aus

    def zu_klaeren(self, nur_zahl=False):
        db = self.db
        kenntnis = db.alle("SELECT w.id,w.titel,w.art,w.jahr FROM eintrag e JOIN werk w ON w.id=e.werk_id WHERE e.kenntnis='genannt' AND e.zustand IS NULL AND w.geloescht=0 AND w.versteckt=0 ORDER BY w.titel")
        ton = db.alle("SELECT w.id,w.titel,w.art,w.jahr FROM werk w LEFT JOIN eintrag e ON e.werk_id=w.id WHERE w.ton_de='wahrscheinlich' AND w.geloescht=0 AND w.versteckt=0 ORDER BY COALESCE(e.merken,0) DESC, e.neigung IS NULL, w.titel")
        doppelt, streit, namen = self.dubletten(), buch.widersprueche(db), {w["uid"]: w for w in db.alle("SELECT uid,id,titel FROM werk")}
        if nur_zahl: return {"kenntnis": len(kenntnis), "ton": len(ton), "dubletten": len(doppelt), "widersprueche": len(streit)}
        return {"kenntnis": kenntnis, "ton": ton, "dubletten": doppelt, "widersprueche": [{**s, **{k: namen[s["uid"]][k] for k in ("id", "titel")}} for s in streit if s["uid"] in namen], "uhr": db.hole("uhr_warnung")}

    def klaeren(self, d):
        if d.get("was") == "dublette": buch.entscheiden(self.db, self._werk(d.get("a"))["uid"], self._werk(d.get("b"))["uid"], d.get("wert"))
        elif d.get("was") == "widerspruch": buch.schlichten(self.db, d.get("objekt"), d.get("uid"), d.get("feld"), d.get("wert"))
        else: raise ValueError("Unbekannte Anfrage")
        return self.zu_klaeren()

    def cover(self, wid, d):
        self._werk(wid)
        try: b = base64.b64decode(d.get("daten") or "", validate=True)
        except ValueError: raise ValueError("Das Bild konnte nicht gelesen werden.")
        endung = "jpg" if b.startswith(b"\xff\xd8\xff") else "png" if b.startswith(b"\x89PNG\r\n") else "webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else None
        if not endung or len(b) > 8_000_000: raise ValueError("Erlaubt sind JPG, PNG oder WebP bis 8 MB.")
        katalogdienst.cover_setzen(self.db, wid, b, endung, self.covers, "du")
        return self.werk(wid)

    # ---------- Zuordnung ----------
    def zuordnungen(self):
        alle = {w["id"]: w for w in self.db.alle("SELECT id,uid,titel,art,jahr,satz FROM werk WHERE geloescht=0")}
        return [{"id": z["id"], "name": z["name"], "vorschlag": alle.get(z["werk_id"]), "alternativen": [alle[i] for i in json.loads(z["alternativen"]) if i in alle]}
                for z in self.db.alle("SELECT * FROM zuordnung WHERE bestaetigt=0")]

    def zuordnen(self, zid, d):
        """Bestätigt, welches Werk gemeint war. Nicht gewählte Alternativen bleiben unsichtbar."""
        z = self.db.eine("SELECT * FROM zuordnung WHERE id=?", zid)
        wid = d.get("werk_id")
        if not z or wid not in [z["werk_id"], *json.loads(z["alternativen"])]: raise LookupError("Zuordnung nicht gefunden")
        uid = {i: self._werk(i, True)["uid"] for i in [z["werk_id"], *json.loads(z["alternativen"])]}
        with buch.buendel(self.db):
            if wid != z["werk_id"]:
                eintrag_setzen(self.db, z["werk_id"], merken=0)
                buch.schreiben(self.db, "werk", uid[wid], "versteckt", None)
                eintrag_setzen(self.db, wid, merken=1)
            rest = [i for i in [z["werk_id"], *json.loads(z["alternativen"])] if i != wid]
            buch.schreiben(self.db, "zuordnung", z["name"], "ziel", {"werk": uid[wid], "alternativen": [uid[i] for i in rest], "bestaetigt": True})
        return {"ok": True}

    # ---------- Geschmack ----------
    def geschmack(self):
        g, werke = empfehlung.geschmack(self.db), empfehlung.werke_laden(self.db)
        v = empfehlung.vertrautheit(werke)
        selten = sorted((m for m in g.values() if m["gruppe"] in ("Welt", "Genre", "Optik") and m["gesamt"] > 0), key=lambda m: v.get(m["schluessel"], 0))[:6]
        return {"gruppen": GRUPPEN, "merkmale": list(g.values()), "aussagen": self.db.alle("SELECT bereich,art,text FROM aussage ORDER BY id"),
                "profil": self.db.hole("profil"), "selten": [m["name"] for m in selten],
                "beispiele": self.db.alle("SELECT w.id,w.titel,e.neigung,e.neigung_grund FROM eintrag e JOIN werk w ON w.id=e.werk_id WHERE e.neigung IS NOT NULL AND w.geloescht=0 ORDER BY w.titel")}

    def merkmal_aendern(self, k, d):
        v = d.get("eigen")
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not -1 <= v <= 1): raise ValueError("Ungültiger Wert")
        if not self.db.eine("SELECT 1 x FROM merkmal WHERE schluessel=?", k): raise LookupError("Merkmal nicht gefunden")
        buch.schreiben(self.db, "merkmal", k, "eigen", v)
        return self.geschmack()

    # ---------- Einstellungen ----------
    def einstellungen(self):
        return {**self.db.einstellungen(), "quellen": [{k: getattr(q, k) for k in ("schluessel", "name", "url", "lizenz", "hinweis", "braucht_schluessel")} | {"arten": sorted(q.arten)} for q in quellen.ALLE.values()],
                "anbieter_bekannt": sorted({a["anbieter"] for a in self.db.alle("SELECT anbieter FROM angebot")} | {"Netflix", "Prime Video", "Disney+", "Crunchyroll", "WOW", "Apple TV", "Paramount+", "HBO Max", "ARD Mediathek", "ZDF", "Joyn", "RTL+", "MUBI"}),
                "ordner": str(self.daten)}

    def einstellen(self, d, fern=False):
        pruef = {"tonsprachen": lambda v: isinstance(v, list) and v and all(x in ("de", "en", "fr", "ar", "tr", "ja", "ko", "es") for x in v),
                 "anbieter": lambda v: isinstance(v, list) and all(isinstance(x, str) and len(x) < 80 for x in v),
                 "quellen_erlaubt": lambda v: isinstance(v, list) and set(v) <= set(quellen.ALLE),
                 "sicherungen_behalten": lambda v: isinstance(v, int) and not isinstance(v, bool) and 3 <= v <= 90,
                 "neues_zeigen": lambda v: isinstance(v, bool), "automatisch_nachsehen": lambda v: isinstance(v, bool),
                 "einfuehrung_gesehen": lambda v: isinstance(v, bool), "bewegung": lambda v: isinstance(v, bool), "kinos": lambda v: bool(theater.kinos_pruefen(v)) or v == []}
        with buch.buendel(self.db):
            for k, v in d.items():
                if k == "tmdb_schluessel" and not fern:
                    v = text(v, "Schlüssel", 400)
                    if v and not re.fullmatch(r"[A-Za-z0-9._\-]{20,400}", v): raise ValueError("Das sieht nicht nach einem TMDB-Schlüssel aus.")
                    self.db.setze(k, v)
                elif k in pruef and pruef[k](v): buch.einstellen(self.db, k, theater.kinos_pruefen(v) if k == "kinos" else v)
                else: raise ValueError(f"Die Einstellung „{k}“ ist ungültig.")
        return self.einstellungen()

    # ---------- Quellen ----------
    def quelle_suchen(self, d):
        art = d.get("art") if d.get("art") in ARTEN else "film"
        t, f = katalogdienst.suchen(self.db, text(d.get("titel"), "Titel", 200, True), art)
        return {"treffer": t, "fehler": f, "frei": bool(quellen.erlaubte(self.db, art))}

    def quelle_uebernehmen(self, d):
        q = quellen.quelle(self.db, d.get("quelle"))
        t = q.details(str(d.get("kennung")), d.get("art") if d.get("art") in ARTEN else "film")
        if not t: raise LookupError("Die Quelle kennt diesen Titel nicht mehr.")
        wid = d.get("werk_id")
        if wid is not None: self._werk(wid)
        else:      # schon da, vielleicht unter anderem Titel: nicht noch einmal anlegen
            da = self.db.eine("SELECT w.id,w.geloescht FROM fremd_id f JOIN werk w ON w.id=f.werk_id WHERE f.quelle=? AND f.kennung=? AND w.art=?", t["quelle"], str(t["kennung"]), t["art"])
            if da: wid = da["id"]; eintrag_setzen(self.db, wid, merken=1)
        neu = katalogdienst.uebernehmen(self.db, t, self.covers, wid, q)
        if wid is None: eintrag_setzen(self.db, neu, merken=1)
        return {"id": neu}

    def nachsehen_falls_faellig(self):
        """Nur wenn eingeschaltet, höchstens einmal pro Woche."""
        db = self.db
        if not db.hole("automatisch_nachsehen") or not quellen.erlaubte(db): return
        if self.aufgabe.stand["laeuft"]: return
        da = {q.schluessel for q in quellen.erlaubte(db)}
        if "wikidata" in da and fundus.faellig(self.fund): return self.aufgabe.starten("fundus_auffrischen")
        for was, k, tage in (("gespraech", "agora", 1), ("kommendes", "kommend", 3)):      # nur auffrischen, was du schon einmal geholt hast
            _, s = self.fund.gemerkt(k)
            if s and da & katalogdienst.BRAUCHT[was] and (datetime.now() - datetime.fromisoformat(s)).days >= tage: return self.aufgabe.starten(was)
        alt = db.hole("aktualisiert_am")
        if not alt or (datetime.now() - datetime.fromisoformat(alt)).days >= 7: self.aufgabe.starten("entdecken")

    # ---------- Ausbau ----------
    def fundus_suchen(self, d):
        m = [k for k in d.get("merkmale") or [] if k in gefuehl.NAME]
        t = text(d.get("text"), "Suche", 200) or ""
        if not t and not m and d.get("art") not in ARTEN: return {"treffer": [], "gesamt": 0}
        return fundus.suchen(self.fund, self.db, t, d.get("art") if d.get("art") in ARTEN else None, m, ganz(d.get("von"), 1000, 2100, "Von"), ganz(d.get("bis"), 1000, 2100, "Bis"))

    def fundus_stand(self):
        _, s = self.fund.gemerkt("aktualisiert"); z = self.fund.zahl(); a = {x[0] for x in fundus.abschnitte(datetime.now().date())}; fertig = {r["schluessel"] for r in self.fund.alle("SELECT schluessel FROM abschnitt")}
        lauf, am = self.fund.gemerkt("lauf:fundus_holen")
        return {"lauf": lauf and {**lauf, "am": am}, "zahl": z, "gesamt": sum(z.values()), "stand": s, "abschnitte": len(a), "fertig": len(a & fertig), "frei": "wikidata" in (self.db.hole("quellen_erlaubt") or [])}

    def fundus_aufnehmen(self, qid):
        wid = fundus.aufnehmen(self.fund, self.db, str(qid)); w = self.db.eine("SELECT geloescht,uid FROM werk WHERE id=?", wid)
        if w["geloescht"]: buch.zurueckholen(self.db, w["uid"])
        eintrag_setzen(self.db, wid, merken=1)
        return {"id": wid}

    def gefuehl(self, d): return gefuehl.finden(self.db, d, self.fund)
    def gefuehl_auswahl(self, wid): return gefuehl.auswahl(self.db, wid)
    def agora(self): return {**agora.zeigen(self.db, self.fund), "frei": sorted({q.schluessel for q in quellen.erlaubte(self.db)} & katalogdienst.BRAUCHT["gespraech"])}
    def theater(self):
        da = {q.schluessel for q in quellen.erlaubte(self.db)}
        return {**theater.zeigen(self.db, self.fund), "frei": "kinoprogramm" in da, "starts_frei": "tmdb" in da}

    def anstehend(self):
        k, s = self.fund.gemerkt("kommend"); heute, nr = jetzt()[:10], {buch.ziel(self.db, w["uid"]): w["id"] for w in self.db.alle("SELECT uid,id FROM werk WHERE geloescht=0")}
        folgen = [{**x, "werk_id": nr.get(buch.ziel(self.db, x["werk"])) if x["werk"] else None} for x in k or [] if x["art"] == "folge" and x["datum"][:10] >= heute]
        return {"termine": termine.liste(self.db), "folgen": folgen, "stand": s, "fortsetzungen": fundus.fortsetzungen(self.fund, self.db)[:40], "fundus": sum(self.fund.zahl().values()), "frei": bool({q.schluessel for q in quellen.erlaubte(self.db)} & katalogdienst.BRAUCHT["kommendes"])}

    def schliessen(self): self.aufgabe.anhalten(); self.fund.schliessen(); self.db.schliessen()

    # ---------- Handy ----------
    @staticmethod
    def adressen():
        a = set()
        try: a |= {i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
        except OSError: pass
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: s.connect(("192.0.2.1", 9)); a.add(s.getsockname()[0])      # sendet nichts, fragt nur die Route ab
        except OSError: pass
        finally: s.close()
        rang = lambda ip: (not ip.startswith("192.168."), not ip.startswith("10."), ip)
        return sorted((x for x in a if not x.startswith(("127.", "169.254."))), key=rang)

    def handy(self):
        return {"an": bool(self.fern_port), "adressen": [f"http://{a}:{self.fern_port}" for a in self.adressen()] if self.fern_port else [],
                "geraete": self.db.alle("SELECT id,name,seit,zuletzt FROM geraet ORDER BY id")}

    def koppel_code(self, adresse=None):
        if not self.fern_port: raise ValueError("Der Handy-Zugriff ist ausgeschaltet.")
        ad = self.handy()["adressen"]
        if not ad: raise ValueError("Dieser PC ist gerade in keinem Netzwerk.")
        from ._fremd import segno
        self._code, self._versuche = (secrets.token_urlsafe(9), time.monotonic() + 600), 0
        link = f"{adresse if adresse in ad else ad[0]}/#/koppeln/{self._code[0]}"
        b = io.BytesIO(); segno.make(link, error="m").save(b, kind="svg", scale=6, dark="#0d1013", light="#f1ece3", border=3, xmldecl=False)
        return {"link": link, "qr": "data:image/svg+xml;base64," + base64.b64encode(b.getvalue()).decode()}

    def koppeln(self, code, name) -> str:
        self._versuche += 1
        if self._versuche > 10: self._code = None
        if not self._code or self._code[1] < time.monotonic() or not secrets.compare_digest(str(code).encode(), self._code[0].encode()): raise PermissionError("Der Code ist abgelaufen. Am PC einen neuen anzeigen lassen.")
        self._code, s = None, secrets.token_urlsafe(32)
        self.db.tu("INSERT INTO geraet(name,schluessel_hash,seit) VALUES(?,?,?)", (name or "Handy")[:60], hashlib.sha256(s.encode()).hexdigest(), jetzt())
        return s

    def geraet_gueltig(self, s) -> bool:
        if not s: return False
        h = hashlib.sha256(s.encode()).hexdigest()
        g = self.db.eine("SELECT id,zuletzt FROM geraet WHERE schluessel_hash=?", h)
        if g and (g["zuletzt"] or "")[:10] != jetzt()[:10]: self.db.tu("UPDATE geraet SET zuletzt=? WHERE id=?", jetzt(), g["id"])
        return bool(g)

    def geraet_weg(self, gid): self.db.tu("DELETE FROM geraet WHERE id=?", gid); return self.handy()
