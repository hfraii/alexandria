import { api, h, melden, versuch } from './kern.js';

const STUFEN = [[-1, 'stößt ab'], [-.6, 'stört'], [0, 'egal'], [.6, 'mag ich'], [1, 'zieht stark']];
const BEREICH = { geschmack: 'Geschmack', optik: 'Optik', humor: 'Humor', beziehungen: 'Beziehungen', spiele: 'Spiele', musik: 'Musik', einstieg: 'Einstieg', komfort: 'Komfort', dynamiken: 'Dynamiken, die funktionieren', hypothesen: 'Hypothesen', auswahl: 'Vorschläge zur Auswahl' };

export async function geschmack(ort) {
  let g = await api('geschmack');
  const malen = () => {
    const offen = [...ort.querySelectorAll('details[open]')].map(d => d.dataset.k);
    const zeile = m => {
      const jetzt = m.eigen ?? m.start;
      return h('li', {}, h('div', {}, h('strong', {}, m.name), h('span', { class: 'meta' }, m.beleg),
        h('span', { class: 'gelernt' }, m.belege ? `Gelernt aus ${m.belege} ${m.belege === 1 ? 'Rückmeldung' : 'Rückmeldungen'}: ${Math.abs(m.gelernt) < .05 ? 'kaum Änderung' : m.gelernt > 0 ? 'etwas wichtiger' : 'etwas weniger wichtig'}` : '')),
        h('div', { class: 'stufen', role: 'group', 'aria-label': m.name }, STUFEN.map(([v, t]) => h('button', { 'aria-pressed': String(Math.abs(jetzt - v) < .2), title: t, 'aria-label': t, onclick: versuch(async () => { g = await api('geschmack/' + m.schluessel, 'PATCH', { eigen: v }); malen(); }) }, h('span', {}, t))),
          m.eigen !== null && h('button', { class: 'text', onclick: versuch(async () => { g = await api('geschmack/' + m.schluessel, 'PATCH', { eigen: null }); malen(); melden('Wieder wie im Interview.'); }) }, 'Zurück')));
    };
    const aussagen = Object.groupBy ? Object.groupBy(g.aussagen, a => a.bereich) : g.aussagen.reduce((o, a) => ((o[a.bereich] ??= []).push(a), o), {});
    ort.replaceChildren(h('section', { class: 'seite geschmack' }, h('h1', {}, 'Geschmack'),
      h('p', { class: 'einleitung' }, 'Das weiß Alexandria über dich und so stark wirkt es. Die Stufen sind grobe Übersetzungen deiner Interviewsätze, keine Messwerte. Jede kannst du ändern.'),
      g.selten.length > 0 && h('p', {}, `Bisher wenig erkundet, obwohl du es magst: ${g.selten.join(', ')}. Solche Felder bekommen beim Seitenweg Vorrang.`),
      g.gruppen.map(gr => h('details', { 'data-k': gr, open: offen.includes(gr) }, h('summary', {}, gr === 'Hypothese' ? 'Hypothesen zum Testen' : gr), gr === 'Hypothese' && h('p', {}, 'Noch nicht bestätigt. Sie zählen fast nichts und werden nie als Tatsache ausgegeben.'), h('ul', { class: 'zeilen' }, g.merkmale.filter(m => m.gruppe === gr).map(zeile)))),
      h('h2', {}, 'Deine Beispiele'), h('ul', { class: 'beispiele' }, g.beispiele.map(b => h('li', { class: b.neigung }, h('a', { href: '#/werk/' + b.id }, b.titel), b.neigung !== 'positiv' && h('span', { class: 'meta' }, b.neigung_grund)))),
      h('h2', {}, 'Aus dem Interview'), Object.entries(aussagen).map(([k, l]) => h('details', { 'data-k': k, open: offen.includes(k) }, h('summary', {}, BEREICH[k] || k), h('ul', {}, l.map(a => h('li', {}, a.text)))))));
  };
  malen();
}
