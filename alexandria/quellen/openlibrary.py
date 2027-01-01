from .basis import Quelle, jahr_aus


class OpenLibrary(Quelle):
    schluessel, name, url = "openlibrary", "Open Library", "https://openlibrary.org"
    lizenz = "Offene Daten des Internet Archive"
    hinweis = "Bücher: Erscheinungsjahr und Cover. Kein Schlüssel nötig."
    arten, pause, bild_hosts = {"buch"}, 1.1, ("covers.openlibrary.org",)
    felder = "key,title,author_name,first_publish_year,cover_i"

    def _treffer(self, d):
        k = d["key"].rsplit("/", 1)[-1]
        return {"quelle": self.schluessel, "kennung": k, "url": f"{self.url}/works/{k}", "titel": d["title"], "original": None, "art": "buch",
                "jahr": jahr_aus(d.get("first_publish_year")), "minuten": None, "folgen": None, "staffeln": None, "status": None, "genres": [],
                "beschreibung": None, "sprache": None, "zusatz": ", ".join((d.get("author_name") or [])[:2]) or None,
                "cover_url": f"https://covers.openlibrary.org/b/id/{d['cover_i']}-L.jpg?default=false" if d.get("cover_i") else None}

    def suche(self, titel, art, jahr=None):
        d = self.json(f"{self.url}/search.json", {"title": titel, "limit": 8, "fields": self.felder}) or {}
        return [self._treffer(x) for x in d.get("docs", [])]

    def details(self, kennung, art):
        d = self.json(f"{self.url}/search.json", {"q": f"key:/works/{kennung}", "limit": 1, "fields": self.felder}) or {}
        return self._treffer(d["docs"][0]) if d.get("docs") else None

    def bild(self, url):
        # Open Library leitet Cover auf archive.org um; urllib folgt, geprüft wird die Startadresse
        return super().bild(url)
