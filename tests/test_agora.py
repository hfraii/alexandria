"""Agora: vier getrennte Werte, ehrliche Lücken, nichts Persönliches nach draußen."""
import unittest
from datetime import date, timedelta
from tests.hilfe import *
from tests.welt import Welt
from tests.test_fundus import KLEIN, HEUTE
from alexandria import agora as A, fundus as F
from alexandria.quellen.basis import QuelleFehler


class Wiki:
    schluessel = "wikipedia"
    def __init__(self, top, verlauf, fehlt=()): self.t, self.v, self.fehlt, self.gefragt = top, verlauf, set(fehlt), []
    def top(self, s, tag): self.gefragt.append((s, tag)); return None if tag in self.fehlt else self.t.get(s, {})
    def verlauf(self, s, a, bis, tage): self.gefragt.append((s, a)); f = self.v[a]; return {(bis - timedelta(days=i)).isoformat(): f(i) for i in range(tage) if f(i) is not None}


class Trends:
    def __init__(self, k, l): self.schluessel, self.l = k, l
    def gespraech(self):
        if self.l is None: raise QuelleFehler("AniList ist weg")
        return self.l


def ani(titel, verteilung, **k): return {"quelle": "anilist", "kennung": k.pop("kennung", "900"), "titel": titel, "original": None, "art": "anime", "jahr": 2026, "genres": ["Fantasy"], "platz": 1, "schnitt": 80, "verteilung": verteilung, "url": "https://anilist.co/anime/900", **k}


class Agora(Fall):
    def holen(self, *q, halt=lambda: False): s = {"fertig": 0, "gesamt": 0, "fehler": []}; r = A.holen(self.db, self.d.fund, list(q), s, halt, HEUTE); return r, s
    def eins(self, titel): return next(x for x in self.d.agora()["gespraech"] if x["titel"] == titel)

    def setUp(self): super().setUp(); F.sammeln(self.d.fund, Welt(KLEIN), {"fertig": 0, "gesamt": 0, "fehler": []}, lambda: False, HEUTE)

    def test_popularitaet_und_wachstum(self):
        w = Wiki({"de": {"Sternenfall (Film)": 900, "Angela Merkel": 9999, "Dark": 5000, "Dark (Fernsehserie)": 800}, "en": {"Starfall (film)": 700}}, {"Sternenfall (Film)": lambda i: 400 if i < 7 else 100, "Dark (Fernsehserie)": lambda i: 100, "Starfall (film)": lambda i: 50}, fehlt=[HEUTE - timedelta(days=1)])
        self.holen(w); s = self.eins("Sternenfall"); self.assertEqual([p["text"] for p in s["popularitaet"]], ["2.800 Abrufe in 7 Tagen", "350 Abrufe in 7 Tagen"]); self.assertEqual((s["wachstum"]["faktor"], s["wachstum"]["text"], s["wachstum"]["offen"]), (4, "schnellt hoch", True)); self.assertEqual((s["resonanz"], s["streit"], s["hype"]), (None, None, "hinweis"))
        self.assertEqual(self.eins("Dark")["wachstum"]["text"], "gleichbleibend"); self.assertNotIn(("de", "Dark"), w.gefragt); self.assertNotIn(("de", "Angela Merkel"), w.gefragt); self.assertEqual(len(self.d.agora()["gespraech"]), 2)

    def test_gefragt_wird_nur_was_in_der_liste_steht(self):
        self.d.werk_aendern(self.id("Andor"), {"favorit": True}); w = Wiki({"de": {"Sternenfall (Film)": 9}}, {"Sternenfall (Film)": lambda i: 1}); self.holen(w); self.assertEqual({a for _, a in w.gefragt if isinstance(a, str)}, {"Sternenfall (Film)"})

    def test_kurze_geschichte_heisst_keine_daten(self):
        self.holen(Wiki({"de": {"Sternenfall (Film)": 9}}, {"Sternenfall (Film)": lambda i: 50 if i < 20 else None})); self.assertIsNone(self.eins("Sternenfall")["wachstum"])

    def test_resonanz_und_streit_sind_getrennt(self):
        self.holen(Trends("anilist", [ani("Geliebt", {80: 500, 90: 500}), ani("Gespalten", {10: 500, 100: 900}, kennung="901", schnitt=68), ani("Kaum bekannt", {100: 9}, kennung="902", schnitt=100)]))
        a, b, c = self.eins("Geliebt"), self.eins("Gespalten"), self.eins("Kaum bekannt"); self.assertEqual((a["streit"]["text"], b["streit"]["text"], c["streit"], c["resonanz"]), ("einig", "gespalten", None, None)); self.assertGreater(a["resonanz"]["wert"], b["resonanz"]["wert"]); self.assertIsNone(a["wachstum"]); self.assertEqual(a["resonanz"]["stimmen"], 1000)
        self.assertEqual(A.deuten({"anilist": {"platz": 1, "schnitt": 100, "stimmen": 60}})["resonanz"]["wert"], 77)      # wenige Stimmen werden zur Mitte gezogen

    def test_passung_fliesst_nicht_ein(self):
        w = lambda: Wiki({"de": {"Sternenfall (Film)": 9}}, {"Sternenfall (Film)": lambda i: 5}); self.holen(w()); a = self.eins("Sternenfall"); self.d.merkmal_aendern("sf", {"eigen": -1}); b = self.eins("Sternenfall")
        self.assertNotEqual(a["passung"]["text"], b["passung"]["text"]); self.assertEqual({k: v for k, v in a.items() if k != "passung"}, {k: v for k, v in b.items() if k != "passung"}); self.assertEqual(a["einstieg"], "Ein Film, 2 Stunden.")

    def test_ausfall_behaelt_den_alten_stand(self):
        self.holen(Trends("anilist", [ani("Geliebt", {80: 500})])); r, s = self.holen(Trends("anilist", None)); self.assertTrue(r["abgebrochen"] and s["fehler"]); self.assertEqual(len(self.d.agora()["gespraech"]), 1)
        r, _ = self.holen(Trends("anilist", []), halt=lambda: True); self.assertEqual(len(self.d.agora()["gespraech"]), 1)


if __name__ == "__main__": unittest.main()
