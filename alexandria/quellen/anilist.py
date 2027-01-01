from datetime import date
from .basis import Quelle, QuelleFehler, ohne_html

STATUS = {"FINISHED": "fertig", "RELEASING": "laufend", "NOT_YET_RELEASED": "angekuendigt", "CANCELLED": "abgesetzt", "HIATUS": "laufend"}
FELDER = """id siteUrl format title{romaji english native} synonyms startDate{year} episodes duration status(version:2) genres
description(asHtml:false) coverImage{extraLarge large} countryOfOrigin isAdult"""


class AniList(Quelle):
    schluessel, name, url = "anilist", "AniList", "https://anilist.co"
    lizenz = "Kostenlos für nicht kommerzielle Nutzung, kein Massenabruf"
    hinweis = "Anime und Manga: Folgen, Länge, Status, Cover. Kein Schlüssel nötig, derzeit höchstens 30 Anfragen pro Minute."
    arten, pause, bild_hosts = {"anime", "manga"}, 2.1, ("s4.anilist.co",)

    def _frage(self, q, **v):
        a = self.json("https://graphql.anilist.co", koerper={"query": q, "variables": v}) or {}
        if a.get("errors"): raise QuelleFehler(f"AniList meldet: {a['errors'][0].get('message', 'Fehler')}")
        return a.get("data") or {}

    def _treffer(self, m, art):
        t = m["title"]
        return {"quelle": self.schluessel, "kennung": str(m["id"]), "url": m.get("siteUrl"), "titel": t.get("english") or t.get("romaji"),
                "original": t.get("romaji"), "weitere_titel": [x for x in [t.get("native"), *(m.get("synonyms") or [])] if x], "art": art,
                "jahr": (m.get("startDate") or {}).get("year"), "minuten": m.get("duration"), "folgen": m.get("episodes"), "staffeln": None,
                "status": STATUS.get(m.get("status")), "genres": m.get("genres") or [], "beschreibung": ohne_html(m.get("description")),
                "sprache": "ja" if art == "anime" and m.get("countryOfOrigin") == "JP" else None,
                "cover_url": (m.get("coverImage") or {}).get("extraLarge") or (m.get("coverImage") or {}).get("large")}

    def suche(self, titel, art, jahr=None):
        d = self._frage("query($s:String,$t:MediaType){Page(perPage:8){media(search:$s,type:$t,isAdult:false){%s}}}" % FELDER,
                        s=titel, t="MANGA" if art == "manga" else "ANIME")
        return [self._treffer(m, art) for m in d["Page"]["media"] if m.get("format") != "NOVEL"]

    def details(self, kennung, art):
        d = self._frage("query($i:Int){Media(id:$i){%s}}" % FELDER, i=int(kennung))
        return self._treffer(d["Media"], art) if d.get("Media") else None

    def neues(self):
        """Die 30 beliebtesten Anime der laufenden Saison. Die Anfrage enthält nur Saison und Jahr."""
        h = date.today()
        d = self._frage("query($s:MediaSeason,$j:Int){Page(perPage:30){media(season:$s,seasonYear:$j,type:ANIME,isAdult:false,sort:POPULARITY_DESC,format_in:[TV,ONA]){%s}}}" % FELDER,
                        s=("WINTER", "SPRING", "SUMMER", "FALL")[(h.month - 1) // 3], j=h.year)
        return [self._treffer(m, "anime") for m in d["Page"]["media"]]
