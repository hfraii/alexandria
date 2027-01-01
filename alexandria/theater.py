"""Theatre: was in deinen Kinos läuft und was demnächst startet.

Spielpläne kommen nur aus offiziellen RSS-Feeds, die du selbst einträgst. Welche Kinos das sind, steht in deiner Datenbank,
nie im Programm. Fehlt eine Angabe zur Sprachfassung, heißt es „nicht angegeben“ und nicht „deutsch“.
"""
from __future__ import annotations
import json, re
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from . import buch, empfehlung as E, fundus as F
from .agora import passung
from .db import jetzt
from .quellen.basis import QuelleFehler, einfach, ohne_html

MONATE = {m: i for i, ms in enumerate((("jan",), ("feb",), ("mär", "mar", "mrz"), ("apr",), ("mai", "may"), ("jun",), ("jul",), ("aug",), ("sep",), ("okt", "oct"), ("nov",), ("dez", "dec")), 1) for m in ms}
TAG = re.compile(r"\b(\d{1,2})\.\s*(?:(\d{1,2})\.|(" + "|".join(MONATE) + r")[a-zäöü]*\.?)\s*((?:20)?\d\d(?!\d|\s*[:.]\s*\d\d|\s*uhr))?", re.I)
UHR = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)(?:\s*uhr)?\b", re.I)
FASSUNG = ((r"\bomd?u\b|untertitel", "Original mit deutschen Untertiteln"), (r"\bome(ng)?u\b", "Original mit englischen Untertiteln"), (r"\bov\b|originalfassung|originalversion", "Original ohne Untertitel"), (r"\bdf\b|deutsche fassung|synchron", "Deutsche Fassung"))
ABSTAND = timedelta(hours=2)
FELDER = ("name", "ort", "link", "feed")


class _Tabelle(HTMLParser):
    """Zieht Zeilen mit Zellen und Links aus dem HTML eines Feeds. Skripte und Formatierung werden ignoriert."""
    def __init__(self): super().__init__(); self.zeilen, self.z, self.still = [], None, 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"): self.still += 1
        if tag == "tr" or tag in ("p", "li", "br", "div") and self.z is None: self._ende(); self.z = {"text": [], "links": [], "tabelle": tag == "tr"}
        if tag == "a" and self.z is not None: self.z["links"] += [v for k, v in attrs if k == "href" and v and re.match(r"https?://\S+$", v)]
    def handle_endtag(self, tag):
        if tag in ("script", "style"): self.still = max(0, self.still - 1)
        if tag == "tr" or tag in ("p", "li", "div") and self.z and not self.z["tabelle"]: self._ende()
    def handle_data(self, t):
        if self.still or not t.strip(): return
        if self.z is None: self.z = {"text": [], "links": [], "tabelle": False}
        self.z["text"].append(t.strip())
    def _ende(self):
        if self.z and self.z["text"]: self.zeilen.append(self.z)
        self.z = None
    def close(self): super().close(); self._ende()


def jahr_erschliessen(tag: int, monat: int, heute: date) -> date | None:
    """Der Feed nennt kein Jahr. Gemeint ist der Termin, der am nächsten an heute liegt, höchstens zwei Monate zurück."""
    moeglich = []
    for j in (heute.year - 1, heute.year, heute.year + 1):
        try: moeglich.append(date(j, monat, tag))
        except ValueError: pass
    return min((d for d in moeglich if d >= heute - timedelta(days=60)), default=None)


def fassung(text: str) -> str | None: return next((n for m, n in FASSUNG if re.search(m, text, re.I)), None)


def lesen(roh: bytes, heute: date | None = None) -> list[dict]:
    """Macht aus einem RSS-Feed Filme mit Vorstellungen. Was nicht eindeutig Tag und Uhrzeit hat, wird weggelassen."""
    heute = heute or date.today()
    if re.search(rb"<!(DOCTYPE|ENTITY)", roh[:20000], re.I): raise QuelleFehler("Der Spielplan hat ein unerwartetes Format.")      # schützt vor präparierten XML-Dateien
    try: wurzel = ET.fromstring(roh)
    except ET.ParseError as f: raise QuelleFehler("Der Spielplan ist nicht lesbar.") from f
    filme = []
    for item in wurzel.iter():
        if item.tag.rsplit("}", 1)[-1] != "item": continue
        feld = {k.tag.rsplit("}", 1)[-1]: (k.text or "").strip() for k in item}
        t = _Tabelle(); t.feed(feld.get("encoded") or feld.get("description") or ""); t.close(); zeiten, letzter = [], None
        titel = ohne_html(feld.get("title")) or ""
        for z in t.zeilen:
            text = " ".join(z["text"]); m = TAG.search(text)
            if m:
                monat = int(m[2]) if m[2] else MONATE[m[3].lower()[:3]]
                if m[4]:
                    try: letzter = date(int(m[4]) + (2000 if len(m[4]) == 2 else 0), monat, int(m[1]))
                    except ValueError: letzter = None
                else: letzter = jahr_erschliessen(int(m[1]), monat, heute)
            elif not z["tabelle"]: letzter = None
            rest = text[m.end():] if m else text
            if not letzter: continue
            for u in UHR.finditer(rest): zeiten.append({"wann": f"{letzter.isoformat()}T{int(u[1]):02d}:{u[2]}", "fassung": fassung(text) or fassung(titel), "ticket": z["links"][0] if z["links"] else None})
        if titel: filme.append({"titel": titel[:300], "link": feld.get("link") if re.match(r"https?://\S+$", feld.get("link") or "") else None, "zeiten": sorted({z["wann"]: z for z in zeiten}.values(), key=lambda z: z["wann"])})
    return filme


def kinos_pruefen(l) -> list[dict]:
    from .abgleich import EINSTELLUNG
    if not isinstance(l, list): raise ValueError("Die Kinoliste ist ungültig.")
    aus = [{f: (str(k.get(f) or "").strip() or None) for f in FELDER} for k in l if isinstance(k, dict)]
    if len(aus) != len(l) or not EINSTELLUNG["kinos"](aus) or any(k["feed"] and not k["feed"].startswith("https://") for k in aus): raise ValueError("Jedes Kino braucht einen Namen. Links beginnen mit https://.")
    if len({einfach(k["name"]) for k in aus}) < len(aus): raise ValueError("Dieses Kino steht schon in der Liste.")
    return aus


def kinos_laden(db, *orte: Path):
    """Übernimmt beim ersten Start eine private Kinoliste, falls eine neben dem Programm liegt. Eine eigene Liste wird nie überschrieben."""
    if db.eine("SELECT 1 x FROM einstellung WHERE schluessel='kinos'"): return
    for o in orte:
        if (p := Path(o) / "kinos.json").is_file():
            try: buch.einstellen(db, "kinos", kinos_pruefen(json.loads(p.read_text(encoding="utf-8-sig")))); return
            except ValueError: return


def holen(db, f, q, stand, halt, jetzt_: datetime | None = None) -> dict:
    """Ruft fällige Feeds ab. Scheitert einer, bleibt sein alter Stand mit Datum stehen."""
    jetzt_, alt = jetzt_ or datetime.now(), (f.gemerkt("programm")[0] or {}); aus, kinos = {}, [k for k in db.hole("kinos") or [] if k["feed"]]
    stand["gesamt"] = len(kinos)
    for k in kinos:
        vor = alt.get(k["feed"])
        if halt() or vor and jetzt_ - datetime.fromisoformat(vor["stand"]) < ABSTAND: aus[k["feed"]] = vor
        else:
            try: aus[k["feed"]] = {"stand": jetzt_.isoformat(timespec="seconds"), "filme": lesen(q.feed(k["feed"]), jetzt_.date())}
            except QuelleFehler as e:
                stand["fehler"].append(f"{k['name']}: {e}")
                if vor: aus[k["feed"]] = vor
        stand["fertig"] += 1
    f.merke("programm", {k: v for k, v in aus.items() if v})
    return {"kinos": len(kinos), "filme": sum(len(v["filme"]) for v in aus.values() if v)}


def zeigen(db, f, jetzt_: datetime | None = None) -> dict:
    jetzt_ = jetzt_ or datetime.now(); ab, g, werke = jetzt_.isoformat(timespec="minutes"), E.geschmack(db), E.werke_laden(db)
    nach = {}
    for w in werke:
        if w["art"] in ("film", "anime") and not w["versteckt"]:
            for n in {einfach(w["titel"]), einfach(w["original"])} - {""}: nach.setdefault(n, []).append(w)
    def kenne(titel, genres=()):
        """Nur bei eindeutigem Namen. Ein Film mit gleichem Namen kann ein anderer sein, darum heißt es „vermutlich“."""
        kurz = re.sub(r"\s*[(\[].*?[)\]]\s*$|\s+(OmU|OmeU|OV|DF)$", "", titel, flags=re.I); l = nach.get(einfach(kurz)) or []
        w = l[0] if len(l) == 1 else None
        m = w["merkmale"] if w else {k: F.STAERKEN[n] for k, n in F.eigenschaften(genres).items()}
        return {"id": w["id"] if w else None, "satz": w["satz"] if w else None, "merken": bool(w and w["e"].get("merken")), "zustand": w["e"].get("zustand") if w else None, "passung": passung(m, g)}
    programm, _ = f.gemerkt("programm"); kinos = []
    for k in db.hole("kinos") or []:
        p = (programm or {}).get(k["feed"]) if k["feed"] else None
        filme = [{**x, "zeiten": [z for z in x["zeiten"] if z["wann"] >= ab], **kenne(x["titel"])} for x in (p or {}).get("filme", [])]
        kinos.append({**k, "stand": p["stand"] if p else None, "filme": sorted((x for x in filme if x["zeiten"]), key=lambda x: x["zeiten"][0]["wann"]), "ohne_zeit": [x["titel"] for x in filme if not x["zeiten"]]})
    kommend, stand = f.gemerkt("kommend"); heute = jetzt_.date().isoformat()
    starts = [{**x, **kenne(x["titel"], x.get("genres") or ())} for x in kommend or [] if x["art"] == "start" and x["datum"] >= heute]
    return {"kinos": kinos, "starts": starts, "starts_stand": stand}
