"""Becherhalter im Bootsmodell: Oeffnungen aus der Ablagematte schneiden und Edelstahlbecher mit breitem Rand und gebuersteter Wand einsetzen.
python tools/becher.py app/assets/boat.glb   (mehrfach ausfuehrbar)"""
import json, struct, sys
import numpy as np
P_ = sys.argv[1]; d = open(P_, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20+n]); B = d[28+n:]
MITTE = ((1.2, .200), (1.2, -.155)); LOCH = .0400; TIEF = .034
ART = {5126: '<f4', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5122: '<i2'}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def feld(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = K[a['type']]; return np.frombuffer(B, ART[a['componentType']], a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, k)
m = next(m for m in J['meshes'] if m['name'].startswith('rumpf_bb')); prim = {J['materials'][p['material']]['name']: p for p in m['primitives']}
def netz(name): p = prim[name]; return np.concatenate([feld(p['attributes']['POSITION']), feld(p['attributes']['NORMAL'])], 1).astype(float)[feld(p['indices']).ravel().astype(int)].reshape(-1, 3, 6)
mat, edel = netz('matte_schwarz'), netz('edelstahl')
# Ebene der Matte an jeder Stelle
lage = []
for cx, cz in MITTE:
    v = mat.reshape(-1, 6); v = v[(np.hypot(v[:, 0]-cx, v[:, 2]-cz) < .14) & (v[:, 4] > .8)]; A = np.stack([v[:, 0]-cx, v[:, 2]-cz, np.ones(len(v))], 1); a, b, c = np.linalg.lstsq(A, v[:, 1], rcond=None)[0]; no = np.array([-a, 1, -b]); lage.append((np.array([cx, c, cz]), no/np.linalg.norm(no))); print('Ebene', np.round(lage[-1], 4).tolist(), 'Rest mm', round(np.abs(A@[a, b, c]-v[:, 1]).max()*1000, 2))
def schneide(tri, c, r, seg=64):
    """Dreiecke minus Vieleck (senkrechte Projektion auf x, z)"""
    w = np.arange(seg)*2*np.pi/seg; kn = np.stack([np.cos(w), np.sin(w)], 1); kd = kn@np.array([c[0], c[2]])+r*np.cos(np.pi/seg); aus = []
    for t in tri:
        rest = [v for v in t]
        if np.hypot(*(np.clip([c[0], c[2]], t[:, [0, 2]].min(0), t[:, [0, 2]].max(0))-[c[0], c[2]])) > r: aus.append(t); continue
        for q, e in zip(kn, kd):      # Teil ausserhalb jeder Kante behalten, Rest weiterreichen
            s = [v[[0, 2]]@q-e for v in rest]; au, inn = [], []
            for i in range(len(rest)):
                v0, v1, s0, s1 = rest[i], rest[(i+1) % len(rest)], s[i], s[(i+1) % len(rest)]; (au if s0 > 0 else inn).append(v0)
                if (s0 > 0) != (s1 > 0): z = v0+(v1-v0)*(s0/(s0-s1)); au.append(z); inn.append(z)
            aus += [np.array([au[0], au[i], au[i+1]]) for i in range(1, len(au)-1)]; rest = inn
            if len(rest) < 3: break
    return np.array([t for t in aus if np.linalg.norm(np.cross(t[1, :3]-t[0, :3], t[2, :3]-t[0, :3])) > 1e-10])
def becher(c, no, rg, seg=240):
    pr = np.array([(.0002, -TIEF), (.0325, -TIEF), (.0350, -TIEF+.0008), (.0361, -TIEF+.0030), (.0366, -.0040), (.0368, -.0010), (.0374, .0010), (.0388, .0026), (.0408, .0034), (.0428, .0033), (.0444, .0025), (.0453, .0010), (.0455, -.0015)]); t = np.diff(pr, axis=0); g = np.stack([-t[:, 1], t[:, 0]], 1); g /= np.linalg.norm(g, axis=1)[:, None]; pn = np.concatenate([g[:1], g[:-1]+g[1:], g[-1:]]); pn /= np.linalg.norm(pn, axis=1)[:, None]
    u = np.cross(no, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(u, no); w = np.arange(seg)*2*np.pi/seg; e = np.cos(w)[:, None]*u+np.sin(w)[:, None]*v; f = -np.sin(w)[:, None]*u+np.cos(w)[:, None]*v; ji = rg.normal(0, 1, seg); ji = .6*ji+.4*np.roll(ji, 1)
    P = c+pr[:, 0][:, None, None]*e+pr[:, 1][:, None, None]*no; b = np.zeros(len(pr)); b[3:5] = .10; b[5] = .03; N = pn[:, 0][:, None, None]*e+pn[:, 1][:, None, None]*no+(b[:, None]*ji)[:, :, None]*f; N /= np.linalg.norm(N, axis=2)[..., None]; V = np.concatenate([P, N], 2); T = []
    for i in range(len(pr)-1): a, b_ = V[i], V[i+1]; a1, b1 = np.roll(a, -1, 0), np.roll(b_, -1, 0); T += [np.stack([a, b1, b_], 1), np.stack([a, a1, b1], 1)]
    T = np.concatenate(T); k = np.cross(T[:, 1, :3]-T[:, 0, :3], T[:, 2, :3]-T[:, 0, :3]); um = (k*T[:, :, 3:].sum(1)).sum(1) < 0; T[um] = T[um][:, ::-1]; return T
rg = np.random.default_rng(3); alt = len(edel); s = edel[:, :, :3].mean(1); weg = np.zeros(len(edel), bool)
for c, _ in lage: weg |= (np.hypot(edel[:, :, 0]-c[0], edel[:, :, 2]-c[2]).max(1) < .056) & (np.abs(s[:, 1]-c[1]) < .075)
edel = np.concatenate([edel[~weg]]+[becher(c, no, rg) for c, no in lage]); vor = len(mat)
for c, _ in lage: mat = schneide(mat, c, LOCH)
print('Edelstahl', alt, '-', weg.sum(), '->', len(edel), ' Matte', vor, '->', len(mat))
# ---------- Puffer neu packen, nur die zwei Teile ersetzt
neu = {}
for name, T in (('matte_schwarz', mat), ('edelstahl', edel)):
    v, i = np.unique(np.round(T.reshape(-1, 6), 6), axis=0, return_inverse=True); p = prim[name]; neu[p['attributes']['POSITION']] = v[:, :3].astype('<f4'); neu[p['attributes']['NORMAL']] = v[:, 3:].astype('<f4'); neu[p['indices']] = i.ravel().astype('<u4').reshape(-1, 1)
bv, o = [], b''; teile = []; pos = 0; nutzer = {}
for i, a in enumerate(J['accessors']): nutzer.setdefault(a['bufferView'], []).append(i)
for j, v in enumerate(J['bufferViews']):
    q = nutzer.get(j, []); e = [i for i in q if i in neu]
    if e: assert len(q) == 1; x = neu[q[0]]; a = J['accessors'][q[0]]; a['count'] = len(x); a['componentType'] = 5126 if x.dtype == np.float32 else 5125; a.pop('byteOffset', None); r = x.tobytes(); v.pop('byteStride', None)
    else: r = B[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]
    if e and 'min' in a: a['min'], a['max'] = x.min(0).tolist(), x.max(0).tolist()
    v['byteOffset'] = pos; v['byteLength'] = len(r); r += b'\0'*(-len(r) % 4); teile.append(r); pos += len(r)
b = b''.join(teile); J['buffers'][0]['byteLength'] = len(b); j = json.dumps(J, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); open(P_, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28+len(j)+len(b))+struct.pack('<I4s', len(j), b'JSON')+j+struct.pack('<I4s', len(b), b'BIN\0')+b); print('geschrieben', len(d), '->', 28+len(j)+len(b))
