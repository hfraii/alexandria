"""Zwei und drei Geräte mit allem, was schiefgehen kann. Die Leitung ist nachgebaut, die Datenbanken sind echt."""
import copy, json, random, time, unittest
from unittest import mock
from tests.hilfe import *
from tests.test_buch import ansicht, treffer
from alexandria import abgleich as A, buch as B, katalogdienst as K, sicherung as S

TEILBAR = ("aussage", "merkmal", "zuordnung", "werk", "werk_merkmal", "beleg", "fremd_id", "eintrag", "verlauf", "rueckmeldung", "angebot", "gleich")


class Abgleich(unittest.TestCase):
    maxDiff = 1500
    def setUp(self):
        self.o = Path(tempfile.mkdtemp()); self.pc = Dienst(self.o / "pc", PROFIL); self.handy = Dienst(self.o / "handy", None); self.alle = [self.pc, self.handy]; self.sync()
    def tearDown(self): [d.db.schliessen() for d in self.alle]; shutil.rmtree(self.o)
    def sync(self, a=None, b=None, **k):
        a, b = a or self.pc, b or self.handy
        return A.holen(a.db, lambda v, n: json.loads(json.dumps(A.paket(b.db, v, n))), **k) + A.holen(b.db, lambda v, n: json.loads(json.dumps(A.paket(a.db, v, n))), **k)
    def gleich(self, *ds):
        ds = ds or (self.pc, self.handy); x = [ansicht(d.db) for d in ds]
        for t in TEILBAR:
            for y in x[1:]: self.assertEqual(x[0][t], y[t], t)
        for d in ds: vor = ansicht(d.db); B.neu_aufbauen(d.db); self.assertEqual(vor, ansicht(d.db))
    def w(self, d, titel): return next((x for x in d.werke() if x["titel"] == titel), None)
    def setz(self, d, titel, **k): return d.werk_aendern(self.w(d, titel)["id"], k)
    def uhr(self, versatz_s): return mock.patch.object(B, "_ms", lambda: int((time.time() + versatz_s) * 1000))

    def test_erstabgleich_bringt_alles_aufs_handy(self):
        self.gleich(); self.assertEqual(self.w(self.handy, "Mindhunter")["neigung"], "positiv"); self.assertEqual(self.handy.db.hole("profil")["name"], "Testperson"); self.assertEqual(self.sync(), 0)

    def test_verschiedene_felder_gehen_nie_verloren(self):
        self.setz(self.pc, "Andor", bewertung=9); self.setz(self.handy, "Andor", folge=4, staffel=1); self.setz(self.handy, "Nimona", notiz="Zug"); self.sync(); self.gleich()
        x = self.w(self.pc, "Andor"); self.assertEqual((x["bewertung"], x["folge"], x["zustand"]), (9, 4, "aktiv")); self.assertEqual(B.widersprueche(self.pc.db), [])

    def test_widerspruch_ist_sichtbar_und_loesbar(self):
        self.setz(self.pc, "Andor", bewertung=9); self.setz(self.handy, "Andor", bewertung=4); self.sync(); self.gleich(); [s] = self.pc.zu_klaeren()["widersprueche"]
        self.assertEqual({s["gilt"], s["auch"][0]["wert"]}, {4, 9}); self.pc.klaeren({"was": "widerspruch", "objekt": "eintrag", "uid": s["uid"], "feld": "bewertung", "wert": s["auch"][0]["wert"]}); self.sync(); self.gleich()
        self.assertEqual(self.w(self.handy, "Andor")["bewertung"], s["auch"][0]["wert"]); self.assertEqual(B.widersprueche(self.handy.db), [])

    def test_widerspruch_steht_ueberall_gleich_da(self):
        """Drei Antworten, auf jedem Gerät in anderer Reihenfolge eingetroffen: Die Anzeige muss trotzdem dieselbe sein."""
        t = Dienst(self.o / "tablet", None); self.alle.append(t); self.sync(self.pc, t)
        for d, n in zip(self.alle, (9, 4, 6)): self.setz(d, "Andor", bewertung=n); self.setz(d, "Nimona", bewertung=n)
        holen = lambda a, b: A.holen(a.db, lambda v, n: A.paket(b.db, v, n))
        holen(self.pc, self.handy); holen(self.pc, t); holen(self.handy, t); holen(self.handy, self.pc); holen(t, self.pc)
        w = [B.widersprueche(d.db) for d in self.alle]; self.assertEqual(len(w[0]), 2); self.assertEqual(len(w[0][0]["auch"]), 2); self.assertEqual(w[0], w[1]); self.assertEqual(w[0], w[2])

    # ---------- falsche Uhren ----------
    def test_spaetere_aenderung_gewinnt_trotz_falscher_uhr(self):
        """Das Handy lebt im Jahr 2037. Der PC ändert danach, im Wissen um den Handystand. Der PC muss gewinnen."""
        for versatz in (10 * 365 * 86400, -10 * 365 * 86400, 7200, -7200):
            with self.uhr(versatz): self.setz(self.handy, "Andor", bewertung=3)
            self.sync(); self.setz(self.pc, "Andor", bewertung=8); self.sync(); self.gleich(); self.assertEqual(self.w(self.handy, "Andor")["bewertung"], 8, versatz)
            with self.uhr(versatz): self.setz(self.handy, "Andor", bewertung=5)
            self.sync(); self.gleich(); self.assertEqual(self.w(self.pc, "Andor")["bewertung"], 5, versatz)

    def test_falsche_uhr_steckt_nicht_an_und_wird_gemeldet(self):
        with self.uhr(10 * 365 * 86400): self.setz(self.handy, "Andor", bewertung=3)
        self.sync(); self.setz(self.pc, "Nimona", bewertung=7); u = self.pc.db.eine("SELECT uhr FROM aenderung WHERE geraet=? ORDER BY nr DESC LIMIT 1", B.geraet(self.pc.db))["uhr"]
        self.assertLess(abs(int(u[:13]) / 1000 - time.time()), 60); self.assertEqual(self.pc.zu_klaeren()["uhr"]["geraet"], B.geraet(self.handy.db))
        self.setz(self.handy, "Nimona", notiz="wieder richtig"); u = self.handy.db.hole("uhr"); self.assertLess(abs(int(u[:13]) / 1000 - time.time()), 60)

    def test_stehende_und_zurueckspringende_uhr(self):
        with mock.patch.object(B, "_ms", lambda: 1_800_000_000_000):
            for i in range(1, 9): self.setz(self.pc, "Andor", bewertung=i)
        with mock.patch.object(B, "_ms", lambda: 1_799_999_000_000): self.setz(self.pc, "Andor", bewertung=10)
        us = [x["uhr"] for x in self.pc.db.alle("SELECT uhr FROM aenderung WHERE geraet=? AND feld='bewertung' ORDER BY nr", B.geraet(self.pc.db))]; self.assertEqual(us, sorted(set(us))); self.sync(); self.assertEqual(self.w(self.handy, "Andor")["bewertung"], 10)

    # ---------- Übertragung ----------
    def test_abbruch_an_jeder_stelle(self):
        for i, t in enumerate(x["titel"] for x in self.pc.werke()[:30]): self.setz(self.pc, t, bewertung=i % 10 + 1, notiz=f"N{i}")
        for stelle in range(1, 8):
            n = [0]
            def leitung(v, h):
                n[0] += 1
                if n[0] == stelle: raise ConnectionError("weg")
                return A.paket(self.pc.db, v, h)
            vor = B.versionen(self.handy.db)
            with self.assertRaises(ConnectionError): A.holen(self.handy.db, leitung, 5)
            nach = B.versionen(self.handy.db); self.assertTrue(all(nach[g] >= vor[g] for g in vor)); self.assertEqual(sum(nach.values()) - sum(vor.values()), 5 * (stelle - 1)); a = ansicht(self.handy.db); B.neu_aufbauen(self.handy.db); self.assertEqual(a, ansicht(self.handy.db))
            if sum(B.versionen(self.pc.db).values()) - sum(nach.values()) < 40: break
        self.sync(hoechstens=7); self.gleich()

    def test_verstuemmeltes_paket_aendert_nichts(self):
        self.setz(self.pc, "Andor", bewertung=9, notiz="lang" * 50); p = A.paket(self.pc.db, B.versionen(self.handy.db)); text = json.dumps(p); vor = ansicht(self.handy.db), B.versionen(self.handy.db)
        for k in range(1, len(text), 97):
            with self.assertRaises(ValueError): A.annehmen(self.handy.db, json.loads(text[:k]))
        def kaputt(f): q = copy.deepcopy(p); f(q); q["summe"] = A._summe(q["aenderungen"]) if q.get("neu", True) else q["summe"]; return q
        o = lambda q: q["aenderungen"][0]
        for f in (lambda q: o(q).update(wert="11"), lambda q: o(q).update(feld="werk_id=0;--"), lambda q: o(q).update(uid="x"), lambda q: o(q).update(rang=9), lambda q: o(q).update(uhr="morgen"), lambda q: o(q).update(nr=o(q)["nr"] + 1, id=f"{o(q)['geraet']}:{o(q)['nr'] + 1}"), lambda q: q["aenderungen"].pop(0),
                  lambda q: o(q).update(objekt="einstellung", uid="tmdb_schluessel", feld="wert", wert='"x"'), lambda q: o(q).update(wert="{"), lambda q: q.update(format="x"), lambda q: q.update(version=2), lambda q: o(q).pop("basis"), lambda q: q.update(aenderungen=5)):
            with self.assertRaises(ValueError): A.annehmen(self.handy.db, kaputt(f))
        falsch = copy.deepcopy(p); falsch["aenderungen"][0]["wert"] = "3"
        with self.assertRaisesRegex(ValueError, "unvollständig"): A.annehmen(self.handy.db, falsch)
        self.assertEqual(vor, (ansicht(self.handy.db), B.versionen(self.handy.db)))

    def test_fehler_mitten_im_paket_nimmt_nichts_an(self):
        self.setz(self.pc, "Andor", bewertung=9); self.setz(self.pc, "Nimona", bewertung=8); p = A.paket(self.pc.db, B.versionen(self.handy.db)); vor = ansicht(self.handy.db)
        with mock.patch.object(B, "bauen", side_effect=OSError("Platte voll")), self.assertRaises(OSError): A.annehmen(self.handy.db, p)
        self.assertEqual(vor, ansicht(self.handy.db)); A.annehmen(self.handy.db, p); self.assertEqual(self.w(self.handy, "Nimona")["bewertung"], 8)

    def test_mehrfach_uebermittelt(self):
        self.setz(self.pc, "Andor", bewertung=9); self.pc.rueckmelden({"werk_id": self.w(self.pc, "Nimona")["id"], "art": "heute_nicht"}); p = A.paket(self.pc.db, B.versionen(self.handy.db)); self.assertGreater(A.annehmen(self.handy.db, p)["neu"], 0); vor = ansicht(self.handy.db)
        for _ in range(3): self.assertEqual(A.annehmen(self.handy.db, p)["neu"], 0)
        self.assertEqual(A.annehmen(self.handy.db, A.paket(self.pc.db, {}, 99999))["neu"], 0); self.assertEqual(vor, ansicht(self.handy.db)); self.sync(); self.gleich()

    def test_zugangsschluessel_und_entdeckungen_reisen_nie_mit(self):
        self.pc.einstellen({"tmdb_schluessel": "geheim" * 6, "quellen_erlaubt": ["tvmaze"]}); K.uebernehmen(self.pc.db, treffer(titel="Nur hier", genres=["Action"], herkunft="entdeckt"), self.pc.covers)
        t = json.dumps(A.paket(self.pc.db, {}, 99999), ensure_ascii=False); self.assertNotIn("geheim", t); self.assertNotIn("Nur hier", t); self.sync(); self.assertEqual(self.handy.db.hole("quellen_erlaubt"), [])

    # ---------- Löschen ----------
    def test_loeschen_gegen_bearbeiten(self):
        """Gleichzeitig gelöscht und bearbeitet: Die Bearbeitung rettet den Titel, in jeder Reihenfolge und trotz falscher Uhr."""
        for versatz in (0, 86400 * 400, -86400 * 400):
            with self.uhr(versatz): self.pc.werk_loeschen(self.w(self.pc, "Andor")["id"])
            self.setz(self.handy, "Andor", notiz=f"Wichtig {versatz}"); self.sync(); self.gleich(); self.assertEqual(self.pc.werk(self.w(self.pc, "Andor")["id"])["e"]["notiz"], f"Wichtig {versatz}")

    def test_loeschen_nach_kenntnis_gilt(self):
        self.setz(self.handy, "Andor", notiz="alt"); self.sync(); self.pc.werk_loeschen(self.w(self.pc, "Andor")["id"]); self.sync(); self.gleich(); self.assertIsNone(self.w(self.handy, "Andor")); [p] = self.handy.papierkorb()
        self.handy.werk_zurueckholen(p["id"]); self.sync(); self.gleich(); self.assertEqual(self.pc.werk(self.w(self.pc, "Andor")["id"])["e"]["notiz"], "alt")

    def test_beide_loeschen(self):
        for d in self.alle: d.werk_loeschen(self.w(d, "Andor")["id"])
        self.sync(); self.gleich(); self.assertIsNone(self.w(self.pc, "Andor")); self.handy.werk_zurueckholen(self.handy.papierkorb()[0]["id"]); self.sync(); self.gleich(); self.assertIsNotNone(self.w(self.pc, "Andor"))

    # ---------- Dubletten ----------
    def test_derselbe_titel_auf_beiden_geraeten_angelegt(self):
        for d, t, q in ((self.pc, "Der Film", {"bewertung": 7}), (self.handy, "The Movie", {"notiz": "vom Handy"})): i = d.werk_neu({"titel": t, "art": "film", "jahr": 2001})["id"]; d.werk_aendern(i, q); K.uebernehmen(d.db, treffer(), d.covers, i)
        self.sync(); self.gleich(); da = [x for x in self.pc.werke() if x["titel"] in ("Der Film", "The Movie")]; self.assertEqual(len(da), 1); e = self.pc.werk(da[0]["id"])["e"]; self.assertEqual((e["bewertung"], e["notiz"]), (7, "vom Handy"))

    def test_ohne_externe_kennung_nur_vorschlag(self):
        for d in self.alle: d.werk_neu({"titel": "Doppelt", "art": "film", "jahr": 2001})
        self.sync(); self.gleich(); self.assertEqual(len([x for x in self.pc.werke() if x["titel"] == "Doppelt"]), 2); [[a, b]] = [p for p in self.pc.dubletten() if p[0]["titel"] == "Doppelt"]
        self.pc.klaeren({"was": "dublette", "a": a["id"], "b": b["id"], "wert": "gleich"}); self.sync(); self.gleich(); self.assertEqual(len([x for x in self.handy.werke() if x["titel"] == "Doppelt"]), 1)

    def test_entdeckung_geht_in_fremder_anlage_auf(self):
        K.uebernehmen(self.pc.db, treffer(titel="Fund", genres=["Action"], herkunft="entdeckt"), self.pc.covers); i = K.uebernehmen(self.handy.db, treffer(titel="Fund"), self.handy.covers); self.handy.werk_aendern(i, {"merken": True}); self.sync(); self.gleich()
        self.assertEqual(len([x for x in self.pc.werke() if x["titel"] == "Fund"]), 1); self.setz(self.pc, "Fund", bewertung=6); self.sync(); self.gleich(); self.assertEqual(self.w(self.handy, "Fund")["bewertung"], 6)

    # ---------- alte Sicherungen ----------
    def test_alte_sicherung_auf_einem_geraet(self):
        """Der PC kehrt zu gestern zurück und arbeitet weiter. Kein Nummernstreit, und was das Handy kannte, kommt wieder."""
        self.setz(self.pc, "Andor", bewertung=5); self.sync(); n = S.sichern(self.pc.db, self.pc.sicherungen).name; g = B.geraet(self.pc.db)
        self.setz(self.pc, "Andor", bewertung=9); self.setz(self.pc, "Nimona", notiz="nach der Sicherung"); self.sync(); S.zurueck(self.pc.db, self.pc.sicherungen, n); self.assertEqual(self.w(self.pc, "Andor")["bewertung"], 5); self.assertNotEqual(g, B.geraet(self.pc.db))
        self.setz(self.pc, "Severance", bewertung=2); self.sync(); self.gleich(); self.assertEqual((self.w(self.handy, "Andor")["bewertung"], self.w(self.handy, "Severance")["bewertung"]), (9, 2)); self.assertEqual(self.pc.werk(self.w(self.pc, "Nimona")["id"])["e"]["notiz"], "nach der Sicherung")

    def test_alte_sicherung_gilt_ueberall(self):
        self.setz(self.pc, "Andor", bewertung=5); self.pc.werk_neu({"titel": "Bleibt", "art": "film"}); self.sync(); n = S.sichern(self.pc.db, self.pc.sicherungen).name
        self.setz(self.handy, "Andor", bewertung=9, notiz="neu"); self.handy.werk_neu({"titel": "Kam später", "art": "film"}); self.handy.werk_loeschen(self.w(self.handy, "Bleibt")["id"]); self.sync(); S.zurueck(self.pc.db, self.pc.sicherungen, n, ueberall=True); self.sync(); self.gleich()
        for d in self.alle: x = d.werk(self.w(d, "Andor")["id"])["e"]; self.assertEqual((x["bewertung"], x["notiz"]), (5, None)); self.assertIsNone(self.w(d, "Kam später")); self.assertIsNotNone(self.w(d, "Bleibt"))

    def test_kopierte_kennung_wird_erkannt(self):
        """Datenordner von Hand kopiert: Zwei Geräte mit derselben Kennung dürfen sich nicht still überschreiben."""
        self.handy.db.setze("geraet_id", B.geraet(self.pc.db)); self.setz(self.pc, "Andor", bewertung=9); self.setz(self.handy, "Andor", bewertung=1)
        with self.assertRaisesRegex(ValueError, "Kennung"): A.annehmen(self.handy.db, A.paket(self.pc.db, {}, 99999))
        self.assertEqual(self.w(self.handy, "Andor")["bewertung"], 1)

    # ---------- Zufall ----------
    def test_drei_geraete_zufaellig(self):
        """Beliebige Änderungen, Abgleiche in beliebiger Folge, mit Abbrüchen und falschen Uhren. Am Ende müssen alle dasselbe sagen."""
        t = Dienst(self.o / "tablet", None); self.alle.append(t); self.sync(self.pc, t); anzahl = 0
        for saat in range(6):
            z = random.Random(saat)
            for _ in range(60):
                d = z.choice(self.alle); ws = d.werke(); x = z.choice(ws[:12])["id"]; was = z.random()
                with self.uhr(z.choice((0, 0, 3600, -3600, 9e8, -9e8))):
                    if was < .45: d.werk_aendern(x, z.choice(({"bewertung": z.randint(1, 10)}, {"notiz": str(z.random())}, {"zustand": z.choice(("aktiv", "fertig", None))}, {"merken": z.random() < .5}, {"jahr": z.randint(1950, 2020)}, {"ton_de": "ja"})))
                    elif was < .52: d.werk_loeschen(x)
                    elif was < .57 and d.papierkorb(): d.werk_zurueckholen(z.choice(d.papierkorb())["id"])
                    elif was < .63: i = d.werk_neu({"titel": f"T{z.random()}", "art": "film", "jahr": 2000})["id"]; K.uebernehmen(d.db, treffer(kennung=f"movie/{z.randint(1, 6)}"), d.covers, i)
                    elif was < .7: d.rueckmelden({"werk_id": x, "art": z.choice(("heute_nicht", "schon_gesehen", "angenommen", "uninteressant"))})
                    elif was < .74 and len(d.dubletten()): a, b = d.dubletten()[0]; d.klaeren({"was": "dublette", "a": a["id"], "b": b["id"], "wert": z.choice(("gleich", "verschieden"))})
                    else:
                        a, b = z.sample(self.alle, 2); rest = [z.randint(1, 4)]
                        def leitung(v, h):
                            rest[0] -= 1
                            if rest[0] < 0: raise ConnectionError
                            return json.loads(json.dumps(A.paket(b.db, v, h)))
                        try: A.holen(a.db, leitung, z.choice((3, 20, 400)))
                        except ConnectionError: pass
                anzahl += 1
            for _ in range(2): self.sync(self.pc, self.handy); self.sync(self.handy, t); self.sync(t, self.pc)
            self.gleich(*self.alle); self.assertEqual(len({json.dumps(B.widersprueche(d.db), sort_keys=True) for d in self.alle}), 1)
        self.assertEqual(anzahl, 360)


if __name__ == "__main__": unittest.main()
