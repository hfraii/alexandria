// Hintergrundaufgaben: starten, Fortschritt zeigen, anhalten. Und Quellen dort freigeben, wo man sie braucht.
import { api, auffrischen, h, melden, versuch, zustand } from './kern.js';

const zahl = n => (n || 0).toLocaleString('de-DE');
const FERTIG = {
  entdecken: e => e.neu === 1 ? 'Ein neuer Titel.' : `${zahl(e.neu)} neue Titel.`,
  ergaenzen: e => `${zahl(e.ergaenzt)} Angaben ergänzt, ${zahl(e.ohne_eindeutigen_treffer)} ohne eindeutigen Treffer.`,
  fundus_holen: e => `${zahl(e.werke)} Werke im großen Katalog.${e.offen ? ' Der Rest folgt beim nächsten Mal.' : ''}`,
  fundus_auffrischen: e => `${zahl(e.neu)} neue Werke im großen Katalog.`,
  gespraech: e => e.abgebrochen ? 'Abgebrochen. Der alte Stand bleibt.' : `${zahl(e.gespraech)} Werke im Gespräch.`,
  kommendes: e => `${zahl(e.kommend)} Termine gefunden.`,
  programm: e => `${zahl(e.filme)} Filme in ${zahl(e.kinos)} Spielplänen.`,
};
const LAUF = {
  fundus_holen: a => { const [art, von, bis] = (a.schritt || '').split('|'); return art ? `${zustand.start.arten[art]}, ${von === 'neu' ? 'die neuesten' : `${von} bis ${bis - 1}`}. Bisher ${zahl(a.werke)} Werke. ` : 'Wikidata wird gefragt … '; },
};
export const aufgabe = versuch(async (was, ort, fertig) => { await api('aufgabe/' + was, 'POST', {}); await verfolgen(ort, fertig); });
/** nurWennLaeuft: beim Öffnen einer Seite nur einsteigen, wenn schon etwas läuft. */
export async function verfolgen(ort, fertig, nurWennLaeuft) {
  for (let erstes = true; ; erstes = false) {
    const a = await api('aufgabe');
    if (!a.laeuft) {
      if (erstes && nurWennLaeuft) return;
      await auffrischen();
      melden(a.fehler.length ? a.fehler[0] : (FERTIG[a.was] || (() => 'Fertig.'))(a.ergebnis || {}), { fehler: a.fehler.length > 0 });
      if (ort.isConnected) fertig(); return;
    }
    if (!ort.isConnected) { if (erstes) { await new Promise(r => setTimeout(r, 50)); if (ort.isConnected) continue; } return; }
    ort.replaceChildren(h('p', {}, LAUF[a.was]?.(a) || (a.gesamt ? `${a.fertig} von ${a.gesamt} nachgesehen. Das darf dauern, die Quellen bitten um Pausen. ` : 'Wird vorbereitet … '), h('button', { class: 'text', onclick: () => api('aufgabe', 'DELETE') }, 'Anhalten')), h('progress', { max: a.gesamt || 1, value: a.fertig }));
    await new Promise(r => setTimeout(r, 1200));
  }
}
/** Zustimmung an Ort und Stelle: sagt, was hinausgeht, und fängt erst nach dem Klick an. */
export function freigeben(welche, text, was, ort, fertig) {
  return h('div', { class: 'klaeren' }, h('p', {}, text), h('div', { class: 'paare' }, h('button', { class: 'haupt', onclick: versuch(async () => {
    const e = zustand.start.einstellungen.quellen_erlaubt; await api('einstellungen', 'PATCH', { quellen_erlaubt: [...new Set([...e, ...welche])] }); await auffrischen(); if (was) await aufgabe(was, ort, fertig); else fertig();
  }) }, was ? 'Freigeben und nachsehen' : 'Freigeben'), h('a', { href: '#/optionen' }, 'Alle Quellen ansehen')));
}
