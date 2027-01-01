import { api, auffrischen, h, melden, meta, versuch, zustand } from './kern.js';
import { stele } from './stele.js';
import { trefferliste } from './werk.js';
import { aufgabe, freigeben, verfolgen } from './aufgabe.js';
import { ausFundus } from './gefuehl.js';

const GAENGE = [['gefuehl', 'Ich vermisse dieses Gefühl', 'Etwas finden, das sich anfühlt wie dein Lieblingswerk'], ['agora', 'Agora', 'Worüber gerade gesprochen wird'], ['theater', 'Theatre', 'Was in deinen Kinos läuft'], ['anstehend', 'Anstehend', 'Neue Folgen, Fortsetzungen, Erinnerungen']];

export async function entdecken(ort) {
  const s = zustand.start, [offen, werke, fundus] = await Promise.all([api('zuordnung'), api('werke'), api('fundus')]);
  const neu = werke.filter(w => w.herkunft === 'entdeckt' && !w.zustand && !w.merken), frei = s.einstellungen.quellen_erlaubt.length > 0;
  const ergebnis = h('div'), titel = h('input', { required: true, maxlength: 200, 'aria-label': 'Titel', placeholder: 'Titel' });
  const art = h('select', { 'aria-label': 'Art' }, Object.entries(s.arten).map(([k, t]) => h('option', { value: k }, t)));
  const ohne = async () => { const { id } = await api('werke', 'POST', { titel: titel.value, art: art.value }); await auffrischen(); location.hash = '#/werk/' + id; };
  const suchen = versuch(async ev => {
    ev.preventDefault();
    const da = await api('fundus/suche', 'POST', { text: titel.value, art: art.value });
    if (da.treffer.length) return ergebnis.replaceChildren(...imFundus(da, frei ? online : versuch(ohne), frei));
    return frei ? online() : ohne();
  });
  const online = versuch(async () => {
    ergebnis.replaceChildren(h('p', {}, 'Suche läuft …'));
    const r = await api('quellen/suche', 'POST', { titel: titel.value, art: art.value });
    ergebnis.replaceChildren(...r.fehler.map(f => h('p', { class: 'huerde' }, f)),
      r.treffer.length ? trefferliste(r.treffer, async t => { const { id } = await api('quellen/uebernehmen', 'POST', { quelle: t.quelle, kennung: t.kennung, art: t.art }); await auffrischen(); location.hash = '#/werk/' + id; }, 'Auf die Watchlist') : h('p', {}, r.frei ? 'Keine Quelle kennt diesen Titel.' : 'Für diese Art ist keine Quelle freigegeben.'),
      h('button', { class: 'text', onclick: versuch(ohne) }, 'Ohne Online-Angaben aufnehmen'));
  });
  const fortschritt = h('div', { role: 'status' }), lauf = h('div', { role: 'status' });
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Entdecken'), h('ul', { class: 'gaenge' }, GAENGE.map(([k, t, x]) => h('li', {}, h('a', { href: '#/' + k }, h('strong', {}, t), h('span', {}, x))))),
    offen.length > 0 && h('section', { class: 'klaeren' }, h('h2', {}, 'Was hast du gemeint?'), h('p', {}, 'Diese Namen auf deiner Watchlist waren im Profil als unklar markiert.'),
      h('ul', {}, offen.map(z => h('li', {}, h('h3', {}, z.name), [z.vorschlag, ...z.alternativen].map(w => h('div', { class: 'kandidat' }, h('div', {}, h('strong', {}, w.titel), h('span', { class: 'meta' }, meta(w)), h('p', {}, w.satz)),
        h('button', { class: 'stein', onclick: versuch(async () => { await api('zuordnung/' + z.id, 'POST', { werk_id: w.id }); await auffrischen(); melden(`„${z.name}“ ist geklärt.`); entdecken(ort); }) }, 'Das meine ich'))))))),
    h('h2', {}, 'Titel hinzufügen'), h('form', { class: 'filter', onsubmit: suchen }, titel, art, h('button', { class: 'haupt' }, frei || fundus.gesamt ? 'Suchen' : 'Aufnehmen')), ergebnis,
    h('h2', {}, 'Der große Katalog'), katalog(fundus, lauf, () => entdecken(ort)), lauf,
    h('h2', {}, 'Neuheiten'),
    frei ? [h('p', {}, 'Alexandria holt allgemeine Neuheitenlisten und gleicht sie erst hier auf dem Rechner mit deinem Geschmack ab.'), h('div', { class: 'paare' },
      h('button', { class: 'haupt', onclick: () => aufgabe('entdecken', fortschritt, () => entdecken(ort)) }, 'Nach Neuem sehen'), h('button', { class: 'stein', onclick: () => aufgabe('ergaenzen', fortschritt, () => entdecken(ort)) }, 'Cover und Angaben ergänzen')), fortschritt]
      : h('p', {}, 'Bisher ist keine Online-Quelle freigegeben, deshalb bleibt alles auf diesem Rechner. ', h('a', { href: '#/optionen' }, 'Quellen ansehen und freigeben')),
    neu.length > 0 && h('ul', { class: 'netz' }, neu.map(w => h('li', {}, h('a', { href: '#/werk/' + w.id }, stele(w, { klein: true }), h('span', { class: 'titel' }, w.titel), h('span', { class: 'meta' }, meta(w))))))));
  verfolgen(s.aufgabe.was?.startsWith('fundus') ? lauf : fortschritt, () => entdecken(ort), true);
}

function katalog(f, lauf, neu) {
  const arten = zustand.start.arten, zahl = n => n.toLocaleString('de-DE');
  const pech = f.lauf?.fehler.length > 0 && f.fertig < f.abschnitte && h('p', { class: 'huerde' }, `Der letzte Versuch blieb stecken: ${f.lauf.fehler[0]} Was schon da ist, bleibt.`);
  const erklaert = h('p', {}, 'Über 10.000 Filme, Serien, Anime, Manga, Bücher und Spiele aus Wikidata, gemeinfrei und ohne Konto. Danach kannst du ohne Internet darin suchen, und „Ich vermisse dieses Gefühl“ findet mehr. Von diesen Werken sind nur Jahr, Genre und Themen bekannt, keine Einschätzung und kein Cover.');
  if (!f.gesamt) return [erklaert, pech, f.frei ? h('button', { class: 'haupt', onclick: () => aufgabe('fundus_holen', lauf, neu) }, 'Katalog laden') : freigeben(['wikidata'], 'Der Abruf ist für alle gleich und verrät nichts über dich. Er dauert vermutlich eine halbe bis eine Stunde, läuft im Hintergrund und lässt sich jederzeit anhalten und später fortsetzen.', 'fundus_holen', lauf, neu)];
  return [h('p', {}, `${zahl(f.gesamt)} Werke: `, Object.entries(f.zahl).map(([k, n]) => `${zahl(n)} ${arten[k]}`).join(', '), f.stand && `. Stand ${new Date(f.stand).toLocaleDateString('de-DE')}`, '.'),
    pech, h('div', { class: 'paare' }, f.fertig < f.abschnitte ? h('button', { class: 'haupt', onclick: () => aufgabe('fundus_holen', lauf, neu) }, 'Weiter laden') : h('button', { class: 'stein', onclick: () => aufgabe('fundus_auffrischen', lauf, neu) }, 'Neueste Jahrgänge auffrischen'), f.fertig < f.abschnitte && h('span', { class: 'meta' }, `${f.fertig} von ${f.abschnitte} Abschnitten geladen`))];
}

function imFundus(r, weiter, frei) {
  return [h('p', { class: 'meta' }, r.gesamt > r.treffer.length ? `${r.gesamt} Treffer im großen Katalog, die ersten ${r.treffer.length}:` : 'Im großen Katalog:'),
    h('ul', { class: 'treffer' }, r.treffer.map(t => h('li', {}, h('div', {}, h('strong', {}, t.titel), h('span', { class: 'meta' }, [zustand.start.arten[t.art], t.jahr, t.genres.slice(0, 3).join(', ')].filter(Boolean).join(', '))), t.id ? h('a', { class: 'text', href: '#/werk/' + t.id }, 'Schon da, ansehen') : h('button', { class: 'stein', onclick: versuch(async () => { location.hash = '#/werk/' + await ausFundus(t.qid); }) }, 'Auf die Watchlist')))),
    h('button', { class: 'text', onclick: weiter }, frei ? 'Nicht dabei? Online suchen' : 'Nicht dabei? Ohne Angaben aufnehmen')];
}
