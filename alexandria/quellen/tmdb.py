from datetime import date, timedelta
from .basis import Quelle, QuelleFehler, jahr_aus

STATUS = {"Returning Series": "laufend", "Ended": "fertig", "Canceled": "abgesetzt", "In Production": "angekuendigt", "Planned": "angekuendigt", "Released": None}
FORMEN = {"flatrate": "abo", "free": "kostenlos", "ads": "mit Werbung", "rent": "leihen", "buy": "kaufen"}


class TMDB(Quelle):
    schluessel, name, url = "tmdb", "TMDB", "https://www.themoviedb.org"
    lizenz = "Kostenlos für nicht kommerzielle Nutzung, Namensnennung. Streamingdaten von JustWatch"
    hinweis = "Die einzige der Quellen mit Streamingverfügbarkeit in Deutschland. Braucht einen kostenlosen Schlüssel. Tonspuren liefert auch TMDB nicht."
    arten, pause, bild_hosts, braucht_schluessel = {"film", "serie", "anime"}, .15, ("image.tmdb.org",), True
    api, region = "https://api.themoviedb.org/3", "DE"

    def _frage(self, pfad, **p):
        if not self.zugang: raise QuelleFehler("Für TMDB fehlt der Zugangsschlüssel (Einstellungen).")
        kopf = None
        if len(self.zugang) > 60: kopf = {"Authorization": f"Bearer {self.zugang}"}
        else: p["api_key"] = self.zugang
        return self.json(self.api + pfad, {"language": "de-DE", **p}, kopf=kopf)

    def _treffer(self, d, art):
        film = "title" in d
        w = ((d.get("watch/providers") or {}).get("results") or {}).get(self.region)
        rt = d.get("runtime") or next(iter(d.get("episode_run_time") or []), None) or (d.get("last_episode_to_air") or {}).get("runtime")
        t = {"quelle": self.schluessel, "kennung": ("movie/" if film else "tv/") + str(d["id"]), "url": f"{self.url}/{'movie' if film else 'tv'}/{d['id']}",
             "titel": d.get("title") or d.get("name"), "original": d.get("original_title") or d.get("original_name"), "art": "film" if film else art if art == "anime" else "serie",
             "jahr": jahr_aus(d.get("release_date") or d.get("first_air_date")), "minuten": rt or None, "folgen": d.get("number_of_episodes"),
             "staffeln": d.get("number_of_seasons"), "status": None if film else STATUS.get(d.get("status")), "genres": [g["name"] for g in d.get("genres", [])],
             "beschreibung": d.get("overview") or None, "sprache": d.get("original_language"),
             "cover_url": f"https://image.tmdb.org/t/p/w500{d['poster_path']}" if d.get("poster_path") else None}
        if "watch/providers" in d:
            t["angebote"] = [{"anbieter": a["provider_name"], "form": name, "url": (w or {}).get("link")} for f, name in FORMEN.items() for a in (w or {}).get(f, [])]
        return t

    def suche(self, titel, art, jahr=None):
        aus = []
        for weg in (["movie"] if art == "film" else ["tv", "movie"] if art == "anime" else ["tv"]):
            aus += [self._treffer(x, art) for x in (self._frage(f"/search/{weg}", query=titel, include_adult="false") or {}).get("results", [])[:6]]
        return aus

    def details(self, kennung, art):
        weg, nr = kennung.split("/")
        if weg not in ("movie", "tv"): raise QuelleFehler("Ungültige Kennung.")
        d = self._frage(f"/{weg}/{int(nr)}", append_to_response="watch/providers")
        return self._treffer(d, art) if d else None

    def neues(self):
        """Beliebtes der letzten vier Monate in Deutschland. Die Anfrage enthält nur Zeitraum und Region."""
        h = date.today(); ab = (h - timedelta(days=120)).isoformat()
        aus = [self._treffer(x, "film") for x in (self._frage("/discover/movie", region=self.region, watch_region=self.region, with_watch_monetization_types="flatrate", sort_by="popularity.desc",
                **{"primary_release_date.gte": ab, "primary_release_date.lte": h.isoformat()}) or {}).get("results", [])]
        aus += [self._treffer(x, "serie") for x in (self._frage("/discover/tv", watch_region=self.region, with_watch_monetization_types="flatrate", sort_by="popularity.desc",
                **{"first_air_date.gte": ab, "first_air_date.lte": h.isoformat()}) or {}).get("results", [])]
        return [self.details(t["kennung"], t["art"]) or t for t in aus[:24]]
