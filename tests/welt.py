"""Eine kleine erfundene Wikidata-Welt für Tests: beantwortet dieselben Fragen wie die echte Quelle, ohne Netz."""
import random
from alexandria.quellen.basis import QuelleFehler
from alexandria.quellen.wikidata import Wikidata

GENRES = {"Q1001": ("science fiction film", "Science-Fiction-Film"), "Q1002": ("fantasy literature", "Fantasyliteratur"), "Q1003": ("crime novel", "Kriminalroman"), "Q1004": ("black comedy", "Schwarze Komödie"), "Q1005": ("war film", "Kriegsfilm"),
          "Q1006": ("hentai", "Hentai"), "Q1007": ("dystopian fiction", "Dystopie"), "Q1008": ("drama film", "Filmdrama"), "Q1009": ("poetry", "Lyrik"), "Q1010": ("artificial intelligence", "künstliche Intelligenz"), "Q1011": ("romance film", "Liebesfilm"), "Q8261": ("novel", "Roman")}
SPRACHEN = {"Q1860": ("English", "Englisch", "en"), "Q5287": ("Japanese", "Japanisch", "ja"), "Q188": ("German", "Deutsch", "de")}
ERSTE = {"anime": "Q63952888", "manga": "Q21198342", "spiel": "Q7889", "serie": "Q5398426", "film": "Q11424", "buch": "Q7725634"}


class Welt(Wikidata):
    """`werke`: qid -> Rohwerte wie aus angaben(), dazu art und sitelinks."""
    pause = 0
    def __init__(self, werke): super().__init__(); self.werke, self.fragen, self.faellt_aus, self.umbenannt = werke, [], set(), set()
    def atem(self, s): pass
    def klassen(self, erwartet): self.fragen.append("klassen"); return set(erwartet) - self.umbenannt
    def kennungen(self, klassen, von, bis, sprachen, hoechstens):
        self.fragen.append((klassen[0], von, bis))
        if von in self.faellt_aus: raise QuelleFehler("Wikidata ist nicht erreichbar.")
        l = [(w["links"], q) for q, w in self.werke.items() if ERSTE[w["art"]] in klassen and von <= int(w["datum"][0][:4]) < bis and w["links"] >= sprachen]
        return [q for _, q in sorted(l, key=lambda t: (-t[0], t[1]))][:hoechstens]
    def angaben(self, ids): return {i: self.werke[i] for i in ids}
    def begriffe(self, ids): return {i: {"en": GENRES[i][0], "de": GENRES[i][1]} if i in GENRES else {"en": SPRACHEN[i][0], "de": SPRACHEN[i][1], "code": SPRACHEN[i][2]} for i in ids if i in GENRES or i in SPRACHEN}


def werk(art, de, jahr, *genres, links=40, **mehr):
    return {"art": art, "de": de, "datum": [f"{jahr}-05-01T00:00:00Z"], "genre": list(genres), "links": links, "fremd": [], "form": ["Q8261"] if art == "buch" else [], **mehr}


def gross(n=12000, same=7):
    """Viele zufällige Werke, gleichmäßig über Arten und Jahre, für Mengen- und Zeitmessungen."""
    z, aus = random.Random(same), {}; arten = ["film"] * 4 + ["serie"] * 2 + ["spiel"] * 2 + ["buch"] * 2 + ["anime", "manga"]; g = [k for k in GENRES if k not in ("Q1006", "Q1009", "Q8261")]
    for i in range(n):
        a = arten[i % len(arten)]
        aus[f"Q{500000 + i}"] = werk(a, f"Erfundenes Werk {i}", z.randint(1960 if a in ("anime", "manga") else 1976, 2026), *z.sample(g, z.randint(1, 4)), links=z.randint(12, 90), sprache=[z.choice(list(SPRACHEN))], minuten=[str(z.randint(20, 180))])
    return aus
