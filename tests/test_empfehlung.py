import itertools, unittest
from datetime import timedelta
from tests.hilfe import *


class Empfehlung(Fall):
    def test_regeln_gelten_in_jeder_lage(self):
        """Alle Kombinationen: höchstens drei, keine Dopplung, nie ein Verstoß gegen die harten Regeln."""
        ws = {w["id"]: w for w in E.werke_laden(self.db)}; leer = 0
        for en, mo, ze, wi, st in itertools.product(E.ENERGIE, ("dabei", "nebenbei"), (30, 60, 120, None), (None, *E.WIRKUNGEN), E.STIMMUNGEN):
            lage = dict(energie=en, modus=mo, zeit=ze, wirkung=wi, stimmung=st)
            r = E.empfehlen(self.db, lage, merken=False, heute=ABEND); v = [ws[x["werk_id"]] for x in r["vorschlaege"]]; leer += not v
            self.assertLessEqual(len(v), 3); self.assertEqual(len({w["id"] for w in v}), len(v))
            for w, x in zip(v, r["vorschlaege"]):
                self.assertFalse(w["versteckt"]); self.assertNotEqual(w["e"].get("neigung"), "negativ")
                if w["art"] in E.BILDSCHIRM and (en == "leer" or mo == "nebenbei"): self.assertIn(w["ton_de"], ("ja", "wahrscheinlich"))
                if ze and w["minuten"] and w["art"] in E.BILDSCHIRM: self.assertLessEqual(w["minuten"], ze + 5)
                if en == "leer": self.assertNotEqual(w["anspruch"], 3)
                self.assertTrue(x["text"]["du"]); self.assertNotIn("None", str(x["text"]))
        self.assertEqual(leer, 0)

    def test_genau_eine_entscheidung(self): self.assertEqual(len(E.empfehlen(self.db, {}, eine=True, merken=False)["vorschlaege"]), 1)
    def test_kaputte_lage(self): self.assertTrue(E.empfehlen(self.db, {"zeit": "x", "energie": 5, "arten": ["quatsch"], "wirkung": []} | {"wirkung": "nix"}, merken=False)["vorschlaege"])

    def test_teile_ergeben_summe(self):
        p = self.punkte("Andor", energie="wach")
        self.assertAlmostEqual(p["summe"], sum(p["teile"].values()) + sum(p["abzug"].values()) + p["abwechslung"], 3)
        self.assertAlmostEqual(sum(E.GEWICHTE.values()), .98, 5)

    def test_situative_ablehnung_laesst_geschmack_unberuehrt(self):
        g = E.geschmack(self.db)
        for art in ("heute_nicht", "untertitel_spaeter", "schon_gesehen", "angenommen"): self.d.rueckmelden({"werk_id": self.id("Havoc"), "art": art})
        self.assertEqual(g, E.geschmack(self.db))
        self.d.rueckmelden({"werk_id": self.id("Havoc"), "art": "uninteressant"})
        self.assertLess(E.geschmack(self.db)["action"]["gesamt"], g["action"]["gesamt"])

    def test_heute_nicht_gilt_bis_morgen(self):
        from alexandria.rueckmeldung import naechster_morgen
        self.assertEqual(naechster_morgen(datetime(2027, 1, 1, 23)), datetime(2027, 1, 2, 5)); self.assertEqual(naechster_morgen(datetime(2027, 1, 2, 1)), datetime(2027, 1, 2, 5))
        self.d.rueckmelden({"werk_id": self.id("Nimona"), "art": "heute_nicht"}); self.assertEqual(self.tor("Nimona"), "heute_nicht")
        self.db.tu("UPDATE rueckmeldung SET bis='2020-01-01T05:00:00'"); self.assertIsNone(self.tor("Nimona"))

    def test_rueckgaengig(self):
        from alexandria.rueckmeldung import zuruecknehmen
        for art in ("heute_nicht", "untertitel_spaeter", "schon_gesehen", "uninteressant", "angenommen"):
            vor = {k: v for k, v in self.lade("Nimona")["e"].items() if k != "geaendert"}
            zuruecknehmen(self.db, self.d.rueckmelden({"werk_id": self.id("Nimona"), "art": art})["id"])
            self.assertEqual(vor, {k: v for k, v in self.lade("Nimona")["e"].items() if k != "geaendert"}, art)
        self.assertEqual(self.db.alle("SELECT * FROM verlauf"), [])

    def test_lernen_ist_gedaempft_und_umkehrbar(self):
        start = E.geschmack(self.db)["piraten"]["gesamt"]
        self.d.werk_aendern(self.id("Black Sails"), {"bewertung": 10}); eins = E.geschmack(self.db)["piraten"]["gelernt"]
        self.assertTrue(0 < eins < .6, eins)
        self.d.werk_aendern(self.id("Black Sails"), {"bewertung": None}); self.assertEqual(E.geschmack(self.db)["piraten"]["gesamt"], start)

    def test_absetzung_und_offenes_ende_getrennt(self):
        self.assertNotIn("absetzung", self.punkte("Resident Alien")["abzug"]); self.assertIn("absetzung", self.punkte("Der dunkle Kristall: Ära des Widerstands")["abzug"])
        self.assertNotIn("absetzung", self.punkte("Severance")["abzug"])

    def test_komfort_nur_wenn_trost_passt(self):
        self.assertIsNone(self.tor("Thor: Tag der Entscheidung", energie="wach"))
        self.d.werk_aendern(self.id("Thor: Tag der Entscheidung"), {"zustand": "fertig"})
        self.assertEqual(self.tor("Thor: Tag der Entscheidung", energie="wach"), "schon_gesehen"); self.assertIsNone(self.tor("Thor: Tag der Entscheidung", energie="leer"))

    def test_originalsprache_zaehlt_wenn_sie_sie_versteht(self):
        t = "Carol & the End of the World"; self.assertEqual(self.tor(t, energie="leer"), "ton_unbekannt")
        self.d.einstellen({"tonsprachen": ["de", "en"]}); self.assertIsNone(self.tor(t, energie="leer"))

    def test_wiederholung_sinkt(self):
        l = {"energie": "leer", "arten": ["film"], "zeit": 120}; v = E.empfehlen(self.db, l, heute=ABEND)["vorschlaege"][0]; t = self.d.werk(v["werk_id"])["titel"]
        w = self.lade(t, ABEND)      # fester Abend, sonst kippt es um Mitternacht
        self.assertEqual(E.bewerten(w, E.lage_pruefen(l), E.geschmack(self.db), self.db.einstellungen(), ABEND)["abzug"]["wiederholung"], -E.MUEDE_JE)

    def test_gezeigtes_verblasst_langsam_und_aendert_den_geschmack_nicht(self):
        vorher = E.geschmack(self.db); i = E.empfehlen(self.db, {}, heute=ABEND)["vorschlaege"][0]["werk_id"]
        stand = [next(w for w in E.werke_laden(self.db, ABEND + timedelta(days=t)) if w["id"] == i)["gezeigt"] for t in (0, 28, 56, 400)]
        self.assertEqual(stand, [1, .5, .25, 0]); self.assertEqual(E.geschmack(self.db), vorher)

    def test_sechzig_abende_ohne_auswahl_bleiben_abwechslungsreich(self):
        alle = [v["werk_id"] for t in range(60) for v in E.empfehlen(self.db, {"zeit": 120}, heute=ABEND + timedelta(days=t))["vorschlaege"]]
        self.assertGreater(len(set(alle)), 75); self.assertLessEqual(max(alle.count(i) for i in set(alle)), 6)

    def test_lauter_gleiche_noten_lehren_fast_nichts(self):
        """Der frühere Fehler: Wer alles mit 7 bewertet, mochte danach scheinbar jede Eigenschaft."""
        for w in E.werke_laden(self.db)[:40]: self.d.werk_aendern(w["id"], {"bewertung": 7})
        g = E.geschmack(self.db); self.assertLess(sum(m["gelernt"] for m in g.values()) / len(g), .1)

    def test_strenge_und_milde_lernen_dasselbe(self):
        """Gleiche Urteile, anderer Maßstab: Wer 4 bis 7 vergibt, bekommt denselben Geschmack wie jemand mit 7 bis 10."""
        from alexandria import lernen
        m = "abcdef"; werke = [{m[i % 6]: 1, m[(i * 5 + i // 6 + 1) % 6]: .75} for i in range(30)]; note = [4 + ("a" in w) * 2 + ("b" not in w) for w in werke]
        x, y = (lernen.schaetzen(dict.fromkeys(m, 0), [(w, n + plus, True) for w, n in zip(werke, note)]) for plus in (0, 3))
        for g in (x, y): self.assertEqual((max(g, key=g.get), min(g, key=g.get)), ("a", "b"))
        self.assertLess(max(abs(x[k] - y[k]) for k in m), .5)

    def test_stern_ohne_note_verschiebt_den_massstab_nicht(self):
        from alexandria import lernen
        ein = lernen.schaetzen({"a": 0, "b": 0}, [({"a": 1}, 9.5, False)] * 5)["a"]; note = lernen.schaetzen({"a": 0, "b": 0}, [({"a": 1}, 9.5, True)] * 5)["a"]
        self.assertGreater(ein, note); self.assertGreater(note, 0)

    def test_watchlist_und_keine_erfundenen_noten(self):
        self.assertEqual(self.db.eine("SELECT COUNT(*) n FROM eintrag WHERE merken=1")["n"], 3); self.assertEqual(self.db.eine("SELECT COUNT(*) n FROM eintrag WHERE bewertung IS NOT NULL")["n"], 0)
        self.assertEqual(sorted(z["name"] for z in self.d.zuordnungen()), ["Cowboy Bebop", "Ein Titel, den es nicht gibt"])

    def test_zuordnung_wechseln(self):
        z = next(z for z in self.d.zuordnungen() if z["name"] == "Cowboy Bebop"); self.d.zuordnen(z["id"], {"werk_id": z["alternativen"][0]["id"]})
        self.assertEqual(self.lade("Cowboy Bebop (Realserie)")["e"]["merken"], 1); self.assertEqual(self.lade("Cowboy Bebop")["e"].get("merken", 0), 0); self.assertEqual(len(self.d.zuordnungen()), 1)


if __name__ == "__main__": unittest.main()
