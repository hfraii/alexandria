"""Version 1 -> 2 an einer nachgebauten Datenbank: Sicherung, Probe an der Kopie, Vergleich, Rückweg."""
import json, sqlite3, unittest
from contextlib import closing
from unittest import mock
from tests.hilfe import *
from alexandria import buch as B, db as D, migration as M, sicherung as S
from tests.test_buch import ansicht

FRUEH, SPAET = "2026-12-01T10:00:00", "2026-12-24T20:15:00"


def alte_datenbank(p):
    """So sah eine benutzte Datenbank der Version 0.1 aus."""
    p.parent.mkdir(parents=True, exist_ok=True)
    with closing(D.verbinden(p)) as v:
        D.schema_heben(v, 1); v.execute("BEGIN")
        def werk(i, titel, art="serie", herkunft="katalog", **k):
            f = {"id": i, "titel": titel, "art": art, "herkunft": herkunft, "angelegt": FRUEH, **k}; v.execute(f"INSERT INTO werk({','.join(f)}) VALUES({','.join('?' * len(f))})", tuple(f.values()))
        def eintrag(i, am=FRUEH, **k): f = {"werk_id": i, "geaendert": am, **k}; v.execute(f"INSERT INTO eintrag({','.join(f)}) VALUES({','.join('?' * len(f))})", tuple(f.values()))
        kat = {w["titel"]: w for w in B.katalog().values()}
        for i, t in ((1, "Mindhunter"), (2, "Severance"), (3, "Andor"), (4, "Nimona"), (5, "Brooklyn Nine-Nine")):
            w = kat[t]; werk(i, t, w["art"], **{k: w[k] for k in ("original", "jahr", "minuten", "folgen", "staffeln", "status", "ende", "ton_de", "sprache", "satz", "huerde")}, wirkungen=json.dumps(w["wirkungen"]))
            for m in w["merkmale"]: v.execute("INSERT INTO werk_merkmal VALUES(?,?,1,'redaktion')", (i, m))
            if w["anbieter"]: v.execute("INSERT INTO angebot(werk_id,anbieter,url,quelle,geprueft) VALUES(?,?,?,'recherche','2026-12-01')", (i, *w["anbieter"]))
        werk(6, "Eigener Titel", "film", "du", jahr=1999, cover="6-1.jpg"); werk(7, "Entdeckung", "serie", "entdeckt", jahr=2026); werk(8, "Noch eine", "serie", "entdeckt", jahr=2026)
        v.execute("UPDATE werk SET minuten=44 WHERE id=3"); v.execute("INSERT INTO beleg VALUES(3,'minuten','du',NULL,'2026-12-24')"); v.execute("INSERT INTO beleg VALUES(1,'beschreibung','tvmaze','https://www.tvmaze.com/shows/1','2026-12-02')"); v.execute("UPDATE werk SET beschreibung='Text' WHERE id=1")
        eintrag(1, zustand="fertig", neigung="positiv", neigung_grund="Im Interview"); eintrag(2, SPAET, zustand="fertig", neigung="positiv", neigung_grund="Im Interview", bewertung=9); eintrag(3, SPAET, zustand="aktiv", folge=5, staffel=1, merken=1, notiz="Notiz"); eintrag(4, merken=1); eintrag(8, SPAET, merken=1)
        v.execute("INSERT INTO verlauf(werk_id,ereignis,detail,am) VALUES(3,'folge','5',?)", (SPAET,)); v.execute("INSERT INTO rueckmeldung(werk_id,art,lage,am,bis) VALUES(4,'heute_nicht','{\"lage\":null,\"vorher\":null}',?,?)", (SPAET, "2099-01-01T05:00:00")); v.execute("INSERT INTO empfohlen(werk_id,lage,platz,punkte,am) VALUES(4,'{}',1,0.5,?)", (SPAET,))
        v.execute("INSERT INTO fremd_id VALUES(6,'tmdb','movie/5','https://www.themoviedb.org/movie/5')"); v.execute("INSERT INTO fremd_id VALUES(7,'tvmaze','7','https://www.tvmaze.com/shows/7')"); v.execute("INSERT INTO zuordnung(name,werk_id,alternativen) VALUES('Name',4,'[2]')")
        v.execute("INSERT INTO merkmal VALUES('sf','Science-Fiction','Welt','zieht_stark',1.0,'Beleg',0.5)"); v.execute("INSERT INTO aussage(bereich,art,text) VALUES('a','selbstauskunft','Satz')")
        for k, w in (("region", "DE"), ("tmdb_schluessel", "k" * 32), ("quellen_erlaubt", ["tvmaze"]), ("anbieter", ["Netflix"])): v.execute("INSERT INTO einstellung VALUES(?,?)", (k, json.dumps(w)))
        v.execute("COMMIT")


class VonZweiAufDrei(Fall):
    def test_nur_ergaenzt(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 9, "notiz": "bleibt"}); p = self.ordner / "daten" / "alexandria.db"
        self.db.v.execute("DROP TABLE termin"); self.db.v.execute("PRAGMA user_version=2"); vor = ansicht(self.db); self.db.schliessen()
        self.db = self.d.db = M.oeffnen(p, self.d.sicherungen); self.assertEqual(self.db.version(), 3); self.assertEqual(ansicht(self.db), vor); self.assertEqual(len(list(self.d.sicherungen.glob("*_migration.db"))), 1)

    def test_export_der_version_zwei(self):
        self.d.werk_aendern(self.id("Andor"), {"bewertung": 9}); e = S.exportieren(self.db); e["schema"] = 2; del e["daten"]["termin"]; S.importieren(self.db, json.loads(json.dumps(e)), self.d.sicherungen); self.assertEqual(self.lade("Andor")["e"]["bewertung"], 9)

    def test_eigener_titel_geht_im_neuen_katalog_auf(self):
        u = B.anlegen(self.db, {"titel": "Andor", "art": "serie", "jahr": 2022}, "du"); i = self.db.eine("SELECT id FROM werk WHERE uid=?", u)["id"]; self.d.werk_aendern(i, {"bewertung": 9}); v = B.anlegen(self.db, {"titel": "Nimona", "art": "film", "jahr": 1950}, "du")
        self.db.setze("katalog_stand", None); B.katalog_einspielen(self.db); self.assertEqual(len([w for w in self.d.werke() if w["titel"] == "Andor"]), 1); self.assertEqual(self.lade("Andor")["e"]["bewertung"], 9); self.assertEqual(B.ziel(self.db, v), v)
        k = B.ziel(self.db, u); self.assertTrue(k.startswith("k")); B.entscheiden(self.db, k, u, "verschieden"); self.db.setze("katalog_stand", None); B.katalog_einspielen(self.db); self.assertEqual(len([w for w in self.d.werke() if w["titel"] == "Andor"]), 2)


class Migration(unittest.TestCase):
    def setUp(self): self.o = Path(tempfile.mkdtemp()); self.p = self.o / "alexandria.db"; self.s = self.o / "sicherungen"; alte_datenbank(self.p)
    def tearDown(self): shutil.rmtree(self.o)

    def test_alles_persoenliche_bleibt(self):
        db = M.oeffnen(self.p, self.s); self.assertEqual(db.version(), D.SCHEMA_VERSION); w = {x["titel"]: x for x in E.werke_laden(db)}
        self.assertEqual((w["Mindhunter"]["e"]["zustand"], w["Mindhunter"]["e"]["kenntnis"], w["Mindhunter"]["beschreibung"]), (None, "genannt", "Text"))       # nur angenommen
        self.assertEqual((w["Severance"]["e"]["zustand"], w["Severance"]["e"]["bewertung"]), ("fertig", 9))                                                 # selbst bewertet
        e = w["Andor"]["e"]; self.assertEqual((e["zustand"], e["folge"], e["staffel"], e["merken"], e["notiz"], e["geaendert"], w["Andor"]["minuten"]), ("aktiv", 5, 1, 1, "Notiz", SPAET, 44))
        self.assertEqual((w["Nimona"]["ton_de"], w["Brooklyn Nine-Nine"]["ton_de"], w["Eigener Titel"]["id"], w["Eigener Titel"]["cover"]), ("wahrscheinlich", "ja", 6, "6-1.jpg")); self.assertEqual(w["Nimona"]["sperren"][0]["art"], "heute_nicht")
        self.assertEqual((db.hole("tmdb_schluessel"), db.hole("anbieter"), db.eine("SELECT eigen FROM merkmal WHERE schluessel='sf'")["eigen"]), ("k" * 32, ["Netflix"], .5))
        self.assertTrue(B.ist_entdeckung(db, w["Entdeckung"]["uid"])); self.assertFalse(B.ist_entdeckung(db, w["Noch eine"]["uid"])); self.assertNotIn("k" * 32, str(db.alle("SELECT * FROM aenderung")))
        vor = ansicht(db); B.katalog_einspielen(db); self.assertEqual(db.eine("SELECT COUNT(*) n FROM werk")["n"], len(B.katalog()) + 3); nach = ansicht(db); self.assertEqual(vor["verlauf"], nach["verlauf"]); self.assertEqual(vor["eintrag"], nach["eintrag"]); db.schliessen()

    def test_sicherung_ist_das_unveraenderte_original(self):
        with closing(sqlite3.connect(self.p)) as c: vor = list(c.iterdump())
        M.oeffnen(self.p, self.s).schliessen(); [b] = self.s.glob("*_migration.db")
        with closing(sqlite3.connect(b)) as c: self.assertEqual(vor, list(c.iterdump())); self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], 1)
        for n in range(20): (self.s / f"alexandria_202701{n + 1:02}-120000_auto.db").touch()
        S.aufraeumen(self.s, 3); self.assertTrue(b.exists()); self.assertEqual(json.loads(next(self.s.glob("*.bericht.json")).read_text())["konsum_offen"], 1)

    def test_fehlschlag_laesst_original_bytegleich(self):
        vor = self.p.read_bytes()
        for wo, was in (("vergleichen", M.MigrationFehler("Probe")), ("nach_2", sqlite3.OperationalError("disk full"))):
            with mock.patch.object(M, wo, side_effect=was), self.assertRaises(M.MigrationFehler): M.oeffnen(self.p, self.s)
            self.assertEqual(vor, self.p.read_bytes()); self.assertFalse(self.p.with_suffix(".neu").exists())
        M.oeffnen(self.p, self.s).schliessen()       # danach geht es weiterhin

    def test_vergleich_merkt_verlorenes(self):
        echt = B.schreiben
        def vergesslich(db, objekt, uid, feld, *a, **k): return None if feld == "notiz" else echt(db, objekt, uid, feld, *a, **k)
        with mock.patch.object(B, "schreiben", vergesslich), self.assertRaisesRegex(M.MigrationFehler, "notiz"): M.oeffnen(self.p, self.s)

    def test_zweiter_start_migriert_nicht_noch_einmal(self):
        M.oeffnen(self.p, self.s).schliessen(); M.oeffnen(self.p, self.s).schliessen(); self.assertEqual(len(list(self.s.glob("*_migration.db"))), 1)

    def test_alte_sicherung_und_alter_export_lassen_sich_einspielen(self):
        d = Dienst(self.o / "andere", PROFIL); alt = d.sicherungen / "alexandria_20261201-120000_hand.db"; shutil.copy(self.p, alt)
        with closing(D.verbinden(self.p)) as v: paket = {"format": "alexandria-export", "schema": 1, "daten": {t: [dict(r) for r in v.execute(f"SELECT * FROM {t}")] for t in D.TABELLEN_V1}}
        for tun in (lambda: S.zurueck(d.db, d.sicherungen, alt.name), lambda: S.importieren(d.db, json.loads(json.dumps(paket)), d.sicherungen)):
            tun(); w = next(x for x in d.werke() if x["titel"] == "Andor"); self.assertEqual((w["zustand"], w["folge"], w["minuten"]), ("aktiv", 5, 44)); self.assertEqual(len(d.werke()), len(B.katalog()) + 3); d.werk_aendern(w["id"], {"bewertung": 2})
        self.assertEqual(S.NAME.match("alexandria_20261201-120000_migration.db")[1], "migration"); d.db.schliessen()

    def test_direktes_oeffnen_ohne_sicherung_ist_gesperrt(self): self.assertRaises(RuntimeError, D.Datenbank, self.p)


if __name__ == "__main__": unittest.main()
