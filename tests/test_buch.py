"""Feste Kennungen, Korrekturen, Dubletten, Konsumhistorie und Tonspur."""
import json, unittest
from tests.hilfe import *
from alexandria import buch as B, katalogdienst as K
ANSICHT = ("werk", "werk_merkmal", "beleg", "fremd_id", "eintrag", "verlauf", "rueckmeldung", "angebot", "zuordnung", "merkmal", "aussage", "gleich")


def ansicht(db):
    """Die berechneten Tabellen ohne Zeilennummern, vergleichbar über Geräte hinweg."""
    uid = {w["id"]: w["uid"] for w in db.alle("SELECT id,uid FROM werk")}; aus = {}
    for t in ANSICHT:
        z = []
        for r in db.alle(f"SELECT * FROM {t}"):
            r = {k: v for k, v in r.items() if k not in ("id", "cover", "cover_quelle")}
            if "werk_id" in r: r["werk_id"] = uid[r["werk_id"]]
            if t == "zuordnung": r["alternativen"] = [uid[i] for i in json.loads(r["alternativen"])]
            z.append(json.dumps(r, sort_keys=True, ensure_ascii=False))
        aus[t] = sorted(z)
    return aus


def treffer(quelle="tmdb", kennung="movie/1", **k): return {"quelle": quelle, "kennung": kennung, "url": "https://www.themoviedb.org/movie/1", "genres": [], "titel": "X", "art": "film", **k}


class Buch(Fall):
    maxDiff = 2000
    def uid(self, t): return self.db.eine("SELECT uid FROM werk WHERE titel=?", t)["uid"]
    def neu(self, titel, art="film", **k): return self.d.werk_neu({"titel": titel, "art": art, **k})["id"]

    def test_neuaufbau_ergibt_dieselbe_ansicht(self):
        i = self.neu("Eigener Film", jahr=2020); self.d.werk_aendern(i, {"bewertung": 8, "notiz": "Gut"}); self.d.werk_aendern(self.id("Andor"), {"folge": 3, "titel": "Andor (Serie)", "angebot": {"anbieter": "Disney+"}})
        r = self.d.rueckmelden({"werk_id": self.id("Nimona"), "art": "heute_nicht"}); self.d.merkmal_aendern("sf", {"eigen": .5}); self.d.werk_loeschen(self.id("Severance")); K.uebernehmen(self.db, treffer(titel="Entdeckt", genres=["Action"], herkunft="entdeckt"), self.d.covers)
        vor = ansicht(self.db); B.neu_aufbauen(self.db); self.assertEqual(vor, ansicht(self.db)); self.assertEqual(self.d.werk(i)["e"]["bewertung"], 8)

    def test_titel_jahr_und_art_sind_korrigierbar(self):
        i = self.neu("Falsch geschriben", jahr=1999); self.d.werk_aendern(i, {"bewertung": 9}); u = self.uid("Falsch geschriben")
        w = self.d.werk_aendern(i, {"titel": "Richtig geschrieben", "jahr": 2001, "art": "serie"})
        self.assertEqual((w["id"], w["uid"], w["titel"], w["jahr"], w["art"], w["e"]["bewertung"]), (i, u, "Richtig geschrieben", 2001, "serie", 9))
        a = self.uid("Andor"); self.d.werk_aendern(self.id("Andor"), {"titel": "Star Wars: Andor", "jahr": 2023}); B.neu_aufbauen(self.db); self.assertEqual((self.uid("Star Wars: Andor"), self.lade("Star Wars: Andor")["jahr"]), (a, 2023))

    def test_katalogkennungen_sind_fest(self):
        ids = json.loads((WURZEL / "saat" / "werk_ids.json").read_text(encoding="utf-8")); self.assertEqual(ids["serie|Andor"], self.uid("Andor")); self.assertEqual(len(set(ids.values())), len(B.katalog()))

    def test_gleiche_externe_kennung_fuehrt_zusammen(self):
        a, b = self.neu("Der Film", jahr=2001), self.neu("The Movie", jahr=2001); self.d.werk_aendern(a, {"bewertung": 7}); self.d.werk_aendern(b, {"notiz": "Hier stand etwas"})
        K.uebernehmen(self.db, treffer(), self.d.covers, a); K.uebernehmen(self.db, treffer(), self.d.covers, b)
        g = self.db.eine("SELECT * FROM gleich"); ws = [w for w in self.d.werke() if w["titel"] in ("Der Film", "The Movie")]; self.assertEqual(len(ws), 1); e = self.d.werk(ws[0]["id"])["e"]
        self.assertEqual((e["bewertung"], e["notiz"]), (7, "Hier stand etwas")); B.entscheiden(self.db, g["uid"], g["ziel"], "verschieden")       # umkehrbar
        self.assertEqual(len([w for w in self.d.werke() if w["titel"] in ("Der Film", "The Movie")]), 2); self.assertEqual({(w["bewertung"]) for w in self.d.werke() if w["titel"] in ("Der Film", "The Movie")}, {7, None})

    def test_gleiche_kennung_andere_art_bleibt_getrennt(self):
        a, b = self.neu("Werk", "film"), self.neu("Werk", "buch")
        for i, art in ((a, "film"), (b, "buch")): K.uebernehmen(self.db, treffer("wikidata", "Q1", art=art), self.d.covers, i)
        self.assertEqual(self.db.alle("SELECT * FROM gleich"), [])

    def test_katalogwerke_verschmelzen_nie_von_selbst(self):
        for t in ("Dune: Part One", "Dune: Part Two"): K.uebernehmen(self.db, treffer(), self.d.covers, self.id(t))
        self.assertEqual(self.db.alle("SELECT * FROM gleich"), []); self.assertTrue(self.lade("Dune: Part Two"))

    def test_aehnliche_titel_sind_nur_ein_vorschlag(self):
        a, b = self.neu("Der Zzyx", jahr=1932), self.neu("der zzyx!", jahr=1933); self.neu("Der Zzyx", jahr=2017)
        d = self.d.zu_klaeren()["dubletten"]; self.assertEqual([[x["id"] for x in p] for p in d if {x["id"] for x in p} == {a, b}], [[a, b]]); self.assertFalse(any(2017 in [x["jahr"] for x in p] for p in d))
        self.d.klaeren({"was": "dublette", "a": a, "b": b, "wert": "verschieden"}); self.assertFalse([p for p in self.d.dubletten() if {x["id"] for x in p} == {a, b}])
        self.d.klaeren({"was": "dublette", "a": a, "b": b, "wert": "gleich"}); self.assertEqual(len([w for w in self.d.werke() if "zzyx" in w["titel"].lower()]), 2)

    def test_genannt_ist_nicht_gesehen(self):
        w = self.lade("Mindhunter"); self.assertEqual((w["e"]["zustand"], w["e"]["kenntnis"]), (None, "genannt")); self.assertEqual(self.tor("Mindhunter", energie="wach"), "kenntnis_offen")
        self.assertIn("Mindhunter", [x["titel"] for x in self.d.zu_klaeren()["kenntnis"]]); self.assertEqual(self.db.eine("SELECT COUNT(*) n FROM eintrag WHERE zustand IS NOT NULL")["n"], 0)
        for antwort, zustand, tor in (("nein", None, None), ("teilweise", "pausiert", None), ("ganz", "fertig", "schon_gesehen")):
            self.d.werk_aendern(w["id"], {"kenntnis": antwort}); self.assertEqual(self.lade("Mindhunter")["e"]["zustand"], zustand); self.assertEqual(self.tor("Mindhunter", energie="wach"), tor)
        self.assertNotIn("Mindhunter", [x["titel"] for x in self.d.zu_klaeren()["kenntnis"]])

    def test_ausgewaehlt_ist_nicht_geschaut(self):
        from alexandria.rueckmeldung import nachfragen
        from datetime import timedelta
        i = self.id("Nimona"); self.d.rueckmelden({"werk_id": i, "art": "angenommen"}); self.assertIsNone(self.lade("Nimona")["e"]["zustand"]); self.assertIsNone(nachfragen(self.db))
        self.assertEqual(nachfragen(self.db, datetime.now() + timedelta(hours=5))["id"], i); self.assertIsNone(nachfragen(self.db, datetime.now() + timedelta(days=30)))
        self.d.werk_aendern(i, {"zustand": "fertig"}); self.assertIsNone(nachfragen(self.db, datetime.now() + timedelta(hours=5)))

    def test_tonspur_ohne_beleg_ist_nur_wahrscheinlich(self):
        self.assertEqual(self.lade("Nimona")["ton_de"], "wahrscheinlich"); self.assertEqual(self.lade("Brooklyn Nine-Nine")["ton_de"], "ja")
        self.assertIn("nicht bestätigt", " ".join(E.huerden(self.lade("Nimona"), E.lage_pruefen({}), self.db.einstellungen())))
        self.assertIn("ton_unbestaetigt", self.punkte("Nimona", modus="nebenbei")["abzug"]); self.d.werk_aendern(self.id("Nimona"), {"ton_de": "ja"}); self.assertNotIn("ton_unbestaetigt", self.punkte("Nimona", modus="nebenbei")["abzug"])
        self.d.werk_aendern(self.id("Nimona"), {"ton_de": "nein"}); self.assertEqual(self.tor("Nimona", energie="leer"), "ton_nein")

    def test_papierkorb(self):
        i = self.id("Andor"); self.d.werk_aendern(i, {"bewertung": 9}); self.d.werk_loeschen(i); self.assertRaises(LookupError, self.d.werk, i); self.assertEqual([w["id"] for w in self.d.papierkorb()], [i])
        self.d.werk_zurueckholen(i); self.assertEqual(self.d.werk(i)["e"]["bewertung"], 9); self.assertEqual(self.d.papierkorb(), [])

    def test_entdeckung_bleibt_lokal_bis_sie_angefasst_wird(self):
        i = K.uebernehmen(self.db, treffer(titel="Fund", genres=["Action"], herkunft="entdeckt"), self.d.covers); u = self.uid("Fund"); self.assertTrue(B.ist_entdeckung(self.db, u)); v = B.versionen(self.db)
        K.uebernehmen(self.db, treffer(minuten=90), self.d.covers, i); self.assertEqual(v, B.versionen(self.db)); self.d.werk_aendern(i, {"merken": True}); self.assertFalse(B.ist_entdeckung(self.db, u)); self.assertEqual((self.d.werk(i)["minuten"], self.d.werk(i)["titel"]), (90, "Fund")); self.assertNotEqual(v, B.versionen(self.db))

    def test_ohne_profil_neutral(self):
        d = Dienst(self.ordner / "leer", None); self.assertEqual(len(d.werke()), len(B.katalog())); self.assertEqual(d.db.alle("SELECT * FROM eintrag"), []); self.assertEqual({m["start"] for m in d.geschmack()["merkmale"]}, {0}); self.assertTrue(d.empfehlen({"lage": {}})["vorschlaege"]); d.db.schliessen()

    def test_gleicher_wert_schreibt_nichts(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 9}); v = B.versionen(self.db); self.d.werk_aendern(self.id("Andor"), {"bewertung": 9}); self.assertEqual(v, B.versionen(self.db))


if __name__ == "__main__": unittest.main()
