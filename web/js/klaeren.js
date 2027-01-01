// Was Alexandria nur vermutet: mit einem Klick bestätigen oder richtigstellen.
import { api, auffrischen, datum, h, melden, meta, versuch } from './kern.js';

const FELD = { bewertung: 'Bewertung', notiz: 'Notiz', zustand: 'Stand', fortschritt: 'Fortschritt', titel: 'Titel', jahr: 'Jahr', art: 'Art', ton_de: 'Deutsche Tonspur', minuten: 'Laufzeit' };
const WERT = { aktiv: 'Mittendrin', fertig: 'Abgeschlossen', pausiert: 'Pausiert', abgebrochen: 'Abgebrochen', uninteressant: 'Kein Interesse', ja: 'Ja', nein: 'Nein' };
const zeigen = v => v === null ? 'leer' : WERT[v] || String(v);
const SCHRITT = 12;

export async function klaeren(ort) {
  const k = await api('klaeren'), seite = h('section', { class: 'seite' }, h('h1', {}, 'Kurz klären'));
  const weg = (li, text) => { li.replaceChildren(h('span', { class: 'meta' }, text)); auffrischen(); };
  const liste = (titel, satz, l, zeile) => {
    if (!l.length) return;
    const ul = h('ul', { class: 'treffer' }), mehr = h('button', { class: 'stein' }); let n = 0;
    const weiter = () => { ul.append(...l.slice(n, n + SCHRITT).map(zeile)); n += SCHRITT; mehr.textContent = `Weitere ${Math.min(SCHRITT, l.length - n)} zeigen`; mehr.hidden = n >= l.length; };
    mehr.addEventListener('click', weiter); weiter(); seite.append(h('h2', {}, `${titel} (${l.length})`), h('p', {}, satz), ul, mehr);
  };
  const reihe = (w, ...taten) => h('li', {}, h('div', {}, h('a', { href: '#/werk/' + w.id }, w.titel), h('span', { class: 'meta' }, meta(w))), h('div', { class: 'paare' }, taten));
  const antwort = (w, daten, text, dank) => h('button', { class: 'stein', 'aria-label': `${w.titel}: ${text}`, onclick: versuch(async ev => { const li = ev.target.closest('li'); await api('werke/' + w.id, 'PATCH', daten); weg(li, `${w.titel}: ${dank}`); }) }, text);

  if (k.uhr) seite.append(h('p', { class: 'huerde' }, `Die Uhr eines deiner Geräte ging beim Abgleich am ${datum(k.uhr.am)} deutlich vor. Die Daten stimmen trotzdem. Bitte stell dort Datum und Uhrzeit auf automatisch.`));
  liste('Zwei Antworten', 'Hier haben zwei Geräte unabhängig voneinander etwas Verschiedenes festgehalten. Es gilt vorläufig der hervorgehobene Wert.', k.widersprueche, s => h('li', {}, h('div', {}, h('a', { href: '#/werk/' + s.id }, s.titel), h('span', { class: 'meta' }, FELD[s.feld] || s.feld)),
    h('div', { class: 'paare' }, [s.gilt, ...s.auch.map(a => a.wert)].map((v, i) => h('button', { class: i ? 'stein' : 'haupt', onclick: versuch(async ev => { const li = ev.target.closest('li'); await api('klaeren', 'POST', { was: 'widerspruch', objekt: s.objekt, uid: s.uid, feld: s.feld, wert: v }); weg(li, `${s.titel}: geklärt.`); }) }, zeigen(v).slice(0, 80))))));
  liste('Zweimal dasselbe?', 'Gleicher Name, gleiche Art. Zusammengeführt wird erst, wenn du es sagst.', k.dubletten, ([a, b]) => { const sag = (wert, text) => h('button', { class: 'stein', onclick: versuch(async ev => { const li = ev.target.closest('li'); await api('klaeren', 'POST', { was: 'dublette', a: a.id, b: b.id, wert }); weg(li, `${a.titel}: ${wert}.`); }) }, text); return h('li', {}, h('div', {}, h('a', { href: '#/werk/' + a.id }, a.titel), h('span', { class: 'meta' }, `${meta(a)} und `, h('a', { href: '#/werk/' + b.id }, meta(b)))), h('div', { class: 'paare' }, sag('gleich', 'Dasselbe'), sag('verschieden', 'Verschieden'))); });
  liste('Kennst du das schon?', 'Diese Titel kommen in deinem Profil als Beispiel vor. Daraus folgt nicht, dass du sie ganz gesehen, gelesen oder gespielt hast. Bis du antwortest, werden sie nicht als neuer Titel vorgeschlagen.', k.kenntnis,
    w => reihe(w, antwort(w, { kenntnis: 'ganz' }, 'Ganz', 'abgeschlossen.'), antwort(w, { kenntnis: 'teilweise' }, 'Teilweise', 'angefangen.'), antwort(w, { kenntnis: 'nein' }, 'Noch nicht', 'noch offen.')));
  liste('Gibt es das auf Deutsch?', 'Bei diesen Titeln ist eine deutsche Tonspur wahrscheinlich, aber nicht belegt. Nebenbei schlägt Alexandria bestätigte Titel zuerst vor.', k.ton,
    w => reihe(w, antwort(w, { ton_de: 'ja' }, 'Ja', 'Deutsch bestätigt.'), antwort(w, { ton_de: 'nein' }, 'Nein', 'keine deutsche Tonspur.')));
  if (!seite.querySelector('ul')) seite.append(h('p', {}, 'Alles geklärt. Hier erscheint nur etwas, wenn Alexandria sich nicht sicher ist.'), h('a', { class: 'haupt', href: '#/' }, 'Zur Halle'));
  ort.replaceChildren(seite);
}
