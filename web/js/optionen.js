import { api, auffrischen, datum, dialog, extern, h, melden, versuch, wahl, zustand } from './kern.js';
import { aufgabe } from './aufgabe.js';
import { halleZuruecksetzen } from './halle.js';

const SPRACHE = [['de', 'Deutsch'], ['en', 'Englisch'], ['fr', 'Französisch'], ['ar', 'Arabisch'], ['tr', 'Türkisch'], ['es', 'Spanisch'], ['ja', 'Japanisch'], ['ko', 'Koreanisch']];

export async function optionen(ort) {
  const fern = zustand.start.fern;
  let e = await api('einstellungen');
  const setzen = versuch(async d => { e = await api('einstellungen', 'PATCH', d); await auffrischen(); });
  const fortschritt = h('div', { role: 'status' });
  const quellen = h('ul', { class: 'quellen' });
  const qmalen = () => quellen.replaceChildren(...e.quellen.map(q => {
    const an = e.quellen_erlaubt.includes(q.schluessel);
    return h('li', {}, h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: an, onchange: async ev => { await setzen({ quellen_erlaubt: ev.target.checked ? [...e.quellen_erlaubt, q.schluessel] : e.quellen_erlaubt.filter(x => x !== q.schluessel) }); qmalen(); } }), h('strong', {}, q.name)),
      h('p', {}, q.hinweis), h('p', { class: 'meta' }, q.lizenz, '. ', extern(q.url, 'Zur Quelle')),
      q.braucht_schluessel && an && !fern && (e.tmdb_hinterlegt ? h('p', {}, 'Schlüssel ist hinterlegt. ', h('button', { class: 'text', onclick: async () => { await setzen({ tmdb_schluessel: null }); qmalen(); } }, 'Entfernen'))
        : h('form', { class: 'filter', onsubmit: async ev => { ev.preventDefault(); await setzen({ tmdb_schluessel: ev.target.k.value.trim() }); qmalen(); } }, h('input', { name: 'k', type: 'password', autocomplete: 'off', placeholder: 'Zugangsschlüssel', 'aria-label': 'TMDB-Zugangsschlüssel', required: true }), h('button', { class: 'stein' }, 'Speichern'), extern('https://www.themoviedb.org/settings/api', 'Kostenlos anfordern', 'text'))));
  }));
  qmalen();
  const handy = h('div'), sich = h('div'), korb = h('div');
  const kmalen = async () => { const l = await api('papierkorb'); korb.replaceChildren(l.length ? h('ul', { class: 'sicherungen' }, l.map(w => h('li', {}, h('span', {}, w.titel, h('span', { class: 'meta' }, [zustand.start.arten[w.art], w.jahr].filter(Boolean).join(', '))), h('button', { class: 'text', onclick: versuch(async () => { await api('papierkorb/' + w.id, 'POST', {}); melden(`„${w.titel}“ ist wieder da.`); kmalen(); }) }, 'Zurückholen')))) : h('p', { class: 'meta' }, 'Leer.')); };
  kmalen();
  const smalen = async () => { const l = await api('sicherungen'); sich.replaceChildren(h('ul', { class: 'sicherungen' }, l.slice(0, 12).map(s => h('li', {}, h('span', {}, `${datum(s.am)}, ${s.am.slice(11, 16)} Uhr`, h('span', { class: 'meta' }, { auto: 'automatisch', hand: 'von dir angelegt', vorher: 'vor einer Wiederherstellung', migration: 'vor einer Umstellung, bleibt immer' }[s.anlass])),
    !fern && h('button', { class: 'text', onclick: () => { const d = dialog('Diesen Stand wiederherstellen?', h('p', {}, `Alles wird auf den ${datum(s.am)}, ${s.am.slice(11, 16)} Uhr zurückgesetzt. Der jetzige Stand wird vorher gesichert, du kannst also zurück.`), h('div', { class: 'taten' }, h('button', { class: 'haupt', onclick: versuch(async () => { await api(`sicherungen/${s.name}/zurueck`, 'POST', {}); d.close(); await halleZuruecksetzen(); melden('Wiederhergestellt.'); optionen(ort); }) }, 'Wiederherstellen'), h('button', { class: 'text', onclick: () => d.close() }, 'Abbrechen'))); } }, 'Wiederherstellen'))))); };
  smalen();
  const hmalen = async () => {
    const s = await api('handy');
    handy.replaceChildren(h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: s.an, onchange: versuch(async ev => { const ziel = ev.target.checked; try { await api('handy', 'POST', { an: ziel }); } finally { hmalen(); } }) }), h('strong', {}, 'Im Heimnetz erreichbar machen')),
      s.an && h('button', { class: 'stein', onclick: versuch(async () => { const k = await api('handy/code', 'POST', {}); dialog('Mit dem Handy scannen', h('img', { class: 'qr', src: k.qr, alt: 'QR-Code zum Koppeln' }), h('p', {}, 'Handy und PC müssen im selben WLAN sein. Der Code gilt zehn Minuten und nur einmal.'), h('p', { class: 'meta link' }, k.link)); }) }, 'Handy koppeln'),
      s.geraete.length > 0 && h('ul', { class: 'sicherungen' }, s.geraete.map(g => h('li', {}, `${g.name}, seit ${datum(g.seit)}`, h('button', { class: 'text', onclick: versuch(async () => { await api('handy/' + g.id, 'DELETE'); hmalen(); }) }, 'Entfernen')))));
  };
  if (!fern && !zustand.start.app) hmalen();
  const app = zustand.start.app, netz = h('div', { class: 'abgleich' });
  const wann = s => s ? `zuletzt am ${datum(s)} um ${s.slice(11, 16)} Uhr` : 'noch nie abgeglichen';
  const trennen = g => { const d = dialog('Verbindung trennen?', h('p', {}, 'Beide Geräte behalten ihren Stand. Zum nächsten Abgleich brauchst du einen neuen Code.'), h('div', { class: 'taten' }, h('button', { class: 'haupt', onclick: versuch(async () => { await api('abgleich/' + g.id, 'DELETE'); d.close(); nmalen(); }) }, 'Trennen'), h('button', { class: 'text', onclick: () => d.close() }, 'Abbrechen'))); };
  const abgeglichen = async s => { await auffrischen(); await halleZuruecksetzen(); melden(s.neu ? 'Abgeglichen. Neues vom PC ist da.' : 'Abgeglichen. Beide Geräte sind auf demselben Stand.'); };
  const nmalen = async () => {
    const s = await api('abgleich'), g = s.geraete[0], zeigen = (...k) => netz.replaceChildren(h('div', {}, k));
    if (!app) return zeigen(h('button', { class: 'stein', onclick: versuch(async () => {
      const c = await api('abgleich/code', 'POST', {}), vorher = s.geraete.map(x => x.id);
      const d = dialog('Handy-App koppeln', h('p', {}, 'Öffne Alexandria auf dem Handy, geh zu Optionen und tippe diesen Code ein:'), h('p', { class: 'code' }, c.code), h('p', { class: 'meta' }, `Gilt ${c.minuten} Minuten und nur einmal. Beide Geräte müssen im selben WLAN sein. Fragt Windows nach der Firewall, erlaube private Netzwerke.`));
      const uhr = setInterval(async () => { if (!d.isConnected) return clearInterval(uhr); const n = await api('abgleich').catch(() => null); if (n?.geraete.some(x => !vorher.includes(x.id))) { clearInterval(uhr); d.close(); melden('Dein Handy ist gekoppelt.'); nmalen(); } }, 2000);
    }) }, 'Handy-App koppeln'), g && h('ul', { class: 'sicherungen' }, s.geraete.map(x => h('li', {}, h('span', {}, x.name, h('span', { class: 'meta' }, wann(x.zuletzt))), h('button', { class: 'text', onclick: () => trennen(x) }, 'Entfernen')))));
    if (g) return zeigen(h('p', {}, h('strong', {}, `Verbunden mit ${g.name}`), h('span', { class: 'meta' }, ` ${wann(g.zuletzt)}`)), s.fehler && h('p', { class: 'huerde' }, s.fehler),
      h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: async ev => { const k = ev.target; k.disabled = true; k.textContent = 'Gleiche ab …'; try { await abgeglichen(await api('abgleich', 'POST', {})); } catch (f) { melden(f.message, { fehler: true }); } nmalen(); } }, 'Jetzt abgleichen'), h('button', { class: 'text', onclick: () => trennen(g) }, 'Trennen')));
    zeigen(h('form', { class: 'koppeln', onsubmit: async ev => {
      ev.preventDefault(); const f = ev.target, k = f.querySelector('button'); k.disabled = true; k.textContent = 'Suche deinen PC …';
      try { await abgeglichen(await api('abgleich/koppeln', 'POST', { code: f.code.value, adresse: f.adresse.value, name: navigator.userAgent.match(/Android[^;]*; ([^;)]+?)(?: Build|\))/)?.[1]?.slice(0, 60) || 'Handy' })); optionen(ort); } catch (e2) { melden(e2.message, { fehler: true }); k.disabled = false; k.textContent = 'Koppeln'; }
    } }, h('label', {}, 'Code vom PC', h('input', { name: 'code', required: true, autocomplete: 'off', autocapitalize: 'characters', spellcheck: 'false', maxlength: '24', placeholder: 'XXXX-XXXX-XXXX-XXXX' })),
      h('details', {}, h('summary', {}, 'PC wird nicht gefunden?'), h('label', {}, 'Adresse des PCs', h('input', { name: 'adresse', autocomplete: 'off', inputmode: 'decimal', placeholder: 'zum Beispiel 192.168.1.20' })), h('p', { class: 'meta' }, 'Sie steht am PC in Windows unter Einstellungen, Netzwerk, Eigenschaften bei „IPv4-Adresse“.')), h('button', { class: 'haupt' }, 'Koppeln')));
  };
  if (!fern) nmalen();
  const importieren = versuch(async ev => {
    const f = ev.target.files[0]; ev.target.value = ''; if (!f) return;
    let p; try { p = JSON.parse(await f.text()); } catch { throw new Error('Die Datei ist kein lesbarer Export.'); }
    const d = dialog('Import übernehmen?', h('p', {}, `Der ganze Bestand wird durch „${f.name}“ ersetzt (${p?.daten?.werk?.length ?? 0} Titel). Der jetzige Stand wird vorher gesichert.`), h('div', { class: 'taten' }, h('button', { class: 'haupt', onclick: versuch(async () => { const r = await api('import', 'POST', p); d.close(); await halleZuruecksetzen(); melden(`${r.werke} Titel übernommen.`); optionen(ort); }) }, 'Ersetzen'), h('button', { class: 'text', onclick: () => d.close() }, 'Abbrechen')));
  });
  ort.replaceChildren(h('section', { class: 'seite optionen' }, h('h1', {}, 'Optionen'),
    h('h2', {}, 'Deine Anbieter'), h('p', {}, 'Was du abonniert hast. Ohne Auswahl behandelt Alexandria alle gleich.'), wahl('Anbieter', e.anbieter_bekannt.map(a => [a, a]), e.anbieter, v => setzen({ anbieter: v }), true),
    h('h2', {}, 'Sprachen ohne Untertitel'), h('p', {}, 'Welche Sprachen du auch müde oder nebenbei mühelos verstehst.'), wahl('Sprachen', SPRACHE, e.tonsprachen, v => v.length ? setzen({ tonsprachen: v }) : melden('Mindestens eine Sprache muss bleiben.', { fehler: true }), true),
    h('h2', {}, 'Vorschläge'), h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: e.neues_zeigen, onchange: ev => setzen({ neues_zeigen: ev.target.checked }) }), h('strong', {}, 'Einen Seitenweg anbieten')), h('p', {}, 'Der dritte Vorschlag kommt dann bewusst von abseits deiner Liste.'),
    h('h2', {}, 'Bewegung'), h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: e.bewegung, onchange: ev => setzen({ bewegung: ev.target.checked }) }), h('strong', {}, 'Halle beleben')), h('p', {}, 'Licht, Staub und Menschen auf den Brücken. Ausgeschaltet öffnet sich das Tor sofort, und der Akku hält länger. Gilt nur auf diesem Gerät.'),
    h('h2', {}, 'Online-Quellen'), h('p', {}, 'Alles aus, bis du es freigibst. Übertragen werden nur Titel, Datum oder Saison, nie dein Profil, deine Bewertungen oder dein Verlauf. Aus gesuchten Titeln lässt sich aber ablesen, was dich interessiert.'), quellen,
    h('label', { class: 'schalter' }, h('input', { type: 'checkbox', checked: e.automatisch_nachsehen, onchange: ev => setzen({ automatisch_nachsehen: ev.target.checked }) }), h('strong', {}, 'Einmal pro Woche selbst nach Neuem sehen')),
    h('div', { class: 'paare' }, h('button', { class: 'stein', onclick: () => aufgabe('ergaenzen', fortschritt, () => optionen(ort)) }, 'Cover und Angaben jetzt ergänzen')), fortschritt,
    !fern && app && [h('h2', {}, 'Abgleich mit dem PC'), h('p', {}, 'Verschlüsselt und nur in deinem WLAN. Alexandria gleicht beim Öffnen und nach Änderungen von selbst ab, sobald dein PC erreichbar ist. Ohne ihn läuft hier alles weiter. Zum Koppeln am PC unter Optionen „Handy-App koppeln“ wählen.'), netz],
    !fern && !app && [h('h2', {}, 'Handy'), h('p', {}, 'PC und Handy-App halten sich gegenseitig auf dem neuesten Stand, verschlüsselt und nur in deinem WLAN. Alexandria muss dafür am PC laufen.'), netz,
      h('details', {}, h('summary', {}, 'Ohne App: im Browser des Handys öffnen'), h('p', {}, 'Nur als Notlösung, denn diese Verbindung ist nicht verschlüsselt. Nur gekoppelte Geräte kommen hinein.'), handy)],
    h('h2', {}, 'Sicherungen'), h('p', {}, `Jeden Tag automatisch. Sie liegen in ${e.ordner}.`), h('button', { class: 'stein', onclick: versuch(async () => { await api('sicherungen', 'POST', {}); smalen(); melden('Gesichert.'); }) }, 'Jetzt sichern'), sich,
    !fern && [h('h2', {}, 'Export und Import'), h('p', {}, 'Der Export enthält alles außer dem TMDB-Schlüssel, gekoppelten Geräten und Bilddateien.'), h('div', { class: 'paare' }, h('a', { class: 'stein', href: '/api/export', download: '' }, 'Exportieren'), h('label', { class: 'stein datei' }, 'Importieren', h('input', { type: 'file', accept: '.json,application/json', onchange: importieren })))],
    h('h2', {}, 'Papierkorb'), korb,
    h('h2', {}, 'Herkunft'), h('p', { class: 'meta' }, `Alexandria ${zustand.start.version}. This product uses the TMDB API but is not endorsed or certified by TMDB. Streamingdaten über TMDB stammen von JustWatch. Seriendaten von TVmaze (CC BY-SA), Anime und Manga von AniList, Bücher von Open Library, weitere Angaben aus Wikidata (CC0). Schriften: Oxanium und Barlow (SIL OFL).`)));
}
