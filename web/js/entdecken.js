import { api, auffrischen, h, melden, meta, versuch, zustand } from './kern.js';
import { stele } from './stele.js';
import { trefferliste } from './werk.js';

export async function entdecken(ort) {
  const s = zustand.start, [offen, werke] = await Promise.all([api('zuordnung'), api('werke')]);
  const neu = werke.filter(w => w.herkunft === 'entdeckt' && !w.zustand && !w.merken), frei = s.einstellungen.quellen_erlaubt.length > 0;
  const ergebnis = h('div'), titel = h('input', { required: true, maxlength: 200, 'aria-label': 'Titel', placeholder: 'Titel' });
  const art = h('select', { 'aria-label': 'Art' }, Object.entries(s.arten).map(([k, t]) => h('option', { value: k }, t)));
  const ohne = async () => { const { id } = await api('werke', 'POST', { titel: titel.value, art: art.value }); await auffrischen(); location.hash = '#/werk/' + id; };
  const suchen = versuch(async ev => {
    ev.preventDefault();
    if (!frei) return ohne();
    ergebnis.replaceChildren(h('p', {}, 'Suche läuft …'));
    const r = await api('quellen/suche', 'POST', { titel: titel.value, art: art.value });
    ergebnis.replaceChildren(...r.fehler.map(f => h('p', { class: 'huerde' }, f)),
      r.treffer.length ? trefferliste(r.treffer, async t => { const { id } = await api('quellen/uebernehmen', 'POST', { quelle: t.quelle, kennung: t.kennung, art: t.art }); await auffrischen(); location.hash = '#/werk/' + id; }, 'Auf die Watchlist') : h('p', {}, r.frei ? 'Keine Quelle kennt diesen Titel.' : 'Für diese Art ist keine Quelle freigegeben.'),
      h('button', { class: 'text', onclick: versuch(ohne) }, 'Ohne Online-Angaben aufnehmen'));
  });
  const fortschritt = h('div', { role: 'status' });
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Entdecken'),
    offen.length > 0 && h('section', { class: 'klaeren' }, h('h2', {}, 'Was hast du gemeint?'), h('p', {}, 'Diese Namen auf deiner Watchlist waren im Profil als unklar markiert.'),
      h('ul', {}, offen.map(z => h('li', {}, h('h3', {}, z.name), [z.vorschlag, ...z.alternativen].map(w => h('div', { class: 'kandidat' }, h('div', {}, h('strong', {}, w.titel), h('span', { class: 'meta' }, meta(w)), h('p', {}, w.satz)),
        h('button', { class: 'stein', onclick: versuch(async () => { await api('zuordnung/' + z.id, 'POST', { werk_id: w.id }); await auffrischen(); melden(`„${z.name}“ ist geklärt.`); entdecken(ort); }) }, 'Das meine ich'))))))),
    h('h2', {}, 'Titel hinzufügen'), h('form', { class: 'filter', onsubmit: suchen }, titel, art, h('button', { class: 'haupt' }, frei ? 'Suchen' : 'Aufnehmen')), ergebnis,
    h('h2', {}, 'Neuheiten'),
    frei ? [h('p', {}, 'Alexandria holt allgemeine Neuheitenlisten und gleicht sie erst hier auf dem Rechner mit deinem Geschmack ab.'), h('div', { class: 'paare' },
      h('button', { class: 'haupt', onclick: () => aufgabe('entdecken', fortschritt, () => entdecken(ort)) }, 'Nach Neuem sehen'), h('button', { class: 'stein', onclick: () => aufgabe('ergaenzen', fortschritt, () => entdecken(ort)) }, 'Cover und Angaben ergänzen')), fortschritt]
      : h('p', {}, 'Bisher ist keine Online-Quelle freigegeben, deshalb bleibt alles auf diesem Rechner. ', h('a', { href: '#/optionen' }, 'Quellen ansehen und freigeben')),
    neu.length > 0 && h('ul', { class: 'netz' }, neu.map(w => h('li', {}, h('a', { href: '#/werk/' + w.id }, stele(w, { klein: true }), h('span', { class: 'titel' }, w.titel), h('span', { class: 'meta' }, meta(w))))))));
  if (s.aufgabe.laeuft || (await api('aufgabe')).laeuft) verfolgen(fortschritt, () => entdecken(ort));
}

export const aufgabe = versuch(async (was, ort, fertig) => { await api('aufgabe/' + was, 'POST', {}); await verfolgen(ort, fertig); });
async function verfolgen(ort, fertig) {
  for (;;) {
    const a = await api('aufgabe');
    if (!a.laeuft) {
      const e = a.ergebnis || {};
      await auffrischen();
      melden(a.fehler.length ? a.fehler[0] : a.was === 'entdecken' ? (e.neu === 1 ? 'Ein neuer Titel.' : `${e.neu || 0} neue Titel.`) : `${e.ergaenzt || 0} Angaben ergänzt, ${e.ohne_eindeutigen_treffer || 0} ohne eindeutigen Treffer.`, { fehler: a.fehler.length > 0 });
      if (ort.isConnected) fertig(); return;
    }
    if (!ort.isConnected) return;
    ort.replaceChildren(h('p', {}, a.gesamt ? `${a.fertig} von ${a.gesamt} nachgesehen. Das darf dauern, die Quellen bitten um Pausen. ` : 'Wird vorbereitet … ', h('button', { class: 'text', onclick: () => api('aufgabe', 'DELETE') }, 'Anhalten')), h('progress', { max: a.gesamt || 1, value: a.fertig }));
    await new Promise(r => setTimeout(r, 1200));
  }
}
