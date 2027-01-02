"""Signiert die Android-App auf dem eigenen Rechner, damit der Schlüssel ihn nie verlassen muss.

python werkzeuge/app_signieren.py fertigstellen                           was „Handy-App fertigstellen.bat“ tut: Download suchen, signieren
python werkzeuge/app_signieren.py schluessel <ordner>                     einmalig: Schlüssel anlegen, überschreibt nie (braucht openssl)
python werkzeuge/app_signieren.py signieren <ordner> <roh.apk> <fertig.apk>
python werkzeuge/app_signieren.py pruefen <fertig.apk> [fingerabdruck]

Signaturschema v2 (Android ab 7, das ist auch die Mindestversion der App). Zum Signieren reicht Python.
Beschreibung des Formats: https://source.android.com/docs/security/features/apksigning/v2
"""
import base64, hashlib, re, struct, subprocess, sys, zipfile
from pathlib import Path
MAGIE, KENNUNG, VERFAHREN, STUECK = b"APK Sig Block 42", 0x7109871A, 0x0103, 1 << 20      # 0x0103: RSA PKCS#1 v1.5 mit SHA-256
u32 = lambda n: struct.pack("<I", n); u64 = lambda n: struct.pack("<Q", n); mit = lambda b: u32(len(b)) + b


def ssl(*a, ein=None):
    r = subprocess.run(["openssl", *map(str, a)], input=ein, capture_output=True)
    if r.returncode: raise SystemExit("openssl: " + r.stderr.decode(errors="replace")[-500:])
    return r.stdout


def schluessel(o: Path):
    if (o / "alexandria-signatur.pem").exists(): raise SystemExit("Es gibt schon einen Schlüssel. Er wird nicht überschrieben.")
    o.mkdir(parents=True, exist_ok=True)
    ssl("req", "-x509", "-newkey", "rsa:4096", "-nodes", "-sha256", "-days", 40 * 365, "-subj", "/CN=Alexandria", "-keyout", o / "alexandria-signatur.pem", "-out", o / "alexandria-zertifikat.pem")
    (o / "fingerabdruck.txt").write_text(finger(zert(o)) + "\n"); print("Fingerabdruck:", finger(zert(o)))


def pem(p): return base64.b64decode("".join(z for z in p.read_text().split("\n") if "-----" not in z))
def zert(o): return pem(o / "alexandria-zertifikat.pem")


def der(b, i=0):
    """Ein Element nach ASN.1: Art, Inhalt, das ganze Element, Stelle danach."""
    n, j = b[i + 1], i + 2
    if n & 128: k = n & 127; n = int.from_bytes(b[j:j + k], "big"); j += k
    return b[i], b[j:j + n], b[i:j + n], j + n
def glieder(b):
    i, aus = 0, []
    while i < len(b): a, inhalt, ganz, i = der(b, i); aus.append((a, inhalt, ganz))
    return aus
zahl = lambda g: int.from_bytes(g[1], "big")


def oeffentlicher(c):
    """Öffentlicher Schlüssel aus dem Zertifikat: als Ganzes, dazu Modul und Exponent."""
    t = [g for g in glieder(glieder(der(c)[1])[0][1]) if g[0] != 0xA0]; spki = t[5][2]; n, e = glieder(der(glieder(t[5][1])[1][1][1:])[1])[:2]; return spki, zahl(n), zahl(e)
def privater(p):
    """Modul und geheimer Exponent aus PKCS#8."""
    g = glieder(der(glieder(der(pem(p))[1])[2][1])[1]); return zahl(g[1]), zahl(g[3])
def gepolstert(daten, k):
    t = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(daten).digest(); return int.from_bytes(b"\0\1" + b"\xff" * (k - 3 - len(t)) + b"\0" + t, "big")
def finger(der): return hashlib.sha256(der).hexdigest()


def teile(d: bytes):
    """Inhalt, vorhandener Signaturblock (leer, wenn keiner), Zentralverzeichnis, Ende."""
    e = d.rfind(b"PK\x05\x06")
    if e < 0 or len(d) - e < 22 or struct.unpack_from("<H", d, e + 20)[0] != len(d) - e - 22: raise SystemExit("Das ist keine lesbare App-Datei.")
    z = struct.unpack_from("<I", d, e + 16)[0]; anfang = z
    if d[z - 16:z] == MAGIE: anfang = z - 8 - struct.unpack_from("<Q", d, z - 24)[0]
    return d[:anfang], d[anfang:z], d[z:e], d[e:]


def summe(inhalt, verzeichnis, ende):
    """Alle Teile in Stücken zu 1 MB. Im Ende gilt dabei die Stelle des Signaturblocks als Anfang des Verzeichnisses."""
    ende = ende[:16] + u32(len(inhalt)) + ende[20:]
    s = [hashlib.sha256(b"\xa5" + u32(len(t[i:i + STUECK])) + t[i:i + STUECK]).digest() for t in (inhalt, verzeichnis, ende) for i in range(0, len(t), STUECK)]
    return hashlib.sha256(b"\x5a" + u32(len(s)) + b"".join(s)).digest()


def signieren(o: Path, roh: Path, fertig: Path):
    inhalt, alt, verzeichnis, ende = teile(roh.read_bytes())
    if alt: raise SystemExit("Die Datei ist schon signiert. Bitte die unsignierte nehmen.")
    with zipfile.ZipFile(roh) as z:
        if z.testzip(): raise SystemExit("Die App-Datei ist beschädigt.")
    c = zert(o); oeffentlich, n, _ = oeffentlicher(c); m, geheim = privater(o / "alexandria-signatur.pem"); k = (n.bit_length() + 7) // 8
    if m != n: raise SystemExit("Zertifikat und Schlüssel gehören nicht zusammen.")
    daten = mit(mit(u32(VERFAHREN) + mit(summe(inhalt, verzeichnis, ende)))) + mit(mit(c)) + mit(b"")
    unterschrift = pow(gepolstert(daten, k), geheim, n).to_bytes(k, "big")
    block = mit(mit(mit(daten) + mit(mit(u32(VERFAHREN) + mit(unterschrift))) + mit(oeffentlich)))
    paar = u64(4 + len(block)) + u32(KENNUNG) + block; n = len(paar) + 8 + 16; block = u64(n) + paar + u64(n) + MAGIE
    fertig.write_bytes(inhalt + block + verzeichnis + ende[:16] + u32(len(inhalt) + len(block)) + ende[20:]); pruefen(fertig, finger(c))


def pruefen(p: Path, erwartet=None):
    inhalt, block, verzeichnis, ende = teile(p.read_bytes())
    if not block: raise SystemExit("Die App ist nicht signiert.")
    i, ende_paare, v2 = 8, len(block) - 24, None
    while i < ende_paare:
        n, k = struct.unpack_from("<QI", block, i); v2 = block[i + 12:i + 8 + n] if k == KENNUNG else v2; i += 8 + n
    if v2 is None: raise SystemExit("Die App hat keine Signatur nach Schema v2.")
    def stueck(b, i=0): n = struct.unpack_from("<I", b, i)[0]; return b[i + 4:i + 4 + n], i + 4 + n
    u, _ = stueck(stueck(v2)[0]); daten, i = stueck(u); unter, i = stueck(u, i); schl, _ = stueck(u, i); summen, i = stueck(daten); zerte, _ = stueck(daten, i); c, _ = stueck(zerte)
    if stueck(stueck(summen)[0], 4)[0] != summe(inhalt, verzeichnis, ende): raise SystemExit("Der Inhalt passt nicht zur Signatur.")
    spki, m, e = oeffentlicher(c); k = (m.bit_length() + 7) // 8; s = stueck(stueck(unter)[0], 4)[0]
    if schl != spki: raise SystemExit("Zertifikat und Schlüssel gehören nicht zusammen.")
    if len(s) != k or pow(int.from_bytes(s, "big"), e, m) != gepolstert(daten, k): raise SystemExit("Die Unterschrift ist ungültig.")
    if erwartet and finger(c) != erwartet.strip().lower(): raise SystemExit("Falscher Schlüssel: Diese App ließe sich nicht über die alte installieren.")
    print("Signatur gültig. Fingerabdruck:", finger(c)); return finger(c)


def fertigstellen():
    """Nimmt den neuesten Download von GitHub (alexandria.zip) und legt die signierte App neben das Programm."""
    W = Path(__file__).resolve().parent.parent; o = W / "privat" / "signatur"
    if not (o / "alexandria-signatur.pem").exists(): raise SystemExit(f"Der Signaturschlüssel fehlt: {o}\nHol ihn vom USB-Stick zurück. Ein neuer würde Updates verhindern.")
    funde = sorted((p for d in (W, Path.home() / "Downloads") if d.is_dir() for p in d.glob("alexandria*.zip")), key=lambda p: p.stat().st_mtime, reverse=True)
    for z in funde:
        try:
            with zipfile.ZipFile(z) as q: roh = q.read("Alexandria-unsigniert.apk")
        except (KeyError, zipfile.BadZipFile): continue
        break
    else: raise SystemExit("Keine alexandria.zip gefunden, weder hier noch unter Downloads.")
    v = re.search(r'"([\d.]+)"', (W / "alexandria" / "__init__.py").read_text(encoding="utf-8"))[1]; t, ziel = W / "app.teil", W / f"Alexandria-{v}.apk"
    try: t.write_bytes(roh); signieren(o, t, ziel)
    finally: t.unlink(missing_ok=True)
    print(f"\nFertig: {ziel}\nDiese Datei aufs Handy kopieren und dort antippen.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    w, *a = sys.argv[1:] or [""]
    if w == "fertigstellen": fertigstellen()
    elif w == "schluessel": schluessel(Path(a[0]))
    elif w == "signieren": signieren(*map(Path, a[:3]))
    elif w == "pruefen": pruefen(Path(a[0]), a[1] if len(a) > 1 else None)
    else: sys.exit(__doc__)
