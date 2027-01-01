"""Gemeinsames für alle Online-Quellen: Netzzugriff, Tempolimit, Titelvergleich."""
from __future__ import annotations
import json, platform, re, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request
from .. import __version__

MAX_BYTES = 8 * 1024 * 1024

# Wikimedia verlangt in der Kennung eine Kontaktadresse und sperrt Programme ohne. Hier steht die öffentliche Projektseite, nichts über die Nutzerin
WIKIMEDIA = "https://github.com/hfraii/alexandria"


class QuelleFehler(Exception):
    """Verständliche Meldung für die Oberfläche. `zu_schwer` heißt: kleiner fragen könnte helfen."""
    def __init__(self, text, zu_schwer=False, warten=None): super().__init__(text); self.zu_schwer, self.warten = zu_schwer, warten      # warten: Sekunden, um die die Quelle bittet


class Quelle:
    schluessel = name = url = lizenz = hinweis = ""
    arten: set[str] = set()
    pause = 1.0                       # Sekunden zwischen zwei Anfragen
    bild_hosts: tuple[str, ...] = ()  # Cover nur von hier
    braucht_schluessel = False
    kontakt = "private, lokale Medienbibliothek"      # steht in der Kennung jeder Anfrage

    def __init__(self, zugang: str | None = None):
        self.zugang, self._letzte, self._schloss = zugang, 0.0, threading.Lock()

    def warten(self):
        with self._schloss:
            d = self._letzte + self.pause - time.monotonic()
            if d > 0: time.sleep(d)
            self._letzte = time.monotonic()

    def holen(self, url, parameter=None, koerper=None, kopf=None, frist=15, hoechstens=MAX_BYTES) -> bytes:
        self.warten()
        if parameter: url += ("&" if "?" in url else "?") + urllib.parse.urlencode(parameter)
        h = {"User-Agent": f"Alexandria/{__version__} ({self.kontakt}) Python-urllib/{platform.python_version()}", "Accept": "*/*", **(kopf or {})}
        d = None
        if koerper is not None: d, h["Content-Type"] = json.dumps(koerper).encode(), "application/json"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=d, headers=h), timeout=frist) as a:
                b = a.read(hoechstens + 1)
        except urllib.error.HTTPError as f:
            if f.code == 404: return b"null"
            if f.code == 429: raise QuelleFehler(f"{self.name} bittet um eine Pause. In ein paar Minuten noch einmal versuchen.", warten=int(f.headers.get("Retry-After") or 0) if (f.headers.get("Retry-After") or "").isdigit() else 30) from f
            if f.code == 401: raise QuelleFehler(f"{self.name} lehnt den Zugangsschlüssel ab.") from f
            if f.code == 403: raise QuelleFehler(f"{self.name} lehnt die Anfrage ab (403).") from f
            raise QuelleFehler(f"{self.name} antwortet mit Fehler {f.code}.", f.code >= 500) from f
        except OSError as f:
            if isinstance(f, TimeoutError) or isinstance(getattr(f, "reason", None), TimeoutError): raise QuelleFehler(f"{self.name} braucht zu lange für die Antwort.", True) from f
            raise QuelleFehler(f"{self.name} ist nicht erreichbar. Besteht eine Internetverbindung?") from f
        if len(b) > hoechstens: raise QuelleFehler(f"Die Antwort von {self.name} ist zu groß.")
        return b

    def json(self, *a, **k):
        try: return json.loads(self.holen(*a, **k))
        except ValueError as f: raise QuelleFehler(f"{self.name} liefert unlesbare Daten.") from f

    def suche(self, titel: str, art: str, jahr: int | None = None) -> list[dict]: raise NotImplementedError
    def details(self, kennung: str, art: str) -> dict | None: raise NotImplementedError
    def neues(self) -> list[dict]: return []

    def bild(self, url: str) -> tuple[bytes, str]:
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname not in self.bild_hosts: raise QuelleFehler("Unerwartete Bildadresse.")
        b = self.holen(url)
        for kopf, endung in ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n", "png"), (b"RIFF", "webp")):
            if b.startswith(kopf): return b, endung
        raise QuelleFehler("Das Bild hat ein unbekanntes Format.")


def einfach(t: str | None) -> str:
    t = unicodedata.normalize("NFKD", (t or "").casefold()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", t.replace("&", "and"))


def ohne_html(t: str | None) -> str | None:
    t = re.sub(r"<br\s*/?>", "\n", t or "")
    t = re.sub(r"<[^>]+>", "", t)
    import html
    return html.unescape(t).strip() or None


def jahr_aus(t) -> int | None:
    m = re.match(r"[+]?(\d{4})", str(t or ""))
    return int(m[1]) if m and int(m[1]) > 1000 else None


def sicher_gleich(werk: dict, t: dict) -> bool:
    """Automatisch übernommen wird nur, was in Titel UND Jahr passt. Sonst entscheidet die Nutzerin."""
    namen = {einfach(werk["titel"]), einfach(werk.get("original"))} - {""}
    andere = {einfach(x) for x in [t["titel"], t.get("original"), *t.get("weitere_titel", [])]} - {""}
    return bool(namen & andere) and bool(werk.get("jahr")) and bool(t.get("jahr")) and abs(werk["jahr"] - t["jahr"]) <= (1 if werk["art"] != "film" else 1)


# Genre-Namen der Quellen auf Merkmale. Nur offensichtliche Entsprechungen.
GENRES = {"science-fiction": "sf", "science fiction": "sf", "sci-fi": "sf", "mecha": "technik", "fantasy": "fantasy", "action": "action",
          "action & adventure": "action", "adventure": "entdeckung", "abenteuer": "entdeckung", "horror": "horror", "medical": "medizin",
          "crime": "ermittlung", "krimi": "ermittlung", "mystery": "ermittlung", "espionage": "politik", "war": "konflikt_nah", "war & politics": "politik",
          "comedy": "leicht", "komödie": "leicht", "romance": "romanze_dominant", "liebesfilm": "romanze_dominant", "sports": "wettkampf"}
GENRE_WIRKUNG = {"comedy": "lachen", "komödie": "lachen", "thriller": "spannung", "horror": "spannung", "crime": "spannung", "krimi": "spannung", "mystery": "spannung", "action": "spannung",
                 "science fiction": "staunen", "science-fiction": "staunen", "sci-fi": "staunen", "fantasy": "abtauchen", "adventure": "abtauchen", "drama": "bewegt", "slice of life": "geborgen"}


def aus_genres(genres) -> tuple[list, list]:
    k = [g.casefold() for g in genres]
    return list(dict.fromkeys(GENRES[g] for g in k if g in GENRES)), list(dict.fromkeys(GENRE_WIRKUNG[g] for g in k if g in GENRE_WIRKUNG))
