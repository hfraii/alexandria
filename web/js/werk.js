import { api, datum, dialog, extern, h, melden, meta, versuch, wahl, zustand } from './kern.js';
import { rechnung } from './halle.js';
import { stele } from './stele.js';
import { vorstellung } from './theater.js';

const STAND = [[null, 'Offen'], ['aktiv', 'Mittendrin'], ['pausiert', 'Pausiert'], ['fertig', 'Abgeschlossen'], ['abgebrochen', 'Abgebrochen'], ['uninteressant', 'Kein Interesse']];
const STATUS = { fertig: 'Abgeschlossen', laufend: 'Läuft noch', abgesetzt: 'Abgesetzt', unbekannt: 'Unbekannt', angekuendigt: 'Angekündigt' };
const ENDE = { rund: 'Hat einen Schluss', offen: 'Lässt Fäden offen', unbekannt: 'Unbekannt' };
const TON = { ja: 'Ja', wahrscheinlich: 'Wahrscheinlich, nicht bestätigt', nein: 'Nein', teilweise: 'Nur teilweise', unbekannt: 'Ungeprüft' };
const FELD = { titel: 'Titel', art: 'Art', jahr: 'Jahr', minuten: 'Laufzeit', folgen: 'Folgen', staffeln: 'Staffeln', status: 'Status', ende: 'Ende', ton_de: 'Deutsche Tonspur', sprache: 'Originalsprache', original: 'Originaltitel', beschreibung: 'Beschreibung' };
const WOHER = { redaktion: 'Startkatalog, nicht online geprüft', recherche: 'Online nachgeschlagen', du: 'Von dir' };
const GESCHEHEN = { angenommen: 'In der Halle ausgewählt', schon_gesehen: 'Als gesehen markiert', uninteressant: 'Aussortiert', untertitel_spaeter: 'Auf einen wachen Abend verschoben', zustand: 'Stand geändert', bewertung: 'Bewertung', folge: 'Bei Folge' };
const TOR = { versteckt: '', uninteressant: 'Wird nicht vorgeschlagen, weil du kein Interesse hast.', nicht_erschienen: 'Noch nicht erschienen.', schon_gesehen: 'Wird nicht vorgeschlagen, weil du es schon kennst.', kenntnis_offen: 'Wird nicht vorgeschlagen, bis klar ist, ob du es schon kennst.', heute_nicht: 'Heute ausgesetzt, morgen wieder dabei.', ton_unbekannt: 'An müden Abenden zurückgestellt, bis die deutsche Tonspur bestätigt ist.', ton_nein: 'An müden Abenden zurückgestellt, weil es keine vollständige deutsche Tonspur gibt.', untertitel_spaeter: 'Wartet auf einen wachen Abend mit Untertiteln.', zu_anspruchsvoll: 'An müden Abenden zurückgestellt, weil es volle Konzentration braucht.', zu_lang: 'Zu lang für die Zeit, die du zuletzt angegeben hast.' };

export async function werk(ort, id) {
  let w = await api('werke/' + id);
  const schirm = ['film', 'serie', 'anime'].includes(w.art), folgen = ['serie', 'anime', 'manga'].includes(w.art);
  const aendern = versuch(async d => { w = await api('werke/' + id, 'PATCH', d); malen(); });
  const malen = () => {
    const e = w.e, q = Object.fromEntries(w.belege.map(b => [b.feld, b]));
    const noten = h('div', { class: 'noten', role: 'group', 'aria-label': 'Bewertung von 1 bis 10' }, Array.from({ length: 10 }, (_, i) => i + 1).map(n => h('button', { 'aria-pressed': String(e.bewertung === n), class: n <= (e.bewertung || 0) ? 'voll' : '', 'aria-label': `${n} von 10`, onclick: () => aendern({ bewertung: e.bewertung === n ? null : n }) }, String(n))));
    const schalter = (k, t) => h('button', { class: 'stein', 'aria-pressed': String(!!e[k]), onclick: () => aendern({ [k]: !e[k] }) }, t);
    const fakt = (k, v) => v && [h('dt', {}, FELD[k]), h('dd', {}, String(v), q[k] && h('small', {}, q[k].url ? extern(q[k].url, WOHER[q[k].quelle] || q[k].quelle) : WOHER[q[k].quelle] || q[k].quelle, q[k].geprueft && `, ${datum(q[k].geprueft)}`))];
    const zahlfeld = (k, t) => h('label', {}, t, h('input', { type: 'number', min: 0, max: 9999, inputmode: 'numeric', value: e[k] ?? '', onchange: ev => aendern({ [k]: ev.target.value === '' ? null : Number(ev.target.value) }) }));
    ort.replaceChildren(h('article', { class: 'seite werk' },
      h('div', { class: 'saeule' }, stele(w),
        h('label', { class: 'stein datei' }, 'Eigenes Cover wählen', h('input', { type: 'file', accept: 'image/jpeg,image/png,image/webp', onchange: versuch(async ev => {
          const f = ev.target.files[0]; if (!f) return; if (f.size > 8e6) throw new Error('Das Bild ist größer als 8 MB.');
          const d = await new Promise((gut, schlecht) => { const r = new FileReader(); r.onload = () => gut(r.result.split(',')[1]); r.onerror = schlecht; r.readAsDataURL(f); });
          w = await api(`werke/${id}/cover`, 'POST', { daten: d }); malen();
        }) })),
        h('button', { class: 'text', onclick: () => abgleich(w, async () => { w = await api('werke/' + id); malen(); }) }, 'Angaben online ergänzen'), h('button', { class: 'text', onclick: () => berichtigen(w, aendern) }, 'Titel, Jahr oder Art berichtigen')),
      h('div', { class: 'werktext' },
        h('h1', {}, w.titel), w.original && w.original !== w.titel && h('p', { class: 'meta' }, w.original), h('p', { class: 'meta' }, meta(w)),
        w.satz && h('p', { class: 'satz' }, w.satz), w.huerden.length > 0 && h('p', { class: 'huerde' }, w.huerden.join(' ')),
        h('div', { class: 'taten' }, schalter('merken', e.merken ? 'Auf der Watchlist' : 'Auf die Watchlist'), schalter('favorit', e.favorit ? 'Favorit' : 'Als Favorit'),
          w.angebote.map(a => a.url ? extern(a.url, `Bei ${a.anbieter} öffnen`, 'haupt') : null)),
        h('div', { class: 'paare' }, h('a', { class: 'text', href: '#/gefuehl/' + id }, 'Ich vermisse dieses Gefühl'), w.art === 'film' && h('button', { class: 'text', onclick: () => vorstellung([], null, w) }, 'Kinobesuch merken')),
        e.kenntnis === 'genannt' && !e.zustand && h('div', { class: 'huerde' }, h('p', {}, 'Du hast diesen Titel als Beispiel genannt. Kennst du ihn ganz?'), h('div', { class: 'paare' }, [['ganz', 'Ganz'], ['teilweise', 'Teilweise'], ['nein', 'Noch nicht']].map(([k, t]) => h('button', { class: 'stein', onclick: () => aendern({ kenntnis: k }) }, t)))),
        h('h2', {}, 'Dein Stand'), wahl('Stand', STAND, e.zustand ?? null, v => aendern({ zustand: v })),
        folgen && h('div', { class: 'fortschritt' }, w.art !== 'manga' && zahlfeld('staffel', 'Staffel'), zahlfeld('folge', w.art === 'manga' ? 'Band' : 'Folge'), h('button', { class: 'stein', onclick: () => aendern({ folge: (e.folge || 0) + 1 }) }, 'Eins weiter')),
        !folgen && w.art !== 'film' && h('label', { class: 'breit' }, 'Wo du gerade bist', h('input', { value: e.fortschritt || '', maxlength: 300, onchange: ev => aendern({ fortschritt: ev.target.value }) })),
        h('h2', {}, 'Deine Bewertung'), noten,
        e.neigung && h('p', { class: 'meta' }, `${{ positiv: 'Mochtest du', gemischt: 'Gemischt', negativ: 'Mochtest du nicht' }[e.neigung]}. ${e.neigung_grund}.`),
        h('label', { class: 'breit' }, 'Notiz', h('textarea', { rows: 3, maxlength: 5000, onchange: ev => aendern({ notiz: ev.target.value }) }, e.notiz || '')),
        h('div', { class: 'paare' }, schirm && schalter('mit_untertiteln', 'Lieber mit Untertiteln'), schalter('komfort', 'Auch zum Wiedersehen')),
        schirm && [h('h2', {}, 'Deutsche Tonspur'), wahl('Deutsche Tonspur', [['ja', 'Gibt es'], ['nein', 'Gibt es nicht'], ['unbekannt', 'Weiß ich nicht']], w.ton_de || 'unbekannt', v => aendern({ ton_de: v })), w.ton_de === 'wahrscheinlich' && h('p', { class: 'meta' }, 'Bisher nur eine Einschätzung aus dem Startkatalog. Mit einer Antwort wird sie zur festen Angabe.')],
        w.beschreibung && h('details', {}, h('summary', {}, 'Beschreibung der Quelle (kann Handlung verraten)'), h('p', {}, w.beschreibung)),
        h('h2', {}, 'Was bekannt ist'),
        h('dl', { class: 'fakten' }, fakt('jahr', w.jahr), fakt('minuten', w.minuten && `${w.minuten} Minuten`), fakt('folgen', w.folgen), fakt('staffeln', w.staffeln), fakt('status', STATUS[w.status]), fakt('ende', ENDE[w.ende]), schirm && fakt('ton_de', TON[w.ton_de || 'unbekannt'])),
        schirm && h('div', {}, w.angebote.length ? h('ul', { class: 'angebote' }, w.angebote.map(a => h('li', {}, `${a.anbieter} (${a.form}), Stand ${datum(a.geprueft)} `, h('button', { class: 'text', onclick: () => aendern({ angebot_weg: a.anbieter }) }, 'Stimmt nicht mehr')))) : h('p', {}, 'Wo es läuft, ist noch nicht bekannt.'),
          h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: () => angebot(aendern) }, 'Anbieter eintragen'), extern('https://www.justwatch.com/de/Suche?q=' + encodeURIComponent(w.titel), 'Auf JustWatch nachsehen', 'text'))),
        h('h2', {}, 'Was es ausmacht'), eigenschaften(w, aendern),
        w.tor && TOR[w.tor] && h('p', { class: 'huerde' }, TOR[w.tor]),
        h('details', {}, h('summary', {}, 'Punkte für deine letzte Lage'), rechnung(w.punkte)),
        w.verlauf.length > 0 && h('details', {}, h('summary', {}, 'Verlauf'), h('ul', { class: 'verlauf' }, w.verlauf.map(v => h('li', {}, `${datum(v.am)}: ${GESCHEHEN[v.ereignis] || v.ereignis}${v.detail ? ` ${(STAND.find(s => s[0] === v.detail) || [, v.detail])[1]}` : ''}`)))),
        w.fremd.length > 0 && h('p', { class: 'meta' }, 'Daten von ', w.fremd.map((f, i) => [i ? ', ' : '', extern(f.url, { tmdb: 'TMDB', tvmaze: 'TVmaze', anilist: 'AniList', openlibrary: 'Open Library', wikidata: 'Wikidata' }[f.quelle] || f.quelle)])),
        h('button', { class: 'text gefahr', onclick: () => { const d = dialog('Titel löschen?', h('p', {}, `„${w.titel}“ kommt mit Bewertung, Notiz und Verlauf in den Papierkorb. In den Optionen kannst du ihn zurückholen. Wenn er dich nur nicht interessiert, reicht „Kein Interesse“.`), h('div', { class: 'taten' }, h('button', { class: 'haupt', onclick: versuch(async () => { await api('werke/' + id, 'DELETE'); d.close(); melden('Liegt im Papierkorb.'); location.hash = '#/bibliothek'; }) }, 'In den Papierkorb'), h('button', { class: 'text', onclick: () => d.close() }, 'Behalten'))); } }, 'Aus der Bibliothek löschen'))));
  };
  malen();
}

function berichtigen(w, aendern) {
  const t = h('input', { required: true, maxlength: 300, value: w.titel }), o = h('input', { maxlength: 300, value: w.original || '' }), j = h('input', { type: 'number', min: 1000, max: 2100, inputmode: 'numeric', value: w.jahr ?? '' });
  const a = h('select', {}, Object.entries(zustand.start.arten).map(([k, x]) => h('option', { value: k, selected: k === w.art }, x)));
  const d = dialog('Berichtigen', h('form', { class: 'formular', onsubmit: ev => { ev.preventDefault(); d.close(); const neu = { titel: t.value.trim(), original: o.value.trim() || null, jahr: j.value === '' ? null : Number(j.value), art: a.value }; aendern(Object.fromEntries(Object.entries(neu).filter(([k, v]) => v !== (w[k] ?? null)))); } },
    h('label', {}, 'Titel', t), h('label', {}, 'Originaltitel', o), h('label', {}, 'Jahr', j), h('label', {}, 'Art', a), h('p', { class: 'meta' }, 'Bewertung, Notiz und Verlauf bleiben am Werk hängen.'), h('button', { class: 'haupt' }, 'Speichern')));
}

function angebot(aendern) {
  const a = h('input', { list: 'anb', required: true, maxlength: 80 }), u = h('input', { type: 'url', placeholder: 'https://' });
  const dl = h('datalist', { id: 'anb' });
  api('einstellungen').then(e => dl.append(...e.anbieter_bekannt.map(x => h('option', { value: x }))));
  const d = dialog('Wo läuft es?', h('form', { class: 'formular', onsubmit: ev => { ev.preventDefault(); d.close(); aendern({ angebot: { anbieter: a.value, url: u.value } }); } }, h('label', {}, 'Anbieter', a), h('label', {}, 'Direkter Link, falls zur Hand', u), dl, h('button', { class: 'haupt' }, 'Speichern')));
}

const STAERKE = [[0, 'trifft nicht zu'], [1, 'schwingt mit'], [2, 'deutlich'], [3, 'prägend']];
const HERKUNFT = { einschaetzung: 'Einschätzung aus dem Startkatalog', belegt: 'Genre oder Thema laut Quelle', du: 'von dir' };
/** Eigenschaften nach Herkunft getrennt: belegt, eingeschätzt, von dir. Die Farbe zeigt, wie es zu deinem Geschmack steht. */
function eigenschaften(w, aendern) {
  const klasse = m => m.stufe === 'hypothese' ? 'hyp' : m.gesamt > .05 ? 'gut' : m.gesamt < -.05 ? 'schlecht' : '';
  const teile = ['du', 'belegt', 'einschaetzung'].map(k => [k, w.merkmale.filter(m => m.herkunft === k).sort((a, b) => b.staerke - a.staerke || b.gesamt - a.gesamt)]).filter(([, l]) => l.length);
  return h('div', { class: 'ausmacht' }, teile.map(([k, l]) => [h('ul', { class: 'merkmale' }, l.map(m => h('li', { class: klasse(m) }, m.staerke === 3 ? h('strong', {}, m.name) : m.name, m.stufe === 'hypothese' ? ' (Hypothese)' : ''))), h('p', { class: 'meta' }, HERKUNFT[k][0].toUpperCase() + HERKUNFT[k].slice(1) + '.')]),
    !teile.length && h('p', { class: 'meta' }, 'Noch nichts vermerkt.'), teile.length > 0 && h('p', { class: 'meta' }, 'Gold zieht dich an, Rot stört dich. Fett ist prägend.'),
    h('button', { class: 'text', onclick: async () => {
      const a = await api('gefuehl/' + w.id), jetzt = Object.fromEntries(a.eigenschaften.map(e => [e.schluessel, e])), neu = {};
      const zeile = e => h('li', {}, h('div', {}, h('strong', {}, e.name), h('span', { class: 'meta' }, e.text)), wahl(e.name, STAERKE, neu[e.schluessel] ?? jetzt[e.schluessel]?.staerke ?? 0, v => { neu[e.schluessel] = v; }), jetzt[e.schluessel]?.herkunft === 'du' && h('button', { class: 'text', type: 'button', onclick: ev => { neu[e.schluessel] = null; ev.target.replaceWith('Wird zurückgesetzt'); } }, 'Zurück zur Einschätzung'));
      const d = dialog('Was macht es für dich aus?', h('p', {}, 'Deine Angabe geht vor und verändert, was als ähnlich gilt. Deine Bewertung ändert sich dadurch nicht.'), h('ul', { class: 'deuten' }, a.eigenschaften.map(zeile)), h('details', {}, h('summary', {}, 'Etwas ergänzen'), h('ul', { class: 'deuten' }, a.weitere.map(zeile))), h('button', { class: 'haupt', onclick: async () => { d.close(); if (Object.keys(neu).length) await aendern({ deutung: neu }); } }, 'Speichern'));
    } }, 'Berichtigen'));
}

export function trefferliste(treffer, beiWahl, text) {
  return h('ul', { class: 'treffer' }, treffer.map(t => h('li', {}, h('div', {}, h('strong', {}, t.titel), h('span', { class: 'meta' }, [zustand.start.arten[t.art], t.jahr, t.zusatz, { tmdb: 'TMDB', tvmaze: 'TVmaze', anilist: 'AniList', openlibrary: 'Open Library', wikidata: 'Wikidata' }[t.quelle]].filter(Boolean).join(', '))), h('button', { class: 'stein', onclick: versuch(async ev => { ev.target.disabled = true; try { await beiWahl(t); } finally { ev.target.disabled = false; } }) }, text))));
}

async function abgleich(w, danach) {
  const ort = h('div', {}, h('p', {}, 'Suche läuft …')), d = dialog('Angaben online ergänzen', ort);
  try {
    const r = await api('quellen/suche', 'POST', { titel: w.original || w.titel, art: w.art });
    if (!r.frei) return ort.replaceChildren(h('p', {}, 'Für diese Art ist keine Online-Quelle freigegeben.'), h('a', { class: 'haupt', href: '#/optionen', onclick: () => d.close() }, 'Quellen in den Optionen freigeben'));
    ort.replaceChildren(...r.fehler.map(f => h('p', { class: 'huerde' }, f)), r.treffer.length ? trefferliste(r.treffer, async t => { await api('quellen/uebernehmen', 'POST', { quelle: t.quelle, kennung: t.kennung, art: w.art, werk_id: w.id }); d.close(); await danach(); melden('Angaben ergänzt.'); }, 'Das ist es') : h('p', {}, 'Nichts gefunden.'));
  } catch (f) { ort.replaceChildren(h('p', { class: 'huerde' }, f.message)); }
}
