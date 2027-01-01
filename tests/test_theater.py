"""Theatre und Erinnerungen: Feed lesen, Jahr erschließen, nichts erfinden."""
import json, unittest
from datetime import date, datetime
from tests.hilfe import *
from alexandria import abgleich as AB, buch as B, termine as T, theater as K
from alexandria.dienst import Dienst
from alexandria.quellen.basis import QuelleFehler

HEUTE = date(2027, 1, 1)
FEED = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Spielplan</title><ttl>120</ttl>
<item><title>Nimona &amp; Freunde</title><link>https://kino.example/nimona</link><description><![CDATA[<p>Ein Film von 2023, um 20 Uhr gedacht.</p><table><tr><td>Sa.</td><td>09. Jan.</td><td>16:00 Uhr</td><td>OMU <a href="https://kino.example/t/1">Tickets</a></td></tr><tr><td></td><td></td><td>20:30 Uhr</td><td><a href="javascript:alert(1)">x</a></td></tr><tr><td>Mo.</td><td>28. Dez.</td><td>18:00 Uhr</td><td></td></tr></table><script>09. Jan. 11:11 Uhr</script>]]></description></item>
<item><title>Nimona (OmU)</title><description>&lt;p&gt;So. 10.01. um 14.15 Uhr&lt;/p&gt;</description></item>
<item><title>Sneak</title><description>Termin folgt</description></item></channel></rss>""".encode()
KINO = {"name": "Testlichtspiele", "ort": "Musterstadt", "link": "https://kino.example", "feed": "https://kino.example/rss"}


class Feed(unittest.TestCase):
    def test_lesen(self):
        a, b, c = K.lesen(FEED, HEUTE); self.assertEqual(a["titel"], "Nimona & Freunde")
        self.assertEqual([(z["wann"], z["fassung"], z["ticket"]) for z in a["zeiten"]], [("2026-12-28T18:00", None, None), ("2027-01-09T16:00", "Original mit deutschen Untertiteln", "https://kino.example/t/1"), ("2027-01-09T20:30", None, None)])
        self.assertEqual([(z["wann"], z["fassung"]) for z in b["zeiten"]], [("2027-01-10T14:15", "Original mit deutschen Untertiteln")]); self.assertEqual(c["zeiten"], [])

    def test_jahreswechsel_und_schrott(self):
        self.assertEqual(K.jahr_erschliessen(31, 12, date(2027, 1, 2)), date(2026, 12, 31)); self.assertEqual(K.jahr_erschliessen(3, 1, date(2026, 12, 30)), date(2027, 1, 3)); self.assertIsNone(K.jahr_erschliessen(31, 2, HEUTE)); self.assertEqual(K.jahr_erschliessen(29, 2, date(2027, 12, 1)), date(2028, 2, 29))
        for x in (b"<html>", b"", b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><rss/>'):
            with self.assertRaises(QuelleFehler): K.lesen(x, HEUTE)


class Theater(Fall):
    def setUp(self): super().setUp(); self.d.einstellen({"kinos": [KINO]})
    def holen(self, q, wann=datetime(2027, 1, 1, 12)): s = {"fertig": 0, "gesamt": 0, "fehler": []}; K.holen(self.db, self.d.fund, q, s, lambda: False, wann); return s

    def test_programm_mit_pause_und_ausfall(self):
        class Q:
            n = 0; kaputt = False
            def feed(s, url):
                s.n += 1
                if s.kaputt: raise QuelleFehler("weg")
                return FEED
        q = Q(); self.holen(q); self.holen(q, datetime(2027, 1, 1, 13, 59)); self.assertEqual(q.n, 1); q.kaputt = True; s = self.holen(q, datetime(2027, 1, 1, 15)); self.assertEqual((q.n, len(s["fehler"])), (2, 1))
        k = K.zeigen(self.db, self.d.fund, datetime(2027, 1, 1, 15))["kinos"][0]; self.assertEqual(k["stand"], "2027-01-01T12:00:00"); self.assertEqual([f["titel"] for f in k["filme"]], ["Nimona & Freunde", "Nimona (OmU)"]); self.assertEqual(len(k["filme"][0]["zeiten"]), 2)      # Vergangenes ist weg
        self.assertEqual((k["filme"][0]["id"], k["filme"][1]["id"], k["ohne_zeit"]), (None, self.id("Nimona"), ["Sneak"]))

    def test_kinoliste(self):
        for l in ([{"name": ""}], [{**KINO, "feed": "http://kino.example"}], [KINO, KINO], [{**KINO, "link": "javascript:1"}], "x", ["x"]):
            with self.assertRaises(ValueError): self.d.einstellen({"kinos": l})
        self.assertEqual(self.db.hole("kinos"), [KINO]); self.d.einstellen({"kinos": []}); self.assertEqual(self.db.hole("kinos"), [])

    def test_private_liste_nur_beim_ersten_mal(self):
        o = self.ordner / "neu"; (o / "privat").mkdir(parents=True); (o / "privat" / "kinos.json").write_text(json.dumps([KINO])); d = Dienst(o / "daten", None); self.assertEqual(d.db.hole("kinos"), [KINO]); d.einstellen({"kinos": []}); d.schliessen(); d = Dienst(o / "daten", None); self.assertEqual(d.db.hole("kinos"), []); d.schliessen()


class Termine(Fall):
    def neu(self, **k): return T.anlegen(self.db, {"art": "vorstellung", "titel": "Nimona", "datum": "2027-01-09T16:00", **k})

    def test_ablauf(self):
        self.neu(werk_id=self.id("Nimona"), text="Testlichtspiele, OmU", url="https://kino.example/t/1"); self.neu(); l = T.liste(self.db, HEUTE); self.assertEqual(len(l["kommend"]), 1); t = l["kommend"][0]; self.assertEqual(t["werk_id"], self.id("Nimona"))
        self.assertEqual(len(T.liste(self.db, date(2027, 1, 9))["heute"]), 1); self.assertEqual(len(T.liste(self.db, date(2027, 1, 12))["verpasst"]), 1); self.assertEqual(T.liste(self.db, date(2027, 3, 1))["verpasst"], [])
        T.aendern(self.db, t["uid"], {"datum": "2027-01-10"}); T.aendern(self.db, t["uid"], {"erledigt": True}); self.assertEqual(len(T.liste(self.db, HEUTE)["erledigt"]), 1); B.neu_aufbauen(self.db); self.assertEqual(self.db.eine("SELECT datum,erledigt FROM termin"), {"datum": "2027-01-10", "erledigt": 1})
        T.aendern(self.db, t["uid"], None); self.assertEqual(self.db.alle("SELECT * FROM termin"), []); self.assertRaises(LookupError, T.aendern, self.db, t["uid"], {})
        for k in ({"datum": "morgen"}, {"datum": "2027-02-30"}, {"datum": "2027-01-01T10:00:00+01:00"}, {"titel": ""}, {"art": "x"}, {"url": "javascript:1"}): self.assertRaises(ValueError, self.neu, **k)

    def test_kalender(self):
        self.neu(titel="Äußerst; lange, Vorstellung " * 6, text="Zeile\nzwei"); self.neu(datum="2027-02-28", art="start"); k = T.kalender(self.db); self.assertTrue(all(len(z.encode()) <= 75 for z in k.split("\r\n"))); glatt = k.replace("\r\n ", "")
        for x in ("DTSTART:20270109T160000", "DTSTART;VALUE=DATE:20270228", "DTEND;VALUE=DATE:20270301", r"Zeile\nzwei", r"Äußerst\; lange\, ", "TRIGGER:-PT2H"): self.assertIn(x, glatt)
        self.assertEqual(k.count("BEGIN:VEVENT"), 2); self.assertEqual(glatt.count("\r\nBEGIN:"), glatt.count("\r\nEND:") - 1)

    def test_abgleich_sicherung_und_pruefung(self):
        self.neu(werk_id=self.id("Nimona")); self.d.einstellen({"kinos": [KINO]}); self.d.werk_aendern(self.id("Andor"), {"deutung": {"politik": 2}}); b = Dienst(self.ordner / "b", None)
        try:
            AB.holen(b.db, lambda v, h: json.loads(json.dumps(AB.paket(self.db, v, h)))); self.assertEqual(b.db.alle("SELECT * FROM termin"), self.db.alle("SELECT * FROM termin")); self.assertEqual(b.db.hole("kinos"), [KINO])
            self.assertEqual(next(m for m in b.werk(b.db.eine("SELECT id FROM werk WHERE titel='Andor'")["id"])["merkmale"] if m["schluessel"] == "politik")["herkunft"], "du")
        finally: b.schliessen()
        o = self.db.eine("SELECT * FROM aenderung WHERE objekt='termin'"); AB.pruefen(o); w = json.loads(o["wert"])
        for k, v in (("datum", "x"), ("url", "javascript:1"), ("titel", 5), ("art", "boese"), ("werk", "1")): self.assertRaises(AB.AbgleichFehler, AB.pruefen, {**o, "wert": json.dumps({**w, k: v})})
        self.assertRaises(AB.AbgleichFehler, AB.pruefen, {**o, "uid": "x"})

    def test_kommendes(self):
        i = self.id("Andor"); self.d.werk_aendern(i, {"zustand": "aktiv"}); u = self.db.eine("SELECT uid FROM werk WHERE id=?", i)["uid"]; B.schreiben(self.db, "fremd", u, "tvmaze:7", {"url": None}); B.schreiben(self.db, "fremd", self.db.eine("SELECT uid FROM werk WHERE titel='Dark'")["uid"], "tvmaze:8", {"url": None}); gefragt = []
        class Q:
            schluessel = "tvmaze"
            def naechste(s, k): gefragt.extend(k); return [{"quelle": "tvmaze", "kennung": "7", "art": "folge", "titel": "Andor", "datum": "2099-01-05", "text": "Staffel 3, Folge 1", "url": None}]
        T.kommendes_holen(self.db, self.d.fund, [Q()], {"fertig": 0, "gesamt": 0, "fehler": []}, lambda: False); self.assertEqual(gefragt, ["7"])      # nur, was du verfolgst
        self.assertEqual([(f["titel"], f["werk_id"]) for f in self.d.anstehend()["folgen"]], [("Andor", i)])


if __name__ == "__main__": unittest.main()
