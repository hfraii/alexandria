"""Vokabular der Merkmale: (Schlüssel, Bezeichnung, Gruppe).

Persönliche Stufen stehen nie hier, sondern in der privaten Zuordnungsdatei oder in der Datenbank.
"""
STUFEN = {"zieht_stark": 1.0, "mag": 0.6, "neutral": 0.0, "hypothese": 0.15, "stoert": -0.6, "stoert_stark": -1.0}

MERKMALE = [
    ("sf", "Science-Fiction", "Welt"),
    ("fantasy", "Fantasy", "Welt"),
    ("dark_fantasy", "Dark Fantasy", "Welt"),
    ("politik", "politische Systeme", "Welt"),
    ("alt_geschichte", "alternative Geschichte", "Welt"),
    ("kulturen", "kulturelle Unterschiede", "Welt"),
    ("piraten", "Piraterie", "Welt"),
    ("entdeckung", "Entdeckungen", "Welt"),
    ("technik", "Technik", "Welt"),
    ("magie_kosten", "Magie, die etwas kostet", "Welt"),
    ("konflikt_nah", "große Konflikte durch einzelne Figuren", "Erzählung"),
    ("lore_last", "Lore, die die Handlung verdrängt", "Erzählung"),
    ("action", "unkomplizierte Action", "Genre"),
    ("zombies", "Zombies", "Genre"),
    ("survival", "Survival", "Genre"),
    ("horror", "Horror", "Genre"),
    ("ermittlung", "Ermittlungen", "Genre"),
    ("medizin", "Medizin", "Genre"),
    ("wettkampf", "Wettkämpfe", "Genre"),
    ("leicht", "seichte Unterhaltung", "Genre"),
    ("monumental", "monumentale Bauwerke", "Optik"),
    ("extravagant", "extravagante Gestaltung", "Optik"),
    ("orient_architektur", "orientalische Architektur", "Optik"),
    ("stil", "eigenständiger Stil", "Optik"),
    ("bunt", "viel Buntheit", "Optik"),
    ("naturpanorama", "reine Naturpanoramen", "Optik"),
    ("situationskomik", "Situationskomik", "Humor"),
    ("figuren_reibung", "Reibung gegensätzlicher Figuren", "Humor"),
    ("flacher_humor", "flache Kinderwitze", "Humor"),
    ("provokation", "Provokation als Pointe", "Humor"),
    ("ebenbuertig", "ebenbürtige Figuren", "Beziehungen"),
    ("chemie", "Chemie zwischen Figuren", "Beziehungen"),
    ("romantasy", "Romantasy", "Beziehungen"),
    ("romanze_dominant", "Romanze im Vordergrund", "Beziehungen"),
    ("looten", "Looten und Sammeln", "Spiele"),
    ("diplomatie", "politische Entscheidungen und Diplomatie", "Spiele"),
    ("begleiter", "Begleiter und Beziehungen", "Spiele"),
    ("builds", "Charaktererstellung und Builds", "Spiele"),
    ("konsequenzen", "Konsequenzen ohne Vorwissen", "Spiele"),
    ("epische_musik", "epische Musik", "Musik"),
    ("trist", "triste Welt ohne Gegengewicht", "Ton"),
    ("distanz", "emotionale Distanz", "Ton"),
    ("abstossend", "abstoßende Ästhetik", "Ton"),
    ("verschenkt", "verschenkte Fragen oder Fäden", "Ton"),
    ("komfort", "vertraut und behaglich", "Ton"),
    ("kompetenz", "Kompetenz unter Druck", "Ideen"),
    ("freiheit", "wiedergewonnene Handlungsfreiheit", "Ideen"),
    ("ideologie_verbuendete", "ideologisch getrennte Verbündete", "Ideen"),
    ("kulturmusik", "musikalisch erkennbare Kulturen", "Ideen"),
]

WIRKUNGEN = {"lachen": "Lachen", "abtauchen": "Abtauchen", "spannung": "Spannung", "staunen": "Staunen", "geborgen": "Geborgenheit", "bewegt": "Bewegt werden"}
ARTEN = {"film": "Film", "serie": "Serie", "anime": "Anime", "buch": "Buch", "manga": "Manga", "spiel": "Spiel", "musik": "Musik"}
GRUPPEN = list(dict.fromkeys(x[2] for x in MERKMALE))
