# Entscheidungen

1. **Python-Standardbibliothek statt Node, Electron oder Framework.** Nichts zu installieren, nichts veraltet, in fünf Jahren noch startbar. Preis: ein sichtbares Startfenster.
2. **SQLite mit klassischem Journal.** Eine Datei, die sich als Ganzes kopieren lässt. Für eine Person schnell genug.
3. **Keine errechneten Präferenzwerte aus dem Interview.** Die JSON verbietet sie. Aussagen werden in fünf grobe Stufen übersetzt, sichtbar und änderbar. Positive Beispiele zählen nicht als Bewertung.
4. **Tonspur: „ja“ nur mit Beleg oder eigener Bestätigung.** Seit 0.2 heißt eine bloße Einschätzung „wahrscheinlich“. An müden Abenden ist sie mit Hinweis zugelassen. Ganz ausgeschlossen hätte sie nebenbei nur acht Titel übrig gelassen, deshalb gibt es dort einen deutlichen Abzug statt einer Sperre. Ob dein Anbieter die Fassung führt, ist eine eigene Frage und bleibt offen.
5. **Watchlist-Zuordnung.** Mehrdeutige Namen werden nie still aufgelöst. Die Einzelheiten sind persönlich und stehen in `privat/`.
6. **100 Days of Deception.** Keine Quelle nannte eine deutsche Tonspur. Die Laufzeit schwankt je nach Quelle zwischen 42 und 74 Minuten, eingetragen sind 70.
7. **TMDB nur mit eigenem Schlüssel.** Kostenlos und nicht kommerziell, aber die Nutzungsbedingungen waren bei der Recherche nicht abrufbar. Streamingdaten werden wöchentlich erneuert, Quelle und JustWatch sind genannt. Vor einer Veröffentlichung der App noch einmal lesen.
8. **Neuheiten ohne Profil.** Es werden allgemeine Listen geholt und erst auf dem PC gefiltert. So erfährt keine Quelle etwas über den Geschmack.
9. **Musik als siebte Art**, weil das Ziel in der JSON sie nennt. Sie erscheint nur auf Wunsch.
10. **Dinge aus dem Netz heißen „ungeprüft“, bis sie geprüft sind.** Lieber eine Lücke als eine falsche Zusage.
11. **Handy: derselbe Python-Kern in einer Android-App** statt Neuentwicklung oder PWA. Beschlossen am 1. Januar 2027, Begründung in `PLAN-AUSBAU.md`.
12. **Werk-IDs zufällig, Katalog-IDs in einer Datei.** Der erste Plan wollte sie aus Titel, Art und Jahr berechnen. Dann hätte jede Korrektur ein neues Werk erzeugt. Folge: Zwei Geräte können denselben Titel unabhängig anlegen. Das löst die Dublettenregel.
13. **Tabellen sind nur Ansicht, das Änderungsbuch ist die Wahrheit.** Kostet etwas Speicher (rund 80 KB für ein Profil dieser Größe), macht aber Abgleich, Zusammenführen und dessen Widerruf möglich.
14. **Wissen schlägt Uhr.** Eine Änderung ersetzt, was das Gerät beim Schreiben kannte. Die Uhr entscheidet nur bei echter Gleichzeitigkeit, und ein Widerspruch bei Bewertung, Notiz, Stand oder Titel bleibt sichtbar.
15. **Gleichzeitig gelöscht und bearbeitet: Der Titel bleibt.** Löschen lässt sich wiederholen, eine verlorene Notiz nicht.
16. **Migration ersetzt die Datei erst nach bestandenem Vergleich.** Die geprüfte Kopie wird zur neuen Datenbank, das Original wird nie in Teilen verändert.
17. **Nach Wiederherstellung oder Import bekommt das Gerät eine neue Kennung.** Sonst vergäbe es Nummern doppelt. Zugänge und gekoppelte Geräte kommen nicht aus der Sicherung zurück.
18. **Entdeckungen bleiben lokal, bis sie angefasst werden.** Sonst wüchse das Änderungsbuch jede Woche um Hunderte Zeilen, die niemand braucht.
19. **Android: Java ohne Zusatzbibliotheken.** Eine Datei Hülle. Kein AndroidX, kein Kotlin, weniger zu pflegen.
20. **App-Bau nur auf Knopfdruck.** Ein Lauf dauert lange und soll nicht bei jeder kleinen Änderung starten.
21. **Öffentliches Repository.** So entschieden am 1. Januar 2027, entgegen der ersten Vorgabe „privat“. Dafür gilt: Was persönlich ist oder sein könnte, bleibt draußen.
22. **Der große Katalog liegt in einer eigenen Datei.** Zehntausend fremde Werke im Änderungsbuch hätten Sicherung und Abgleich aufgebläht. Er lässt sich neu laden, das Persönliche nicht.
23. **Gesammelt wird auf dem PC der Nutzerin, nicht in der Ferne.** Erst nach Freigabe der Quelle, für alle gleich, ohne Rückschluss auf ihren Geschmack.
24. **Kennung eines Fundus-Werks aus der Wikidata-Nummer.** Die ist fest. Titel, Jahr und Art bleiben korrigierbar, und zwei Geräte vergeben dieselbe Kennung.
25. **Eigenschaften tragen Stärke und Herkunft.** Eine Einschätzung darf nie wie ein Nachweis aussehen.
26. **Neutrale Eigenschaften verwässern den Geschmack nicht.** Sonst hätte das feinere Vokabular alle Punkte gedrückt.
27. **Regler der Empfehlung nur nach Messung ändern.** Sie stammen aus Versuchen an echten Lesern mit vorher festgelegtem Plan. Was keinen Nutzen zeigte, kam nicht hinein, auch wenn die Literatur es nahelegt.
28. **Gewicht der Lage bleibt, bis es Daten gibt.** Es ist eine Annahme, und der Bericht sagt das.
29. **Publikumsnoten sind erlaubt, Popularität nicht.** Freigegeben am 2. Januar 2027. Vorgesehen ist ein kleines Gewicht von 0,25, damit Nischen sichtbar bleiben. Eingebaut wird erst, wenn die Quelle geklärt ist.
30. **Gemeinsamer Schlüssel statt Zertifikat.** Python kann ohne Zusatzpakete keine Zertifikate erzeugen, aber seit 3.13 TLS mit gemeinsamem Schlüssel. Das ist einfacher und beweist gleich beide Seiten.
31. **Signiert wird auf dem PC der Nutzerin.** So muss der Schlüssel nie zu GitHub, und niemand muss Passwörter hinterlegen. Dafür ersetzt ein kleines eigenes Werkzeug Googles `apksigner`. Jeder Bau prüft es gegen das Original.
