# Versuchsplan: Ist das neue Empfehlungssystem besser?

Festgelegt am 1. Januar 2027, bevor ein Vergleich zwischen alt und neu gerechnet wurde. Die Git-Historie belegt die Reihenfolge. Abweichungen stehen am Ende.

## Wie Zirkelschlüsse vermieden werden

Ein erfundener Nutzer, der genau so urteilt, wie der Algorithmus rechnet, würde jeden Algorithmus bestätigen. Deshalb:

1. **Die Wahrheit sind echte Urteile.** Teil A und B benutzen goodbooks-10k: 6 Millionen Bewertungen von 53.424 echten Lesern. Was gut ist, sagt der Leser, nicht ein Modell von mir.
2. **Der Algorithmus sieht nur, was er in Alexandria auch sähe:** Eigenschaften mit Stärke 1 bis 3, abgeleitet aus Schlagworten anderer. Er sieht weder Durchschnittsnoten noch Beliebtheit.
3. **Einstellen und Prüfen sind getrennt.** Regler werden nur an Entwicklungsnutzern gewählt (Nutzernummer durch 5 teilbar). Geprüft wird einmal an anderen Menschen.
4. **Zweite Merkmalsmenge** aus den 200 häufigsten Schlagworten, ohne meine Zuordnung. Sie deckt auf, ob das Ergebnis an meiner Übersetzung hängt.
5. **Wo es keine echten Daten gibt** (Stimmung, Langeweile), wird nicht „validiert“, sondern geprüft, wie empfindlich das System auf falsche Annahmen reagiert. Diese Teile heißen ausdrücklich so.

## Teil A: Lernen aus wenigen Bewertungen (echte Leser)

Je Leser mit mindestens 110 Bewertungen zufällig getrennt: 30 für ein nachgestelltes Interview, 40 zum Prüfen, aus dem Rest 0, 1, 3, 5, 10, 20, 40 zum Lernen.
Das Interview ist grob und fehlerhaft wie ein echtes: bis zu vier Vorlieben und zwei Abneigungen in den Stufen von Alexandria, 30 % werden vergessen, 10 % sind falsch.

- **Hauptmaß:** Anteil richtig geordneter Paare unter den 40 Prüfbüchern (0,5 = Zufall).
- **Nebenmaß:** wirkliche Note der drei bestplatzierten, verglichen mit dem Durchschnitt des Lesers. Drei, weil Alexandria drei zeigt.
- 4.000 Prüfleser, gepaarte Differenz, Bootstrap-Konfidenzintervall über Leser.

| | Behauptung | Gilt als bestätigt, wenn |
|---|---|---|
| H1 | Das neue Lernen ordnet ohne Interview besser | Untergrenze des 95-%-Intervalls bei 10 und bei 20 Bewertungen über 0, Differenz mindestens 0,005 |
| H2 | auch mit Interview | dito |
| H3 | Es schadet bei fast keinen Daten nicht | Untergrenze bei 0, 1, 3 Bewertungen über −0,005 |
| H4 | Es hängt nicht an meiner Merkmalsübersetzung | H1 auch mit der zweiten Merkmalsmenge |

## Teil B: Viele Abende hintereinander (echte Leser, echter Programmcode)

Wiedergabe: Die „Bibliothek“ eines Lesers sind Bücher, die er wirklich bewertet hat. Alexandria schlägt jeden Abend drei vor, er nimmt eines, und dann gilt seine echte Note. Gerechnet wird mit dem unveränderten alten und dem neuen Programm. Drei Arten zu wählen, weil echte Wahl unbekannt ist: immer Platz 1, zufällig einer der drei, und an zwei von drei Abenden gar nichts.

| | Behauptung | Gilt als bestätigt, wenn |
|---|---|---|
| H5 | Weniger Wiederholung | ohne Auswahl über 60 Abende mindestens doppelt so viele verschiedene Titel |
| H6 | ohne dass die Vorschläge schlechter werden | mittlere echte Note aller Vorschläge höchstens 0,05 Sterne unter alt (Untergrenze des Intervalls) |
| H7 | Mehr Breite | mehr verschiedene Eigenschaften in den Vorschlägen, ohne H6 zu verletzen |
| H8 | Der Seitenweg findet unerwartet Gutes | Anteil gemochter Bücher mit vorher unbekannten Eigenschaften höher als alt |

**Streichregel:** Jeder Baustein wird einzeln abgeschaltet. Was nichts beiträgt, kommt nicht ins Programm, auch wenn es mir gefällt.

## Teil C: Stimmung und Lage (keine echten Daten, nur Belastungsprobe)

Alexandrias Katalog, mehrere einander widersprechende Annahmen: Stimmung wirkt wie gedacht, gar nicht, umgekehrt, oder bei jedem anders. Der angenommene Geschmack hängt absichtlich überwiegend an Dingen, die der Algorithmus nicht sieht. Gefragt ist nicht „wer gewinnt“, sondern: Wie viel verliert jedes System, wenn die Annahme falsch ist?

## Was dieser Plan nicht beantworten kann

Ob die Vorschläge der Nutzerin gefallen. Bücher sind nicht Serien, Goodreads-Leser sind nicht sie, und Menschen bewerten nur, was sie sich selbst ausgesucht haben.

## Abweichungen und Ergänzungen (in zeitlicher Reihenfolge)

1. **Form der Auswertung.** Nach dem Endtest von Teil A fiel beim Einbau auf: Die geprüfte Formel verwässert den Geschmack bei Werken mit vielen neutralen Eigenschaften. Alexandrias Werke haben im Mittel 8, die Bücher hier 4. An Entwicklungslesern wurde eine Form gewählt, die das vermeidet. Sie wird an einer neuen Ziehung von Prüflesern bestätigt (`test2`). Beide Ergebnisse werden berichtet. Die neue Ziehung kann sich mit der ersten überschneiden.
2. **Teil B:** Leser mit mindestens 130 Bewertungen, 30 davon für das Interview, 10 bekannt, der Rest ist die Bibliothek. Mit Auswahl 30 Abende statt 60, weil sonst die Bibliothek leer wird. Zusätzlich gilt ein Viertel der Bibliothek als nur grob bekannt.
3. **Regler der Auswahl** in zwei Runden an Entwicklungslesern gewählt (`gitter_b_1.json`, `gitter_b_2.json`), auch mit Blick auf die Schwelle aus H5. Runde 1 umfasste einen Bonus für unsichere Werke. Er brachte nichts und wurde gestrichen.
4. **Bezug auf die Bibliothek.** Während der Endtest von Teil B lief und bevor ein Ergebnis vorlag, zeigte eine Probe mit einem ausführlichen Interview: Fast alle Titel drängten sich am oberen Ende der Skala. Der Geschmack wird jetzt am Durchschnitt der Bibliothek gemessen. Der Lauf wurde abgebrochen und mit der endgültigen Fassung neu gestartet. Die Reihenfolge nach Geschmack ändert sich dadurch nicht, nur sein Gewicht gegenüber den anderen Teilen.
