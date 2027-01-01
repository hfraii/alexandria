# Android-App

**Stand 1. Januar 2027:** Die Probefassung ist gebaut und hat im Emulator (Android 15, x86_64) alle Prüfungen bestanden: mit Netz, im Flugmodus und nach einem Neustart des Geräts. [Protokoll](https://github.com/hfraii/alexandria/actions/runs/53172370489). Auf einem echten Handy startet sie und zeigt die Halle. **Dort noch nicht geprüft:** Offlinebetrieb, Import und Neustart.

## Aufbau
`MainActivity.java` startet `alexandria.android.starten()` im selben Prozess und zeigt die vorhandene Oberfläche in einer WebView. Der Kern hört nur auf 127.0.0.1 und verlangt ein Geheimnis, das bei jedem Start neu entsteht. Andere Apps auf dem Handy bekommen „Kein Zugang“.

- Android ab 7, nur 64 Bit, Python 3.13, Chaquopy 17.2.0, Android-Gradle-Plugin 8.13.0, Gradle 8.13
- Unverschlüsselt ist nur die Verbindung mit sich selbst erlaubt.
- Keine Sicherung in ein Google-Konto
- In die App kommt nur, was in `app/build.gradle` ausdrücklich aufgezählt ist. Dein Profil ist nicht dabei. Es kommt später per Import oder Abgleich aufs Handy.

## Was der Emulator-Test beweisen muss
`android/pruefen.py` startet die Probefassung dreimal: mit Netz, im Flugmodus nach hartem Beenden, nach einem Neustart des Geräts.

| Frage | Prüfung |
|---|---|
| SQLite | schreiben mit vier Fäden, Sicherung, Wiederherstellung, Export und Import, Integrität |
| Lokale Verbindung | Seite, Skript und Bild über 127.0.0.1, ohne Geheimnis abgelehnt |
| WebView | Knopf, Lagesatz, Bild und die bewegte Halle sind wirklich da |
| Offline | zweiter Lauf, der Flugmodus wird vorher mit einem Ping geprüft |
| Neustart | Zähler steht auf 1, 2, 3, die Notiz vom letzten Start ist da, die Gerätekennung gleich |
| Kernlogik | Empfehlung mit Zeitmessung, Abgleich zweier Bestände |

Nicht abgedeckt: Verhalten deines Handymodells, Akkuregeln des Herstellers, echte Online-Quellen. Das zeigt erst die Probe auf deinem Gerät.

Die Probefassung trägt bei jedem Bau einen anderen Wegwerfschlüssel. Eine neue lässt sich nicht über die alte installieren, sie muss vorher deinstalliert werden, und dabei gehen ihre Daten verloren. Deshalb ist sie nur zum Ausprobieren.

## Signaturschlüssel
Er beweist Android, dass eine neue Version vom selben Absender kommt. Geht er verloren, lässt sich die App nur noch neu installieren. Exportiere dann vorher deine Daten.

1. In PowerShell im Projektordner: `powershell -ExecutionPolicy Bypass -File werkzeuge\schluessel_erstellen.ps1`
2. Das Passwort denkst du dir aus und speicherst es im Passwortmanager. Nie in den Chat, auch nicht an Claude.
3. Die Datei `alexandria.p12` liegt danach in `Alexandria-Schluessel` in deinem Benutzerordner. Kopie auf einen USB-Stick.
4. Bei GitHub unter Settings, Secrets and variables, Actions: als *Secret* `ALEXANDRIA_SCHLUESSEL_BASE64` und `ALEXANDRIA_PASSWORT`, als *Variable* `ALEXANDRIA_FINGERABDRUCK`.

GitHub zeigt Secrets nicht wieder an, der Bau löscht die Datei danach. Er vergleicht außerdem den Fingerabdruck und bricht bei einem falschen Schlüssel ab. Das Skript ist noch nicht auf einem Windows-PC gelaufen.

## Ablauf, sobald du freigibst
1. GitHub in den Claude-Einstellungen verbinden (nur du)
2. Repository anlegen
3. `werkzeuge/repo_pruefen.py` über Dateien und Historie, dann ein einziger Erst-Commit mit neutralem Absender
4. Android, „Run workflow“, `probe`. Ergebnis: App-Datei, Prüfbericht, Bildschirmfotos
5. Probe auf deinem Handy. Sie heißt „Alexandria Probe“ und steht neben der späteren echten App.
6. Erst danach der dauerhafte Schlüssel und `fertig`

**Öffentlich:** Das Repository ist bewusst öffentlich. Quelltext, Bauprotokolle und gebaute App-Dateien kann jeder ansehen. Deshalb gehört nichts Persönliches hinein, auch nicht in Fehlermeldungen oder Commit-Texte. Fremde Vorschläge (Pull Requests) lösen keinen Bau aus und kommen nicht an die Secrets.

**Kosten:** keine. Ein voller Lauf dauert geschätzt 15 bis 25 Minuten.
