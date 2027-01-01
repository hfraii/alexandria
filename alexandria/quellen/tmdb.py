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

    def starts(self, tage=120):
        """Kommende Kinostarts in Deutschland (Startart 2 und 3: Kino). Die Anfrage enthält nur Zeitraum und Region."""
        h, aus = date.today(), []
        for seite in (1, 2, 3):
            d = self._frage("/discover/movie", region=self.region, with_release_type="2|3", sort_by="popularity.desc", page=seite, **{"release_date.gte": h.isoformat(), "release_date.lte": (h + timedelta(days=tage)).isoformat()}) or {}
            for x in d.get("results", []):
                if x.get("release_date"): aus.append({"quelle": self.schluessel, "kennung": f"movie/{x['id']}", "art": "start", "titel": x["title"], "datum": x["release_date"], "text": "Kinostart in Deutschland", "url": f"{self.url}/movie/{x['id']}", "genres": [GENRE[g] for g in x.get("genre_ids", []) if g in GENRE]})
            if seite >= d.get("total_pages", 1): break
        return aus

    def gespraech(self):
        """Wochentrend von TMDB mit Durchschnittsnote und Zahl der Stimmen."""
        aus = []
        for weg, art in (("movie", "film"), ("tv", "serie")):
            for platz, x in enumerate((self._frage(f"/trending/{weg}/week") or {}).get("results", []), 1):
                aus.append({**self._treffer(x, art), "genres": [GENRE[g] for g in x.get("genre_ids", []) if g in GENRE], "platz": platz, "schnitt": round(x["vote_average"] * 10) if x.get("vote_count") else None, "stimmen": x.get("vote_count")})
        return aus


# Feste Nummern von TMDB, englische Namen wie in den Regeln
GENRE = {28: "action film", 12: "adventure film", 16: "animation", 35: "comedy film", 80: "crime film", 99: "documentary", 18: "drama film", 10751: "family film", 14: "fantasy film", 36: "historical film", 27: "horror film", 10402: "music", 9648: "mystery film",
         10749: "romance film", 878: "science fiction film", 53: "thriller", 10752: "war film", 37: "western", 10759: "action & adventure", 10765: "science fiction & fantasy", 10768: "war & politics"}
