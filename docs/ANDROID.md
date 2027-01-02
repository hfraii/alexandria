# Android-App

**Stand 1.0.0:** dauerhaft signiert und aktualisierbar. Im Emulator (Android 15) geprüft sind Kern, Oberfläche, Flugmodus, Neustart, Abgleich mit einem echten PC-Programm und Aktualisierung mit Datenerhalt.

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

| Abgleich | koppeln, in beide Richtungen ändern, PC aus, PC wieder an. Der PC wird im WLAN selbst gefunden |
| Aktualisierung | fertige App signiert installieren, neuere darüber, Daten noch da. Ein fremder Schlüssel wird abgewiesen |

Die Probefassung („Alexandria Probe“) ist nur zum Testen und steht neben der echten App. Sie kann weg.

## Signaturschlüssel
Er beweist Android, dass eine neue Version vom selben Absender kommt. Geht er verloren, lässt sich die App nur noch neu installieren. Gleiche dann vorher mit dem PC ab.

Er liegt auf dem PC in `privat/signatur/` und verlässt ihn nicht, auch nicht zu GitHub. Er hat kein Passwort. Wer die Datei hat, könnte eine App als Alexandria ausgeben. Deshalb: eine Kopie auf einen USB-Stick, nie hochladen.

## Neue Version bauen
1. Version in `alexandria/__init__.py` erhöhen, sonst nimmt Android sie nicht an
2. GitHub, Actions, „Android“, „Run workflow“. Ergebnis: `Alexandria-unsigniert.apk` und Prüfbericht
3. `alexandria.zip` dort herunterladen (Anmeldung bei GitHub nötig), dann auf dem PC Doppelklick auf `Handy-App fertigstellen.bat`
4. Die entstandene `Alexandria-X.Y.Z.apk` aufs Handy kopieren und über die alte App installieren

**Öffentlich:** Das Repository ist bewusst öffentlich. Quelltext, Bauprotokolle und gebaute App-Dateien kann jeder ansehen. Deshalb gehört nichts Persönliches hinein, auch nicht in Fehlermeldungen oder Commit-Texte. Fremde Vorschläge (Pull Requests) lösen keinen Bau aus.

**Kosten:** keine. Ein voller Lauf dauert geschätzt 15 bis 25 Minuten.
