"""Prüft die Probefassung auf einem Emulator oder angeschlossenen Gerät: Kern, WebView, offline, Neustart, hartes Beenden.
Aufruf: python android/pruefen.py <app-debug.apk>      Braucht adb. Ergebnis: selbsttest.json und zwei Bildschirmfotos."""
import json, re, subprocess, sys, time
from pathlib import Path
PAKET, ZIEL = "app.alexandria.probe", Path("pruefergebnis")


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
    (ZIEL / "selbsttest.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8"); print("Alles bestanden.")


main()
