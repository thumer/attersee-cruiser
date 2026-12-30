// Schwanenfamilie vor dem Badeplatz: Mutter voraus, fuenf Junge dahinter, der Vater als Letzter. Weicht Booten und Schwimmern aus, gruendelt, schaut herum.
// Modell data/schwaene.bin aus pc/werkzeug/schwan.py (Zweig hyperreal, Umgebung LEICHT); Verhalten wie im PC-Spiel (spiel/schwan.blood)
import * as THREE from 'three';
const N = 7, KN = 18, BR = 37, sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x-a)/(b-a))); return t*t*(3-2*t); }, winkel = a => Math.atan2(Math.sin(a), Math.cos(a)), MITTE = [-2821.5, 3357.1];
/** Runde vor der Kiesbucht: am Ufer entlang und weiter draussen zurueck */
const weg = s => { const a = 13*Math.cos(s)+2*Math.sin(s*2+1), q = 11.6+3.6*Math.sin(s)+.7*Math.sin(s*3); return [-2811-.4216*a-.9068*q, 3362+.9068*a-.4216*q]; };
export class Schwaene {
  constructor(welt, flotte, [k, o]) {
    this.w = welt; this.k = k; const r = Math.random; this.weg = .7;
    this.v = Array.from({ length: N }, (_, i) => { const [x, z] = weg(.62-.075*i), alt = i === 0 || i === N-1; return { alt, zeile: i, x: x+(r()-.5)*.5, z: z+(r()-.5)*.5, th: 2, v: 0, g: i === 0 ? .93 : alt ? 1.03 : .9+.18*r(), p: r()*40, tritt: 0, tauch: -1, warte: 5+r()*16, blick: 0, ziel: 0, um: 0, roll: 0 }; });
    // Halslinie in Ruhe und beim Gruendeln: Winkel und Laenge der Glieder
    const teil = P => { const w = [], l = []; for (let i = 0; i < P.length-1; i++) { const x = P[i+1][0]-P[i][0], y = P[i+1][1]-P[i][1]; let a = Math.atan2(y, x); if (i) a = w[i-1]+winkel(a-w[i-1]); w.push(a); l.push(Math.hypot(x, y)); } return [w, l]; }; [this.wa, this.la] = teil(k.hp); [this.wb, this.lb] = teil(k.zp);
    const D = this.D = new Float32Array(BR*N*4), T = this.T = new THREE.DataTexture(D, BR, N, THREE.RGBAFormat, THREE.FloatType); T.needsUpdate = true; const uKn = { value: T };
    const haut = `uniform highp sampler2D uKn; attribute vec2 aJ, aW; attribute float aZ, aS;
      void haut(out vec3 P, out vec3 N){ int z = int(aZ+.5); float g_ = texelFetch(uKn, ivec2(36, z), 0).x; vec4 r = vec4(0.), d = vec4(0.), r0 = vec4(0.); for (int k = 0; k < 2; k++) { float g = aW[k]; if (g < .002) continue; int b = int(aJ[k]+.5)*2; vec4 q = texelFetch(uKn, ivec2(b, z), 0); if (k == 0) r0 = q; else if (dot(q, r0) < 0.) g = -g; r += q*g; d += texelFetch(uKn, ivec2(b+1, z), 0)*g; } float l = 1./length(r); r *= l; d *= l;
        vec3 p = position/8000.*g_, n = normalize(normal); P = p+2.*cross(r.xyz, cross(r.xyz, p)+r.w*p)+2.*(r.w*d.xyz-d.w*r.xyz+cross(r.xyz, d.xyz)); N = n+2.*cross(r.xyz, cross(r.xyz, n)+r.w*n); }`;
    const m = flotte.mat({ name: 'gefieder', color: new THREE.Color(1, 1, 1), roughness: .6, metalness: 0 }, true), alt = m.onBeforeCompile; m.side = THREE.DoubleSide;
    m.onBeforeCompile = s => { alt(s); s.uniforms.uKn = uKn; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n'+haut+'\nattribute vec3 aC; flat varying float vSt; varying vec3 vC;').replace('#include <beginnormal_vertex>', 'vec3 hP, hN; haut(hP, hN); vSt = aS; vC = aC; vec3 objectNormal = hN;').replace('#include <begin_vertex>', 'vec3 transformed = hP;').replace('vOP = position; vON = normal;', 'vOP = position/8000.; vON = normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nflat varying float vSt; varying vec3 vC;').replace('#include <color_fragment>', 'float fl_ = texture2D(uRausch, vOP.xz*vec2(7., 41.)+vOP.y*vec2(9., 23.)).a; diffuseColor.rgb *= vC*vC; if (vSt > 10.) diffuseColor.rgb *= vC.g > .6 ? .74+.24*fl_ : .84+.40*fl_;\n#include <color_fragment>').replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = vSt > 10. ? .85 : vSt < 3.5 ? .08 : .38;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);')
        .replace('#include <opaque_fragment>', '#include <opaque_fragment>\nif (vSt > 10.) { float nl_ = dot(normal, normalize((viewMatrix*vec4(uSonne, 0.)).xyz)); gl_FragColor.rgb += diffuseColor.rgb*vec3(.08, .075, .06)*uSonnenfarbe*smoothstep(-.6, .1, nl_)*(1.-smoothstep(.1, .7, nl_)); }'); }; m.customProgramCacheKey = () => 'schwan';
    const md = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); md.onBeforeCompile = s => { s.uniforms.uKn = uKn; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n'+haut).replace('#include <begin_vertex>', 'vec3 hN, transformed; haut(transformed, hN);'); }; md.customProgramCacheKey = () => 'schwan_t';
    // Altvoegel und Junge je ein Aufruf; am Handy spiegelt sich nur die grobe Fassung
    this.G = new THREE.Group(); this.G.position.set(MITTE[0], 0, MITTE[1]); const a = (x, g, no) => new THREE.BufferAttribute(x, g, no); this.netze = [0, 1].map(t => { const x = `v${t}_`, n = o[x+'s'].length, auf = q => { const P = new q.constructor(n*4); for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) P[i*4+j] = q[i*3+j]; return P; }, z = this.v.filter(b => b.alt === !t).map(b => b.zeile), iz = new THREE.InstancedBufferAttribute(new Float32Array(z), 1);
      const A = { position: a(auf(o[x+'p']), 4), normal: a(auf(o[x+'n']), 4, true), aC: a(auf(o[x+'c']), 4, true), aJ: a(o[x+'j'], 2), aW: a(o[x+'w'], 2, true), aS: a(o[x+'s'], 1), aZ: iz }, geo = i => { const g = new THREE.InstancedBufferGeometry(); g.instanceCount = z.length; for (const q in A) g.setAttribute(q, A[q]); g.setIndex(a(o[x+i], 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 24); return g; }, nah = geo('i'), fern = geo('f');
      const q = new THREE.Mesh(nah, m), s = welt.mobil ? new THREE.Mesh(fern, m) : null; q.customDepthMaterial = md; q.receiveShadow = true; this.G.add(q); if (s) { q.layers.set(3); s.layers.set(4); this.G.add(s); } return { q, s, nah, fern }; });
    welt.scene.add(this.G); this.G.updateMatrixWorld(true);
  }
  /** ein Schritt: jeder folgt seinem Vordermann, alle meiden Boot, Schwimmer und einander */
  schritt(dt, T, hindernis, B) {
    const V = this.v, [gx, gz] = weg(this.weg), r = Math.random; if (Math.hypot(gx-V[0].x, gz-V[0].z) < 2.2) this.weg += dt*.034;
    for (let i = 0; i < N; i++) {
      const b = V[i]; let tx = gx, tz = gz; if (i) { const a = V[i-1], ab = a.alt ? .95 : b.alt ? 1.15 : .5, se = .24*Math.sin(T*.13+b.p); tx = a.x-Math.cos(a.th)*ab-Math.sin(a.th)*se; tz = a.z+Math.sin(a.th)*ab-Math.cos(a.th)*se; }
      const dx = tx-b.x, dz = tz-b.z, d = Math.hypot(dx, dz); let soll = Math.min(.62, d*(i ? .75 : .22)), hx = dx/Math.max(d, .01), hz = dz/Math.max(d, .01), nah = 0;
      for (const [x, z, r0, r1] of hindernis) { const ex = b.x-x, ez = b.z-z, e = Math.hypot(ex, ez), n = Math.max(0, 1-(e-r0)/r1); if (n > 0) { const w = Math.min(n*2.4, 3); hx += ex/Math.max(e, .1)*w; hz += ez/Math.max(e, .1)*w; soll = Math.max(soll, Math.min(1.5, n*1.9)); nah = Math.max(nah, n); } }
      for (let j = 0; j < N; j++) if (j !== i) { const c = V[j], qx = b.x-c.x, qz = b.z-c.z, q = Math.hypot(qx, qz), R = b.alt || c.alt ? .72 : .4; if (q < R) { const w = (R-q)/R*2.2; hx += qx/Math.max(q, .02)*w; hz += qz/Math.max(q, .02)*w; } }
      // Gruendeln: der Altvogel steckt fuer ein paar Sekunden den Hals ins Wasser
      b.warte -= dt; if (b.tauch >= 0) { b.tauch += dt; soll *= .15; if (b.tauch > 7) { b.tauch = -1; b.warte = 12+20*r(); } else if (nah > .1 && b.tauch < 5.4) { b.tauch = b.tauch < 1.8 ? 7-1.6*sm(0, 1.8, b.tauch) : 5.4; } } else if (b.alt && b.warte < 0 && nah === 0 && Math.abs(b.blick) < .06) b.tauch = 0;
      // Kopf: ruhig, dann ein rascher Blick zur Seite
      if ((b.um -= dt) < 0) { b.um = 1.4+3.6*r(); b.ziel = (r()-.5)*(r() < .4 ? 1.9 : .5); } if (b.alt && (b.warte < 1.2 || b.tauch >= 0)) b.ziel = 0; b.blick += (b.ziel-b.blick)*(1-Math.exp(-dt*4.5));
      if (soll > .06) { const dr = winkel(Math.atan2(-hz, hx)-b.th), g = Math.max(-1.1, Math.min(1.1, dr*1.6))*Math.min(1, .35+b.v*2); b.th += g*dt; b.roll += (g*.05-b.roll)*(1-Math.exp(-dt*3)); soll *= Math.max(.25, Math.cos(Math.min(1.5, Math.abs(dr)))); }
      b.v += (soll-b.v)*(1-Math.exp(-dt*1.3)); const X = b.x+Math.cos(b.th)*b.v*dt, Z = b.z-Math.sin(b.th)*b.v*dt; if (this.w.hoehe(X, Z) < -.12) { b.x = X; b.z = Z; } else b.v *= .9;
      b.tritt += dt*(1.1+b.v*9)*(b.alt ? 1 : 1.8)*Math.min(1, b.v*6);
    }
    // niemand schwimmt durch den anderen oder durch den Rumpf: sanft auseinander, das Boot schiebt sie zur Seite
    const frei = (b, x, z) => { if (this.w.hoehe(x, z) < -.12) { b.x = x; b.z = z; } }, k = Math.min(1, dt*8);
    for (let i = 0; i < N; i++) for (let j = 0; j < i; j++) { const a = V[i], b = V[j], R = a.alt && b.alt ? .85 : a.alt || b.alt ? .55 : .34, x = a.x-b.x, z = a.z-b.z, q = Math.max(.01, Math.hypot(x, z)); if (q < R) { const s = (R-q)/q*.5*k, ga = a.alt ? .4 : 1, gb = b.alt ? .4 : 1; frei(a, a.x+x*s*ga, a.z+z*s*ga); frei(b, b.x-x*s*gb, b.z-z*s*gb); } }
    const c = Math.cos(B.th), s = Math.sin(B.th), hl = (B.L || 6.1)/2+.45, hb = (B.B || 2.3)/2+.45; for (const b of V) { const x = b.x-B.x, z = b.z-B.z, f = x*c-z*s, q = x*s+z*c; if (Math.abs(f) < hl && Math.abs(q) < hb) { const d = (Math.sign(q) || 1)*Math.min(hb-Math.abs(q), dt*6); frei(b, b.x+s*d, b.z+c*d); b.v = Math.max(b.v, .8); } }
  }
  /** Knochen j von Vogel b: Drehung q und Ort t (im Vogel, schon vergroessert) hinter die Lage W, O gesetzt */
  setze(b, j, q, t) { const { W, O, D } = this, r = mal(W, q), d = dreh(W, t), x = d[0]+O[0], y = d[1]+O[1], z = d[2]+O[2], o = (b.zeile*BR+j*2)*4; D[o] = r[0]; D[o+1] = r[1]; D[o+2] = r[2]; D[o+3] = r[3]; D[o+4] = .5*(x*r[3]+y*r[2]-z*r[1]); D[o+5] = .5*(y*r[3]+z*r[0]-x*r[2]); D[o+6] = .5*(z*r[3]+x*r[1]-y*r[0]); D[o+7] = -.5*(x*r[0]+y*r[1]+z*r[2]); }
  lage(b, T, see) {
    const l = b.alt ? .3 : .13, c = Math.cos(b.th), s = Math.sin(b.th), H = (x, z) => see.hoehe(x, z, T), h0 = H(b.x+c*l, b.z-s*l), h1 = H(b.x-c*l, b.z+s*l), h2 = H(b.x+s*l*.6, b.z+c*l*.6), h3 = H(b.x-s*l*.6, b.z-c*l*.6), g = b.g, tief = b.tauch >= 0 ? sm(0, 1.8, b.tauch)*(1-sm(5.4, 7, b.tauch)) : 0;
    const nick = Math.atan2(h0-h1, 2*l)*.8+.012*Math.sin(b.tritt*2)*Math.min(1, b.v*3)-.09*tief, roll = -Math.atan2(h2-h3, 1.2*l)*.6+b.roll+.015*Math.sin(T*1.3+b.p); this.W = mal(mal(dy(b.th), dz_(nick)), [Math.sin(roll/2), 0, 0, Math.cos(roll/2)]); this.O = [b.x-MITTE[0], (h0+h1)*.5-(b.alt ? .032 : .010)*g+.004*Math.sin(T*1.7+b.p), b.z-MITTE[1]]; this.D[(b.zeile*BR+36)*4] = g; this.setze(b, 0, [0, 0, 0, 1], [0, 0, 0]);
    // Drehung q um den Punkt a, danach nach e verschoben
    const um = (j, q, a, e) => { const d = dreh(q, a); this.setze(b, j, q, [(e[0]-d[0])*g, (e[1]-d[1])*g, (e[2]-d[2])*g]); };
    if (!b.alt) { const a = [this.k.jd, 0, 0]; um(3, mal(dy(b.blick*.8), dz_(.05*Math.sin(T*2.3+b.p))), a, a); return; }
    for (const [j, se] of [[1, -1], [2, 1]]) { const a = [-.1, -.045, .085*se]; um(j, dz_(.62*Math.sin(b.tritt+(se > 0 ? Math.PI : 0))-.25), a, [-.1, -.045, .058*se]); }
    let x = this.k.hp[0][0], y = this.k.hp[0][1]; const w0 = .05*Math.sin(T*1.9+b.p)*tief, Q0 = dy(w0); for (let i = 0; i < 15; i++) { let u = Math.max(0, Math.min(1, tief*1.35-.35*(1-i/14))); u = u*u*(3-2*u); const w = this.wa[i]*(1-u)+this.wb[i]*u, len = this.la[i]*(1-tief)+this.lb[i]*tief, [ax, ay] = this.k.hp[i], q = dz_(w-this.wa[i]), bl = b.blick*sm(1.5, 7, i), B = mal(Q0, dy(bl)), px = .302*(1-tief)+x*tief, e = dreh(dy(bl), [x-px, y, 0]); e[0] += px; um(3+i, mal(B, q), [ax, ay, 0], dreh(Q0, e)); x += Math.cos(w)*len; y += Math.sin(w)*len; }
  }
  update(dt, T, C, see, B, gaeste) {
    const mob = this.w.mobil, d = Math.hypot(C.x-MITTE[0], C.y, C.z-MITTE[1]); if (!(this.G.visible = d < (mob ? 380 : 700))) return; const nah = d < (mob ? 24 : 70); for (const n of this.netze) { n.q.geometry = nah ? n.nah : n.fern; n.q.castShadow = !mob && d < 40; if (n.s) n.s.visible = d < 120; }
    this.dt = (this.dt || 0)+dt; this.takt = (this.takt || 0)+1; if (this.da && d > (mob ? 40 : 120) && this.takt%2) return; this.da = 1; const db = Math.min(.1, this.dt), h = [[B.x, B.z, 3.2, 5.5]]; this.dt = 0; for (const g of gaeste || []) if (g.imWasser) h.push([g.imWasser[0], g.imWasser[1], .9, 1.5]); this.schritt(db, T, h, B); for (const b of this.v) this.lage(b, T, see); this.T.needsUpdate = true;
  }
}
const dy = a => [0, Math.sin(a/2), 0, Math.cos(a/2)], dz_ = a => [0, 0, Math.sin(a/2), Math.cos(a/2)];
const mal = (a, b) => [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1], a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0], a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3], a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const dreh = (q, v) => { const [x, y, z, w] = q, a = y*v[2]-z*v[1]+w*v[0], b = z*v[0]-x*v[2]+w*v[1], c = x*v[1]-y*v[0]+w*v[2]; return [v[0]+2*(y*c-z*b), v[1]+2*(z*a-x*c), v[2]+2*(x*b-y*a)]; };
