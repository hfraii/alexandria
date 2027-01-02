# Empfiehlt Alexandria jetzt besser? Abschlussbericht für Mica

> **Korrigiert am 2. Januar 2027.** H8 war über alle Plätze gerechnet statt nur über den dritten. Die Zahlen zu H8 sind berichtigt, die Folgerung bleibt. Einzelheiten und der Versuch mit Publikumsnoten: `docs/HYBRID-BERICHT.md`.

1. und 2. Januar 2027, Zweig `empfehlung`, von Claude. Bestehende Installation und Vorschau sind unverändert.

## Kurzfassung

**Ja, messbar, aber in kleinen Schritten.** An echten Lesern ordnet das neue System Bücher besser als das alte. Es zeigt viel mehr verschiedene Titel, und die Vorschläge werden dabei im Schnitt nicht schlechter, sondern etwas besser.

- **Größter Fehler des alten Systems:** Es kannte den Maßstab der Person nicht. 5,5 galt als neutral. Wer meist 7 gibt, mochte danach scheinbar jede Eigenschaft.
- **Aus Bewertungen lernen:** Bei 20 Bewertungen ohne Interview steigt der Anteil richtig geordneter Paare von 54,0 auf 57,5 %. 50 % wäre Zufall. Mit Interview sind es 58,2 statt 55,8 %.
- **Wiederholungen:** Wählt jemand 60 Abende nichts aus, erscheinen 87 statt 43 verschiedene Titel.
- **Nicht bestätigt:** Der dritte Platz findet unerwartet Gutes nicht häufiger als vorher, sondern seltener. Ein Bonus für Unbekanntes half auch nicht und wurde gestrichen.
- **Unbequem:** Die Durchschnittsnote anderer Leser sagt mehr voraus als unser ganzes persönliches Modell (63,5 %). Beides zusammen ist am besten (65,3 %). Ob Alexandria das nutzen soll, ist eine Grundsatzfrage, siehe unten.
- **Stimmung und Lage bleiben ungeprüft.** Dafür gibt es keine Daten, und ich täusche keine vor.

Keine dieser Zahlen beweist, dass die Vorschläge **ihr** gefallen. Das zeigt erst die Benutzung.

## Was am alten Algorithmus nicht stimmte

| Schwäche | Beleg | Jetzt |
|---|---|---|
| Fester Nullpunkt 5,5 | 40-mal die Note 7 vergeben: 86 von 89 Eigenschaften galten als „gemocht“ | Persönlicher Durchschnitt wird mitgeschätzt: 0 von 89 |
| Jede Eigenschaft bekommt das volle Lob | Mit Interview bringen 40 Bewertungen nur 54,6 → 56,0 % | Alle Eigenschaften werden gemeinsam geschätzt: 54,7 → 60,1 % |
| Gedächtnis von nur fünf Tagen | Erfundenes Testprofil, 60 Abende ohne Auswahl: ein Titel bis zu 25-mal, 37 bis 38 verschiedene | Verblasst alle 28 Tage um die Hälfte: höchstens 6-mal, 88 bis 105 verschiedene |
| Geschmack geht auf Platz 2 und 3 unter | Platz 3 liegt 0,05 bis 0,11 Sterne **unter** dem Durchschnitt des Lesers | 0,02 bis 0,05 Sterne darüber |
| Ausführliches Interview drückt alle Titel nach oben | Erst beim Umbau aufgefallen | Geschmack zählt im Vergleich zur eigenen Bibliothek |
| Nebensächliches macht Werke „ähnlich“ | Ähnlichkeit ignorierte die Stärke | Nach Stärke gewogen |

## Wie geprüft wurde, ohne im Kreis zu laufen

Ein erfundener Nutzer, der so urteilt, wie der Algorithmus rechnet, bestätigt jeden Algorithmus. Deshalb:

- **Echte Urteile.** goodbooks-10k: 6 Millionen Bewertungen von 53.424 Lesern. Ob ein Vorschlag gut war, sagt die Note des Lesers.
- **Nur erlaubtes Wissen.** Das Programm sieht Eigenschaften mit Stärke 1 bis 3 wie in Alexandria, abgeleitet aus Schlagworten. Keine Durchschnittsnoten, keine Beliebtheit.
- **Plan zuerst.** Acht Behauptungen und ihre Schwellen standen fest, bevor etwas verglichen wurde (Commit `7678460`). Abweichungen stehen am Ende von `forschung/VERSUCHSPLAN.md`.
- **Getrennte Menschen.** Eingestellt an Entwicklungslesern, geprüft an anderen.
- **Gegenproben.** Mit vertauschten Eigenschaften fällt das Lernen auf 50 %. Eine zweite Merkmalsmenge ohne meine Zuordnung zeigt denselben Vorteil, sogar größer.

## Ergebnisse gegen den Plan

| | Behauptung | Ergebnis |
|---|---|---|
| H1 | Lernt besser ohne Interview | **bestätigt.** 10 Bewertungen: +2,2 Punkte [1,8; 2,5]. 20: +3,5 [3,2; 3,9] |
| H2 | auch mit Interview | **bestätigt.** 10: +1,3 [1,1; 1,6]. 20: +2,4 [2,1; 2,7] |
| H3 | schadet bei 0, 1, 3 Bewertungen nicht | **bestätigt.** Schlechteste Untergrenze −0,1 Punkte, erlaubt waren −0,5 |
| H4 | hängt nicht an meiner Übersetzung | **bestätigt.** Zweite Merkmalsmenge: +5,4 bei 10, +6,7 bei 20 |
| H5 | doppelt so viele Titel ohne Auswahl | **knapp bestätigt.** 86,6 statt 43,2. Die Regler waren auch auf diese Schwelle eingestellt |
| H6 | Vorschläge nicht schlechter | **bestätigt, sogar besser.** +0,03 bis +0,08 Sterne, alle Intervalle über 0 |
| H7 | mehr Breite | **teilweise.** In drei von vier Wahlweisen mehr Eigenschaften (+1,3 bis +4,3), bei „einer der drei“ kein sicherer Unterschied |
| H8 | Seitenweg findet öfter unerwartet Gutes | **widerlegt.** Auf Platz 3 sinkt der Anteil in allen vier Wahlweisen um 6,5 bis 15,8 Punkte, alle Intervalle unter 0. Über alle Plätze sind es 1,6 bis 8,2. Der neue Seitenweg zeigt seltener Neuartiges. Die Zahl verschiedener Treffer steigt trotzdem, weil weniger wiederholt wird |

Eckige Klammern: 95-%-Intervall. Teil A: 4.000 Leser. Teil B: 300 Leser mit dem echten Programmcode, 30 oder 60 Abende.

**Welcher Baustein was bringt** (Teil B, „einer der drei“, ohne den Baustein verglichen mit dem fertigen System):

| Ohne … | Note der Vorschläge | Verschiedene Titel |
|---|---|---|
| fertiges System | +0,109 | 69 |
| neues Lernen | +0,034 | 79 |
| mehr Gewicht für Geschmack | +0,072 | 75 |
| langes Gedächtnis | **+0,152** | 46 |
| neue Ähnlichkeit | +0,107 | 69 |

Abwechslung hat also einen Preis. Ohne Gedächtnis wären die Vorschläge im Schnitt besser, aber ständig dieselben. Die neue Ähnlichkeit verbessert keine Note. Sie macht nur die drei Vorschläge eines Abends bei gleicher Note verschiedener.

## Deine fünf Fragen

**Filterblase.** Beim alten System nimmt die Zahl gezeigter Eigenschaften von der ersten zur zweiten Hälfte der Abende leicht ab (je nach Wahlweise bis 24,9 → 23,6). Beim neuen bleibt sie gleich oder steigt. Aber: Die drei Vorschläge **eines** Abends ähneln sich stärker als früher (0,10 bis 0,12 statt 0,05 bis 0,06). Das ist der Preis dafür, dass Platz 2 und 3 jetzt zum Geschmack passen.

**Wiederholung.** Klar besser. Nicht gewählt heißt dabei nicht abgelehnt: Gezeigtes ändert den Geschmack nicht und kehrt von selbst zurück.

**Vielfalt.** Über Wochen größer, innerhalb eines Abends kleiner. Die Medien sind auf Alexandrias Katalog mit erfundenen Personen etwas gleichmäßiger verteilt.

**Unbekannte Werke.** Ein Viertel jeder Testbibliothek war nur mit ein bis zwei Genres bekannt. Ihr Anteil an den Vorschlägen stieg von 5 bis 7 auf 13 bis 16 %. Der Anteil schlechter Vorschläge (höchstens 2 Sterne) sank trotzdem. Den alten Abzug für wenig Bekanntes habe ich nicht verändert.

**Stimmung und Lage.** Nur eine Belastungsprobe mit 80 erfundenen Personen und vier widersprüchlichen Annahmen:

| Gewinn gegenüber alt | wirkt wie gedacht | egal | umgekehrt | bei jedem anders |
|---|---|---|---|---|
| neu | +0,16 | +0,15 | +0,13 | +0,15 |
| neu, Lage halb so schwer | +0,06 | +0,18 | +0,29 | +0,18 |
| neu, Lage ohne Gewicht | −0,26 | +0,21 | +0,68 | +0,23 |

Einheit: Streuung des erfundenen Geschmacks. Die 42 % für die Lage sind eine Wette. Halbes Gewicht wäre die vorsichtigere, wenn die Annahme falsch ist. Ich habe das Gewicht **nicht** geändert, weil kein Beleg vorliegt.

## Was die Forschung beiträgt

| Erkenntnis | Quelle | Folge |
|---|---|---|
| Inhaltsbasierte Verfahren erreichen schon mit etwa 7 Bewertungen 80 % ihrer besten Trefferquote, 5 bis 20 sind sinnvoll (960 Befragte, Filme) | [Cremonesi 2012](https://doi.org/10.1145/2365952.2365963) | Nicht viele Noten verlangen. Zehn sind ein gutes Ziel |
| In Worten genannte Vorlieben sind fast ohne Daten so gut wie bewertete Titel (153 Teilnehmende) | [Sanner 2023](https://doi.org/10.1145/3604915.3608845) | Interview bleibt der Startpunkt, Noten verschieben ihn |
| Lineares Modell mit Unsicherheit und Erkundungsbonus bringt 12,5 % mehr Klicks als eines ohne Kontext (Nachrichten, sehr viele Nutzer) | [Li 2010](https://doi.org/10.1145/1772690.1772758) | Lernverfahren übernommen. Bonus getestet und **verworfen** |
| Einfache, gut eingestellte Verfahren schlugen 6 von 7 nachbaubaren Deep-Learning-Ansätzen | [Ferrari Dacrema 2019](https://doi.org/10.1145/3298689.3347058) | Kein neuronales Netz. Einfache Vergleichsformel mitgeprüft |
| Etwas Vielfalt erhöht bei einem von zwei Verfahren die Zufriedenheit, obwohl die Trefferquote sinkt, zu viel schadet (2.125 Befragte, Bücher) | [Ziegler 2005](https://doi.org/10.1145/1060745.1060754) | Milder Abzug |
| Fünf verschiedene Filme befriedigen so gut wie zehn oder zwanzig (78 Auswertbare) | [Willemsen 2016](https://doi.org/10.1007/s11257-016-9178-6) | Drei Vorschläge bleiben |
| Bis zu drei von fünf Zufallsvorschlägen senkten die Zufriedenheit nicht nachweisbar, vier schon (577 Personen, Filme) | [Schnabel 2018](https://doi.org/10.1145/3159652.3159700) | Ein Seitenweg unter dreien ist vertretbar |
| Personalisierung: 29 % mehr gehört, 12 % weniger individuelle Vielfalt (Podcasts, Experiment) | [Holtz 2020](https://doi.org/10.2139/ssrn.3555927) (nicht im Volltext gelesen) | Vielfalt über Wochen messen, nicht nur je Abend |
| Wird ständig auf eigene Empfehlungen neu trainiert, gleichen sich Nutzer an (reine Simulation) | [Chaney 2018](https://doi.org/10.1145/3240323.3240370) | Gezeigtes ist kein Geschmacksbeweis |
| Mehrfach gezeigte Vorschläge verlieren schnell an Interesse (Nachrichten) | [Ma 2016](https://doi.org/10.1145/2872427.2874813) (nicht im Volltext gelesen) | Längeres Gedächtnis. Das Tempo ist für Filme unbekannt |
| Beim Fernsehen sagt die Person mehr voraus als Tageszeit und Gesellschaft. Ohne Personenkennung 29,5 % weniger Treffer. Stimmung wurde nicht erhoben | [Kristoffersen 2020](https://doi.org/10.1109/tmm.2019.2944214) (gelesen: Vorabfassung) | Geschmack bekam mehr Gewicht |
| Eine einzige geänderte Codezeile drehte das Ergebnis einer bekannten Simulation um | [Winecoff 2021](https://doi.org/10.48550/arXiv.2107.14333) | Plan vorab, mehrere Maße, offener Code |

Nicht übernommen: [Kalibrierung](https://doi.org/10.1145/3240323.3240372) nach Steck 2018. Sie hält den Mix der Interessen im Gleichgewicht, braucht dafür aber eine längere Liste als drei Titel. Gemeinsames Lernen aus vielen Nutzern scheidet aus, weil Alexandria nur eine Person kennt.

Zur Lesetiefe: Die Arbeiten ohne Vermerk lagen mir als automatische Zusammenfassung des Volltexts vor, nicht im Wortlaut. Wer eine Zahl weiterverwendet, sollte sie dort nachschlagen. Mehrere Studien stammen von großen Plattformen und sind auf eine einzelne Person nur begrenzt übertragbar.

## Grenzen

1. **Bücher sind nicht Alexandria.** Kein Film, keine Serie, kein Spiel. Ob dieselben Regler medienübergreifend gelten, ist offen.
2. **Selbst ausgesuchte Bücher.** Menschen bewerten, was sie sich ausgesucht haben. Echte Fehlgriffe fehlen.
3. **Kleine Effekte.** 58 % richtig geordnete Paare sind mehr als Zufall, aber kein Gedankenlesen.
4. **Das Interview ist nachgestellt** und stammt aus Noten desselben Lesers, mit 30 % Lücken und 10 % Fehlern. Echte Selbstauskunft kann besser oder schlechter sein.
5. **Eine Note ist kein Abend.** Goodreads-Sterne messen nicht, ob ein Titel heute gepasst hätte. Langeweile durch Wiederholung ist gar nicht gemessen.
6. **Teil A wurde zweimal geprüft,** weil die Formel beim Einbau angepasst wurde. Beide Läufe bestätigen H1 bis H4. Die Leser können sich überschneiden. Oben stehen die Zahlen der eingebauten Fassung, sie sind etwas niedriger.
7. **Teil B wurde einmal abgebrochen** und mit verbesserter Fassung neu gestartet, bevor ein Ergebnis vorlag.

## Zu entscheiden

1. **Soll Alexandria Durchschnittsnoten anderer nutzen?** Ja, so entschieden am 2. Januar 2027. Wie stark, untersucht `docs/HYBRID-BERICHT.md`. Mein früherer Vorschlag, sie nur bei Gleichstand zu nutzen, hat sich dort nicht bewährt.
2. **Seitenweg neu denken.** Ein reiner Bonus für Unbekanntes trägt nicht. Ein Ansatz wäre „eine vertraute Stärke, sonst alles neu“. Das müsste erst geprüft werden.
3. **Lage aus der Benutzung lernen.** Alexandria speichert Lage, Vorschlag und Auswahl schon heute. Nach etwa 50 Abenden mit Bewertung ließe sich erstmals prüfen, ob die 42 % stimmen.

Ich würde das neue System übernehmen. Punkt 1 bis 3 halten das nicht auf.

## Nachrechnen

```
python forschung/daten.py <ordner>             # lädt goodbooks-10k, etwa 90 MB
python forschung/teil_a.py <ordner> test2      # 6 Minuten
python forschung/teil_b.py <ordner> test 300   # 20 Minuten
python forschung/teil_c.py 80
python forschung/ist_zustand.py
python forschung/einordnung.py <ordner>
```

Braucht numpy, das Programm selbst nicht. Alle Zufallszahlen sind fest. Rohzahlen: `forschung/ergebnisse/`. Der alte Algorithmus liegt eingefroren in `forschung/alt_empfehlung.py`. Der Bonus für Unbekanntes ist nicht mehr im Code, sein Protokoll steht in `gitter_b_1.json`.

Daten: goodbooks-10k, Zygmunt Zając, [CC BY-SA 4.0](http://creativecommons.org/licenses/by-sa/4.0/). Sie liegen nicht im Repository.
