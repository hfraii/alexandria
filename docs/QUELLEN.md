# Quellen für den großen Katalog

Stand 1. Januar 2027. Ziel sind langfristig mindestens 10.000 erschlossene Werke ohne laufende Kosten und ohne Konto.

## Geprüft

| Quelle | Lizenz und Grenzen | Urteil |
|---|---|---|
| **Wikidata** | CC0. Abfragen höchstens 60 s, dazu 60 s Rechenzeit je Minute, eigene Kennung im User-Agent | **Rückgrat.** Einzige Quelle für alle sechs Medien mit erlaubtem Massenabruf |
| **TVmaze** | CC BY-SA, Nennung. Mindestens 20 Aufrufe je 10 s | Serien im Einzelnen, nächste Folgen. Gesamtliste wäre möglich, bringt aber wenig Neues |
| **AniList** | nur nicht kommerziell, Massenabruf ausdrücklich verboten | nur Einzelabfragen und kleine Trendlisten |
| **TMDB** | kostenlos mit eigenem Schlüssel, nicht kommerziell, Nennung | optional: Kinostarts, Streaming, Trends |
| **Open Library** | frei, Abzüge mehrere GB groß | nur Einzelabfragen |
| **Wikipedia-Abrufzahlen** | CC0, maßvoll und mit Kennung | Agora |
| manami anime-offline-database | Seite von hier nicht erreichbar, Lizenz nicht geprüft | nicht benutzt |

Wikidata zieht auf eine neue Abfragemaschine um. Laut Zeitplan läuft die alte Adresse bis Juni 2027. Alexandria benutzt nur Standard-SPARQL und probiert beide Adressen.

## Aufbau

- **Startkatalog** (`saat/`): von Hand gedeutet, mit Satz, Anspruch, Schwere und Eigenschaften. Reist mit dem Programm.
- **Fundus** (`daten/fundus.db`, `fundus.py`): Jahr, Laufzeit, Genre, Themen, Reihenfolge und externe Kennungen. Enthält nichts Persönliches, steht in keiner Sicherung, lässt sich jederzeit neu laden.
- Ein Fundus-Werk kommt erst durch Auswahl in die Bibliothek. Höchstens 24 Fundstücke nehmen am Seitenweg teil.

Sollmenge: Filme 5000, Serien 2800, Spiele 2600, Bücher 3400, Anime 1500, Manga 1100, zusammen 16.400 vor dem Filtern. Jeder Zeitraum hat einen festen Anteil. Aufgenommen wird, was die meisten Wikipedia-Sprachen hat. Diese Zahl geht nirgends in Empfehlungen ein.

**Auffrischen:** monatlich die neuesten Jahrgänge, wenn „Einmal pro Woche selbst nach Neuem sehen“ an ist, sonst per Knopf.

**Schutz vor stillen Fehlern:** Vor jedem Lauf prüft Alexandria, ob die Klassen bei Wikidata noch so heißen wie erwartet. Zwei verschiedene Laufzeiten heißen: keine Laufzeit. Nach drei Fehlern hintereinander hört sie auf, Fertiges bleibt.

## Nicht geprüft

- **Ein vollständiger Lauf gegen das echte Wikidata.** Einzelne Abfragen sind im Browser geprüft (0,1 bis 0,2 s, alle Klassen stimmen). Lehre daraus: kein UNION mit gemeinsamem VALUES davor, das hängt auf der neuen Maschine. Dauer und Zahl der Werke zeigt der erste Lauf auf dem PC.
- Dasselbe gilt für Abrufzahlen, AniList-Trends, TMDB-Starts und TVmaze-Folgen: nur mit nachgebauten Antworten getestet.
