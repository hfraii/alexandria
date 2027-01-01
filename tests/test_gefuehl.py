"""„Ich vermisse dieses Gefühl“ und das Geschmacksmodell dahinter."""
import json, unittest
from tests.hilfe import *
from alexandria import buch as B, empfehlung as E, gefuehl as G
from saat import merkmale as M


class Vokabular(unittest.TestCase):
    def test_vollstaendig_und_eindeutig(self):
        k = [m[0] for m in M.MERKMALE]; self.assertEqual(len(k), len(set(k))); self.assertEqual(len(M.MERKMALE), len({m[1].casefold() for m in M.MERKMALE})); self.assertLessEqual(M.NICHT_WAEHLBAR, set(k)); self.assertEqual(set(M.DEFINITION) - set(k), set())
        self.assertEqual([x for x in G.WAEHLBAR if x not in M.DEFINITION], [])
        self.assertEqual({x for _, m in M.REGELN for x in m} - set(k), set())
        for g in ("Erzählung", "Gefühl", "Optik", "Humor", "Beziehungen", "Themen", "Musik", "Welt"): self.assertGreaterEqual(sum(G.GRUPPE[x] == g for x in G.WAEHLBAR), 4, g)

    def test_katalog_ist_gedeutet(self):
        for w in B.katalog().values(): self.assertTrue(w["staerken"] and set(w["staerken"].values()) <= {1, 2, 3} and set(w["merkmale"]) == set(w["staerken"]), w["titel"])
        self.assertGreater(len(B.katalog()), 300)


class Gefuehl(Fall):
    def suche(self, titel, *m, **k): return self.d.gefuehl({"werk_id": self.id(titel), "merkmale": list(m), **k})

    def test_auswahl(self):
        a = self.d.gefuehl_auswahl(self.id("Andor")); self.assertEqual(len(a["vorschlag"]), 3); self.assertLessEqual(set(a["vorschlag"]), {e["schluessel"] for e in a["eigenschaften"]}); self.assertEqual({e["herkunft"] for e in a["eigenschaften"]}, {"einschaetzung"})
        self.assertFalse({e["schluessel"] for e in a["eigenschaften"] + a["weitere"]} & M.NICHT_WAEHLBAR); self.assertTrue(all(e["text"] for e in a["eigenschaften"] if e["schluessel"] in M.DEFINITION))

    def test_trifft_ausgewaehltes_quer_durch_die_medien(self):
        r = self.suche("Arcane", "klassen", "stil", "familie"); self.assertTrue(r["treffer"]); self.assertGreaterEqual(len({t["art"] for t in r["treffer"]}), 3)
        for t in r["treffer"]: self.assertGreaterEqual(t["deckung"], .5); self.assertEqual(len(t["teilt"]) + len(t["offen"]), 3); self.assertNotIn("Arcane", t["titel"])
        self.assertEqual([t["deckung"] for t in r["treffer"][:1]], [max(t["deckung"] for t in r["treffer"])])
        nur = self.suche("Arcane", "klassen", "stil", arten=["spiel"]); self.assertEqual({t["art"] for t in nur["treffer"]}, {"spiel"})

    def test_ausschluss_und_reihe(self):
        mit = self.suche("Alien", "beklemmung", "weltraum"); self.assertFalse([t["titel"] for t in mit["treffer"] if t["titel"].startswith("Alien")])
        ohne = self.suche("Alien", "beklemmung", "weltraum", ohne=["horror"]); k = B.katalog().values()
        for t in ohne["treffer"]: self.assertNotIn("horror", next(w for w in k if w["titel"] == t["titel"] and w["art"] == t["art"])["merkmale"])
        self.assertTrue(G.gleiche_reihe({"titel": "Dune: Part One", "original": "Dune"}, {"titel": "Dune (Roman)", "original": "Dune"})); self.assertFalse(G.gleiche_reihe({"titel": "Dark"}, {"titel": "Dark Souls"})); self.assertFalse(G.gleiche_reihe({"titel": "Death Note"}, {"titel": "Death Stranding"}))

    def test_bekanntes_und_abgelehntes(self):
        t = self.suche("Arcane", "klassen", "stil")["treffer"][0]["titel"]; self.d.werk_aendern(self.id(t), {"zustand": "fertig"}); r = self.suche("Arcane", "klassen", "stil"); self.assertNotIn(t, [x["titel"] for x in r["treffer"]]); self.assertGreaterEqual(r["bekannt"], 1)
        self.assertIn(t, [x["titel"] for x in self.suche("Arcane", "klassen", "stil", auch_bekanntes=True)["treffer"]]); self.d.werk_aendern(self.id(t), {"zustand": "uninteressant"}); self.assertNotIn(t, [x["titel"] for x in self.suche("Arcane", "klassen", "stil", auch_bekanntes=True)["treffer"]])

    def test_ungueltig(self):
        for m in ([], ["gibtsnicht"], ["verschenkt"]):
            with self.assertRaises(ValueError): self.d.gefuehl({"merkmale": m})
        self.assertTrue(self.d.gefuehl({"merkmale": ["melancholie"]})["treffer"])      # auch ohne Ausgangswerk

    def test_eigene_deutung_geht_vor_und_ist_umkehrbar(self):
        i = self.id("Andor"); alt = {m["schluessel"]: m for m in self.d.werk(i)["merkmale"]}; k = next(iter(alt)); w = self.d.werk_aendern(i, {"deutung": {k: 0, "humor_absurd": 1}}); neu = {m["schluessel"]: m for m in w["merkmale"]}
        self.assertNotIn(k, neu); self.assertEqual((neu["humor_absurd"]["staerke"], neu["humor_absurd"]["herkunft"]), (1, "du")); self.assertIsNone(self.db.eine("SELECT bewertung FROM eintrag WHERE werk_id=?", i) and None)
        B.neu_aufbauen(self.db); self.assertNotIn(k, [m["schluessel"] for m in self.d.werk(i)["merkmale"]])
        w = self.d.werk_aendern(i, {"deutung": {k: None, "humor_absurd": None}}); self.assertEqual({m["schluessel"]: m["herkunft"] for m in w["merkmale"]}, {a: b["herkunft"] for a, b in alt.items()})
        for x in ({"gibtsnicht": 1}, {k: 4}, {k: True}, []):
            with self.assertRaises(ValueError): self.d.werk_aendern(i, {"deutung": x})

    def test_neutrales_verwaessert_den_geschmack_nicht(self):
        g = {"a": {"gesamt": 1}, "b": {"gesamt": .6}, **{f"n{i}": {"gesamt": 0} for i in range(9)}}; l = E.lage_pruefen({}); w = {"merkmale": {"a": 1, "b": 1}}
        self.assertAlmostEqual(E.geschmack_punkte(w, l, g)[0], E.geschmack_punkte({"merkmale": {**w["merkmale"], **{f"n{i}": 1 for i in range(9)}}}, l, g)[0])


if __name__ == "__main__": unittest.main()
