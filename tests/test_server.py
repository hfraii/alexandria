import http.client, json, socket, threading, unittest
from tests.hilfe import *
from alexandria.server import Verbund


class Server(Fall):
    def setUp(self):
        super().setUp(); self.v = Verbund(self.d, 0); self.v.port = self.v.pc.server_address[1]; threading.Thread(target=self.v.pc.serve_forever, daemon=True).start()
    def tearDown(self): self.v.fern_schalten(False); self.v.pc.shutdown(); self.v.pc.server_close(); super().tearDown()
    def frage(self, m, pfad, d=None, port=None, **k):
        c = http.client.HTTPConnection("127.0.0.1", port or self.v.port, timeout=10); c.request(m, pfad, json.dumps(d) if d is not None else None, {"X-Alexandria": "1", **{a.replace("_", "-"): b for a, b in k.items()}})
        a = c.getresponse(); b = a.read(); c.close()
        try: b = json.loads(b)
        except ValueError: pass
        return a.status, b, a

    def test_wege(self):
        for p in ("start", "werke", "geschmack", "einstellungen", "zuordnung", "sicherungen", "aufgabe", "handy", "export"): self.assertEqual(self.frage("GET", "/api/" + p)[0], 200, p)
        self.assertEqual(len(self.frage("POST", "/api/empfehlen", {"lage": {}})[1]["vorschlaege"]), 3); self.assertEqual(self.frage("GET", "/")[0], 200); self.assertEqual(self.frage("GET", "/api/werke/99999")[0], 404)
        s, r, _ = self.frage("POST", "/api/werke", {"titel": "Mein Film", "art": "film"}); self.assertEqual(s, 200); self.assertEqual(self.frage("POST", "/api/werke", {"titel": "mein film", "art": "film"})[0], 400)
        self.assertEqual(self.frage("DELETE", f"/api/werke/{r['id']}")[0], 200)

    def test_schutz(self):
        self.assertEqual(self.frage("GET", "/api/start", Host="boese.example")[0], 403); self.assertEqual(self.frage("POST", "/api/empfehlen", {}, X_Alexandria="0")[0], 403)
        for p in ("/../alexandria/db.py", "/%2e%2e/tests/daten/Alexandria_Test_v1.json", "/cover/..%2falexandria.db"): self.assertEqual(self.frage("GET", p)[0], 404, p)
        c = http.client.HTTPConnection("127.0.0.1", self.v.port); c.request("POST", "/api/empfehlen", "kein json", {"X-Alexandria": "1"}); self.assertEqual(c.getresponse().status, 400); c.close()

    def test_handy_nur_nach_kopplung(self):
        self.d.adressen = lambda: ["127.0.0.1"]
        with socket.socket() as s: s.bind(("0.0.0.0", 0)); s.listen(); self.v.port = s.getsockname()[1] - 1; self.assertRaisesRegex(ValueError, "belegt", self.v.fern_schalten, True)
        self.v.fern_schalten(True); p = self.d.fern_port
        self.assertEqual(self.frage("GET", "/api/start", port=p)[0], 401); self.assertEqual(self.frage("GET", "/", port=p)[0], 200)
        k = self.d.koppel_code(); self.assertTrue(k["qr"].startswith("data:image/svg+xml;base64,")); code = k["link"].rsplit("/", 1)[1]
        self.assertEqual(self.frage("POST", "/api/koppeln", {"code": "falsch"}, port=p)[0], 403)
        s, _, a = self.frage("POST", "/api/koppeln", {"code": code, "name": "Handy"}, port=p); self.assertEqual(s, 200); cookie = a.headers["Set-Cookie"].split(";")[0]; self.assertIn("HttpOnly", a.headers["Set-Cookie"])
        self.assertEqual(self.frage("POST", "/api/koppeln", {"code": code}, port=p)[0], 403)
        self.assertTrue(self.frage("GET", "/api/start", port=p, Cookie=cookie)[1]["fern"]); self.assertEqual(self.frage("GET", "/api/export", port=p, Cookie=cookie)[0], 403)
        self.assertNotIn(cookie.split("=")[1], str(self.db.alle("SELECT * FROM geraet"))); self.d.geraet_weg(1); self.assertEqual(self.frage("GET", "/api/start", port=p, Cookie=cookie)[0], 401)

    def test_gleichzeitig(self):
        f = []
        def t(i):
            for _ in range(15):
                if self.frage("PATCH", f"/api/werke/{i}", {"bewertung": 7})[0] != 200 or self.frage("POST", "/api/empfehlen", {"lage": {}})[0] != 200: f.append(i)
        ts = [threading.Thread(target=t, args=(i,)) for i in range(1, 7)]; [x.start() for x in ts]; [x.join() for x in ts]; self.assertEqual(f, [])


if __name__ == "__main__": unittest.main()
