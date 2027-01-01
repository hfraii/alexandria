"""Echte Bewertungen für die Prüfung: goodbooks-10k (Zygmunt Zając, CC BY-SA 4.0). Bleibt außerhalb des Repositorys.

python forschung/daten.py <ordner>   lädt die vier Dateien und baut daraus daten.npz
Schlagworte der Leser werden auf das Vokabular von Alexandria abgebildet: dieselben REGELN wie im Programm plus die Liste ZUSATZ.
So sieht der Algorithmus bei einem Buch dieselbe Art von Angaben wie in Alexandria: wenige Eigenschaften mit Stärke 1 bis 3.
"""
import csv, hashlib, re, sys, urllib.request
from pathlib import Path
import numpy as np
W = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(W))
from saat.merkmale import MERKMALE, REGELN
BASIS = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/"
DATEIEN = ("ratings.csv", "books.csv", "book_tags.csv", "tags.csv")
# Schlagwort -> Eigenschaft. Geschrieben, bevor irgendeine Bewertung angesehen wurde
ZUSATZ = [(r"dystop", "dystopie"), (r"post-?apoc", "postapokalypse"), (r"fantasy", "fantasy"), (r"dark-fantasy|grimdark", "dark_fantasy"), (r"urban-fantasy|paranormal|magical-realism|vampire|werewol", "urban_fantasy"), (r"sci-?fi|science-fiction", "sf"), (r"space", "weltraum"), (r"cyberpunk", "cyberpunk"),
    (r"histor", "historisch"), (r"mytholog|folklore|fairy", "mythologie"), (r"^war$|world-war|ww2|wwii|military", "krieg"), (r"politic", "politik"), (r"colonial|slavery|civil-rights", "kolonial"), (r"horror", "horror"), (r"gothic", "gotisch"), (r"zombie", "zombies"), (r"surviv", "survival"),
    (r"myster|detective|crime|whodun", "ermittlung"), (r"suspense|thriller", "beklemmung"), (r"espionage|spy", "intrigen"), (r"medic", "medizin"), (r"sport", "wettkampf"), (r"adventure", "entdeckung"), (r"travel|road-trip|journey", "reise"), (r"romance|chick-lit|love-stor", "romanze_dominant"), (r"famil", "familie"), (r"friendship", "freundschaft"),
    (r"coming-of-age|identity", "identitaet"), (r"philosoph", "philosophie"), (r"satire", "satire"), (r"humou?r|funny|comedy", "leicht"), (r"dark-humou?r|black-humou?r", "humor_schwarz"), (r"absurd|surreal", "humor_absurd"), (r"religio|christian|faith|spiritual", "glaube"), (r"grief|death|dying", "trauer"), (r"femini|strong-female|women", "starke_frauen"), (r"nature|environment|animals", "natur"),
    (r"robot|artificial-int|android", "kuenstliche_wesen"), (r"classic", "langsam"), (r"short-stor|slice-of", "alltag"), (r"sad|heartbreak|tear", "erschuetternd"), (r"inspir|hope|uplift", "hoffnung"), (r"magic", "weltenbau"), (r"graphic-novel|manga|comic", "stil"), (r"poverty|social-class|classism|working-class|social-justice|social-issues", "klassen"), (r"memoir|biograph", "medien_macht"), (r"psycholog", "moral_grau"), (r"cozy|comfort", "komfort"), (r"^pirates?$", "piraten"), (r"technolog|technothriller", "technik")]
NICHT = re.compile(r"read|own|favou?rit|library|kindle|audio|ebook|e-book|shelf|book|wish|list|buy|star|\b(19|20)\d\d\b|series|default|finish|abandon|dnf|review|club|adult|young|teen|child|kids|ya$|fiction$|novel")


def laden(o: Path):
    o.mkdir(parents=True, exist_ok=True)
    for d in DATEIEN:
        if not (o / d).exists(): urllib.request.urlretrieve(BASIS + d, o / d)
        print(d, hashlib.sha256((o / d).read_bytes()).hexdigest())


def bauen(o: Path):
    lies = lambda d: csv.DictReader(open(o / d, encoding="utf-8"))
    tags = {r["tag_id"]: r["tag_name"] for r in lies("tags.csv")}; buecher = {r["goodreads_book_id"]: int(r["book_id"]) - 1 for r in lies("books.csv")}; n = len(buecher)
    keys = [m[0] for m in MERKMALE]; pos = {k: i for i, k in enumerate(keys)}; roh = np.zeros((n, len(keys))); frei = {}
    for r in lies("book_tags.csv"):
        b, name, z = buecher[r["goodreads_book_id"]], tags[r["tag_id"]], max(0, int(r["count"])); treffer = set()
        for m, k in ZUSATZ:
            if re.search(m, name): treffer.add(k)
        for m, ks in REGELN:
            if re.search(m, name.replace("-", " "), re.I): treffer |= set(ks) - ({"piraten"} if "pirated" in name else set())
        for k in treffer: roh[b, pos[k]] += z
        if not NICHT.search(name) and re.fullmatch(r"[a-z][a-z-]{2,30}", name): frei.setdefault(name, {})[b] = z
    # Stärke aus dem Anteil am stärksten Schlagwort des Buchs: prägend, deutlich, schwingt mit
    anteil = roh / np.maximum(roh.max(1, keepdims=True), 1); stufe = np.select([anteil >= .5, anteil >= .15, anteil >= .04], [3, 2, 1], 0).astype(np.int8)
    auto = sorted(frei, key=lambda t: -len(frei[t]))[:200]; F = np.zeros((n, len(auto)), np.float32)      # zweite, unabhängige Merkmalsmenge ohne mein Zutun
    for j, t in enumerate(auto):
        for b, z in frei[t].items(): F[b, j] = np.log1p(z)
    F /= np.maximum(F.max(1, keepdims=True), 1e-9)
    R = np.loadtxt(o / "ratings.csv", delimiter=",", skiprows=1, dtype=np.int32); R[:, :2] -= 1; R = R[np.argsort(R[:, 0], kind="stable")]
    np.savez_compressed(o / "daten.npz", stufe=stufe, auto=F, R=R, keys=np.array(keys), autonamen=np.array(auto), jahr=np.array([float(r["original_publication_year"] or 0) for r in lies("books.csv")]), titel=np.array([r["title"] for r in lies("books.csv")]), autor=np.array([r["authors"].split(",")[0] for r in lies("books.csv")]))
    print("Bücher", n, "Bewertungen", len(R), "Nutzer", R[:, 0].max() + 1, "Eigenschaften je Buch", round((stufe > 0).sum(1).mean(), 2), "belegt", int((stufe > 0).any(0).sum())); print("Mittel", R[:, 2].mean(), "Verteilung", np.bincount(R[:, 2])[1:] / len(R))
    print(auto[:60])


if __name__ == "__main__": o = Path(sys.argv[1]); laden(o); bauen(o)
