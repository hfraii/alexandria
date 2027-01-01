// Agora: worüber gesprochen wird. Vier getrennte Werte, die Passung steht für sich.
import { api, datum, extern, h, melden, meta, versuch } from './kern.js';
import { stele } from './stele.js';
import { aufgabe, freigeben, verfolgen } from './aufgabe.js';
import { ausFundus } from './gefuehl.js';

let sicht = 'alles';
export async function agora(ort) {
  const a = await api('agora'), lauf = h('div', { role: 'status' }), liste = h('ol', { class: 'gespraech' });
  const neu = () => agora(ort);
  const leer = () => h('span', { class: 'leerwert' }, 'keine Daten');
  const wert = (name, inhalt) => h('div', {}, h('dt', {}, name), h('dd', {}, inhalt));
  const zeile = x => {
    const li = h('li', {}), t = x.id ? h('a', { href: '#/werk/' + x.id }, x.titel) : x.url || x.qid ? extern(x.url || 'https://www.wikidata.org/wiki/' + x.qid, x.titel) : x.titel;
    li.append(stele(x, { klein: true }), h('div', { class: 'gtext' }, h('h3', {}, t), h('p', { class: 'meta' }, meta(x), x.hype === 'hype' ? '. Hype: zwei Quellen, und es wächst' : ''), x.satz ? h('p', {}, x.satz) : '',
      sicht === 'mitreden' && h('p', { class: 'einstieg' }, x.einstieg ? `Zum Mitreden reicht: ${x.einstieg[0].toLowerCase() + x.einstieg.slice(1)}` : ''),
      h('dl', { class: 'werte' },
        wert('Popularität', x.popularitaet.map(p => h('div', {}, p.text, h('small', {}, p.quelle + (p.bis ? `, bis ${datum(p.bis)}` : ''))))),
        wert('Wachstum', x.wachstum ? [x.wachstum.text, h('small', {}, `${Math.abs(x.wachstum.faktor - 1) < .15 ? 'Etwa' : x.wachstum.faktor.toLocaleString('de-DE', { maximumFractionDigits: 1 }) + '-mal'} so viel wie in den 90 Tagen davor, ${x.wachstum.quelle}.${x.wachstum.offen ? ' Warum, sagen die Zahlen nicht.' : ''}`)] : leer()),
        wert('Resonanz', x.resonanz ? [x.resonanz.text, h('small', {}, `${x.resonanz.wert} von 100 aus ${x.resonanz.stimmen.toLocaleString('de-DE')} Stimmen, ${x.resonanz.quelle}`)] : leer()),
        wert('Streit', x.streit ? [x.streit.text, h('small', {}, `Streuung ${String(x.streit.wert).replace('.', ',')}, ${x.streit.quelle}`)] : leer())),
      h('p', { class: 'passung p-' + x.passung.text }, h('strong', {}, `Passung zu dir: ${x.passung.text}`), x.passung.gruende.length ? ` ${x.passung.dafuer ? 'wegen' : 'vor allem wegen'} ${x.passung.gruende.join(' und ')}` : ''),
      !x.merken && (x.id || x.qid) ? h('button', { class: 'text', onclick: versuch(async ev => { const b = ev.target; if (x.id) await api('werke/' + x.id, 'PATCH', { merken: true }); else x.id = await ausFundus(x.qid); b.replaceWith(h('span', { class: 'meta' }, 'Steht auf deiner Watchlist.')); melden(`„${x.titel}“ steht auf der Watchlist.`); }) }, 'Auf die Watchlist') : x.merken ? h('span', { class: 'meta' }, 'Steht auf deiner Watchlist.') : ''));
    return li;
  };
  const malen = () => { reiter.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.k === sicht))); liste.replaceChildren(...a.gespraech.map(zeile)); };
  const reiter = h('div', { class: 'regale', role: 'group', 'aria-label': 'Ansicht' }, [['alles', 'Gerade im Gespräch'], ['mitreden', 'Ich will mitreden können']].map(([k, t]) => h('button', { 'data-k': k, onclick: () => { sicht = k; malen(); } }, t)));
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Agora'), h('p', { class: 'einleitung' }, 'Worüber gerade gesprochen wird. Viel Aufmerksamkeit heißt nicht, dass es gut ist oder zu dir passt. Darum steht alles einzeln da.'),
    a.frei.length ? h('div', { class: 'paare' }, h('button', { class: a.gespraech.length ? 'stein' : 'haupt', onclick: () => aufgabe('gespraech', lauf, neu) }, a.gespraech.length ? 'Neu nachsehen' : 'Auf die Agora gehen'), a.stand && h('span', { class: 'meta' }, `Stand ${datum(a.stand)}, ${a.stand.slice(11, 16)} Uhr`), !a.frei.includes('wikipedia') && h('a', { href: '#/optionen' }, 'Wikipedia fehlt noch als Quelle'))
      : freigeben(['wikipedia', 'anilist'], 'Dafür holt Alexandria allgemeine Bestenlisten von Wikipedia und AniList. Übertragen wird nichts über dich. Nachgefragt wird nur zu Titeln, die ohnehin in der Liste stehen.', 'gespraech', lauf, neu), lauf,
    a.gespraech.length > 0 && [reiter, liste],
    a.stand && !a.gespraech.length && h('p', {}, 'In den Listen stand nichts, was Alexandria kennt. Mit dem großen Katalog unter Entdecken werden es deutlich mehr.'),
    h('details', {}, h('summary', {}, 'Wie diese Werte zustande kommen'), h('p', {}, 'Popularität sind Seitenabrufe und Trendplätze. Wachstum vergleicht die letzten sieben Tage mit den neunzig davor. Resonanz ist die Durchschnittsnote derer, die abgestimmt haben, bei wenigen Stimmen zur Mitte gezogen. Streit misst, wie weit die Noten auseinanderliegen, und dafür gibt es nur bei Anime und Manga Zahlen. Wo nichts gemessen wurde, steht das da.'), h('p', {}, 'TikTok und Reddit fehlen, weil es keinen erlaubten Zugang gibt.'))));
  malen(); verfolgen(lauf, neu, true);
}
