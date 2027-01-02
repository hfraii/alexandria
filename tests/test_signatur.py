"""Signieren ohne fremde Programme. Gegen Googles Original prüft jeder App-Bau auf GitHub."""
import os, shutil, sys, unittest, zipfile
from tests.hilfe import *


@unittest.skipUnless(shutil.which("openssl"), "openssl fehlt, nur zum Anlegen des Testschlüssels nötig")
class Signatur(unittest.TestCase):
    def test_signieren_pruefen_und_faelschen(self):
        sys.path.insert(0, str(WURZEL / "werkzeuge")); import app_signieren as A; sys.path.pop(0); o = Path(tempfile.mkdtemp())
        try:
            with zipfile.ZipFile(o / "roh.apk", "w") as z: z.writestr("a", os.urandom(2_300_000)); z.writestr("b", "x")
            for k in ("k1", "k2"): A.schluessel(o / k)
            self.assertRaises(SystemExit, A.schluessel, o / "k1"); A.signieren(o / "k1", o / "roh.apk", o / "gut.apk"); f = (o / "k1/fingerabdruck.txt").read_text(); self.assertEqual(A.pruefen(o / "gut.apk", f), f.strip())
            self.assertRaises(SystemExit, A.pruefen, o / "gut.apk", (o / "k2/fingerabdruck.txt").read_text()); self.assertRaises(SystemExit, A.pruefen, o / "roh.apk"); self.assertRaises(SystemExit, A.signieren, o / "k1", o / "gut.apk", o / "x.apk")
            b = bytearray((o / "gut.apk").read_bytes()); self.assertIsNone(zipfile.ZipFile(o / "gut.apk").testzip()); b[77777] ^= 1; (o / "falsch.apk").write_bytes(b); self.assertRaises(SystemExit, A.pruefen, o / "falsch.apk")
            p = shutil.which("openssl"); import subprocess; s = lambda *a, ein=None: subprocess.run([p, *map(str, a)], input=ein, capture_output=True, check=True).stdout
            self.assertEqual(A.oeffentlicher(A.zert(o / "k1"))[0], s("pkey", "-pubin", "-outform", "DER", ein=s("x509", "-in", o / "k1/alexandria-zertifikat.pem", "-pubkey", "-noout")))
        finally: shutil.rmtree(o)


if __name__ == "__main__": unittest.main()
