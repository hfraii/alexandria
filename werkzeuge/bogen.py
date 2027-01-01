"""Torkontur als CSS-Polygon. Zahlen stammen aus der Ausgabe "PT" von halle_rendern.py (fuss, schulter, first)."""
for n, (fx, fy), (sx, sy), (kx, ky) in (("quer", (.5890, .8259), (.5809, .5057), (.5372, .3877)), ("hoch", (.6788, .7587), (.6626, .5777), (.5748, .5111))):
    p = lambda x, y: f"{x * 100:.2f}% {y * 100:.2f}%"
    r = [(.5, ky), (kx, ky), (sx, sy), (fx, fy), (.5, fy)]
    print(f"--{n}-r:polygon({','.join(p(*q) for q in r)});--{n}-l:polygon({','.join(p(1 - x, y) for x, y in r)});", end="")
