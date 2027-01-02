# Für künftige Arbeitssitzungen

Alexandria ist eine private Medienbibliothek für eine Person. Sprache in Oberfläche, Code und Dokumenten: Deutsch. Arbeite nur in diesem Ordner.

## Zuerst lesen
`docs/ARCHITEKTUR.md`, `docs/DESIGN.md`, `docs/ENTSCHEIDUNGEN.md`, `docs/ABGLEICH.md`, `docs/ANDROID.md`, `docs/PLAN-AUSBAU.md`, `docs/AUDIT.md`, `docs/QUELLEN.md`, `docs/GESCHMACK.md`, `docs/AGORA.md`, `docs/EMPFEHLUNG-BERICHT.md`, `docs/HYBRID-BERICHT.md`, `ROADMAP.md`.

## Befehle
- Start: `python starten.py --ohne-browser --daten /tmp/probe` (nie mit `daten/` testen, dort liegen echte Daten)
- Tests: `python -m unittest discover -s tests -t .`
- Tests mit dem echten Profil (nur lokal): `python -m unittest privat.tests.test_profil_faelle`
- Selbsttest wie in der App: `python -m alexandria.selbsttest`
- Vor jedem Commit: `python werkzeuge/repo_pruefen.py`
- Bedienung in fünf Größen: `python werkzeuge/oberflaeche_pruefen.py` (braucht playwright und Chrome)
- Katalog bauen: `python werkzeuge/saat_bauen.py` nach Änderungen an `saat/katalog_quelle.py`, `katalog_zwei.py` oder `deutung.py`
- App signieren: `python werkzeuge/app_signieren.py`, siehe `docs/ANDROID.md`. Der Schlüssel in `privat/signatur/` verlässt den PC nie und wird nie ausgegeben
- Halle: Bilder in `web/bilder/halle-*.webp`, Bewegung in `web/js/licht.js`. Die Skripte `werkzeuge/halle_*.py` und `bogen.py` gehören zur früheren Halle und nicht mehr ausführen.

## Regeln, die nicht verhandelbar sind
1. Keine Laufzeitabhängigkeiten außer Python ab 3.10. Kein Build-Schritt fürs Web.
2. Nichts geht ohne freigegebene Quelle ins Netz. Gesendet werden nur Titel, Kennung, Datum, Saison oder Region. `tests/test_quellen.py` bewacht das.
3. Nichts erfinden. Fehlendes bleibt leer oder „unbekannt“, jede Angabe hat einen Beleg (`beleg`).
4. Angaben mit Quelle „du“ werden nie überschrieben.
5. Nur Bewertungen, Favoriten und „uninteressant“ verändern den Geschmack.
6. Das Erscheinungsjahr beeinflusst keine Punkte.
7. Begründungen nur aus vorhandenen Daten, spoilerfrei. Handlung steht nur in `satz`. Beschreibungen fremder Quellen bleiben eingeklappt.
8. Das Profil (`Alexandria_*_v*.json`) und `privat/` werden nicht geändert und kommen nie ins Repository. Tests nutzen nur das erfundene Profil in `tests/daten/`.
9. Schemaänderung = neue Funktion in `MIGRATIONEN`, `SCHEMA_VERSION` erhöhen, alte nie ändern, Vergleich in `migration.py` ergänzen.

10. Der Kern muss auch auf Android laufen (Chaquopy): nur Standardbibliothek, keine festen Windows-Pfade, kein Zugriff auf Browser oder Dateisystem außerhalb des übergebenen Datenordners.
11. Dauerhaftes wird nur über `buch.py` geändert, nie per UPDATE auf `werk`, `eintrag`, `verlauf` und die übrigen Ansichtstabellen. Die nächste Neuberechnung würde es verwerfen. Die Werk-ID (`uid`) wird nie geändert oder aus Titel, Jahr oder Art berechnet.
12. Popularität (Zahl der Stimmen) bringt nie Punkte. Die Publikumsbewertung darf seit dem 2. Januar 2027 mit der persönlichen Passung kombiniert werden, wenn beide einzeln sichtbar bleiben und das Gewicht aus einem Versuch stammt (`docs/HYBRID-BERICHT.md`). Ohne Daten steht „keine Daten“.
13. Kein Auslesen von Webseiten ohne Erlaubnis (TikTok, Reddit, Kinoportale, Streamingdienste).

14. Nichts annehmen, was die Nutzerin getan hat. Genannt ist nicht gesehen, ausgewählt ist nicht geschaut, wahrscheinlich ist nicht bestätigt.
15. Kein Hochladen, kein Konto, keine kostenpflichtige Ressource ohne ausdrückliche Freigabe.

16. `fundus.db` enthält nie etwas Persönliches und darf jederzeit verschwinden. Persönliches gehört ins Änderungsbuch.
17. Herkunft einer Eigenschaft (belegt, Einschätzung, von dir) bleibt überall sichtbar.
18. Keine Kinonamen, Städte oder Feeds im Repository. Sie stehen in `privat/kinos.json` oder in den Einstellungen.

19. Regler in `empfehlung.py` und `lernen.py` nur nach einem Versuch mit vorher festgelegtem Plan ändern (`forschung/`). `forschung/alt_empfehlung.py` bleibt eingefroren.

## Fallen
- SPARQL-Abfragen prüft `tests/test_fundus.py` nur, wenn `rdflib` installiert ist.
- SQLite schlägt auf dem eingebundenen Ordner der Claude-Sitzung mit „disk I/O error“ fehl. Auf echtem Windows nicht. Zum Testen immer ein Verzeichnis außerhalb nehmen.
- `.bat` und `.ps1` brauchen CRLF und reines ASCII.
- Der eingebettete Python kennt den Projektordner nicht, deshalb `starten.py` statt `-m`.
- Wird ein Titel im Startkatalog korrigiert, muss der Schlüssel in `saat/werk_ids.json` mit umbenannt werden. Die ID bleibt.
- Unter Android werden Dateien eines Pakets erst beim Import entpackt, deshalb `import saat` vor jedem Zugriff auf `saat/*.json`.
