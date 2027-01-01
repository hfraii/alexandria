// Anstehend: eigene Erinnerungen, neue Folgen, Fortsetzungen.
import { api, datum, dialog, h, melden, meta, versuch } from './kern.js';
import { aufgabe, freigeben, verfolgen } from './aufgabe.js';
import { ausFundus } from './gefuehl.js';
import { erinnern, vorstellung, wann } from './theater.js';
import { stele } from './stele.js';

const ART = { start: 'Start', folge: 'Neue Folge', vorstellung: 'Vorstellung', eigen: 'Erinnerung' };
export async function anstehend(ort) {
  const a = await api('anstehend'), t = a.termine, lauf = h('div', { role: 'status' }), neu = () => anstehend(ort);
  const aendern = (x, d) => versuch(async () => { await (d ? api('termine/' + x.uid, 'PATCH', d) : api('termine/' + x.uid, 'DELETE')); neu(); });
  const zeile = (x, alt) => h('li', {}, h('span', { class: 'tag' }, wann(x.datum)), h('div', {}, h('strong', {}, x.werk_id ? h('a', { href: '#/werk/' + x.werk_id }, x.titel) : x.titel), h('span', { class: 'meta' }, [ART[x.art], x.text].filter(Boolean).join('. ')), h('div', { class: 'paare' }, x.url && h('a', { href: x.url, target: '_blank', rel: 'noopener noreferrer', class: 'text' }, 'Link öffnen'), !alt && h('a', { class: 'text', href: `/api/termine/${x.uid}.ics`, download: 'Alexandria.ics' }, 'In den Kalender'),
    h('button', { class: 'text', onclick: aendern(x, { erledigt: !x.erledigt }) }, x.erledigt ? 'Doch noch offen' : alt ? 'Erledigt' : 'Abhaken'), h('button', { class: 'text', onclick: aendern(x, null) }, 'Löschen'))));
  const teil = (name, l, alt) => l.length > 0 && [h('h2', {}, name), h('ul', { class: 'starts' }, l.map(x => zeile(x, alt)))];
  const gemerkt = new Set([...t.heute, ...t.kommend].map(x => x.titel + x.datum));
  ort.replaceChildren(h('section', { class: 'seite' }, h('h1', {}, 'Anstehend'), h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: () => vorstellung([], neu) }, 'Kinobesuch eintragen'), h('button', { class: 'stein', onclick: () => eigen(neu) }, 'Eigene Erinnerung'), t.heute.length + t.kommend.length > 1 && h('a', { class: 'text', href: '/api/termine.ics', download: 'Alexandria.ics' }, 'Alle in den Kalender')),
    !t.heute.length && !t.kommend.length && h('p', {}, 'Nichts vorgemerkt. Erinnerungen erscheinen an ihrem Tag in der Halle. Damit dein Handy sich meldet, leg sie in den Kalender.'),
    teil('Heute', t.heute), teil('Kommt noch', t.kommend), teil('Verpasst?', t.verpasst, true),
    h('h2', {}, 'Neue Folgen'), a.frei ? [h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: () => aufgabe('kommendes', lauf, neu) }, 'Nachsehen'), a.stand && h('span', { class: 'meta' }, `Stand ${datum(a.stand)}`))]
      : freigeben(['tvmaze', 'anilist'], 'TVmaze und AniList wissen, wann die nächste Folge kommt. Dafür sendet Alexandria die Kennungen der Serien, die du verfolgst. Daraus ließe sich ablesen, was du schaust, aber nicht, wer du bist oder wie du bewertest.', 'kommendes', lauf, neu), lauf,
    a.folgen.length ? h('ul', { class: 'starts' }, a.folgen.map(x => h('li', {}, h('span', { class: 'tag' }, wann(x.datum)), h('div', {}, h('strong', {}, x.werk_id ? h('a', { href: '#/werk/' + x.werk_id }, x.titel) : x.titel), h('span', { class: 'meta' }, x.text)), gemerkt.has(x.titel + x.datum) ? h('span', { class: 'meta' }, 'Gemerkt') : h('button', { class: 'text', onclick: versuch(async () => { await erinnern({ art: 'folge', titel: x.titel, datum: x.datum, text: x.text, url: x.url, werk_id: x.werk_id }); neu(); }) }, 'Erinnern')))) : a.stand && h('p', {}, 'Für deine laufenden und vorgemerkten Serien ist nichts angekündigt. Gefunden werden nur Serien, deren Angaben online ergänzt sind.'),
    h('h2', {}, 'Geht weiter'), a.fortsetzungen.length ? h('ul', { class: 'netz' }, a.fortsetzungen.map(x => h('li', {}, h('div', { class: 'eins' }, stele(x, { klein: true }), h('span', { class: 'titel' }, x.id ? h('a', { href: '#/werk/' + x.id }, x.titel) : x.titel), h('span', { class: 'meta' }, meta(x)), h('span', { class: 'meta' }, `${x.kommt ? 'Kommt nach' : 'Folgt auf'} „${x.nach.titel}“`), !x.id && h('button', { class: 'text', onclick: versuch(async () => { await ausFundus(x.qid); melden(`„${x.titel}“ steht auf der Watchlist.`); neu(); }) }, 'Auf die Watchlist')))))
      : h('p', {}, a.fundus ? 'Zu dem, was du abgeschlossen oder gut bewertet hast, kennt der große Katalog keine Fortsetzung, die dir fehlt.' : ['Fortsetzungen findet Alexandria mit dem großen Katalog. ', h('a', { href: '#/entdecken' }, 'Unter Entdecken laden')]),
    t.erledigt.length > 0 && h('details', {}, h('summary', {}, 'Erledigt'), h('ul', { class: 'starts' }, t.erledigt.map(x => zeile(x, true))))));
  verfolgen(lauf, neu, true);
}
function eigen(fertig) {
  const t = h('input', { required: true, maxlength: 300 }), d = h('input', { type: 'date', required: true }), x = h('input', { maxlength: 300 });
  const box = dialog('Eigene Erinnerung', h('form', { class: 'formular', onsubmit: versuch(async ev => { ev.preventDefault(); await erinnern({ art: 'eigen', titel: t.value, datum: d.value, text: x.value || null }); box.close(); fertig(); }) }, h('label', {}, 'Woran?', t), h('label', {}, 'Wann?', d), h('label', {}, 'Notiz', x), h('button', { class: 'haupt' }, 'Merken')));
}
