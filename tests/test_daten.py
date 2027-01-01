import json, sqlite3, unittest
from tests.hilfe import *
from alexandria import buch as B, sicherung as S
from alexandria.db import Datenbank, GERAETEEIGEN, TABELLEN


class Daten(Fall):
    def stand(self): return {t: [z for z in self.db.alle(f"SELECT * FROM {t}") if z.get("schluessel") not in GERAETEEIGEN] for t in TABELLEN}

    def test_bleibt_nach_neustart(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 10, "notiz": "Ferrix"}); self.db.schliessen()
        self.d = Dienst(self.ordner / "daten", PROFIL); self.db = self.d.db
        self.assertEqual((self.lade("Andor")["e"]["bewertung"], self.lade("Andor")["e"]["notiz"]), (10, "Ferrix")); self.assertEqual(self.db.eine("SELECT COUNT(*) n FROM werk")["n"], len(B.katalog()) + 1)

    def test_export_import_ist_verlustfrei(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 10, "folge": 3}); self.d.empfehlen({"lage": {}}); vor = self.stand()
        paket = json.loads(json.dumps(S.exportieren(self.db))); self.d.werk_loeschen(self.id("Andor")); self.assertNotEqual(vor, self.stand())
        S.importieren(self.db, paket, self.d.sicherungen); self.assertEqual(vor, self.stand())

    def test_schluessel_nie_im_export(self):
        self.d.einstellen({"tmdb_schluessel": "geheim" * 6}); self.assertNotIn("geheimgeheim", json.dumps(S.exportieren(self.db))); self.assertNotIn("geheimgeheim", json.dumps(self.d.einstellungen()))
        S.importieren(self.db, S.exportieren(self.db), self.d.sicherungen); self.assertTrue(self.db.einstellungen()["tmdb_hinterlegt"])

    def test_kaputter_import_aendert_nichts(self):
        vor = self.stand(); gut = S.exportieren(self.db)
        for kaputt in ({}, {"format": "x"}, {**gut, "schema": 99}, {**gut, "daten": {}}, {**gut, "daten": {**gut["daten"], "werk": [{"id": 1, "boese); DROP TABLE werk;--": 1}]}},
                       {**gut, "daten": {**gut["daten"], "werk": []}}, {**gut, "daten": {**gut["daten"], "werk": [{**gut["daten"]["werk"][0], "cover": "../../x.jpg"}]}}):
            with self.assertRaises(ValueError): S.importieren(self.db, kaputt, self.d.sicherungen)
            self.assertEqual(vor, self.stand())

    def test_sicherung_und_wiederherstellung(self):
        n = S.sichern(self.db, self.d.sicherungen).name; vor = self.stand(); self.d.werk_aendern(self.id("Andor"), {"bewertung": 1})
        rueck = S.zurueck(self.db, self.d.sicherungen, n); self.assertEqual(vor, self.stand())
        S.zurueck(self.db, self.d.sicherungen, rueck); self.assertEqual(self.lade("Andor")["e"]["bewertung"], 1)
        with self.assertRaises(LookupError): S.zurueck(self.db, self.d.sicherungen, "../alexandria.db")

    def test_beschaedigte_sicherung_wird_abgelehnt(self):
        p = S.sichern(self.db, self.d.sicherungen); b = bytearray(p.read_bytes()); b[4096:12288] = b"\x07" * 8192; p.write_bytes(b); vor = self.stand()
        with self.assertRaises((ValueError, sqlite3.DatabaseError)): S.zurueck(self.db, self.d.sicherungen, p.name)
        self.assertEqual(vor, self.stand())

    def test_rotation(self):
        o = self.d.sicherungen
        for m in range(1, 13):
            for t in range(1, 29): (o / f"alexandria_2026{m:02}{t:02}-120000_auto.db").touch()
        (o / "alexandria_20260101-120000_hand.db").touch(); S.aufraeumen(o, 14); n = [x["name"] for x in S.liste(o)]
        self.assertTrue(20 <= len(n) <= 30, len(n)); self.assertIn("alexandria_20260101-120000_hand.db", n); self.assertTrue(any("_20260228" in x for x in n))

    def test_taeglich_nur_einmal(self): self.assertIsNone(S.taeglich(self.db, self.d.sicherungen)); self.assertEqual(len([s for s in S.liste(self.d.sicherungen) if s["anlass"] == "auto"]), 1)

    def test_neuere_datenbank_wird_nicht_angefasst(self):
        p = self.ordner / "neu.db"; c = sqlite3.connect(p); c.execute("PRAGMA user_version=99"); c.close()
        with self.assertRaises(RuntimeError): Datenbank(p)

    def test_ungueltige_eingaben(self):
        i = self.id("Arcane"); vor = self.stand()
        for d in ({"bewertung": 11}, {"bewertung": True}, {"zustand": "x"}, {"folge": -1}, {"boese": 1}, {"angebot": {"anbieter": "X", "url": "javascript:alert(1)"}}, {"notiz": 5}):
            with self.assertRaises(ValueError, msg=d): self.d.werk_aendern(i, d)
        self.assertEqual(vor, self.stand())

    def test_eigene_angabe_gewinnt(self):
        from alexandria.katalogdienst import uebernehmen
        i = self.id("Andor"); self.d.werk_aendern(i, {"minuten": 40}); uebernehmen(self.db, {"quelle": "tmdb", "kennung": "tv/1", "url": "https://x", "genres": [], "minuten": 99, "folgen": 24}, self.d.covers, i)
        self.assertEqual(self.lade("Andor")["minuten"], 40); self.assertEqual(next(b for b in self.d.werk(i)["belege"] if b["feld"] == "folgen")["quelle"], "tmdb")


if __name__ == "__main__": unittest.main()
