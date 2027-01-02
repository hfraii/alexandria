# Hinweise für den Audit

> Historisch: Stand 0.2.0. Was seitdem dazukam, steht in `CHANGELOG.md`.

Version 0.2.0, 1. Januar 2027. Dieses Dokument sagt, was behauptet wird, womit man es nachprüft und was nicht stimmt oder fehlt.

## Nachprüfen
```
python -m unittest                          Tests, ohne Netz, nur Standardbibliothek
python -m alexandria.selbsttest             dieselbe Prüfung wie in der App
python werkzeuge/saat_bauen.py              Katalog und feste Kennungen
python werkzeuge/repo_pruefen.py            nach `git init`: Dateien und Historie
python werkzeuge/oberflaeche_pruefen.py     Bedienung in fünf Größen (braucht playwright und Chrome)
```

## Auftrag und Nachweis

| Punkt | Umsetzung | Nachweis | Stand |
|---|---|---|---|
| 1 Sicherung, Probe an Kopie, Rückweg | `migration.py` | `test_migration.py` | erledigt |
| 1 Abwärtskompatibilität | alte Sicherungen und Exporte einlesbar. Programm 0.1.1 öffnet die Migrationssicherung und verweigert die neue Datenbank, ohne sie zu ändern | Einlesen: `test_migration.py`. Altes Programm: einmal von Hand geprüft | erledigt |
| 2 feste Werk-IDs, Korrektur, externe IDs | `werk.uid`, `saat/werk_ids.json`, `fremd_id` | `test_buch.py` | erledigt |
| 2 Dubletten bei Import und Abgleich | `buch.gruppen_neu` | `test_buch.py`, `test_abgleich.py` | erledigt |
| 3 falsche Uhren, Abbrüche, Wiederholung, Löschen gegen Bearbeiten, alte Backups | `abgleich.py`, `buch.py` | `test_abgleich.py`, dazu 360 Zufallsschritte auf drei Geräten | Logik erledigt, **echte Netzverbindung fehlt** |
| 4 angenommene Konsumhistorie | Kenntnisstand „genannt“, Nachfrage statt Annahme | `test_buch.py` | erledigt |
| 4 Synchronfassungen | „wahrscheinlich“ ohne Beleg | `test_buch.py` | Regel erledigt, **die meisten Titel sind weiter unbelegt** |
| 5 Android-Prototyp | `android/`, `selbsttest.py`, `pruefen.py` | Lauf 53172370489: gebaut, drei Starts im Emulator bestanden | im Emulator bewiesen, Start auf echtem Handy bestätigt |
| 6 Repository ohne Persönliches (inzwischen bewusst öffentlich) | `.gitignore`, `repo_pruefen.py`, Hooks, Abläufe | Gegenproben mit eingeschleusten Geheimnissen | geprüft |
| 7 Theatre kostenlos | `PLAN-AUSBAU.md` 5.2 | Seiten aufgerufen | recherchiert, nicht gebaut |
| 8 Agora getrennt | `PLAN-AUSBAU.md` 4.2 | | entworfen, nicht gebaut |

Aus dem ersten Audit lagen nur die beiden in Punkt 4 genannten Themen vor, nicht der vollständige Text.

## Bekannte Schwächen
1. **Startkatalog:** Laufzeiten, Folgenzahlen und Tonspuren stammen überwiegend aus redaktionellem Wissen. Belegt sind sie nur, wo `BELEGE` eine Adresse nennt. Anspruch, Schwere und Bildqualität sind Einschätzungen.
2. **Belege für Tonspuren** sind teils Besetzungslisten deutscher Sprecher. Sie zeigen, dass es eine Fassung gibt, nicht für jede Staffel und nicht beim eigenen Anbieter.
3. **Vergleich bei der Migration** prüft, dass nichts Persönliches fehlt. Werktitel, die Version 1 selbst falsch hatte, erkennt er nicht.
4. **Öffentliches Repository:** Die persönlichen Zuordnungen sind entfernt, die Auswahl der 131 Titel lässt Vorlieben trotzdem ahnen. Der Ausbauplan bleibt wegen persönlicher Ortsbezüge außerhalb des Repositories.
5. **`repo_pruefen.py`** findet Muster und die in `privat/begriffe.txt` genannten Wörter. Auf GitHub fehlt diese Liste, dort greifen nur die Muster. Die Prüfung vor dem Hochladen auf dem eigenen PC ist deshalb die entscheidende.
6. **Verbindung im Heimnetz** zwischen PC und Handybrowser ist weiterhin unverschlüsselt.
7. **Papierkorb:** Gelöschtes wird nie endgültig entfernt. Ein „wirklich vergessen“ fehlt.
8. **Nicht ausgeführt:** `schluessel_erstellen.ps1` und der Bau mit dauerhafter Signatur.

## Wo ein Fehler am teuersten wäre
`buch.bauen`, `buch.gruppen_neu`, `buch._geloescht`, `abgleich.annehmen`, `migration.nach_2`, `sicherung._einsetzen`.
