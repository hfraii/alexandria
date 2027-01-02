import { api, auffrischen, h, melden, zustand } from './kern.js';
import { halle, halleVerlassen } from './halle.js';
import { bibliothek } from './bibliothek.js';
import { werk } from './werk.js';
import { entdecken } from './entdecken.js';
import { geschmack } from './geschmack.js';
import { optionen } from './optionen.js';
import { klaeren } from './klaeren.js';
import { gefuehl } from './gefuehl.js';
import { agora } from './agora.js';
import { theater } from './theater.js';
import { anstehend } from './anstehend.js';

const ort = document.getElementById('inhalt');
// Zeichen: einfache Linien im selben Raster
const WEGE = [['', 'Halle', 'M4 21V3h16v18M12 7v14M12 9a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9'], ['bibliothek', 'Bibliothek', 'M4 3v18M9 3v18M4 6h5M4 18h5M13 4l4-1 4 17-4 1z'], ['entdecken', 'Entdecken', 'M12 2v5M12 17v5M2 12h5M17 12h5M12 9l3 3-3 3-3-3z'], ['geschmack', 'Geschmack', 'M12 3l9 9-9 9-9-9zM12 8l4 4-4 4-4-4z'], ['optionen', 'Optionen', 'M4 7h16M4 17h16M8 4v6M16 14v6']];
const SEITEN = { bibliothek, entdecken, geschmack, optionen, klaeren, gefuehl, agora, theater, anstehend };
const svg = d => { const n = 'http://www.w3.org/2000/svg', s = document.createElementNS(n, 'svg'), p = document.createElementNS(n, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', d); s.append(p); return s; };

let lauf = 0;
async function zeigen() {
  const [, seite = '', id] = location.hash.split('/'), meiner = ++lauf;
  document.querySelectorAll('dialog').forEach(d => d.close()); halleVerlassen();
  document.getElementById('wege').replaceChildren(...WEGE.map(([k, t, d]) => h('a', { href: '#/' + k, 'aria-current': (k === seite || (k === 'bibliothek' && ['werk', 'klaeren'].includes(seite)) || (k === 'entdecken' && ['gefuehl', 'agora', 'theater', 'anstehend'].includes(seite))) && 'page' }, svg(d), h('span', {}, t))));
  document.body.dataset.seite = seite || 'halle';
  if (seite !== '') scrollTo(0, 0);
  const halter = h('div', { class: 'halter' });
  try {
    if (seite === '') halle(halter);
    else if (seite === 'werk') await werk(halter, Number(id));
    else if (SEITEN[seite]) await SEITEN[seite](halter, Number(id) || null);
    else halter.append(h('section', { class: 'seite' }, h('h1', {}, 'Diesen Gang gibt es nicht'), h('a', { href: '#/' }, 'Zurück zur Halle')));
  } catch (f) { halter.append(h('section', { class: 'seite' }, h('h1', {}, f.code === 404 ? 'Nicht gefunden' : 'Das hat nicht geklappt'), h('p', {}, f.message), h('a', { href: '#/' }, 'Zurück zur Halle'))); }
  if (meiner !== lauf) return;
  ort.replaceChildren(halter); scrollTo(0, 0);
  document.title = seite ? `${halter.querySelector('h1')?.textContent || 'Alexandria'} | Alexandria` : 'Alexandria';
}

async function koppeln(code) {
  history.replaceState(null, '', '/#/');
  const geraet = /Android/.test(navigator.userAgent) ? 'Android-Handy' : /iPhone|iPad/.test(navigator.userAgent) ? 'iPhone oder iPad' : 'Browser';
  await api('koppeln', 'POST', { code, name: geraet });
  melden('Dieses Gerät ist gekoppelt.');
}

async function los() {
  const k = location.hash.match(/^#\/koppeln\/([\w-]+)$/);
  try {
    if (k) await koppeln(k[1]);
    await auffrischen(); await zeigen(); addEventListener('hashchange', zeigen);
    // App kommt wieder nach vorn: still abgleichen. Ohne PC passiert einfach nichts
    if (zustand.start.app) document.addEventListener('visibilitychange', () => { if (!document.hidden) api('abgleich', 'POST', {}).then(s => s.neu && auffrischen()).catch(() => {}); });
  } catch (f) {
    document.body.dataset.seite = 'sperre';
    ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, f.code === 401 ? 'Das Tor ist noch zu' : 'Alexandria antwortet nicht'), h('p', {}, f.code === 401 ? 'Dieses Gerät ist noch nicht gekoppelt. Öffne am PC die Optionen, schalte Android ein und scanne den Code.' : f.message), h('button', { class: 'haupt', onclick: () => location.reload() }, 'Noch einmal versuchen')));
  }
}
los();
