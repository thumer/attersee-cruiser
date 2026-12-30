"""Badeplatz fuer die Webseite packen. Quelle: Ausgabe des PC-Spiels (Zweig hyperreal, WEBPLATZ=platz_roh.bin) und die leichten Badegaeste (pc/werkzeug/badegaeste.py).
   blender -b --factory-startup --python tools/platz.py -- platz_roh.bin badegaeste_leicht.bin
   schreibt app/data/platz.bin und app/data/leute.bin (beide mit zlib verdichtet, gelesen von app/platz.js)"""
import bpy, sys, struct, json, zlib, pathlib, numpy as np
ROH, LEUTE = sys.argv[sys.argv.index('--')+1:][:2]; Z = pathlib.Path(__file__).resolve().parent.parent/'app'/'data'; OX, OZ = -2812, 3368
X0, Z0, NX, NZ = -2836, 3334, 48, 68                                  # Ausschnitt in Metern
d = open(ROH, 'rb').read(); PX, PZ, PN, PD = struct.unpack_from('<iiif', d); o = 16
def feld(t, s):
    global o; n = struct.unpack_from('<i', d, o)[0]; a = np.frombuffer(d, t, n, o+4); o += 4+n*s; return a
ph = feld('<f4', 4).reshape(PN+1, PN+1); pk = feld('u1', 1).reshape(PN+1, PN+1); V = feld('<f4', 4).reshape(-1, 3, 6); S = feld('<f4', 4).reshape(-1, 13); B = feld('<f4', 4).reshape(-1, 6); tx, tz, td, tnx, tnz = struct.unpack_from('<fffii', d, o); o += 20; tr = feld('<f4', 4).reshape(tnz, tnx)
srgb = lambda f: np.where(f <= .04045, f/12.92, ((f+.055)/1.055)**2.4)
teile, daten = {}, b''
def dazu(name, a, **k):
    global daten; b = np.ascontiguousarray(a); daten += b'\0'*(-len(daten) % 4); teile[name] = {'ab': len(daten), 'n': int(b.size), 't': {'int16': 'Int16Array', 'uint8': 'Uint8Array', 'uint16': 'Uint16Array', 'uint32': 'Uint32Array', 'float32': 'Float32Array', 'int8': 'Int8Array'}[b.dtype.name], **k}; daten += b.tobytes()
def netz(P, F, C, anteil, winkel, fest=None):
    """verschweissen, ausduennen, an Kanten ueber winkel Grad aufteilen"""
    me = bpy.data.meshes.new('n'); me.from_pydata(P.tolist(), [], F.tolist()); me.update(); a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f4').ravel()); ob = bpy.data.objects.new('n', me); bpy.context.collection.objects.link(ob)
    if anteil < 1: m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = anteil; m.use_collapse_triangulate = True
    if fest is not None: gr = ob.vertex_groups.new(name='frei'); gr.add(np.flatnonzero(~fest).tolist(), 1, 'REPLACE'); gr.add(np.flatnonzero(fest).tolist(), 0, 'REPLACE'); m.vertex_group = 'frei'; m.vertex_group_factor = 1000
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); m.calc_loop_triangles(); m.shade_smooth(); m.set_sharp_from_angle(angle=np.radians(winkel))
    n = len(m.vertices); p = np.empty(n*3); m.vertices.foreach_get('co', p); p = p.reshape(-1, 3); c = np.empty(n*4); m.color_attributes['c'].data.foreach_get('color', c); c = c.reshape(-1, 4)[:, :3]; L = len(m.loops); vi = np.empty(L, int); m.loops.foreach_get('vertex_index', vi); no = np.empty(L*3); m.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3); t = np.empty(len(m.loop_triangles)*3, int); m.loop_triangles.foreach_get('loops', t)
    q = np.c_[vi, np.round(no*60)].astype(int); _, i, r = np.unique(q, axis=0, return_index=True, return_inverse=True); r = r.ravel(); out = p[vi[i]], no[i], c[vi[i]], r[t].reshape(-1, 3); bpy.data.objects.remove(ob); return out
# 1 Einbauten: Holz, Stein, glatt, Metall
m = (V[:, 0, 4].copy().view('<u4') >> 16); f = V[:, 0, 5].copy().view('<u4'); far = srgb(np.stack([(f >> s & 255)/255 for s in (0, 8, 16)], 1)); far[m == 5] = (.012, .015, .016); mitte = V[:, :, :3].mean(1); gut = mitte[:, 0] < X0+NX+4
GR = {'holz': [(21, .10, 50), (22, .16, 50), ((3, 4, 14), 1, 30)], 'stein': [(19, .11, 38), ((8, 13), 1, 30)], 'glatt': [((6, 12, 5, 18), 1, 30)], 'metall': [(9, .45, 35)]}; ges = 0
for name, liste in GR.items():
    P, N, C, I, ab = [], [], [], [], 0
    for ms, anteil, winkel in liste:
        w = gut & np.isin(m, ms); T = V[w][:, :, :3].reshape(-1, 3); K = np.repeat(far[w], 3, 0); Q = np.repeat(f[w], 3); q = np.c_[np.round(T*2000).astype(np.int64), Q]; _, i, r = np.unique(q, axis=0, return_index=True, return_inverse=True); F = r.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        p, n, c, t = netz(T[i]-[OX, 0, OZ], F, K[i], anteil, winkel); P.append(p); N.append(n); C.append(c); I.append(t+ab); ab += len(p)
    P, N, C, I = map(np.concatenate, (P, N, C, I)); ges += len(I); print('TEIL', name, len(P), 'Ecken', len(I), 'Dreiecke')
    dazu(name+'_p', np.round(P*1000).clip(-32767, 32767).astype('i2')); dazu(name+'_n', np.round(N*127).astype('i1')); dazu(name+'_c', np.round(np.sqrt(C.clip(0, 1))*255).astype('u1')); dazu(name+'_i', I.astype('u2' if len(P) < 65536 else 'u4'))
# 2 Gelaende (Einheit 1/900 m, damit +-34 m in 16 Bit passen): Hoehen und Bodenart im Viertelmeter, Netz ausgeduennt mit genauen Kanten
i0, j0 = int((X0-PX)/PD), int((Z0-PZ)/PD); nx, nz = NX*4+1, NZ*4+1; H = ph[j0:j0+nz, i0:i0+nx].copy(); A = pk[j0:j0+nz, i0:i0+nx].copy()
gx, gz = np.meshgrid(X0+np.arange(nx)*PD, Z0+np.arange(nz)*PD); LN = np.array([.9068, .4216])
fest = np.zeros(gx.shape, bool)
def kante(a, b, vorne, hinten):
    a, b = map(np.array, (a, b)); e = b-a; L = np.hypot(*e); e = e/L; t = (gx-a[0])*e[0]+(gz-a[1])*e[1]; no = np.array([-e[1], e[0]]); no = -no if no @ LN > 0 else no; s = (gx-a[0])*no[0]+(gz-a[1])*no[1]; w = (t > -.1) & (t < L+.1) & (np.abs(s) < .25); u = np.where(s >= 0, vorne, hinten)-s; gx[w] += (no[0]*u)[w]; gz[w] += (no[1]*u)[w]; fest[w] = True
    v = np.where(s >= -.02, H, 99); mn = v.copy()                    # vor der Mauer den Boden nicht hochziehen
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1): mn = np.minimum(mn, np.roll(v, (dj, di), (0, 1)))
    v = w & (s >= -.02); H[v] = mn[v]
kante((-2808.5, 3358.2), (-2810.75, 3362.5), .07, .04); kante((-2811.95, 3364.1), (-2814.42, 3369.42), .07, .04); kante((-2809.0, 3373.35), (-2811.2, 3377.75), -.07, -.11)
P = np.stack([gx-OX, H, gz-OZ], -1).reshape(-1, 3); q = np.arange(nx*nz).reshape(nz, nx); a, b, c, e = q[:-1, :-1], q[1:, :-1], q[:-1, 1:], q[1:, 1:]; F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([c, b, e], -1).reshape(-1, 3)])
# Kanten und Spruenge bleiben genau, der Rest wird ausgeduennt
hoch = np.zeros(H.shape); hoch[:-1] = np.maximum(hoch[:-1], abs(np.diff(H, axis=0))); hoch[1:] = np.maximum(hoch[1:], abs(np.diff(H, axis=0))); hoch[:, :-1] = np.maximum(hoch[:, :-1], abs(np.diff(H, axis=1))); hoch[:, 1:] = np.maximum(hoch[:, 1:], abs(np.diff(H, axis=1))); fest |= (hoch > .24) & (H > -1.0); fest[[0, -1]] = True; fest[:, [0, -1]] = True
p, n, _, t = netz(P, F, np.zeros((len(P), 3)), .17, 180, fest.ravel()); PF = P[fest.ravel()]; import mathutils; kd = mathutils.kdtree.KDTree(len(p)); [kd.insert(q, i) for i, q in enumerate(p)]; kd.balance(); print('GELAENDE', len(p), len(t), 'fest', len(PF), 'erhalten', sum(kd.find(q)[2] < .002 for q in PF[::7])*7); dazu('grund_p', np.round(p*900).astype('i2')); dazu('grund_i', t.astype('u2'))
dazu('hoehe', np.diff(np.round(H*500).astype('i2'), axis=1, prepend=np.int16(0)).astype('i2')); dazu('art', A)
# 3 Trittkarte im Viertelmeter (32767 = Hindernis)
R = tr[::2, ::2]; 
# schmale Spalten zwischen Deck und Stiege schliessen, sonst bleibt die Figur darin haengen
def nachbarn(a, f): b = a; b = f(b, np.roll(b, 1, 0)); b = f(b, np.roll(a, -1, 0)); c = b; b = f(b, np.roll(c, 1, 1)); return f(b, np.roll(c, -1, 1))
zu = nachbarn(nachbarn(np.where(tr > 50, -9, tr), np.maximum), np.minimum); tr = np.where((tr < 50) & (zu > tr+.2), zu, tr); R = tr[::2, ::2]
R = np.where((tr[::2, ::2] > 50) | (np.roll(tr, -1, 1)[::2, ::2] > 50), 65.534, R); dazu('tritt', np.round(R*500).clip(-32767, 32767).astype('i2'))
# 4 Mauersteine: Mitte und Matrix
w = (S[:, 0] < X0+NX) & (S[:, 0] > X0) & (S[:, 2] > Z0) & (S[:, 2] < Z0+NZ); S = S[w]; dazu('stein_o', np.round((S[:, :3]-[OX, 0, OZ])*900).astype('i2')); dazu('stein_m', np.round(S[:, 3:12]*20000).clip(-32767, 32767).astype('i2')); dazu('stein_t', S[:, 12].astype('u1')); print('STEINE', len(S))
# 5 Pflanzen
w = (B[:, 0] < X0+NX-1) & (B[:, 2] > Z0) & (B[:, 2] < Z0+NZ); B = B[w]; dazu('baum', B.astype('f4')); print('PFLANZEN', len(B))
def schreibe(name, kopf, daten): k = json.dumps(kopf, separators=(',', ':')).encode(); k += b' '*(-len(k) % 4); z = zlib.compress(struct.pack('<I', len(k))+k+daten, 9); (Z/name).write_bytes(z); print('DATEI', name, len(z), 'Bytes')
schreibe('platz.bin', dict(ox=OX, oz=OZ, x0=X0, z0=Z0, nx=nx, nz=nz, tx=tx, tz=tz, tnx=R.shape[1], tnz=R.shape[0], teile=teile), daten); print('GESAMT', ges, 'Dreiecke')
# 6 Leute: Ecken auf 24 Byte, Spuren als Differenz zum vorigen Bild
d = open(LEUTE, 'rb').read(); kl, nv, ni, nb = struct.unpack('<4I', d[4:20]); K = json.loads(d[20:20+kl]); o = 20+kl; E = np.frombuffer(d, 'u1', nv*28, o).reshape(nv, 28); o += nv*28; I = np.frombuffer(d, '<u4', ni, o); o += ni*4; T = np.frombuffer(d, '<i2', nb, o); teile, daten = {}, b''
G = np.zeros(nv, 'u1'); starr = np.zeros(nv, bool); J = I.astype(np.int64).copy(); alle = [(g['koerper'], i, 0) for i, g in enumerate(K['gaeste'])]+[(g['kopf'], i, 1) for i, g in enumerate(K['gaeste'])]+[(g['netz'], len(K['gaeste'])+i, 2) for i, g in enumerate(K['dinge'])]
for (v0, n, i0, m), g, was in alle: G[v0:v0+n] = g; J[i0:i0+m] += v0; starr[v0:v0+n] = was > 0
E = E.copy(); kn = E[:, 16:20]; ge = E[:, 20:24]
for (v0, n, i0, m), g, was in alle:
    if was: kn[v0:v0+n] = 4 if was == 1 else 0; ge[v0:v0+n] = [255, 0, 0, 0]
dazu('p', np.ascontiguousarray(E[:, 0:6]).copy().view('<i2').astype('i2')); no = np.ascontiguousarray(E[:, 8:14]).copy().view('<i2').reshape(-1, 3)/32767; dazu('n', np.c_[np.round(no*127), np.zeros(nv)].astype('i1')); dazu('s', np.c_[E[:, 6], E[:, 7], G, np.zeros(nv, 'u1')].astype('u1')); dazu('k', kn); dazu('g', ge); dazu('c', E[:, 24:28]); dazu('i', J.astype('u4'))
# Fernfassung: Ecken gleicher Farbe und gleichen Knochens auf 4,5 cm zusammenlegen, nur die Verweise aendern sich
P8 = np.ascontiguousarray(E[:, 0:6]).copy().view('<i2').reshape(-1, 3)/8000; q = np.c_[np.round(P8/.045), G, kn[np.arange(nv), ge.argmax(1)], E[:, 6]].astype(np.int64); _, erst, rr = np.unique(q, axis=0, return_index=True, return_inverse=True); D = erst[rr.ravel()][J].reshape(-1, 3); D = D[(D[:, 0] != D[:, 1]) & (D[:, 1] != D[:, 2]) & (D[:, 0] != D[:, 2])]; D = np.unique(np.array([np.roll(t, -int(t.argmin())) for t in D]), axis=0); dazu('i2', D.astype('u4')); print('FERN', len(D))
U = T.copy()
for g in K['gaeste']: a = g['bahn0']; n = g['bilder']*19*7; q = T[a:a+n].reshape(-1, 133).astype(int); U[a:a+n] = ((np.diff(q, axis=0, prepend=np.zeros((1, 133), int))+32768) % 65536-32768).astype('i2').ravel()
dazu('bahn', U); K['teile'] = teile; print('LEUTE', nv, ni//3); schreibe('leute.bin', K, daten)
