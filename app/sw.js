// Offline-Speicher. tools/build.py setzt DATEIEN = {pfad: pruefsumme}; nach einem Update wird nur geladen, was sich geaendert hat.
// NURPC: grosse Dateien, die nur der PC braucht; das Spiel fordert sie dort nach dem Start per Nachricht an.
const DATEIEN = {/*DATEIEN*/}, NURPC = {/*NURPC*/}, ALLE = { ...DATEIEN, ...NURPC }, C = 'attersee-cruiser', url = p => new URL(p, registration.scope).href, k = p => url(p)+'?h='+ALLE[p];
const lade = async liste => {
  const c = await caches.open(C), offen = []; for (const p in liste) if (!await c.match(k(p))) offen.push(p);
  const holen = async () => { for (let p; (p = offen.shift());) { const r = await fetch(url(p), { cache: 'no-cache' }); if (!r.ok) throw Error(p+' '+r.status); await c.put(k(p), r); } };
  await Promise.all([holen(), holen(), holen()]);
};
self.addEventListener('install', e => e.waitUntil(lade(DATEIEN).then(() => self.skipWaiting())));
self.addEventListener('message', e => { if (e.data === 'pc') e.waitUntil(lade(NURPC)); });
self.addEventListener('activate', e => e.waitUntil((async () => { const c = await caches.open(C), gut = new Set(Object.keys(ALLE).map(k)); for (const r of await c.keys()) if (!gut.has(r.url)) await c.delete(r); await self.clients.claim(); })()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url), s = new URL(registration.scope); if (e.request.method !== 'GET' || u.origin !== s.origin) return;
  let p = decodeURIComponent(u.pathname.slice(s.pathname.length)) || 'index.html'; if (p.startsWith('data/ufer/') && p.endsWith('.webp')) { e.respondWith(caches.open(C+'-ufer').then(async c => await c.match(u.href) || fetch(e.request).then(r => { if (r.ok) c.put(u.href, r.clone()); return r; }))); return; }      // Uferkacheln: beim ersten Vorbeifahren merken
  if (!(p in ALLE)) return;
  e.respondWith(caches.open(C).then(c => c.match(k(p))).then(r => r || fetch(e.request)));
});
