from .basis import Quelle, jahr_aus

WORTE = {"film": ("film",), "spiel": ("spiel", "game"), "serie": ("serie", "series"), "buch": ("roman", "novel", "buch", "book")}


class Wikidata(Quelle):
    schluessel, name, url = "wikidata", "Wikidata", "https://www.wikidata.org"
    lizenz = "CC0, gemeinfrei"
    hinweis = "Filme und Spiele: Jahr und Laufzeit. Kein Schlüssel nötig, aber keine Cover."
    arten, pause = {"film", "spiel"}, 1.0
    api = "https://www.wikidata.org/w/api.php"

    def suche(self, titel, art, jahr=None):
        d = self.json(self.api, {"action": "wbsearchentities", "search": titel, "language": "de", "uselang": "de", "type": "item", "limit": 10, "format": "json"}) or {}
        ids = [x["id"] for x in d.get("search", []) if any(w in (x.get("description") or "").casefold() for w in WORTE.get(art, ()))]
        return self._holen(ids[:6], art) if ids else []

    def details(self, kennung, art):
        return next(iter(self._holen([kennung], art)), None)

    def _holen(self, ids, art):
        d = self.json(self.api, {"action": "wbgetentities", "ids": "|".join(ids), "props": "labels|aliases|descriptions|claims", "languages": "de|en", "format": "json"}) or {}
        aus = []
        for i in ids:
            e = (d.get("entities") or {}).get(i)
            if not e or "missing" in e: continue
            def werte(p): return [c["mainsnak"]["datavalue"]["value"] for c in e.get("claims", {}).get(p, []) if c.get("rank") != "deprecated" and "datavalue" in c["mainsnak"]]
            la = {k: v["value"] for k, v in e.get("labels", {}).items()}
            jahre = [j for j in (jahr_aus(v["time"]) for v in werte("P577")) if j]
            minuten = [round(float(v["amount"])) for v in werte("P2047") if str(v.get("unit", "")).endswith("/Q7727")]
            aus.append({"quelle": self.schluessel, "kennung": i, "url": f"{self.url}/wiki/{i}", "titel": la.get("de") or la.get("en") or i, "original": la.get("en"),
                        "weitere_titel": [a["value"] for x in e.get("aliases", {}).values() for a in x], "art": art, "jahr": min(jahre, default=None),
                        "minuten": minuten[0] if art == "film" and len(minuten) == 1 else None, "folgen": None, "staffeln": None, "status": None,
                        "genres": [], "beschreibung": None, "sprache": None, "zusatz": e.get("descriptions", {}).get("de", {}).get("value"), "cover_url": None})
        return aus
