"""Einstieg der Android-App. Wird aus Java (Chaquopy) gerufen und läuft im selben Prozess wie die Oberfläche."""
from __future__ import annotations
import json, secrets, threading, time
from pathlib import Path

_lauf: dict = {}
_dienst: list = []
_schloss = threading.Lock()


def starten(ordner: str) -> str:
    """Startet den Kern genau einmal. Ergebnis als JSON: Anschluss und Geheimnis für das Cookie der WebView."""
    with _schloss:
        if not _lauf:
            from . import sicherung
            from .dienst import Dienst
            from .server import Verbund
            g = secrets.token_urlsafe(32); d = Dienst(Path(ordner) / "daten", None); v = Verbund(d, 0, g)
            threading.Thread(target=v.pc.serve_forever, daemon=True, name="alexandria").start()
            def pflege():
                while True:
                    time.sleep(3600)
                    try: sicherung.taeglich(d.db, d.sicherungen); d.nachsehen_falls_faellig()
                    except Exception as f: print("Pflege:", f)
            threading.Thread(target=pflege, daemon=True, name="pflege").start()
            d.leitung.netze = wlan; threading.Thread(target=d.leitung.dauerlauf, daemon=True, name="abgleich").start(); _dienst.append(d)
            _lauf.update(port=v.pc.server_address[1], geheimnis=g)
        return json.dumps(_lauf)


def wlan() -> list[str]:
    """Eigene Adressen, aber nur im WLAN oder am Kabel. Übers Mobilfunknetz wird nie nach dem PC gesucht."""
    from java import jclass
    k = jclass("com.chaquo.python.Python").getPlatform().getApplication().getSystemService("connectivity"); aus = []
    for n in k.getAllNetworks() or []:
        f, e = k.getNetworkCapabilities(n), k.getLinkProperties(n)
        if f is None or e is None or not (f.hasTransport(1) or f.hasTransport(3)) or f.hasTransport(4): continue      # 1 WLAN, 3 Kabel, 4 VPN
        aus += [str(a.getAddress().getHostAddress()) for a in e.getLinkAddresses().toArray()]
    return [a for a in aus if ":" not in a]


def probe(ordner: str, auftrag: str) -> str:
    """Nur für die Prüfung im Emulator, in der fertigen App nicht erreichbar: koppeln, ändern, abgleichen."""
    starten(ordner); d = _dienst[0]; a = json.loads(auftrag); aus = {"netze": wlan()}
    w = lambda t: next(x for x in d.werke() if x["titel"] == t)
    try:
        if a.get("code"): d.leitung.koppeln(a["code"], a.get("adresse"), "Prüfhandy")
        for t, k in (a.get("aendern") or {}).items(): d.werk_aendern(w(t)["id"], k)
        aus["stand"] = d.leitung.abgleichen(); aus["lesen"] = {t: d.db.eine("SELECT bewertung, notiz FROM eintrag WHERE werk_id=?", w(t)["id"]) for t in a.get("lesen", [])}
        aus["versionen"] = __import__("alexandria.buch", fromlist=["x"]).versionen(d.db); aus["ok"] = True
    except Exception as f: aus.update(ok=False, fehler=repr(f))
    return json.dumps(aus, ensure_ascii=False)


def selbsttest(ordner: str) -> str:
    from .selbsttest import alles
    o = Path(ordner) / "selbsttest"; o.mkdir(parents=True, exist_ok=True)
    return json.dumps(alles(o), ensure_ascii=False)
