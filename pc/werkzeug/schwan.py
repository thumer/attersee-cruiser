"""Hoeckerschwan-Familie: Altvogel aus Rumpf, einzelnen Federn, Hals, Kopf und Schwimmfuessen, dazu ein Junges im grauen Flaum.
blender -b --factory-startup --python pc/werkzeug/schwan.py -- ziel.glb      danach: python tools/glb_tausch.py app/assets/orte.glb ziel.glb
Achsen: x nach vorne, y links, z oben, Wasserlinie z = 0. Umgebung LEICHT=datei: leichte Fassung fuer die Webseite (app/data/schwaene.bin auf main, gezeichnet von app/schwaene.js). Teile: schwan_leib, schwan_hals, schwan_kopf (Drehachse x .302), schwan_t0..t15 (Gruendeln), schwan_fuss, kueken, kueken_kopf"""
import bpy, math, os, sys
import numpy as np
ZIEL = sys.argv[sys.argv.index('--')+1]; rg = np.random.default_rng(3); L = np.linalg.norm; pi = math.pi
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
LEICHT = os.environ.get('LEICHT'); LISTE = {}
FARBE = dict(gefieder=(.74, .735, .71, .75), gefieder_flaum=(.185, .165, .148, .9), gefieder_bauch=(.36, .345, .32, .9), schnabel_orange=(.72, .190, .030, .32), schnabel_schwarz=(.012, .011, .011, .35), schnabel_grau=(.055, .052, .055, .4), schwanauge=(.012, .008, .006, .05), schwanfuss=(.020, .019, .020, .45))
M, AUS = {}, []
def mat(n):
    if n not in M: m = M[n] = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*FARBE[n][:3], 1); b.inputs['Roughness'].default_value = FARBE[n][3]
    return M[n]
def ks(x, X, Y):      # weiche Kurve durch Stuetzstellen
    X, Y = np.asarray(X, float), np.asarray(Y, float); d = np.gradient(Y, X, axis=0); i = np.clip(np.searchsorted(X, x)-1, 0, len(X)-2); h = X[i+1]-X[i]; t = np.clip((x-X[i])/h, 0, 1); s = (lambda a: a[..., None]) if Y.ndim > 1 else (lambda a: a); t, h = s(t), s(h); return (2*t**3-3*t*t+1)*Y[i]+(t**3-2*t*t+t)*h*d[i]+(3*t*t-2*t**3)*Y[i+1]+(t**3-t*t)*h*d[i+1]
class Netz:
    def __init__(s, n): s.n, s.V, s.N, s.F, s.m, s.h, s.k = n, [], [], [], [], [], 0
    def dazu(s, V, F, m, N=None, h=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F); 
        if N is None: N = np.zeros_like(V); a = V[F]; c = np.cross(a[:, 2]-a[:, 0], a[:, -1]-a[:, 1]); [np.add.at(N, F[:, j], c) for j in range(F.shape[1])]
        N = np.asarray(N, float).reshape(-1, 3); N = N/(L(N, axis=1)[:, None]+1e-12); s.V.append(V); s.N.append(N); s.h.append(np.ones(len(V)) if h is None else np.asarray(h, float).ravel()); s.F += (F+s.k).tolist(); s.m += [m]*len(F) if isinstance(m, str) else list(m); s.k += len(V)
    def fertig(s, ab=(0, 0, 0)):
        if LEICHT: LISTE[s.n] = (np.concatenate(s.V), np.concatenate(s.N), s.F, s.m, np.concatenate(s.h)); return
        V = np.concatenate(s.V)-ab; me = bpy.data.meshes.new(s.n); me.from_pydata(V.tolist(), [], s.F); u = list(dict.fromkeys(s.m)); [me.materials.append(mat(x)) for x in u]; me.polygons.foreach_set('material_index', [u.index(x) for x in s.m]); me.polygons.foreach_set('use_smooth', np.ones(len(s.F), bool)); me.normals_split_custom_set_from_vertices(np.concatenate(s.N).tolist()); o = bpy.data.objects.new(s.n, me); bpy.context.collection.objects.link(o); AUS.append(o); print('NETZ', s.n, sum(len(f)-2 for f in s.F), V.min(0).round(2), V.max(0).round(2), flush=True)
def gitter(n, k, zu=True): i, j = np.meshgrid(np.arange(n-1), np.arange(k if zu else k-1), indexing='ij'); i, j = i.ravel(), j.ravel(); q = (j+1) % k; return np.stack([i*k+j, i*k+q, i*k+k+q, i*k+k+j], 1)
def leib(X, k=48, e=2.3, n=70):      # Rumpf aus Querschnitten (x, Mitte z, halbe Breite, halbe Hoehe)
    if LEICHT: k, n = k//2, n//3
    X = np.array(sorted(X)); x = np.linspace(X[0, 0], X[-1, 0], n); x = .5*x+.5*(X[0, 0]+(X[-1, 0]-X[0, 0])*(1-np.cos(np.linspace(0, pi, n)))/2); q = ks(x, X[:, 0], X[:, 1:]); q[:, 1:] = np.maximum(q[:, 1:], .003); w = np.arange(k)*2*pi/k; c, s = np.cos(w), np.sin(w); V = np.stack([np.repeat(x[:, None], k, 1), q[:, 1:2]*np.sign(c)*np.abs(c)**(2/e), q[:, 0:1]+q[:, 2:3]*np.sign(s)*np.abs(s)**(2/e)], 2); return V, gitter(n, k)
def schlauch(P, rb, rh, n, k=36, e=2.0):      # Hals und Kopf in der Ebene y = 0
    s = np.r_[0, np.cumsum(L(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); C = ks(t, s, P); b, h = np.maximum(ks(t, s, rb), .0015), np.maximum(ks(t, s, rh), .0015); T = np.gradient(C, axis=0); T /= L(T, axis=1)[:, None]; U = np.stack([-T[:, 1], T[:, 0]], 1); w = np.arange(k)*2*pi/k; c, q = np.cos(w), np.sin(w); c = np.sign(c)*np.abs(c)**(2/e); q = np.sign(q)*np.abs(q)**(2/e); V = np.zeros((n, k, 3)); V[..., 0] = C[:, :1]+U[:, :1]*h[:, None]*q; V[..., 2] = C[:, 1:]+U[:, 1:]*h[:, None]*q; V[..., 1] = b[:, None]*c; return V, gitter(n, k), t, s, C, T, U
def kugel(c, r, k=14): k = 5 if LEICHT else k; r = np.broadcast_to(r, 3); a = np.linspace(0, pi, k)[:, None]; w = np.arange(2*k)*pi/k; V = np.stack([np.sin(a)*np.cos(w), np.sin(a)*np.sin(w), np.cos(a)*np.ones_like(w)], 2); return (V*r+c).reshape(-1, 3), gitter(k, 2*k)[:, ::-1], (V/r).reshape(-1, 3)
def feder(N, P, S, Q, br, m='gefieder', spitz=.5, woelb=.10):      # Feder: Mittellinie P (n,3), Flaechennormale S, Querrichtung Q; leicht gewoelbt, Kiel, runde Spitze
    if LEICHT: P, S, Q, br = [np.array([a[0], a[len(a)*2//5], a[len(a)*3//4], a[-1]]) for a in (P, S, Q)]+[br*1.12]
    n = len(P); t = np.linspace(0, 1, n); w = br*np.minimum(1, (t/.16+.25))*np.sqrt(np.clip(1-np.clip((t-spitz)/(1-spitz), 0, 1)**2.4, 0, 1)); u = np.array([-1, 0, 1.] if LEICHT else [-1, -.55, 0, .55, 1.]); V = P[:, None]+Q[:, None]*(w[:, None]*u)[..., None]+S[:, None]*((-woelb*u*u*w[:, None])+np.where(u == 0, .0009, 0)*(1-t[:, None]))[..., None]; nn = S[:, None]+Q[:, None]*(2*woelb*1.6*u)[None, :, None]; N.dazu(V, gitter(n, len(u), False)[:, ::-1], m, nn, (.56+.48*np.linspace(0, 1, n)[:, None]**.8)*(1-.12*np.abs(u)))
def streu(N, P, D, A, l, b, m, k=3):      # Flaumstrahlen
    n = len(P); t = np.linspace(0, 1, k); X = P[:, None]+D[:, None]*(l*t)[..., None]-np.array([0, 0, 1])*(l*t*t*.25)[..., None]; q = np.cross(D, rg.normal(0, 1, (n, 3))); q /= L(q, axis=1)[:, None]; w = b*(1-.75*t); V = np.stack([X-q[:, None]*w[None, :, None], X+q[:, None]*w[None, :, None]], 2); i = (np.arange(n)[:, None]*k*2+np.arange(k-1)*2).ravel(); N.dazu(V, np.stack([i, i+1, i+3, i+2], 1), m, np.repeat(A, 2*k, 0))
def zufall(V, F, n, wo=None):
    A = L(np.cross(V[F[:, 2]]-V[F[:, 0]], V[F[:, 3]]-V[F[:, 1]]), axis=1); C = V[F].mean(1); A = A*(wo(C) if wo else 1); i = rg.choice(len(F), n, p=A/A.sum()); a, b = rg.random((2, n, 1)); q = V[F[i]]; P = (q[:, 0]*(1-a)+q[:, 1]*a)*(1-b)+(q[:, 3]*(1-a)+q[:, 2]*a)*b; no = np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1]); return P, no/(L(no, axis=1)[:, None]+1e-12)
# ---------- Altvogel: Rumpf
B = Netz('schwan_leib'); X = [(.445, .115, .004, .004), (.43, .115, .058, .055), (.39, .110, .112, .105), (.30, .098, .170, .160), (.16, .085, .208, .190), (0, .080, .216, .195), (-.18, .090, .198, .180), (-.33, .115, .150, .135), (-.45, .148, .088, .070), (-.53, .165, .045, .028), (-.56, .168, .004, .004)]
V, F = leib(X); aus = np.cross(np.gradient(V, axis=0), np.roll(V, -1, 1)-np.roll(V, 1, 1)); aus *= np.sign((aus*(V-[0, 0, .1])*[.1, 1, 1]).sum(2))[..., None]; B.dazu(V, F, 'gefieder', aus); XS = np.array(sorted(X))
def haut(x, w):      # Punkt und Normale am Rumpf
    def p(x, w): q = ks(np.array([x]), XS[:, 0], XS[:, 1:])[0]; c, s = math.cos(w), math.sin(w); return np.array([x, q[1]*np.sign(c)*abs(c)**.87, q[0]+q[2]*np.sign(s)*abs(s)**.87])
    a = p(x, w); n = np.cross(p(x+.01, w)-p(x-.01, w), p(x, w+.03)-p(x, w-.03)); n /= L(n); return a, n if n@(a-[x, 0, .1]) > 0 else -n
for sd in (-1, 1):      # Brust und Flanken: weiche Deckfedern
    for i, x in enumerate(np.arange(.41, -.42, -.075 if LEICHT else -.030)):
        for w in (np.arange(-.55, 1.35, .27)+(i % 2)*.135 if LEICHT else np.arange(-1.25, 1.35, .155)+(i % 2)*.077):
            w = w+rg.normal(0, .02); ww = w if sd > 0 else pi-w; n = 5; l = rg.uniform(.050, .066)*(1.9 if LEICHT else 1); t = np.linspace(0, 1, n); P, S = zip(*[haut(max(x-l*q, -.545), ww+.0*q) for q in t]); S = np.array(S); P = np.array(P)+S*(-.002+.0042*t)[:, None]; T = np.gradient(P, axis=0); Q = np.cross(S, T); feder(B, P, S, Q/L(Q, axis=1)[:, None], .023*(1.75 if LEICHT else 1)*rg.uniform(.9, 1.1), spitz=.35, woelb=.14)
# Fluegel: angelegt, leicht aufgewoelbt
ku = [0, .12, .35, .6, .8, 1, 1.15]; kt, kb, kl = [.215, .290, .352, .372, .338, .255, .20], [.105, .185, .228, .205, .135, .058, .02], [.13, .062, .060, .108, .165, .212, .19]
def flg(u, v, sd):
    f = lambda k: float(ks(np.array([u]), ku, k)[0]); t, b, l = f(kt), f(kb), f(kl); a = v*pi/2; return np.array([.315-.80*u, sd*(.012+b*math.sin(a)**.80), l+(t-l)*max(math.cos(a), 0)**.85])
def fn(u, v, sd): a = flg(u+.01, v, sd)-flg(u-.01, v, sd); v = min(max(v, .03), .97); b = flg(u, v+.02, sd)-flg(u, v-.02, sd); n = np.cross(a, b); n /= L(n); return n*np.sign(n@np.array([0, sd*.5, .6]))
def ff(u, v, l, br, sd, du=1, dv=0, tief=.003, hub=.007, n=7, spitz=.5, woelb=.10):
    t = np.linspace(0, 1, n); P = np.array([flg(u+du*l*q/.8, min(max(v+dv*q, 0), 1), sd) for q in t]); S = np.array([fn(min(u+du*l*q/.8, 1.1), v+dv*q, sd) for q in t]); P += S*(-tief+(hub+tief)*t**.8)[:, None]; T = np.gradient(P, axis=0); Q = np.cross(S, T); feder(B, P, S, Q/L(Q, axis=1)[:, None], br, spitz=spitz, woelb=woelb)
for sd in (-1, 1):
    nu, nv = (14, 9) if LEICHT else (40, 22); uu, vv = np.linspace(0, 1.0, nu), np.linspace(0, 1, nv); W = np.array([[flg(u, v, sd)-fn(u, v, sd)*.010 for v in vv] for u in uu]); G = gitter(nu, nv, False); B.dazu(W, G, 'gefieder', np.array([[fn(u, v, sd) for v in vv] for u in uu]))
    for i in range(7): t = i/6; ff(.66+.02*t, .74-.10*t, .40-.10*t, .017, sd, dv=-.42+.05*t, tief=.004-.0012*i, hub=.004+.001*i, n=10, spitz=.62, woelb=.06)      # Handschwingen
    for i in range(15): t = i/14; ff(.50+.03*math.sin(t*3), .84-.80*t, .315-.05*t+rg.normal(0, .004), .0235, sd, dv=-.06+.05*t, tief=.004, hub=.009+.005*t, n=10, spitz=.60, woelb=.09)      # Armschwingen und Schirmfedern
    for r, (u0, l, br, nz) in enumerate(((.415, .165, .0225, 15), (.345, .125, .021, 15), (.285, .098, .0195, 16))):      # Handdecken in drei Reihen
        for i in range(nz): t = (i+.5*(r % 2))/nz; ff(u0+rg.normal(0, .005), .94-.88*t, l*rg.uniform(.94, 1.05), br, sd, dv=-.03, tief=.003, hub=.009+.0015*r, n=8, spitz=.5)
    for r in range(5 if LEICHT else 11):      # kleine Decken
        nz = (8 if LEICHT else 15)+(r % 2)
        for i in range(nz): t = (i+.5*(r % 2))/nz; ff(.250-r*(.050 if LEICHT else .024)+rg.normal(0, .004), .97-.94*t, rg.uniform(.056, .072)*(1-.02*r)*(1.6 if LEICHT else 1), .0175*(1.85 if LEICHT else 1), sd, tief=.002, hub=.008, n=6, spitz=.4, woelb=.13)
    for r in range(8):      # Schulterfedern ueber dem Ruecken
        for i in range(3): ff(.50-r*.058+rg.normal(0, .006), .05+.09*i+.03*(r % 2), .15-.007*r, .030-.001*r, sd, dv=.01, tief=.001, hub=.013, n=8, spitz=.45, woelb=.11)
for sd in (0,):      # Mittellinie des Rueckens
    for r in range(13): x = .27-r*.045; z = float(ks(np.array([(.315-x)/.8]), ku, kt)[0]); t = np.linspace(0, 1, 7); P = np.stack([x-.11*t, np.full(7, rg.normal(0, .004)), np.array([float(ks(np.array([(.315-x+.11*q)/.8]), ku, kt)[0]) for q in t])+.002+.010*t], 1); feder(B, P, np.tile([.05, 0, 1.], (7, 1)), np.tile([0, 1., 0], (7, 1)), .032, woelb=.25)
for i in range(13):      # Schwanz
    a = (i-6)/6; h = abs(a); t = np.linspace(0, 1, 7); l = .185-.055*h; P = np.stack([-.475-l*t*math.cos(a*.42), a*.045+l*t*math.sin(a*.42), .172-.006*h+(.052-.018*h)*t+.002*(6-abs(i-6))*.4], 1); feder(B, P, np.tile([.25, a*.35, .95], (7, 1)), np.tile([-math.sin(a*.42)*-1, math.cos(a*.42), -a*.2], (7, 1)), .021, spitz=.55, woelb=.05)
B.fertig()
# ---------- Hals und Kopf
HP = np.array([(.235, .110), (.335, .165), (.388, .245), (.385, .345), (.346, .445), (.312, .530), (.302, .600), (.306, .665), (.328, .722), (.368, .752), (.405, .752), (.436, .737), (.462, .722), (.492, .706), (.520, .691), (.541, .679)])
RB = [.100, .088, .066, .050, .0415, .0365, .0340, .0325, .0320, .0330, .0315, .0245, .0175, .0150, .0148, .0040]; RH = [.095, .080, .062, .049, .0420, .0370, .0345, .0335, .0335, .0350, .0340, .0275, .0195, .0125, .0085, .0025]
ZP = np.array([(.235, .110), (.345, .150), (.445, .150), (.530, .090), (.578, -.010), (.603, -.105), (.618, -.175), (.630, -.240), (.645, -.302), (.660, -.352), (.672, -.387), (.683, -.420), (.690, -.449), (.697, -.482), (.703, -.513), (.707, -.537)])
def pose(t):      # Gelenkkette zwischen Ruhe und Gruendeln
    a, b = np.diff(HP, axis=0), np.diff(ZP, axis=0); wa, wb = np.unwrap(np.arctan2(a[:, 1], a[:, 0])), np.unwrap(np.arctan2(b[:, 1], b[:, 0])); l = L(a, axis=1)*(1-t)+L(b, axis=1)*t; k = np.clip(t*1.35-.35*np.linspace(1, 0, len(l)), 0, 1); k = k*k*(3-2*k); w = wa*(1-k)+wb*k; return np.r_[HP[:1], HP[:1]+np.cumsum(np.stack([np.cos(w), np.sin(w)], 1)*l[:, None], 0)]
def hals(N, P, von=None, bis=None, rb=RB, rh=RH, jung=False, gf='gefieder', n=150, k=40):
    if LEICHT: n, k = (46, 12) if jung else (64, 14)
    V, F, t, s, C, T, U = schlauch(P, rb, rh, n, k); s = s/s[-1]*t[-1]; aus = np.cross(np.gradient(V, axis=0), np.roll(V, -1, 1)-np.roll(V, 1, 1)); aus *= np.sign((aus*(V-np.stack([C[:, 0], 0*C[:, 0], C[:, 1]], 1)[:, None])).sum(2))[..., None]; w = np.arange(k)*2*pi/k; c, q = np.cos(w), np.sin(w); r = F[:, 0]//k; j = F[:, 0] % k; tm = t[r]; auge = s[10]-.004; sb = s[11]+.006; up = (q[j]+q[(j+1) % k])/2; sei = np.abs((c[j]+c[(j+1) % k])/2); m = np.full(len(F), gf, object); grenze = sb-.010*np.clip(up, 0, 1)**2-.006*np.clip(-up, 0, 1); lore = (tm > auge+.004) & (np.abs(up-.18-.10*(tm-sb)/.03) < .42*np.clip((tm-auge)/(sb-auge), 0, 1)) & (sei > .3); sch = tm > grenze
    if jung: m[sch | lore] = 'schnabel_grau'; m[tm > s[14]+.4*(s[15]-s[14])] = 'schnabel_schwarz'
    else: m[sch] = 'schnabel_orange'; rand = (np.abs(up+.05) > .0) & sch & (tm < sb+.007); m[lore | rand] = 'schnabel_schwarz'; m[tm > s[14]+.35*(s[15]-s[14])] = 'schnabel_schwarz'; m[(np.abs(up) < .10) & sch] = 'schnabel_schwarz'; m[(tm > s[13]-.010) & (tm < s[13]+.004) & (np.abs(up-.62) < .13)] = 'schnabel_schwarz'
    g = np.ones(len(F), bool)
    if von is not None: g &= tm >= s[von]-.004
    if bis is not None: g &= tm <= s[bis]+.004
    N.dazu(V, F[g], m[g], aus); kopf = bis is None
    if kopf:
        i = np.searchsorted(t, auge); hh = float(ks(np.array([auge]), s, rh)[0]); bb = float(ks(np.array([auge]), s, rb)[0]); re = .0052 if not jung else rb[10]*.17
        for sd in (-1, 1): z = C[i]+U[i]*hh*.30; N.dazu(*kugel((z[0], sd*(bb*.955-re*.55), z[1]), re)[:2], 'schwanauge', kugel((0, 0, 0), re)[2])
        if not jung: i = np.searchsorted(t, sb-.004); z = C[i]+U[i]*(rh[11]*.80); v, f, no = kugel((z[0], 0, z[1]), (.0135, .0105, .0125)); N.dazu(v, f, 'schnabel_schwarz', no)
    return V, F, t, s, C, T, U, m, g
def halsfedern(N, r, n):      # kurzer samtiger Federflor am Hals, liegt nach hinten unten
    if LEICHT: return
    V, F, t, s, C, T, U, m, g = r; g = g & (m == 'gefieder') & (t[F[:, 0]//V.shape[1]] > .02); FF = F[g]; VV = V.reshape(-1, 3); A = L(np.cross(VV[FF[:, 2]]-VV[FF[:, 0]], VV[FF[:, 3]]-VV[FF[:, 1]]), axis=1); i = rg.choice(len(FF), n, p=A/A.sum()); a, b = rg.random((2, n, 1)); q = VV[FF[i]]; P = (q[:, 0]*(1-a)+q[:, 1]*a)*(1-b)+(q[:, 3]*(1-a)+q[:, 2]*a)*b; z = FF[i, 0]//V.shape[1]; Z = np.stack([C[z, 0], 0*z, C[z, 1]], 1); no = P-Z; no /= L(no, axis=1)[:, None]; D = -np.stack([T[z, 0], 0*z, T[z, 1]], 1)+no*rg.uniform(.10, .30, (n, 1))+rg.normal(0, .07, (n, 3)); D /= L(D, axis=1)[:, None]; dick = np.interp(t[z], [0, .15, .5], [2.4, 1.7, 1])[:, None]; streu(N, P-no*.001, D, no+D*.12, .0085*dick*rg.uniform(.7, 1.2, (n, 1)), .0011, 'gefieder')
if LEICHT: N = Netz('lang'); LN = hals(N, HP); N.fertig()
N = Netz('schwan_hals'); halsfedern(N, hals(N, HP, bis=6), 7000); N.fertig()
N = Netz('schwan_kopf'); halsfedern(N, hals(N, HP, von=6), 3600); N.fertig((.302, 0, 0))
for i in range(0 if LEICHT else 16): N = Netz(f'schwan_t{i}'); rg = np.random.default_rng(9); halsfedern(N, hals(N, pose((i+1)/16), n=110, k=28), 3600); N.fertig()
# Schwimmfuss: Lauf, drei Zehen mit Haut; Drehpunkt am Gelenk
N = Netz('schwan_fuss'); V, F, *_ = schlauch(np.array([(0, .02), (-.004, -.03), (-.010, -.075), (-.012, -.110)]), [.013, .009, .0075, .010], [.013, .010, .009, .010], 14, 12); N.dazu(V, F, 'schwanfuss'); u = np.linspace(-1, 1, 13); R = []
for r in np.linspace(0, 1, 9): R.append([(-.012+(.135-.022*(1-math.cos(q*pi*2))*.5*(1 if abs(q) < 1 else 0))*r*math.cos(q*.52), .135*r*math.sin(q*.52), -.112-.020*r+.004*abs(math.cos(q*pi))*r) for q in u])
R = np.array(R); g = gitter(9, 13, False); N.dazu(R+[0, 0, .0016], g, 'schwanfuss'); N.dazu(R-[0, 0, .0016], g[:, ::-1], 'schwanfuss'); [N.dazu(V_, F_, 'schwanfuss') for q in (-.52, 0, .52) for V_, F_ in [(lambda P: (np.array([[p+[0, .0052*(1-.5*i/8)*math.cos(w), .0052*(1-.5*i/8)*math.sin(w)] for w in np.arange(8)*pi/4] for i, p in enumerate(P)]), gitter(9, 8)))(np.array([(-.012+.139*r*math.cos(q), .139*r*math.sin(q), -.110-.020*r) for r in np.linspace(0, 1, 9)]))]]; N.fertig()
# ---------- Junges, etwa fuenf Wochen: grauer Flaum, Stummelfluegel, dunkler Schnabel
K = Netz('kueken'); X = [(.190, .062, .003, .003), (.180, .062, .036, .034), (.145, .060, .072, .066), (.07, .055, .097, .090), (-.02, .052, .100, .094), (-.10, .060, .086, .078), (-.165, .078, .050, .042), (-.205, .090, .018, .014), (-.215, .092, .003, .003)]; V, F = leib(X, 36, 2.1, 44); K.dazu(V, F, 'gefieder_flaum'); VV = V.reshape(-1, 3)
def flaum(N, VV, F, n, l, mitte, fall=.45, wo=None):
    if LEICHT: n, l = n//5, l*.95
    P, no = zufall(VV, F, n, wo); no *= np.sign((no*(P-mitte(P))).sum(1))[:, None]; D = no*(.30 if LEICHT else .75)+[-fall, 0, -.12]+rg.normal(0, .11 if LEICHT else .24, (n, 3)); D /= L(D, axis=1)[:, None]; un = P[:, 2] < .028
    for b, m in ((un, 'gefieder_bauch'), (~un, 'gefieder_flaum')): k = int(b.sum()); b.any() and streu(N, P[b], D[b], no[b]+D[b]*.15, l*rg.uniform(.6, 1.25, (k, 1)), .0019 if LEICHT else .00085, m, 2 if LEICHT else 3)
flaum(K, VV, F, 15000, .0165, lambda P: np.stack([P[:, 0]*.8, 0*P[:, 0], np.full(len(P), .055)], 1))
for sd in (-1, 1): v, f, no = kugel((-.015, sd*.092, .088), (.082, .016, .034)); K.dazu(v, f, 'gefieder_flaum', no); flaum(K, v, f, 2600, .014, lambda P, sd=sd: np.stack([P[:, 0]*.9, 0*P[:, 0]+sd*.082, 0*P[:, 0]+.086], 1), .9)
K.fertig()
KP = np.array([(.095, .055), (.135, .085), (.160, .120), (.166, .155), (.163, .185), (.161, .205), (.161, .222), (.163, .240), (.170, .258), (.186, .271), (.203, .272), (.219, .265), (.231, .258), (.243, .251), (.255, .244), (.264, .239)]); KB = [.060, .050, .038, .030, .0265, .0250, .0245, .0245, .0255, .0270, .0255, .0190, .0105, .0088, .0085, .0025]; KH = [.058, .048, .037, .030, .0265, .0250, .0245, .0250, .0265, .0280, .0265, .0200, .0110, .0075, .0052, .0015]
N = Netz('kueken_kopf'); V, F, t, s, C, T, U, m, g = hals(N, KP, rb=KB, rh=KH, jung=True, gf='gefieder_flaum', n=100, k=30); gg = (m == 'gefieder_flaum'); flaum(N, V.reshape(-1, 3), F[gg], 7500, .0100, lambda P: (lambda i: np.stack([C[i, 0], 0*i, C[i, 1]], 1))(np.argmin((P[:, None, 0]-C[None, :, 0])**2+(P[:, None, 2]-C[None, :, 1])**2, axis=1)), .35); N.fertig((.161, 0, 0))
if LEICHT:      # beide Voegel als Ecken mit Knochen: 0 Rumpf, 1/2 Fuesse, 3..17 Halsglieder (Junges: 3 Kopf)
    import json, struct, zlib
    STOFF = dict(schwanauge=3, schwanfuss=4); teile, daten, K = {}, b'', dict(hp=HP.round(4).tolist(), zp=ZP.round(4).tolist(), jd=.161, voegel=[])
    def dazu(n, a):
        global daten; a = np.ascontiguousarray(a); daten += b'\0'*(-len(daten) % 4); teile[n] = dict(ab=len(daten), n=int(a.size), t=dict(int16='Int16Array', int8='Int8Array', uint8='Uint8Array', uint16='Uint16Array')[a.dtype.name]); daten += a.tobytes()
    def vogel(art, stuecke):
        P, N_, C, J, W, S, I, o = [], [], [], [], [], [], [], 0
        for n, kn in stuecke:
            V, No, F, m, h = LISTE[n] if isinstance(n, str) else n; T = [(f[0], f[a], f[a+1], x) for f, x in zip(F, m) for a in range(1, len(f)-1)]; nr = {}; E = []
            for t in T:
                q = []
                for v in t[:3]:
                    if (v, t[3]) not in nr: nr[v, t[3]] = len(E); E.append((v, t[3]))
                    q.append(nr[v, t[3]]+o)
                if len(set(q)) > 2: I.append(q)
            i = np.array([e[0] for e in E]); f = np.array([FARBE[e[1]][:3] for e in E])*h[i][:, None]; j, w = kn(V[i]); hoch = np.clip((V[i][:, 2]-.35)/.35, 0, 1)[:, None]*np.array([e[1] == 'gefieder' for e in E])[:, None]*(art == 0); f = f*(1-hoch*[0, .045, .16]); P.append(V[i]); N_.append(No[i]); C.append(f); J.append(j); W.append(w); S.append([STOFF.get(e[1], 13 if e[1].startswith('gefieder') else 6) for e in E]); o += len(E)
        P, N_, C, J, W, S = map(np.concatenate, (P, N_, C, J, W, S)); I = np.array(I); n = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); um = (n*N_[I].sum(1)).sum(1) < 0; I[um] = I[um][:, ::-1]
        q = np.c_[np.round(P/(.022 if art == 0 else .014)), J[:, 0], S].astype(int); _, e, r_ = np.unique(q, axis=0, return_index=True, return_inverse=True); D = e[r_.ravel()][I]; D = D[(D[:, 0] != D[:, 1]) & (D[:, 1] != D[:, 2]) & (D[:, 0] != D[:, 2])]; D = np.unique(np.array([np.roll(t, -int(t.argmin())) for t in D]), axis=0)
        A = lambda X: X[:, [0, 2, 1]]*[1, 1, -1]; x = f'v{art}_'; dazu(x+'p', np.round(A(P)*8000).astype('i2')); dazu(x+'n', np.round(A(N_)*127).astype('i1')); dazu(x+'c', np.round(np.sqrt(C.clip(0, 1))*255).astype('u1')); dazu(x+'j', J.astype('u1')); dazu(x+'w', np.round(W*255).astype('u1')); dazu(x+'s', S.astype('u1')); dazu(x+'i', I.astype('u2')); dazu(x+'f', D.astype('u2')); print('LEICHT', art, len(P), 'Ecken', len(I), 'Dreiecke, fern', len(D))
    fest = lambda k: lambda V: (np.full((len(V), 2), k), np.tile([1., 0], (len(V), 1)))
    def kette(V):      # Stelle auf der Halslinie -> zwei benachbarte Glieder
        t = np.linspace(0, 1, 40); L_ = np.concatenate([HP[a]*(1-t)[:, None]+HP[a+1]*t[:, None] for a in range(15)]); u = np.concatenate([a+t for a in range(15)])[np.argmin((V[:, None, 0]-L_[None, :, 0])**2+(V[:, None, 2]-L_[None, :, 1])**2, axis=1)]-.5; a = np.floor(u).astype(int); f = u-a; return np.stack([np.where(a < 0, 0, a+3), np.minimum(a+4, 17)], 1), np.stack([1-f, f], 1)
    def jkopf(V): f = np.clip((V[:, 2]-.09)/.08, 0, 1); f = f*f*(3-2*f); return np.tile([0, 3], (len(V), 1)), np.stack([1-f, f], 1)
    fu = LISTE['schwan_fuss']; vogel(0, [('schwan_leib', fest(0)), ('lang', kette)]+[((fu[0][::1]+[-.10, -.085*se, -.045], *fu[1:]), fest(k)) for se, k in ((-1, 1), (1, 2))]); vogel(1, [('kueken', fest(0)), ('kueken_kopf', jkopf)])
    K['teile'] = teile; k = json.dumps(K, separators=(',', ':')).encode(); k += b' '*(-len(k) % 4); z = zlib.compress(struct.pack('<I', len(k))+k+daten, 9); open(LEICHT, 'wb').write(z); print('DATEI', LEICHT, len(z), 'Bytes'); sys.exit()
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in AUS]
bpy.ops.export_scene.gltf(filepath=ZIEL, export_format='GLB', use_selection=True, export_animations=False, export_apply=True, export_texcoords=False)
