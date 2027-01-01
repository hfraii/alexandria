# Fahrplan

Der große Ausbau (Handy ohne PC, Agora, Theatre) steht in `docs/PLAN-AUSBAU.md`. Fundament seit 0.2, App läuft auf dem Handy, Agora und Theatre begonnen mit 0.4. Als Nächstes: Abgleich im Heimnetz, Teilen, Benachrichtigungen in der App. Die Punkte hier laufen daneben.

## Offen, in dieser Reihenfolge

0. **Erster echter Lauf von 0.4.** Großen Katalog, Agora und Spielplan auf dem PC laden. Danach prüfen: Dauer, Zahl der Werke, Fehlzuordnungen von Genres, Grenzwerte der Agora. Details in `docs/QUELLEN.md` und `docs/AGORA.md`.
1. **Online-Quellen.** Im Betrieb auf dem PC haben Ergänzung und Entdecken schon echte Daten geholt. Automatisch getestet wird weiter nur mit nachgebauten Antworten.
2. **Startkatalog gegenprüfen.** 347 Werke. Eigenschaften, Jahre, Laufzeiten, Folgenzahlen und Synchronfassungen stammen größtenteils aus redaktionellem Wissen und sind so gekennzeichnet. Der Abgleich aus Punkt 1 ersetzt sie, außer bei Tonspuren.
3. **Tonspuren.** Keine freie Quelle mit erlaubter Nutzung gefunden. Acht Titel sind belegt, der Rest wartet unter „Kurz klären“.
4. **Optionale zweite Sicherung** auf ein anderes Laufwerk.

## Danach

- Spiele: IGDB oder RAWG als Quelle mit Covern (beide brauchen einen Schlüssel)
- Hypothesen auswerten, sobald genug Bewertungen da sind (etwa 30)
- Musik ausbauen, zum Beispiel passende Stücke zum Spielen oder Spazieren
- Lokale KI (Ollama) als Zusatz für freie Texteingabe, abschaltbar

## Bewusst nicht

- Nutzerkonten, Cloud, Telemetrie
- Auslesen von Netflix-, JustWatch- oder Synchronkartei-Seiten, weil deren Bedingungen das nicht erlauben oder unklar sind
