// Hält die Halle am Leben: lädt die zwei Bilder, zeichnet rund 30-mal je Sekunde und öffnet das Tor.
// Nach Micas Entwurf. Ergänzt: Meldung „bereit“, Warten auf das Tor, Sparen auf langsamen Geräten.
import { szene } from './licht.js';

export const TOR = 2.8;      // Sekunden bis ganz offen
export function hof(canvas, quelle, ruhig) {
  const ctx = canvas.getContext('2d'), depot = {}, ende = new AbortController();
  let ziel = 0, wert = 0, t = 0, zuletzt = 0, lauf = 0, nah = 0, licht = 0, form = '', bilder, gen = 0, punkte = 2300000, traege = 0, warten = [];
  const zeichnen = () => { if (bilder) szene(ctx, ...bilder, t, wert, licht, !ruhig); };
  const melden = () => { if (wert === ziel) { warten.forEach(f => f()); warten = []; } };
  function tick(jetzt) {
    lauf = 0;
    if (document.hidden || !bilder || ende.signal.aborted) return;
    const roh = zuletzt ? (jetzt - zuletzt) / 1000 : 0, dt = Math.min(.085, roh);
    if (dt >= 1 / 32 || !zuletzt) {
      zuletzt = jetzt; t += dt;
      wert += Math.sign(ziel - wert) * Math.min(Math.abs(ziel - wert), dt / TOR);
      licht += (nah - licht) * (1 - Math.exp(-7 * dt));
      zeichnen(); melden();
      // Kommt das Gerät über längere Zeit nicht mit, wird gröber gezeichnet statt geruckelt
      traege = Math.max(0, traege + (roh > .2 ? 10 : roh > .05 ? 1 : -1));
      if (traege > 40) { traege = 0; if (punkte > 600000) { punkte *= .55; groesse(); } else if (roh > .2) { ruhig = true; laufen(); return; } }      // reicht auch das nicht, steht das Bild still
    }
    if (!ruhig) lauf = requestAnimationFrame(tick);
  }
  function laufen() {
    cancelAnimationFrame(lauf); zuletzt = 0;
    if (!ruhig) lauf = requestAnimationFrame(tick); else { wert = ziel; licht = 0; zeichnen(); melden(); }
  }
  async function groesse() {
    const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
    const k = w / h <= .8 ? 'hoch' : 'quer', f = Math.min(devicePixelRatio || 1, 2, Math.sqrt(punkte / (w * h)));
    canvas.width = Math.round(w * f); canvas.height = Math.round(h * f);
    if (k === form) { zeichnen(); return; }
    form = k; const nr = ++gen;
    try {
      depot[k] ??= Promise.all(['zu', 'offen'].map(z => new Promise((gut, schlecht) => { const b = new Image(); b.onload = () => gut(b); b.onerror = schlecht; b.src = quelle(k, z); })));
      const paar = await depot[k]; if (nr !== gen) return;
      bilder = paar; zeichnen(); canvas.dispatchEvent(new Event('bereit')); laufen();
    } catch { canvas.dispatchEvent(new Event('bildfehler')); warten.forEach(f => f()); warten = []; }
  }
  const ro = new ResizeObserver(groesse); ro.observe(canvas);
  document.addEventListener('visibilitychange', laufen, { signal: ende.signal });
  return {
    /** Öffnet oder schließt. Erfüllt sich, wenn das Tor steht, ohne Bilder sofort. */
    tor(offen) { ziel = +offen; if (ruhig) laufen(); return new Promise(f => { if (!bilder || wert === ziel) f(); else warten.push(f); }); },
    naehe(v) { nah = +v; },
    stop() { gen++; ende.abort(); ro.disconnect(); cancelAnimationFrame(lauf); warten.forEach(f => f()); warten = []; },
  };
}
