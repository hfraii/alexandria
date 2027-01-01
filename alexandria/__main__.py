"""Start: python -m alexandria"""
from __future__ import annotations
import argparse, json, sys, threading, time, urllib.request, webbrowser
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
PORT = 8777


def laeuft_schon(port) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/start", timeout=2) as a:
            return a.headers.get("Server", "").startswith("Alexandria") and "version" in json.load(a)
    except (OSError, ValueError): return False


def main():
    if sys.version_info < (3, 10): sys.exit("Alexandria braucht Python 3.10 oder neuer.")
    a = argparse.ArgumentParser(prog="alexandria")
    a.add_argument("--port", type=int, default=PORT); a.add_argument("--daten", type=Path, default=WURZEL / "daten")
    a.add_argument("--profil", type=Path, default=None, help="Profil (JSON). Sonst wird eines neben dem Programm gesucht, ohne geht es neutral los."); a.add_argument("--ohne-browser", action="store_true")
    o = a.parse_args()
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    adresse = f"http://127.0.0.1:{o.port}/"
    if laeuft_schon(o.port):
        print("Alexandria läuft schon, ich öffne sie nur."); o.ohne_browser or webbrowser.open(adresse); return
    from . import sicherung
    from .dienst import Dienst
    from .migration import MigrationFehler
    from .profil import suchen
    from .server import Verbund
    try:
        dienst = Dienst(o.daten, o.profil or suchen()); v = Verbund(dienst, o.port)
    except FileNotFoundError as f: sys.exit(f"Datei fehlt: {f.filename}")
    except MigrationFehler as f: sys.exit(str(f))
    except OSError as f: sys.exit(f"Alexandria konnte nicht starten: {f}\nVielleicht ist Anschluss {o.port} belegt. Dann mit --port 8900 starten.")

    def pflege():
        while True:
            try: sicherung.taeglich(dienst.db, dienst.sicherungen); dienst.nachsehen_falls_faellig()
            except Exception as f: print("Pflege:", f)
            time.sleep(3600)
    threading.Thread(target=pflege, daemon=True).start()
    print(f"\n  ALEXANDRIA ist geöffnet: {adresse}\n  Dieses Fenster offen lassen. Zum Beenden schließen.\n", flush=True)
    if not o.ohne_browser: threading.Timer(.4, webbrowser.open, (adresse,)).start()
    try: v.laufen()
    except KeyboardInterrupt: pass


if __name__ == "__main__": main()
