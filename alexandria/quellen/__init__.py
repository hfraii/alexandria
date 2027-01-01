"""Online-Quellen. Ohne ausdrückliche Zustimmung pro Quelle geht keine einzige Anfrage hinaus.

Neue Quelle: Klasse von basis.Quelle ableiten und unten eintragen.
Übertragen werden nur Titel, Kennung, Datum, Region oder Saison, niemals Profil, Bewertungen oder Verlauf.
"""
from .anilist import AniList
from .basis import Quelle, QuelleFehler
from .kinoprogramm import Kinoprogramm
from .openlibrary import OpenLibrary
from .tmdb import TMDB
from .tvmaze import TVmaze
from .wikidata import Wikidata
from .wikipedia import Wikipedia

ALLE: dict[str, type[Quelle]] = {q.schluessel: q for q in (Wikidata, TMDB, TVmaze, AniList, OpenLibrary, Wikipedia, Kinoprogramm)}
_offen: dict[tuple, Quelle] = {}


def erlaubte(db, art: str | None = None) -> list[Quelle]:
    ja, aus = db.hole("quellen_erlaubt"), []
    for k, klasse in ALLE.items():
        if k not in ja or (art and art not in klasse.arten): continue
        zugang = db.hole("tmdb_schluessel") if k == "tmdb" else None
        if klasse.braucht_schluessel and not zugang: continue
        aus.append(_offen.setdefault((k, zugang), klasse(zugang)))  # dieselbe Instanz, damit das Tempolimit gilt
    return aus


def quelle(db, k: str) -> Quelle:
    for q in erlaubte(db):
        if q.schluessel == k: return q
    raise QuelleFehler("Diese Quelle ist nicht freigegeben.")
