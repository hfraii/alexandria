"""Die Versuche in forschung/ rechnen schnell mit numpy. Hier wird geprüft, dass sie dasselbe rechnen wie das Programm. Ohne numpy übersprungen."""
import sys, unittest
from tests.hilfe import WURZEL
try: import numpy as np
except ImportError: np = None


@unittest.skipUnless(np, "numpy fehlt, das Programm selbst braucht es nicht")
class Gleichheit(unittest.TestCase):
    def setUp(self): sys.path.insert(0, str(WURZEL / "forschung"))
    def tearDown(self): sys.path.remove(str(WURZEL / "forschung"))

    def test_versuch_und_programm_rechnen_gleich(self):
        import alt_empfehlung as ALT, teil_a, teil_b
        from alexandria import empfehlung as E, lernen
        self.assertEqual((teil_a.REGLER["tau"], teil_a.REGLER["sigma"], teil_a.REGLER["form"], teil_a.REGLER["mu"], teil_a.REGLER["smu"]), (lernen.TAU, lernen.SIGMA, lernen.FORM, lernen.MITTE, lernen.MITTE_STREUUNG))
        r = np.random.default_rng(1); keys = [f"m{i}" for i in range(20)]; X = np.array([0, .4, .75, 1.])[r.choice(4, (30, 20), p=[.7, .1, .1, .1])]; X[:, 0] = np.maximum(X[:, 0], .4); p = np.round(r.normal(size=20) * .4, 1); y = r.integers(1, 11, 12) * 1.0
        db = teil_b.Speicher(X, keys, None, None, p, np.arange(12), np.arange(12, 30), np.random.default_rng(0)); db.tu("DELETE FROM werk_merkmal")
        for b in range(30):
            for i in np.where(X[b] > 0)[0]: db.tu("INSERT INTO werk_merkmal VALUES(?,?,?)", b, keys[i], float(X[b][i]))
        for b in range(12): db.note(b, y[b])
        lage = E.lage_pruefen({})
        for modul, f in ((ALT, teil_a.alt(X, np.arange(12), y, p)), (E, teil_a.neu(X, np.arange(12), y, p, **teil_a.REGLER, wirksam=True))):
            g = modul.geschmack(db); weite = 2.4 if modul is ALT else E.WEITE; w = {w["id"]: w for w in E.werke_laden(db)}
            mitte = 0 if modul is ALT else f(X).mean()
            np.testing.assert_allclose([modul.geschmack_punkte(w[b], lage, g)[0] for b in range(30)], .5 + .5 * np.tanh((f(X) - mitte) / weite), atol=3e-3)


if __name__ == "__main__": unittest.main()
