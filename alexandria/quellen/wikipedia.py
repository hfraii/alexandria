from datetime import date, timedelta
from urllib.parse import quote
from .basis import Quelle, QuelleFehler, WIKIMEDIA


class Wikipedia(Quelle):
    kontakt = WIKIMEDIA
    schluessel, name, url = "wikipedia", "Wikipedia-Abrufzahlen", "https://doc.wikimedia.org/analytics-api/"
    lizenz = "CC0, gemeinfrei"
    hinweis = "Für die Agora: welche Artikel täglich am meisten gelesen werden. Alexandria holt die allgemeine Bestenliste und fragt nur zu Titeln nach, die dort stehen. Kein Schlüssel nötig."
    arten, pause = set(), .35
    api = "https://wikimedia.org/api/rest_v1/metrics/pageviews"

    def top(self, sprache: str, tag: date) -> dict | None:
        """Die 1000 meistgelesenen Artikel eines Tages. None, wenn der Tag noch nicht ausgewertet ist."""
        d = self.json(f"{self.api}/top/{sprache}.wikipedia/all-access/{tag:%Y/%m/%d}")
        try: return {a["article"].replace("_", " "): a["views"] for a in d["items"][0]["articles"]} if d else None
        except (KeyError, IndexError, TypeError) as f: raise QuelleFehler("Wikipedia liefert unlesbare Abrufzahlen.") from f

    def verlauf(self, sprache: str, artikel: str, bis: date, tage=97) -> dict:
        """Abrufe je Tag, ohne Suchmaschinen und Programme (agent=user)."""
        von = bis - timedelta(days=tage - 1)
        d = self.json(f"{self.api}/per-article/{sprache}.wikipedia/all-access/user/{quote(artikel.replace(' ', '_'), safe='')}/daily/{von:%Y%m%d}00/{bis:%Y%m%d}00") or {}
        return {f"{x['timestamp'][:4]}-{x['timestamp'][4:6]}-{x['timestamp'][6:8]}": x["views"] for x in d.get("items", [])}
