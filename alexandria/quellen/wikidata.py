import json, re, time
from itertools import zip_longest
from .basis import Quelle, QuelleFehler, jahr_aus

WORTE = {"film": ("film",), "spiel": ("spiel", "game"), "serie": ("serie", "series"), "buch": ("roman", "novel", "buch", "book")}


class Wikidata(Quelle):
    schluessel, name, url = "wikidata", "Wikidata", "https://www.wikidata.org"
    lizenz = "CC0, gemeinfrei"
    hinweis = "Der große Katalog: über 10.000 Filme, Serien, Anime, Manga, Bücher und Spiele mit Jahr, Genre und Reihenfolge. Kein Schlüssel nötig, aber keine Cover. Der Abruf verrät nichts über dich, denn er holt für alle dasselbe."
    arten, pause = {"film", "spiel"}, 1.0      # Einzelsuche. Der Fundus holt alle Arten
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

    # ---------- Massenabruf für den Fundus ----------
    # Wikidata zieht 2026/27 auf eine neue Abfragemaschine um. Die alte Adresse läuft laut Zeitplan bis Juni 2027, deshalb beide.
    # Nur Standard-SPARQL 1.1, damit dieselbe Anfrage auf beiden läuft.
    sparql = ("https://query-next.wikidata.org/sparql", "https://query.wikidata.org/sparql")
    VORSPANN = ("PREFIX wd: <http://www.wikidata.org/entity/> PREFIX wdt: <http://www.wikidata.org/prop/direct/> PREFIX p: <http://www.wikidata.org/prop/> PREFIX psv: <http://www.wikidata.org/prop/statement/value/> "
                "PREFIX wikibase: <http://wikiba.se/ontology#> PREFIX schema: <http://schema.org/> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> ")
    WERTE = {"P136": "genre", "P921": "thema", "P7937": "form", "P577": "datum", "P580": "datum", "P582": "ende", "P364": "sprache", "P407": "sprache", "P179": "reihe", "P155": "folgt", "P1113": "folgen", "P2437": "staffeln"}
    KENNUNG = {"P345": "imdb", "P4947": "tmdb_film", "P4983": "tmdb_serie", "P8600": "tvmaze", "P8729": "anilist", "P8731": "anilist", "P648": "openlibrary"}

    def frage(self, q) -> list[dict]:
        """Eine Abfrage, notfalls bei der zweiten Adresse. Höchstens 60 Sekunden Rechenzeit je Minute sind erlaubt, darum wird nach langsamen Antworten gewartet."""
        fehler = None
        for adresse in sorted(self.sparql, key=lambda a: a != getattr(self, "_gut", self.sparql[0])):
            beginn = time.monotonic()
            try:
                d = json.loads(self.holen(adresse, {"query": self.VORSPANN + re.sub(r"\s+", " ", q), "format": "json"}, kopf={"Accept": "application/sparql-results+json"}, frist=75, hoechstens=40 * 1024 * 1024))
                zeilen = d["results"]["bindings"]
            except QuelleFehler as f: fehler = f if f.zu_schwer or not fehler else fehler; continue
            except (ValueError, TypeError, KeyError): fehler = fehler or QuelleFehler("Wikidata liefert unlesbare Daten."); continue
            finally: self.atem(min(20, (time.monotonic() - beginn) * .5))
            self._gut = adresse
            return [{k: v["value"] for k, v in z.items()} for z in zeilen]
        raise fehler

    def atem(self, s): time.sleep(s)

    def klassen(self, erwartet: dict) -> set:
        """Selbstprüfung: Welche Klassen heißen noch so, wie Alexandria es erwartet?"""
        z = self.frage("SELECT ?w ?l WHERE { VALUES ?w { %s } ?w rdfs:label ?l . FILTER(LANG(?l) IN ('en','mul')) }" % self._liste(erwartet))
        return {q for r in z if (q := _q(r["w"])) in erwartet and re.search(erwartet[q], r["l"], re.I)}

    @staticmethod
    def _liste(ids):
        if not all(re.fullmatch(r"Q\d{1,12}", i) for i in ids): raise QuelleFehler("Ungültige Kennung.")
        return " ".join("wd:" + i for i in ids)

    def kennungen(self, klassen, von: int, bis: int, sprachen: int, hoechstens: int) -> list[str]:
        """Werke, deren ERSTE Veröffentlichung in den Zeitraum fällt, die mit den meisten Wikipedia-Sprachen zuerst. Zu große Abfragen werden geteilt."""
        q = """SELECT ?w (MAX(?s) AS ?n) (MIN(?d) AS ?erst) WHERE { VALUES ?k { %s } ?w wdt:P31 ?k ; wikibase:sitelinks ?s . FILTER(?s >= %d) ?w wdt:P577|wdt:P580 ?d .
               FILTER(?d >= "%04d-01-01T00:00:00Z"^^xsd:dateTime && ?d < "%04d-01-01T00:00:00Z"^^xsd:dateTime) } GROUP BY ?w ORDER BY DESC(?n) ?w LIMIT %d""" % (self._liste(klassen), sprachen, von, bis, hoechstens)
        try: return [_q(z["w"]) for z in self.frage(q) if "w" in z]
        except QuelleFehler as f:
            if bis - von < 2 or not f.zu_schwer: raise
            m = (von + bis) // 2; a, b = self.kennungen(klassen, von, m, sprachen, -(-hoechstens // 2)), self.kennungen(klassen, m, bis, sprachen, -(-hoechstens // 2))
            return list(dict.fromkeys(x for p in zip_longest(a, b) for x in p if x))

    def angaben(self, ids) -> dict:
        l, aus = self._liste(ids), {i: {"fremd": []} for i in ids}
        for z in self.frage("SELECT ?w ?p ?v WHERE { VALUES ?w { %s } VALUES ?p { %s } ?w ?p ?v }" % (l, " ".join(f"wdt:{p}" for p in (*self.WERTE, *self.KENNUNG)))):
            w, p, v = aus.get(_q(z["w"])), z["p"].rsplit("/", 1)[1], z["v"]
            if w is None: continue
            if p in self.KENNUNG:
                k = self.KENNUNG[p]; v = v if k not in ("tmdb_film", "tmdb_serie") else {"tmdb_film": "movie/", "tmdb_serie": "tv/"}[k] + v
                if re.fullmatch(r"[\w/]{1,40}", v): w["fremd"].append(("tmdb" if k.startswith("tmdb") else k, v))
            elif p in self.WERTE:
                v = _q(v) if "/entity/" in v else v
                if v and v not in w.setdefault(self.WERTE[p], []): w[self.WERTE[p]].append(v)
        for z in self.frage("""SELECT ?w ?f ?t WHERE { VALUES ?w { %s } { ?w rdfs:label ?t . BIND(LANG(?t) AS ?f) FILTER(LANG(?t) IN ('de','en','mul')) } UNION { ?w wdt:P1476 ?t . BIND('original' AS ?f) }
               UNION { ?a schema:about ?w ; schema:isPartOf <https://de.wikipedia.org/> ; schema:name ?t . BIND('dewiki' AS ?f) } UNION { ?a schema:about ?w ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t . BIND('enwiki' AS ?f) }
               UNION { ?w p:P2047/psv:P2047 ?m . ?m wikibase:quantityAmount ?t ; wikibase:quantityUnit wd:Q7727 . BIND('minuten' AS ?f) } }""" % l):
            w, k = aus.get(_q(z["w"])), z["f"]
            if w is None: continue
            if k in ("original", "minuten"): w.setdefault(k, []).append(z["t"])
            elif k in ("de", "en", "mul", "dewiki", "enwiki"): w[k] = z["t"]
        return aus

    def begriffe(self, ids) -> dict:
        """Namen von Genres, Themen und Sprachen."""
        aus = {}
        for i in range(0, len(ids), 300):
            for z in self.frage("SELECT ?w ?f ?t WHERE { VALUES ?w { %s } { ?w rdfs:label ?t . BIND(LANG(?t) AS ?f) FILTER(LANG(?t) IN ('de','en','mul')) } UNION { ?w wdt:P218 ?t . BIND('code' AS ?f) } }" % self._liste([x for x in ids[i:i + 300] if re.fullmatch(r"Q\d+", x)])):
                b = aus.setdefault(_q(z["w"]), {}); b[z["f"] if z["f"] != "mul" else "_"] = z["t"]
        for b in aus.values(): b.setdefault("en", b.get("_"))
        return aus


def _q(uri): return uri.rsplit("/", 1)[-1]
