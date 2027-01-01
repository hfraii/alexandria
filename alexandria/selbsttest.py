"""Prüft auf dem Gerät selbst, ob der Kern dort wirklich läuft. Aufruf am PC: python -m alexandria.selbsttest

Arbeitet in einem eigenen Ordner und fasst die echte Bibliothek nicht an. Nach jedem Neustart erneut aufgerufen,
beweist der mitgeführte Zähler, dass Daten das Beenden überstehen.
"""
from __future__ import annotations
import http.client, json, platform, shutil, sqlite3, ssl, sys, tempfile, threading, time, traceback
from contextlib import closing
from pathlib import Path


def alles(ordner: Path) -> dict:
    from . import __version__, abgleich, buch, empfehlung, sicherung
    from .dienst import Dienst
    from .server import Verbund
    ordner = Path(ordner); aus = {"alexandria": __version__, "python": sys.version.split()[0], "system": platform.platform(), "sqlite": sqlite3.sqlite_version, "pruefungen": {}, "ok": True}
    def pruefe(name, f):
        t = time.time()
        try: r = f(); aus["pruefungen"][name] = {"ok": True, "ms": round((time.time() - t) * 1000), "wert": r}
        except BaseException as e: aus["ok"] = False; aus["pruefungen"][name] = {"ok": False, "fehler": f"{type(e).__name__}: {e}", "spur": traceback.format_exc()[-1500:]}
    def muss(x, was): 
        if not x: raise AssertionError(was)
        return x

    def persistenz():
        d = Dienst(ordner / "dauer", None)
        try:
            n = (d.db.hole("starts") or 0) + 1; d.db.setze("starts", n); w = d.werke()[0]; alt = d.werk(w["id"])["e"].get("notiz")
            if n > 1: muss(alt == f"Start {n - 1}", f"erwartet Start {n - 1}, gefunden {alt}")
            d.werk_aendern(w["id"], {"notiz": f"Start {n}"}); return {"start": n, "geraet": buch.geraet(d.db), "vorher": alt}
        finally: d.db.schliessen()
    pruefe("persistenz", persistenz)
    weg = Path(tempfile.mkdtemp(dir=ordner)); d = None
    try:
        def erstbefuellung(): nonlocal d; d = Dienst(weg / "a", None); return muss(len(d.werke()) > 100, "Katalog fehlt") and len(d.werke())
        pruefe("erstbefuellung", erstbefuellung)
        if d:
            pruefe("sqlite_haltbar", lambda: {k: d.db.v.execute(f"PRAGMA {k}").fetchone()[0] for k in ("journal_mode", "synchronous", "integrity_check")})
            pruefe("sicherung", lambda: sicherung.sichern(d.db, d.sicherungen).stat().st_size)
            pruefe("wiederherstellung", lambda: sicherung.zurueck(d.db, d.sicherungen, sicherung.liste(d.sicherungen)[0]["name"]))
            pruefe("export_import", lambda: sicherung.importieren(d.db, json.loads(json.dumps(sicherung.exportieren(d.db))), d.sicherungen)["werke"])
            def empfehlen():
                t = time.time()
                for _ in range(20): r = d.empfehlen({"lage": {}})
                muss(len(r["vorschlaege"]) == 3, "keine drei Vorschläge"); return {"ms_je_lauf": round((time.time() - t) * 50, 1), "titel": [v["werk"]["titel"] for v in r["vorschlaege"]]}
            pruefe("empfehlung", empfehlen)
            def faeden():
                f = []
                def t(i):
                    try:
                        for k in range(10): d.werk_aendern(i, {"bewertung": k + 1}); empfehlung.werke_laden(d.db)
                    except Exception as e: f.append(repr(e))
                ts = [threading.Thread(target=t, args=(w["id"],)) for w in d.werke()[:4]]; [x.start() for x in ts]; [x.join() for x in ts]; muss(not f, str(f)); return "4 Fäden"
            pruefe("faeden", faeden)
            def abgl():
                b = Dienst(weg / "b", None)
                try: n = abgleich.holen(b.db, lambda v, h: json.loads(json.dumps(abgleich.paket(d.db, v, h)))); muss(buch.versionen(b.db) == buch.versionen(d.db), "ungleich"); return n
                finally: b.db.schliessen()
            pruefe("abgleich", abgl)
            def netz():
                v = Verbund(d, 0, "probe"); threading.Thread(target=v.pc.serve_forever, daemon=True).start(); p = v.pc.server_address[1]
                def frage(pfad, **k):
                    c = http.client.HTTPConnection("127.0.0.1", p, timeout=10); c.request("GET", pfad, headers=k); a = c.getresponse(); b = a.read(); c.close(); return a.status, b
                try:
                    muss(frage("/api/start")[0] == 401, "ohne Geheimnis erreichbar"); s, b = frage("/api/start", Cookie="app=probe"); muss(s == 200 and json.loads(b)["app"], f"Status {s}")
                    for datei in ("/", "/js/app.js", "/bilder/halle-hoch-zu.webp"): muss(frage(datei, Cookie="app=probe")[0] == 200, datei)
                    return "127.0.0.1 nur mit Geheimnis"
                finally: v.pc.shutdown(); v.pc.server_close()
            pruefe("lokale_verbindung", netz)
        pruefe("tls_zertifikate", lambda: muss(ssl.create_default_context().cert_store_stats()["x509_ca"] or ssl.get_default_verify_paths().cafile or ssl.get_default_verify_paths().capath, "keine"))
    finally:
        if d: d.db.schliessen()
        shutil.rmtree(weg, ignore_errors=True)
    return aus


if __name__ == "__main__":
    o = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "alexandria-selbsttest"; o.mkdir(parents=True, exist_ok=True)
    r = alles(o); print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(not r["ok"])
