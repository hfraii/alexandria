# Änderungen

## 1.0.0 (2. Januar 2027)

- **PC und Handy gleichen sich ab**, verschlüsselt und nur im eigenen WLAN. Koppeln mit einem Code, danach von selbst
- **Dauerhaft signierte Android-App.** Neue Versionen lassen sich über die alte installieren, die Daten bleiben
- Enthält alles aus der Vorschau 0.4: großer Katalog, „Ich vermisse dieses Gefühl“, Agora, Theatre, Anstehend, neues Empfehlungssystem
- Zugriff über den Handybrowser bleibt als Notlösung, ist aber als unverschlüsselt gekennzeichnet

## 0.4.2 (Vorschau, 2. Januar 2027)

- Neues Lernen aus Bewertungen: Der persönliche Maßstab zählt, und Eigenschaften teilen sich den Verdienst
- Gezeigtes bleibt über Wochen im Gedächtnis, ohne den Geschmack zu ändern
- Platz 2 und 3 richten sich stärker nach dem Geschmack
- Versuche, Ergebnisse und Grenzen: `docs/EMPFEHLUNG-BERICHT.md`, nachrechenbar in `forschung/`
- Oberflächenprüfung hängt nicht mehr von der Uhrzeit ab

## 0.4.1 (Vorschau, 1. Januar 2027)

- Der große Katalog lädt jetzt. Die Detailabfrage hing auf Wikidatas neuer Maschine fest, und die Kennung enthielt keine Kontaktadresse
- Wiederaufführungen machen einen Klassiker nicht mehr zur Neuheit
- Bleibt das Laden stecken, steht der Grund auf der Seite

## 0.4.0 (Vorschau, 1. Januar 2027)

**Mehr Werke**
- Startkatalog mit 347 statt 131 Werken, mit deutlich mehr Büchern, Manga und Spielen
- Der große Katalog: Wikidata auf Knopfdruck laden, danach ohne Internet durchsuchen. Ausgelegt auf über 10.000 Werke
- Hattest du einen neuen Katalogtitel schon selbst aufgenommen, werden beide zu einem. Deine Angaben bleiben

**Ich vermisse dieses Gefühl**
- 60 neue Eigenschaften mit Stärke und Herkunft: belegt, eingeschätzt oder von dir
- Empfehlungen nach ausgewählten Eigenschaften eines Lieblingswerks, quer durch alle Medien
- Eigenschaften auf der Werkseite berichtigen

**Entdecken**
- Agora: Popularität, Wachstum, Resonanz und Streit, jeweils einzeln
- Theatre: Spielpläne eigener Kinos, Kinostarts, Vorstellungen merken
- Anstehend: Erinnerungen mit Kalenderdatei, neue Folgen, Fortsetzungen

**Unter der Haube**
- Datenbank Version 3, kommt nur eine Tabelle dazu. Vorher wird wie immer gesichert und verglichen

## 0.3.0 (1. Januar 2027)

**Neue Halle.** Eine Betonbibliothek im Jahr 2150 mit Lichthof, Galerien, Menschen auf den Brücken und einem Tor, das sich wirklich öffnet. Bilder und Bewegung von Mica (ChatGPT).

- Farben der ganzen Oberfläche passend dazu: Beton und warmes Licht statt Obsidian und Neontürkis
- Tippen überspringt das Öffnen des Tors
- Optionen: „Halle beleben“ abschalten, spart Akku
- Hades und Citizen Sleeper gelten nicht mehr als anspruchslos

## 0.2.0 (1. Januar 2027)

Fundament für die Handy-App und den Abgleich.

**Ehrlichere Daten**
- Im Profil genannte Titel gelten nicht mehr als abgeschlossen. Sie heißen „genannt“, bis du „ganz“, „teilweise“ oder „noch nicht“ sagst.
- „Den schaue ich“ setzt nicht mehr „mittendrin“. Beim nächsten Besuch fragt die Halle einmal leise nach.
- Deutsche Tonspuren ohne Beleg heißen „wahrscheinlich“, und nebenbei gehen bestätigte vor.
- Neue Seite „Kurz klären“ mit Ein-Klick-Antworten

**Fundament**
- Jedes Werk hat eine unveränderliche Kennung. Titel, Originaltitel, Jahr und Art sind berichtigbar.
- Änderungsbuch statt Überschreiben, dazu die vollständige Abgleichslogik (noch ohne Netzverbindung)
- Dubletten: gleiche externe Kennung wird zusammengeführt, gleicher Name nur vorgeschlagen
- Papierkorb statt endgültigem Löschen
- Umstellung der Datenbank mit Sicherung, Probe an einer Kopie und Vergleich
- Der Startkatalog lässt sich jetzt mit neuen Programmversionen ergänzen.

**Android und Repository**
- App-Projekt mit Chaquopy, Selbsttest und automatischem Bau. Die Probefassung läuft im Emulator, auch offline und nach einem Neustart.
- Halle im Hochformat: Das Tor steht frei über dem Text, die Leiste unten ist lesbar und ohne Leerraum.
- Persönliches liegt getrennt in `privat/`, Tests nutzen ein erfundenes Profil, ein Prüfskript wacht darüber.

## 0.1.1 (1. Januar 2027)

Neue Gestaltung: schärfer, kantiger, mit Neon.

- Halle neu gebaut: kantiges Monolith-Tor, Neonlinien in Türkis, Magenta nur im Tor, Bücher und Stein im warmen Licht
- Bilder mit 3200 × 1800 statt 1920 × 1080 Pixeln, fürs Handy 1290 × 2580
- Schriften Oxanium und Barlow statt Marcellus und Alegreya Sans
- Stelen mit Leiterbahnen, Archivregalen, Toren und Gittern statt Sternen und Hufeisenbögen
- Fleckige Steintextur entfernt

## 0.1.0 (1. Januar 2027)

Erste nutzbare Version.

- Bibliothek mit Profil, Watchlist und 131 Werken in sieben Arten
- Empfehlungen aus Situation, Geschmack, Watchlist, Optik und Verfügbarkeit, mit Begründung und offener Rechnung
- Vier Arten der Rückmeldung, alle rückgängig zu machen
- Seitenweg gegen die Filterblase
- Fünf Online-Quellen, einzeln freizugeben, mit Herkunft je Angabe
- Tägliche Sicherung, Wiederherstellung, Export und Import
- Kopplung von Handys im Heimnetz
- Gerenderte Halle, gezeichnete Stelen für Werke ohne Cover
- Starter für Windows
