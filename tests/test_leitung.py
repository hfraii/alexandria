"""Die verschlüsselte Leitung mit echten Verbindungen über 127.0.0.1, samt Angreifern und Abbrüchen."""
import base64, json, socket, ssl, subprocess, threading, time, unittest
from unittest import mock
from tests.hilfe import *
from alexandria import abgleich as A, buch as B, leitung as L, sicherung as S
from alexandria.server import Verbund


def freier_port():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


@unittest.skipUnless(L.MOEGLICH, "braucht Python ab 3.13")
class Leitung(unittest.TestCase):
    def setUp(self):
        self.o = Path(tempfile.mkdtemp()); self.pc = Dienst(self.o / "pc", PROFIL); self.handy = Dienst(self.o / "handy", None); self.port = freier_port(); self.wo = f"127.0.0.1:{self.port}"
    def tearDown(self):
        self.pc.leitung.schliessen(); [d.db.schliessen() for d in (self.pc, self.handy)]; shutil.rmtree(self.o)
    def w(self, d, t): return next(x for x in d.werke() if x["titel"] == t)
    def koppeln(self): c = self.pc.leitung.neuer_code(self.port)["code"]; return self.handy.leitung.koppeln(c.lower().replace("-", " "), self.wo, "Testhandy")
    def kopplung(self, d=None): return next(iter((d or self.handy).leitung.kopplungen().items()))

    def test_koppeln_und_beide_richtungen(self):
        s = self.koppeln(); self.assertEqual(s["geraete"][0]["name"], socket.gethostname()[:60]); self.assertTrue(s["geraete"][0]["zuletzt"]); self.assertEqual(self.w(self.handy, "Mindhunter")["neigung"], "positiv")
        self.assertEqual(self.pc.leitung.stand()["geraete"][0]["name"], "Testhandy"); self.assertNotIn(self.kopplung()[1]["schluessel"], json.dumps([s, self.pc.leitung.stand(), self.pc.einstellungen(), self.pc.start()])); self.assertNotIn("kopplungen", self.pc.einstellungen())
        self.handy.werk_aendern(self.w(self.handy, "Andor")["id"], {"bewertung": 9}); self.pc.werk_aendern(self.w(self.pc, "Nimona")["id"], {"bewertung": 7}); self.handy.leitung.abgleichen()
        self.assertEqual((self.w(self.pc, "Andor")["bewertung"], self.w(self.handy, "Nimona")["bewertung"]), (9, 7)); self.assertEqual(B.versionen(self.pc.db), B.versionen(self.handy.db))

    def test_code_gilt_nur_einmal_und_nur_kurz(self):
        c = self.pc.leitung.neuer_code(self.port)["code"]; self.handy.leitung.koppeln(c, self.wo)
        with self.assertRaisesRegex(ValueError, "nicht angenommen"): self.handy.leitung.koppeln(c, self.wo)
        c = self.pc.leitung.neuer_code(self.port)["code"]; self.pc.leitung._code["bis"] = time.monotonic() - 1; self.assertRaises(ValueError, self.handy.leitung.koppeln, c, self.wo)
        for falsch in ("", "ABC", "ABCD-EFGH-JKLM-NPQ0", "x" * 40): self.assertRaisesRegex(ValueError, "16 Zeichen", self.handy.leitung.koppeln, falsch, self.wo)

    def test_raten_wird_gestoppt(self):
        c = self.pc.leitung.neuer_code(self.port)["code"]; self.pc.leitung._code["rest"] = 2
        for _ in range(2): self.assertRaises(ValueError, self.handy.leitung.koppeln, "AAAA-AAAA-AAAA-AAAA", self.wo)
        self.assertRaises(ValueError, self.handy.leitung.koppeln, c, self.wo); self.assertEqual(self.pc.leitung.kopplungen(), {})

    def test_falscher_schluessel_und_getrenntes_handy(self):
        self.koppeln(); i, k = self.kopplung(); self.handy.leitung._merke(i, schluessel=base64.b64encode(b"x" * 32).decode()); self.assertRaisesRegex(ValueError, "lehnt", self.handy.leitung.abgleichen)
        self.handy.leitung._merke(i, schluessel=k["schluessel"]); self.handy.leitung.abgleichen(); self.pc.leitung.neuer_code(self.port); self.pc.leitung.trennen(i); self.assertRaisesRegex(ValueError, "lehnt", self.handy.leitung.abgleichen)

    def test_mit_dem_code_allein_kommt_niemand_an_daten(self):
        c = self.pc.leitung.neuer_code(self.port)["code"]; s = self.handy.leitung._anrufen("127.0.0.1", self.port, "koppeln", L._code_schluessel(L.code_lesen(c)))
        with s: L.senden(s, {"was": "holen", "kennt": {}}); self.assertIn("fehler", L.lesen(s))
        self.assertEqual(self.pc.leitung.kopplungen(), {})

    def test_ohne_schluessel_und_unverschluesselt_geht_nichts(self):
        self.koppeln()
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s:
            L.senden(s, {"was": "holen", "kennt": {}}); s.settimeout(5)
            try: a = s.recv(4096)
            except OSError: a = b""
            self.assertNotIn(b"aenderungen", a)
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s, self.assertRaises(OSError):
            with c.wrap_socket(s) as t: L.senden(t, {"was": "hallo"}); L.lesen(t)

    @unittest.skipUnless(shutil.which("openssl"), "openssl fehlt")
    def test_falscher_pc_mit_zertifikat_wird_abgelehnt(self):
        """Ein Fremder im WLAN gibt sich als PC aus. Er kennt den Schlüssel nicht und zeigt stattdessen ein Zertifikat."""
        self.koppeln(); subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", self.o / "k", "-out", self.o / "c", "-days", "2", "-subj", "/CN=falsch"], check=True, capture_output=True)
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(self.o / "c", self.o / "k"); h = socket.create_server(("127.0.0.1", 0)); gehoert = []
        def falsch():
            r, _ = h.accept()
            try:
                with c.wrap_socket(r, server_side=True) as s: gehoert.append(s.recv(100))
            except OSError: pass
        t = threading.Thread(target=falsch, daemon=True); t.start(); i, _ = self.kopplung(); self.handy.leitung._merke(i, port=h.getsockname()[1]); self.assertRaises(ValueError, self.handy.leitung.abgleichen); t.join(5); h.close()
        self.assertEqual([g for g in gehoert if g], [])

    def test_mitgelesenes_ist_unlesbar(self):
        self.koppeln(); geheim = "Ein Satz, den niemand sehen soll"; self.handy.werk_aendern(self.w(self.handy, "Andor")["id"], {"notiz": geheim}); mit = bytearray(); h = socket.create_server(("127.0.0.1", 0))
        def weiter(a, b):
            try:
                while x := a.recv(65536): mit.extend(x); b.sendall(x)
            except OSError: pass
            finally: b.close()
        def lauscher(): a, _ = h.accept(); b = socket.create_connection(("127.0.0.1", self.port)); threading.Thread(target=weiter, args=(b, a), daemon=True).start(); weiter(a, b)
        threading.Thread(target=lauscher, daemon=True).start(); i, _ = self.kopplung(); self.handy.leitung._merke(i, port=h.getsockname()[1]); self.handy.leitung.abgleichen(); h.close()
        self.assertEqual(self.pc.db.eine("SELECT notiz FROM eintrag WHERE werk_id=?", self.w(self.pc, "Andor")["id"])["notiz"], geheim)
        self.assertGreater(len(mit), 500); self.assertNotIn(geheim.encode(), bytes(mit)); self.assertNotIn(b"aenderungen", bytes(mit))

    def test_abbruch_mitten_im_abgleich(self):
        """Nach jedem Häppchen reißt die Leitung ab. Am Ende fehlt nichts und nichts ist doppelt."""
        self.koppeln(); L_ = self.handy.leitung
        for n, w in enumerate(self.handy.werke()[:30]): self.handy.werk_aendern(w["id"], {"bewertung": n % 10 + 1})
        echt, zahl = A.paket, [0]
        def klein(db, kennt, h=0):
            zahl[0] += 1
            if zahl[0] % 3 == 0: raise ConnectionError("weg")
            return echt(db, kennt, 7)
        with mock.patch.object(A, "paket", klein):
            for _ in range(60):
                try: L_.abgleichen(); break
                except ValueError as f: self.assertIn("abgerissen", str(f))
        L_.abgleichen(); self.assertEqual(B.versionen(self.pc.db), B.versionen(self.handy.db)); self.assertEqual([x["bewertung"] for x in self.pc.werke()].count(5), [x["bewertung"] for x in self.handy.werke()].count(5))

    def test_pc_aus_und_neue_adresse(self):
        self.koppeln(); self.pc.leitung.schliessen(); i, k = self.kopplung()
        with self.assertRaisesRegex(ValueError, "nicht erreichbar"): self.handy.leitung.abgleichen()
        self.handy.werk_aendern(self.w(self.handy, "Andor")["id"], {"bewertung": 6}); self.pc.leitung.oeffnen(self.port); self.handy.leitung._merke(i, adresse="127.0.0.9")
        with mock.patch.object(self.handy.leitung, "_suchen", lambda port: ["127.0.0.1"]), mock.patch.object(socket, "create_connection", lambda a, timeout=None, _e=socket.create_connection: _e(a, timeout=timeout) if a[0] == "127.0.0.1" else (_ for _ in ()).throw(TimeoutError())): self.handy.leitung.abgleichen()
        self.assertEqual(self.w(self.pc, "Andor")["bewertung"], 6); self.assertEqual(self.kopplung()[1]["adresse"], "127.0.0.1")

    def test_nur_heimnetz(self):
        for a, ja in (("192.168.1.4", 1), ("10.0.0.2", 1), ("172.20.1.1", 1), ("127.0.0.1", 1), ("8.8.8.8", 0), ("100.64.0.3", 0), ("172.32.0.1", 0), ("x", 0), ("::1", 1), ("fe80::1", 0)): self.assertEqual(L.im_heimnetz(a), bool(ja), a)
        self.assertRaisesRegex(ValueError, "Heimnetz", self.handy.leitung.koppeln, "A" * 16, "8.8.8.8")

    def test_verschiedene_versionen(self):
        self.koppeln()
        with mock.patch.object(L, "SCHEMA_VERSION", 99), self.assertRaises(ValueError): self.handy.leitung._frage(self.handy.leitung._anrufen("127.0.0.1", self.port, self.kopplung()[0], base64.b64decode(self.kopplung()[1]["schluessel"])), was="hallo", format=A.VERSION, schema=3)

    def test_kopplung_bleibt_bei_wiederherstellung_und_fehlt_im_export(self):
        self.koppeln(); k = self.kopplung()[1]["schluessel"]; self.assertNotIn(k, json.dumps(S.exportieren(self.pc.db))); self.assertNotIn(k, json.dumps(S.exportieren(self.handy.db))); self.assertNotIn(k, json.dumps(A.paket(self.pc.db, {}, 99999)))
        n = S.sichern(self.pc.db, self.pc.sicherungen).name; self.pc.werk_aendern(self.w(self.pc, "Andor")["id"], {"bewertung": 2}); self.handy.leitung.abgleichen(); S.zurueck(self.pc.db, self.pc.sicherungen, n); self.assertIsNone(self.w(self.pc, "Andor")["bewertung"])
        self.handy.leitung.abgleichen(); self.assertEqual(self.w(self.pc, "Andor")["bewertung"], 2); self.assertEqual(B.versionen(self.pc.db), B.versionen(self.handy.db))

    def test_ueber_die_oberflaeche(self):
        """Dieselben Wege, die die Seiten benutzen. Nach einem Neustart nimmt der PC von selbst wieder ab."""
        v = Verbund(self.pc, self.port - L.ABSTAND) if self.port > 1026 else self.skipTest("Anschluss"); wege = {(m, p.pattern): f for m, p, f, _ in __import__("alexandria.server", fromlist=["x"]).WEGE}
        ruf = lambda m, p, d, k={}, t=(): wege[m, rf"^/api/{p}$"](d, t, k, v.pc)
        try:
            c = ruf("POST", "abgleich/code", self.pc); ruf("POST", "abgleich/koppeln", self.handy, {"code": c["code"], "adresse": self.wo}); self.assertEqual(len(ruf("GET", "abgleich", self.pc)["geraete"]), 1)
            self.pc.leitung.schliessen(); v.pc.server_close(); v = Verbund(self.pc, self.port - L.ABSTAND); self.assertTrue(self.pc.leitung.stand()["wartet"]); self.assertEqual(ruf("POST", "abgleich", self.handy)["fehler"], None)
            ruf("DELETE", "abgleich/(k[0-9a-f]{16})", self.pc, t=(self.kopplung()[0],)); self.assertFalse(self.pc.leitung.stand()["wartet"])
        finally: v.pc.server_close()

    def test_dauerlauf_schickt_aenderungen_von_selbst(self):
        self.koppeln(); threading.Thread(target=self.handy.leitung.dauerlauf, daemon=True).start(); time.sleep(.5); self.handy.werk_aendern(self.w(self.handy, "Andor")["id"], {"bewertung": 8}); self.handy.leitung.anstossen()
        for _ in range(60):
            if self.w(self.pc, "Andor")["bewertung"] == 8: break
            time.sleep(.2)
        self.assertEqual(self.w(self.pc, "Andor")["bewertung"], 8); self.handy.leitung.trennen(self.kopplung()[0])


if __name__ == "__main__": unittest.main()
