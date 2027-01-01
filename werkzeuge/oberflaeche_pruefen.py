"""Spielt die Bedienung in PC- und Handygröße durch. Braucht playwright und Chrome, nur für die Entwicklung.
Aufruf: python werkzeuge/oberflaeche_pruefen.py   (startet einen eigenen Server mit Wegwerfdaten)"""
import sys, tempfile, threading
from pathlib import Path
W = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(W))
from playwright.sync_api import sync_playwright
from alexandria.dienst import Dienst
from alexandria.server import Verbund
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
        for s in ("", f"werk/{i}", "bibliothek", "entdecken", "geschmack", "optionen", "klaeren"):
            g.goto(u + "#/" + s); g.wait_for_timeout(350); ueber = g.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"); assert ueber <= 0, (name, s, ueber)
        fehler = [f for f in fehler if "favicon" not in f]; assert not fehler, fehler
        print("ok", name); c.close(); v.pc.shutdown()
    # Kopplung wie mit einem echten Handy über die Netzadresse
    d = Dienst(Path(tempfile.mkdtemp()), W / "tests/daten/Alexandria_Test_v1.json"); v = Verbund(d, 18777); threading.Thread(target=v.pc.serve_forever, daemon=True).start(); v.fern_schalten(True)
    if d.adressen():
        c = b.new_context(viewport={"width": 412, "height": 892}, is_mobile=True); g = c.new_page(); g.goto(d.handy()["adressen"][0]); g.get_by_text("Das Tor ist noch zu").wait_for()
        g.goto("about:blank"); g.goto(d.koppel_code()["link"]); g.wait_for_selector(".entertain"); g.reload(); g.wait_for_selector(".entertain"); print("ok kopplung")
    b.close()
