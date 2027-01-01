"""Redaktioneller Startkatalog. Erzeugt saat/katalog.json (werkzeuge/saat_bauen.py).

Zeile: titel | original | art | jahr | minuten | folgen | staffeln | status | ende | ton_de |
       anspruch | schwere | bild | wirkungen | merkmale | satz | hürde
- minuten: Film = Gesamtlänge, Serie/Anime = je Folge, sonst leer
- status: fertig laufend abgesetzt unbekannt -   | ende: rund offen unbekannt
- ton_de: ja nein teilweise unbekannt (- bei Büchern, Manga, Spielen, Musik).
  "ja" ohne Beleg unten gilt in der Anwendung nur als "wahrscheinlich".
- anspruch/schwere/bild: 1 bis 3, redaktionelle Einschätzung
- "?" oder leer = nicht bekannt. Es wird nichts geraten.

Die unveränderlichen Werk-IDs stehen in saat/werk_ids.json. Wird hier ein Titel korrigiert, muss der
Schlüssel dort mitgeändert werden, die ID selbst nie. saat_bauen.py prüft das.
"""
WERKE = """
Attack on Titan|Shingeki no Kyojin|anime|2013|24||4|fertig|rund|ja|2|3|3|spannung,bewegt,abtauchen|dark_fantasy,politik,konflikt_nah,epische_musik,survival,kompetenz,freiheit,ebenbuertig,action|Die letzte Menschheit lebt hinter Mauern und weiß nicht, warum.|Sehr brutal. Das Ende wird unter Fans kontrovers diskutiert.
Claymore||anime|2007|24|26|1|fertig|offen|unbekannt|2|3|2|spannung|dark_fantasy,ebenbuertig,magie_kosten,kompetenz,action|Halb menschliche Kriegerinnen jagen Monster und bezahlen jede Kraft mit sich selbst.|Der Anime endet vor dem Manga und anders als dieser.
Cowboy Bebop||anime|1998|24|26|1|fertig|rund|ja|2|2|3|abtauchen,lachen,bewegt|sf,stil,figuren_reibung,situationskomik,chemie|Vier Kopfgeldjäger, ein Hund, kein Geld und sehr guter Jazz.|
Cyberpunk: Edgerunners 2||anime|2026||10|1|fertig|unbekannt|unbekannt|2|3|3|spannung,bewegt|sf,technik,stil,action,extravagant|Neue Crew, neue Geschichte in Night City. Vorwissen ist nicht nötig.|
Cyberpunk: Edgerunners||anime|2022|25|10|1|fertig|rund|ja|2|3|3|bewegt,spannung|sf,technik,stil,extravagant,action,chemie|Ein Schüler ersetzt Stück für Stück sich selbst.|
Dorohedoro||anime|2020|24||?|unbekannt|unbekannt|unbekannt|2|2|3|lachen,spannung|dark_fantasy,stil,situationskomik,figuren_reibung,action|Ein Mann mit Echsenkopf sucht seinen Zauberer und liebt Gyoza.|Sehr blutig.
Fool Night|Fūru Naito|anime|2026|26|12|1|unbekannt|unbekannt|unbekannt|2|3|3|bewegt,spannung|sf,politik,stil,trist|Die Sonne ist verschwunden, und wer arm ist, kann sich in eine Pflanze verwandeln lassen.|Eine zweite Staffel war bei der Recherche nicht angekündigt.
Frieren|Sōsō no Frieren|anime|2023|24||?|laufend|offen|ja|1|2|3|geborgen,bewegt|fantasy,stil,figuren_reibung,entdeckung,epische_musik|Was nach dem großen Abenteuer übrig bleibt, wenn man tausend Jahre lebt.|Ruhiges Tempo.
Fullmetal Alchemist: Brotherhood|Hagane no Renkinjutsushi: Fullmetal Alchemist|anime|2009|24|64|1|fertig|rund|ja|2|2|2|abtauchen,spannung|fantasy,magie_kosten,politik,technik,konflikt_nah,epische_musik|Die zweite Verfilmung, die dem Manga bis zum Schluss folgt.|
Fullmetal Alchemist|Hagane no Renkinjutsushi|anime|2003|24|51|1|fertig|rund|ja|2|2|2|abtauchen,bewegt|fantasy,magie_kosten,politik,technik,konflikt_nah,freiheit|Zwei Brüder zahlen für einen verbotenen Versuch und suchen den Preis zurück.|
Great Pretender||anime|2020|24|23|1|fertig|rund|ja|1|1|3|lachen,spannung|figuren_reibung,situationskomik,stil,leicht,bunt|Ein kleiner Trickbetrüger gerät an einen großen.|Sehr farbig gestaltet.
Jujutsu Kaisen||anime|2020|24||?|laufend|unbekannt|ja|1|2|3|spannung,lachen|dark_fantasy,magie_kosten,action,situationskomik,figuren_reibung|Ein Junge schluckt einen Fluch und landet an einer sehr speziellen Schule.|
Neon Genesis Evangelion|Shin Seiki Evangelion|anime|1995|24|26|1|fertig|offen|ja|3|3|3|bewegt,staunen|sf,stil,monumental,epische_musik,konflikt_nah,technik|Jugendliche steuern Kolosse und zerbrechen an dem, was man ihnen verschweigt.|Das Serienende ist absichtlich ungewöhnlich.
Pluto||anime|2023|60|8|1|fertig|rund|ja|3|3|3|bewegt,spannung|sf,ermittlung,politik,technik|Ein Roboter-Ermittler steht selbst auf der Todesliste.|
Psycho-Pass||anime|2012|23|22|1|fertig|rund|ja|3|3|2|spannung|sf,politik,ermittlung,ideologie_verbuendete,technik|Ein System misst, wer zum Verbrecher wird. Die Polizei hält nur die Waffe.|Angaben gelten für Staffel eins.
The Apothecary Diaries|Kusuriya no Hitorigoto|anime|2023|24||?|laufend|offen|ja|1|1|3|geborgen,spannung|medizin,ermittlung,politik,situationskomik,ebenbuertig,extravagant,kompetenz|Eine Apothekerin löst am Kaiserhof Fälle, obwohl sie nur ihre Ruhe wollte.|
Vinland Saga||anime|2019|24|48|2|unbekannt|offen|ja|2|3|2|bewegt,abtauchen|konflikt_nah,politik,kulturen,freiheit,entdeckung|Ein Junge wächst auf Rache heran und steht irgendwann ohne sie da.|Der Manga geht weiter.
A Memory Called Empire|A Memory Called Empire|buch|2019||||-|rund|-|3|2|-|abtauchen,spannung|sf,politik,diplomatie,kulturen,ermittlung,monumental|Eine Botschafterin kommt in das Imperium, das ihre Heimat schlucken möchte.|
Ancillary Justice|Ancillary Justice|buch|2013||||-|rund|-|3|2|-|abtauchen,staunen|sf,politik,kulturen,freiheit,ideologie_verbuendete|Eine Soldatin war einmal ein ganzes Raumschiff.|Erster Band einer Trilogie.
Der Marsianer|The Martian|buch|2011||||-|rund|-|1|1|-|lachen,spannung|sf,survival,kompetenz,technik,situationskomik|Allein auf dem Mars, mit Kartoffeln und Galgenhumor.|
Der Wüstenplanet|Dune|buch|1965||||-|rund|-|3|2|-|abtauchen,staunen|sf,politik,kulturen,monumental,konflikt_nah|Der Roman hinter den Filmen, mit allen Gedanken hinter den Gesten.|
Die Flüsse von London|Rivers of London|buch|2011||||-|rund|-|1|1|-|lachen,spannung|fantasy,ermittlung,situationskomik,magie_kosten|Ein Streifenpolizist verhört einen Geist und wird Zauberlehrling.|Erster Band einer Reihe.
Die Lügen des Locke Lamora|The Lies of Locke Lamora|buch|2006||||-|rund|-|2|2|-|spannung,lachen|fantasy,figuren_reibung,situationskomik,monumental,piraten|Edle Diebe in einer Stadt aus fremdem Glas.|Die Reihe ist nicht abgeschlossen, Band eins funktioniert allein.
Die Stadt aus Messing|The City of Brass|buch|2017||||-|offen|-|2|2|-|abtauchen,staunen|fantasy,politik,kulturen,orient_architektur,monumental|Eine Trickbetrügerin aus Kairo landet in der Stadt der Dschinn.|Romanze vorhanden, aber nicht Hauptsache. Erster Band einer Trilogie.
Ender's Game|Ender's Game|buch|1985||||-|rund|-|2|2|-|spannung,abtauchen|sf,konflikt_nah,kompetenz,technik,wettkampf|Kinder lernen den Krieg als Spiel.|
Ender's Shadow|Ender's Shadow|buch|1999||||-|rund|-|2|2|-|spannung,abtauchen|sf,konflikt_nah,kompetenz,ideologie_verbuendete|Dieselbe Kampfschule, gesehen von dem, der alles durchschaut.|
Neuromancer|Neuromancer|buch|1984||||-|rund|-|3|2|-|abtauchen|sf,technik,stil|Ein ausgebrannter Hacker bekommt einen letzten Auftrag.|Dichte, sperrige Sprache.
Piranesi|Piranesi|buch|2020||||-|rund|-|2|2|-|staunen,bewegt|fantasy,monumental,ermittlung,entdeckung|Ein Mann lebt in einem Haus aus endlosen Hallen und führt Buch.|Kurz.
A Clockwork Orange||film|1971|136|||-|offen|ja|3|3|3|bewegt|sf,abstossend,provokation|Ein Gewalttäter soll umerzogen werden.|
Akira||film|1988|124|||-|offen|ja|3|3|3|staunen,spannung|sf,stil,politik,monumental,kulturmusik|Neo-Tokio kurz vor der nächsten Explosion.|
Alien: Covenant||film|2017|122|||-|offen|ja|2|3|3|spannung|sf,horror,verschenkt|Ein Kolonieschiff folgt einem Signal.|
Alita: Battle Angel||film|2019|122|||-|offen|ja|1|2|3|spannung|sf,action,romanze_dominant,technik|Eine Cyborg-Frau erwacht ohne Erinnerung.|
Annihilation||film|2018|115|||-|offen|ja|3|3|3|staunen,spannung|sf,horror,entdeckung,stil|Fünf Frauen gehen in eine Zone, aus der kaum jemand zurückkommt.|
Arrival||film|2016|116|||-|rund|ja|3|2|3|staunen,bewegt|sf,kulturen,kompetenz,monumental,stil|Eine Linguistin soll herausfinden, was die Besucher wollen.|Ruhig.
Black Panther: Wakanda Forever||film|2022|162|||-|offen|ja|2|2|3|bewegt,staunen|komfort,sf,politik,kulturen,extravagant,kulturmusik,epische_musik|Ein Reich in Trauer trifft auf ein zweites, das sich verborgen hielt.|
Black Panther||film|2018|135|||-|rund|ja|1|1|3|staunen,geborgen|komfort,sf,politik,kulturen,extravagant,kulturmusik,epische_musik,ideologie_verbuendete|Ein verborgenes Königreich streitet darüber, was es der Welt schuldet.|
Blade Runner||film|1982|117|||-|offen|ja|3|2|3|staunen|sf,stil,monumental,distanz|Ein Ermittler jagt künstliche Menschen durch den Regen.|
Der Junge und der Reiher|Kimitachi wa Dō Ikiru ka|film|2023|124|||-|offen|ja|3|2|3|staunen,bewegt|fantasy,stil,entdeckung,extravagant|Ein trauernder Junge folgt einem unverschämten Reiher in einen Turm.|Traumlogik statt klarer Handlung.
Die Mumie|The Mummy|film|1999|125|||-|rund|ja|1|1|2|lachen,spannung,geborgen|action,situationskomik,chemie,monumental,orient_architektur,entdeckung,leicht|Eine Bibliothekarin, ein Abenteurer und ein sehr schlecht gelaunter Priester.|
Die Tribute von Panem: The Hunger Games|The Hunger Games|film|2012|142|||-|rund|ja|1|2|2|spannung|sf,politik,survival,wettkampf,konflikt_nah|Ein Staat hält seine Distrikte mit einer Fernsehshow auf Leben und Tod gefügig.|
District 9||film|2009|112|||-|offen|ja|2|3|2|spannung,bewegt|sf,politik,kulturen,technik|Außerirdische landen in Johannesburg und kommen ins Lager.|
Drachenzähmen leicht gemacht 3: Die geheime Welt|How to Train Your Dragon: The Hidden World|film|2019|104|||-|rund|ja|1|2|3|staunen,geborgen,bewegt|fantasy,entdeckung,epische_musik,leicht|Der Abschied von einer Freundschaft, die mit einem Absturz begann.|Dritter Teil.
Dune: Part One|Dune|film|2021|155|||-|offen|ja|2|2|3|staunen,abtauchen|sf,politik,monumental,kulturen,stil,epische_musik,konflikt_nah,kulturmusik,orient_architektur|Ein Adelshaus übernimmt einen Wüstenplaneten, auf dem jede Geste Politik ist.|Erzählt nur die erste Hälfte des Romans.
Dune: Part Two||film|2024|166|||-|offen|ja|2|2|3|staunen,abtauchen,spannung|sf,politik,monumental,kulturen,stil,epische_musik,konflikt_nah,kulturmusik,orient_architektur|Aus Zuflucht wird ein Krieg, und aus einem Jungen ein Symbol, das ihm nicht mehr gehört.|Setzt Teil eins voraus.
Edge of Tomorrow||film|2014|113|||-|rund|ja|1|1|2|spannung,lachen|sf,action,ebenbuertig,kompetenz,situationskomik|Ein Feigling stirbt am selben Tag so oft, bis er etwas kann.|
Everything Everywhere All at Once||film|2022|139|||-|rund|ja|2|2|3|lachen,bewegt,staunen|sf,extravagant,situationskomik,bunt,figuren_reibung|Die Steuerprüfung gerät außer Kontrolle, in allen Universen.|Sehr voll und schnell.
Fluch der Karibik|Pirates of the Caribbean: The Curse of the Black Pearl|film|2003|143|||-|rund|ja|1|1|2|lachen,spannung,geborgen|piraten,situationskomik,figuren_reibung,action,epische_musik,leicht|Ein Pirat ohne Schiff und eine Crew, die nicht sterben kann.|
Ghost in the Shell|Kōkaku Kidōtai|film|1995|83|||-|offen|ja|3|2|3|staunen|sf,technik,stil,politik,ermittlung,monumental|Eine Ermittlerin mit künstlichem Körper jagt jemanden ohne einen.|
Guardians of the Galaxy||film|2014|121|||-|rund|ja|1|1|2|lachen,geborgen|komfort,sf,leicht,figuren_reibung,situationskomik,begleiter,bunt|Fünf Leute, die einander nicht leiden können, retten versehentlich etwas.|
Havoc||film|2025|107|||-|rund|ja|1|3|2|spannung|action,ermittlung|Ein kaputter Polizist prügelt sich durch eine noch kaputtere Stadt.|Sehr brutal.
I Am Legend||film|2007|101|||-|rund|ja|1|3|2|spannung|sf,zombies,survival|Ein Mann und sein Hund in einem leeren New York.|
Inception||film|2010|148|||-|offen|ja|2|2|3|staunen|sf,monumental,trist|Diebe steigen in Träume ein.|
Königreich der Himmel|Kingdom of Heaven|film|2005|144|||-|rund|ja|2|2|3|staunen,spannung|politik,kulturen,monumental,orient_architektur,konflikt_nah,epische_musik,diplomatie|Jerusalem zwischen zwei Herrschern, die beide den Frieden verstehen.|Der deutlich längere Director's Cut gilt vielen als die bessere Fassung (Meinung).
Mad Max: Fury Road||film|2015|120|||-|rund|ja|1|2|3|spannung,staunen|sf,action,stil,extravagant,ebenbuertig,freiheit,epische_musik|Zwei Stunden Flucht, und jede Karre ist ein Kunstwerk.|
Nimona||film|2023|101|||-|rund|ja|1|2|3|lachen,bewegt,staunen|sf,fantasy,stil,figuren_reibung,situationskomik,ideologie_verbuendete|Ein verstoßener Ritter bekommt ungefragt eine gestaltwandelnde Komplizin.|
Pacific Rim||film|2013|131|||-|rund|ja|1|1|3|staunen,spannung|sf,action,monumental,technik,epische_musik,ebenbuertig|Zwei Köpfe steuern einen Koloss gegen Dinge, die aus dem Meer kommen.|
Prinzessin Mononoke|Mononoke-hime|film|1997|134|||-|rund|ja|2|2|3|staunen,bewegt|fantasy,politik,ebenbuertig,konflikt_nah,epische_musik,magie_kosten|Ein Krieg zwischen Wald und Eisenhütte, bei dem beide Seiten recht haben.|
Snowpiercer||film|2013|126|||-|offen|ja|2|3|3|spannung|sf,politik,survival,extravagant,action|Die letzte Menschheit in einem Zug, sortiert nach Wagen.|
Straw||film|2025|105|||-|rund|ja|1|3|1|bewegt,spannung|konflikt_nah|Eine alleinerziehende Mutter hat einen Tag, an dem nichts mehr hält.|Emotional sehr belastend.
The Addams Family||film|1991|99|||-|rund|ja|1|1|2|lachen,geborgen|extravagant,stil,chemie,ebenbuertig,situationskomik,leicht,komfort|Eine Familie, in der alle seltsam sind und niemand unglücklich.|
The Return of the First Avenger|Captain America: The Winter Soldier|film|2014|136|||-|rund|ja|1|1|2|spannung,geborgen|komfort,action,politik,ideologie_verbuendete,kompetenz|Der Marvel-Film, der eigentlich ein Politthriller ist.|
The Woman King||film|2022|135|||-|rund|ja|1|2|3|spannung,bewegt|kulturen,politik,action,ebenbuertig,kompetenz,epische_musik,kulturmusik|Die Kriegerinnen von Dahomey bilden eine neue Generation aus.|Einige historische Punkte sind unter Fachleuten umstritten.
Thor: Tag der Entscheidung|Thor: Ragnarok|film|2017|131|||-|offen|ja|1|1|3|lachen,geborgen|komfort,leicht,situationskomik,figuren_reibung,extravagant,bunt|Thor verliert Hammer und Haare und gewinnt an Humor.|
Thunderbolts*||film|2025|127|||-|offen|ja|1|2|2|lachen,bewegt|action,figuren_reibung,chemie,situationskomik|Ausrangierte Agenten merken, dass man sie gemeinsam entsorgen wollte.|
Train to Busan|Busanhaeng|film|2016|118|||-|rund|ja|1|3|2|spannung,bewegt|zombies,survival,horror|Ein Zug, eine Seuche und ein Vater, der zu spät merkt, was zählt.|
X-Men: Erste Entscheidung|X-Men: First Class|film|2011|132|||-|rund|ja|1|2|2|spannung,bewegt|ideologie_verbuendete,ebenbuertig,alt_geschichte,politik,chemie|Charles und Erik, bevor sie Gegner wurden.|
Berserk||manga|1989||||laufend|unbekannt|-|3|3|3|abtauchen,bewegt|dark_fantasy,stil,monumental,magie_kosten,freiheit,konflikt_nah|Ein Söldner mit einem Schwert, das eher ein Stück Eisen ist, gegen sein Schicksal.|Extreme Gewalt, auch sexualisierte.
Blame!|Blame!|manga|1997||||fertig|offen|-|3|2|3|staunen|sf,monumental,stil,technik|Ein schweigender Mann in einem Bauwerk, das nie aufhört.|Kaum Text, wenig Erklärung.
Dungeon Meshi|Delicious in Dungeon|manga|2014||||fertig|rund|-|1|1|2|lachen,abtauchen|fantasy,situationskomik,figuren_reibung,entdeckung,survival|Eine Gruppe kocht sich durch den Dungeon.|
Fool Night (Manga)|Fūru Naito|manga|2020||||laufend|unbekannt|-|2|3|3|bewegt|sf,politik,stil,trist|Die Vorlage zum Anime, seit 2020 in Big Comic Superior.|Noch nicht abgeschlossen.
Nausicaä aus dem Tal der Winde|Kaze no Tani no Nausicaä|manga|1982||||fertig|rund|-|3|2|3|abtauchen,staunen|sf,politik,konflikt_nah,entdeckung,stil|Viel mehr Krieg und Politik, als der Film zeigen konnte.|
Witch Hat Atelier|Tongari Bōshi no Atorie|manga|2016||||laufend|unbekannt|-|1|1|3|staunen,geborgen|fantasy,stil,magie_kosten,extravagant|Magie wird gezeichnet, und genau das darf niemand wissen.|Noch nicht abgeschlossen.
Arcane (Serienmusik)||musik|2021||||-|-|-|1|1|-|abtauchen,spannung|epische_musik,stil|Für alles, was Antrieb braucht.|
Assassin's Creed Origins (Spielmusik)||musik|2017||||-|-|-|1|1|-|abtauchen,staunen|kulturmusik,orient_architektur,epische_musik|Wüste, Tempel, Weite.|
Black Panther: Wakanda Forever (Filmmusik)||musik|2022||||-|-|-|1|1|-|staunen,bewegt|epische_musik,kulturmusik,kulturen|Zwei Reiche, zwei Klangwelten.|
Dune (Filmmusik)|Dune|musik|2021||||-|-|-|1|1|-|staunen|epische_musik,kulturmusik,monumental,sf|Kriegsrufe und Sand, auch ohne Bild.|
The White Lotus (Serienmusik)||musik|2021||||-|-|-|1|1|-|lachen,abtauchen|stil,extravagant|Nervös, schräg, perfekt zum Laufen durch eine fremde Stadt.|
100 Days of Deception|100-irui Geojitmal|serie|2026|70|16|1|fertig|unbekannt|unbekannt|3|2|3|spannung,bewegt|politik,kulturen,konflikt_nah,ermittlung,chemie|1932 in Gyeongseong: Eine Taschendiebin soll die Kolonialverwaltung ausspionieren.|Quellen nennen 42 bis 74 Minuten je Folge.
Akte X|The X-Files|serie|1993|45|||fertig|offen|ja|2|2|2|spannung|ermittlung,sf,horror,figuren_reibung,chemie,ebenbuertig|Zwei FBI-Leute, ein Keller, und eine von beiden glaubt kein Wort.|Die große Rahmenhandlung verläuft sich (Meinung). Einzelfälle funktionieren.
Andor||serie|2022|45|24|2|fertig|rund|ja|3|2|3|spannung,bewegt|sf,politik,konflikt_nah,monumental,ideologie_verbuendete,kompetenz,stil|Wie aus einem Dieb ein Rebell wird, Büroflur für Büroflur.|Beginnt langsam.
Arcane||serie|2021|41|18|2|fertig|rund|ja|2|3|3|bewegt,staunen,abtauchen|sf,fantasy,politik,stil,extravagant,ideologie_verbuendete,figuren_reibung,epische_musik,technik,chemie|Zwei Städte, zwei Schwestern und eine Erfindung, die beides zerreißt.|
Battlestar Galactica||serie|2004|44|||fertig|rund|ja|3|3|2|spannung,bewegt|sf,politik,konflikt_nah,survival,epische_musik,kompetenz,kulturmusik|Der Rest der Menschheit auf der Flucht, mit Wahlen, Streiks und Verrätern.|Der Schluss spaltet das Publikum (Meinung).
Black Sails||serie|2014|55|38|4|fertig|rund|ja|2|2|3|spannung,abtauchen|piraten,politik,ebenbuertig,ideologie_verbuendete,figuren_reibung|Piraten als politische Bewegung, lange vor der Schatzinsel.|Die erste Staffel braucht Anlauf.
Blue Eye Samurai||serie|2023|50|||laufend|offen|ja|2|3|3|spannung,staunen|stil,action,kompetenz,ebenbuertig,kulturen|Eine Schwertkämpferin sucht vier Männer, um sie zu töten.|Brutal. Noch nicht abgeschlossen.
Bridgerton||serie|2020|60||?|laufend|offen|ja|1|1|3|geborgen,lachen|leicht,romanze_dominant,extravagant,chemie|Ballsaison, Klatschblatt und Kleider, die mehr sagen als die Dialoge.|Romanze steht im Zentrum.
Brooklyn Nine-Nine||serie|2013|22|153|8|fertig|rund|ja|1|1|1|lachen,geborgen|leicht,situationskomik,figuren_reibung,komfort|Ein Revier voller Gegensätze und ein Chef, der keine Miene verzieht.|
Carol & the End of the World||serie|2023|30|10|1|fertig|rund|unbekannt|2|2|2|geborgen,bewegt|stil,situationskomik|Die Welt geht unter, alle feiern. Carol möchte einfach ins Büro.|Ruhig und melancholisch, kein Spannungsbogen.
Chernobyl||serie|2019|65|5|1|fertig|rund|ja|2|3|3|spannung,bewegt|politik,kompetenz,technik,konflikt_nah|Fünf Folgen über den Preis von Lügen in einem System, das keine Fehler kennt.|Schwere Kost, körperlich wie politisch.
Cowboy Bebop (Realserie)|Cowboy Bebop|serie|2021|45|10|1|abgesetzt|offen|ja|1|2|2|spannung,lachen|sf,figuren_reibung,action,extravagant|Die Netflix-Neuverfilmung mit echten Darstellern.|Nach einer Staffel abgesetzt.
Dead-End Job||serie|2026|58|8|1|fertig|unbekannt|ja|2|2|2|spannung|horror,survival,fantasy|Ein absurd gut bezahlter Nebenjob, bei dem jede Schicht die letzte sein kann.|
Der dunkle Kristall: Ära des Widerstands|The Dark Crystal: Age of Resistance|serie|2019|52|10|1|abgesetzt|offen|ja|2|2|3|staunen,abtauchen|dark_fantasy,stil,extravagant,politik,kulturen|Puppen, und trotzdem eine der prächtigsten Fantasywelten im Fernsehen.|Nach einer Staffel abgesetzt. Der Film von 1982 spielt danach.
Dr. House|House|serie|2004|43|177|8|fertig|rund|ja|1|2|1|spannung,lachen|medizin,ermittlung,figuren_reibung,kompetenz|Medizin als Krimi, mit dem unhöflichsten Detektiv im Haus.|
For All Mankind||serie|2019|55|||laufend|offen|ja|2|2|2|spannung,bewegt|alt_geschichte,sf,politik,technik,kompetenz,entdeckung|Die Sowjets landen zuerst auf dem Mond, und das Rennen hört nie auf.|
Game of Thrones||serie|2011|57|73|8|fertig|rund|ja|2|3|3|spannung,abtauchen|fantasy,politik,konflikt_nah,verschenkt|Familien kämpfen um einen Thron.|
Good Omens||serie|2019|50|||unbekannt|unbekannt|ja|1|1|2|lachen,geborgen|fantasy,figuren_reibung,chemie,ideologie_verbuendete|Ein Engel und ein Dämon haben sich an die Erde gewöhnt.|
House of the Dragon||serie|2022|60|||laufend|offen|ja|2|3|3|spannung|fantasy,politik,monumental,konflikt_nah|Eine Familie zerlegt sich und ein Reich gleich mit.|Aus der Welt von Game of Thrones, noch nicht abgeschlossen.
Mindhunter||serie|2017|50|19|2|abgesetzt|offen|ja|3|2|3|spannung|ermittlung,figuren_reibung,kompetenz,ideologie_verbuendete|Zwei FBI-Männer und eine Psychologin lernen, Mördern zuzuhören.|Nach Staffel zwei nicht fortgesetzt, Fäden bleiben offen.
Modern Family||serie|2009|22|250|11|fertig|rund|ja|1|1|1|lachen,geborgen|komfort,leicht,situationskomik,figuren_reibung|Drei Haushalte, eine Familie und viele Blicke in die Kamera.|
Physical: 100|Pijikeol: 100|serie|2023|60||?|unbekannt|unbekannt|unbekannt|1|1|2|spannung|wettkampf,monumental,survival|Hundert Körper, hundert Gipsbüsten, eine Siegerin oder ein Sieger.|
Resident Alien||serie|2021|43|44|4|abgesetzt|rund|ja|1|1|2|lachen,geborgen|sf,situationskomik,figuren_reibung,leicht|Ein Außerirdischer spielt Kleinstadtarzt und nimmt alles sehr ernst.|Nach Staffel vier beendet. Laut Serienschöpfer wurde sie als Abschluss geschrieben.
Severance||serie|2022|50||?|laufend|unbekannt|ja|3|2|3|spannung,staunen|sf,stil,monumental,ermittlung,freiheit|Bei der Arbeit weißt du nichts von zu Hause, und umgekehrt.|Noch nicht abgeschlossen.
Shōgun|Shōgun|serie|2024|58|10|1|laufend|rund|teilweise|3|2|3|spannung,staunen|politik,kulturen,ebenbuertig,monumental,konflikt_nah,diplomatie|Ein Seemann strandet in Japan und wird zur Figur in einem viel klügeren Spiel.|Auch in der deutschen Fassung bleibt viel Japanisch mit Untertiteln.
Squid Game||serie|2021|55|22|3|fertig|rund|ja|1|3|3|spannung|survival,wettkampf,politik,extravagant|Kinderspiele, bei denen Schulden mit dem Leben bezahlt werden.|Das Ende wird unterschiedlich aufgenommen (Meinung).
Star Trek: Deep Space Nine||serie|1993|45|176|7|fertig|rund|ja|2|2|1|abtauchen|sf,politik,diplomatie,kulturen,ideologie_verbuendete,konflikt_nah|Eine Raumstation zwischen Besatzern, Befreiten und Götterglaube.|Gewinnt deutlich ab der dritten Staffel (Meinung).
The Expanse||serie|2015|45|62|6|fertig|offen|ja|3|2|2|spannung,abtauchen|sf,politik,kulturen,technik,ideologie_verbuendete,ermittlung,begleiter|Erde, Mars und Gürtel stehen vor einem Krieg, und eine kleine Crew steht dazwischen.|Die Romane gehen weiter als die Serie.
The Last of Us||serie|2023|55|||laufend|offen|ja|2|3|3|bewegt,spannung|zombies,survival,horror,chemie|Ein Schmuggler und ein Mädchen quer durch ein verlorenes Land.|Noch nicht abgeschlossen.
The Pitt||serie|2025|50||?|laufend|unbekannt|ja|2|2|2|spannung,bewegt|medizin,kompetenz,figuren_reibung|Eine Schicht in der Notaufnahme, eine Folge pro Stunde.|
The Walking Dead||serie|2010|44|177|11|fertig|offen|ja|2|3|2|spannung|zombies,survival,horror,konflikt_nah,politik|Nach dem Ende der Welt sind die Toten das kleinere Problem.|Sehr lang, mit deutlichen Durchhängern. Ableger führen Fäden weiter.
True Detective||serie|2014|55||4|unbekannt|rund|ja|3|3|3|spannung|ermittlung,figuren_reibung,stil,ideologie_verbuendete|Zwei Ermittler, siebzehn Jahre, ein Fall. Jede Staffel erzählt für sich.|Die Staffeln unterscheiden sich stark.
What We Do in the Shadows||serie|2019|25|61|6|fertig|rund|ja|1|1|2|lachen|situationskomik,figuren_reibung,fantasy,leicht|Vampire auf Staten Island, begleitet von einem Kamerateam.|Humor teils derb.
Assassin's Creed Origins||spiel|2017||||-|rund|-|1|2|3|abtauchen,staunen|monumental,orient_architektur,entdeckung,looten,action,politik|Ägypten zur Zeit Kleopatras, und jede Pyramide ist begehbar.|
Baldur's Gate 3||spiel|2023||||-|rund|-|3|2|3|abtauchen,lachen,bewegt|fantasy,begleiter,builds,konsequenzen,diplomatie,figuren_reibung,chemie,ebenbuertig,situationskomik|Eine Zweckgemeinschaft mit Parasit im Kopf und erstaunlich viel Charme.|Lang. Lohnt sich in Etappen.
Citizen Sleeper||spiel|2022||||-|rund|-|2|2|2|abtauchen,bewegt|sf,begleiter,konsequenzen,freiheit,survival|Ein geflohenes Bewusstsein richtet sich auf einer Raumstation ein.|Viel Text.
Clair Obscur: Expedition 33||spiel|2025||||-|rund|-|2|3|3|staunen,bewegt|dark_fantasy,stil,monumental,extravagant,epische_musik,begleiter|Jedes Jahr löscht eine Malerin einen Jahrgang aus. Dieses Jahr gehst du hin.|
Cyberpunk 2077||spiel|2020||||-|offen|-|2|3|3|abtauchen,spannung|sf,technik,builds,looten,stil,extravagant,begleiter,konsequenzen|Night City zum Selberlaufen, mit einem toten Rockstar im Kopf.|
Disco Elysium: The Final Cut||spiel|2021||||-|rund|-|3|3|3|bewegt,lachen|ermittlung,politik,situationskomik,stil,konsequenzen,figuren_reibung|Ein Polizist ohne Gedächtnis streitet mit den Stimmen in seinem Kopf.|Sehr viel Text.
Dragon Age II||spiel|2011||||-|offen|-|2|2|1|abtauchen,bewegt|fantasy,politik,begleiter,ideologie_verbuendete,konflikt_nah,figuren_reibung|Zehn Jahre in einer Stadt, die langsam an ihren Lagern zerbricht.|
Dragon Age: Inquisition||spiel|2014||||-|offen|-|2|2|2|abtauchen|fantasy,politik,begleiter,diplomatie,builds,konsequenzen,monumental|Du führst eine Organisation, an deren Spitze du nie stehen wolltest.|
Dragon Age: Origins||spiel|2009||||-|rund|-|2|2|1|abtauchen,bewegt|dark_fantasy,politik,begleiter,diplomatie,builds,konsequenzen,magie_kosten,konflikt_nah|Ein sterbender Orden, ein zerstrittenes Reich und ein Lager voller Gegensätze.|
Fallout 3||spiel|2008||||-|rund|-|2|2|1|abtauchen,spannung|sf,survival,looten,konsequenzen,builds,alt_geschichte,entdeckung|Ein Atombunker öffnet sich, und draußen wartet eine zerstörte Zukunft im Stil der Fünfziger.|
Final Fantasy VII Remake||spiel|2020||||-|offen|-|2|2|3|abtauchen,staunen|sf,fantasy,monumental,extravagant,stil,begleiter,epische_musik,politik|Eine Stadt auf Stelzen saugt den Planeten aus, und ein paar Leute sprengen zurück.|Erster Teil einer Trilogie.
Frostpunk||spiel|2018||||-|rund|-|3|3|3|spannung|survival,politik,konsequenzen,monumental|Die letzte Stadt um einen Ofen, und jedes Gesetz ist deins.|Anspannung statt Entspannung.
Hades||spiel|2020||||-|rund|-|2|1|3|spannung,lachen|action,stil,figuren_reibung,builds,chemie|Immer wieder aus der Unterwelt fliehen, und jedes Scheitern bringt ein Gespräch.|Läufe dauern etwa eine halbe Stunde.
Kingdom Hearts||spiel|2002||||-|offen|-|2|1|3|abtauchen,staunen|fantasy,stil,extravagant,epische_musik|Ein Junge mit einem Schlüsselschwert reist durch Welten, die nicht zusammengehören.|Die Handlung der Reihe wird später sehr verschachtelt.
Mass Effect Legendary Edition||spiel|2021||||-|rund|-|2|2|2|abtauchen,bewegt,spannung|sf,politik,begleiter,diplomatie,builds,konsequenzen,kulturen,ebenbuertig,konflikt_nah,ideologie_verbuendete|Die Mass-Effect-Trilogie am Stück, samt Crew, die man nicht mehr loswird.|
Prince of Persia: The Lost Crown||spiel|2024||||-|rund|-|2|1|3|spannung,staunen|fantasy,orient_architektur,action,stil,entdeckung,kulturen|Ein Krieger sucht einen Prinzen auf einem Berg, an dem die Zeit kaputt ist.|Anspruchsvolle Sprungpassagen, einstellbar.
Resident Evil 4||spiel|2023||||-|rund|-|2|2|3|spannung|horror,zombies,survival,looten,action|Ein Dorf in Spanien, eine Präsidententochter und deutlich zu wenig Munition.|Neuauflage des Spiels von 2005.
Silent Hill 2||spiel|2024||||-|rund|-|2|3|3|spannung,bewegt|horror,stil,survival|Ein Brief von einer Toten führt in eine Stadt im Nebel.|Neuauflage des Spiels von 2001. Psychisch belastend.
Subnautica||spiel|2018||||-|rund|-|2|2|2|staunen,abtauchen|survival,sf,entdeckung,looten|Allein auf einem Wasserplaneten, und es wird tiefer.|
Warhammer 40.000: Rogue Trader||spiel|2023||||-|rund|-|3|2|2|abtauchen|sf,dark_fantasy,politik,begleiter,builds,diplomatie,konsequenzen,monumental|Ein Freibrief, ein Kathedralenschiff und eine Crew voller Fanatiker.|Komplexe Regeln.
Where Winds Meet||spiel|2024||||-|unbekannt|-|2|1|3|abtauchen,lachen|kulturen,situationskomik,builds,entdeckung,action|Wuxia in offener Welt, mit Humor in den Nebensachen.|
"""

# Online nachgeschlagen am 01.01.2027
BELEGE = {
    "Fool Night": {
        "jahr": "https://serienjunkies.de/fool-night/season1.html",
        "folgen": "https://serienjunkies.de/fool-night/season1.html",
        "minuten": "https://www.thereviewgeek.com/foolnight-s1episodeguide/",
        "anbieter": "https://serienjunkies.de/fool-night/season1.html"
    },
    "100 Days of Deception": {
        "jahr": "https://serienjunkies.de/100-days-of-deception/",
        "folgen": "https://serienjunkies.de/100-days-of-deception/",
        "status": "https://serienjunkies.de/100-days-of-deception/",
        "minuten": "https://www.filmtv.it/film/299722/100-days-of-deception/",
        "anbieter": "https://serienjunkies.de/100-days-of-deception/"
    },
    "Dead-End Job": {
        "jahr": "https://serienjunkies.de/dead-end-job/",
        "folgen": "https://serienjunkies.de/dead-end-job/",
        "minuten": "https://serienjunkies.de/dead-end-job/",
        "status": "https://serienjunkies.de/dead-end-job/",
        "ton_de": "https://serienjunkies.de/dead-end-job/",
        "anbieter": "https://serienjunkies.de/dead-end-job/"
    },
    "Cyberpunk: Edgerunners 2": {
        "jahr": "https://www.cyberpunk.net/edgerunners2",
        "folgen": "https://www.rpgsite.net/news/21598-cyberpunk-edgerunners-2-is-now-available-on-netflix-cyberpunk-2077-update-25-announced-for-october-22",
        "anbieter": "https://www.cyberpunk.net/edgerunners2"
    },
    "Resident Alien": {
        "status": "https://www.fernsehserien.de/news/resident-alien-nach-staffel-4-ist-endgueltig-schluss",
        "ende": "https://www.aol.com/resident-alien-canceled-usa-4-153247802.html",
        "ton_de": "https://www.serienjunkies.de/resident-alien/"
    },
    "Great Pretender": {
        "ton_de": "https://www.netzwelt.de/serien/great-pretender/index.html"
    },
    "Nimona": {
        "jahr": "https://www.news.de/film/856969080/nimona-film-mit-schauspieler-und-rollen-ab-wann-auf-netflix-news-zu-release-cast-und-aehnliche-filme/1/",
        "minuten": "https://themoviedb.org/movie/961323",
        "anbieter": "https://www.kino.de/film/nimona-2023/"
    },
    "Cyberpunk: Edgerunners": {
        "ton_de": "https://www.gamepro.de/artikel/cyberpunk-edgerunners-auf-deutsch,3384509.html"
    },
    "Fool Night (Manga)": {
        "jahr": "https://wikipedia.com/wiki/Fool_Night"
    },
    "Modern Family": {
        "ton_de": "https://www.serienjunkies.de/modern-family/"
    },
    "Brooklyn Nine-Nine": {
        "ton_de": "https://www.serienjunkies.de/brooklyn-nine-nine/"
    },
    "Dr. House": {
        "ton_de": "https://www.vodafone.de/featured/article/dr-house-uebersicht-deutscher-synchronsprecherinnen-246218"
    },
    "Fluch der Karibik": {
        "ton_de": "https://www.filmstarts.de/nachrichten/18511644.html"
    }
}
# Laut Belegen, kein Live-Abgleich
ANBIETER = {
    "Fool Night": [
        "Netflix",
        "https://www.netflix.com/title/81991076"
    ],
    "100 Days of Deception": [
        "Netflix",
        "https://www.netflix.com/title/82682433"
    ],
    "Dead-End Job": [
        "Netflix",
        None
    ],
    "Cyberpunk: Edgerunners 2": [
        "Netflix",
        None
    ],
    "Nimona": [
        "Netflix",
        "https://www.netflix.com/title/81444554"
    ]
}
# Originalsprache, soweit nicht Englisch (alle Anime: Japanisch)
JAPANISCH = ["Akira", "Der Junge und der Reiher", "Ghost in the Shell", "Prinzessin Mononoke", "Shōgun"]
KOREANISCH = ["100 Days of Deception", "Dead-End Job", "Physical: 100", "Squid Game", "Train to Busan"]
