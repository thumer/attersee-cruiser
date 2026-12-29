"""Menschen auf der Bar und auf fremden Booten: zwei Maenner, zwei Frauen, je sitzend, stehend und im Boot, dazu Fernfassungen.
Koerper: Blender Studio Human Base Meshes (CC0). blender -b --factory-startup --python pc/werkzeug/gaeste.py -- human_base_meshes_bundle.blend ziel.glb
Danach: python tools/glb_tausch.py app/assets/orte.glb ziel.glb      Koerperachsen: x links, -y vorne, z oben"""
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HBM, ZIEL = sys.argv[sys.argv.index('--')+1:][:2]; rg = np.random.default_rng(11); L = np.linalg.norm
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
FARBE = dict(gasthaut_a=(.50, .285, .190, .46), gasthaut_b=(.42, .225, .140, .46), gasthaut_c=(.53, .310, .215, .44), gasthaut_d=(.46, .255, .165, .44), gasthaut_lippe=(.42, .165, .130, .38), gastauge=(.62, .58, .54, .12), gastiris=(.060, .035, .018, .1), kunststoff_schwarz=(.014, .014, .015, .5), linsenlack=(.010, .009, .010, .05), haar=(.05, .032, .022, .5), hemd=(.75, .75, .75, .85), hose=(.05, .08, .16, .9), flasche_braun=(.085, .028, .008, .08), etikett_gelb=(.68, .42, .03, .6), saft=(.72, .26, .015, .2), stahl=(.60, .61, .62, .25), seil=(.62, .60, .54, .9))
M = {}
def mat(n):
    if n not in M: m = M[n] = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*FARBE[n][:3], 1); b.inputs['Roughness'].default_value = FARBE[n][3]; b.inputs['Metallic'].default_value = float(n == 'stahl')
    return M[n]
J = {'becken': ((0, .005, .90), (0, -.01, 1.00), None), 'bauch': ((0, -.01, 1.00), (0, -.005, 1.14), 'becken'), 'brust': ((0, -.005, 1.14), (0, .025, 1.375), 'bauch'), 'hals': ((0, .025, 1.375), (0, -.005, 1.475), 'brust'), 'kopf': ((0, -.005, 1.475), (0, -.03, 1.684), 'hals')}
FI = dict(z=((.412, -.1235, .811), (.4193, -.1491, .7801), (.420, -.162, .760), (.415, -.1655, .738)), m=((.4244, -.1122, .798), (.4285, -.126, .762), (.4328, -.138, .737), (.429, -.1445, .715)), r=((.4235, -.0885, .791), (.4299, -.0997, .7548), (.428, -.1077, .7308), (.423, -.1115, .710)), k=((.414, -.0676, .787), (.4211, -.0643, .755), (.4236, -.0625, .7365), (.422, -.066, .719)), d=((.374, -.105, .852), (.3688, -.1395, .8335), (.3713, -.163, .8167), (.366, -.1755, .800)))
for s, k in (('L', 1), ('R', -1)):
    J.update({f'schulter.{s}': ((k*.03, .0, 1.36), (k*.165, .012, 1.335), 'brust'), f'oberarm.{s}': ((k*.165, .012, 1.335), (k*.302, .004, 1.065), f'schulter.{s}'), f'unterarm.{s}': ((k*.302, .004, 1.065), (k*.378, -.070, .860), f'oberarm.{s}'), f'hand.{s}': ((k*.378, -.070, .860), (k*.413, -.098, .797), f'unterarm.{s}'),
              f'oberschenkel.{s}': ((k*.092, .0, .885), (k*.132, -.005, .475), 'becken'), f'unterschenkel.{s}': ((k*.132, -.005, .475), (k*.165, .062, .085), f'oberschenkel.{s}'), f'fuss.{s}': ((k*.165, .062, .085), (k*.195, -.055, .02), f'unterschenkel.{s}')})
    for f, g in FI.items():
        for i in range(3): J[f'{f}{i}.{s}'] = (tuple(np.multiply(g[i], (k, 1, 1))), tuple(np.multiply(g[i+1], (k, 1, 1))), f'{f}{i-1}.{s}' if i else f'hand.{s}')
NAMEN = list(J); NR = {n: i for i, n in enumerate(NAMEN)}
# ---------- Koerper laden: Orte und Normalen aus Stufe 2 der Bildhauerei, Netz aus der Grundstufe
KN = {g: f'GEO-body_{g}_realistic' for g in ('male', 'female')}
with bpy.data.libraries.load(HBM) as (a, b): b.objects = [n for n in a.objects if n in KN.values() or any(n.startswith(k+'.eye') for k in KN.values())]
K = {}
for g, n in KN.items():
    o = bpy.data.objects[n]; bpy.context.collection.objects.link(o); loc = np.array(o.location); o.location = (0, 0, 0); mo = o.modifiers[0]; mo.levels = 2; bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = e.to_mesh(); nv = len(o.data.vertices); V = np.empty(len(em.vertices)*3, np.float32); em.vertices.foreach_get('co', V); N_ = np.empty(len(em.vertices)*3, np.float32); em.vertices.foreach_get('normal', N_); V = V.reshape(-1, 3)[:nv].astype(float); N_ = N_.reshape(-1, 3)[:nv].astype(float); e.to_mesh_clear()
    F = [tuple(p.vertices) for p in o.data.polygons]; fs = np.empty(len(F), np.int32); o.data.attributes['.sculpt_face_set'].data.foreach_get('value', fs); o.modifiers.clear(); [setattr(o.data.vertices[i], 'co', V[i]) for i in range(nv)]
    au = []
    for s in 'LR': q = bpy.data.objects[f'{n}.eye.{s}']; bl = (Vector(q.location) if abs(q.location.x) < .1 and q.parent else Vector(q.location)-Vector(loc)); Q = np.array([v.co for v in q.data.vertices])*.862; au.append((np.array(bl), Q, [tuple(p.vertices) for p in q.data.polygons]))
    K[g] = dict(o=o, V=V, N=N_, F=F, fs=fs, au=au, J=J)
m, f = K['male'], K['female']; assert [set(q) for q in m['F']] == [set(q) for q in f['F']]; kd = KDTree(len(m['V'])); [kd.insert(v, i) for i, v in enumerate(m['V'])]; kd.balance()
def um(p):      # Gelenk des Mannes auf die Frau uebertragen: gleiche Netznummern in der Umgebung
    r = kd.find(p)[2]*1.7+.012; I = [i for _, i, _ in kd.find_range(p, r)]; A = np.c_[m['V'][I], np.ones(len(I))]; X = np.linalg.lstsq(A.T@A+1e-5*np.eye(4), A.T@f['V'][I]+1e-5*np.eye(4)[:, :3], rcond=None)[0]; return tuple(np.r_[p, 1]@X)
f['J'] = {k: (um(h), um(t), p) for k, (h, t, p) in J.items()}; print('Augen', [np.round(a[0], 3).tolist() for q in (m, f) for a in q['au']], 'Knie Frau', np.round(f['J']['unterschenkel.L'][0], 3))
# Gewichte einmal am Mann
ad = bpy.data.armatures.new('s'); A = bpy.data.objects.new('s', ad); bpy.context.collection.objects.link(A); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT')
for n, (h, t, p) in J.items():
    e = ad.edit_bones.new(n); e.head, e.tail = h, t
    if p: e.parent = ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); m['o'].select_set(True); A.select_set(True); bpy.context.view_layer.objects.active = A; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
W = np.zeros((len(m['V']), len(NAMEN))); gi = {g.index: NR[g.name] for g in m['o'].vertex_groups if g.name in NR}
for v in m['o'].data.vertices:
    for g in v.groups:
        if g.group in gi: W[v.index, gi[g.group]] = g.weight
Z = m['V'][:, 2]; hoch = np.clip((Z-1.435-np.clip(-m['V'][:, 1]-.03, 0, .1)*-.35)/.045, 0, 1)*(np.abs(m['V'][:, 0]) < .13); W *= (1-hoch)[:, None]; W[:, NR['kopf']] += hoch; W[W < .01] = 0
le = W.sum(1) < 1e-3; print('ohne Gewicht', le.sum()); W[le] = [W[~le][np.argmin(L(m['V'][~le]-p, axis=1))] for p in m['V'][le]] if le.any() else 0; W /= W.sum(1)[:, None]
# ---------- Haltung: Drehung je Knochen aus Zielrichtungen, dann Dual-Quaternion-Haut
qv = lambda q, v: np.array(q @ Vector(v))
def drehe(a, b): return Vector(a).rotation_difference(Vector(b))
class Haltung:
    def __init__(s, k, gross): s.J, s.R, s.H, s.k = k['J'], {}, {}, k
    def ruhe(s, n): h, t, _ = s.J[n]; v = np.subtract(t, h); return v/L(v)
    def folge(s, n):      # Lage aus dem Elternknochen
        h, t, p = s.J[n]; s.R.setdefault(n, s.R[p] if p else Quaternion()); s.H[n] = s.H[p]+qv(s.R[p], np.subtract(h, s.J[p][0])) if p else np.array(h, float)
    def lauf(s, vor):      # vor: Knochen -> Funktion(Haltung) -> Quaternion
        for n in NAMEN:
            p = s.J[n][2]; s.folge(n)
            if n in vor: s.R[n] = vor[n](s) if callable(vor[n]) else vor[n]
            elif p: s.R[n] = s.R[p]
        return s
    def richte(s, n, ziel, dreh=0): p = s.J[n][2]; e = s.R[p]; a = qv(e, s.ruhe(n)); q = drehe(a, ziel) @ e; return Quaternion(Vector(ziel).normalized(), dreh) @ q
    def haut(s, V, N, w):
        B = np.array([s.R[n] for n in NAMEN]); T = np.array([s.H[n]-qv(s.R[n], s.J[n][0]) for n in NAMEN]); mul = lambda a, b: np.stack([a[..., 0]*b[..., 0]-a[..., 1]*b[..., 1]-a[..., 2]*b[..., 2]-a[..., 3]*b[..., 3], a[..., 0]*b[..., 1]+a[..., 1]*b[..., 0]+a[..., 2]*b[..., 3]-a[..., 3]*b[..., 2], a[..., 0]*b[..., 2]-a[..., 1]*b[..., 3]+a[..., 2]*b[..., 0]+a[..., 3]*b[..., 1], a[..., 0]*b[..., 3]+a[..., 1]*b[..., 2]-a[..., 2]*b[..., 1]+a[..., 3]*b[..., 0]], -1)
        D = .5*mul(np.c_[np.zeros(len(T)), T], B); piv = B[w.argmax(1)]; vz = np.sign(piv@B.T+1e-12); wq = w*vz; b = wq@B; d = wq@D; l = L(b, axis=1)[:, None]; b /= l; d /= l; ko = b*[1, -1, -1, -1]; rot = lambda v: v+2*np.cross(b[:, 1:], np.cross(b[:, 1:], v)+b[:, :1]*v); return rot(V)+2*mul(d, ko)[:, 1:], rot(N)
def arm(sd, hand, ellbogen, finger=None, flach=None):      # Zwei-Knochen-Arm: Handgelenk an Ziel, Ellbogen in Richtung eines Hinweises
    k = 1 if sd == 'L' else -1; oa, ua, ha = f'oberarm.{sd}', f'unterarm.{sd}', f'hand.{sd}'
    def ziele(s):
        S = s.H[oa]; a = L(np.subtract(s.J[oa][1], s.J[oa][0])); b = L(np.subtract(s.J[ua][1], s.J[ua][0])); d = np.array(hand)-S; l = min(L(d), (a+b)*.995); d = d/L(d); x = (a*a-b*b+l*l)/(2*l); h = math.sqrt(max(0, a*a-x*x)); e = np.array(ellbogen, float); e -= d*(e@d); e /= L(e); E = S+d*x+e*h; return E-S, S+d*l-E
    def r_hand(s):      # Fingerrichtung und Handflaeche
        if finger is None: return s.R[ua]
        g = s.J; w = np.array(g[ha][0]); z, kl = np.array(g[f'z0.{sd}'][0]), np.array(g[f'k0.{sd}'][0]); fi = (np.array(g[f'm0.{sd}'][0])-w); fi /= L(fi); no = np.cross(z-w, kl-w); no /= L(no); no *= -np.sign(no[0]*k); no -= fi*(no@fi); no /= L(no); zi = np.array(finger, float); zi /= L(zi); zn = np.array(flach, float); zn -= zi*(zn@zi); zn /= L(zn); A = Matrix(np.stack([fi, no, np.cross(fi, no)], 1).tolist()); B = Matrix(np.stack([zi, zn, np.cross(zi, zn)], 1).tolist()); return (B @ A.transposed()).to_quaternion()
    return {oa: lambda s: s.richte(oa, ziele(s)[0]), ua: lambda s: s.richte(ua, ziele(s)[1]), ha: r_hand}
def greif(sd, w, daumen=.25):      # Finger beugen
    d = {}
    for f_ in 'zmrk':
        for i in range(3):
            def g(s, f_=f_, i=i, n=f'{f_}{i}.{sd}'):
                a = np.subtract(s.J[f'z0.{sd}'][0], s.J[f'k0.{sd}'][0]); a /= L(a); h = s.R[s.J[n][2]]; ax = qv(h, a); k = 1 if sd == 'L' else -1; return Quaternion(Vector(ax), -k*w*(.75, 1.05, .7)[i]*(1, 1.05, 1.12, 1.2)['zmrk'.index(f_)]) @ h
            d[f'{f_}{i}.{sd}'] = g
    for i in range(3):
        def g(s, n=f'd{i}.{sd}'): h = s.R[s.J[n][2]]; a = np.subtract(s.J[f'm0.{sd}'][0], s.J[f'hand.{sd}'][0]); k = 1 if sd == 'L' else -1; return Quaternion(Vector(qv(h, a/L(a))), k*daumen) @ h
        d[f'd{i}.{sd}'] = g
    return d
def beine(vor, sp, knie, fuss=(0, -1, -.12)):      # Oberschenkel nach vorne, Neigung vor, Spreizung sp, Unterschenkelneigung knie
    d = {}
    for s_, k in (('L', 1), ('R', -1)):
        v_, sp_, kn_ = [x[0 if k > 0 else 1] if isinstance(x, tuple) else x for x in (vor, sp, knie)]
        d[f'oberschenkel.{s_}'] = lambda s, n=f'oberschenkel.{s_}', z=(k*math.sin(sp_), -math.cos(sp_)*math.cos(v_), -math.sin(v_)): s.richte(n, z); d[f'unterschenkel.{s_}'] = lambda s, n=f'unterschenkel.{s_}', z=(k*math.sin(sp_)*.25, -math.sin(kn_), -math.cos(kn_)): s.richte(n, z); d[f'fuss.{s_}'] = lambda s, n=f'fuss.{s_}', z=(k*(math.sin(sp_)*.6+.08), *fuss[1:]): s.richte(n, z)
    return d
qx = lambda a: Quaternion((1, 0, 0), a); qy = lambda a: Quaternion((0, 1, 0), a); qz = lambda a: Quaternion((0, 0, 1), a)
def rumpf(vor, runden=0, kopf=(0, 0, 0), seit=0, dreh=0):      # vor > 0: nach vorne gelehnt
    b = qx(vor); return {'becken': qx(vor*.6) @ qy(seit), 'bauch': qz(dreh*.5) @ qx(vor+runden*.5), 'brust': qz(dreh) @ qx(vor+runden), 'hals': qz(dreh+kopf[0]*.4) @ qx(vor*.6+runden*.6+kopf[1]*.4), 'kopf': qz(dreh+kopf[0]) @ qy(kopf[2]) @ qx(kopf[1])}
# ---------- Teile im Ruhezustand
class Teil:
    def __init__(s, V, F, w, m, N=None): s.V, s.F, s.w, s.m, s.N = np.array(V, float), F, w, m, N
def normalen(V, F):
    bm = bmesh.new(); v = [bm.verts.new(p) for p in V]; [bm.faces.new([v[i] for i in q]) for q in F if len(set(q)) > 2]; bm.normal_update(); N = np.array([x.normal for x in v]); bm.free(); return N
def schnitt(k, wahl, ebenen):      # Stueck des Koerpers: Flaechenauswahl, dann Ebenen (Punkt, Normale nach aussen, Bereich)
    bm = bmesh.new(); ur = bm.verts.layers.int.new('ur'); v = [bm.verts.new(p) for p in k['V']]
    for i, x in enumerate(v): x[ur] = i
    for q in k['F']:
        if wahl(k['V'][list(q)].mean(0), q): bm.faces.new([v[i] for i in q])
    [bm.verts.remove(x) for x in v if not x.link_faces]
    for co, no, wo in ebenen:
        fl = [q for q in bm.faces if wo is None or wo(np.array(q.calc_center_median()))]; ed = list({e for q in fl for e in q.edges}); ve = list({x for q in fl for x in q.verts}); r = bmesh.ops.bisect_plane(bm, geom=fl+ed+ve, plane_co=co, plane_no=no, clear_outer=False, clear_inner=False); weg = [q for q in bm.faces if (wo is None or wo(np.array(q.calc_center_median()))) and (q.calc_center_median()-Vector(co)).dot(Vector(no)) > 0]; bmesh.ops.delete(bm, geom=weg, context='FACES')
    [bm.verts.remove(x) for x in list(bm.verts) if not x.link_faces]; rest = set(bm.verts); gr = []      # groesstes Stueck
    while rest:
        s = [rest.pop()]; g = {s[0]}
        while s:
            for e in s.pop().link_edges:
                for x in e.verts:
                    if x in rest: rest.discard(x); g.add(x); s.append(x)
        gr.append(g)
    g = max(gr, key=len); [bm.verts.remove(x) for x in list(bm.verts) if x not in g]; bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0009); bm.verts.index_update(); return bm
def stoff(k, bm, m, weit, glatt=10, saum=.009, falte=.0, seed=0):      # aus dem Stueck Stoff machen: glaetten, weiten, Saum umschlagen
    bm.verts.ensure_lookup_table(); V = np.array([v.co for v in bm.verts]); nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; ra = np.array([v.is_boundary for v in bm.verts]); rn = [[e.other_vert(v).index for e in v.link_edges if e.is_boundary] for v in bm.verts]
    for _ in range(glatt): V = np.array([.5*V[i]+.5*V[rn[i] if ra[i] and rn[i] else nb[i]].mean(0) for i in range(len(V))])
    F = [[v.index for v in q.verts] for q in bm.faces]; N = normalen(V, F); bv = BVHTree.FromPolygons([Vector(p) for p in k['V']], k['F']); w0 = weit(V); aus = np.zeros(len(V))
    for i, p in enumerate(V): c, n, _, _ = bv.find_nearest(Vector(p)); aus[i] = max(0, -(Vector(p)-c).dot(n))      # beim Glaetten eingesunkene Stellen wieder heben
    if falte: V_ = V; r = np.random.default_rng(seed); w0 = w0+falte*sum(np.sin(V_@(r.normal(0, 1, 3)*[34, 34, 16])+r.uniform(0, 6)) for _ in range(5))/2.2
    V = V+N*(w0+aus)[:, None]; w = np.array([W[kv(k).find(p)[1]] for p in V]); w = np.array([.4*w[i]+.6*w[nb[i]].mean(0) for i in range(len(w))]); w /= w.sum(1)[:, None]
    ke = [(e.verts[0].index, e.verts[1].index) for e in bm.edges if e.is_boundary]; I = sorted({i for e in ke for i in e}); nr = {i: len(V)+j for j, i in enumerate(I)}; V = np.r_[V, V[I]-N[I]*saum]; w = np.r_[w, w[I]]; F += [[a, b, nr[b], nr[a]] for a, b in ke]; bm.free(); return Teil(V, F, w, m)
def kv(k):
    if 'kd' not in k: q = k['kd'] = KDTree(len(k['V'])); [q.insert(v, i) for i, v in enumerate(k['V'])]; q.balance()
    return k['kd']
def band(k, P, r, m, nah=.002, n=6, breit=1):      # Traeger, der auf der Haut liegt
    bv = BVHTree.FromPolygons([Vector(p) for p in k['V']], k['F']); Q, NN = [], []
    for i in range(len(P)-1):
        for t in np.linspace(0, 1, 9)[: None if i == len(P)-2 else -1]: c, no, _, _ = bv.find_nearest(Vector(np.array(P[i])*(1-t)+np.array(P[i+1])*t)); Q.append(np.array(c)+np.array(no)*nah); NN.append(np.array(no))
    Q = np.array(Q); Q[1:-1] = .5*Q[1:-1]+.25*(Q[:-2]+Q[2:]); V, F = [], []; t = np.gradient(Q, axis=0); w = []
    for i in range(len(Q)): b = np.cross(t[i], NN[i]); b /= L(b); V += [Q[i]+(b*math.cos(j*2*math.pi/n)*breit+NN[i]*math.sin(j*2*math.pi/n))*r for j in range(n)]; w += [W[kv(k).find(Q[i])[1]]]*n
    for i in range(len(Q)-1): F += [[i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j] for j in range(n)]
    return Teil(V, F, np.array(w), m)
KOPF = np.eye(len(NAMEN))[NR['kopf']]; starr = lambda V, F, m, N=None: Teil(V, F, np.tile(KOPF, (len(V), 1)), m, N)
# ---------- Haare, Brauen, Brille, Augen am Kopf
def haaransatz(k, p): d = p-k['auge']; y = p[..., 1]; return p[..., 2]-k['auge'][2]-np.interp(y, [-.16, -.125, -.095, -.078, -.066, -.055, -.022, -.008, .012, .03, .09], [.066, .064, .056, .034, .004, .014, .016, -.006, -.046, -.058, -.062])
def kopf_teile(k, frisur, brille, bart):
    e = k['auge']; V = k['V']; mitte = np.array([0, -.045, e[2]+.028]); T = []; bv = BVHTree.FromPolygons([Vector(p) for p in V], k['F'])
    def flaeche(d): d = d/L(d); h = bv.ray_cast(Vector(mitte+d*.25), Vector(-d)); return (np.array(h[0]), np.array(h[1])) if h[0] else (mitte+d*.1, d)
    F = np.array([q for q in k['F'] if len(q) == 4]); C = V[F].mean(1); A = L(np.cross(V[F[:, 2]]-V[F[:, 0]], V[F[:, 3]]-V[F[:, 1]]), axis=1)/2; ohr = (np.abs(C[:, 0]) > .066) & (C[:, 2] < e[2]+.012) & (C[:, 1] < -.012); ok = (haaransatz(k, C) > 0) & (C[:, 2] > e[2]-.07) & (np.abs(C[:, 0]) < .1) & ~ohr
    # dunkle Kappe unter den Haaren
    ii = np.where(ok & (haaransatz(k, C) > .004))[0]; no = k['N']; u = np.unique(F[ii]); nr = {x: i for i, x in enumerate(u)}; kap = starr(V[u]+no[u]*(.0035 if frisur == 'kurz' else .006), [[nr[x] for x in F[i]] for i in ii], 'haar'); T.append(kap)
    def baender(P, breit, spitz=.25):      # P: (n, k, 3) Strahnen -> flache Baender
        n, kk = P.shape[:2]; t = np.gradient(P, axis=1); t /= L(t, axis=2)[..., None]+1e-9; aus = P-mitte; aus /= L(aus, axis=2)[..., None]; q = np.cross(t, aus); q /= L(q, axis=2)[..., None]+1e-9; w = rg.uniform(-.7, .7, (n, 1, 1)); q = q*np.cos(w)+np.cross(t, q)*np.sin(w); b = np.asarray(breit)*(np.linspace(1, spitz, kk)[None, :, None]); X = np.stack([P-q*b, P+q*b], 2).reshape(-1, 3); nn = np.cross(q, t); nn *= np.sign((nn*aus).sum(2))[..., None]+1e-9; nn = np.repeat(nn+aus*.5, 2, 1).reshape(-1, 3); nn /= L(nn, axis=1)[:, None]; i = (np.arange(n)[:, None]*kk*2+np.arange(kk-1)*2).ravel(); return starr(X, np.stack([i, i+1, i+3, i+2], 1).tolist(), 'haar', nn)
    pr = A*ok; pr /= pr.sum()
    def wurzeln(n): i = rg.choice(len(F), n, p=pr); a, b = rg.random((2, n, 1)); q = V[F[i]]; P = (q[:, 0]*(1-a)+q[:, 1]*a)*(1-b)+(q[:, 3]*(1-a)+q[:, 2]*a)*b; N = no[F[i]].mean(1); g = haaransatz(k, P)+rg.normal(0, .003, n) > .0; return P[g], N[g]/L(N[g], axis=1)[:, None]
    if frisur == 'kurz':
        P, N = wurzeln(5200); n = len(P); oben = np.clip((P[:, 2]-e[2]-.03)/.06, 0, 1)[:, None]; l = (.010+.026*oben)*rg.uniform(.7, 1.2, (n, 1)); wirbel = np.array([.02, .03, e[2]+.105]); weg = P-wirbel; weg /= L(weg, axis=1)[:, None]; weg = weg*.8+[.25, -.5, .1]*oben+rg.normal(0, .22, (n, 3)); weg -= N*(weg*N).sum(1)[:, None]; weg += [0, 0, -.35]*(1-oben); d = N*.55+weg*.9; d /= L(d, axis=1)[:, None]; t = np.linspace(0, 1, 4)[None, :, None]; X = P[:, None]+d[:, None]*l[:, None]*t+(weg*.35-N*.28)[:, None]*l[:, None]*t*t; T.append(baender(X, .00085))
    else:
        zopf = np.array([0, .058, e[2]+.062]) if frisur == 'zopf' else None; P, N = wurzeln(2600); n = len(P); X = np.zeros((n, 8, 3)); tt = np.linspace(0, 1, 8)
        for i in range(n):
            r0 = P[i]-mitte
            if zopf is not None:      # glatt nach hinten zum Zopfansatz
                z = zopf-mitte; a = r0/L(r0); b = z/L(z); w = math.acos(np.clip(a@b, -1, 1)); hub = rg.uniform(.003, .010)
                for j, t in enumerate(tt): d = (a*math.sin((1-t)*w)+b*math.sin(t*w))/max(1e-4, math.sin(w)); X[i, j] = flaeche(d)[0]+d/L(d)*hub*min(1, t*4) if j else P[i]
            else:      # offen: vom Scheitel herab, dann frei fallend
                sd = np.sign(P[i, 0]-.012) or 1; hub = rg.uniform(.004, .020); az = math.atan2(r0[1]+.0, r0[0]); laenge = rg.uniform(.80, 1.05)*.30; p = P[i].copy(); X[i, 0] = p; s = laenge/7; aus = np.array([math.cos(az), math.sin(az), 0]); vorne = r0[1] < -.02
                if vorne: aus = aus*[1, .15, 0]+[sd*.9, .55, 0]; aus /= L(aus)
                for j in range(1, 8):
                    q = p-mitte; q /= L(q); ab_ = np.array([0, 0, -1])+aus*(.55 if j < 3 else .0); ab_ -= q*(ab_@q) if p[2] > e[2]-.02 else 0; ab_ /= L(ab_); p = p+ab_*s
                    if p[2] > e[2]-.10:
                        o_, _ = flaeche(p-mitte); mi = L(o_-mitte)+hub*min(1, j/2); r_ = p-mitte
                        if L(r_) < mi: p = mitte+r_/L(r_)*mi
                    elif abs(p[0]) < .085: p[1] = max(p[1], .035+hub)
                    X[i, j] = p
                    if j > 3: X[i, j] = p+np.array([math.sin(j*1.1+i % 7)*.004, math.cos(j*.9+i % 5)*.004, 0])
        T.append(baender(X, .0011, .5))
        if zopf is not None:
            n = 420; a = rg.uniform(0, 6.283, n); r = np.sqrt(rg.random(n)); t = np.linspace(0, 1, 12)[None, :]; dick = (.017*(1-.25*t)*(.6+.9*np.sin(np.clip(t*1.25, 0, 1)*math.pi)**.6))*r[:, None]; X = np.stack([np.cos(a)[:, None]*dick+.012*np.sin(t*3), zopf[1]+.012+.055*np.sin(np.clip(t*2.2, 0, 1)*1.57)-.03*t+np.sin(a)[:, None]*dick, zopf[2]+.010-.23*t**1.15*rg.uniform(.8, 1.05, (n, 1))+.02*np.sin(t*3.14)], 2); T.append(baender(X, .0012, .5)); w = np.linspace(0, 6.283, 13); R = [[zopf+np.array([math.cos(x)*.019, .012+dy, math.sin(x)*.019+.004]) for x in w] for dy in (-.006, .0, .006)]; T.append(starr(np.array(R).reshape(-1, 3), [[i*13+j, i*13+j+1, i*13+14+j, i*13+13+j] for i in range(2) for j in range(12)], 'hemd'))
    for sd in (-1, 1):      # Augenbrauen
        n = 150; u = rg.random(n); x = sd*(.012+.043*u); z = e[2]+.0195+.0065*np.sin(u*2.4)-.004*u**3+rg.normal(0, .0016, n)*(1.2-u*.7); P = np.array([(h[0][:] if (h := bv.ray_cast(Vector((a, -.3, b)), Vector((0, 1, 0))))[0] else (a, -.14, b)) for a, b in zip(x, z)]); d = np.stack([sd*(.6+.4*u), np.full(n, -.12)+.25*u, .75-1.0*u], 1)+rg.normal(0, .15, (n, 3)); d /= L(d, axis=1)[:, None]; T.append(baender(P[:, None]+np.array([0, -.0008, 0])+d[:, None]*np.linspace(0, .0085, 3)[None, :, None], .00045 if bart else .00035))
    if bart:      # Dreitagebart
        g = (C[:, 2] < e[2]-.052) & (C[:, 2] > e[2]-.135) & (C[:, 1] < -.045) & (C[:, 1] > -.2) & ~np.isin(k['fs'][[i for i, q in enumerate(k['F']) if len(q) == 4]], (7, 8)); pp = A*g; pp /= pp.sum(); i = rg.choice(len(F), 1700, p=pp); a, b = rg.random((2, 1700, 1)); q = V[F[i]]; P = (q[:, 0]*(1-a)+q[:, 1]*a)*(1-b)+(q[:, 3]*(1-a)+q[:, 2]*a)*b; N = no[F[i]].mean(1); d = N*.6+[0, 0, -.8]+rg.normal(0, .2, (1700, 3)); d /= L(d, axis=1)[:, None]; T.append(baender(P[:, None]+d[:, None]*np.linspace(0, .0045, 3)[None, :, None], .0004))
    for c, Q, FQ in k['au']:
        w = Q/L(Q, axis=1)[:, None]; bl = w@np.array([0, -1, -.03]); f_ = np.array([bl[list(q)].mean() for q in FQ])
        for m_, g in (('gastauge', f_ <= .915), ('gastiris', (f_ > .915) & (f_ <= .985)), ('kunststoff_schwarz', f_ > .985)): T.append(starr(Q+c, [q for q, j in zip(FQ, g) if j], m_, w))
    if brille:
        y0 = -.1535 if k is K['male'] else -.1525; ny = lambda x: y0+2.6*x*x
        for sd in (-1, 1):
            w = np.linspace(0, 6.283, 29)[:-1]; rx, rz = .0275, .0215 if brille == 1 else .0245; X = lambda r: np.array([(sd*.0335+r*rx*np.sign(math.cos(a))*abs(math.cos(a))**.75, 0, e[2]-.004+r*rz*np.sign(math.sin(a))*abs(math.sin(a))**.75) for a in w]); R = [X(r) for r in (.02, .5, 1)]; P = np.concatenate(R); P[:, 1] = ny(P[:, 0]); n = len(w); T.append(starr(P, [[i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j] for i in range(2) for j in range(n)], 'linsenlack')); T.append(rohr(np.r_[P[2*n:], P[2*n:2*n+1]], .0016, 'kunststoff_schwarz')); xb = sd*.0615; T.append(rohr(np.array([(xb-sd*.001, ny(xb), e[2]+.004), (sd*.0735, y0+.022, e[2]+.004), (sd*.0765, -.075, e[2]+.004), (sd*.0785, -.040, e[2]+.002), (sd*.079, -.022, e[2]-.012)]), .0019, 'kunststoff_schwarz'))
        T.append(rohr(np.array([(-.0075, ny(.007)-.001, e[2]+.003), (0, ny(0)-.003, e[2]+.006), (.0075, ny(.007)-.001, e[2]+.003)]), .0017, 'kunststoff_schwarz'))
    return T
def rohr(P, r, m, n=6, w=None):
    t = np.gradient(P, axis=0); t /= L(t, axis=1)[:, None]; V, F, up = [], [], np.array([.1, .2, 1.])
    for i in range(len(P)): a = np.cross(t[i], up); a /= L(a); b = np.cross(t[i], a); up = b if abs(t[i]@up) > .9 else up; V += [P[i]+(a*math.cos(j*2*math.pi/n)+b*math.sin(j*2*math.pi/n))*r for j in range(n)]
    return starr(V, [[i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j] for i in range(len(P)-1) for j in range(n)], m)
def drehkoerper(pr, n=18): return np.array([(r*math.cos(j*2*math.pi/n), r*math.sin(j*2*math.pi/n), z) for r, z in pr for j in range(n)]), [[i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j] for i in range(len(pr)-1) for j in range(n)]
# ---------- Kleidung
armg = lambda q: W[list(q)][:, [i for n, i in NR.items() if n[0:3] in ('obe', 'unt', 'han') and 'schenkel' not in n or n[1:3] in ('0.', '1.', '2.')]].sum(1).mean()
being = lambda x: abs(x[0]) < .27
def tshirt(k, seed):
    g = k['J']; S, E = np.array(g['oberarm.L'][0]), np.array(g['oberarm.L'][1]); d = (E-S)/L(E-S); h = g['hals'][0][2]; b = g['becken'][0][2]; ab = S+d*.175; ob = lambda sd: (lambda c: c[0]*sd > S[0]-.01 and (c-S*[sd, 1, 1])@(d*[sd, 1, 1]) > .05 and c[2] > E[2]-.02)
    bm = schnitt(k, lambda c, q: c[2] > b-.09 and c[2] < h+.09 and not (abs(c[0]) > .20 and c[2] < E[2]+.02), [(tuple(ab), tuple(d), ob(1)), (tuple(ab*[-1, 1, 1]), tuple(d*[-1, 1, 1]), ob(-1)), ((0, 0, h+.018), (0, -.42, 1), lambda c: c[2] > h-.12 and abs(c[0]) < .12), ((0, 0, b-.045), (0, 0, -1), lambda c: c[2] < b+.05)])
    return stoff(k, bm, 'hemd', lambda V: np.where(np.abs(V[:, 0]) > S[0]+.01, .016, .010+.020*np.clip((g['brust'][0][2]-V[:, 2])/.25, 0, 1)), 14, falte=.0022, seed=seed)
def shorts(k, m, unten, seed, oben=.045, eng=1.):
    b = k['J']['becken'][0][2]; bm = schnitt(k, lambda c, q: being(c) and unten-.06 < c[2] < b+.13 and armg(q) < .5, [((0, 0, b+oben), (0, 0, 1), None), ((0, 0, unten), (0, 0, -1), None)]); return stoff(k, bm, m, lambda V: .005+eng*.030*np.clip((b+.02-V[:, 2])/(b-unten), 0, 1)**.8, 9, falte=.0026, seed=seed)
def bikini(k):
    V = k['V']; g = k['J']; b = g['becken'][0][2]; q = (V[:, 2] > 1.05) & (V[:, 2] < 1.28) & (V[:, 0] > .03) & (V[:, 0] < .14); nip = V[q][V[q][:, 1].argmin()]; print('Brust', nip.round(3)); T = []
    for sd in (-1, 1):
        c = nip*[sd, 1, 1]; P = [np.array([c[0]+sd*dx, 0, c[2]+dz]) for dx, dz in ((-.062, -.052), (.070, -.046), (-.006, .092))]; eb = []
        for i in range(3): a, b_ = P[i], P[(i+1) % 3]; n = np.cross(b_-a, [0, 1, 0]); n *= -np.sign(n@(P[(i+2) % 3]-a)); eb.append((tuple(a), tuple(n/L(n)), None))
        T.append(stoff(k, schnitt(k, lambda x, q: x[1] < -.03 and abs(x[0]-c[0]) < .11 and abs(x[2]-c[2]) < .15 and x[0]*sd > -.01, eb), 'hemd', lambda V: np.full(len(V), .0028), 2, .003)); sp = P[2]+[0, c[1]+.02, 0]; T.append(band(k, [sp, (sd*.075, -.02, g['hals'][0][2]-.015), (sd*.045, .045, g['hals'][0][2]+.035), (0, .06, g['hals'][0][2]+.045)], .0022, 'hemd')); T.append(band(k, [P[1]*[1, 0, 1]+[0, c[1]+.05, 0], (sd*.17, -.01, c[2]-.045), (sd*.10, .09, c[2]-.04), (0, .09, c[2]-.038)], .0030, 'hemd', breit=1.6))
    T.append(band(k, [(-.03, nip[1]+.03, nip[2]-.05), (.03, nip[1]+.03, nip[2]-.05)], .0025, 'hemd')); sl = [((0, 0, b+.012), (0, 0, 1), None)]
    for sd in (-1, 1): a, e = np.array([sd*.030, 0, b-.155]), np.array([sd*.165, 0, b-.025]); d = e-a; n = np.array([d[2]*sd, 0, -d[0]*sd]); n /= L(n); sl.append((tuple(a), tuple(n), lambda c, sd=sd: c[0]*sd > .0))
    T.append(stoff(k, schnitt(k, lambda c, q: being(c) and b-.2 < c[2] < b+.09 and armg(q) < .5, sl), 'hemd', lambda V: np.full(len(V), .0030), 2, .003)); return T
def top(k):
    g = k['J']; h, b = g['hals'][0][2], g['becken'][0][2]; bm = schnitt(k, lambda c, q: b-.04 < c[2] < h+.05 and armg(q) < .7, [((0, 0, h-.030), (0, -.55, 1), None), ((.122, 0, 0), (1, 0, .10), lambda c: c[0] > 0 and c[2] > h-.17), ((-.122, 0, 0), (-1, 0, .10), lambda c: c[0] < 0 and c[2] > h-.17), ((0, 0, b+.055), (0, 0, -1), None)]); return stoff(k, bm, 'hemd', lambda V: .0045+.010*np.clip((g['brust'][0][2]-V[:, 2])/.2, 0, 1), 6, falte=.0014, seed=4)
def koerper(k, haut, kleid):      # verdeckte Haut entfernen
    V, F = k['V'], k['F']; weg = np.zeros(len(V), bool)
    for t in kleid:
        if len(t.F) < 200: continue
        bv = BVHTree.FromPolygons([Vector(p) for p in t.V], t.F); ka = {}
        for q in t.F:
            for a, b in zip(q, q[1:]+q[:1]): e = (min(a, b), max(a, b)); ka[e] = ka.get(e, 0)+1
        I = sorted({i for e, n in ka.items() if n == 1 for i in e}); kd_ = KDTree(len(I)); [kd_.insert(t.V[i], i) for i in I]; kd_.balance()
        for i in np.where(~weg)[0]:
            r = bv.ray_cast(Vector(V[i]), Vector(k['N'][i]), .06)
            if r[0] and kd_.find(V[i])[2] > .032: weg[i] = True
    T = []
    for m_, g in ((haut, ~np.isin(k['fs'], (7, 8))), ('gasthaut_lippe', np.isin(k['fs'], (7, 8)))):
        q = [f_ for f_, j in zip(F, g) if j and not weg[list(f_)].all()]; u = np.unique([i for f_ in q for i in f_]); nr = {x: i for i, x in enumerate(u)}; T.append(Teil(V[u], [[nr[i] for i in f_] for f_ in q], W[u], m_, k['N'][u]))
    return T
for g, k in K.items(): k['auge'] = np.array([0, k['au'][0][0][1], k['au'][0][0][2]])
bk = {g: K[g]['J']['becken'][0][2] for g in K}
kl_a = [tshirt(m, 1), shorts(m, 'hose', .585, 2)]; kl_b = [shorts(m, 'hemd', .60, 3, .03)]; kl_c = bikini(f); kl_d = [top(f), shorts(f, 'hose', .66, 5, .06, .6)]
MENSCH = [('', m, 1.075, koerper(m, 'gasthaut_a', kl_a)+kl_a+kopf_teile(m, 'kurz', 1, True), kl_a), ('2', m, 1.055, koerper(m, 'gasthaut_b', kl_b)+kl_b+kopf_teile(m, 'kurz', 0, False), kl_b), ('3', f, 1.035, koerper(f, 'gasthaut_c', kl_c)+kl_c+kopf_teile(f, 'zopf', 2, False), kl_c), ('4', f, 1.05, koerper(f, 'gasthaut_d', kl_d)+kl_d+kopf_teile(f, 'offen', 0, False), kl_d)]
# ---------- Haltungen. Alle Ziele in Koerpermassen (ohne Groesse); sitzend: Tischplatte etwa bei z = Becken + .13
def sitzend(v, k):
    b = k['J']['becken'][0][2]; t = b+.115; d = {}
    if v == 0: d |= rumpf(.10, .10, (.25, .02, .03)) | beine((.10, .16), .16, (.10, -.12)) | arm('R', (-.13, -.43, t+.055), (-.8, .5, -.8), (.25, -1, .12), (1, .2, .1)) | greif('R', .55, .1) | arm('L', (.235, -.27, b-.005), (.9, .7, -.4), (-.1, -1, -.25), (.1, 0, -1)) | greif('L', .25)
    if v == 1: d |= rumpf(-.20, .12, (-.35, -.02, -.02)) | beine((.06, .12), (.26, .20), (-.20, .16)) | arm('L', (.275, -.16, b+.105), (.8, .8, -.5), (-.15, -1, -.2), (.1, 0, -1)) | greif('L', .45) | arm('R', (-.10, -.34, t+.03), (-.9, .6, -.7), (.35, -1, .0), (0, .1, -1)) | greif('R', .3)
    if v == 2: d |= rumpf(.22, .16, (.12, -.06, -.05)) | beine(.13, (.07, .05), (.18, .26)) | arm('L', (.07, -.42, t+.035), (.9, .2, -.6), (-1, -.35, .0), (0, .1, -1)) | greif('L', .25) | arm('R', (-.10, -.37, t+.03), (-.9, .2, -.6), (1, -.35, .02), (0, .1, -1)) | greif('R', .25)
    if v == 3: d |= rumpf(.02, .10, (-.22, .06, .06), dreh=.08) | beine(.13, (.05, .10), (-.05, .12)) | arm('R', (-.15, -.40, t+.05), (-.8, .5, -.8), (.3, -1, .1), (1, .2, .1)) | greif('R', .55, .1) | arm('L', (.09, -.22, b+.055), (.9, .6, -.3), (-.7, -.8, -.1), (.1, .1, -1)) | greif('L', .3)
    return d
def stehend(v, k):
    b = k['J']['becken'][0][2]; B = lambda l, r, kl=0, kr=0: {f'oberschenkel.{s_}': (lambda s, n=f'oberschenkel.{s_}', z=(q*x[0], -x[1], -1): s.richte(n, z)) for s_, q, x in (('L', 1, l), ('R', -1, r))} | {f'unterschenkel.{s_}': (lambda s, n=f'unterschenkel.{s_}', z=(q*x[0]*.6, y, -1): s.richte(n, z)) for s_, q, x, y in (('L', 1, l, .10+kl), ('R', -1, r, .10+kr))} | {f'fuss.{s_}': (lambda s, n=f'fuss.{s_}', z=(q*.28, -1, -.52): s.richte(n, z)) for s_, q in (('L', 1), ('R', -1))}
    if v == 0: return rumpf(.02, .06, (.18, .04, 0), .02) | B((.12, .02), (.05, .0)) | arm('R', (-.13, -.27, b+.23), (-.7, .3, -1), (.35, -.9, .30), (1, .3, .05)) | greif('R', .62, .1) | arm('L', (.29, -.05, b-.05), (.3, 1, 0), (.02, -.25, -1), (-1, .1, 0)) | greif('L', .35)
    if v == 1: return rumpf(-.01, .05, (-.15, .0, 0), -.03) | B((.05, .0), (.14, .08), 0, .08) | arm('L', (.30, -.03, b-.05), (.3, 1, 0), (.0, -.2, -1), (-1, .15, 0)) | greif('L', .35) | arm('R', (-.30, -.07, b-.04), (-.3, 1, 0), (0, -.3, -1), (1, .15, 0)) | greif('R', .4)
    if v == 2: return rumpf(.0, .03, (.2, .02, .04), .05) | B((.03, .0), (.12, .12), 0, .14) | arm('L', (.175, -.045, b+.055), (1, .55, 0), (-.55, -.75, -.35), (-.75, .6, -.1)) | greif('L', .3) | arm('R', (-.265, -.05, b-.04), (-.3, 1, 0), (0, -.3, -1), (1, .15, 0)) | greif('R', .35)
    return rumpf(.02, .05, (-.2, .05, -.03), -.03) | B((.13, .05), (.03, .0), .06, 0) | arm('L', (.12, -.25, b+.20), (.7, .3, -1), (-.35, -.9, .30), (-1, .3, .05)) | greif('L', .6, .1) | arm('R', (-.12, -.16, b+.13), (-.9, .3, -.8), (.9, -.3, .1), (.2, 1, 0)) | greif('R', .3)
def boot(v, k):
    b = k['J']['becken'][0][2]; w = .16+.03*(v % 2); return rumpf((-.06, .02, -.04, .0)[v], .10, ((.1, -.15, .2, -.1)[v], .03, 0)) | beine(.02, (.14, .06, .05, .08)[v], (1.12, 1.18, 1.1, 1.15)[v], (0, -.75, .55)) | arm('L', (w, -.42, b+.29), (.7, .2, -1), (-.2, -1, .25), (-1, .1, -.25)) | greif('L', .75, .15) | arm('R', (-w, -.42, b+.29), (-.7, .2, -1), (.2, -1, .25), (1, .1, -.25)) | greif('R', .75, .15)
AUS = []
def schreibe(name, T, H, gr, dz, fern=False):
    je = {}
    for t in T:
        V, N = H.haut(t.V, t.N if t.N is not None else np.zeros_like(t.V), t.w); N = N if t.N is not None else normalen(V, t.F); je.setdefault(t.m, []).append((V*gr+[0, 0, dz], N, t.F))
    V, N, F, mi, ma = [], [], [], [], list(je); o_ = 0
    for i, l in enumerate(je.values()):
        for v, n, f_ in l: V.append(v); N.append(n); F += [[x+o_ for x in q] for q in f_]; mi += [i]*len(f_); o_ += len(v)
    me = bpy.data.meshes.new(name); V = np.concatenate(V); N = np.concatenate(N); me.from_pydata(V.tolist(), [], F); [me.materials.append(mat(x)) for x in ma]; me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); N /= L(N, axis=1)[:, None]+1e-9; me.normals_split_custom_set_from_vertices(N.tolist()); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); print('NETZ', name, sum(len(q)-2 for q in F), 'Dreiecke, Hoehe', V[:, 2].min().round(3), V[:, 2].max().round(3), 'y', V[:, 1].min().round(3), V[:, 1].max().round(3), flush=True); AUS.append(o); return o
def ding(H, sd, art):      # Flasche oder Glas in der Hand, senkrecht
    g = H.J; q = lambda n: H.H[n]; k = 1 if sd == 'L' else -1; mi = (q(f'm1.{sd}')+q(f'd2.{sd}')+q(f'r1.{sd}'))/3; T = []
    for pr, m_ in (([(.001, 0), (.030, 0), (.0325, .004), (.0325, .125), (.0305, .150), (.020, .185), (.0135, .205), (.0125, .249), (.001, .249)], 'flasche_braun'), ([(.0329, .035), (.0331, .036), (.0331, .110), (.0329, .111)], 'etikett_gelb')) if art == 'flasche' else (([(.001, .0), (.027, .0), (.029, .004), (.033, .115), (.001, .116)], 'saft'),): V, F = drehkoerper(pr); T.append((V/1.05+mi-[0, 0, .075], F, m_))
    return T
for name, k, gr, T, kl in MENSCH:
    v = {'': 0, '2': 1, '3': 2, '4': 3}[name]
    for art, fu in (('sitzt', sitzend), ('steht', stehend), ('boot', boot)):
        H = Haltung(k, gr).lauf(fu(v, k)); becken = W[:, NR['becken']]+W[:, NR['oberschenkel.L']]+W[:, NR['oberschenkel.R']]; P, _ = H.haut(k['V'], k['N'], W); unten = P[(np.abs(P[:, 1]-k['J']['becken'][0][1]) < .10) & (becken > .6)][:, 2].min() if art != 'steht' else P[:, 2].min(); dz = (.797 if art != 'steht' else .004)-unten*gr; T2 = list(T); o = None
        hd = {('steht', 0): ('R', 'flasche'), ('steht', 3): ('L', 'glas'), ('sitzt', 0): ('R', 'glas'), ('sitzt', 3): ('R', 'glas')}.get((art, v))
        o = schreibe(f'gast_{art}{name}', T2, H, gr, dz)
        if hd:
            x = ding(H, *hd)
            for i, (V, F, m_) in enumerate(x): me = bpy.data.meshes.new('d'); me.from_pydata((V*gr+[0, 0, dz]).tolist(), [], F); me.materials.append(mat(m_)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); q = bpy.data.objects.new('d', me); bpy.context.collection.objects.link(q); bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
        # Fernfassung: Haarstraehnen weg, Kappe dicker, Rest ausgeduennt
        fe = [t for t in T if not (t.m == 'haar' and (t.w[:, NR['kopf']] == 1).all() and t.N is not None) and t.m not in ('gastauge', 'gastiris', 'gasthaut_lippe', 'linsenlack')]; c = schreibe(f'gast_{art}{name}_f', fe, H, gr, dz); bpy.ops.object.select_all(action='DESELECT'); c.select_set(True); bpy.context.view_layer.objects.active = c; md = c.modifiers.new('d', 'DECIMATE'); md.ratio = .10; bpy.ops.object.modifier_apply(modifier='d')
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in AUS]
bpy.ops.export_scene.gltf(filepath=ZIEL, export_format='GLB', use_selection=True, export_animations=False, export_apply=True, export_texcoords=False)
