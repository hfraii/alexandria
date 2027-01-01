"""Wacht darüber, dass nichts Persönliches ins Repository oder in die App gelangt.

python werkzeuge/repo_pruefen.py               alle Dateien, die Git kennt oder aufnehmen würde, und die gesamte Historie
python werkzeuge/repo_pruefen.py --apk X.apk   Inhalt einer fertigen App
Persönliche Begriffe stehen nicht hier, sondern (nur auf dem eigenen PC) in privat/begriffe.txt, einer je Zeile.
"""
from __future__ import annotations
import io, re, subprocess, sys, zipfile
from pathlib import Path
W = Path(__file__).resolve().parent.parent
PFAD = re.compile(r"(^|/)(privat|daten|laufzeit|sicherungen|cover|Alexandria-Schluessel)/|\.(db|db-\w+|sqlite3?|teil|neu|jks|keystore|p12|pfx|pem|key|env|apk|aab)$|(^|/)(\.env.*|local\.properties|keystore\.properties)$|(^|/)Alexandria_(?!Test_)\w*\.json$|Alexandria-Export.*\.json$", re.I)
ERLAUBT = {"tests/daten/erzeugen.py", "tests/daten/Alexandria_Test_v1.json", "tests/daten/zuordnung.json"}
INHALT = {"privater Schlüssel": rb"-----BEGIN [A-Z ]*PRIVATE KEY", "SQLite-Datenbank": rb"^SQLite format 3\x00", "GitHub-Token": rb"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}", "Zugangstoken": rb"\beyJ[\w-]{20,}\.[\w-]{20,}\.[\w-]{10,}",
          "TMDB-Schlüssel": rb"(?i)tmdb[\w\"' :=]{0,25}[\"'][0-9a-f]{32}[\"']", "Google-Schlüssel": rb"\bAIza[\w-]{35}", "echtes Profil": rb"\"profil\"\s*:\s*\"(?!Testperson\")[^\"]+\"[\s\S]{0,400}\"selbstauskunft\"",
          "E-Mail-Adresse": rb"[\w.+-]+@(?!users\.noreply\.github\.com|example\.(?:com|org))[\w-]+\.(?:de|com|net|org|edu)\b", "Windows-Benutzerordner": rb"[A-Z]:\\\\?Users\\\\?(?!%|\$)\w+"}
INHALT = {k: re.compile(v) for k, v in INHALT.items()}


def begriffe():
    p = W / "privat" / "begriffe.txt"
    return [b.strip().casefold() for b in p.read_text(encoding="utf-8").splitlines() if b.strip() and not b.startswith("#")] if p.is_file() else []


def git(*a) -> bytes: return subprocess.run(["git", "-C", str(W), *a], capture_output=True, check=True).stdout


def pruefe(name: str, b: bytes, eigene) -> list[str]:
    f = [f"{name}: gehört nicht hierher"] if PFAD.search(name) and name not in ERLAUBT else []
    fremd = "/_fremd/" in "/" + name       # mitgelieferte Bibliothek nennt ihre Autoren
    f += [f"{name}: {k}" for k, m in INHALT.items() if m.search(b) and not (fremd and k == "E-Mail-Adresse")]
    if b"\x00" not in b[:4096]:
        t = (name + "\n" + b.decode("utf-8", "replace")).casefold(); f += [f"{name}: persönlicher Begriff Nr. {i}" for i, x in enumerate(eigene, 1) if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", t)]
    elif name.lower().endswith((".png", ".jpg", ".webp")) and re.search(rb"Exif\x00\x00|<x:xmpmeta|tEXt|iTXt", b): f.append(f"{name}: Bild mit eingebetteten Zusatzangaben")
    return f


def repo() -> list[str]:
    eigene, f, gesehen = begriffe(), [], 0
    try: git("rev-parse", "--git-dir")
    except (subprocess.CalledProcessError, FileNotFoundError): sys.exit("Hier ist noch kein Git-Repository.")
    for n in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode().split("\0"):
        if n and (W / n).is_file(): f += pruefe(n, (W / n).read_bytes(), eigene); gesehen += 1
    alt = 0
    if subprocess.run(["git", "-C", str(W), "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode == 0:
        # Jede Fassung jeder Datei in allen Zweigen und Marken, auch später gelöschte
        for z in git("rev-list", "--objects", "--all").decode().splitlines():
            sha, _, name = z.partition(" ")
            if name and git("cat-file", "-t", sha).strip() == b"blob": f += [f"Historie {sha[:8]} {x}" for x in pruefe(name, git("cat-file", "blob", sha), eigene)]; alt += 1
        for z in set(git("log", "--all", "--format=%an <%ae>%n%cn <%ce>").decode().splitlines()):
            if not re.search(r"<[^>]*@(users\.noreply\.github\.com|alexandria\.invalid)>|noreply@github\.com>", z): f.append("Historie: Autor mit echter Adresse")
        t = git("log", "--all", "--format=%B%an%cn").decode("utf-8", "replace").casefold(); f += [f"Historie: persönlicher Begriff Nr. {i} in einer Nachricht oder einem Namen" for i, x in enumerate(eigene, 1) if x in t]
    print(f"{gesehen} Dateien und {alt} Fassungen aus der Historie geprüft, {len(eigene)} persönliche Begriffe."); return f


def apk(pfad) -> list[str]:
    eigene, f, n = begriffe(), [], 0
    def rein(z, wo):
        nonlocal n
        for i in z.infolist():
            b = z.read(i); n += 1
            if i.filename.endswith((".imy", ".zip")): rein(zipfile.ZipFile(io.BytesIO(b)), i.filename + "!/"); continue
            if "stdlib" in wo or "bootstrap" in wo or i.filename.startswith("lib/"): continue
            f.extend(x for x in pruefe(i.filename, b, eigene) if "E-Mail" not in x and not x.endswith("cacert.pem: gehört nicht hierher")); 
    rein(zipfile.ZipFile(pfad), ""); print(f"{n} Einträge der App geprüft."); return f


if __name__ == "__main__":
    f = apk(sys.argv[2]) if sys.argv[1:2] == ["--apk"] else repo()
    print("\n".join(dict.fromkeys(f)) or "Sauber."); sys.exit(bool(f))
