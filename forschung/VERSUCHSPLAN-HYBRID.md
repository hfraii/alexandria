# Versuchsplan: Hilft das Publikum?

Festgelegt am 2. Januar 2027, bevor eine Kombination gerechnet wurde. Bekannt war nur das Ergebnis aus `einordnung.json`: Die Durchschnittsnote anderer sagt bei Büchern mehr voraus als das persönliche Modell, und eine einzige Mischung (halbes persönliches Gewicht) war besser als beides allein. Abweichungen stehen am Ende.

## Drei getrennte Größen

| Größe | Bedeutung | Rolle |
|---|---|---|
| Persönliche Passung | Notenpunkte über oder unter dem eigenen Durchschnitt, wie im Programm | wird kombiniert |
| Publikumsbewertung | Durchschnittsnote anderer, Abweichung vom Gesamtmittel, in Richtung „unbekannt = durchschnittlich“ gezogen: Summe der Abweichungen / (Stimmen + C) | wird kombiniert |
| Popularität | Zahl der Stimmen | **nur zum Messen**, geht in keinen Wert ein. Sie bestimmt allein, wie sehr der Publikumsnote zu trauen ist |

## Daten

- **Bücher:** goodbooks-10k. Nur Leser mit mindestens 130 Bewertungen, die in keinem früheren Prüflauf vorkamen. 3.000 Prüfleser. Je Leser 30 Bücher für das nachgestellte Interview, bis 40 zum Lernen, 60 zum Prüfen.
- **Filme:** MovieTweetings (Universität Gent, MIT-Lizenz), 920.000 echte Noten von 1 bis 10. Nie zuvor benutzt. Alle Nutzer mit mindestens 80 Noten, davon ein Fünftel zum Einstellen, der Rest zum Prüfen. 20 für das Interview, bis 20 zum Lernen, 40 zum Prüfen. Bekannt sind nur die Genres.
- **Publikumsnote** immer ohne die Leser, die gerade geprüft werden.
- Regler nur an Entwicklungslesern der Bücher gewählt (Nummer durch 5 teilbar). **Für Filme werden sie nicht neu eingestellt**, damit die Filme eine echte Außenprüfung sind. Die Entwicklungsnutzer der Filme dienen nur dazu, Programmierfehler zu finden.

## Verglichene Verfahren

1. persönliche Passung allein
2. Publikumsbewertung allein
3. Kombination: Passung + w × Publikum, w = 0,25 / 0,5 / 1 / 2. Alle werden berichtet, eines ist vorab am Entwicklungssatz als „fest“ gewählt
4. Gleichstand: Unterschiede der Passung unter 0,25 Notenpunkten gelten als gleich, dann entscheidet das Publikum
5. adaptiv nach Menge: w fällt oder steigt mit der Zahl eigener Bewertungen
6. adaptiv je Person: Wie sehr jemand mit dem Publikum übereinstimmt, wird aus den eigenen Noten mitgelernt

## Maße

- **Hauptmaß:** richtig geordnete Paare der Prüfwerke. Hauptpunkt: 10 eigene Bewertungen, mit Interview.
- **Nebenmaß:** Note der drei bestplatzierten gegenüber dem Durchschnitt des Lesers.
- **Nische:** Je Leser das Viertel der Prüfwerke mit den wenigsten Stimmen. Gemessen werden ihr Anteil unter den ersten zehn (neutral wären 25 %), wie viele geliebte Nischenwerke dort ankommen, und wie oft ein Nischenwerk vor einem bekannten steht, wenn der Leser es wirklich besser fand.
- **Personen:** Anteil der Leser mit Gewinn und Verlust. Die Messung je Leser rauscht stark. Deshalb zusätzlich: Prüfwerke in zwei Hälften teilen. Nur was in beiden Hälften gleich ausfällt, ist ein echter Unterschied zwischen Personen. Daraus wird der wahre Anteil der Verlierer geschätzt (Annahme: Normalverteilung).
- 95-%-Intervalle durch Bootstrap über Leser.

## Behauptungen

| | Behauptung | Gilt als bestätigt, wenn |
|---|---|---|
| K1 | Kombination schlägt Passung allein | in beiden Datensätzen mindestens +0,5 Prozentpunkte, Untergrenze über 0 |
| K2 | Kombination schlägt Publikum allein | dito. Sonst wäre das Persönliche überflüssig |
| K3 | Gleichstandsregel reicht | mindestens die Hälfte des Gewinns der festen Kombination, in beiden Datensätzen |
| K4 | Anpassung nach Menge hilft | über alle Mengen besser als fest, Untergrenze über 0, in beiden Datensätzen |
| K5 | Anpassung je Person hilft | dito, ab 10 Bewertungen |
| K6 | Nischen leiden nicht stark | Nischenanteil unter den ersten zehn **und** gefundene geliebte Nischenwerke höchstens 5 Prozentpunkte unter Passung allein |
| K7 | Viel mehr Leser gewinnen als verlieren | geschätzter wahrer Anteil der Verlierer höchstens ein Drittel, in beiden Datensätzen |

**Entscheidungsregel:** Empfohlen wird das einfachste Verfahren, das K1, K2, K6 und K7 erfüllt. Aufwendigere nur, wenn K4 oder K5 bestätigt ist. Scheitert K6, wird das größte kleinere Gewicht empfohlen, das K1 und K6 erfüllt, oder die Gleichstandsregel.

## Zusatzproben (beschreibend)

- Nur 1 % der Stimmen, damit die Publikumsnote unsicher wird
- Zweite Merkmalsmenge bei Büchern
- Viele Abende mit dem echten Programm: Nischenanteil, Breite, Note

## Grenzen, die schon jetzt feststehen

Publikum und Prüfleser stammen von derselben Plattform. In Wirklichkeit käme die Publikumsnote von fremden Leuten, der Gewinn ist hier also eher zu groß. Gemessen wird nur an Werken, die der Leser sich selbst ausgesucht hat.

## Abweichungen

1. Die Suche nach Reglern lief in zwei Runden. In der zweiten wurde das Gitter für „nach Menge“ und „je Person“ erweitert, weil ihre besten Werte am Rand lagen. Beide Runden nur an Entwicklungslesern.
2. Zusätzlich gerechnet: Filme mit 10 % der Stimmen.
3. Bei K6 fällt der Wert der Bücher auf 4,98 Punkte, also rechnerisch knapp unter die Grenze. Das Ergebnis „widerlegt“ stützt sich auf die Filme.
