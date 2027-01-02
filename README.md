# ALEXANDRIA

Deine persönliche Medienbibliothek. Sie läuft auf deinem PC, speichert alles dort und nimmt dir abends die Entscheidung ab.

## Starten

Doppelklick auf **`Alexandria starten.bat`**. Ein schwarzes Fenster geht auf, danach der Browser. Das Fenster bleibt offen, solange du Alexandria nutzt. Zum Beenden schließt du es.

Gebraucht wird nur Python ab Version 3.10, sonst nichts. Findet der Starter keins, bietet er an, eine eigene kleine Kopie in den Ordner `laufzeit` zu laden. Falls Windows beim ersten Mal warnt, liegt das daran, dass die Datei nicht signiert ist.

## Benutzen

- **Halle**: Der Satz beschreibt deine Lage, jedes unterstrichene Wort lässt sich antippen. Abends geht Alexandria davon aus, dass du erschöpft bist. „Entertain Me“ zeigt höchstens drei Vorschläge, „Entscheide für mich“ genau einen.
- **Rückmeldung**: „Heute nicht“ gilt bis 5 Uhr morgens. „Lieber mit Untertiteln, später“ hebt den Titel für einen wachen Abend auf. „Schon gesehen“ hakt ab. „Den schaue ich“ merkt sich nur die Wahl und fragt beim nächsten Mal nach. Nur „Interessiert mich grundsätzlich nicht“ und deine Bewertungen verändern deinen Geschmack.
- **Bibliothek**: alle Titel mit Stand, Bewertung, Fortschritt und Notiz.
- **Kurz klären** (Hinweis in der Bibliothek): bestätigen, was Alexandria nur vermutet. Was kennst du wirklich, was gibt es auf Deutsch, was ist doppelt?
- **Entdecken**: unklare Watchlist-Titel klären, Titel hinzufügen, Neuheiten holen.
- **Geschmack**: was Alexandria über dich annimmt, woher das kommt und wie stark es wirkt. Alles ist änderbar.

## Cover, Streaming und Neuheiten

Am Anfang geht keine einzige Anfrage ins Internet. Unter **Optionen, Online-Quellen** gibst du Quellen einzeln frei. Danach holt „Cover und Angaben jetzt ergänzen“ die Daten.

| Quelle | liefert | Schlüssel |
|---|---|---|
| TMDB | Filme und Serien, Cover, Streaming in Deutschland | kostenlos, nötig |
| TVmaze | Serien, Cover | nein |
| AniList | Anime und Manga, Cover | nein |
| Open Library | Bücher, Cover | nein |
| Wikidata | Filme und Spiele, keine Cover | nein |

Keine dieser Quellen weiß, ob es eine deutsche Tonspur gibt. Das bestätigst du mit einem Klick, oder der Titel bleibt an müden Abenden zurückgestellt.

## Auf dem Android-Handy

Die App läuft auch ohne PC. Sind beide im selben WLAN und Alexandria am PC geöffnet, halten sie sich gegenseitig auf dem neuesten Stand.

1. Die App gibt es bei [GitHub unter Actions](https://github.com/hfraii/alexandria/actions/workflows/android.yml) als `alexandria.zip`. Nach dem Herunterladen Doppelklick auf `Handy-App fertigstellen.bat`. Dann `Alexandria-1.0.0.apk` aufs Handy kopieren und antippen. Android fragt einmal, ob es Apps aus dieser Quelle installieren darf.
2. Am PC: Optionen, „Handy-App koppeln“. Fragt die Windows-Firewall, erlaube private Netzwerke.
3. In der App: Optionen, Code eintippen, „Koppeln“.

Danach geht alles von selbst: beim Öffnen der App, nach Änderungen und sonst alle fünf Minuten, solange die App offen ist. Cover wandern nicht mit, die lädt jedes Gerät selbst. Hast du auf beiden Geräten unabhängig dasselbe geändert, fragt Alexandria unter „Kurz klären“ nach.

Neue Versionen installierst du einfach über die alte. Deine Daten bleiben.

## Deine Daten

Alles liegt in `daten/`: die Datenbank, die Cover und `sicherungen/`. Jeden Tag entsteht automatisch eine Sicherung, auch vor jedem Import, jeder Wiederherstellung und jeder Umstellung auf eine neue Version. Gelöschte Titel liegen im Papierkorb unter Optionen. Alexandria speichert im Projektordner, also auf derselben Festplatte. Gegen einen Plattenschaden hilft nur eine Kopie woanders, zum Beispiel der Export.

Export und Import findest du in den Optionen. Der TMDB-Schlüssel ist nie im Export.

## Wenn etwas klemmt

- **Zurück zur Version davor**: Alexandria beenden, `daten/alexandria.db` beiseitelegen, die Datei aus `daten/sicherungen/` mit der Endung `_migration.db` als `daten/alexandria.db` kopieren und den alten Programmordner benutzen. Was du seit der Umstellung eingetragen hast, fehlt dort.
- **Anschluss belegt**: in der Eingabeaufforderung `"Alexandria starten.bat" --port 8900`.
- **Handy kommt nicht durch**: Viele VPNs und Gast-WLANs sperren das Heimnetz. VPN trennen und noch einmal versuchen. Sonst in der App unter „PC wird nicht gefunden?“ die Adresse des PCs eingeben.
- **Seite sagt „Alexandria antwortet nicht“**: Das Startfenster wurde geschlossen.
