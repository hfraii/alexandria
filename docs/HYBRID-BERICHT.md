# Hilft das Publikum? Nachbericht für Mica

2. Januar 2027, Zweig `empfehlung`, von Claude. Ergänzt und korrigiert `docs/EMPFEHLUNG-BERICHT.md`.

## Kurzfassung

- **H8 bleibt widerlegt.** Micas Einwand war richtig: Ich hatte über alle Plätze gerechnet statt über den dritten. Auf Platz 3 ist der Rückgang sogar deutlicher als in meiner Gesamtzahl. Jetzt ist auch klar, woran er liegt.
- **Publikumsnoten helfen deutlich.** Zusammen mit der persönlichen Passung steigt der Anteil richtig geordneter Paare bei Büchern von 56,9 auf 64,9 %, bei Filmen von 54,9 auf 70,8 %.
- **Bei Filmen trägt das Persönliche nichts bei.** Dort ist das Publikum allein (71,4 %) besser als jede Mischung. Das persönliche Modell kennt dort allerdings nur Genres.
- **Nischen zahlen den Preis.** Je stärker das Publikum zählt, desto seltener erscheinen wenig bekannte Werke, bei Filmen nur noch halb so oft.
- **Anpassen lohnt nicht.** Weder die Zahl eigener Bewertungen noch die persönliche Nähe zum Publikum verbessern das Ergebnis in beiden Datensätzen.
- **Empfehlung nach der vorab festgelegten Regel:** Publikum mit kleinem Gewicht (0,25) einbeziehen. Das bringt bei Büchern knapp die Hälfte des Gewinns und schont die Nischen.

Im Programm ist das Publikum **noch nicht** eingebaut. Alexandria hat bisher keine Publikumsnoten, und über die Quelle muss erst entschieden werden.

## 1. H8 je Platz

Ein Treffer ist ein Buch mit einer bis dahin unbekannten Eigenschaft, das der Leser mit mindestens 4 Sternen und über seinem Durchschnitt bewertet hat. Anteil an allen gezeigten Vorschlägen in Prozent, dieselben 300 Leser wie zuvor:

| Wahlweise | Platz 1 | Platz 2 | **Platz 3** | gesamt |
|---|---|---|---|---|
| immer Platz 1 | 12,2 → 10,0 (−2,2 [−2,8; −1,5]) | 16,3 → 19,3 (+3,0 [+1,6; +4,4]) | **36,2 → 22,7 (−13,5 [−15,8; −11,3])** | 21,6 → 17,3 (−4,2 [−5,1; −3,4]) |
| einer der drei | 10,9 → 8,9 (−2,0 [−2,9; −1,0]) | 10,7 → 14,4 (+3,7 [+2,7; +4,7]) | **24,7 → 18,2 (−6,5 [−7,9; −5,2])** | 15,4 → 13,8 (−1,6 [−2,2; −1,0]) |
| zwei von drei Abenden nichts | 14,3 → 10,0 (−4,3 [−5,4; −3,1]) | 12,8 → 15,9 (+3,1 [+2,1; +4,0]) | **28,9 → 19,7 (−9,2 [−10,7; −7,8])** | 18,7 → 15,2 (−3,5 [−4,2; −2,7]) |
| nie | 28,6 → 18,4 (−10,2 [−12,1; −8,3]) | 23,9 → 25,4 (+1,4 [0,0; +2,8]) | **45,0 → 29,2 (−15,8 [−18,1; −13,7])** | 32,5 → 24,3 (−8,2 [−9,3; −7,2]) |

300 andere Leser bestätigen es: Platz 3 zwischen −7,2 und −15,9 Punkten. Zählt jeder Titel nur beim ersten Erscheinen, bleibt das Bild gleich (−6,2 bis −13,5). Es liegt also nicht daran, dass das alte System gute Titel oft wiederholt hat.

**Warum?** Der alte dritte Platz zeigte viel häufiger überhaupt etwas Neuartiges (48 bis 78 % der Titel, jetzt 34 bis 50 %). Dass das Neuartige dann auch gefiel, kam beim alten System nicht öfter vor: 49 bis 52 %, jetzt 53 bis 55 %. An den anderen 300 Lesern ist dieser Unterschied kaum noch zu sehen.

**Korrigierte Schlussfolgerung:** Das neue System sucht auf Platz 3 seltener das Neue. Es findet im selben Zeitraum trotzdem gleich viele oder mehr verschiedene Treffer (zum Beispiel 11,5 statt 5,4 Titel bei „nie“), weil es sich weniger wiederholt. Der Seitenweg ist jetzt weniger mutig und im Schnitt passender. Wer Entdeckung will, muss sie als eigenes Ziel einbauen. Platz 2 hat dabei leicht gewonnen.

## 2. Das Hybridmodell

**Plan zuerst:** `forschung/VERSUCHSPLAN-HYBRID.md`, festgeschrieben vor der ersten Rechnung (Commit `00ad738`). Die Regler wurden nur an 900 Entwicklungslesern der Bücher gewählt und für Filme nicht angepasst (Commit `4365807`).

**Daten:** 3.000 Buchleser, die in keinem früheren Prüflauf vorkamen. 1.873 Filmnutzer aus [MovieTweetings](https://github.com/sidooms/MovieTweetings) (Universität Gent, MIT-Lizenz), nie zuvor benutzt.

**Drei getrennte Größen:** Passung und Publikumsnote werden addiert und bleiben einzeln sichtbar. Popularität, also die Zahl der Stimmen, bringt keine Punkte. Sie bestimmt nur, wie sehr der Publikumsnote zu trauen ist: Wenige Stimmen ziehen sie in Richtung Durchschnitt.

### Vergleich bei 10 eigenen Bewertungen mit Interview

Richtig geordnete Paare in Prozent, 50 wäre Zufall. Nische: Anteil wenig bekannter Werke unter den ersten zehn, neutral wären 25.

| Verfahren | Bücher | Nische | Filme | Nische |
|---|---|---|---|---|
| persönliche Passung allein | 56,9 | 25,7 | 54,9 | 23,6 |
| Publikum allein | 63,7 | 19,8 | **71,4** | 10,7 |
| Kombination, Gewicht 0,25 | 60,8 | 23,9 | 61,6 | 19,4 |
| Kombination, Gewicht 0,5 | 62,7 | 23,1 | 65,3 | 17,0 |
| Kombination, Gewicht 1 | 64,4 | 21,9 | 68,8 | 14,5 |
| Kombination, Gewicht 2 (vorab gewählt) | **64,9** | 20,7 | 70,8 | 12,5 |
| Publikum nur bei Gleichstand | 59,3 | 24,4 | 58,4 | 21,2 |
| Gewicht nach Zahl der Bewertungen | 64,9 | 20,6 | 70,9 | 12,3 |
| Gewicht je Person gelernt | 64,9 | 20,8 | 70,4 | 12,5 |

### Ergebnisse gegen den Plan

| | Behauptung | Ergebnis |
|---|---|---|
| K1 | Kombination schlägt Passung allein | **bestätigt.** Bücher +8,0 [7,7; 8,4], Filme +15,9 [15,5; 16,3] |
| K2 | Kombination schlägt Publikum allein | **nicht bestätigt.** Bücher +1,3 [1,1; 1,4], Filme −0,6 [−0,7; −0,5] |
| K3 | Gleichstandsregel reicht | **widerlegt.** Nur 30 % des Gewinns bei Büchern, 22 % bei Filmen |
| K4 | Anpassung nach Menge hilft | **nicht bestätigt.** Bücher kein Unterschied, Filme +0,3 |
| K5 | Anpassung je Person hilft | **nicht bestätigt.** Bücher +0,1, Filme −0,5 |
| K6 | Nischen leiden nicht stark | **widerlegt.** Bücher −5,0 Punkte, genau an der Grenze. Filme −11,0 |
| K7 | Viel mehr Gewinner als Verlierer | **bestätigt** gegenüber Passung allein, siehe unten |

Mit mehr eigenen Bewertungen wird das Persönliche wichtiger: Bei Büchern wächst der Vorsprung vor dem Publikum allein von +0,7 (keine Bewertung) auf +2,4 Punkte (40 Bewertungen).

### Wer gewinnt, wer verliert?

Gegenüber persönlicher Passung allein, 10 Bewertungen. Gemessen heißt: in den Prüfwerken dieses Lesers. Geschätzt heißt: um das Messrauschen bereinigt.

| | Bücher, Gewicht 0,25 | Bücher, Gewicht 2 | Filme, Gewicht 0,25 | Filme, Gewicht 2 |
|---|---|---|---|---|
| gewinnt, gemessen | 88 % | 81 % | 97 % | 97 % |
| verliert, gemessen | 11 % | 18 % | 2 % | 3 % |
| verliert, geschätzt | 8 % [6; 10] | 11 % [10; 13] | 0,6 % | 0,2 % |
| verliert mehr als 1 Punkt, geschätzt | 4 % | 9 % | 0,2 % | 0,1 % |

Etwa jeder neunte Buchleser wäre mit dem starken Publikumsgewicht dauerhaft schlechter bedient. Das sind Menschen, deren Geschmack vom Durchschnitt abweicht. Der Versuch, sie an ihren eigenen Noten zu erkennen (K5), half kaum: 10,7 statt 11,4 %.

Umgekehrt ist das Persönliche nicht für alle nützlich: Gegenüber dem Publikum allein gewinnen mit Gewicht 2 gemessen 60 % der Buchleser, aber nur 40 % der Filmnutzer.

### Nischen genauer

- **Geliebte Nischenwerke** unter den ersten zehn: Bei Büchern ändert sich mit Gewicht 2 nichts Sicheres (−0,2 Punkte [−1,0; +0,6]), bei Filmen sinkt es um 3,3 [1,7; 4,8]. Mit Gewicht 0,25 bleibt es in beiden gleich.
- **Wenige Stimmen verschärfen es.** Mit nur 1 % der Buchstimmen kostet Gewicht 2 bei geliebten Nischenwerken 5,2 Punkte, Gewicht 0,25 nur 0,8. Der Zug zum Durchschnitt macht die Note ehrlicher, schützt die Nische aber nicht: Ein gutes Werk mit wenig Stimmen sieht dann mittelmäßig aus.
- **Über viele Abende** mit dem echten Programm (200 Leser, „einer der drei“): Von den geliebten Nischenwerken werden ohne Publikum 68 % irgendwann gezeigt, mit Gewicht 0,25 sind es 69 %, mit 1 noch 64 % und mit 2 noch 59 %. Die Vorschläge werden dabei besser (+0,09 → +0,14 → +0,20 → +0,24 Sterne über dem Durchschnitt des Lesers), aber auch einförmiger (68, 68, 63, 58 verschiedene Titel).

## Empfehlung

Die Regel im Plan lautete: Leiden die Nischen zu stark, gilt das größte kleinere Gewicht, das K1 und K6 in beiden Datensätzen erfüllt. Das ist **0,25**.

Das ist eine bewusste Entscheidung für die Nische und gegen die höchste Trefferquote: Mit 0,25 ordnet das Modell in beiden Datensätzen schlechter als das Publikum allein. Wem Treffer wichtiger sind, der nimmt 1. Dann bleibt bei Büchern fast der ganze Gewinn, bei Filmen fallen aber deutlich mehr Nischenwerke heraus. Für eine Person, die Abseitiges mag, halte ich 0,25 für den besseren Anfang.

## Grenzen

1. **Der Gewinn ist hier eher zu groß.** Publikum und Prüfleser kommen von derselben Plattform. In Alexandria wären es fremde Leute.
2. **Filme besonders.** Die Noten stammen aus Tweets über IMDb-Bewertungen. Wer dort bewertet, hat die Durchschnittsnote vermutlich gesehen und sich davon leiten lassen. Das würde das Publikum bevorteilen. Prüfen kann ich das mit diesen Daten nicht.
3. **Filme hatten nur Genres.** Alexandria kennt für den Startkatalog viel mehr Eigenschaften. Dort dürfte das Persönliche mehr beitragen. Für Werke aus dem großen Katalog, die auch nur Genres haben, ist der Filmversuch dagegen ein guter Vergleich.
4. **Nur selbst ausgesuchte Werke.** Was jemand nie anfassen würde, kommt nicht vor.
5. **Die geschätzten Verlierer** setzen voraus, dass die Unterschiede zwischen Personen normalverteilt sind.
6. **Zu Serien, Spielen und Manga** sagt keiner der beiden Datensätze etwas.
7. **Die Abende-Probe** nutzt Leser aus dem Endtest und beschreibt nur.

## Zu entscheiden

1. **Gewicht 0,25 oder 1?** Mein Vorschlag: 0,25.
2. **Woher kommen die Noten?** In Frage kommen nach `docs/QUELLEN.md` TMDB (kostenloser Schlüssel nötig, also ein Konto), AniList, TVmaze und Open Library (ohne Schlüssel, nur einzeln abrufbar). Ob sie Note **und** Stimmenzahl liefern und was erlaubt ist, muss vor dem Einbau geprüft werden.
3. **Entdeckung als eigenes Ziel?** H8 zeigt, dass sie sich nicht nebenbei ergibt. Das wäre ein eigener Versuch.

## Nachrechnen

```
python forschung/h8_plaetze.py <buchordner>
python forschung/hybrid.py filme <filmordner>
python forschung/hybrid.py wahl <buchordner>
python forschung/hybrid.py test <buchordner> <filmordner>
python forschung/hybrid_abende.py <buchordner> 200
```

Rohzahlen mit allen Mengen, auch ohne Interview und mit der zweiten Merkmalsmenge: `forschung/ergebnisse/hybrid.json`.
