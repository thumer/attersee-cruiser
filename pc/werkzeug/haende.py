"""Sichtbare Haut der Spielfigur neu bauen: Haende in der feinsten Stufe des Koerpermodells mit Naegeln, Sehnen und Knoechelfalten, Arme und Fuesse eine Stufe groeber.
blender -b --factory-startup --python haende.py -- <figur.glb> <human_base_meshes_bundle.blend> <kleid.bin>
Ersetzt nur den Hautteil in kleid.bin, das Hemd aus kleid.py bleibt. Koerper: Blender Foundation Human Base Meshes (CC0).
Kopf: Ecken, Indizes, davon Hemd vorne, davon Brust hinten. uv der Haut: Nagel = (2 + Laenge 0..1, quer -1..1), sonst (0, Anteil Handflaeche)."""
import bpy, sys, json, struct, time
import numpy as np
from mathutils import Matrix
from mathutils.kdtree import KDTree
GLB, HBM, ZIEL = sys.argv[sys.argv.index('--')+1:]; S = 1.075; T0 = time.time()
def sag(*a): print(f'[{time.time()-T0:5.1f}s]', *a, flush=True)
d = open(GLB, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20+n]); BIN = d[28+n:]
def feld(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    return np.frombuffer(BIN, t, a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, k)
def teile(st):
    P, G, W = [], [], []
    for m in J['meshes']:
        for p in m['primitives']:
            if J['materials'][p['material']]['name'] in st: q = p['attributes']; w = feld(q['WEIGHTS_0']).astype(np.float32); P.append(feld(q['POSITION'])); G.append(feld(q['JOINTS_0']).astype(int)); W.append(w/w.sum(1, keepdims=True))
    return np.concatenate(P), np.concatenate(G), np.concatenate(W)
GEL = J['skins'][0]['joints']; NAME = [J['nodes'][i]['name'] for i in GEL]; NJ = len(GEL); BD = np.linalg.inv(feld(J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float))
# ---------- Koerper: Stufe 1 fuer Gewichte, Stufe 3 glatt und ausgeformt (gleiche Vernetzung)
with bpy.data.libraries.load(HBM) as (_, q): q.objects = ['GEO-body_male_realistic']
B = bpy.data.objects['GEO-body_male_realistic']; bpy.context.scene.collection.objects.link(B); B.parent = None; B.matrix_world = Matrix.Identity(4); me = B.data
if me.shape_keys: B.shape_key_clear()
satz = np.empty(len(me.polygons), np.int32); me.attributes['.sculpt_face_set'].data.foreach_get('value', satz); ecken = np.array([len(p.vertices) for p in me.polygons]); mitte0 = np.array([p.center[:] for p in me.polygons])
def aus():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); m = B.evaluated_get(dg).data; a = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', a); f = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', f); a = a.reshape(-1, 3).astype(float); return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)*S, f.reshape(-1, 4)
md = B.modifiers[0]; md.levels = md.render_levels = 3; P3, F3 = aus(); B.modifiers.clear(); md = B.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = 3; S3, _ = aus(); md.levels = md.render_levels = 1; P1, F1 = aus(); sag('Koerper', len(P1), len(P3))
def normalen(P, F): n = np.cross(P[F[:, 2]]-P[F[:, 0]], P[F[:, 3]]-P[F[:, 1]]); s = np.zeros_like(P); [np.add.at(s, F[:, i], n) for i in range(4)]; return s/np.maximum(np.linalg.norm(s, axis=1), 1e-20)[:, None]
def kanten(F): e = np.sort(np.concatenate([F[:, [i, (i+1) % 4]] for i in range(4)]), 1); return np.unique(e, axis=0)
def mittel(X, E): s = np.zeros_like(X); c = np.zeros(len(X)); np.add.at(s, E[:, 0], X[E[:, 1]]); np.add.at(s, E[:, 1], X[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); return s/np.maximum(c, 1).reshape((-1,)+(1,)*(X.ndim-1))
def gewichte(P, quelle, k):
    A, GI, WE = quelle; kd = KDTree(len(A)); [kd.insert(p, i) for i, p in enumerate(A)]; kd.balance(); D = np.zeros((len(P), NJ), np.float32)
    for i, p in enumerate(P):
        for _, j, a in kd.find_n(p, k): D[i, GI[j]] += WE[j]/(a*a+1e-9)
    return D/D.sum(1, keepdims=True)
def vier(D): GI = np.argsort(-D, 1)[:, :4]; WE = np.take_along_axis(D, GI, 1); return GI, WE/WE.sum(1, keepdims=True)
D1 = gewichte(P1, teile({'haut', 'hemd_weiss', 'jeans', 'kopf_nacken', 'kopf_gesicht'}), 5); E1 = kanten(F1)
for _ in range(3): D1 = .5*D1+.5*mittel(D1, E1)
G1, W1 = vier(D1); sag('Gewichte')
# ---------- welche Flaechen sind zu sehen (wie in kleid.py)
sL = {s: BD[NAME.index(f'oberarm.{s}')][:3, 3] for s in 'LR'}; el = {s: BD[NAME.index(f'unterarm.{s}')][:3, 3] for s in 'LR'}
def am_arm(P): s_ = np.where(P[:, 0] > 0, 0, 1); A = np.array([sL['L'], sL['R']])[s_]; D = np.array([el['L']-sL['L'], el['R']-sL['R']])[s_]; D /= np.linalg.norm(D, axis=1)[:, None]; return ((P-A)*D).sum(1)
def ist_arm(P): return np.abs(P[:, 0])/S > .185+np.maximum(0, 1.22-P[:, 1]/S)*.30
alt = teile({'haut'})[0]; kd = KDTree(len(alt)); [kd.insert(p, i) for i, p in enumerate(alt)]; kd.balance(); FC = P1[F1].mean(1); arm = ist_arm(FC); y = FC[:, 1]/S; oben = np.array([kd.find(c)[2] for c in FC]) < .012
weg = np.where(arm, am_arm(FC) < .10, (y < 1.33) & (y > .66)) | (y > 1.33) & ~arm & (np.abs(FC[:, 0]) < .16*S) & ~oben
# Stufe 1 hat eine Flaeche je Ecke der Grundflaeche; jede davon ist in Stufe 3 ein Feld aus 4 x 4 Flaechen
grund = np.repeat(np.arange(len(ecken)), ecken); assert len(grund) == len(F1) and len(F3) == 16*len(F1); hand1 = np.abs(mitte0[grund, 0]) > .335; nagel1 = np.isin(satz[grund], [67, 71, 75, 79, 83, 87, 91, 95, 99, 103])
an1 = np.concatenate([[0], np.cumsum(ecken)[:-1]]); da = ~weg; assert (ecken[np.unique(grund[da])] == 4).all()
def reihen(Q):      # Blender legt erst die 6 x 6 inneren Flaechen ab, dann den Rand; Platz im 8 x 8 Raster aus gemeinsamen Ecken bestimmen
    pl = {(y+1, x+1): y*6+x for y in range(6) for x in range(6)}; offen = set(range(36, 64)); ge = lambda i, j: len(set(Q[i]) & set(Q[j])) == 2
    while offen:
        vor = len(offen)
        for y in range(8):
            for x in range(8):
                nb = [pl[c] for c in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)) if c in pl]; eck = (y in (0, 7)) and (x in (0, 7))
                if (y, x) in pl or len(nb) < (2 if eck else 1): continue
                k = [i for i in offen if all(ge(i, j) for j in nb)]
                if len(k) == 1: pl[(y, x)] = k[0]; offen.discard(k[0])
        assert len(offen) < vor
    return np.array([[pl[(y, x)] for x in range(8)] for y in range(8)])
vk = np.where(ecken == 4)[0]; Q = F3[(an1[vk]*16)[:, None]+np.arange(64)]; R8 = reihen(Q[0]); Q = Q[:, R8]
for a_, b_ in ((Q[:, 1:], Q[:, :-1]), (Q[:, :, 1:], Q[:, :, :-1])): assert ((a_[..., :, None] == b_[..., None, :]).sum((-1, -2)) == 2).all()
feld3 = np.zeros((len(F1), 4, 4, 4), np.int64); V4 = np.stack([Q[:, a_:a_+4, b_:b_+4] for a_ in (0, 4) for b_ in (0, 4)], 1); m3 = S3[V4].mean((2, 3, 4)); i1 = an1[vk][:, None]+np.arange(4); m1 = P1[F1[i1]].mean(2); z_ = np.linalg.norm(m1[:, :, None]-m3[:, None], axis=3).argmin(2); assert (np.sort(z_, 1) == np.arange(4)).all(); feld3[i1] = np.take_along_axis(V4, z_[:, :, None, None, None], 1)
# volle Ausformung auf Armen und Beinen, zum Hals hin glatt wie bisher
fu = np.where(ist_arm(S3), np.clip((am_arm(S3)-.10)/.08, 0, 1), np.clip((1.0-S3[:, 1]/S)/.2, 0, 1)); X = S3+(P3-S3)*fu[:, None]; N0 = normalen(S3, F3)
fein = feld3[da & hand1].reshape(-1, 4)
def grob(f):      # 2 x 2 Flaechen zu einer: die gemeinsame Ecke faellt weg
    q = np.stack([f[:, a:a+2, b:b+2].reshape(-1, 4, 4) for a in (0, 2) for b in (0, 2)], 1).reshape(-1, 4, 4); o = np.zeros((len(q), 4), np.int64)
    for i, r in enumerate(q):
        u, z = np.unique(r, return_counts=True); m = u[z == 4][0]; o[i] = [v[(list(v).index(m)+2) % 4] for v in r]
    p = o[:, [0, 1, 3, 2]]; nn = np.cross(X[p[:, 2]]-X[p[:, 0]], X[p[:, 3]]-X[p[:, 1]]); um = (nn*N0[p].sum(1)).sum(1) < 0; p[um] = p[um][:, ::-1]; return p
brust1 = weg & ~arm & (y > 1.08) & oben & (FC[:, 2] > -.01) & (ecken[grund] == 4); bru = grob(feld3[brust1]); gr = grob(feld3[da & ~hand1]); sag('Flaechen fein', len(fein), 'grob', len(gr))
# Naht: Punkte der feinen Seite auf die geraden Kanten der groben legen
eg = kanten(gr); ef = kanten(fein); nb = {}
rand = {(a, b) for a, b in ef.tolist()}; ge = set(np.unique(gr).tolist()); [nb.setdefault(a, set()).add(b) or nb.setdefault(b, set()).add(a) for a, b in ef.tolist() if a in ge or b in ge]; naht = 0
for a, b in eg.tolist():
    if a in nb and b in nb:
        for m in (nb[a] & nb[b])-ge: X[m] = (X[a]+X[b])/2; naht += 1
N = normalen(X, F3); sag('Naht', naht)
# ---------- Farbe: Falten dunkler und roeter, Knoechel und Fingerspitzen roetlich; Handflaeche heller
E3 = kanten(fein); hoch = ((X-S3)*N0).sum(1); g = X.copy(); [g.__setitem__(slice(None), .5*g+.5*mittel(g, E3)) for _ in range(6)]; rille = np.clip(((g-X)*N).sum(1)/.00016, -1, 1.5)
farbe = np.ones((len(X), 3))*.94; hv = np.zeros(len(X)); vf = np.unique(fein)      # nur im feinen Netz, zum Handgelenk hin auslaufend
for s, v in (('L', 1), ('R', -1)): h_, a_, b_ = (BD[NAME.index(q+s)][:3, 3] for q in ('hand.', 'm0.', 'unterarm.')); m = vf[S3[vf, 0]*v > 0]; l = (h_-b_)/np.linalg.norm(h_-b_); hv[m] = np.clip(((S3[m]-h_)@l+.005)/.02, 0, 1)
r = (np.maximum(rille, 0)*hv)[:, None]; k = (np.maximum(-rille, 0)*hv)[:, None]
farbe *= 1-r*np.array([.13, .22, .24])+k*np.array([.05, .01, .0])
rot = np.zeros(len(X))
for s in 'LR':
    for f in 'zmrkd':
        for i, staerke in ((0, .55), (1, .8), (2, .6)):
            if f'{f}{i}.{s}' in NAME: q = BD[NAME.index(f'{f}{i}.{s}')][:3, 3]; rot = np.maximum(rot, staerke*np.exp(-(np.linalg.norm(S3-q, axis=1)/.0125)**2))
farbe *= 1-rot[:, None]*np.array([.0, .13, .12])
# Handruecken: Richtung aus Zeige- und Kleinfingergrund und Handgelenk
flach = np.zeros(len(X)); 
for s, v in (('L', 1), ('R', -1)):
    h, a, b = (BD[NAME.index(q+s)][:3, 3] for q in ('hand.', 'z0.', 'k0.')); n = np.cross(a-h, b-h); n /= np.linalg.norm(n); q = np.unique(feld3[da & nagel1][:, :, :, :].ravel()); q = q[(S3[q, 0]*v > 0)]; n *= np.sign((N0[q]@n).mean()); m = S3[:, 0]*v > .3; flach[m] = np.clip((-(N0[m]@n)+.05)/.5, 0, 1)*np.clip((((S3[m]-h)@((a+b)/2-h))/np.linalg.norm((a+b)/2-h)+.015)/.03, 0, 1)
# ---------- zusammenstellen, Naegel mit eigenen Ecken
nf = feld3[da & nagel1].reshape(-1, 4); ns = set(map(tuple, nf.tolist())); rest = np.array([f for f in np.concatenate([fein, gr]).tolist() if tuple(f) not in ns]); fin = np.repeat(satz[grund][da & nagel1], 16)
idx = np.unique(rest); mp = np.full(len(X), -1); mp[idx] = np.arange(len(idx)); oF = [mp[rest]]; oP = [X[idx]]; oN = [N[idx]]; oU = [np.stack([np.zeros(len(idx)), flach[idx]], 1)]; oC = [farbe[idx]]; oI = [idx]; o = len(idx)
for z in np.unique(fin):
    f = nf[fin == z]; v = np.unique(f); s = 'L' if X[v[0], 0] > 0 else 'R'; c = X[v].mean(0); na = N[v].mean(0); na /= np.linalg.norm(na); w = min((g for g in NAME if g.endswith('2.'+s)), key=lambda g: np.linalg.norm(BD[NAME.index(g)][:3, 3]-c)); l = c-BD[NAME.index(w)][:3, 3]; l -= na*(l@na); l /= np.linalg.norm(l); qv = np.cross(l, na); t = (X[v]-c)@l; q = (X[v]-c)@qv
    mp[v] = np.arange(len(v))+o; oF.append(mp[f]); oP.append(X[v]); oN.append(N[v]); oU.append(np.stack([2+(t-t.min())/np.ptp(t), q/np.abs(q).max()], 1)); oC.append(np.ones((len(v), 3))); oI.append(v); o += len(v); sag('Nagel', z, w, len(f), 'mm', (np.ptp(t)*1000).round(1), (np.ptp(q)*1000).round(1))
v = np.unique(bru); mp[v] = np.arange(len(v))+o; bT = mp[bru]; oP.append(X[v]); oN.append(N[v]); oU.append(np.zeros((len(v), 2))); oC.append(np.ones((len(v), 3))*.94); oI.append(v); o += len(v)      # Brust im offenen Hemd, nur im Stehen gezeigt
F = np.concatenate(oF); P = np.concatenate(oP); N = np.concatenate(oN); U = np.concatenate(oU); C = np.concatenate(oC); D = gewichte(S3[np.concatenate(oI)], (P1, G1, W1), 4); EF = kanten(np.concatenate([F, bT]))
for _ in range(4): D = .5*D+.5*mittel(D, EF)
_, z, um = np.unique(np.concatenate(oI), return_index=True, return_inverse=True); D = D[z][um]; GI, WE = vier(D); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); sag('Haut', len(P), len(T))
# ---------- Haerchen auf Unterarm, Handruecken und Fingergrund: duenne Baender, gleiche Knochen wie die Haut darunter
rg = np.random.default_rng(5); TA, TB, TC = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; kr = np.cross(TB-TA, TC-TA); fl = np.linalg.norm(kr, axis=1)/2; M_ = (TA+TB+TC)/3; NM = N[T].mean(1); dicht = np.zeros(len(T)); LA = np.zeros((len(T), 3)); wx = [c for f in 'kmrz' for c in (f+'0.', f+'1.')]
for s, v in (('L', 1), ('R', -1)):
    e_, h, a, b_ = (BD[NAME.index(q+s)][:3, 3] for q in ('unterarm.', 'hand.', 'z0.', 'k0.')); ax = (h-e_)/np.linalg.norm(h-e_); m = M_[:, 0]*v > .19; t = ((M_-e_)@ax)/np.linalg.norm(h-e_); quer = (a-b_)/np.linalg.norm(a-b_); quer -= ax*(quer@ax); ru = np.cross(a-h, b_-h); ru /= np.linalg.norm(ru); ru *= -np.sign((NM[m & (U[T[:, 0], 1] > .8)]@ru).mean()); auf_ = NM@ru
    st = lambda a, b, x: np.clip((x-a)/(b-a), 0, 1); arm_ = st(-.12, .15, t)*(1-st(.98, 1.12, t))*(.16+.84*st(-.35, .35, auf_)); hd = st(.98, 1.05, t)*(1-st(1.25, 1.36, t))*st(.45, .8, auf_)*.34; fi_ = np.zeros(len(T))
    for f in 'kmrz': p0, p1 = BD[NAME.index(f'{f}0.{s}')][:3, 3], BD[NAME.index(f'{f}1.{s}')][:3, 3]; l = np.linalg.norm(p1-p0); y_ = ((M_-p0)@(p1-p0))/l/l; ab = np.linalg.norm(M_-p0-np.clip(y_, 0, 1)[:, None]*(p1-p0), axis=1); fi_ = np.maximum(fi_, st(.35, .5, y_)*(1-st(.7, .85, y_))*st(.5, .85, auf_)*(ab < .013)*.6)
    dicht[m] = np.maximum(arm_, np.maximum(hd, fi_))[m]; LA[m] = ax*.75-quer*.65
nagelT = U[T].max(1)[:, 0] > 1.9; dicht[nagelT] = 0; pr = dicht*fl; n = int(pr.sum()*8e4); w = rg.choice(len(T), n, p=pr/pr.sum()); r1, r2 = np.sqrt(rg.random(n)), rg.random(n); bc = np.stack([1-r1, r1*(1-r2), r1*r2], 1); X0 = (P[T[w]]*bc[:, :, None]).sum(1); Nn = NM[w]/np.linalg.norm(NM[w], axis=1)[:, None]
l = LA[w]+rg.normal(0, .22, (n, 3)); l -= Nn*(l*Nn).sum(1)[:, None]; l /= np.linalg.norm(l, axis=1)[:, None]; lg = (.0065+.0075*dicht[w])*rg.uniform(.6, 1.15, n)*np.where(dicht[w] < .4, .75, 1); he = rg.uniform(.10, .42, n); dr = np.cross(Nn, l)*rg.normal(0, .22, n)[:, None]; K = 4; t = np.linspace(0, 1, K); Hc = X0[:, None]-Nn[:, None]*.0003+(l[:, None]*t[None, :, None]+Nn[:, None]*(he[:, None]*(t-.45*t*t))[:, :, None]+dr[:, None]*(t*t)[None, :, None])*lg[:, None, None]
tg = np.gradient(Hc, axis=1); tg /= np.linalg.norm(tg, axis=2)[..., None]; sv = np.cross(tg, Nn[:, None]); sv /= np.linalg.norm(sv, axis=2)[..., None]; vo = np.cross(sv, tg); vo *= np.sign((vo*Nn[:, None]).sum(2))[..., None]; br = rg.uniform(.000036, .000062, n)[:, None, None]*(1-.75*t**2)[None, :, None]
hP = np.stack([Hc-sv*br, Hc+sv*br], 2).reshape(-1, 3); hN = np.stack([vo-1.2*sv, vo+1.2*sv], 2).reshape(-1, 3); hN /= np.linalg.norm(hN, axis=1)[:, None]; hU = np.stack([np.tile(np.repeat(t, 2), n), 7+np.repeat(rg.random(n)*.99, 2*K)], 1); q0 = (np.arange(n)[:, None]*2*K+2*np.arange(K-1)[None]).ravel(); hT = np.concatenate([np.stack([q0, q0+1, q0+3], 1), np.stack([q0, q0+3, q0+2], 1)]); hv_ = np.repeat(T[w, 0], 2*K); sag('Haerchen', n, len(hT))
# ---------- in kleid.bin einsetzen
R = np.dtype([('p', '<f4', 3), ('n', '<i2', 3), ('m', '<u2'), ('g', 'u1', 4), ('w', 'u1', 4), ('u', '<f4', 2), ('c', 'u1', 4)]); b = open(ZIEL, 'rb').read(); ne, ni, nh, _ = struct.unpack_from('<4I', b); alt = np.frombuffer(b, R, ne, 16); I = np.frombuffer(b, '<u4', ni, 16+40*ne)[:nh]; h = alt[alt['m'] == 1]; assert I.max() < len(h) and (alt['m'][:len(h)] == 1).all()
z = np.zeros(len(P), R); z['p'] = P; z['n'] = np.round(N*32767); w = np.round(WE*255).astype(int); w[:, 0] += 255-w.sum(1); z['g'] = GI; z['w'] = np.clip(w, 0, 255); z['u'] = U; z['c'][:, :3] = np.round(np.clip(C, 0, 1)*255); z['c'][:, 3] = 255; y = z[hv_].copy(); y['p'] = hP; y['n'] = np.round(hN*32767); y['m'] = 2; y['u'] = hU; y['c'] = 255; z = np.concatenate([z, y]); I = np.concatenate([I, T.ravel()+len(h), hT.ravel()+len(h)+len(P), np.concatenate([bT[:, [0, 1, 2]], bT[:, [0, 2, 3]]]).ravel()+len(h)]).astype('<u4')
open(ZIEL, 'wb').write(struct.pack('<4I', len(h)+len(z), len(I), nh, bT.size//4*6)+h.tobytes()+z.tobytes()+I.tobytes()); sag('geschrieben', len(h)+len(z), len(I)//3)
