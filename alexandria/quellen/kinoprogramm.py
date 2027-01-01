from .basis import Quelle, QuelleFehler


class Kinoprogramm(Quelle):
    schluessel, name, url = "kinoprogramm", "Spielpläne deiner Kinos", "https://www.rssboard.org/rss-specification"
    lizenz = "Je Kino, nur offizielle RSS-Feeds"
    hinweis = "Für das Theatre: ruft die Feeds der Kinos ab, die du selbst einträgst, höchstens alle zwei Stunden. Übertragen wird nichts außer dem Aufruf."
    arten, pause = set(), 1.0

    def feed(self, url: str) -> bytes:
        if not url.startswith("https://"): raise QuelleFehler("Ein Spielplan muss über https:// erreichbar sein.")
        b = self.holen(url, hoechstens=3 * 1024 * 1024)
        if b == b"null": raise QuelleFehler("Der Spielplan ist unter dieser Adresse nicht mehr zu finden.")
        return b
