// Jedes Werk ohne Cover bekommt eine eigene Stele. Form = Art des Werks, Relief = aus dem Titel errechnet.
const NS = 'http://www.w3.org/2000/svg';
// Umrisse in Prozent, einmal für CSS-Ausschnitt und SVG-Kontur zugleich
const FORM = {
  film: [[0, 0], [100, 0], [100, 100], [0, 100]],
  serie: [[0, 9], [13, 9], [13, 4.5], [26, 4.5], [26, 0], [74, 0], [74, 4.5], [87, 4.5], [87, 9], [100, 9], [100, 100], [0, 100]],
  anime: [[0, 21], [26, 0], [74, 0], [100, 21], [100, 100], [0, 100]],
  buch: [[0, 0], [91, 0], [91, 3], [100, 3], [100, 100], [0, 100]],
  manga: [[0, 0], [74, 0], [100, 17.3], [100, 100], [0, 100]],
  spiel: [[13, 0], [87, 0], [100, 8.7], [100, 100], [0, 100], [0, 8.7]],
  musik: [[0, 15], [50, 0], [100, 15], [100, 100], [0, 100]],
};
let lauf = 0;
function zufall(text) {
  let s = 2166136261;
  for (const c of text) s = Math.imul(s ^ c.codePointAt(0), 16777619);
  return () => { s = Math.imul(s ^ (s >>> 15), 2246822507); s = Math.imul(s ^ (s >>> 13), 3266489909); s ^= s >>> 16; return (s >>> 0) / 4294967296; };
}
const ganz = (z, a, b) => a + (z() * (b - a + 1) | 0);
const raute = (x, y, a, b = a) => `M${x - a} ${y}L${x} ${y - b}L${x + a} ${y}L${x} ${y + b}Z`;
const tor = (w, h, y = 318) => `M${150 - w * 1.08} ${y}L${150 - w} ${y - h}L${150 - w * .46} ${y - h - w * .8}H${150 + w * .46}L${150 + w} ${y - h}L${150 + w * 1.08} ${y}`;

// Jedes Relief liefert [Bronzelinien, Neonlinien]
const RELIEF = [
  // Gestaffelte Tore
  z => { const n = ganz(z, 5, 7), hell = ganz(z, 1, n - 2); let b = '', l = ''; for (let i = 0; i < n; i++) { const d = tor(128 - i * 104 / n, 138 - i * 8); i === hell ? l += d : b += d; } return [b, l]; },
  // Leiterbahnen
  z => { let b = '', l = ''; const n = ganz(z, 9, 12), hell = ganz(z, 2, n - 3); for (let i = 0; i < n; i++) { const x = 24 + i * 252 / (n - 1), y1 = 120 + z() * 130, k = (z() < .5 ? -1 : 1) * 252 / (n - 1) * ganz(z, 1, 2), x2 = Math.max(16, Math.min(284, x + k)), y2 = 46 + z() * 46; const d = `M${x} 330V${y1}L${x2} ${y1 - Math.abs(x2 - x)}V${y2}${raute(x2, y2 - 6, 6)}`; i === hell || i === hell + 2 ? l += d : b += d; } return [b, l]; },
  // Rautenkern
  z => { const n = ganz(z, 5, 8), hell = ganz(z, 0, 2); let b = '', l = ''; for (let i = 0; i < n; i++) { const r = 22 + i * 112 / n, d = raute(150, 176, r, r * 1.12); i === hell ? l += d : b += d; } return [b + 'M0 176H24M276 176H300', l]; },
  // Sechseckgitter
  z => { let b = '', l = ''; const r = [25, 33.5, 43][ganz(z, 0, 2)], w = r * Math.sqrt(3); const hx = (x, y, q) => Array.from({ length: 6 }, (_, k) => `${k ? 'L' : 'M'}${(x + q * Math.sin(k * Math.PI / 3)).toFixed(1)} ${(y + q * Math.cos(k * Math.PI / 3)).toFixed(1)}`).join('') + 'Z'; for (let j = 0, y = 20; y < 345; y += r * 1.5, j++) for (let x = j % 2 ? w / 2 : 0; x < 300 + w / 2; x += w) { b += hx(x, y, r * .9); if (z() < .09 && y > 60 && y < 250) l += hx(x, y, r * .6); } return [b, l]; },
  // Archivregal: Bücher als Datensäulen
  z => { let b = '', l = ''; for (let y = 104; y < 340; y += 76) { b += `M14 ${y}H286`; for (let x = 20; x < 276;) { const w = 5 + z() * 13, h = 26 + z() * 32; if (z() < .07) l += `M${x + w / 2} ${y - 5}V${y - h}`; else b += `M${x} ${y - 3}V${y - h}H${x + w}V${y - 3}`; x += w + 4; } } return [b, l]; },
  // Schwingung
  z => { let b = '', l = ''; const n = 22, a = 1 + z() * 2, p = z() * 6, hell = ganz(z, 5, 16); for (let i = 0; i < n; i++) { const x = 18 + i * 264 / (n - 1), h = 22 + 96 * Math.abs(Math.sin(a * i / n * Math.PI + p)) * (.6 + .4 * z()), d = `M${x} ${178 - h}V${178 + h}`; i === hell || i === hell + 1 ? l += d : b += d; } return [b + 'M0 178H300', l]; },
  // Terrassen von oben
  z => { let b = '', l = ''; const n = ganz(z, 5, 7), hell = ganz(z, 1, n - 2), c = ganz(z, 16, 34); for (let i = 0; i < n; i++) { const w = 130 - i * 108 / n, h = 138 - i * 116 / n, k = Math.min(c, w * .6), d = `M${150 - w + k} ${176 - h}H${150 + w}V${176 + h - k}L${150 + w - k} ${176 + h}H${150 - w}V${176 - h + k}Z`; i === hell ? l += d : b += d; } return [b, l]; },
];

export function ornament(w) {
  const z = zufall(w.titel + w.art), id = 's' + lauf++, d = 'M' + (FORM[w.art] || FORM.film).map(([x, y]) => `${x * 3} ${y * 4.5}`).join('L') + 'Z';
  const [b, l] = RELIEF[z() * RELIEF.length | 0](z), t = z(), licht = t < .72 ? '#ffca8a' : t < .9 ? '#d4e9ff' : '#ff9f63';
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 300 450'); s.setAttribute('aria-hidden', 'true');
  const mach = (n, e, ...k) => { const x = document.createElementNS(NS, n); for (const [a, v] of Object.entries(e)) x.setAttribute(a, v); x.append(...k); return x; };
  const stop = (o, c) => mach('stop', { offset: o, 'stop-color': c });
  s.append(
    mach('defs', {}, mach('clipPath', { id }, mach('path', { d })), mach('linearGradient', { id: id + 'v', x1: 0, y1: 0, x2: 0, y2: 1 }, stop(0, '#fff'), stop(.5, '#fff'), stop(.73, '#000')),
      mach('mask', { id: id + 'm' }, mach('rect', { width: 300, height: 450, fill: `url(#${id}v)` }))),
    mach('g', { 'clip-path': `url(#${id})`, mask: `url(#${id}m)`, fill: 'none', 'stroke-linejoin': 'miter' },
      mach('path', { d: b, stroke: '#8d959b', 'stroke-width': 1.5, opacity: .85 }),
      mach('path', { d: l, stroke: licht, 'stroke-width': 14, opacity: .09 }), mach('path', { d: l, stroke: licht, 'stroke-width': 7, opacity: .2 }),
      mach('path', { d: l, stroke: licht, 'stroke-width': 2.6 }), mach('path', { d: l, stroke: '#fff', 'stroke-width': .9, opacity: .75 })),
    mach('path', { d, fill: 'none', stroke: '#7c8489', 'stroke-width': 2.5 }));
  s.dataset.licht = licht;
  return s;
}

export function stele(w, { klein } = {}) {
  const e = document.createElement('div');
  e.className = `stele ${w.art}${klein ? ' klein' : ''}${w.cover ? ' mitbild' : ''}`;
  e.style.setProperty('--form', `polygon(${(FORM[w.art] || FORM.film).map(p => p.map(n => n + '%').join(' ')).join(',')})`);
  if (w.cover) {
    const b = new Image(); b.src = '/cover/' + w.cover; b.alt = ''; b.loading = 'lazy'; b.decoding = 'async';
    b.onerror = () => { e.classList.remove('mitbild'); b.replaceWith(ornament(w)); e.append(inschrift(w)); };
    e.append(b);
  } else { const o = ornament(w); e.style.setProperty('--schein', o.dataset.licht); e.append(o, inschrift(w)); }
  return e;
}
function inschrift(w) {
  const t = document.createElement('span'); t.className = 'inschrift'; t.textContent = w.titel; t.setAttribute('aria-hidden', 'true');
  const l = w.titel.length; t.style.setProperty('--g', l > 34 ? .74 : l > 22 ? .86 : l > 12 ? 1 : 1.25);
  return t;
}
