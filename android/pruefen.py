"""Prüft die App auf einem Emulator: Kern, WebView, offline, Neustart, Abgleich mit einem echten PC-Programm, Aktualisierung mit Datenerhalt.
Aufruf: python android/pruefen.py <probe.apk> [<fertig-alt.apk> <fertig-neu.apk> <fremd-signiert.apk>]      Braucht adb."""
import base64, json, re, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
PAKET, FERTIG, ZIEL = "app.alexandria.probe", "app.alexandria", Path("pruefergebnis")


def adb(*a, roh=False, muss=True, frist=180):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=frist)
    if muss and r.returncode: sys.exit(f"adb {' '.join(a)}: {r.stderr.decode(errors='replace')}")
    return r.stdout if roh else r.stdout.decode(errors="replace")


def meldung(log, was):
    """Die letzte vollständige Meldung. Wird das Fenster neu aufgebaut, steht sie mehrfach im Protokoll."""
    fertig, teile = None, []
    for z in log.splitlines():
        if z.startswith(f"{was} ENDE"): fertig, teile = "".join(teile), []
        elif m := re.match(rf"{was} (\d+) (.*)$", z): teile = [m[2]] if m[1] == "0" else [*teile, m[2]]
    return json.loads(fertig) if fertig else None


def lauf(name):
    adb("logcat", "-c"); adb("shell", "am", "start", "-W", "-n", f"{PAKET}/app.alexandria.MainActivity", "--ez", "selbsttest", "true"); ende = time.time() + 240; aus = {}
    while time.time() < ende:
        try: log = adb("logcat", "-d", "-v", "raw", "-s", "ALEXANDRIA:*", "AndroidRuntime:E", frist=25)
        except subprocess.TimeoutExpired: print("adb antwortet nicht, neuer Versuch"); subprocess.run(["adb", "reconnect"], capture_output=True, timeout=30); time.sleep(3); continue
        if "FATAL EXCEPTION" in log or "Start fehlgeschlagen" in log: sys.exit(log[-6000:])
        for was in ("SELBSTTEST", "OBERFLAECHE"):
            if (m := meldung(log, was)) is not None: aus[was] = m
        if len(aus) == 2: break
        time.sleep(3)
    else: sys.exit(f"{name}: keine Antwort\n" + adb("logcat", "-d", "-t", "400"))
    (ZIEL / f"{name}.png").write_bytes(adb("exec-out", "screencap", "-p", roh=True)); o = json.loads(aus["OBERFLAECHE"]) if isinstance(aus["OBERFLAECHE"], str) else aus["OBERFLAECHE"]; t = aus["SELBSTTEST"]
    for k, v in t["pruefungen"].items(): print(f"{name:10} {'ok  ' if v['ok'] else 'FEHL'} {k}: {v.get('wert', v.get('fehler'))}")
    print(f"{name:10} {o}"); assert t["ok"], json.dumps(t, indent=1); assert o["knopf"] and o["satz"] and o["bild"] >= 1 and o["halle"], o
    return {"selbsttest": t, "oberflaeche": o}


def netz_an():
    adb("shell", "cmd", "connectivity", "airplane-mode", "disable"); adb("shell", "svc", "wifi", "enable", muss=False); adb("shell", "svc", "data", "enable", muss=False)
    for _ in range(40):
        if not subprocess.run(["adb", "shell", "ping", "-c", "1", "-W", "2", "10.0.2.2"], capture_output=True).returncode: break
        time.sleep(3)
    else: sys.exit("Das Netz kommt nicht zurück")
    time.sleep(8)


def auftrag(**a):
    adb("shell", "am", "force-stop", PAKET); adb("logcat", "-c"); adb("shell", "am", "start", "-W", "-n", f"{PAKET}/app.alexandria.MainActivity", "--es", "auftrag", base64.b64encode(json.dumps(a).encode()).decode())
    for _ in range(80):
        log = adb("logcat", "-d", "-v", "raw", "-s", "ALEXANDRIA:*", "AndroidRuntime:E")
        if "FATAL EXCEPTION" in log or "Start fehlgeschlagen" in log: sys.exit(log[-6000:])
        if (m := meldung(log, "ABGLEICH")) is not None: print("abgleich  ", json.dumps(m, ensure_ascii=False)[:600]); return m
        time.sleep(3)
    sys.exit("Keine Antwort zum Abgleich\n" + adb("logcat", "-d", "-t", "300"))


def abgleich():
    """Handy im Emulator, PC-Programm auf diesem Rechner. Der PC wird im „WLAN“ selbst gefunden, nicht vorgegeben."""
    from alexandria import buch, leitung; from alexandria.dienst import Dienst
    W = Path(__file__).resolve().parent.parent; d = Dienst(Path(tempfile.mkdtemp()), W / "tests/daten/Alexandria_Test_v1.json"); w = lambda t: next(x for x in d.werke() if x["titel"] == t)
    note = lambda t: d.db.eine("SELECT bewertung, notiz FROM eintrag WHERE werk_id=?", w(t)["id"]); d.werk_aendern(w("Nimona")["id"], {"bewertung": 8, "notiz": "vom PC"})
    m = auftrag(code=d.leitung.neuer_code(leitung.ANSCHLUSS)["code"], aendern={"Andor": {"bewertung": 9, "notiz": "vom Handy"}}, lesen=["Nimona"]); assert m["ok"], m
    assert m["lesen"]["Nimona"] == {"bewertung": 8, "notiz": "vom PC"} and note("Andor") == {"bewertung": 9, "notiz": "vom Handy"} and m["versionen"] == buch.versionen(d.db), (m, note("Andor"))
    d.leitung.schliessen(); m = auftrag(aendern={"Andor": {"bewertung": 7}}); assert not m["ok"] and "nicht erreichbar" in m["fehler"] and note("Andor")["bewertung"] == 9, m      # PC aus: Die Änderung bleibt auf dem Handy
    d.leitung.oeffnen(leitung.ANSCHLUSS); m = auftrag(lesen=["Andor"]); assert m["ok"] and note("Andor")["bewertung"] == 7 and m["versionen"] == buch.versionen(d.db), m      # und kommt danach an
    d.leitung.schliessen(); print("Abgleich bestanden.")


def aktualisieren(alt, neu, fremd):
    """Die fertige App: starten, darüber aktualisieren, Daten müssen bleiben. Ein fremder Schlüssel muss abgewiesen werden."""
    def start(name):
        adb("logcat", "-c"); adb("shell", "am", "start", "-W", "-n", f"{FERTIG}/app.alexandria.MainActivity"); time.sleep(45); log = adb("logcat", "-d", "-v", "raw", "-s", "ALEXANDRIA:*", "AndroidRuntime:E"); assert "FATAL" not in log and "fehlgeschlagen" not in log, log[-4000:]
        bild = adb("exec-out", "screencap", "-p", roh=True); (ZIEL / f"{name}.png").write_bytes(bild); soll = (ZIEL / "online.png").stat().st_size; print(name, "Bild", len(bild), "Probefassung", soll); assert len(bild) > soll / 2, "Die Halle ist nicht zu sehen"; adb("shell", "am", "force-stop", FERTIG)
        pfad = f"/data/data/{FERTIG}/files/daten/alexandria.db"
        with tempfile.TemporaryDirectory() as t:
            adb("pull", pfad, f"{t}/a.db"); v = sqlite3.connect(f"{t}/a.db"); m = v.execute("SELECT wert FROM einstellung WHERE schluessel='pruefmarke'").fetchone(); r = [v.execute("SELECT COUNT(*) FROM werk").fetchone()[0], v.execute("PRAGMA integrity_check").fetchone()[0]]
            if not m: v.execute("INSERT INTO einstellung VALUES('pruefmarke','\"bleibt\"')"); v.commit()
            v.close(); (None if m else adb("push", f"{t}/a.db", pfad)); return [m and m[0], *r]
    version = lambda: re.search(r"versionCode=(\d+)", adb("shell", "dumpsys", "package", FERTIG))[1]
    adb("root"); time.sleep(4); adb("wait-for-device"); adb("uninstall", FERTIG, muss=False); adb("install", alt); a, va = start("fertig"), version()
    r = subprocess.run(["adb", "install", "-r", fremd], capture_output=True, text=True); assert r.returncode or "INCOMPATIBLE" in r.stdout + r.stderr, r.stdout; assert version() == va
    adb("install", "-r", neu); b, vb = start("aktualisiert"), version(); print("aktualisierung", va, a, "->", vb, b); assert a == [None, *b[1:]] and b[0] == '"bleibt"' and int(vb) > int(va) and b[1] > 300 and b[2] == "ok"; print("Aktualisierung bestanden.")


def main():
    ZIEL.mkdir(exist_ok=True); adb("uninstall", PAKET, muss=False); adb("install", "-r", sys.argv[1]); erg = {"android": adb("shell", "getprop", "ro.build.version.release").strip()}
    erg["online"] = lauf("online")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable"); adb("shell", "svc", "wifi", "disable", muss=False); adb("shell", "svc", "data", "disable", muss=False); time.sleep(3)
    assert subprocess.run(["adb", "shell", "ping", "-c", "1", "-W", "3", "1.1.1.1"], capture_output=True).returncode, "Der Flugmodus wirkt nicht"
    adb("shell", "am", "force-stop", PAKET); erg["offline"] = lauf("offline")
    adb("reboot"); time.sleep(15); adb("wait-for-device")
    for _ in range(90):
        if adb("shell", "getprop", "sys.boot_completed", muss=False).strip() == "1": break
        time.sleep(3)
    time.sleep(10); adb("shell", "input", "keyevent", "82", muss=False); erg["neustart"] = lauf("neustart")
    p = [erg[k]["selbsttest"]["pruefungen"]["persistenz"]["wert"] for k in ("online", "offline", "neustart")]
    assert [x["start"] for x in p] == [1, 2, 3] and len({x["geraet"] for x in p}) == 1, p
    (ZIEL / "selbsttest.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8"); netz_an(); abgleich()
    if len(sys.argv) > 4: aktualisieren(*sys.argv[2:5])
    print("Alles bestanden.")


main()
