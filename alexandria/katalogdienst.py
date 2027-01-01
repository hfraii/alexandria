"""Übernimmt Daten aus Online-Quellen in die Bibliothek und hält fest, woher jede Angabe stammt."""
from __future__ import annotations
import json, threading
from datetime import datetime, timedelta
from pathlib import Path
from . import agora, buch, fundus, quellen, termine, theater
from .db import Datenbank, jetzt
from .quellen.basis import QuelleFehler, aus_genres, einfach, sicher_gleich

RANG = {"redaktion": 0, "recherche": 1, "du": 3}   # Online-Quellen: 2. Eigene Angaben gewinnen immer.
FELDER = ("minuten", "folgen", "staffeln", "status", "sprache", "original", "beschreibung")


def suchen(db, titel, art) -> tuple[list, list]:
    treffer, fehler = [], []
    for q in quellen.erlaubte(db, art):
        try: treffer += q.suche(titel, art)
        except QuelleFehler as f: fehler.append(str(f))
    return treffer, fehler


def uebernehmen(db: Datenbank, t: dict, covers: Path, werk_id: int | None = None, q=None) -> int:
    """Ergänzt ein Werk oder legt es neu an. Fehlendes bleibt leer und wird nie geraten."""
    with buch.buendel(db):
        if werk_id is None:
            m, wi = aus_genres(t["genres"])
            uid = buch.anlegen(db, {**t, "merkmale": m, "wirkungen": wi, "merkmal_herkunft": "genre"}, t.get("herkunft", "online"), lokal=t.get("herkunft") == "entdeckt")
            buch.abschliessen(db); werk_id = db.eine("SELECT id FROM werk WHERE uid=?", uid)["id"]
        w = db.eine("SELECT * FROM werk WHERE id=?", werk_id)
        rang = {b["feld"]: RANG.get(b["quelle"], 2) for b in db.alle("SELECT feld,quelle FROM beleg WHERE werk_id=?", werk_id)}
        for f in FELDER + ("jahr",):
            neu = t.get(f)
            if neu in (None, "", "unbekannt"): continue
            if f in ("jahr", "sprache", "original") and w[f]: continue
            if f == "status" and w["status"] == "abgesetzt" and neu == "fertig": continue      # "Ended" widerlegt keine Absetzung
            if w[f] not in (None, "unbekannt") and rang.get(f, 0) > 2: continue
            buch.schreiben(db, "werk", w["uid"], f, neu, buch.ONLINE, {"quelle": t["quelle"], "url": t["url"], "geprueft": jetzt()[:10]})
        if t["genres"]: buch.schreiben(db, "werk", w["uid"], "genres", t["genres"], buch.ONLINE)
        buch.schreiben(db, "fremd", w["uid"], f"{t['quelle']}:{t['kennung']}", {"url": t["url"]}, buch.ONLINE)
        if "angebote" in t:
            alt = {f"{a['region']}|{a['anbieter']}|{a['form']}": a for a in db.alle("SELECT * FROM angebot WHERE werk_id=?", werk_id)}
            neu = {f"DE|{a['anbieter'].replace('|', ' ')}|{a['form']}": a for a in t["angebote"]}
            for f, a in alt.items():
                if a["quelle"] != "du" and f not in neu: buch.schreiben(db, "angebot", w["uid"], f, None, buch.ONLINE)
            for f, a in neu.items():
                v = alt.get(f)      # unverändert und frisch geprüft: nicht jede Woche neu ins Buch schreiben
                if v and (v["quelle"] == "du" or v["url"] == a["url"] and v["quelle"] == t["quelle"] and (v["geprueft"] or "") > (datetime.now() - timedelta(days=28)).isoformat()[:10]): continue
                buch.schreiben(db, "angebot", w["uid"], f, {"url": a["url"], "quelle": t["quelle"], "geprueft": jetzt()[:10]}, buch.ONLINE)
    werk_id = db.eine("SELECT id FROM werk WHERE uid=?", buch.ziel(db, w["uid"]))["id"]      # kann in einer Dublette aufgegangen sein
    w = db.eine("SELECT * FROM werk WHERE id=?", werk_id)
    if t.get("cover_url") and q and not w["cover"]:
        try: cover_setzen(db, werk_id, *q.bild(t["cover_url"]), covers, q.schluessel)
        except QuelleFehler: pass      # Ohne Cover bleibt die gezeichnete Stele
    return werk_id


def cover_setzen(db, werk_id, daten: bytes, endung: str, covers: Path, woher: str):
    covers.mkdir(parents=True, exist_ok=True)
    name = f"{werk_id}-{int(datetime.now().timestamp() * 1000)}.{endung}"
    (covers / name).write_bytes(daten)
    alt = db.eine("SELECT cover FROM werk WHERE id=?", werk_id)["cover"]
    db.tu("UPDATE werk SET cover=?, cover_quelle=? WHERE id=?", name, woher, werk_id)
    if alt: (covers / alt).unlink(missing_ok=True)


# Aufgabe -> Quellen, von denen mindestens eine freigegeben sein muss. Leer: irgendeine
BRAUCHT = {"ergaenzen": set(), "entdecken": set(), "fundus_holen": {"wikidata"}, "fundus_auffrischen": {"wikidata"}, "gespraech": {"wikipedia", "anilist", "tmdb"}, "kommendes": {"tvmaze", "anilist", "tmdb"}, "programm": {"kinoprogramm"}}


class Aufgabe:
    """Genau eine Hintergrundaufgabe zur Zeit, mit Fortschritt für die Oberfläche."""
    def __init__(self, db, covers, fund=None): self.fund = fund; self.db, self.covers, self.stand, self._s, self._halt = db, covers, {"laeuft": False}, threading.Lock(), threading.Event()

    def starten(self, was: str) -> dict:
        if was not in BRAUCHT: raise ValueError("Unbekannte Aufgabe")
        with self._s:
            if self.stand["laeuft"]: return self.stand
            da = {q.schluessel for q in quellen.erlaubte(self.db)}
            if not da & (BRAUCHT[was] or da): raise QuelleFehler("Dafür ist noch keine Quelle freigegeben. Das geht in den Optionen." if not da else "Dafür fehlt die Freigabe für " + " oder ".join(quellen.ALLE[k].name for k in quellen.ALLE if k in BRAUCHT[was]) + ". Das geht in den Optionen.")
            self._halt.clear()
            self.stand = {"laeuft": True, "was": was, "fertig": 0, "gesamt": 0, "ergebnis": None, "fehler": []}
        threading.Thread(target=self._lauf, args=(was,), daemon=True).start()
        return self.stand

    def anhalten(self): self._halt.set()

    def _lauf(self, was):
        try: self.stand["ergebnis"] = getattr(self, was)()
        except Exception as f: self.stand["fehler"].append(str(f))
        finally:
            if self.fund:
                try: self.fund.merke("lauf:" + was, {"fehler": self.stand["fehler"][:5], "fertig": self.stand["fertig"], "gesamt": self.stand["gesamt"]})      # bleibt lesbar, auch wenn die Meldung längst weg ist
                except Exception as f: print("Protokoll:", f)
            self.stand["laeuft"] = False

    def ergaenzen(self) -> dict:
        """Sucht Cover und Angaben. Eindeutige Treffer werden übernommen, der Rest bleibt unangetastet.
        Streamingdaten, die älter als eine Woche sind, werden erneuert."""
        db, n, unklar, kaputt = self.db, 0, 0, {}
        alt = (datetime.now() - timedelta(days=7)).isoformat()[:10]
        arbeit, nachgesehen = [], db.hole("nachgesehen") or {}
        for w in db.alle("SELECT * FROM werk WHERE versteckt=0 AND geloescht=0 ORDER BY (SELECT merken FROM eintrag WHERE werk_id=werk.id) DESC, id"):
            ids = {f["quelle"]: f["kennung"] for f in db.alle("SELECT * FROM fremd_id WHERE werk_id=?", w["id"])}
            stand = nachgesehen.get(w["uid"])
            for q in quellen.erlaubte(db, w["art"]):
                if q.schluessel not in ids: arbeit.append((w, q, None))
                elif q.schluessel == "tmdb" and (stand or "") < alt or not w["cover"] and q.bild_hosts and f"{q.schluessel}:{w['uid']}" not in nachgesehen: arbeit.append((w, q, ids[q.schluessel]))
        self.stand["gesamt"] = len(arbeit)
        for w, q, kennung in arbeit:
            if self._halt.is_set(): break
            if not db.eine("SELECT 1 x FROM werk WHERE id=?", w["id"]): continue      # inzwischen in einer Dublette aufgegangen
            self.stand["fertig"] += 1
            if kaputt.get(q.schluessel, 0) >= 3: continue
            mit_kennung = False
            try:
                if not kennung:
                    t = next((t for name in dict.fromkeys(filter(None, (w["titel"], w["original"]))) for t in q.suche(name, w["art"], w["jahr"]) if sicher_gleich(w, t)), None)
                    if not t: unklar += 1; continue
                    kennung = t["kennung"]
                else: t, mit_kennung = None, True
                t = (q.details(kennung, w["art"]) if mit_kennung or q.schluessel in ("tmdb", "tvmaze") else t) or t
                if t:
                    uebernehmen(db, t, self.covers, w["id"], q); n += 1
                    if q.schluessel == "tmdb": nachgesehen[w["uid"]] = jetzt()[:10]; db.setze("nachgesehen", nachgesehen)
                if mit_kennung and q.schluessel != "tmdb": nachgesehen[f"{q.schluessel}:{w['uid']}"] = jetzt()[:10]; db.setze("nachgesehen", nachgesehen)
                kaputt[q.schluessel] = 0
            except QuelleFehler as f:
                kaputt[q.schluessel] = kaputt.get(q.schluessel, 0) + 1
                if str(f) not in self.stand["fehler"]: self.stand["fehler"].append(str(f))
        db.setze("aktualisiert_am", jetzt())
        return {"ergaenzt": n, "ohne_eindeutigen_treffer": unklar}

    def entdecken(self) -> dict:
        """Holt allgemeine Neuheitenlisten und gleicht sie erst hier, auf diesem Rechner, mit dem Geschmack ab."""
        db, neu = self.db, 0
        grenze = (datetime.now() - timedelta(days=90)).isoformat()
        for w in db.alle("SELECT uid,cover FROM werk WHERE herkunft='entdeckt' AND angelegt<?", grenze):
            if buch.ist_entdeckung(db, w["uid"]):
                buch.entdeckung_verwerfen(db, w["uid"])
                if w["cover"]: (self.covers / w["cover"]).unlink(missing_ok=True)
        bekannt = {(einfach(x), w["art"]) for w in db.alle("SELECT titel,original,art FROM werk") for x in (w["titel"], w["original"]) if x}
        ids = {(f["quelle"], f["kennung"]) for f in db.alle("SELECT quelle,kennung FROM fremd_id")}
        qs = quellen.erlaubte(db); self.stand["gesamt"] = len(qs)
        for q in qs:
            try: liste = q.neues()
            except QuelleFehler as f: self.stand["fehler"].append(str(f)); liste = []
            for t in liste:
                if self._halt.is_set() or not t["titel"]: continue
                if (q.schluessel, t["kennung"]) in ids or (einfach(t["titel"]), t["art"]) in bekannt or (einfach(t.get("original")), t["art"]) in bekannt: continue
                if not aus_genres(t["genres"])[0]: continue
                uebernehmen(db, {**t, "herkunft": "entdeckt"}, self.covers, None, q)
                bekannt.add((einfach(t["titel"]), t["art"])); neu += 1
            self.stand["fertig"] += 1
        db.setze("aktualisiert_am", jetzt())
        return {"neu": neu}

    # ---------- Ausbau: Fundus, Agora, Kommendes, Theatre ----------
    def fundus_holen(self, nur_neues=False) -> dict:
        r = fundus.sammeln(self.fund, quellen.quelle(self.db, "wikidata"), self.stand, self._halt.is_set, nur_neues=nur_neues)
        return {**r, "fundstuecke": self.fundstuecke() if r["werke"] else 0}

    def fundus_auffrischen(self) -> dict: return self.fundus_holen(nur_neues=True)

    def fundstuecke(self) -> int:
        """Höchstens 24 zugleich, damit die Bibliothek deine bleibt. Alte, nie angefasste machen Platz."""
        for w in self.db.alle("SELECT w.uid,w.cover FROM werk w JOIN fremd_id f ON f.werk_id=w.id WHERE w.herkunft='entdeckt' AND f.quelle='wikidata'"):
            if buch.ist_entdeckung(self.db, w["uid"]):
                buch.entdeckung_verwerfen(self.db, w["uid"])
                if w["cover"]: (self.covers / w["cover"]).unlink(missing_ok=True)
        return fundus.fundstuecke(self.fund, self.db)

    def gespraech(self) -> dict: return agora.holen(self.db, self.fund, quellen.erlaubte(self.db), self.stand, self._halt.is_set)
    def kommendes(self) -> dict: return termine.kommendes_holen(self.db, self.fund, quellen.erlaubte(self.db), self.stand, self._halt.is_set)
    def programm(self) -> dict: return theater.holen(self.db, self.fund, quellen.quelle(self.db, "kinoprogramm"), self.stand, self._halt.is_set)
