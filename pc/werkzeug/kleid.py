"""T-Shirt mit Stoffsimulation und glatter Koerper fuer die Spielfigur.
blender -b --factory-startup --python kleid.py -- <figur.glb> <human_base_meshes_bundle.blend> <ordner mit knochen.bin, boot.bin> <ziel.bin> [schnell]
knochen.bin/boot.bin: `AtterseeReal.exe figur <ordner>`. Koerper: Blender Foundation Human Base Meshes (CC0)."""
import bpy, bmesh, sys, json, struct, time
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
GLB, HBM, ORT, ZIEL, *REST = sys.argv[sys.argv.index('--')+1:]; SCHNELL = 'schnell' in REST; S = 1.075; T0 = time.time()
def sag(*a): print(f'[{time.time()-T0:5.1f}s]', *a, flush=True)
# ---------- Figur aus dem GLB
d = open(GLB, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20+n]); BIN = d[28+n:]
def feld(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: np.float32, 5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    o = v.get('byteOffset', 0)+a.get('byteOffset', 0); return np.frombuffer(BIN, t, a['count']*k, o).reshape(-1, k)
def teile(stoffe):
    P, G, W, F, o = [], [], [], [], 0
    for m in J['meshes']:
        for p in m['primitives']:
            if J['materials'][p['material']]['name'] in stoffe: q = p['attributes']; x = feld(q['POSITION']); w = feld(q['WEIGHTS_0']).astype(np.float32); P.append(x); G.append(feld(q['JOINTS_0']).astype(int)); W.append(w/w.sum(1, keepdims=True)); F.append(feld(p['indices']).astype(int).reshape(-1, 3)+o); o += len(x)
    return np.concatenate(P), np.concatenate(G), np.concatenate(W), np.concatenate(F)
GEL = J['skins'][0]['joints']; NAME = [J['nodes'][i]['name'] for i in GEL]; NJ = len(GEL); IB = feld(J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); BD = np.linalg.inv(IB)
elt = {}; [elt.__setitem__(c, i) for i, q in enumerate(J['nodes']) for c in q.get('children', [])]; ELT = [GEL.index(elt[g]) if elt.get(g) in GEL else -1 for g in GEL]
K = np.fromfile(ORT+'/knochen.bin', np.float32).reshape(60, 3, 4)[:NJ].astype(float); K = np.concatenate([K, np.tile([[[0, 0, 0, 1.]]], (NJ, 1, 1))], 1)
# Weltdrehung und Ort herausnehmen: Becken der Fahrpose blickt wie die Ruhehaltung
W1 = K@BD; v = W1[0][:3, :3]@np.linalg.inv(BD[0][:3, :3])@np.array([0, 0, 1.]); w = -np.arctan2(v[0], v[2]); G = np.eye(4); G[:3, :3] = [[np.cos(w), 0, np.sin(w)], [0, 1, 0], [-np.sin(w), 0, np.cos(w)]]; G[:3, 3] = BD[0][:3, 3]-(G[:3, :3]@W1[0][:3, 3]); W1 = np.array([G@m for m in W1])
def rein(m): u, s, vt = np.linalg.svd(m[:3, :3]); return u@vt, s.mean()
def lokal(W): return [W[i] if ELT[i] < 0 else np.linalg.inv(W[ELT[i]])@W[i] for i in range(NJ)]
L0, L1 = lokal(BD), lokal(W1); QU = [(Matrix(rein(a)[0].tolist()).to_quaternion(), Matrix(rein(b)[0].tolist()).to_quaternion()) for a, b in zip(L0, L1)]
def pose(t):
    W = [None]*NJ
    def g(i):
        if W[i] is None:
            m = np.eye(4); m[:3, :3] = np.array(QU[i][0].slerp(QU[i][1], t).to_matrix())*(rein(L0[i])[1]*(1-t)+rein(L1[i])[1]*t); m[:3, 3] = L0[i][:3, 3]*(1-t)+L1[i][:3, 3]*t; W[i] = m if ELT[i] < 0 else g(ELT[i])@m
        return W[i]
    return np.array([g(i)@IB[i] for i in range(NJ)])
def haut(P, GI, WE, M): h = np.concatenate([P, np.ones((len(P), 1))], 1); return np.einsum('vk,vkij,vj->vi', WE, M[GI], h)[:, :3]
# ---------- Koerper
with bpy.data.libraries.load(HBM) as (_, q): q.objects = ['GEO-body_male_realistic']
for o in list(bpy.data.objects):
    if o.name != 'GEO-body_male_realistic': bpy.data.objects.remove(o)
B = bpy.data.objects['GEO-body_male_realistic']; bpy.context.scene.collection.objects.link(B); B.modifiers.clear(); B.parent = None; B.matrix_world = Matrix.Identity(4); me = B.data
if me.shape_keys: B.shape_key_clear()
def zu_glb(p): p = np.asarray(p); return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)*S
def netz(name, P, F): m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(P).tolist(), [], [list(f) for f in F]); m.update(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
def ecken(o): a = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def aus(o): dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); a = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', a); f = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return a.reshape(-1, 3).astype(float), f
P0 = zu_glb(ecken(B)); F0 = [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(B); KO = netz('koerper', P0, F0); md = KO.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = 1; P, F = aus(KO); bpy.data.objects.remove(KO); sag('Koerper', len(P0), '->', len(P))
KO = netz('koerper', P, F)      # in GLB-Achsen (y oben); Schwerkraft der Szene wird entsprechend gedreht
qP, qG, qW, _ = teile({'haut', 'hemd_weiss', 'jeans', 'kopf_nacken', 'kopf_gesicht'})
def gewichte(P, nb=None, glatt=0, quelle=(qP, qG, qW), k=5):
    A, GI, WE = quelle; kd = KDTree(len(A)); [kd.insert(p, i) for i, p in enumerate(A)]; kd.balance(); D = np.zeros((len(P), NJ), np.float32)
    for i, p in enumerate(P):
        for _, j, a in kd.find_n(p, k): D[i, GI[j]] += WE[j]/(a*a+1e-9)
    D /= D.sum(1, keepdims=True)
    for _ in range(glatt): D = .5*D+.5*mittel(D, nb, len(P))
    return D
def mittel(X, E, n): s = np.zeros((n,)+X.shape[1:], X.dtype); c = np.zeros(n); np.add.at(s, E[:, 0], X[E[:, 1]]); np.add.at(s, E[:, 1], X[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); return s/np.maximum(c, 1)[:, None]
def vier(D): GI = np.argsort(-D, 1)[:, :4]; WE = np.take_along_axis(D, GI, 1); return GI, WE/WE.sum(1, keepdims=True)
def kanten(F): return np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:]+f[:1])}))
EK = kanten(F); DK = gewichte(P, EK, 3); kG, kW = vier(DK); sag('Gewichte')
schulter = {s: BD[NAME.index(f'oberarm.{s}')][:3, 3] for s in 'LR'}; ell = {s: BD[NAME.index(f'unterarm.{s}')][:3, 3] for s in 'LR'}
def am_arm(P): r = np.full(len(P), -9.); s_ = np.where(P[:, 0] > 0, 0, 1); A = np.array([schulter['L'], schulter['R']])[s_]; D = np.array([ell['L']-schulter['L'], ell['R']-schulter['R']])[s_]; D /= np.linalg.norm(D, axis=1)[:, None]; return ((P-A)*D).sum(1)
def ist_arm(P): return np.abs(P[:, 0])/S > .185+np.maximum(0, 1.22-P[:, 1]/S)*.30
# ---------- Schnitt: aufgeblasener Rumpf, neu vernetzt, mit Ebenen geschnitten
ARM = .200; SAUM = .855*S
bm = bmesh.new(); bm.from_mesh(KO.data); bm.verts.ensure_lookup_table(); arm = ist_arm(P); al = am_arm(P); weg = (P[:, 1] < SAUM-.06) & ~arm | arm & (al > ARM+.05) | (P[:, 1] > 1.50*S); bm.normal_update()
for i, v in enumerate(bm.verts): v.co += v.normal*(.020 if arm[i] else .012+.026*np.clip((1.22*S-P[i, 1])/.25, 0, 1)*(1 if P[i, 2] > 0 else .7))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(weg[v.index] for v in f.verts)], context='FACES'); [bm.verts.remove(v) for v in list(bm.verts) if not v.link_faces]; bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
m = bpy.data.meshes.new('hemd'); bm.to_mesh(m); bm.free(); H = bpy.data.objects.new('hemd', m); bpy.context.scene.collection.objects.link(H); r = H.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .009 if SCHNELL else .0055; g = H.modifiers.new('g', 'SMOOTH'); g.factor = .5; g.iterations = 45 if SCHNELL else 120; hP, hF = aus(H); bpy.data.objects.remove(H)
kv = BVHTree.FromPolygons(P.tolist(), [list(f) for f in F]); EV = kanten(hF)
def hinaus(X, ab):
    for i, x in enumerate(X):
        l, n_, _, dd = kv.find_nearest(x.tolist())
        if l is None: continue
        a = (Vector(x.tolist())-l).dot(n_)
        if a < ab: X[i] = np.array(l+n_*ab) if dd < .06 else x
    return X
for _ in range(5): hP = hinaus(hP, .009); hP = .4*hP+.6*mittel(hP, EV, len(hP))
hP = hinaus(hP, .007); H = netz('hemd', hP, hF)
bm = bmesh.new(); bm.from_mesh(H.data)
def schneide(co, no, wahl):
    f = [f for f in bm.faces if wahl(f.calc_center_median())]; g = f+list({e for q in f for e in q.edges})+list({v for q in f for v in q.verts}); bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=co, plane_no=no); no = Vector(no); bmesh.ops.delete(bm, geom=[q for q in bm.faces if wahl(q.calc_center_median()) and (q.calc_center_median()-Vector(co)).dot(no) > 0], context='FACES')
for s in 'LR': a = schulter[s]; dd = (ell[s]-a)/np.linalg.norm(ell[s]-a); k = 1 if s == 'L' else -1; schneide(a+dd*ARM, dd, lambda c: c.x*k > .19*S)
schneide((0, SAUM, 0), (0, -1, 0), lambda c: c.y < 1.0*S)
v0, v1 = np.array([1.372*S, .105*S]), np.array([1.432*S, -.070*S]); t = v1-v0; no = np.array([0, abs(t[1]), t[0]]); no = no/np.linalg.norm(no); mitte = np.array([0, (v0[0]+v1[0])/2, (v0[1]+v1[1])/2])
for heb in np.arange(-.02, .07, .003):      # Ebene heben, bis der Ausschnitt gut 50 cm misst
    q = hP[(np.abs((hP-mitte-no*heb)@no) < .005) & (np.abs(hP[:, 0]) < .17*S) & (hP[:, 1] > 1.28*S)]
    if len(q) < 12: continue
    e2 = np.cross(no, [1., 0, 0]); u_, v_ = q[:, 0], (q-mitte)@e2; w_ = np.arctan2(v_-np.median(v_), u_); R_ = [np.median(np.hypot(u_, v_-np.median(v_))[np.abs(w_-x) < .2]) if (np.abs(w_-x) < .2).any() else 0 for x in np.linspace(-3, 3, 31)]; um = 2*np.pi*np.mean(R_)
    if um < .49: break
sag('Ausschnitt', round(um, 3), 'gehoben', round(heb, 3)); schneide(mitte+no*heb, no, lambda c: abs(c.x) < .15*S and c.y > 1.3*S)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.is_boundary or any(e.other_vert(v).is_boundary for e in v.link_edges)], dist=.0022 if not SCHNELL else .004)
for _ in range(8):
    co = {v: sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector())/2 for v in bm.verts if sum(e.is_boundary for e in v.link_edges) == 2}
    for v, c in co.items(): v.co = v.co.lerp(c, .5)
bm.verts.index_update(); bm.verts.ensure_lookup_table(); RD = []; offen = {e for e in bm.edges if e.is_boundary}      # Randschleifen
while offen:
    e = offen.pop(); l = [e.verts[0], e.verts[1]]
    while True:
        q = next((x for x in l[-1].link_edges if x in offen), None)
        if q is None: break
        offen.discard(q); l.append(q.other_vert(l[-1]))
    if len(l) > 20: RD.append(np.array([v.index for v in l]))
bm.to_mesh(H.data); bm.free(); hP = ecken(H); hF = [tuple(p.vertices) for p in H.data.polygons]; sag('Hemd', len(hP), 'Ecken, Raender', [(len(l), hP[l].mean(0).round(2).tolist()) for l in RD])
# Abstand zum Rand und Bogenlaenge -> uv; Halsausschnitt bekommt u + 10
UV = np.full((len(hP), 2), 1.); best = np.full(len(hP), 9.)
for l in RD:
    kd = KDTree(len(l)); [kd.insert(hP[i], j) for j, i in enumerate(l)]; kd.balance(); bo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(hP[l], axis=0), axis=1))]); hals = hP[l][:, 1].mean() > 1.3*S
    for i in range(len(hP)):
        _, j, a = kd.find(hP[i])
        if a < best[i] and a < .08: best[i] = a; UV[i] = (bo[j]+(10 if hals else 0), a)
# ---------- Simulation: Start in der Fahrpose, Laengen aus der Ruhehaltung, dann setzen lassen
sc = bpy.context.scene; sc.gravity = (0, -9.81, 0); N3 = 45 if SCHNELL else 60; sc.frame_start = 1; sc.frame_end = N3; M1 = pose(1.); EH = kanten(hF)
Kp = haut(P, kG, kW, M1); KO.data.vertices.foreach_set('co', Kp.astype(np.float32).ravel()); KO.data.update()
jP, jG, jW, jF = teile({'jeans', 'jeans_hell'}); JO = netz('hose', haut(jP, jG, jW, M1), jF)
nP, nG0, nW0, nF = teile({'kopf_nacken'}); NA = netz('nacken', haut(nP, nG0, nW0, M1), nF); nv = BVHTree.FromPolygons([tuple(v.co) for v in NA.data.vertices], nF.tolist())
for o in (KO, JO, NA): o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .003; o.collision.thickness_inner = .03; o.collision.cloth_friction = 10
nG, nW = vier(gewichte(hP, EH, 10, (P, kG, kW), 6)); X0 = haut(hP, nG, nW, M1); kv = BVHTree.FromPolygons(Kp.tolist(), [list(f) for f in F])
for _ in range(4): X0 = hinaus(X0, .008); X0 = .6*X0+.4*mittel(X0, EH, len(X0))
X0 = hinaus(X0, .006)
for r_ in range(3):
    for i, x in enumerate(X0):
        l, n_, _, dd = nv.find_nearest(x.tolist())
        if dd < .035 and (Vector(x.tolist())-l).dot(n_) < .005: X0[i] = np.array(l+n_*.0055)
    if r_ < 2: X0 = .7*X0+.3*mittel(X0, EH, len(X0))
jv = BVHTree.FromPolygons(JO.data.vertices and [tuple(v.co) for v in JO.data.vertices], jF.tolist())
for i, x in enumerate(X0):
    l, n_, _, dd = jv.find_nearest(x.tolist())
    if dd < .04 and (Vector(x.tolist())-l).dot(n_) < .005 and x[1] < W1[0][1, 3]+.12: X0[i] = np.array(l+n_*.006)
H.data.vertices.foreach_set('co', X0.astype(np.float32).ravel()); H.data.update(); H.shape_key_add(name='lage'); rk = H.shape_key_add(name='schnitt'); rk.data.foreach_set('co', hP.astype(np.float32).ravel()); rk.value = 0
pg = H.vertex_groups.new(name='halt'); hd = np.where(UV[:, 0] >= 10, UV[:, 1], 1.); sn = np.clip(1-np.abs(hP[:, 2]+.012)/.05, 0, 1)*((hP[:, 1] > 1.40*S) & (np.abs(hP[:, 0]) < .17*S))
for i, x in enumerate(np.maximum(np.clip(1-hd/.03, 0, 1)*.5, sn*.3)):
    if x > .01: pg.add([i], float(x), 'REPLACE')
c = H.modifiers.new('stoff', 'CLOTH'); s = c.settings; s.quality = 7 if SCHNELL else 10; s.mass = .16; s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 4; s.bending_stiffness = .035; s.tension_damping = s.compression_damping = 6; s.shear_damping = 4; s.bending_damping = .4; s.air_damping = 2.5; s.rest_shape_key = rk; s.shrink_min = -.02; s.vertex_group_mass = 'halt'; s.pin_stiffness = .6; k = c.collision_settings; k.collision_quality = 4; k.distance_min = .0025; k.use_self_collision = True; k.self_distance_min = .0022; k.self_friction = 4; c.point_cache.frame_end = N3
ew = s.effector_weights; ew.gravity = .1; ew.keyframe_insert('gravity', frame=1); ew.gravity = 1; ew.keyframe_insert('gravity', frame=12)
for f in range(1, N3+1):
    sc.frame_set(f)
    if f % 8 == 0: sag('Bild', f)
X, _ = aus(H); sag('Simulation fertig', X.min(0).round(2), X.max(0).round(2))
assert np.isfinite(X).all() and np.ptp(X, 0).max() < 1.6, 'Stoff explodiert'
# ---------- Zurueck in die Ruhehaltung
DH = gewichte(X, EH, 14, (Kp, kG, kW), 6); hG, hW = vier(DH)
sub = netz('fein', X, hF); [setattr(p, 'use_smooth', True) for p in sub.data.polygons]; uv = sub.data.attributes.new('uvx', 'FLOAT_VECTOR', 'POINT'); uv.data.foreach_set('vector', np.concatenate([UV, np.zeros((len(UV), 1))], 1).astype(np.float32).ravel()); md = sub.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = 1 if SCHNELL else 0; md.boundary_smooth = 'ALL'; di = sub.modifiers.new('d', 'SOLIDIFY'); di.thickness = .0011; di.offset = -1; di.use_rim = True
def dreiecke(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); n = len(m.vertices); a = np.empty(n*3, np.float32); m.vertices.foreach_get('co', a); b = np.empty(n*3, np.float32); m.vertices.foreach_get('normal', b); t = np.empty(len(m.loop_triangles)*3, np.int32); m.loop_triangles.foreach_get('vertices', t); u = None
    if 'uvx' in m.attributes: u = np.empty(n*3, np.float32); m.attributes['uvx'].data.foreach_get('vector', u); u = u.reshape(-1, 3)[:, :2]
    e.to_mesh_clear(); return a.reshape(-1, 3).astype(float), b.reshape(-1, 3).astype(float), t.reshape(-1, 3), u
fP, fN, fT, fU = dreiecke(sub); DF = gewichte(fP, None, 0, (X, hG, hW), 4); fG, fW = vier(DF); fW = np.round(fW*255)/255; fW[:, 0] += 1-fW.sum(1); MB = np.einsum('vk,vkij->vij', fW, M1[fG]); MI = np.linalg.inv(MB); rP = np.einsum('vij,vj->vi', MI, np.concatenate([fP, np.ones((len(fP), 1))], 1))[:, :3]; rN = np.einsum('vij,vj->vi', MI[:, :3, :3], fN); rN /= np.linalg.norm(rN, axis=1)[:, None]; sag('Stoff fein', len(fP), len(fT))
# ---------- sichtbare Haut: unter Hemd und Hose weg, am Hals an den Kopf angeschlossen
sP, _, _, sF = teile({'kopf_nacken', 'kopf_gesicht'}); hv = BVHTree.FromPolygons(sP.tolist(), sF.tolist()); alt, _, _, _ = teile({'haut'}); kd = KDTree(len(alt)); [kd.insert(p, i) for i, p in enumerate(alt)]; kd.balance(); FC = np.array([P[list(f)].mean(0) for f in F]); arm = ist_arm(FC); al = am_arm(FC); y = FC[:, 1]/S; oben = np.array([kd.find(c)[2] for c in FC]) < .012
weg = np.where(arm, al < .10, (y < 1.33) & (y > .66)) | (y > 1.33) & ~arm & (np.abs(FC[:, 0]) < .16*S) & ~oben; kF = [f for f, w in zip(F, weg) if not w]; ko = netz('haut', P, kF); [setattr(p, 'use_smooth', True) for p in ko.data.polygons]; md = ko.modifiers.new('s', 'SUBSURF'); md.levels = md.render_levels = 1; b = bmesh.new(); b.from_mesh(ko.data); [b.verts.remove(v) for v in list(b.verts) if not v.link_faces]; b.to_mesh(ko.data); b.free(); uP, uN, uT, _ = dreiecke(ko); uG, uW = vier(gewichte(uP, None, 0, (P, kG, kW), 3)); sag('Haut', len(uP), len(uT))
# ---------- Schreiben: Anzahl, 40 Byte je Ecke, Indizes
def pack(P, N, GI, WE, U, m):
    z = np.zeros(len(P), np.dtype([('p', '<f4', 3), ('n', '<i2', 3), ('m', '<u2'), ('g', 'u1', 4), ('w', 'u1', 4), ('u', '<f4', 2), ('c', '<u4')])); z['p'] = P; z['n'] = np.round(N*32767); z['m'] = m; w = np.round(WE*255).astype(int); w[:, 0] += 255-w.sum(1); z['g'] = GI; z['w'] = np.clip(w, 0, 255); z['u'] = U if U is not None else 0; z['c'] = 0xffffffff; return z
a = pack(rP, rN, fG, fW, fU, 1); h = pack(uP, uN, uG, uW, None, 0); I = np.concatenate([fT.ravel(), uT.ravel()+len(a)]).astype('<u4')
with open(ZIEL, 'wb') as o: o.write(struct.pack('<4I', len(a)+len(h), len(I), fT.size, 0)); o.write(a.tobytes()); o.write(h.tobytes()); o.write(I.tobytes())
sag('geschrieben', ZIEL, len(a)+len(h), len(I)//3)
