// Startseite: ein Satz, ein Tor, höchstens drei Vorschläge.
import { api, auffrischen, dialog, extern, h, melden, meta, versuch, zustand } from './kern.js';
import { stele } from './stele.js';
import { hof } from './hof.js';

const SATZ = {
  energie: { leer: 'erschöpft', mittel: 'halbwegs da', wach: 'hellwach' },
  stimmung: { neutral: 'ausgeglichen', gereizt: 'gereizt', traurig: 'traurig', rastlos: 'rastlos', neugierig: 'neugierig' },
  zeit: [[30, 'eine halbe Stunde'], [60, 'eine Stunde'], [120, 'zwei Stunden'], [180, 'drei Stunden'], [null, 'alle Zeit der Welt']],
  modus: { dabei: 'schaue richtig hin', nebenbei: 'mache nebenbei etwas' },
};
const FRAGE = { energie: 'Wie viel Kopf ist noch da?', stimmung: 'Wie ist die Stimmung?', zeit: 'Wie viel Zeit hast du?', modus: 'Wie aufmerksam bist du?', wirkung: 'Was soll der Abend machen?', arten: 'Worauf hast du Lust?' };
let lage, gezeigt = new Set();

export function halle(ort) {
  const s = zustand.start;
  lage ??= { ...s.lage };
  const werte = {
    energie: Object.entries(SATZ.energie), stimmung: Object.entries(SATZ.stimmung), zeit: SATZ.zeit, modus: Object.entries(SATZ.modus),
    wirkung: [[null, 'egal'], ...Object.entries(s.wirkungen)],
  };
  const wirkText = { lachen: 'Lachen', abtauchen: 'Abtauchen', spannung: 'Spannung', staunen: 'Staunen', geborgen: 'Geborgenheit', bewegt: 'etwas, das mich bewegt' };
  const artText = () => !lage.arten.length ? 'egal was' : lage.arten.map(a => s.arten[a]).join(' oder ');
  const wort = (k, text) => h('button', { type: 'button', class: 'wort', 'aria-label': `${FRAGE[k]} Jetzt: ${text}`, onclick: () => waehlen(k) }, text);
  const satz = h('p', { class: 'lagesatz' });
  const nenne = k => (werte[k].find(([w]) => w === lage[k]) || [, String(lage[k] ?? 'egal')])[1];
  const malen = () => satz.replaceChildren('Ich bin ', wort('energie', nenne('energie')), ' und ', wort('stimmung', nenne('stimmung')), ', habe ', wort('zeit', nenne('zeit')), ' und ', wort('modus', nenne('modus')),
    '. Mir ist nach ', wort('wirkung', lage.wirkung ? wirkText[lage.wirkung] : 'irgendetwas Gutem'), ', ', wort('arten', artText()), '.');
  function waehlen(k) {
    if (k === 'arten') {
      const liste = h('div', { class: 'grosswahl' });
      const m = () => liste.replaceChildren(h('button', { type: 'button', 'aria-pressed': String(!lage.arten.length), onclick: () => { lage.arten = []; malen(); d.close(); } }, 'Egal was'),
        ...Object.entries(s.arten).map(([a, t]) => h('button', { type: 'button', 'aria-pressed': String(lage.arten.includes(a)), onclick: () => { lage.arten = lage.arten.includes(a) ? lage.arten.filter(x => x !== a) : [...lage.arten, a]; m(); malen(); } }, t)));
      const d = dialog(FRAGE[k], liste, h('button', { class: 'haupt', onclick: () => d.close() }, 'Fertig')); m(); return;
    }
    const d = dialog(FRAGE[k], h('div', { class: 'grosswahl' }, werte[k].map(([w, t]) => h('button', { type: 'button', 'aria-pressed': String(lage[k] === w), onclick: () => { lage[k] = w; malen(); d.close(); } }, t[0].toUpperCase() + t.slice(1)))));
  }
  malen();

  const los = async eine => {
    buehne.classList.add('offen'); knopf.disabled = einer.disabled = true;
    // Das Tor braucht knapp drei Sekunden. Wer nicht warten mag, tippt noch einmal.
    const tippen = new Promise(f => setTimeout(() => buehne.addEventListener('pointerdown', f, { once: true }), 250));
    try {
      const [r] = await Promise.all([api('empfehlen', 'POST', { lage, eine, ohne: [...gezeigt] }), Promise.race([raum.tor(true), tippen])]);
      if (buehne.isConnected) ergebnis(ort, r, eine);
    } catch (f) { melden(f.message, { fehler: true }); raum.tor(false); buehne.classList.remove('offen'); knopf.disabled = einer.disabled = false; }
  };
  const knopf = h('button', { class: 'entertain', onclick: () => los(false) }, 'Entertain Me');
  const einer = h('button', { class: 'text einer', onclick: () => los(true) }, 'Entscheide für mich');
  const canvas = h('canvas', { 'aria-hidden': 'true' });
  const buehne = h('section', { class: 'halle' },
    h('div', { class: 'raum', 'aria-hidden': 'true', onclick: () => knopf.click() },
      h('picture', {}, h('source', { media: '(max-aspect-ratio: 4/5)', srcset: 'bilder/halle-hoch-zu.webp' }), h('img', { src: 'bilder/halle-quer-zu.webp', alt: '', draggable: 'false' })), canvas),
    h('div', { class: 'pult' }, h('h1', { class: 'nurvorlesen' }, 'Was machst du heute?'), s.heute.length > 0 && h('a', { class: 'hinweis heute', href: '#/anstehend' }, `Heute: ${s.heute[0].titel}${s.heute[0].datum.length > 10 ? ` um ${s.heute[0].datum.slice(11, 16)} Uhr` : ''}${s.heute.length > 1 ? ` und ${s.heute.length - 1} weitere` : ''}`), satz, knopf, einer,
      s.nachfrage ? frage(s.nachfrage) : s.offene_zuordnungen > 0 && h('a', { class: 'hinweis', href: '#/entdecken' }, s.offene_zuordnungen === 1 ? 'Ein Titel auf deiner Watchlist ist nicht eindeutig. Wenn du magst, klär ihn später.' : `${s.offene_zuordnungen} Titel auf deiner Watchlist sind nicht eindeutig. Wenn du magst, klär sie später.`)));
  ort.replaceChildren(buehne);
  halleVerlassen();
  const ruhig = !s.einstellungen.bewegung || matchMedia('(prefers-reduced-motion: reduce)').matches;
  canvas.addEventListener('bereit', () => canvas.classList.add('da')); canvas.addEventListener('bildfehler', () => canvas.remove());
  const raum = offenerHof = hof(canvas, (k, z) => `bilder/halle-${k}-${z}.webp`, ruhig);
  for (const k of [knopf, einer]) { k.addEventListener('pointerenter', () => raum.naehe(true)); k.addEventListener('pointerleave', () => raum.naehe(false)); k.addEventListener('focus', () => raum.naehe(true)); k.addEventListener('blur', () => raum.naehe(false)); }
  // Das Tor soll über dem Text stehen, egal wie hoch das Fenster und wie groß die Schrift ist
  const rahmen = buehne.querySelector('.raum'), pult = buehne.querySelector('.pult');
  const richten = () => {
    const B = buehne.clientWidth, S = buehne.clientHeight; if (!B) return;
    const hoch = B / S <= .8, H = Math.max(S, B * (hoch ? 2 : .5625)), schwelle = hoch ? .725 : .814;
    rahmen.style.height = `${H}px`; rahmen.style.top = `${-Math.round(Math.max(0, Math.min(H * (hoch ? .34 : .3), schwelle * H - pult.offsetTop - 24)))}px`;
  };
  richter?.disconnect(); richter = new ResizeObserver(richten); richter.observe(buehne); richter.observe(pult);
}
let offenerHof, richter;
/** Hält die Zeichnung an, sobald die Halle nicht mehr zu sehen ist. */
export function halleVerlassen() { offenerHof?.stop(); offenerHof = null; }

/** Auswählen heißt nicht schauen. Deshalb eine leise Frage statt einer Annahme. */
function frage(n) {
  const box = h('div', { class: 'nachfrage', role: 'group', 'aria-label': `Was wurde aus ${n.titel}?` });
  const sag = (d, text, dank) => h('button', { class: 'text', onclick: versuch(async () => { await api('werke/' + n.id, 'PATCH', d); await auffrischen(); box.replaceChildren(h('span', {}, dank)); }) }, text);
  box.append(h('span', {}, `Was wurde aus „${n.titel}“?`), sag({ zustand: 'fertig' }, 'Fertig', 'Notiert.'), sag({ zustand: 'aktiv' }, 'Angefangen', 'Steht jetzt unter Mittendrin.'), sag({ gewaehlt: null }, 'Doch nicht', 'Kein Problem.'));
  return box;
}

const ROLLE = { favorit: 'Mein Favorit für dich', alternative: 'Oder lieber das', seitenweg: 'Ein Seitenweg' };

function ergebnis(ort, r, eine) {
  halleVerlassen();
  r.vorschlaege.forEach(v => gezeigt.add(v.werk_id));
  const liste = h('div', { class: `drei z${r.vorschlaege.length}` }, r.vorschlaege.map(v => karte(v)));
  const seite = h('section', { class: 'vorschlaege' },
    h('div', { class: 'vkopf' }, h('h1', { tabindex: '-1' }, !r.vorschlaege.length ? 'Gerade passt nichts' : eine ? 'Entschieden' : r.vorschlaege.length === 1 ? 'Ein Titel passt heute' : 'Das passt heute'),
      h('button', { class: 'text', onclick: () => { halle(ort); scrollTo(0, 0); } }, 'Zurück zur Halle')),
    r.vorschlaege.length ? liste : leer(r),
    h('div', { class: 'vfuss' },
      r.vorschlaege.length > 0 && h('button', { class: 'stein', onclick: versuch(async () => {
        const n = await api('empfehlen', 'POST', { lage, eine, ohne: [...gezeigt] });
        if (!n.vorschlaege.length) { gezeigt.clear(); melden('Das war alles, was heute passt. Ab jetzt beginnt die Auswahl wieder von vorn.'); return; }
        ergebnis(ort, n, eine); scrollTo(0, 0);
      }) }, eine ? 'Anders entscheiden' : 'Drei andere zeigen'),
      r.zurueckgestellt.length > 0 && zurueckgestellt(r)));
  ort.replaceChildren(seite);
  seite.querySelector('h1').focus({ preventScroll: true }); scrollTo(0, 0);

  function karte(v) {
    const w = v.werk, t = v.text, a = w.angebote.find(x => x.url) || w.angebote[0];
    const k = h('article', { class: `karte ${v.rolle}` });
    const geben = (art, text) => versuch(async () => {
      const { id } = await api('rueckmeldung', 'POST', { werk_id: w.id, art, lage });
      const zurueck = async () => { await api('rueckmeldung/' + id, 'DELETE'); neu.isConnected ? neu.replaceWith(k) : melden('Zurückgenommen.'); };
      let neu = h('div', { class: 'karte weg' }, h('p', {}, text));
      k.replaceWith(neu); melden(text, { zurueck });
      if (art !== 'angenommen' && !eine) {
        const n = await api('empfehlen', 'POST', { lage, eine: true, ohne: [...gezeigt] });
        if (n.vorschlaege[0] && neu.isConnected) { gezeigt.add(n.vorschlaege[0].werk_id); const nk = karte({ ...n.vorschlaege[0], rolle: v.rolle === 'favorit' ? 'favorit' : 'alternative' }); neu.replaceWith(nk); neu = nk; }
      }
    });
    const schirm = ['film', 'serie', 'anime'].includes(w.art);
    const spruch = { film: 'Den schaue ich', serie: 'Die schaue ich', anime: 'Den schaue ich', buch: 'Das lese ich', manga: 'Den lese ich', spiel: 'Das spiele ich', musik: 'Das höre ich' }[w.art];
    k.append(h('a', { class: 'zumbild', href: '#/werk/' + w.id, 'aria-label': `Mehr zu ${w.titel}` }, stele(w)),
      h('div', { class: 'worte' },
        h('div', { class: 'kopfworte' }, h('p', { class: 'rolle' }, eine ? 'Heute gibt es das' : ROLLE[v.rolle]), h('h2', {}, h('a', { href: '#/werk/' + w.id }, w.titel)), h('p', { class: 'meta' }, meta(w))),
        t.satz && h('p', { class: 'satz' }, t.satz), h('p', {}, t.jetzt), h('p', {}, t.du),
        t.huerden.length > 0 && h('p', { class: 'huerde' }, t.huerden.join(' ')),
        h('div', { class: 'taten' },
          h('button', { class: 'haupt', onclick: geben('angenommen', `Viel Freude mit „${w.titel}“. Wie es war, frage ich beim nächsten Mal.`) }, spruch),
          a && (a.url ? extern(a.url, `Bei ${a.anbieter} öffnen`, 'stein') : h('span', { class: 'meta' }, `Zuletzt bei ${a.anbieter}`))),
        h('div', { class: 'nein', role: 'group', 'aria-label': 'Passt nicht' },
          h('button', { class: 'text', onclick: geben('heute_nicht', `„${w.titel}“ kommt morgen wieder in Frage.`) }, 'Heute nicht'),
          schirm && h('button', { class: 'text', onclick: geben('untertitel_spaeter', `„${w.titel}“ wartet auf einen wachen Abend mit Untertiteln.`) }, 'Lieber mit Untertiteln, später'),
          h('button', { class: 'text', onclick: geben('schon_gesehen', `„${w.titel}“ ist abgehakt.`) }, schirm ? 'Schon gesehen' : 'Kenne ich schon'),
          h('button', { class: 'text', onclick: geben('uninteressant', `„${w.titel}“ kommt nicht mehr vor.`) }, 'Interessiert mich grundsätzlich nicht')),
        h('details', {}, h('summary', {}, 'Wie diese Wahl zustande kam'), rechnung(v.punkte))));
    return k;
  }
}

const TEIL = { situation: 'Passt zu deiner Lage', geschmack: 'Passt zu deinem Geschmack', watchlist: 'Steht auf der Watchlist', optik: 'Visuelle Qualität', mittendrin: 'Schon angefangen', verfuegbar: 'Verfügbarkeit', absetzung: 'Abgesetzt mit offenen Fäden', wiederholung: 'Kürzlich schon vorgeschlagen', wenig_bekannt: 'Nur Genres bekannt', ton_unbestaetigt: 'Deutsche Tonspur nicht bestätigt' };
const MAX = { situation: .42, geschmack: .28, watchlist: .1, optik: .08, mittendrin: .06, verfuegbar: .04 };
export function rechnung(p) {
  return h('dl', { class: 'rechnung' }, Object.entries(p.teile).map(([k, v]) => [h('dt', {}, TEIL[k]), h('dd', {}, h('span', { class: 'mass', style: `--v:${v / MAX[k]};--b:${MAX[k] / .42}` }), `${Math.round(v * 100)} von ${Math.round(MAX[k] * 100)}`)]),
    Object.entries(p.abzug).map(([k, v]) => [h('dt', {}, TEIL[k]), h('dd', {}, `${Math.round(v * 100)}`.replace('-', '−'))]),
    h('dt', {}, 'Tägliche Abwechslung'), h('dd', {}, (p.abwechslung * 100).toFixed(1).replace('.', ',').replace('-', '−')));
}

function leer(r) {
  const a = r.ausgeklammert, t = [];
  if (a.zu_lang) t.push('Die meisten Titel sind zu lang für die Zeit, die du hast.');
  if (a.ton_unbekannt || a.ton_nein) t.push('Bei einigen fehlt eine bestätigte deutsche Tonspur.');
  if (a.kenntnis_offen) t.push('Bei einigen ist offen, ob du sie schon kennst.');
  if (a.schon_gezeigt) t.push('Einen Teil hast du heute schon gesehen.');
  return h('div', { class: 'leer' }, h('p', {}, t.join(' ') || 'Für diese Kombination ist nichts in der Bibliothek.'), h('button', { class: 'haupt', onclick: () => { gezeigt.clear(); lage.zeit = null; lage.arten = []; lage.wirkung = null; location.hash = '#/'; dispatchEvent(new Event('hashchange')); } }, 'Zeit und Wünsche zurücksetzen'));
}
function zurueckgestellt(r) {
  return h('details', { class: 'zurueck' }, h('summary', {}, `${r.zurueckgestellt.length} Titel deiner Watchlist warten auf einen wachen Abend`),
    h('p', {}, 'Ihre deutsche Tonspur ist nicht bestätigt. Wenn du es weißt, sag es kurz, dann kommen sie auch an müden Abenden vor.'),
    h('ul', {}, r.zurueckgestellt.map(z => { const li = h('li', {}, h('a', { href: '#/werk/' + z.werk_id }, z.titel), h('button', { class: 'text', onclick: versuch(async () => { await api('werke/' + z.werk_id, 'PATCH', { ton_de: 'ja', mit_untertiteln: false }); li.replaceChildren(`${z.titel}: Deutsch bestätigt.`); }) }, 'Gibt es auf Deutsch')); return li; })));
}
export const halleZuruecksetzen = async () => { lage = null; gezeigt.clear(); await auffrischen(); };
