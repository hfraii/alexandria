# Änderungsbuch und Abgleich

Stand 0.2.0. Die Logik ist gebaut und getestet, die Verbindung zwischen zwei Geräten noch nicht.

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

Nie übertragen werden TMDB-Schlüssel, freigegebene Quellen, gekoppelte Geräte, nicht angefasste Entdeckungen und gezeigte Vorschläge. Cover lädt jedes Gerät selbst. Eigene Cover reisen noch nicht mit.

## Alte Sicherungen
- **Nur dieses Gerät** (Voreinstellung): Es kehrt auf den alten Stand zurück und bekommt eine neue Kennung. Nach dem nächsten Abgleich kommen die neueren Änderungen vom anderen Gerät zurück.
- **Überall** (`ueberall`, in der Oberfläche erst mit dem Abgleich sichtbar): Der alte Stand wird als neue Änderung eingetragen und gilt auf allen Geräten.

## Offen
1. Verschlüsselte Verbindung im Heimnetz mit beim Koppeln gemerktem Zertifikat. Ohne sie wird kein Abgleich eingeschaltet.
2. Eigene Cover übertragen
3. Buch verdichten, falls es nach Jahren zu groß wird. Bei zehn Änderungen am Tag sind es grob geschätzt 1 bis 2 MB im Jahr.
