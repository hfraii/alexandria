from datetime import date, timedelta
from .basis import Quelle, jahr_aus, ohne_html

STATUS = {"Running": "laufend", "Ended": "fertig", "In Development": "angekuendigt", "To Be Determined": "unbekannt"}
SPRACHEN = {"English": "en", "German": "de", "Japanese": "ja", "Korean": "ko", "French": "fr", "Spanish": "es", "Turkish": "tr", "Arabic": "ar"}


class TVmaze(Quelle):
    schluessel, name, url = "tvmaze", "TVmaze", "https://www.tvmaze.com"
    lizenz = "CC BY-SA, Namensnennung"
    hinweis = "Serien: Status, Folgenlänge, Cover. Kein Schlüssel nötig. „Beendet“ unterscheidet dort nicht zwischen Abschluss und Absetzung."
    arten, pause, bild_hosts = {"serie", "anime"}, .6, ("static.tvmaze.com",)
    api = "https://api.tvmaze.com"

    def _treffer(self, s, folgen=None):
        ep = (s.get("_embedded") or {}).get("episodes")
        return {"quelle": self.schluessel, "kennung": str(s["id"]), "url": s.get("url"), "titel": s["name"], "original": None,
                "art": "anime" if "Anime" in (s.get("genres") or []) else "serie", "jahr": jahr_aus(s.get("premiered")),
                "minuten": s.get("averageRuntime") or s.get("runtime"), "folgen": len(ep) if ep else None,
                "staffeln": max((e["season"] for e in ep), default=None) if ep else None, "status": STATUS.get(s.get("status")),
                "genres": s.get("genres") or [], "beschreibung": ohne_html(s.get("summary")), "sprache": SPRACHEN.get(s.get("language")),
                "cover_url": (s.get("image") or {}).get("original")}

    def suche(self, titel, art, jahr=None):
        return [self._treffer(x["show"]) for x in self.json(f"{self.api}/search/shows", {"q": titel}) or []]

    def details(self, kennung, art):
        s = self.json(f"{self.api}/shows/{int(kennung)}", {"embed": "episodes"})
        return self._treffer(s) if s else None

    def neues(self, tage=10):
        """Serienstarts der letzten Tage bei Streamingdiensten. Die Anfrage enthält nur das Datum."""
        aus = {}
        for i in range(tage):
            tag = (date.today() - timedelta(days=i)).isoformat()
            for f in self.json(f"{self.api}/schedule/web", {"date": tag}) or []:
                s = (f.get("_embedded") or {}).get("show")
                if s and f.get("season") == 1 and f.get("number") == 1 and s.get("type") in ("Scripted", "Animation") and s.get("language") in SPRACHEN:
                    aus[s["id"]] = self._treffer(s)
        return list(aus.values())

    def naechste(self, kennungen):
        """Nächste angekündigte Folge. Gesendet wird nur die Kennung der Serie."""
        aus = []
        for k in kennungen:
            s = self.json(f"{self.api}/shows/{int(k)}", {"embed": "nextepisode"}); n = ((s or {}).get("_embedded") or {}).get("nextepisode")
            if n and n.get("airdate"): aus.append({"quelle": self.schluessel, "kennung": str(k), "art": "folge", "titel": s["name"], "datum": n["airdate"], "text": f"Staffel {n.get('season')}, Folge {n.get('number')}" if n.get("number") else f"Staffel {n.get('season')}", "url": s.get("url")})
        return aus
