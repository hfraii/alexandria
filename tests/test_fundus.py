"""Der große Katalog: sammeln, abbrechen, filtern, suchen, aufnehmen. Ohne Netz."""
import json, time, unittest
from datetime import date
from unittest import mock
from tests.hilfe import *
from tests.welt import Welt, gross, werk
from alexandria import buch as B, fundus as F, quellen as Q
from alexandria.quellen.basis import QuelleFehler
from alexandria.quellen.wikidata import Wikidata

HEUTE = date(2027, 1, 1)
KLEIN = {"Q1": werk("film", "Sternenfall", 2014, "Q1001", "Q1008", en="Starfall", minuten=["120"], sprache=["Q1860"], dewiki="Sternenfall (Film)", enwiki="Starfall (film)", fremd=[("tmdb", "movie/77"), ("imdb", "tt1")]),
         "Q2": werk("film", "Sternenfall 2", 2017, "Q1001", folgt=["Q1"], minuten=["118", "131"]), "Q3": werk("film", "Sternenfall 3", 2029, "Q1001", folgt=["Q2"]),
         "Q4": werk("anime", "Verbotenes", 2010, "Q1006"), "Q5": werk("buch", "Gedichte", 1900, "Q1009", form=[]), "Q6": werk("buch", "Der graue Fall", 1985, "Q1003", "Q1007"),
         "Q7": werk("serie", "Andor", 2022, "Q1001", en="Andor"), "Q8": werk("film", "Ohne Genre", 1999), "Q9": werk("film", "Zu klein", 2014, "Q1001", links=3), "Q10": {**werk("film", "", 2014), "de": None}}


class Fundus(Fall):
    def sammeln(self, welt, halt=lambda: False, **k): s = {"fertig": 0, "gesamt": 0, "fehler": []}; r = F.sammeln(self.d.fund, welt, s, halt, HEUTE, **k); return r, s

    def test_filter_und_angaben(self):
        r, s = self.sammeln(Welt(KLEIN)); f = self.d.fund; da = {w["qid"]: w for w in f.alle("SELECT * FROM werk")}
        self.assertEqual(set(da), {"Q1", "Q2", "Q6", "Q7", "Q8", "Q3"} - ({"Q3"} if 2029 >= HEUTE.year + 2 else set())); self.assertEqual((r["offen"], s["fehler"]), (0, []))
        self.assertEqual((da["Q1"]["titel"], da["Q1"]["original"], da["Q1"]["minuten"], da["Q1"]["sprache"], json.loads(da["Q1"]["genres"])), ("Sternenfall", "Starfall", 120, "en", ["Science-Fiction-Film", "Filmdrama"]))
        self.assertIsNone(da["Q2"]["minuten"])      # zwei verschiedene Laufzeiten: nichts raten
        self.assertEqual({r["merkmal"]: r["staerke"] for r in f.alle("SELECT * FROM eigenschaft WHERE qid='Q6'")}, {"ermittlung": 2, "dystopie": 2}); self.assertEqual(f.alle("SELECT * FROM eigenschaft WHERE qid='Q8'"), [])

    def test_ziel_ist_ueber_zehntausend_und_schnell(self):
        self.assertGreaterEqual(sum(z for _, z, _ in F.PLAN.values()), 13000)
        r, _ = self.sammeln(Welt(gross(16000))); self.assertGreaterEqual(r["werke"], 10000); t = time.time()
        x = self.d.fundus_suchen({"text": "Werk 42", "art": "film"}); self.assertTrue(x["treffer"]); a = time.time() - t; t = time.time()
        g = self.d.gefuehl({"werk_id": self.id("Andor"), "merkmale": ["politik", "sf"]}); self.assertTrue(g["treffer"]); b = time.time() - t; t = time.time()
        self.d.empfehlen({"lage": {}}); self.d.start(); self.d.anstehend(); c = time.time() - t
        self.assertLess(max(a, b, c), 1.5, (a, b, c))
        n = len(self.d.werke()); k = self.d.aufgabe.fundstuecke(); self.assertTrue(0 < k <= 24); self.assertEqual(len(self.d.werke()), n + k); self.assertEqual(self.d.aufgabe.fundstuecke(), k); self.assertEqual(len(self.d.werke()), n + k)
        self.assertEqual(B.versionen(self.db), B.versionen(self.db)); self.assertNotIn(B.LOKAL, B.versionen(self.db))

    def test_abbruch_und_fortsetzen(self):
        w, n = Welt(gross(3000)), [0]
        def halt(): n[0] += 1; return n[0] > 25
        r, _ = self.sammeln(w, halt); self.assertGreater(r["offen"], 0); vorher = r["werke"]; erste = len(w.fragen); self.assertGreater(vorher, 0)
        r, _ = self.sammeln(w); self.assertEqual(r["offen"], 0); self.assertGreater(r["werke"], vorher); fertig = len(w.fragen)
        self.sammeln(w); self.assertEqual(len(w.fragen), fertig + 1)      # alles da: nur noch die Selbstprüfung

    def test_ausfall_bleibt_offen(self):
        w = Welt(KLEIN); w.faellt_aus = {2013}; r, s = self.sammeln(w); self.assertEqual(len(s["fehler"]), 1); self.assertGreaterEqual(r["offen"], 1); self.assertIsNone(self.d.fund.eine("SELECT * FROM werk WHERE qid='Q1'"))
        w.faellt_aus = set(); r, s = self.sammeln(w); self.assertEqual(r["offen"], 0); self.assertTrue(self.d.fund.eine("SELECT * FROM werk WHERE qid='Q1'"))
        w = Welt(KLEIN); w.faellt_aus = {g for l in F.GRENZEN.values() for g in l} | {2026}; f = F.Fundus(self.ordner / "neu.db"); s = {"fertig": 0, "gesamt": 0, "fehler": []}; F.sammeln(f, w, s, lambda: False, HEUTE); self.assertEqual(len(w.fragen), 4); f.schliessen()      # gibt nach drei Fehlern auf

    def test_umbenannte_klasse_wird_nicht_benutzt(self):
        w = Welt(KLEIN); w.umbenannt = {"Q7889"}; _, s = self.sammeln(w); self.assertTrue(any("spiel" in f for f in s["fehler"]))

    def test_aufnehmen_und_wiedererkennen(self):
        self.sammeln(Welt(KLEIN)); n = len(self.d.werke()); t = {x["qid"]: x for x in self.d.fundus_suchen({"text": "sternenfall"})["treffer"]}; self.assertIsNone(t["Q1"]["id"])
        i = self.d.fundus_aufnehmen("Q1")["id"]; self.assertEqual(self.d.fundus_aufnehmen("Q1")["id"], i); self.assertEqual(len(self.d.werke()), n + 1); w = self.d.werk(i)
        self.assertEqual((w["titel"], w["minuten"], w["satz"], w["anspruch"], w["herkunft"]), ("Sternenfall", 120, None, None, "online")); self.assertEqual({m["herkunft"] for m in w["merkmale"]}, {"belegt"}); self.assertIn("wikidata", {b["quelle"] for b in w["belege"]})
        self.assertEqual(self.d.fundus_suchen({"text": "Andor"})["treffer"][0]["id"], self.id("Andor"))      # schon im Startkatalog, keine Dublette
        vor = self.db.eine("SELECT uid FROM werk WHERE id=?", i)["uid"]; self.d.werk_aendern(i, {"titel": "Sternensturz", "jahr": 2015}); self.assertEqual(self.d.fundus_aufnehmen("Q1")["id"], i); self.assertEqual(self.db.eine("SELECT uid FROM werk WHERE id=?", i)["uid"], vor)
        self.d.werk_loeschen(i); self.assertEqual(self.d.fundus_aufnehmen("Q1")["id"], i); self.assertFalse(self.db.eine("SELECT geloescht FROM werk WHERE id=?", i)["geloescht"])

    def test_fortsetzung(self):
        self.sammeln(Welt(KLEIN)); i = self.d.fundus_aufnehmen("Q1")["id"]; self.assertEqual(self.d.anstehend()["fortsetzungen"], [])      # nur vorgemerkt ist nicht gesehen
        self.d.werk_aendern(i, {"zustand": "fertig", "bewertung": 9}); self.assertEqual([(x["qid"], x["nach"]["titel"]) for x in self.d.anstehend()["fortsetzungen"]], [("Q2", "Sternenfall")])
        self.d.werk_aendern(i, {"bewertung": 3}); self.assertEqual(self.d.anstehend()["fortsetzungen"], [])

    def test_nichts_persoenliches_und_kaputte_datei(self):
        self.sammeln(Welt(KLEIN)); self.d.werk_aendern(self.id("Andor"), {"bewertung": 10, "notiz": "GEHEIMNIS"}); self.assertNotIn("GEHEIMNIS".encode(), (self.ordner / "daten" / "fundus.db").read_bytes())
        p = self.ordner / "kaputt.db"; p.write_bytes(b"das ist keine Datenbank" * 200); f = F.Fundus(p); self.assertEqual(f.zahl(), {}); f.schliessen()

    def test_gesendet_wird_nichts_ueber_dich(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 10}); gesendet = []
        def netz(s, url, parameter=None, *a, **k): gesendet.append(parameter["query"]); return b'{"results":{"bindings":[]}}'
        with mock.patch.object(Wikidata, "holen", netz), mock.patch.object(Wikidata, "atem", lambda *a: None):
            with self.assertRaises(QuelleFehler): self.d.aufgabe.starten("fundus_holen")
            self.assertEqual(gesendet, []); q = Wikidata(); q.klassen({"Q11424": "film"}); q.kennungen(["Q11424"], 2000, 2005, 10, 50)
        self.assertTrue(gesendet); self.assertNotIn("Andor", " ".join(gesendet))


try: import rdflib
except ImportError: rdflib = None


@unittest.skipUnless(rdflib, "rdflib fehlt, nur für die Entwicklung")
class Abfragen(unittest.TestCase):
    """Führt die echten SPARQL-Abfragen an einem kleinen Graphen aus. So fallen Tippfehler ohne Netz auf."""
    def setUp(self):
        g = self.g = rdflib.Graph(); g.parse(format="turtle", data="""@prefix wd: <http://www.wikidata.org/entity/> . @prefix wdt: <http://www.wikidata.org/prop/direct/> . @prefix p: <http://www.wikidata.org/prop/> . @prefix psv: <http://www.wikidata.org/prop/statement/value/> .
@prefix wikibase: <http://wikiba.se/ontology#> . @prefix schema: <http://schema.org/> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
wd:Q11424 rdfs:label "film"@en , "Film"@de . wd:Q7889 rdfs:label "something else"@en .
wd:Q1 wdt:P31 wd:Q11424 ; wikibase:sitelinks 50 ; wdt:P577 "2014-05-01T00:00:00Z"^^xsd:dateTime , "2016-01-01T00:00:00Z"^^xsd:dateTime ; wdt:P136 wd:Q1001 ; wdt:P364 wd:Q1860 ; wdt:P4947 "77" ; wdt:P345 "tt1" ; wdt:P155 wd:Q5 ; rdfs:label "Sternenfall"@de , "Starfall"@en , "Caída"@es ; wdt:P1476 "Starfall"@en ;
  p:P2047 [ psv:P2047 [ wikibase:quantityAmount "120"^^xsd:decimal ; wikibase:quantityUnit wd:Q7727 ] ] , [ psv:P2047 [ wikibase:quantityAmount "7200"^^xsd:decimal ; wikibase:quantityUnit wd:Q11574 ] ] .
wd:Q4 wdt:P31 wd:Q11424 ; wikibase:sitelinks 99 ; wdt:P577 "1982-05-01T00:00:00Z"^^xsd:dateTime , "2014-05-01T00:00:00Z"^^xsd:dateTime . wd:Q2 wdt:P31 wd:Q11424 ; wikibase:sitelinks 80 ; wdt:P577 "2013-05-01T00:00:00Z"^^xsd:dateTime . wd:Q3 wdt:P31 wd:Q11424 ; wikibase:sitelinks 2 ; wdt:P577 "2014-05-01T00:00:00Z"^^xsd:dateTime .
<https://de.wikipedia.org/wiki/Sternenfall_(Film)> schema:about wd:Q1 ; schema:isPartOf <https://de.wikipedia.org/> ; schema:name "Sternenfall (Film)"@de .
wd:Q1001 rdfs:label "science fiction film"@en , "Science-Fiction-Film"@de . wd:Q1860 rdfs:label "English"@mul ; wdt:P218 "en" .""")
        def holen(s, url, parameter=None, *a, **k): self.fragen += 1; return g.query(parameter["query"]).serialize(format="json")
        self.fragen = 0; self.m = [mock.patch.object(Wikidata, "holen", holen), mock.patch.object(Wikidata, "atem", lambda *a: None)]; [m.start() for m in self.m]; self.q = Wikidata()
    def tearDown(self): [m.stop() for m in self.m]

    def test_alle_abfragen(self):
        self.assertEqual(self.q.klassen({"Q11424": "film", "Q7889": "video game"}), {"Q11424"}); self.assertEqual(self.q.kennungen(["Q11424"], 2013, 2016, 10, 50), ["Q2", "Q1"])
        a = self.q.angaben(["Q1", "Q2"]); w = a["Q1"]; self.assertEqual((w["de"], w["en"], w["original"], w["dewiki"], w["minuten"], w["genre"], w["sprache"], w["folgt"]), ("Sternenfall", "Starfall", ["Starfall"], "Sternenfall (Film)", ["120"], ["Q1001"], ["Q1860"], ["Q5"])); self.assertEqual(set(w["fremd"]), {("tmdb", "movie/77"), ("imdb", "tt1")})
        b = self.q.begriffe(["Q1001", "Q1860"]); self.assertEqual((b["Q1001"]["de"], b["Q1860"]["en"], b["Q1860"]["code"]), ("Science-Fiction-Film", "English", "en"))

    def test_zweite_adresse_und_teilen(self):
        echt, n = Wikidata.holen, []
        def zaeh(s, url, parameter=None, *a, **k):
            n.append(url)
            if "query-next" in url: raise QuelleFehler("weg")
            if "2010-01-01" in parameter["query"] and "2016-01-01" in parameter["query"]: raise QuelleFehler("zu schwer", True)
            return echt(s, url, parameter)
        with mock.patch.object(Wikidata, "holen", zaeh): self.assertEqual(set(self.q.kennungen(["Q11424"], 2010, 2016, 10, 50)), {"Q1", "Q2"})
        def tot(s, url, *a, **k): n.append(url); raise QuelleFehler("offline")
        n.clear()
        with mock.patch.object(Wikidata, "holen", tot), self.assertRaises(QuelleFehler): self.q.kennungen(["Q11424"], 1950, 2016, 10, 50)
        self.assertEqual(len(n), 2)      # offline wird nicht immer weiter geteilt


    def test_kennung_und_geduld(self):
        import urllib.error, urllib.request, io, email.message
        for m in self.m: m.stop()
        n, pausen = [], []; kopf = email.message.Message(); kopf["Retry-After"] = "7"
        def oeffnen(r, timeout): 
            n.append(r)
            if len(n) == 1: raise urllib.error.HTTPError(r.full_url, 429, "", kopf, None)
            return io.BytesIO(b'{"results":{"bindings":[]}}')
        with mock.patch.object(urllib.request, "urlopen", oeffnen), mock.patch.object(Wikidata, "atem", lambda s, x: pausen.append(x)), mock.patch.object(Wikidata, "pause", 0): self.assertEqual(Wikidata().frage("SELECT * {}"), [])
        self.assertIn(7, pausen); self.assertRegex(n[0].get_header("User-agent"), r"^Alexandria/[\d.]+ \(https://github\.com/\S+\) Python-urllib/3"); self.assertEqual(n[0].full_url, n[1].full_url)
        for m in self.m: m.start()


if __name__ == "__main__": unittest.main()
