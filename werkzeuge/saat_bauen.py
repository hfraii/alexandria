"""Baut saat/katalog.json aus katalog_quelle.py und werk_ids.json und prüft jede Zeile."""
import json, sys, uuid
from pathlib import Path
W = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(W))
from saat import katalog_quelle as q, merkmale as m

def zahl(s): return int(s) if s.isdigit() else None
def leer(s, *nichts): return None if s in ("", "?", "-", *nichts) else s
ids_pfad = W / "saat" / "werk_ids.json"
ids, bekannt, werke, benutzt = json.loads(ids_pfad.read_text(encoding="utf-8")), {x[0] for x in m.MERKMALE}, [], set()
for n, z in enumerate(q.WERKE.strip().splitlines(), 1):
    f = [x.strip() for x in z.split("|")]
    assert len(f) == 17, (n, len(f), z[:60])
    t, o, art, jahr, mi, fo, sta, st, en, ton, an, sw, bi, wi, me, satz, hu = f
    wi, me = wi.split(","), me.split(",")
    assert art in m.ARTEN and not set(me) - bekannt and not set(wi) - set(m.WIRKUNGEN), (t, set(me) - bekannt)
    assert st in ("fertig", "laufend", "abgesetzt", "unbekannt", "-") and en in ("rund", "offen", "unbekannt", "-"), t
    assert ton in ("ja", "nein", "unbekannt", "teilweise", "-"), t
    sprache = None if art in ("buch", "manga", "spiel", "musik") else "ja" if art == "anime" or t in q.JAPANISCH else "ko" if t in q.KOREANISCH else "en"
    k = f"{art}|{t}"; ids.setdefault(k, "k" + uuid.uuid4().hex); benutzt.add(k)
    werke.append(dict(uid=ids[k], titel=t, original=o or None, art=art, jahr=zahl(jahr), minuten=zahl(mi), folgen=zahl(fo), staffeln=zahl(sta),
        status=leer(st), ende=leer(en), ton_de=leer(ton), anspruch=zahl(an), schwere=zahl(sw), bild=zahl(bi), wirkungen=wi, merkmale=me,
        satz=satz, huerde=hu or None, sprache=sprache, belege=q.BELEGE.get(t, {}), anbieter=q.ANBIETER.get(t)))
verwaist = set(ids) - benutzt
assert not verwaist, f"Werk-IDs ohne Katalogzeile (Titel korrigiert? Dann den Schlüssel in werk_ids.json umbenennen): {verwaist}"
namen = [w["titel"] for w in werke]
assert len(set(ids.values())) == len(ids) and len(namen) == len(set(namen))
for d in (q.BELEGE, q.ANBIETER): assert not set(d) - set(namen), set(d) - set(namen)
ids_pfad.write_text(json.dumps(dict(sorted(ids.items())), ensure_ascii=False, indent=1), encoding="utf-8")
(W / "saat" / "katalog.json").write_text(json.dumps(dict(version=2, stand="2027-01-01", werke=werke), ensure_ascii=False, indent=1), encoding="utf-8")
print(len(werke), "Werke")
