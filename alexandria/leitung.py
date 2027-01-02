"""Verschlüsselte Leitung zwischen PC und Handy, nur im Heimnetz.

TLS 1.3 mit gemeinsamem Schlüssel (PSK) statt Zertifikaten: Beide Seiten beweisen einander, dass sie ihn kennen,
und jede Verbindung bekommt frische Sitzungsschlüssel. Wer mithört oder sich dazwischenstellt, kommt nicht hinein.
Gekoppelt wird einmal mit einem Code, den der PC anzeigt. Danach gilt ein eigener Schlüssel je Handy.

Der PC wartet, das Handy ruft an: erst holen, dann bringen. Was übertragen wird und wer gewinnt, regelt abgleich.py.
"""
from __future__ import annotations
import base64, hashlib, ipaddress, json, secrets, socket, socketserver, ssl, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from . import __version__, abgleich, buch
from .db import SCHEMA_VERSION, jetzt

ABSTAND = 2                      # Anschluss fürs Koppeln und Abgleichen: der des Programms plus zwei
ANSCHLUSS = 8777 + ABSTAND
ZEICHEN = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"      # ohne I, O, 0 und 1, damit sich beim Abtippen nichts verwechseln lässt
GUELTIG, VERSUCHE, PAUSE = 600, 20, 300
MAX = 32 * 1024 * 1024
MOEGLICH = bool(getattr(ssl, "HAS_PSK", False)) and hasattr(ssl.SSLContext, "set_psk_server_callback")


class LeitungFehler(ValueError):
    pass


def _code_schluessel(code: str) -> bytes: return hashlib.pbkdf2_hmac("sha256", code.encode(), b"alexandria-koppeln-1", 200_000)


def code_lesen(text) -> str:
    c = "".join(z for z in str(text or "").upper() if z.isalnum())
    if len(c) != 16 or any(z not in ZEICHEN for z in c): raise LeitungFehler("Der Code hat 16 Zeichen. Bitte noch einmal vom PC ablesen.")
    return c


def im_heimnetz(adresse: str) -> bool:
    try: a = ipaddress.ip_address(adresse)
    except ValueError: return False
    return a.is_loopback or a.version == 4 and any(a in ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def _kontext(server: bool) -> ssl.SSLContext:
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    c.minimum_version = c.maximum_version = ssl.TLSVersion.TLSv1_3
    c.check_hostname = False
    # Ein Gegenüber, das statt des gemeinsamen Schlüssels ein Zertifikat vorzeigt, wird abgelehnt: Es gibt keins, dem wir trauen
    c.verify_mode = ssl.CERT_NONE if server else ssl.CERT_REQUIRED
    if server: c.num_tickets = 0
    return c


def senden(s, d: dict):
    b = json.dumps(d, ensure_ascii=False).encode()
    if len(b) > MAX: raise LeitungFehler("Das Paket ist zu groß.")
    s.sendall(len(b).to_bytes(4, "big") + b)


def _genau(s, n):
    b = bytearray()
    while len(b) < n:
        t = s.recv(min(65536, n - len(b)))
        if not t: raise ConnectionError("Verbindung beendet")
        b += t
    return bytes(b)


def lesen(s) -> dict:
    n = int.from_bytes(_genau(s, 4), "big")
    if n > MAX: raise LeitungFehler("Das Paket ist zu groß.")
    try: d = json.loads(_genau(s, n))
    except ValueError: raise LeitungFehler("Unlesbare Nachricht") from None
    if not isinstance(d, dict): raise LeitungFehler("Unlesbare Nachricht")
    return d


class _Annahme(socketserver.BaseRequestHandler):
    def handle(self):
        l: Leitung = self.server.leitung; wer = {}
        if not im_heimnetz(self.client_address[0]): return
        self.request.settimeout(30)
        def schluessel(kennung):
            k = l.schluessel_fuer(kennung)
            if k: wer["id"] = kennung
            return k or b""
        c = _kontext(True); c.set_psk_server_callback(schluessel)
        try:
            with c.wrap_socket(self.request, server_side=True) as s:
                if not wer: return
                while True:
                    try: aus = l.beantworten(wer["id"], lesen(s))
                    except (ValueError, KeyError, TypeError) as f: aus = {"fehler": str(f) if isinstance(f, ValueError) else "Ungültige Nachricht"}
                    senden(s, aus)
        except (OSError, ssl.SSLError): pass      # falscher Schlüssel, aufgelegt, Zeit abgelaufen


class _Server(socketserver.ThreadingTCPServer):
    daemon_threads, block_on_close = True, False
    allow_reuse_address = sys.platform != "win32"
    def handle_error(self, anfrage, adresse): pass


class Leitung:
    """Hängt am Dienst. Am PC der wartende, am Handy der anrufende Teil."""
    def __init__(self, db, netze=lambda: []):
        self.db, self.netze, self.server, self.port = db, netze, None, None
        self._code, self._weck, self._schloss = None, threading.Event(), threading.Lock()
        self._laeuft, self._fehler, self._neu, self._suche = False, None, 0, -1e9

    # ---------- gemerkte Kopplungen: Zugangsdaten, kommen nie in Export oder Abgleich ----------
    def kopplungen(self) -> dict: return self.db.hole("kopplungen") or {}
    def _merke(self, kid, **neu):
        with self.db.schloss:
            k = self.kopplungen()
            if kid in k or "schluessel" in neu: k[kid] = {**k.get(kid, {}), **neu}; self.db.setze("kopplungen", k)
    def trennen(self, kid):
        with self.db.schloss: k = self.kopplungen(); k.pop(kid, None); self.db.setze("kopplungen", k)
        if not k and not self._code: self.schliessen()
        self._fehler = None
        return self.stand()

    def stand(self) -> dict:
        return {"moeglich": MOEGLICH, "wartet": bool(self.server), "laeuft": self._laeuft, "fehler": self._fehler, "neu": self._neu, "code_offen": bool(self._code and self._code["bis"] > time.monotonic()),
                "geraete": [{"id": i, **{f: k.get(f) for f in ("name", "seit", "zuletzt")}} for i, k in self.kopplungen().items()]}

    # ---------- PC ----------
    def oeffnen(self, port: int):
        self.port = port
        if self.server: return
        if not MOEGLICH: raise LeitungFehler("Für den Abgleich ist das Python auf diesem PC zu alt. Starte einmal „werkzeuge\\python_holen.ps1“, das legt ein passendes in den Ordner „laufzeit“.")
        try: self.server = _Server(("0.0.0.0", port), _Annahme)
        except OSError as f: raise LeitungFehler(f"Der Anschluss {port} ist auf diesem PC schon belegt.") from f
        self.server.leitung = self
        threading.Thread(target=self.server.serve_forever, daemon=True, name="leitung").start()

    def schliessen(self):
        s, self.server = self.server, None
        if s: s.shutdown(); s.server_close()

    def neuer_code(self, port: int) -> dict:
        self.oeffnen(port); c = "".join(secrets.choice(ZEICHEN) for _ in range(16))
        self._code = {"schluessel": _code_schluessel(c), "bis": time.monotonic() + GUELTIG, "rest": VERSUCHE}
        return {"code": "-".join(c[i:i + 4] for i in range(0, 16, 4)), "minuten": GUELTIG // 60}

    def schluessel_fuer(self, kennung) -> bytes | None:
        if kennung == "koppeln":
            c = self._code
            if not c or c["bis"] < time.monotonic() or c["rest"] <= 0: self._code = None; return None
            c["rest"] -= 1; return c["schluessel"]
        k = self.kopplungen().get(kennung or "")
        return base64.b64decode(k["schluessel"]) if k else None

    def beantworten(self, wer: str, d: dict) -> dict:
        was = d.get("was")
        if was == "hallo":
            if d.get("format") != abgleich.VERSION or d.get("schema") != SCHEMA_VERSION: raise LeitungFehler("PC und Handy haben verschiedene Alexandria-Versionen. Bitte beide aktualisieren.")
            return {"versionen": buch.versionen(self.db), "programm": __version__}
        if wer == "koppeln":
            # Mit dem Code darf man genau eines: sich einen eigenen Schlüssel holen, und das nur einmal
            with self._schloss:
                if was != "koppeln" or not self._code: raise LeitungFehler("Der Code ist abgelaufen. Am PC einen neuen anzeigen lassen.")
                self._code = None
            kid, s, g = "k" + secrets.token_hex(8), base64.b64encode(secrets.token_bytes(32)).decode(), str(d.get("geraet"))[:40]
            with self.db.schloss:
                k = {i: x for i, x in self.kopplungen().items() if x.get("geraet") != g}      # dasselbe Handy noch einmal: alter Schlüssel verfällt
                k[kid] = {"name": str(d.get("name") or "Handy")[:60], "geraet": g, "schluessel": s, "seit": jetzt()}; self.db.setze("kopplungen", k)
            return {"id": kid, "schluessel": s, "name": socket.gethostname()[:60]}
        if wer not in self.kopplungen(): raise LeitungFehler("Dieses Handy ist nicht mehr gekoppelt.")
        if was == "holen":
            k = d.get("kennt")
            if not isinstance(k, dict) or not all(isinstance(n, int) for n in k.values()): raise LeitungFehler("Ungültige Nachricht")
            return abgleich.paket(self.db, k)
        if was == "bringen": return abgleich.annehmen(self.db, d.get("paket"))
        if was == "fertig": self._merke(wer, zuletzt=jetzt()); return {"ok": True}
        raise LeitungFehler("Unbekannte Nachricht")

    # ---------- Handy ----------
    def _anrufen(self, adresse, port, kennung, schluessel, frist=6.0):
        roh = socket.create_connection((adresse, port), timeout=frist)
        try:
            c = _kontext(False); c.set_psk_client_callback(lambda hinweis: (kennung, schluessel)); s = c.wrap_socket(roh)
            if s.getpeercert(True) is not None: raise ssl.SSLError("Zertifikat statt Schlüssel")
            s.settimeout(60); return s
        except BaseException: roh.close(); raise

    @staticmethod
    def _frage(s, **d):
        senden(s, d); a = lesen(s)
        if "fehler" in a: raise LeitungFehler(str(a["fehler"])[:300])
        return a

    def _suchen(self, port) -> list[str]:
        """Welche Geräte im eigenen WLAN nehmen auf unserem Anschluss ab? Ob es der richtige PC ist, zeigt erst der Schlüssel."""
        ziele = []
        for n in self.netze():
            if im_heimnetz(n) and not n.startswith("127."): ziele += [str(h) for h in ipaddress.ip_network(f"{n}/24", strict=False).hosts() if str(h) != n]
        def offen(z):
            try: socket.create_connection((z, port), timeout=.8).close(); return z
            except OSError: return None
        with ThreadPoolExecutor(64) as p: return [z for z in p.map(offen, dict.fromkeys(ziele)) if z]

    def _verbinden(self, kennung, schluessel, adresse, port, suchen=True):
        abgelehnt = False
        def probe(z):
            nonlocal abgelehnt
            try: return self._anrufen(z, port, kennung, schluessel)
            except (ConnectionRefusedError, TimeoutError): pass
            except (ssl.SSLError, ConnectionError): abgelehnt = True
            except OSError: pass
        if adresse and (s := probe(adresse)): return s, adresse
        if suchen:
            self._suche = time.monotonic()
            for z in self._suchen(port):
                if z != adresse and (s := probe(z)): return s, z
        if abgelehnt and kennung == "koppeln": raise LeitungFehler("Der PC hat den Code nicht angenommen. Bitte am PC einen neuen anzeigen lassen und genau abtippen.")
        raise LeitungFehler("Dein PC ist gerade nicht erreichbar. Läuft Alexandria dort, und sind beide im selben WLAN?" if not abgelehnt else "Der PC lehnt dieses Handy ab. Bitte neu koppeln.")

    def koppeln(self, code, adresse=None, name=None) -> dict:
        if not MOEGLICH: raise LeitungFehler("Auf diesem Gerät ist keine verschlüsselte Verbindung möglich.")
        c, port = code_lesen(code), ANSCHLUSS; adresse = str(adresse or "").strip() or None
        if adresse and ":" in adresse:
            adresse, p = adresse.rsplit(":", 1)
            if not p.isdigit() or not 0 < int(p) < 65536: raise LeitungFehler("Die Adresse ist ungültig.")
            port = int(p)
        if adresse and not im_heimnetz(adresse): raise LeitungFehler("Bitte die Adresse aus deinem Heimnetz eingeben, zum Beispiel 192.168.1.20.")
        s, wo = self._verbinden("koppeln", _code_schluessel(c), adresse, port, suchen=not adresse)
        with s:
            self._frage(s, was="hallo", format=abgleich.VERSION, schema=SCHEMA_VERSION)
            a = self._frage(s, was="koppeln", geraet=buch.geraet(self.db), name=name or "Handy")
        self.db.setze("kopplungen", {a["id"]: {"name": a["name"], "schluessel": a["schluessel"], "adresse": wo, "port": port, "seit": jetzt()}})
        return self.abgleichen()

    def abgleichen(self, suchen=True, warten=60) -> dict:
        """Ein vollständiger Abgleich. Jedes angenommene Häppchen bleibt, auch wenn die Verbindung danach abreißt."""
        if not self._schloss.acquire(timeout=warten): return self.stand()
        try:
            k = next(iter(self.kopplungen().items()), None)
            if not k: return self.stand()
            self._laeuft, kid = True, k[0]; k = k[1]
            s, wo = self._verbinden(kid, base64.b64decode(k["schluessel"]), k.get("adresse"), k.get("port", ANSCHLUSS), suchen)
            with s:
                self._frage(s, was="hallo", format=abgleich.VERSION, schema=SCHEMA_VERSION)
                self._neu = abgleich.holen(self.db, lambda v, n: self._frage(s, was="holen", kennt=v))
                dort = self._frage(s, was="hallo", format=abgleich.VERSION, schema=SCHEMA_VERSION)["versionen"]
                while (p := abgleich.paket(self.db, dort))["aenderungen"]: dort = self._frage(s, was="bringen", paket=p)["versionen"]
                self._frage(s, was="fertig")
            self._merke(kid, zuletzt=jetzt(), adresse=wo); self._fehler = None
        except (OSError, ValueError) as f:
            self._fehler = str(f) if isinstance(f, ValueError) and not isinstance(f, ssl.SSLError) else "Die Verbindung zum PC ist abgerissen. Beim nächsten Mal geht es an derselben Stelle weiter."
            raise LeitungFehler(self._fehler) from f
        finally: self._laeuft = False; self._schloss.release()
        return self.stand()

    def anstossen(self): self._weck.set()

    def dauerlauf(self):
        """Am Handy: beim Öffnen, kurz nach jeder Änderung und sonst alle fünf Minuten. Scheitert es, bleibt alles hier und geht später mit."""
        while True:
            if self.kopplungen():
                try: self.abgleichen(suchen=time.monotonic() - self._suche > 2 * PAUSE)
                except LeitungFehler: pass
                except Exception as f: self._fehler = "Beim Abgleich ist etwas schiefgegangen."; print("Abgleich:", repr(f))
            self._weck.wait(PAUSE); time.sleep(3 if self._weck.is_set() else 0); self._weck.clear()
