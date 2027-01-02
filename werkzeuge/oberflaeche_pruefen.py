"""Spielt die Bedienung in PC- und Handygröße durch. Braucht playwright und Chrome, nur für die Entwicklung.
Aufruf: python werkzeuge/oberflaeche_pruefen.py   (startet einen eigenen Server mit Wegwerfdaten)"""
import os, sys, tempfile, threading, time
from datetime import datetime, timezone
# Die Startwerte hängen von der Uhrzeit ab (spät abends nur 60 Minuten). Damit die Prüfung immer gleich läuft, ist hier immer Nachmittag
if hasattr(time, "tzset"): os.environ["TZ"] = f"Etc/GMT{datetime.now(timezone.utc).hour - 14:+d}"; time.tzset()
from pathlib import Path
W = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(W))
from playwright.sync_api import sync_playwright
from alexandria.dienst import Dienst
from alexandria.server import Verbund
from datetime import date, timedelta
from alexandria import agora, fundus, termine, theater
from tests.welt import Welt, gross
from tests.test_agora import Trends, Wiki, ani
from tests.test_fundus import KLEIN
from tests.test_theater import KINO


def fuellen(d):
    """Erfundene Daten für die Seiten, die sonst das Netz brauchen."""
    st = lambda: {"fertig": 0, "gesamt": 0, "fehler": []}; nie = lambda: False; h = date.today()
    fundus.sammeln(d.fund, Welt({**gross(900), **KLEIN}), st(), nie)
    agora.holen(d.db, d.fund, [Wiki({"de": {"Sternenfall (Film)": 900, "Dark (Fernsehserie)": 800}, "en": {"Starfall (film)": 700}}, {"Sternenfall (Film)": lambda i: 40000 if i < 7 else 9000, "Dark (Fernsehserie)": lambda i: 5100, "Starfall (film)": lambda i: 50}),
                               Trends("anilist", [ani("Ein sehr langer erfundener Titel für die Breite", {10: 5000, 100: 9000}, schnitt=68), ani("Sternenfall", {80: 500}, art="film", jahr=2014, kennung="901")])], st(), nie)
    d.einstellen({"kinos": [KINO, {"name": "Ohne Feed", "ort": "Musterstadt", "link": "https://kino.example/2", "feed": None}]}); t = h + timedelta(days=3)
    feed = f"<rss><channel><item><title>Nimona</title><link>https://kino.example/n</link><description>&lt;table&gt;&lt;tr&gt;&lt;td&gt;{t:%d.%m.}&lt;/td&gt;&lt;td&gt;20:30 Uhr&lt;/td&gt;&lt;td&gt;OmU &lt;a href='https://kino.example/t'&gt;Karten&lt;/a&gt;&lt;/td&gt;&lt;/tr&gt;&lt;/table&gt;</description></item></channel></rss>".encode()
    theater.holen(d.db, d.fund, type("Q", (), {"feed": lambda s, u: feed})(), st(), nie)
    termine.anlegen(d.db, {"art": "vorstellung", "titel": "Heutige Vorstellung", "datum": f"{h}T23:59", "text": "Testlichtspiele"})
    d.fund.merke("kommend", [{"schluessel": "tvmaze:7", "art": "folge", "titel": "Andor", "datum": str(t), "text": "Staffel 3, Folge 1", "url": None, "quelle": "tvmaze", "werk": None, "stand": str(h)}])
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--no-proxy-server"])
    for name, groesse, handy in (("pc", (1440, 860), False), ("laptop", (1280, 640), False), ("handy", (412, 892), True), ("klein", (360, 640), True), ("tablet", (820, 1180), True)):
        d = Dienst(Path(tempfile.mkdtemp()), W / "tests/daten/Alexandria_Test_v1.json"); v = Verbund(d, 0); v.port = v.pc.server_address[1]
        threading.Thread(target=v.pc.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{v.port}/"
        c = b.new_context(viewport={"width": groesse[0], "height": groesse[1]}, is_mobile=handy, has_touch=handy); g = c.new_page(); fehler = []
        g.on("pageerror", lambda e: fehler.append(str(e))); g.on("console", lambda m: fehler.append(m.text) if m.type == "error" else None)
        g.goto(u); g.wait_for_selector(".entertain")
        k = g.locator(".entertain").bounding_box(); assert k["y"] + k["height"] <= groesse[1] - (60 if handy and groesse[0] < 700 else 0), (name, k)
        kopf = g.locator(".lagesatz").bounding_box(); assert kopf["y"] > 50, (name, kopf)
        g.locator(".wort").first.click(); g.get_by_role("button", name="Erschöpft", exact=True).click(); assert "erschöpft" in g.locator(".lagesatz").inner_text()
        g.locator(".wort").nth(5).click(); g.get_by_role("button", name="Film", exact=True).click(); g.get_by_role("button", name="Fertig", exact=True).click(); assert "Film" in g.locator(".lagesatz").inner_text()
        g.click(".entertain"); g.wait_for_selector(".karte"); assert g.locator(".karte").count() == 3
        t = g.locator(".karte h2").first.inner_text(); g.locator(".karte").first.get_by_role("button", name="Heute nicht").click()
        g.wait_for_function("t=>!document.querySelector('.karte.weg')&&document.querySelector('.karte h2').textContent!==t", arg=t)
        g.get_by_role("button", name="Rückgängig").click(); g.wait_for_function("t=>document.querySelector('.karte h2').textContent===t", arg=t); assert not d.db.alle("SELECT * FROM rueckmeldung")
        g.locator(".karte summary").first.click(); g.get_by_role("button", name="Drei andere zeigen").click(); g.wait_for_timeout(300); assert g.locator(".karte").count() == 3
        g.locator(".karte .haupt").first.click(); g.wait_for_selector(".karte.weg"); assert d.db.eine("SELECT COUNT(*) n FROM eintrag WHERE zustand='aktiv'")["n"] == 0 and d.db.eine("SELECT COUNT(*) n FROM eintrag WHERE gewaehlt IS NOT NULL")["n"] == 1
        d.db.tu("UPDATE eintrag SET gewaehlt=strftime('%Y-%m-%dT%H:%M:%S','now','-1 day') WHERE gewaehlt IS NOT NULL"); g.goto(u + "#/optionen"); g.reload(); g.goto(u + "#/"); g.wait_for_selector(".nachfrage"); g.screenshot(path=f"/tmp/s_{name}_halle.png"); g.get_by_role("button", name="Angefangen").click(); g.get_by_text("Steht jetzt unter Mittendrin.").wait_for(); assert d.db.eine("SELECT COUNT(*) n FROM eintrag WHERE zustand='aktiv'")["n"] == 1
        g.goto(u + "#/"); g.wait_for_selector(".einer"); g.click(".einer"); g.wait_for_selector(".karte"); assert g.locator(".karte").count() == 1
        i = d.db.eine("SELECT id FROM werk WHERE titel='Andor'")["id"]; g.goto(u + f"#/werk/{i}"); g.get_by_role("button", name="9 von 10").click(); g.wait_for_selector(".noten .voll")
        g.get_by_role("button", name="Eins weiter").click(); g.wait_for_timeout(300); e = d.db.eine("SELECT * FROM eintrag WHERE werk_id=?", i); assert (e["bewertung"], e["folge"], e["zustand"]) == (9, 1, "aktiv"), e
        g.get_by_role("button", name="Anbieter eintragen").click(); g.get_by_label("Anbieter", exact=True).fill("Disney+"); g.get_by_role("button", name="Speichern").click(); g.wait_for_selector(".angebote li")
        g.goto(u + "#/entdecken"); g.wait_for_selector(".kandidat"); g.locator(".kandidat button").first.click(); g.wait_for_timeout(500); assert d.db.eine("SELECT COUNT(*) n FROM zuordnung WHERE bestaetigt=0")["n"] == 1
        g.get_by_label("Titel", exact=True).fill("<img src=x onerror=alert(1)>"); g.get_by_role("button", name="Aufnehmen", exact=True).click(); g.wait_for_selector(".werktext h1"); assert "<img" in g.locator("h1").inner_text()
        g.get_by_role("button", name="Titel, Jahr oder Art berichtigen").click(); g.get_by_label("Titel", exact=True).fill("Berichtigt"); g.get_by_label("Jahr", exact=True).fill("2001"); g.get_by_role("button", name="Speichern").click(); g.wait_for_function("()=>document.querySelector('.werktext h1').textContent==='Berichtigt'")
        g.get_by_role("button", name="Aus der Bibliothek löschen").click(); g.get_by_role("button", name="In den Papierkorb").click(); g.wait_for_selector(".netz"); g.goto(u + "#/optionen"); g.get_by_role("button", name="Zurückholen").click(); g.get_by_text("Leer.").wait_for(); assert d.db.eine("SELECT geloescht g FROM werk WHERE titel='Berichtigt'")["g"] == 0
        g.goto(u + "#/klaeren"); g.wait_for_selector(".treffer"); g.screenshot(path=f"/tmp/s_{name}_klaeren.png"); g.get_by_role("button", name="Mindhunter: Ganz").click(); g.get_by_text("Mindhunter: abgeschlossen.").wait_for(); g.get_by_role("button", name=": Ja").first.click(); g.wait_for_timeout(300); assert d.db.eine("SELECT COUNT(*) n FROM beleg WHERE feld='ton_de' AND quelle='du'")["n"] == 1
        g.goto(u + "#/bibliothek"); g.wait_for_selector(".netz a"); g.get_by_label("Titel suchen").fill("bebop"); assert g.locator(".netz a").count() == 1
        g.goto(u + "#/geschmack"); g.locator("summary").first.click(); g.locator(".stufen button").first.click(); g.wait_for_timeout(300); assert d.db.eine("SELECT COUNT(*) n FROM merkmal WHERE eigen IS NOT NULL")["n"] == 1
        g.goto(u + "#/optionen"); g.get_by_role("button", name="Netflix").click(); g.wait_for_timeout(300); assert d.db.hole("anbieter") == ["Netflix"]
        g.get_by_role("button", name="Jetzt sichern").click(); g.wait_for_timeout(500)
        # Ausbau: erst leer, dann mit Daten
        for s in ("agora", "theater", "anstehend", "gefuehl"): g.goto(u + "#/" + s); g.wait_for_selector(".seite h1"); g.wait_for_timeout(150)
        assert d.db.hole("quellen_erlaubt") == []; fuellen(d)
        q = d.db.eine("SELECT id FROM werk WHERE titel='Arcane'")["id"]; g.goto(u + f"#/werk/{q}"); g.get_by_role("link", name="Ich vermisse dieses Gefühl").click(); g.wait_for_selector(".funde li")
        assert g.locator(".gruppe .marke[aria-pressed=true]").count() == 3; vor = g.locator(".treffwerke").inner_text(); g.locator(".gefuehlwahl > .gruppe .marke[aria-pressed=false]").first.click(); g.wait_for_function("v=>document.querySelector('.treffwerke').innerText!==v", arg=vor)
        g.screenshot(path=f"/tmp/s_{name}_gefuehl.png", full_page=True); g.locator(".funde button").first.click(); g.get_by_text("steht auf der Watchlist.").first.wait_for()
        g.goto(u + f"#/werk/{q}"); g.get_by_role("button", name="Berichtigen", exact=True).click(); g.locator(".deuten li").first.get_by_role("button", name="trifft nicht zu").click(); g.locator("dialog").get_by_role("button", name="Speichern").click(); g.wait_for_timeout(400); assert d.db.eine("SELECT COUNT(*) n FROM aenderung WHERE objekt='deutung'")["n"] == 1
        g.goto(u + "#/agora"); g.wait_for_selector(".gespraech li"); g.screenshot(path=f"/tmp/s_{name}_agora.png", full_page=True); g.get_by_role("button", name="Ich will mitreden können").click(); g.wait_for_selector(".einstieg")
        g.goto(u + "#/theater"); g.wait_for_selector(".zeiten li"); g.screenshot(path=f"/tmp/s_{name}_theater.png", full_page=True); g.get_by_role("button", name="Merken", exact=True).click(); g.get_by_text("Gemerkt für").wait_for(); assert d.db.eine("SELECT COUNT(*) n FROM termin")["n"] == 2
        g.goto(u + "#/anstehend"); g.wait_for_selector(".starts li"); g.get_by_role("button", name="Erinnern", exact=True).click(); g.wait_for_timeout(400); g.screenshot(path=f"/tmp/s_{name}_anstehend.png", full_page=True); assert d.db.eine("SELECT COUNT(*) n FROM termin")["n"] == 3
        g.goto(u + "#/entdecken"); g.wait_for_selector(".gaenge"); g.screenshot(path=f"/tmp/s_{name}_entdecken.png"); g.get_by_label("Titel", exact=True).fill("sternenfall"); g.get_by_label("Art", exact=True).select_option("film"); g.get_by_role("button", name="Suchen", exact=True).click(); g.locator(".treffer button").first.click(); g.wait_for_selector(".werktext h1")
        g.goto(u + "#/optionen"); g.reload(); g.goto(u + "#/"); g.get_by_text("Heute: Heutige Vorstellung").wait_for(); g.wait_for_timeout(700); g.screenshot(path=f"/tmp/s_{name}_halle2.png")
        for s in ("", f"werk/{i}", "bibliothek", "entdecken", "geschmack", "optionen", "klaeren", "agora", "theater", "anstehend", "gefuehl", f"gefuehl/{q}"):
            g.goto(u + "#/" + s); g.wait_for_timeout(350); ueber = g.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"); assert ueber <= 0, (name, s, ueber)
        fehler = [f for f in fehler if "favicon" not in f]; assert not fehler, fehler
        print("ok", name); c.close(); v.pc.shutdown()
    # Kopplung wie mit einem echten Handy über die Netzadresse
    d = Dienst(Path(tempfile.mkdtemp()), W / "tests/daten/Alexandria_Test_v1.json"); v = Verbund(d, 18777); threading.Thread(target=v.pc.serve_forever, daemon=True).start(); v.fern_schalten(True)
    if d.adressen():
        c = b.new_context(viewport={"width": 412, "height": 892}, is_mobile=True); g = c.new_page(); g.goto(d.handy()["adressen"][0]); g.get_by_text("Das Tor ist noch zu").wait_for()
        g.goto("about:blank"); g.goto(d.koppel_code()["link"]); g.wait_for_selector(".entertain"); g.reload(); g.wait_for_selector(".entertain"); print("ok kopplung")
    # Handy-App und PC über die Oberfläche koppeln, auf beiden etwas ändern, abgleichen, trennen
    h = Dienst(Path(tempfile.mkdtemp()), None); vh = Verbund(h, 0, "geheim"); hp = vh.pc.server_address[1]; threading.Thread(target=vh.pc.serve_forever, daemon=True).start()
    ch = b.new_context(viewport={"width": 412, "height": 892}, is_mobile=True, has_touch=True); ch.add_cookies([{"name": "app", "value": "geheim", "url": f"http://127.0.0.1:{hp}"}]); gh = ch.new_page(); gp = b.new_context(viewport={"width": 1280, "height": 800}).new_page(); arg = []
    for x in (gh, gp): x.on("pageerror", lambda e: arg.append(str(e)))
    gp.goto("http://127.0.0.1:18777/#/optionen"); gp.get_by_role("button", name="Handy-App koppeln").click(); code = gp.locator(".code").inner_text(); gp.screenshot(path="/tmp/s_abgleich_pc.png")
    gh.goto(f"http://127.0.0.1:{hp}/#/optionen"); gh.get_by_label("Code vom PC").fill("AAAA-AAAA-AAAA-AAAA"); gh.get_by_text("PC wird nicht gefunden?").click(); gh.get_by_label("Adresse des PCs").fill("127.0.0.1:18779"); gh.get_by_role("button", name="Koppeln", exact=True).click(); gh.get_by_text("nicht angenommen").wait_for()
    gh.locator(".koppeln").scroll_into_view_if_needed(); gh.screenshot(path="/tmp/s_abgleich_handy1.png"); gh.get_by_label("Code vom PC").fill(code.lower()); gh.get_by_role("button", name="Koppeln", exact=True).click(); gh.get_by_text("Verbunden mit").wait_for(); gp.get_by_text("Dein Handy ist gekoppelt.").wait_for()
    w = lambda x, t: next(y for y in x.werke() if y["titel"] == t); h.werk_aendern(w(h, "Andor")["id"], {"bewertung": 9}); d.werk_aendern(w(d, "Nimona")["id"], {"bewertung": 8}); gh.wait_for_timeout(5200); gh.get_by_role("button", name="Jetzt abgleichen").click(); gh.get_by_text("Neues vom PC ist da").wait_for()      # erst die alte Meldung ausblenden lassen
    assert (w(d, "Andor")["bewertung"], w(h, "Nimona")["bewertung"]) == (9, 8); gh.locator(".abgleich").scroll_into_view_if_needed(); gh.screenshot(path="/tmp/s_abgleich_handy2.png"); assert not any(x in y.locator(".optionen").inner_text() for x in ("undefined", "null") for y in (gh, gp)); assert gh.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth") <= 0
    gp.reload(); gp.get_by_role("button", name="Entfernen").click(); gp.get_by_role("button", name="Trennen", exact=True).click(); gp.wait_for_function("()=>!document.querySelector('.abgleich .sicherungen')"); gh.get_by_role("button", name="Jetzt abgleichen").click(); gh.wait_for_selector(".abgleich .huerde"); assert not arg, arg; print("ok abgleich")
    b.close()
