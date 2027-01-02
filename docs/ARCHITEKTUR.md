# Architektur

## Überblick

```
Browser (PC, Android)
   |  HTTP, JSON
server.py        Adressen, Schutz, Kopplung. Kennt keine Fachlogik
dienst.py        Anwendungslogik, Prüfung aller Eingaben. Kennt kein HTTP
   |-- empfehlung.py      Tore, Punkte, Auswahl, Begründung (ohne Netz)
   |-- rueckmeldung.py    vier Rückmeldungen und ihr Widerruf
   |-- katalogdienst.py   Übernahme aus Quellen, Cover, Hintergrundaufgaben
   |     `-- quellen/     je Quelle eine Datei
   |-- fundus.py          großer Katalog in eigener Datei fundus.db: sammeln, suchen, aufnehmen
   |-- gefuehl.py         Suche nach ausgewählten Eigenschaften
   |-- agora.py           vier getrennte Gesprächswerte
   |-- theater.py         Spielpläne aus RSS, Kinostarts
   |-- termine.py         Erinnerungen, neue Folgen, Kalenderdatei
   |-- sicherung.py       Sichern, Wiederherstellen, Export, Import
   |-- profil.py          Erstbefüllung aus einem Profil, auch ganz ohne
   |-- buch.py            Änderungsbuch: einziger Schreibweg, berechnet alle Ansichten
   |-- abgleich.py        Pakete zwischen Geräten, ohne Netz
   |-- migration.py       sichern, an Kopie umbauen, vergleichen, ersetzen
   `-- db.py              Schema, eine Verbindung mit Schloss
android.py, selbsttest.py   Einstieg und Prüfung in der App
android/         App-Hülle (Java, Chaquopy)
web/             HTML, CSS, JavaScript-Module, ohne Build
saat/            Merkmale und Startkatalog
```

## Datenmodell

`aenderung` ist die Wahrheit, dazu der mitgelieferte Katalog. Fast alle anderen Tabellen sind daraus berechnete Ansichten und lassen sich mit `buch.neu_aufbauen()` jederzeit neu erzeugen. Nur auf dem Gerät leben `empfohlen`, `geraet`, Cover und ein Teil der Einstellungen. Einzelheiten in `ABGLEICH.md`.

| Tabelle | Inhalt |
|---|---|
| `aenderung` | jede Änderung: Gerät, Nummer, Uhr, Ziel, Feld, Wert, Rang, Beleg, ersetzte Vorgänger |
| `gleich` | welche Kennungen dasselbe Werk meinen |
| `werk` | feste `uid` und Sachangaben. `status` (läuft, fertig, abgesetzt) und `ende` (rund, offen) sind getrennt |
| `beleg` | Herkunft und Prüfdatum je Feld |
| `werk_merkmal` | Geschmacksmerkmale eines Werks |
| `eintrag` | alles Persönliche: Stand, Bewertung, Favorit, Fortschritt, Notiz, Neigung und Kenntnisstand laut Profil |
| `verlauf`, `rueckmeldung`, `empfohlen` | Konsumhistorie, Rückmeldungen mit Lage, gezeigte Vorschläge |
| `angebot` | wo etwas läuft, mit Region, Quelle und Datum |
| `termin` | Erinnerungen (seit Version 3) |
| `zuordnung` | unklare Watchlist-Namen und ihre Kandidaten |
| `merkmal`, `aussage` | Startstufen und wörtliche Interviewsätze, nach Selbstauskunft, Hypothese und Vorschlag getrennt |
| `fremd_id`, `einstellung`, `geraet` | Kennungen bei Quellen, Einstellungen, gekoppelte Geräte (nur Hash) |

## Empfehlung

**1. Tore.** Harte Gründe gegen heute: kein Interesse, Kenntnis offen oder schon gesehen (außer Komforttitel, wenn Trost passt), heute ausgesetzt, falsche Art, zu lang, zu anspruchsvoll für leeren Kopf, keine passende Tonspur bei Erschöpfung oder nebenbei.

**2. Punkte.**

| Teil | Gewicht | Grundlage |
|---|---|---|
| Situation | 42 | Energie, Stimmung, gewünschte Wirkung, Zeit |
| Geschmack | 28 | Eigenschaften mal Stärke, verglichen mit dem Durchschnitt der Bibliothek |
| Watchlist | 10 | vorgemerkt |
| Optik | 8 | visuelle Qualität, 1 bis 3 |
| Mittendrin | 6 | schon angefangen |
| Verfügbarkeit | 4 | eigener Anbieter |

Abzüge: abgesetzt mit offenen Fäden, schon gezeigt (8 je Tag, höchstens 40, verblasst alle 28 Tage um die Hälfte), nur Genres bekannt, Tonspur unbestätigt (nebenbei 12, erschöpft 3). Dazu höchstens 3 Punkte tägliche Abwechslung, am selben Tag stabil. Die Reihenfolge Situation, Geschmack, Watchlist folgt dem Vorschlag in der JSON.

**3. Auswahl.** Platz eins nach Punkten, Platz zwei mit Abzug für Ähnlichkeit, Platz drei als Seitenweg: nicht auf der Liste, anders als die ersten beiden, aber höchstens 22 Punkte hinter dem besten Titel.

**4. Lernen** (`lernen.py`). Note = persönlicher Durchschnitt + Eigenschaften + Zufall, geschätzt mit Bayes’scher linearer Regression. Ausgangspunkt ist das Interview. Alle Eigenschaften werden gemeinsam geschätzt. Ein Favorit ohne Note gilt als 9,5, grundsätzliches Desinteresse als 3, beides ohne Einfluss auf den persönlichen Durchschnitt. Nichts davon wird gespeichert. Löschst du eine Bewertung, ist ihre Wirkung weg. Herkunft der Regler: `docs/EMPFEHLUNG-BERICHT.md`.

## Sicherheit

Der PC-Server hört nur auf 127.0.0.1. Die verschlüsselte Leitung zur App (`leitung.py`, siehe `docs/ABGLEICH.md`) öffnet erst mit der ersten Kopplung. Der unverschlüsselte Zugang für Handybrowser startet nur auf Wunsch und verlangt ein Geheimnis aus der Kopplung. Hostnamen werden geprüft, Änderungen brauchen einen eigenen Kopfeintrag, fremde Bilder kommen nur von den Adressen der jeweiligen Quelle. Import, Export, Wiederherstellung und Kopplung gehen nur am PC. Die Verbindung im Heimnetz ist unverschlüsselt.
