"""Einstieg der Android-App. Wird aus Java (Chaquopy) gerufen und läuft im selben Prozess wie die Oberfläche."""
from __future__ import annotations
import json, secrets, threading, time
from pathlib import Path

_lauf: dict = {}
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
            _lauf.update(port=v.pc.server_address[1], geheimnis=g)
        return json.dumps(_lauf)


def selbsttest(ordner: str) -> str:
    from .selbsttest import alles
    o = Path(ordner) / "selbsttest"; o.mkdir(parents=True, exist_ok=True)
    return json.dumps(alles(o), ensure_ascii=False)
