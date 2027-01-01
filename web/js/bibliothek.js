import { api, dauer, h, meta, zustand } from './kern.js';
import { stele } from './stele.js';

const REGALE = [['watchlist', 'Watchlist', w => w.merken], ['mittendrin', 'Mittendrin', w => w.zustand === 'aktiv' || w.zustand === 'pausiert'], ['favoriten', 'Favoriten', w => w.favorit],
  ['gesehen', 'Abgeschlossen', w => w.zustand === 'fertig'], ['abseits', 'Abgebrochen und aussortiert', w => ['abgebrochen', 'uninteressant'].includes(w.zustand)], ['alles', 'Alles', () => true]];
const ORDNUNG = { titel: ['Titel', (a, b) => a.titel.localeCompare(b.titel, 'de')], neu: ['Zuletzt geändert', (a, b) => (b.geaendert || '').localeCompare(a.geaendert || '')], note: ['Bewertung', (a, b) => (b.bewertung || 0) - (a.bewertung || 0)], kurz: ['Kürzeste zuerst', (a, b) => (a.minuten || 9999) - (b.minuten || 9999)], jahr: ['Jahr', (a, b) => (b.jahr || 0) - (a.jahr || 0)] };
const sicht = { regal: 'watchlist', art: '', text: '', ordnung: 'titel' };

export async function bibliothek(ort) {
  const werke = await api('werke'), offen = Object.values(zustand.start.klaeren).reduce((a, b) => a + b, 0);
  const netz = h('ul', { class: 'netz' }), zahl = h('p', { class: 'meta', role: 'status' });
  const malen = () => {
    const regal = REGALE.find(r => r[0] === sicht.regal), t = sicht.text.toLocaleLowerCase('de');
    const l = werke.filter(w => regal[2](w) && (!sicht.art || w.art === sicht.art) && (!t || `${w.titel} ${w.original || ''}`.toLocaleLowerCase('de').includes(t))).sort(ORDNUNG[sicht.ordnung][1]);
    zahl.textContent = l.length === 1 ? 'Ein Titel' : `${l.length} Titel`;
    netz.replaceChildren(...l.map(w => h('li', {}, h('a', { href: '#/werk/' + w.id }, stele(w, { klein: true }), h('span', { class: 'titel' }, w.titel),
      h('span', { class: 'meta' }, [zustand.start.arten[w.art], w.art === 'film' ? dauer(w.minuten) : w.minuten && `${w.minuten} Min.`].filter(Boolean).join(', ')),
      (w.bewertung || w.folge || w.favorit) && h('span', { class: 'stand' }, [w.favorit && 'Favorit', w.bewertung && `${w.bewertung} von 10`, w.folge && `bei Folge ${w.folge}`].filter(Boolean).join(', '))))));
    if (!l.length) netz.replaceChildren(h('li', { class: 'nichts' }, sicht.text || sicht.art ? 'Kein Titel passt zu dieser Suche.' : { watchlist: 'Deine Watchlist ist leer. Unter Entdecken kannst du Titel hinzufügen.', mittendrin: 'Gerade läuft nichts. Was du anfängst, landet hier.', favoriten: 'Noch keine Favoriten. Auf der Seite eines Titels kannst du einen festlegen.' }[sicht.regal] || 'Hier ist noch nichts.'));
  };
  const regale = h('div', { class: 'regale', role: 'group', 'aria-label': 'Regal' });
  const rmalen = () => regale.replaceChildren(...REGALE.map(([k, n, f]) => h('button', { 'aria-pressed': String(sicht.regal === k), onclick: () => { sicht.regal = k; rmalen(); malen(); } }, n, h('span', { class: 'zahl' }, String(werke.filter(f).length)))));
  rmalen(); malen();
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Bibliothek'), offen > 0 && h('a', { class: 'hinweis', href: '#/klaeren' }, `${offen} Angaben sind nur vermutet. Wenn du magst, klär ein paar davon.`), regale,
    h('div', { class: 'filter' },
      h('input', { type: 'search', placeholder: 'Titel suchen', 'aria-label': 'Titel suchen', value: sicht.text, oninput: e => { sicht.text = e.target.value; malen(); } }),
      h('select', { 'aria-label': 'Art', onchange: e => { sicht.art = e.target.value; malen(); } }, h('option', { value: '' }, 'Alle Arten'), Object.entries(zustand.start.arten).map(([k, t]) => h('option', { value: k, selected: sicht.art === k }, t))),
      h('select', { 'aria-label': 'Sortierung', onchange: e => { sicht.ordnung = e.target.value; malen(); } }, Object.entries(ORDNUNG).map(([k, [t]]) => h('option', { value: k, selected: sicht.ordnung === k }, t))), zahl), netz));
}
