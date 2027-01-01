// Gemeinsames: Server sprechen, DOM bauen, Meldungen, kleine Texte.
export async function api(pfad, methode = 'GET', daten) {
  let a;
  try {
    a = await fetch('/api/' + pfad, { method: methode, headers: methode === 'GET' ? {} : { 'X-Alexandria': '1', 'Content-Type': 'application/json' }, body: daten === undefined ? undefined : JSON.stringify(daten) });
  } catch { throw new Error('Alexandria antwortet nicht. Läuft das Startfenster am PC noch?'); }
  const d = await a.json().catch(() => ({}));
  if (!a.ok) { const f = new Error(d.fehler || 'Das hat nicht geklappt.'); f.code = a.status; throw f; }
  return d;
}

/** h('p', {class: 'x', onclick: f}, 'Text', knoten). Text wird immer als Text eingesetzt, nie als HTML. */
export function h(tag, eig, ...kinder) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(eig || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style') e.style.cssText = v;
    else if (k in e && !['list', 'form', 'type'].includes(k) && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k === 'htmlFor' ? 'for' : k, v === true ? '' : v);
  }
  e.append(...kinder.flat(9).filter(k => k !== null && k !== undefined && k !== false));
  return e;
}

let uhr;
export function melden(text, { zurueck, fehler } = {}) {
  const m = document.getElementById('meldung');
  clearTimeout(uhr);
  m.replaceChildren(h('div', { class: fehler ? 'fehler' : '' }, h('span', {}, text),
    zurueck && h('button', { class: 'text', onclick: async () => { m.replaceChildren(); await zurueck(); } }, 'Rückgängig')));
  uhr = setTimeout(() => m.replaceChildren(), zurueck ? 9000 : 5000);
}
export const versuch = f => async (...a) => { try { return await f(...a); } catch (e) { melden(e.message, { fehler: true }); } };

export const zustand = { start: null };
export async function auffrischen() { zustand.start = await api('start'); return zustand.start; }

export const dauer = m => !m ? null : m < 100 ? `${m} Min.` : `${Math.floor(m / 60)} Std.${m % 60 ? ` ${m % 60} Min.` : ''}`;
export function meta(w) {
  const t = [zustand.start.arten[w.art], w.jahr];
  if (w.art === 'film') t.push(dauer(w.minuten));
  else if (w.minuten) t.push(`${w.minuten} Min. je Folge`);
  if (w.folgen) t.push(`${w.folgen} Folgen`);
  return t.filter(Boolean).join(', ');
}
export const datum = s => s ? new Date(s.length === 10 ? s + 'T12:00' : s).toLocaleDateString('de-DE', { day: 'numeric', month: 'long', year: 'numeric' }) : '';
export const sicherLink = u => /^https?:\/\//.test(u || '') ? u : null;
export const extern = (u, text, klasse) => sicherLink(u) ? h('a', { href: u, target: '_blank', rel: 'noopener noreferrer', class: klasse }, text) : h('span', { class: klasse }, text);

export function wahl(name, werte, aktuell, beiWahl, mehrfach = false) {
  const ist = k => mehrfach ? aktuell.includes(k) : aktuell === k;
  const box = h('div', { class: 'wahl', role: 'group', 'aria-label': name });
  const malen = () => box.replaceChildren(...werte.map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(ist(k)), onclick: () => {
    if (mehrfach) aktuell = ist(k) ? aktuell.filter(x => x !== k) : [...aktuell, k]; else aktuell = k;
    malen(); beiWahl(aktuell);
  } }, t)));
  malen();
  return box;
}

/** Dialog mit Fokusfalle und Escape, vom Browser mitgeliefert. */
export function dialog(titel, ...inhalt) {
  const d = h('dialog', { class: 'tafel', 'aria-label': titel }, h('div', { class: 'tafelkopf' }, h('h2', {}, titel), h('button', { class: 'text', onclick: () => d.close() }, 'Schließen')), ...inhalt);
  d.addEventListener('click', e => { if (e.target === d) d.close(); });
  d.addEventListener('close', () => d.remove());
  document.body.append(d); d.showModal();
  return d;
}
