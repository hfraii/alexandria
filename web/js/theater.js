// Theatre: Spielpläne der eigenen Kinos, Kinostarts, Vorstellungen merken.
import { api, datum, dialog, extern, h, melden, versuch, zustand } from './kern.js';
import { aufgabe, freigeben, verfolgen } from './aufgabe.js';

export const wann = s => { const d = new Date(s.length === 10 ? s + 'T12:00' : s); return d.toLocaleDateString('de-DE', { weekday: 'short', day: 'numeric', month: 'short' }) + (s.length > 10 ? `, ${s.slice(11, 16)} Uhr` : ''); };
export const erinnern = async t => { await api('termine', 'POST', t); melden(`Gemerkt für ${wann(t.datum).replace(/\.$/, '')}. Steht jetzt unter „Anstehend“.`); };

export async function theater(ort) {
  const t = await api('theater'), lauf = h('div', { role: 'status' }), neu = () => theater(ort), feeds = t.kinos.filter(k => k.feed);
  const passt = x => x.passung && x.passung.text !== 'unbekannt' && h('p', { class: 'passung p-' + x.passung.text }, h('strong', {}, `Passung zu dir: ${x.passung.text}`), x.passung.gruende.length ? ` wegen ${x.passung.gruende.join(' und ')}` : '');
  const film = (k, f) => h('li', {}, h('h3', {}, f.id ? h('a', { href: '#/werk/' + f.id }, f.titel) : f.titel), f.id && h('p', { class: 'meta' }, 'Vermutlich der Film aus deiner Bibliothek.'), f.satz && h('p', {}, f.satz), passt(f),
    h('ul', { class: 'zeiten' }, f.zeiten.slice(0, 14).map(z => h('li', {}, h('span', {}, h('strong', {}, wann(z.wann)), h('span', { class: 'meta' }, z.fassung || 'Fassung nicht angegeben')), h('span', { class: 'paare' }, h('button', { class: 'text', onclick: versuch(() => erinnern({ art: 'vorstellung', titel: f.titel, datum: z.wann, text: [k.name, z.fassung].filter(Boolean).join(', '), url: z.ticket || f.link || k.link, werk_id: f.id })) }, 'Merken'), z.ticket && extern(z.ticket, 'Karten', 'text'))))), f.zeiten.length > 14 && h('p', { class: 'meta' }, `und ${f.zeiten.length - 14} weitere`));
  ort.replaceChildren(h('section', { class: 'seite theater' }, h('h1', {}, 'Theatre'), h('p', { class: 'einleitung' }, 'Was in deinen Kinos läuft und was bald startet.'),
    h('div', { class: 'paare' }, feeds.length > 0 && t.frei && h('button', { class: 'haupt', onclick: () => aufgabe('programm', lauf, neu) }, 'Spielpläne holen'), h('button', { class: 'stein', onclick: () => vorstellung(t.kinos, neu) }, 'Vorstellung selbst eintragen'), h('button', { class: 'text', onclick: () => kinos(t.kinos, neu) }, t.kinos.length ? 'Meine Kinos bearbeiten' : 'Kinos eintragen')), lauf,
    feeds.length > 0 && !t.frei && freigeben(['kinoprogramm'], `Alexandria ruft dafür die Spielpläne von ${feeds.map(k => k.name).join(' und ')} ab, höchstens alle zwei Stunden. Übertragen wird nichts außer dem Aufruf.`, 'programm', lauf, neu),
    !t.kinos.length && h('p', {}, 'Noch ist kein Kino eingetragen. Bietet eines einen RSS-Spielplan an, liest Alexandria ihn. Bei allen anderen führt ein Link zur Kinoseite.'),
    t.kinos.map(k => h('section', { class: 'kino' }, h('h2', {}, k.name), h('p', { class: 'meta' }, [k.ort, k.stand && `Stand ${datum(k.stand)}, ${k.stand.slice(11, 16)} Uhr`].filter(Boolean).join('. '), k.link && [' ', extern(k.link, 'Zur Kinoseite')]),
      k.filme.length ? h('ul', { class: 'filme' }, k.filme.map(f => film(k, f))) : k.stand ? h('p', {}, 'Im Spielplan steht gerade keine kommende Vorstellung.') : !k.feed && h('p', {}, 'Dieses Kino bietet keinen lesbaren Spielplan. Sieh dort nach und trag deine Vorstellung selbst ein.'), k.ohne_zeit.length > 0 && h('p', { class: 'meta' }, `Ohne erkennbare Zeiten: ${k.ohne_zeit.join(', ')}`))),
    h('h2', {}, 'Bald im Kino'),
    t.starts_frei ? [h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: () => aufgabe('kommendes', lauf, neu) }, 'Kinostarts holen'), t.starts_stand && h('span', { class: 'meta' }, `Stand ${datum(t.starts_stand)}`)),
      h('ul', { class: 'starts' }, t.starts.map(x => h('li', {}, h('span', { class: 'tag' }, wann(x.datum)), h('div', {}, h('strong', {}, x.id ? h('a', { href: '#/werk/' + x.id }, x.titel) : extern(x.url, x.titel)), passt(x)), h('button', { class: 'text', onclick: versuch(() => erinnern({ art: 'start', titel: x.titel, datum: x.datum, text: x.text, url: x.url, werk_id: x.id })) }, 'Erinnern'))))]
      : h('p', {}, 'Kinostarts für Deutschland kommen von TMDB. Dafür braucht es einen kostenlosen Schlüssel, den du selbst anforderst. ', h('a', { href: '#/optionen' }, 'In den Optionen einrichten'))));
  verfolgen(lauf, neu, true);
}

export function vorstellung(liste, fertig, vorgabe = {}) {
  const f = h('input', { required: true, maxlength: 300, value: vorgabe.titel || '' }), k = h('input', { list: 'kinoliste', maxlength: 120 }), d = h('input', { type: 'datetime-local', required: true }), x = h('input', { maxlength: 80, placeholder: 'zum Beispiel OmU' }), u = h('input', { type: 'url', placeholder: 'https://' });
  const box = dialog('Vorstellung merken', h('form', { class: 'formular', onsubmit: versuch(async ev => { ev.preventDefault(); await erinnern({ art: 'vorstellung', titel: f.value, datum: d.value.slice(0, 16), text: [k.value, x.value].filter(Boolean).join(', '), url: u.value || null, werk_id: vorgabe.id ?? null }); box.close(); fertig?.(); }) },
    h('label', {}, 'Film', f), h('label', {}, 'Kino', k), h('datalist', { id: 'kinoliste' }, liste.map(a => h('option', { value: a.name }))), h('label', {}, 'Tag und Uhrzeit', d), h('label', {}, 'Sprachfassung', x), h('label', {}, 'Link zu den Karten', u), h('button', { class: 'haupt' }, 'Merken')));
}

function kinos(liste, fertig) {
  let l = liste.map(({ name, ort, link, feed }) => ({ name, ort, link, feed })); const aus = h('ul', { class: 'sicherungen' });
  const sichern = async neu => { await api('einstellungen', 'PATCH', { kinos: neu }); l = neu; malen(); };
  const malen = () => aus.replaceChildren(...l.map((k, i) => h('li', {}, h('span', {}, k.name, h('span', { class: 'meta' }, [k.ort, k.feed ? 'mit Spielplan' : 'nur Link'].filter(Boolean).join(', '))), h('button', { class: 'text', onclick: versuch(() => sichern(l.filter((_, j) => j !== i))) }, 'Entfernen'))));
  malen(); const e = Object.fromEntries(['name', 'ort', 'link', 'feed'].map(k => [k, h('input', { maxlength: k === 'name' || k === 'ort' ? 120 : 1000, required: k === 'name', type: k === 'link' || k === 'feed' ? 'url' : 'text', placeholder: k === 'link' || k === 'feed' ? 'https://' : '' })]));
  const d = dialog('Meine Kinos', aus, h('form', { class: 'formular', onsubmit: versuch(async ev => { ev.preventDefault(); await sichern([...l, Object.fromEntries(Object.entries(e).map(([k, x]) => [k, x.value.trim() || null]))]); Object.values(e).forEach(x => { x.value = ''; }); }) },
    h('label', {}, 'Name', e.name), h('label', {}, 'Stadt', e.ort), h('label', {}, 'Internetseite', e.link), h('label', {}, 'Spielplan als RSS, falls vorhanden', e.feed), h('button', { class: 'haupt' }, 'Kino hinzufügen')), h('p', { class: 'meta' }, 'Die Liste bleibt in deiner Bibliothek.'));
  d.addEventListener('close', fertig);
}
