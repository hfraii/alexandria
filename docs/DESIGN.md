# Designkonzept

**Idee.** Eine Bibliothek im Jahr 2150, gebaut aus Sichtbeton, wie ihn die großen Universitätsbauten der Nachkriegszeit hatten, nur weitergedacht. Galerien schwingen um einen Lichthof, in der Ferne gehen Menschen über Brücken. In der Mitte steht ein schweres Tor. Der Knopf öffnet es. Gewählt von der Nutzerin gemeinsam mit Mica (ChatGPT), die Bilder und Bewegung entworfen hat. Die frühere Halle mit Neon liegt in der Git-Marke `neon-halle`.

**Leitplanken**
- Scharf und ruhig. Beton trägt, Licht führt. Nicht orientalisch, kein Cyberpunk.
- Warmes Licht heißt bedienbar. Kaltes Tageslicht ist Umgebung und Tastaturfokus.
- Bewegung ist Atmosphäre und abschaltbar (Optionen, „Halle beleben“). Sie ruht, wenn die Seite nicht zu sehen ist oder das System reduzierte Bewegung wünscht.
- Das Tor steht immer über dem Text. `halle.js` schiebt das Bild dafür passend zu Fenster und Schriftgröße.

| Farbe | Wert | Aufgabe |
|---|---|---|
| Nachtbeton | `#0d1013` | Grund |
| Schalung | `#171b1f` bis `#43494e` | Flächen, Stelen |
| Sichtbeton | `#868d92` | Linien, Relief |
| Lampenlicht | `#ffca8a` | alles Bedienbare und Aktive |
| Glut | `#ffb876` | Rollen, kleine Akzente |
| Tageslicht | `#d4e9ff` | Tastaturfokus, seltene Stelen |
| Papier | `#f1ece3` | Text |

**Technik.** `licht.js` zeichnet eine Szene aus zwei Bildern (zu, offen), `hof.js` taktet sie auf rund 30 Bilder je Sekunde und zeichnet gröber, wenn das Gerät nicht mitkommt. Das Tor braucht 2,8 Sekunden, ein Tippen überspringt es. Ohne Canvas bleibt das Standbild. Die Torkanten stehen als Bildkoordinaten in `licht.js` und gelten nur für diese Bilder. `werkzeuge/halle_rendern.py`, `halle_nachbearbeiten.py` und `bogen.py` gehören zur früheren Halle und würden die Bilder überschreiben.

**Schrift.** Oxanium wirkt technisch und trägt Überschriften und Inschriften. Barlow für alles, was man liest.

**Stelen.** Jedes Werk ohne Cover bekommt eine Betontafel mit Relief und einer leuchtenden Linie, errechnet aus dem Titel. Sieben Reliefs: gestaffelte Tore, Leiterbahnen, Rautenkern, Sechsecke, Archivregal, Schwingung, Terrassen. Die Form sagt die Art: Torform für Anime, Stufen für Serien, glatte Platte für Filme, Kerbe für Bücher, eine abgeschnittene Ecke für Manga, zwei für Spiele, Spitze für Musik.

**Müde bedienbar.** Ein Klick reicht, denn die Lage ist vorbelegt. Ein Satz statt eines Formulars. Der Favorit steht samt Knopf im ersten Bild. Jede Ablehnung ist sofort widerrufbar. Bewegung gibt es nur als Antwort auf einen Klick, und sie entfällt, wenn das System reduzierte Bewegung wünscht.
