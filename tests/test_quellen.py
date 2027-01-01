"""Quellen mit nachgebauten Antworten. Kein Test geht ins Netz."""
import json, time, unittest
from unittest import mock
from tests.hilfe import *
from alexandria import katalogdienst as K, quellen as Q
from alexandria.quellen.basis import Quelle, QuelleFehler, sicher_gleich

TVM = {"id": 7, "url": "https://www.tvmaze.com/shows/7/x", "name": "Andor", "language": "English", "genres": ["Science-Fiction", "Drama"], "status": "Ended", "averageRuntime": 47, "premiered": "2022-09-21",
       "image": {"original": "https://static.tvmaze.com/a.jpg"}, "summary": "<p>Text &amp; mehr</p>", "_embedded": {"episodes": [{"season": 1}, {"season": 2}]}, "type": "Scripted"}
TMD = {"id": 5, "title": "Nimona", "original_title": "Nimona", "release_date": "2023-06-23", "runtime": 99, "genres": [{"name": "Animation"}], "original_language": "en", "poster_path": "/p.jpg", "overview": "",
       "watch/providers": {"results": {"DE": {"link": "https://www.themoviedb.org/movie/5/watch?locale=DE", "flatrate": [{"provider_name": "Netflix"}]}}}}
ANI = {"id": 9, "siteUrl": "https://anilist.co/anime/9", "title": {"romaji": "Dorohedoro", "english": None, "native": "ドロヘドロ"}, "synonyms": [], "startDate": {"year": 2020}, "episodes": 12, "duration": 24, "status": "FINISHED", "genres": ["Action", "Horror"], "description": "a<br>b", "coverImage": {"extraLarge": None, "large": None}, "countryOfOrigin": "JP"}


def netz(self, url, parameter=None, koerper=None, kopf=None):
    netz.gesendet.append((url, parameter, koerper))
    if "search/shows" in url: return json.dumps([{"show": TVM}]).encode()
    if "tvmaze.com/shows" in url: return json.dumps(TVM).encode()
    if "schedule/web" in url: return json.dumps([{"season": 1, "number": 1, "_embedded": {"show": {**TVM, "id": 99, "name": "Ganz Neu", "premiered": "2026-12-20"}}}]).encode()
    if "anilist" in url: return json.dumps({"data": {"Page": {"media": [ANI]}, "Media": ANI}}).encode()
    if "/search/movie" in url: return json.dumps({"results": [TMD]}).encode()
    if "/movie/5" in url: return json.dumps(TMD).encode()
    if "tmdb.org" in url or "tvmaze.com/a.jpg" in url: return b"\xff\xd8\xffbild"
    return b"{}"


class Quellen(Fall):
    def setUp(self): super().setUp(); netz.gesendet = []; self.p = mock.patch.object(Quelle, "holen", netz); self.p.start(); Q._offen.clear()
    def tearDown(self): self.p.stop(); super().tearDown()

    def lauf(self, was):
        self.d.aufgabe.starten(was)
        while self.d.aufgabe.stand["laeuft"]: time.sleep(.01)
        self.assertEqual(self.d.aufgabe.stand["fehler"], [])

    def test_ohne_zustimmung_geht_nichts_hinaus(self):
        self.assertEqual(self.d.quelle_suchen({"titel": "Andor", "art": "serie"})["treffer"], [])
        for was in ("ergaenzen", "entdecken"):
            with self.assertRaises(QuelleFehler): self.d.aufgabe.starten(was)
        self.d.empfehlen({"lage": {}}); self.assertEqual(netz.gesendet, [])

    def test_ergaenzen_mit_herkunft_und_cover(self):
        self.d.einstellen({"quellen_erlaubt": ["tvmaze", "anilist", "tmdb"], "tmdb_schluessel": "a" * 32}); self.lauf("ergaenzen")
        w = self.d.werk(self.id("Andor")); self.assertEqual((w["minuten"], w["beschreibung"]), (47, "Text & mehr")); self.assertTrue((self.d.covers / w["cover"]).is_file())
        self.assertEqual(next(b for b in w["belege"] if b["feld"] == "minuten")["quelle"], "tvmaze")
        n = self.d.werk(self.id("Nimona")); self.assertEqual([(a["anbieter"], a["quelle"]) for a in n["angebote"]], [("Netflix", "tmdb")]); self.assertEqual(n["ton_de"], "wahrscheinlich")
        self.assertIsNone(self.lade("The Expanse")["cover"])            # falscher Treffer wird nicht übernommen
        gesendet = json.dumps(netz.gesendet, ensure_ascii=False).lower()
        for geheim in ("testperson", "bewertung", "romantasy", "watchlist", "erfunden"): self.assertNotIn(geheim, gesendet)

    def test_entdecken_sendet_keinen_geschmack(self):
        self.d.einstellen({"quellen_erlaubt": ["tvmaze"]}); self.lauf("entdecken")
        w = self.lade("Ganz Neu"); self.assertEqual((w["herkunft"], w["anspruch"], w["ton_de"]), ("entdeckt", None, None)); self.assertEqual(self.tor("Ganz Neu", energie="leer", zeit=60), "ton_unbekannt")
        self.assertTrue(all(set(p) == {"date"} for _, p, _ in netz.gesendet if p)); self.lauf("entdecken"); self.assertEqual(self.d.aufgabe.stand["ergebnis"], {"neu": 0})

    def test_bild_nur_vom_eigenen_host(self):
        q = Q.TVmaze()
        for u in ("https://boese.example/a.jpg", "http://static.tvmaze.com/a.jpg", "file:///etc/passwd"):
            with self.assertRaises(QuelleFehler): q.bild(u)

    def test_abgleich_ist_streng(self):
        w = {"titel": "Cowboy Bebop", "original": None, "art": "anime", "jahr": 1998}
        self.assertTrue(sicher_gleich(w, {"titel": "COWBOY BEBOP", "jahr": 1998})); self.assertFalse(sicher_gleich(w, {"titel": "Cowboy Bebop", "jahr": 2021})); self.assertFalse(sicher_gleich(w, {"titel": "Cowboy Bebop", "jahr": None}))


if __name__ == "__main__": unittest.main()
