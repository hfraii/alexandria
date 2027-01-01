// „Ich vermisse dieses Gefühl“: ein Werk, ausgewählte Eigenschaften, Treffer quer durch alle Medien.
import { api, auffrischen, extern, h, melden, meta, versuch, wahl, zustand } from './kern.js';
import { stele } from './stele.js';

const STAERKE = { 1: 'schwingt mit', 2: 'deutlich', 3: 'prägend' };
const merker = {};      // je Werk, damit der Weg zurück die Auswahl behält

export async function gefuehl(ort, id) {
  if (!id) return waehlen(ort);
  const a = await api('gefuehl/' + id), alle = Object.fromEntries([...a.eigenschaften, ...a.weitere].map(e => [e.schluessel, e]));
  const s = merker[id] ??= { will: [...a.vorschlag], ohne: [], arten: [], auch: false };
  const wahlort = h('div', { class: 'gefuehlwahl' }), treffer = h('div', { class: 'treffwerke', 'aria-live': 'polite' });
  let lauf = 0;
  const suchen = versuch(async () => {
    const meiner = ++lauf;
    if (!s.will.length) return treffer.replaceChildren(h('p', { class: 'meta' }, 'Wähle oben mindestens eine Eigenschaft.'));
    const r = await api('gefuehl', 'POST', { werk_id: id, merkmale: s.will, ohne: s.ohne, arten: s.arten, auch_bekanntes: s.auch });
    if (meiner === lauf) ergebnis(treffer, r, s, () => { malen(); suchen(); });
  });
  const marke = (e, liste, andere) => h('button', { type: 'button', class: 'marke', 'aria-pressed': String(s[liste].includes(e.schluessel)), title: e.text || '', onclick: () => {
    const k = e.schluessel; if (s[liste].includes(k)) s[liste] = s[liste].filter(x => x !== k);
    else if (liste === 'will' && s.will.length >= 8) return melden('Mehr als acht beschreiben kein Gefühl mehr. Nimm zuerst eine heraus.');
    else { s[liste] = [...s[liste], k]; s[andere] = s[andere].filter(x => x !== k); }
    malen(k + liste); suchen();
  }, 'data-k': e.schluessel + liste }, e.name, e.staerke && h('span', { class: 'staerke s' + e.staerke, role: 'img', 'aria-label': STAERKE[e.staerke] }));
  const gruppen = (l, liste, andere) => a.gruppen.map(g => [g, l.filter(e => e.gruppe === g)]).filter(([, x]) => x.length).map(([g, x]) => h('div', { class: 'gruppe' }, h('h3', {}, g), h('div', { class: 'marken' }, x.map(e => marke(e, liste, andere)))));
  function malen(fokus) {
    const offen = [...wahlort.querySelectorAll('details[open]')].map(d => d.dataset.k);
    wahlort.replaceChildren(
      ...gruppen(a.eigenschaften, 'will', 'ohne'),
      s.will.length > 0 && h('dl', { class: 'deutung' }, s.will.map(k => [h('dt', {}, alle[k].name), h('dd', {}, alle[k].text || '')])),
      h('details', { 'data-k': 'mehr', open: offen.includes('mehr') }, h('summary', {}, 'Ein anderes Gefühl dazunehmen'), h('p', { class: 'meta' }, `Bei „${a.werk.titel}“ nicht vermerkt, aber vielleicht genau das, was du suchst.`), ...gruppen(a.weitere, 'will', 'ohne')),
      h('details', { 'data-k': 'ohne', open: offen.includes('ohne') }, h('summary', {}, s.ohne.length ? `Bitte ohne: ${s.ohne.map(k => alle[k].name).join(', ')}` : 'Etwas ausschließen'), ...gruppen([...a.eigenschaften, ...a.weitere], 'ohne', 'will')));
    wahlort.querySelectorAll(':scope > :empty').forEach(x => x.remove());
    if (fokus) [...wahlort.querySelectorAll('.marke')].find(m => m.dataset.k === fokus)?.focus({ preventScroll: true });
  }
  malen();
  const eigen = a.eigenschaften.some(e => e.herkunft === 'du'), grob = a.eigenschaften.length > 0 && a.eigenschaften.every(e => e.herkunft === 'belegt');
  ort.replaceChildren(h('article', { class: 'seite gefuehl' }, h('div', { class: 'anker' }, h('a', { href: '#/werk/' + id, 'aria-label': a.werk.titel }, stele(a.werk, { klein: true })), h('div', {}, h('p', { class: 'rolle' }, 'Ich vermisse dieses Gefühl'), h('h1', {}, a.werk.titel), h('p', { class: 'einleitung' }, 'Was davon fehlt dir?'), h('a', { href: '#/gefuehl' }, 'Ein anderes Werk wählen'))),
    !a.eigenschaften.length && h('p', { class: 'huerde' }, 'Zu diesem Werk ist noch nichts vermerkt. Nimm unten dazu, was du damit verbindest.'), wahlort,
    h('p', { class: 'meta' }, grob ? 'Hier sind nur Genre und Themen aus Wikidata bekannt.' : `Diese Eigenschaften sind Einschätzungen aus dem Startkatalog${eigen ? ' und deine eigenen' : ''}, keine Messwerte. `, h('a', { href: `#/werk/${id}` }, 'Auf der Werkseite berichtigen')),
    h('h2', {}, 'Wo es das noch gibt'), h('div', { class: 'paare' }, wahl('Medien', Object.entries(zustand.start.arten).filter(([k]) => k !== 'musik'), s.arten, v => { s.arten = v; suchen(); }, true), h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: s.auch, onchange: ev => { s.auch = ev.target.checked; suchen(); } }), 'Auch was ich schon kenne')), treffer));
  await suchen();
}

function ergebnis(ort, r, s, neu) {
  const mehr = r.will.length > 2 && r.treffer.length < 3;
  ort.replaceChildren(
    r.treffer.length ? h('ul', { class: 'funde' }, r.treffer.map(karte)) : h('p', {}, `Kein Werk mit eigener Einschätzung hat genug davon gemeinsam.`),
    mehr && h('p', {}, 'Lass eine Eigenschaft weg, dann wird die Auswahl größer: ', r.will.map((w, i) => [i ? ' ' : '', h('button', { class: 'text', onclick: () => { s.will = s.will.filter(k => k !== w.schluessel); neu(); } }, `ohne ${w.name}`)])),
    r.bekannt > 0 && !s.auch && h('p', { class: 'meta' }, r.bekannt === 1 ? 'Ein weiterer Treffer fehlt hier, weil du ihn schon kennst oder genannt hast.' : `${r.bekannt} weitere Treffer fehlen hier, weil du sie schon kennst oder genannt hast.`),
    r.grob.length > 0 && h('section', { class: 'grob' }, h('h3', {}, 'Dem Genre nach auch möglich'), h('p', { class: 'meta' }, 'Von diesen Werken sind nur Genre und Themen bekannt. Ob das Gefühl stimmt, musst du selbst herausfinden.'), h('ul', { class: 'funde' }, r.grob.map(karte))));
  ort.querySelectorAll(':scope > :empty').forEach(x => x.remove());
}

export const ausFundus = async qid => { const { id } = await api('fundus/' + qid, 'POST', {}); await auffrischen(); return id; };
function karte(t) {
  const li = h('li', {}), knopf = h('button', { class: 'stein', onclick: versuch(async () => {
    if (t.qid) { t.id = await ausFundus(t.qid); t.qid = null; } else await api('werke/' + t.id, 'PATCH', { merken: true });
    t.merken = true; malen(); melden(`„${t.titel}“ steht auf der Watchlist.`);
  }) }, 'Auf die Watchlist');
  const name = () => t.id ? h('a', { href: '#/werk/' + t.id }, t.titel) : extern('https://www.wikidata.org/wiki/' + t.qid, t.titel);
  const malen = () => li.replaceChildren(stele(t, { klein: true }), h('div', {}, h('h3', {}, name()), h('p', { class: 'meta' }, meta(t)), t.satz ? h('p', {}, t.satz) : '',
    h('p', { class: 'teilt' }, t.teilt.map((x, i) => [i ? ', ' : 'Teilt: ', x.staerke === 3 ? h('strong', {}, x.name) : x.name]), '.', t.offen.length ? h('span', { class: 'meta' }, ` Nicht vermerkt: ${t.offen.join(', ')}.`) : '', t.anders.length ? h('span', { class: 'meta' }, ` Insgesamt ${t.anders.join(' und ')}.`) : ''),
    t.merken ? h('p', { class: 'meta' }, 'Steht auf deiner Watchlist.') : knopf));
  malen(); return li;
}

async function waehlen(ort) {
  const werke = await api('werke'), liste = h('ul', { class: 'netz' }), feld = h('input', { type: 'search', placeholder: 'Titel', 'aria-label': 'Werk suchen', oninput: () => malen() });
  const wert = w => (w.favorit ? 100 : 0) + (w.bewertung >= 7 ? w.bewertung * 5 : 0) + (w.neigung === 'positiv' ? 20 : 0) + (w.zustand === 'fertig' ? 5 : 0);
  const malen = () => { const t = feld.value.trim().toLocaleLowerCase('de'); const l = werke.filter(w => t ? `${w.titel} ${w.original || ''}`.toLocaleLowerCase('de').includes(t) : wert(w) > 0).sort((a, b) => wert(b) - wert(a) || a.titel.localeCompare(b.titel, 'de')).slice(0, 24);
    liste.replaceChildren(...(l.length ? l.map(w => h('li', {}, h('a', { href: '#/gefuehl/' + w.id }, stele(w, { klein: true }), h('span', { class: 'titel' }, w.titel), h('span', { class: 'meta' }, meta(w))))) : [h('li', { class: 'nichts' }, t ? 'Nicht in deiner Bibliothek. Über Entdecken kannst du es aufnehmen.' : 'Such ein Werk, das du geliebt hast.')])); };
  malen();
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Ich vermisse dieses Gefühl'), h('p', { class: 'einleitung' }, 'Welches Werk hat es dir gegeben?'), h('div', { class: 'filter' }, feld), liste));
}
