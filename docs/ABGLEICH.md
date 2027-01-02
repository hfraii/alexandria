# Änderungsbuch und Abgleich

Stand 1.0.0. Logik in `abgleich.py`, verschlüsselte Verbindung in `leitung.py`.

## Grundsatz
Jede Änderung ist eine Zeile in `aenderung` und wird nie umgeschrieben. Was die App zeigt, wird daraus berechnet. Abgleichen heißt: beide Bücher vereinigen und neu rechnen. Wer dieselben Zeilen hat, sieht dasselbe, egal in welcher Reihenfolge sie kamen.

| Spalte | Bedeutung |
|---|---|
| `geraet`, `nr`, `id` | Gerätekennung, lückenlos steigende Nummer, beides zusammen |
| `uhr` | hybride logische Uhr, `0` für Startwerte |
| `objekt`, `uid`, `feld`, `wert` | was geändert wurde |
| `rang` | 0 Anlage, 1 Katalog, 2 Online-Quelle, 3 du |
| `basis` | Zeilen, die das Gerät beim Schreiben kannte und damit ersetzt |
| `beleg` | Quelle, Adresse, Datum |

## Wer gewinnt
1. Was in der `basis` einer anderen Zeile steht, ist ersetzt. Dafür ist keine Uhr nötig.
2. Bleiben mehrere Zeilen übrig, wurde gleichzeitig geändert. Dann entscheiden Rang, Uhr, Gerätekennung, Nummer, in dieser Reihenfolge.
3. Unterscheiden sich dabei zwei eigene Angaben bei Bewertung, Notiz, Stand, Fortschritt, Titel, Jahr, Art, Laufzeit oder Tonspur, erscheint der Widerspruch unter „Kurz klären“.

## Löschen
Die Löschmarke merkt sich, welche Nummern das Gerät kannte. Jede eigene Änderung, die es nicht kannte, rettet den Titel. Gelöschtes bleibt im Papierkorb und lässt sich zurückholen.

## Dubletten
- **Gleiche externe Kennung und gleiche Art:** wird zusammengeführt. Die gemeinsame Kennung ist die kleinste, Katalogwerke zuerst. Auf jedem Gerät kommt dasselbe heraus.
- **Nur gleicher Name:** Vorschlag mit „dasselbe“ oder „verschieden“. Mehr als ein Jahr Abstand gilt als Neuverfilmung und wird nicht gefragt.
- Zwei Katalogwerke verschmelzen nie von selbst. „Verschieden“ geht immer vor und macht auch eine automatische Zusammenführung rückgängig.

## Uhren
Geht eine fremde Uhr mehr als einen Tag vor, wird ihre Zeit nicht übernommen und der Fall gemeldet. Die Reihenfolge stimmt trotzdem, siehe „Wer gewinnt“. Grenze: Haben beide Geräte gleichzeitig dasselbe Feld geändert und eine Uhr geht falsch, gewinnt womöglich die ältere Änderung. Genau dann wird gefragt, bei weniger wichtigen Feldern wie „Favorit“ aber nicht.

## Übertragung
Ein Gerät nennt je bekanntem Gerät die höchste Nummer und bekommt das Fehlende in Häppchen von 400 Zeilen mit Prüfsumme. Ein Häppchen gilt ganz oder gar nicht. Bekanntes wird übergangen, Lücken werden abgelehnt, jeder Wert wird geprüft. Nach einem Abbruch geht es an derselben Stelle weiter.

## Verbindung
- **TLS 1.3 mit gemeinsamem Schlüssel** (PSK), ohne Zertifikate. Beide Seiten beweisen einander, dass sie ihn kennen. Jede Verbindung hat eigene Sitzungsschlüssel.
- **Koppeln:** Der PC zeigt einen Code mit 16 Zeichen (80 Bit). Er gilt zehn Minuten, einmal und für höchstens 20 Versuche. Damit holt sich das Handy genau eines: seinen eigenen Schlüssel mit 256 Bit. Ab dann zählt nur noch der.
- **Der PC wartet** auf Anschluss 8779, aber erst, wenn ein Code offen oder ein Handy gekoppelt ist. Er nimmt nur Adressen aus dem Heimnetz an.
- **Das Handy ruft an.** Es versucht die letzte Adresse und sucht sonst im eigenen WLAN. Übers Mobilfunknetz sucht es nie.
- Die Schlüssel liegen in der Datenbank jedes Geräts und damit auch in deren Sicherungen, aber nie in Export oder Abgleich.
- Braucht Python ab 3.13, am PC also den Ordner `laufzeit`.

Geprüft in `tests/test_leitung.py`: falscher Schlüssel, erratener und abgelaufener Code, falscher PC mit Zertifikat, Mitlesen, Abbrüche, neue Adresse. Dazu im Android-Emulator gegen ein echtes PC-Programm.

Nie übertragen werden TMDB-Schlüssel, freigegebene Quellen, gekoppelte Geräte, nicht angefasste Entdeckungen und gezeigte Vorschläge. Cover lädt jedes Gerät selbst. Eigene Cover reisen noch nicht mit.

## Alte Sicherungen
- **Nur dieses Gerät** (Voreinstellung): Es kehrt auf den alten Stand zurück und bekommt eine neue Kennung. Nach dem nächsten Abgleich kommen die neueren Änderungen vom anderen Gerät zurück.
- **Überall** (`ueberall`, in der Oberfläche erst mit dem Abgleich sichtbar): Der alte Stand wird als neue Änderung eingetragen und gilt auf allen Geräten.

## Offen, nach 1.0
1. Eigene Cover übertragen
2. „Überall wiederherstellen“ in der Oberfläche anbieten
3. Buch verdichten, falls es nach Jahren zu groß wird. Bei zehn Änderungen am Tag sind es grob geschätzt 1 bis 2 MB im Jahr.
