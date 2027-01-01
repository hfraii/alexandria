import shutil, sys, tempfile, unittest
from datetime import datetime
from pathlib import Path
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from alexandria import empfehlung as E
from alexandria.dienst import Dienst
PROFIL = WURZEL / "tests" / "daten" / "Alexandria_Test_v1.json"
ABEND = datetime.now().replace(hour=20, minute=0)


class Fall(unittest.TestCase):
    profil = PROFIL
    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp()); self.d = Dienst(self.ordner / "daten", self.profil); self.db = self.d.db
    def tearDown(self): self.d.fund.schliessen(); self.db.schliessen(); shutil.rmtree(self.ordner)
    def id(self, titel): return self.db.eine("SELECT id FROM werk WHERE titel=?", titel)["id"]
    def lade(self, titel, wann=None): return next(w for w in E.werke_laden(self.db, wann) if w["titel"] == titel)
    def tor(self, titel, **lage): return E.tor(self.lade(titel), E.lage_pruefen(lage), self.db.einstellungen(), ABEND)
    def punkte(self, titel, **lage): return E.bewerten(self.lade(titel), E.lage_pruefen(lage), E.geschmack(self.db), self.db.einstellungen(), ABEND)
