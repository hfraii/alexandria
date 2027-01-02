"""Kleiner lokaler Webserver. Am PC nur über 127.0.0.1, fürs Handy optional ein zweiter mit Kopplung."""
from __future__ import annotations
import hmac, json, mimetypes, re, sys, threading, traceback
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from . import leitung, sicherung, termine
from .dienst import Dienst
from .quellen.basis import QuelleFehler
from .rueckmeldung import zuruecknehmen

WEB = Path(__file__).resolve().parent.parent / "web"
mimetypes.add_type("text/javascript", ".js"); mimetypes.add_type("font/woff2", ".woff2"); mimetypes.add_type("image/webp", ".webp"); mimetypes.add_type("application/manifest+json", ".webmanifest")
CSP = "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
MAX_KOERPER = 64 * 1024 * 1024

# (Methode, Muster, Funktion(dienst, teile, daten, server), nur_am_pc)
WEGE = [
    ("GET", r"start", lambda d, t, k, s: d.start(s.fern), False),
    ("POST", r"empfehlen", lambda d, t, k, s: d.empfehlen(k), False),
    ("POST", r"rueckmeldung", lambda d, t, k, s: d.rueckmelden(k), False),
    ("DELETE", r"rueckmeldung/(\d+)", lambda d, t, k, s: zuruecknehmen(d.db, int(t[0])) or {"ok": True}, False),
    ("GET", r"werke", lambda d, t, k, s: d.werke(), False),
    ("POST", r"werke", lambda d, t, k, s: d.werk_neu(k), False),
    ("GET", r"werke/(\d+)", lambda d, t, k, s: d.werk(int(t[0])), False),
    ("PATCH", r"werke/(\d+)", lambda d, t, k, s: d.werk_aendern(int(t[0]), k), False),
    ("DELETE", r"werke/(\d+)", lambda d, t, k, s: d.werk_loeschen(int(t[0])), False),
    ("GET", r"papierkorb", lambda d, t, k, s: d.papierkorb(), False),
    ("POST", r"papierkorb/(\d+)", lambda d, t, k, s: d.werk_zurueckholen(int(t[0])), False),
    ("GET", r"klaeren", lambda d, t, k, s: d.zu_klaeren(), False),
    ("POST", r"klaeren", lambda d, t, k, s: d.klaeren(k), False),
    ("POST", r"werke/(\d+)/cover", lambda d, t, k, s: d.cover(int(t[0]), k), False),
    ("GET", r"zuordnung", lambda d, t, k, s: d.zuordnungen(), False),
    ("POST", r"zuordnung/(\d+)", lambda d, t, k, s: d.zuordnen(int(t[0]), k), False),
    ("GET", r"geschmack", lambda d, t, k, s: d.geschmack(), False),
    ("PATCH", r"geschmack/(\w+)", lambda d, t, k, s: d.merkmal_aendern(t[0], k), False),
    ("GET", r"einstellungen", lambda d, t, k, s: d.einstellungen(), False),
    ("PATCH", r"einstellungen", lambda d, t, k, s: d.einstellen(k, s.fern), False),
    ("POST", r"quellen/suche", lambda d, t, k, s: d.quelle_suchen(k), False),
    ("POST", r"quellen/uebernehmen", lambda d, t, k, s: d.quelle_uebernehmen(k), False),
    ("GET", r"aufgabe", lambda d, t, k, s: d.aufgabe.stand, False),
    ("POST", r"aufgabe/(\w+)", lambda d, t, k, s: d.aufgabe.starten(t[0]), False),
    ("DELETE", r"aufgabe", lambda d, t, k, s: d.aufgabe.anhalten() or d.aufgabe.stand, False),
    ("GET", r"gefuehl/(\d+)", lambda d, t, k, s: d.gefuehl_auswahl(int(t[0])), False),
    ("POST", r"gefuehl", lambda d, t, k, s: d.gefuehl(k), False),
    ("GET", r"fundus", lambda d, t, k, s: d.fundus_stand(), False),
    ("POST", r"fundus/suche", lambda d, t, k, s: d.fundus_suchen(k), False),
    ("POST", r"fundus/(Q\d{1,12})", lambda d, t, k, s: d.fundus_aufnehmen(t[0]), False),
    ("GET", r"agora", lambda d, t, k, s: d.agora(), False),
    ("GET", r"theater", lambda d, t, k, s: d.theater(), False),
    ("GET", r"anstehend", lambda d, t, k, s: d.anstehend(), False),
    ("POST", r"termine", lambda d, t, k, s: termine.anlegen(d.db, k), False),
    ("PATCH", r"termine/(t[0-9a-f]{32})", lambda d, t, k, s: termine.aendern(d.db, t[0], k), False),
    ("DELETE", r"termine/(t[0-9a-f]{32})", lambda d, t, k, s: termine.aendern(d.db, t[0], None), False),
    ("GET", r"sicherungen", lambda d, t, k, s: sicherung.liste(d.sicherungen), False),
    ("POST", r"sicherungen", lambda d, t, k, s: {"name": sicherung.sichern(d.db, d.sicherungen).name}, False),
    ("POST", r"sicherungen/([\w.-]+)/zurueck", lambda d, t, k, s: {"vorher": sicherung.zurueck(d.db, d.sicherungen, t[0], bool(k.get("ueberall")))}, True),
    ("GET", r"export", lambda d, t, k, s: sicherung.exportieren(d.db), True),
    ("POST", r"import", lambda d, t, k, s: sicherung.importieren(d.db, k, d.sicherungen), True),
    ("GET", r"abgleich", lambda d, t, k, s: d.leitung.stand(), True),
    ("POST", r"abgleich", lambda d, t, k, s: d.leitung.abgleichen(), True),
    ("POST", r"abgleich/code", lambda d, t, k, s: d.leitung.neuer_code(s.verbund.port + leitung.ABSTAND), True),
    ("POST", r"abgleich/koppeln", lambda d, t, k, s: d.leitung.koppeln(k.get("code"), k.get("adresse"), k.get("name")), True),
    ("DELETE", r"abgleich/(k[0-9a-f]{16})", lambda d, t, k, s: d.leitung.trennen(t[0]), True),
    ("GET", r"handy", lambda d, t, k, s: d.handy(), True),
    ("POST", r"handy", lambda d, t, k, s: s.verbund.fern_schalten(bool(k.get("an"))), True),
    ("POST", r"handy/code", lambda d, t, k, s: d.koppel_code(k.get("adresse")), True),
    ("DELETE", r"handy/(\d+)", lambda d, t, k, s: d.geraet_weg(int(t[0])), True),
]
WEGE = [(m, re.compile(rf"^/api/{p}$"), f, pc) for m, p, f, pc in WEGE]


class Anfrage(BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version = "HTTP/1.1", "Alexandria", ""
    timeout = 60

    def log_message(self, *a): pass
    def do_GET(self): self.los("GET")
    def do_HEAD(self): self.los("GET")
    def do_POST(self): self.los("POST")
    def do_PATCH(self): self.los("PATCH")
    def do_DELETE(self): self.los("DELETE")

    def antwort(self, code, daten=b"", typ="application/json; charset=utf-8", **kopf):
        if not isinstance(daten, bytes): daten = json.dumps(daten, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Type": typ, "Content-Length": str(len(daten)), "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                     "Content-Security-Policy": CSP, "Cache-Control": "no-store", **{k.replace("_", "-"): v for k, v in kopf.items()}}.items(): self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(daten)

    def fehler(self, code, text):
        self.close_connection = True      # ein ungelesener Körper soll die nächste Anfrage nicht stören
        self.antwort(code, {"fehler": text}, Connection="close")

    def host_ok(self):
        """Schutz gegen DNS-Rebinding: Nur die eigenen Adressen werden bedient."""
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return h in ("127.0.0.1", "localhost") or (self.server.fern and h in self.server.dienst.adressen())

    def los(self, methode):
        pfad, d = unquote(urlsplit(self.path).path), self.server.dienst
        try:
            if not self.host_ok(): return self.fehler(403, "Unbekannte Adresse")
            if self.server.geheimnis:
                c = SimpleCookie(self.headers.get("Cookie") or "").get("app")
                if not c or not hmac.compare_digest(c.value.encode(), self.server.geheimnis.encode()): return self.fehler(401, "Kein Zugang")
            if methode == "GET" and not pfad.startswith(("/api/", "/cover/")): return self.datei(WEB, pfad.lstrip("/") or "index.html")
            if methode != "GET" and self.headers.get("X-Alexandria") != "1": return self.fehler(403, "Anfrage ohne Kennung")
            if methode == "POST" and pfad == "/api/koppeln" and self.server.fern:
                k = self.koerper(); s = d.koppeln(k.get("code"), k.get("name"))
                return self.antwort(200, {"ok": True}, Set_Cookie=f"alexandria={s}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000")
            if self.server.fern:
                c = SimpleCookie(self.headers.get("Cookie") or "").get("alexandria")
                if not d.geraet_gueltig(c.value if c else None): return self.fehler(401, "Dieses Gerät ist noch nicht gekoppelt.")
            if pfad.startswith("/cover/"): return self.datei(d.covers, pfad[7:])
            if methode == "GET" and (m := re.fullmatch(r"/api/termine(?:/(t[0-9a-f]{32}))?\.ics", pfad)):
                return self.antwort(200, termine.kalender(d.db, m[1]).encode(), "text/calendar; charset=utf-8", Content_Disposition='attachment; filename="Alexandria.ics"')
            for m, muster, f, nur_pc in WEGE:
                t = muster.match(pfad)
                if m == methode and t:
                    if nur_pc and self.server.fern: return self.fehler(403, "Das geht nur direkt am PC.")
                    r = f(d, t.groups(), self.koerper() if methode in ("POST", "PATCH") else {}, self.server)
                    if d.app and methode != "GET" and not pfad.startswith(("/api/abgleich", "/api/empfehlen")): d.leitung.anstossen()
                    zusatz = {"Content_Disposition": f'attachment; filename="Alexandria-Export-{r["erstellt"][:10]}.json"'} if pfad == "/api/export" else {}
                    return self.antwort(200, r, **zusatz)
            self.fehler(404, "Nicht gefunden")
        except (ValueError, QuelleFehler) as f: self.fehler(400, str(f))
        except LookupError as f: self.fehler(404, str(f.args[0]) if f.args else "Nicht gefunden")
        except PermissionError as f: self.fehler(403, str(f))
        except (BrokenPipeError, ConnectionError, TimeoutError): self.close_connection = True
        except Exception:
            traceback.print_exc()
            self.fehler(500, "Unerwarteter Fehler. Details stehen im Startfenster.")

    def koerper(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_KOERPER: raise ValueError("Die Datei ist zu groß.")
        try: k = json.loads(self.rfile.read(n) or b"{}")
        except ValueError: raise ValueError("Unlesbare Anfrage")
        if not isinstance(k, dict): raise ValueError("Unlesbare Anfrage")
        return k

    def datei(self, wurzel: Path, name: str):
        p = (wurzel / name).resolve()
        if not p.is_relative_to(wurzel.resolve()) or not p.is_file(): return self.fehler(404, "Nicht gefunden")
        st = p.stat(); marke = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if self.headers.get("If-None-Match") == marke: return self.antwort(304, b"", ETag=marke, Cache_Control="no-cache")
        typ = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self.antwort(200, p.read_bytes(), typ + ("; charset=utf-8" if typ.startswith("text/") else ""), ETag=marke, Cache_Control="no-cache")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"   # unter Windows würde das einen zweiten Start auf demselben Port erlauben

    def __init__(self, adresse, dienst: Dienst, verbund, fern=False, geheimnis=None):
        # geheimnis: In der Android-App könnten sonst andere Apps auf demselben Gerät den Anschluss ansprechen
        self.dienst, self.verbund, self.fern, self.geheimnis = dienst, verbund, fern, geheimnis
        super().__init__(adresse, Anfrage)


class Verbund:
    """PC-Server und, falls eingeschaltet, der Server fürs Heimnetz."""
    def __init__(self, dienst: Dienst, port: int, geheimnis=None):
        self.dienst, self.port, self.fern = dienst, port, None
        self.pc = Server(("127.0.0.1", port), dienst, self, geheimnis=geheimnis)
        if geheimnis: dienst.app = True
        elif dienst.leitung.kopplungen():
            try: dienst.leitung.oeffnen(port + leitung.ABSTAND)
            except ValueError as f: print("Der Abgleich mit dem Handy konnte nicht starten:", f)
        if not geheimnis and dienst.db.hole("handy_zugriff"):
            try: self.fern_schalten(True)
            except ValueError as f: print("Handy-Zugriff konnte nicht starten:", f)

    def fern_schalten(self, an: bool):
        if an and not self.fern:
            try: self.fern = Server(("0.0.0.0", self.port + 1), self.dienst, self, fern=True)
            except OSError as f: raise ValueError(f"Der Anschluss {self.port + 1} ist auf diesem PC schon belegt.") from f
            threading.Thread(target=self.fern.serve_forever, daemon=True).start()
        elif not an and self.fern:
            self.fern.shutdown(); self.fern.server_close(); self.fern = None
        self.dienst.fern_port = self.fern.server_address[1] if self.fern else None
        self.dienst.db.setze("handy_zugriff", bool(self.fern))
        return self.dienst.handy()

    def laufen(self):
        try: self.pc.serve_forever()
        finally:
            if self.fern: self.fern.shutdown()
            self.dienst.leitung.schliessen(); self.pc.server_close(); self.dienst.schliessen()
