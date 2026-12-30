"""Badegaeste am Badeplatz: dreizehn Leute in Badekleidung mit Bewegung, dazu Griller, Liegen, Campingsessel, Luftmatratze und Kleinkram.
Der Koerperbau kommt aus gaeste.py (Blender Studio Human Base Meshes, CC0). Aufruf:
blender -b --factory-startup --python pc/werkzeug/badegaeste.py -- human_base_meshes_bundle.blend ziel.bin leicht.bin
Ergebnis (little endian): 'BAD1', Laenge der Beschreibung, Beschreibung (JSON), Ecken zu 28 Byte, Dreiecke uint32, Knochenbahnen int16.
Ecke: Ort int16x3/8000, Stoff uint8, Atem uint8, Normale int16x3, frei, Knochen 4xuint8, Gewicht 4xuint8, Farbe 4xuint8 (linear).
Knochenbahn je Bild: Knochen mal (Drehung int16x4/32767 als x, y, z, w und Verschiebung int16x3/8000), bezogen auf die Grundhaltung (Bild 0).
Achsen der Ausgabe wie im Spiel: x links, y oben, z vorne."""
import sys, os, json, struct, zlib
_q = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gaeste.py'), encoding='utf-8').read(); _q = _q[:_q.index("kl_a = [tshirt(m, 1)")]
_q = _q.replace('.915', '.868').replace('.985', '.972')      # Iris und Pupille in natuerlicher Groesse
exec(compile(_q, 'gaeste.py', 'exec')); LEICHT = sys.argv[sys.argv.index('--')+3]; NUR = os.environ.get('NUR')
STOFFE = ['haut', 'stoff', 'haar', 'auge', 'holz', 'metall', 'plast', 'glas', 'glut', 'essen', 'polster', 'papier', 'linse']; SN = {n: i for i, n in enumerate(STOFFE)}
v3 = lambda *a: np.array(a, float); ein = lambda v: np.asarray(v, float)/L(v); mix = lambda a, b, t: np.asarray(a, float)*(1-t)+np.asarray(b, float)*t; weich = lambda t: (lambda x: x*x*x*(x*(x*6-15)+10))(np.clip(t, 0, 1))
def folge(t, *kf):      # weiche Folge von Lagen, geschlossen; t und Zeiten in Sekunden, letzter Eintrag ist die Laenge der Schleife
    T = kf[-1]; kf = kf[:-1]; t %= T
    for i in range(len(kf)):
        t0, a = kf[i]; t1, b = kf[(i+1) % len(kf)]; t1 += T*(i+1 == len(kf)); s = t if t >= t0 else t+T
        if t0 <= s <= t1: return mix(a, b, weich((s-t0)/max(1e-6, t1-t0)))
    return np.asarray(kf[-1][1], float)
def an(t, T, a, b, rand=1.):      # Fenster: 0 -> 1 ab a, zurueck ab b
    return float(folge(t, (a, 0), (a+rand, 1), (b, 1), (b+rand, 0), T))
def wack(t, T, seed, n=4, k0=1):      # sanftes, geschlossenes Schwanken um 0
    r = np.random.default_rng(seed); return sum(math.sin(2*math.pi*(k0+i)*t/T+r.uniform(0, 6.28))*r.uniform(.5, 1)/(1+.45*i) for i in range(n))/1.7
# Brustkorb haengt am Rumpf, nicht an den Oberarmen: so bleiben Haut und Badekleidung beisammen
ARM = [i for n, i in NR.items() if n[:7] in ('oberarm', 'unterar') or n[:4] == 'hand' or n[1:3] in ('0.', '1.', '2.')]; _s = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1)); _V = K['male']['V']; _f = _s((.165-np.abs(_V[:, 0]))/.045)*_s((1.335-_V[:, 2])/.05)*(_V[:, 2] > .95); _x = W[:, ARM].sum(1)*_f; W[:, ARM] *= (1-_f)[:, None]; W[:, NR['brust']] += _x
_band = band
def band(k, *a, **b): return _band(dict(k, F=[q for q in k['F'] if armg(q) < .15]), *a, **b)      # Baender nur am Rumpf entlang, nicht am Arm
TW = {}
# ---------- Haltung mit verschobenem Becken und Gliedern mit festem Ziel
class Lage(Haltung):
    def __init__(s, k, weg=(0, 0, 0)): super().__init__(k, 1); s.weg = np.asarray(weg, float)
    def folge(s, n):
        super().folge(n)
        if s.J[n][2] is None: s.H[n] = s.H[n]+s.weg
    def haut(s, V, N, w):      # Dual-Quaternion mit Vorzeichen entlang der Knochenkette, damit unter erhobenen Armen nichts aufreisst
        B = np.array([s.R[n] for n in NAMEN])
        for i, n in enumerate(NAMEN):
            p = s.J[n][2]
            if p and B[i]@B[NR[p]] < 0: B[i] = -B[i]
        T = np.array([s.H[n]-qv(s.R[n], s.J[n][0]) for n in NAMEN]); mul = lambda a, b: np.stack([a[..., 0]*b[..., 0]-a[..., 1]*b[..., 1]-a[..., 2]*b[..., 2]-a[..., 3]*b[..., 3], a[..., 0]*b[..., 1]+a[..., 1]*b[..., 0]+a[..., 2]*b[..., 3]-a[..., 3]*b[..., 2], a[..., 0]*b[..., 2]-a[..., 1]*b[..., 3]+a[..., 2]*b[..., 0]+a[..., 3]*b[..., 1], a[..., 0]*b[..., 3]+a[..., 1]*b[..., 2]-a[..., 2]*b[..., 1]+a[..., 3]*b[..., 0]], -1)
        D = .5*mul(np.c_[np.zeros(len(T)), T], B); b = w@B; d = w@D; l = L(b, axis=1)[:, None]; b /= l; d /= l; ko = b*[1, -1, -1, -1]; rot = lambda v: v+2*np.cross(b[:, 1:], np.cross(b[:, 1:], v)+b[:, :1]*v); return rot(V)+2*mul(d, ko)[:, 1:], rot(N)
def zwei(s, a_, b_, ziel, hint):      # Zwei-Knochen-Glied: Richtungen von Ober- und Unterteil
    S = s.H[a_]; a = L(np.subtract(s.J[a_][1], s.J[a_][0])); b = L(np.subtract(s.J[b_][1], s.J[b_][0])); d = np.asarray(ziel, float)-S; l = float(np.clip(L(d), abs(a-b)*1.05, (a+b)*.997)); d = d/L(d); x = (a*a-b*b+l*l)/(2*l); h = math.sqrt(max(0, a*a-x*x)); e = np.asarray(hint, float); e = e-d*(e@d); e /= L(e); E = S+d*x+e*h; return E-S, S+d*l-E
def achsen(a, b): a = ein(a); b = np.asarray(b, float); b = ein(b-a*(a@b)); return np.stack([a, b, np.cross(a, b)], 1)
def dreh_aus(A, B): return Matrix((B@A.T).tolist()).to_quaternion()
def handruhe(k, sd): g = k['J']; w = np.array(g[f'hand.{sd}'][0]); fi = np.array(g[f'm0.{sd}'][0])-w; kn = np.subtract(g[f'z0.{sd}'][0], g[f'k0.{sd}'][0]); return fi, kn
def lage_hand(k, sd, finger, daumen): fi, kn = handruhe(k, sd); return dreh_aus(achsen(fi, kn), achsen(finger, daumen))      # Fingerrichtung, Richtung Zeigefingerseite
def handflach(sd, finger, flach): return np.cross(finger, flach)*(1 if sd == 'R' else -1)
def arm(k, sd, ziel, ell, ori):      # ziel und ori: Wert oder Funktion der Haltung
    oa, ua, ha = f'oberarm.{sd}', f'unterarm.{sd}', f'hand.{sd}'; w = lambda x, s: x(s) if callable(x) else x
    def unter(s):
        z = zwei(s, oa, ua, w(ziel, s), ell)[1]; q = s.richte(ua, z); r = w(ori, s) @ q.inverted(); ax = Vector(z).normalized(); wi = 2*math.atan2(Vector(r[1:]).dot(ax), r[0]); wi0 = TW.get((id(k), sd), 0.); wi = wi0+(wi-wi0+math.pi) % (2*math.pi)-math.pi; TW[id(k), sd] = wi; return Quaternion(ax, wi*.62) @ q
    return {oa: lambda s: s.richte(oa, zwei(s, oa, ua, w(ziel, s), ell)[0]), ua: unter, ha: lambda s: w(ori, s)}
def hand(k, sd, ziel, ell, finger, flach, w=.25, daumen=.2): return arm(k, sd, ziel, ell, lage_hand(k, sd, finger, handflach(sd, ein(finger), ein(flach)))) | greif(sd, w, daumen)
def griffmitte(k, sd, w, daumen): H = Lage(k).lauf(greif(sd, w, daumen)); return (H.H[f'm1.{sd}']+H.H[f'd2.{sd}']+H.H[f'r1.{sd}'])/3-H.H[f'hand.{sd}']
def halte(k, sd, c, auf, finger, ell, w=.6, daumen=.1):      # Gegenstand umfassen: Mitte c, Achse auf (Zeigefingerseite), Finger weisen nach finger
    g = griffmitte(k, sd, w, daumen); f = lambda x, s: x(s) if callable(x) else np.asarray(x, float)
    def ori(s): a = ein(f(auf, s)); fi, kn = handruhe(k, sd); A = achsen(kn, fi); return dreh_aus(A, achsen(a, f(finger, s)))
    return arm(k, sd, lambda s: f(c, s)-qv(ori(s), g), ell, ori) | greif(sd, w, daumen)
def bein(sd, ziel, knie=(0, -1, .2), fuss=(0, -1, -.45)):
    o, u, f = f'oberschenkel.{sd}', f'unterschenkel.{sd}', f'fuss.{sd}'; z = lambda s: zwei(s, o, u, ziel, knie); return {o: lambda s: s.richte(o, z(s)[0]), u: lambda s: s.richte(u, z(s)[1]), f: lambda s: s.richte(f, fuss)}
def bein_r(sd, ober, unter, fuss): o, u, f = f'oberschenkel.{sd}', f'unterschenkel.{sd}', f'fuss.{sd}'; return {o: lambda s: s.richte(o, ober), u: lambda s: s.richte(u, unter), f: lambda s: s.richte(f, fuss)}
def ruecken(w, kopf=(0, 0, 0), seit=0, dreh=0):      # Neigung einzeln: Becken, Bauch, Brust, Hals, Kopf (minus = nach hinten)
    a, b, c, d, e = w; return {'becken': qz(dreh*.3) @ qy(seit) @ qx(a), 'bauch': qz(dreh*.6) @ qy(seit*.6) @ qx(b), 'brust': qz(dreh) @ qx(c), 'hals': qz(dreh+kopf[0]*.4) @ qy(kopf[2]*.4) @ qx(d+kopf[1]*.4), 'kopf': qz(dreh+kopf[0]) @ qy(kopf[2]) @ qx(e+kopf[1])}
def schulter(l=0, r=0, vor=0): return {'schulter.L': lambda s: qy(-l) @ qz(-vor) @ s.R['brust'], 'schulter.R': lambda s: qy(r) @ qz(vor) @ s.R['brust']}
mund = lambda k, d=(0, 0, 0): (lambda s: s.H['kopf']+qv(s.R['kopf'], k['mund']+d-np.array(s.J['kopf'][0])))
# ---------- Leute: Koerperform, Gesicht, Farben
for g, k in K.items(): i = np.unique([x for f_, j in zip(k['F'], k['fs']) if j in (7, 8) for x in f_]); q = k['V'][i]; k['mund'] = v3(0, q[:, 1].min(), q[:, 2].mean()); print('Mund', g, k['mund'].round(3), 'Auge', k['auge'].round(3), 'Ecken', len(k['V']))
def mensch(g, seed, bauch=0., breit=0.):
    k = dict(K[g]); k.pop('kd', None); V, N = k['V'].copy(), k['N']; r = np.random.default_rng(seed); e = k['auge']; b = k['J']['becken'][0][2]; G = lambda c, s: np.exp(-(((V-np.array(c))/np.array(s))**2).sum(1)); aa = np.abs(V[:, 0]) < .24
    if bauch: V = V+N*(bauch*(.075*G((0, -.13, b+.13), (.16, .16, .13))+.030*G((.13, .0, b+.10), (.06, .13, .10))+.030*G((-.13, .0, b+.10), (.06, .13, .10))+.012*G((0, -.12, b+.37), (.16, .12, .07)))*aa)[:, None]; V[:, 2] -= bauch*.016*np.exp(-(((K[g]['V']-v3(0, -.15, b+.10))/v3(.15, .15, .12))**2).sum(1))
    if breit: V = V+N*(breit*(.007*(V[:, 2] < 1.40)+.004*(V[:, 2] > 1.5)*(V[:, 2] < e[2]-.03)))[:, None]
    kopf = V[:, 2] > e[2]-.17; S = lambda c, s: np.maximum(np.exp(-(((V-np.array(c))/s)**2).sum(1)), np.exp(-(((V-np.array(c)*v3(-1, 1, 1))/s)**2).sum(1)))
    for c, s, d, a in (((0, -.178, e[2]-.035), .016, (0, -1, .1), .0042), ((0, -.165, e[2]-.010), .013, (0, -1, 0), .0030), ((0, -.150, e[2]-.108), .022, (0, -.7, -.7), .0050), ((.050, -.085, e[2]-.085), .030, (1, 0, 0), .0050), ((.052, -.120, e[2]-.032), .020, (.7, -.7, 0), .0035), ((.035, -.150, e[2]+.026), .016, (0, -1, .2), .0025), ((.016, -.150, e[2]-.040), .008, (1, 0, 0), .0020), ((0, -.165, k['mund'][2]), .017, (0, -1, 0), .0022)): V = V+(S(c, s)*kopf*r.normal(0, 1)*a)[:, None]*np.array(d)
    mz = k['mund'][2]; q = r.uniform(.5, 1.)      # freundlicher Mund: Winkel hoch und nach aussen, Wangen mit
    for sd in (-1, 1):
        for c, s, d in (((sd*.0245, -.134, mz+.001), .0105, (.0022*sd, .0012, .0044)), ((sd*.040, -.122, mz+.020), .020, (.0012*sd, -.0022, .0022))): V = V+(np.exp(-(((V-np.array(c))/s)**2).sum(1))*q)[:, None]*np.array(d)
    ax = k['au'][0][0][0]
    for sd in (-1, 1): V = V+(np.exp(-(((V-np.array([sd*abs(ax), -.134, e[2]+.0085]))/v3(.017, .012, .0055))**2).sum(1)))[:, None]*v3(0, -.0008, -.0042)+(np.exp(-(((V-np.array([sd*abs(ax), -.134, e[2]-.0075]))/v3(.016, .012, .0050))**2).sum(1)))[:, None]*v3(0, -.0004, .0018)
    k['V'] = V; k['N'] = normalen(V, k['F']); return k
def hautfarbe(k, T, ton, rot=1., strich=None):      # Haut je Ecke: Wangen, Nase, Knie, Ellbogen, Haende roetlicher, Fusssohlen hell, Lippen, Brustwarzen
    c = np.tile(np.array(ton, float), (len(T.V), 1)); e = k['auge']; V = T.V; g = k['J']; G = lambda p, s: np.maximum(np.exp(-(((V-np.array(p))/s)**2).sum(1)), np.exp(-(((V-np.array(p)*v3(-1, 1, 1))/s)**2).sum(1)))
    r = .75*G((.042, -.125, e[2]-.042), .024)+.8*G((0, -.175, e[2]-.038), .017)+.6*G((.079, -.01, e[2]-.015), .03)+.55*G(g['unterschenkel.L'][0], .075)+.5*G(np.array(g['unterarm.L'][0])+v3(0, .03, 0), .05)+.45*G(g['m0.L'][0], .06)+.35*G(g['schulter.L'][1], .11)+.35*G((0, -.10, g['hals'][0][2]-.06), .10)+.4*G(g['fuss.L'][1], .07); c *= 1+np.clip(r*rot, 0, 1)[:, None]*v3(.10, -.20, -.24)
    if T.m == 'gasthaut_lippe': c = c*v3(.86, .60, .66)
    return c
def bw(k, c, V):      # Brustwarzen beim Mann
    b = k['J']['becken'][0][2]; q = (k['V'][:, 2] > b+.33) & (k['V'][:, 2] < b+.42) & (k['V'][:, 0] > .08) & (k['V'][:, 0] < .14); n = k['V'][q][k['V'][q][:, 1].argmin()]; d = np.minimum(L((V-n)*[1, .5, 1], axis=1), L((V-n*[-1, 1, 1])*[1, .5, 1], axis=1)); return c*(1-np.clip((.017-d)/.008, 0, 1)[:, None]*v3(.30, .50, .52))
HAAR = dict(dunkel=(.050, .032, .021), braun=(.105, .062, .036), blond=(.34, .235, .125), grau=(.30, .29, .275), rot=(.21, .085, .034), schwarz=(.020, .017, .016))
W19 = [n for n in NAMEN if not (n[1:3] in ('0.', '1.', '2.'))]; NR19 = {n: i for i, n in enumerate(W19)}; ZU = np.zeros((len(NAMEN), len(W19)))
for n in NAMEN: ZU[NR[n], NR19[n if n in NR19 else 'hand.'+n[-1]]] = 1
print('Knochen', len(W19), W19)
class Netz:      # Sammelstelle fuer Ecken mit Stoff, Farbe, Gewicht
    def __init__(s): s.V, s.N, s.F, s.st, s.c, s.w, s.a, s.o = [], [], [], [], [], [], [], 0
    def dazu(s, V, F, m, farbe, N=None, w=None, a=None):
        V = np.asarray(V, float).reshape(-1, 3); F = [list(f) for f in F if len(set(f)) > 2]; n = len(V); N = normalen(V, F) if N is None else np.asarray(N, float); s.V.append(V); s.N.append(N/(L(N, axis=1)[:, None]+1e-9)); s.F += [([x+s.o for x in f], SN[m]) for f in F]; s.st.append(np.full(n, SN[m])); s.c.append(np.broadcast_to(np.asarray(farbe, float), (n, 3)).copy()); s.w.append(np.zeros((n, len(W19))) if w is None else np.asarray(w, float)); s.a.append(np.zeros(n) if a is None else np.asarray(a, float)); s.o += n; return s
    def feld(s): return tuple(np.concatenate(x) for x in (s.V, s.N, s.st, s.c, s.w, s.a))
def orient(V, F, N):      # Dreiecke nach der Normalen ausrichten
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); um = (n*N[F].sum(1)).sum(1) < 0; F = F.copy(); F[um] = F[um][:, ::-1]; return F
class Datei:
    def __init__(s): s.E, s.I, s.B, s.nv, s.ni, s.nb, s.kopf = [], [], [], 0, 0, 0, dict(stoffe=STOFFE, knochen=W19, gaeste=[], dinge=[])
    def netz(s, V, N, st, c, w, a, F):
        V = V[:, [0, 2, 1]]*[1, 1, -1]; N = N[:, [0, 2, 1]]*[1, 1, -1]; F = orient(V, F, N); n = len(V); e = np.zeros(n, np.dtype([('p', '<i2', 3), ('s', 'u1'), ('a', 'u1'), ('n', '<i2', 3), ('f', '<i2'), ('j', 'u1', 4), ('w', 'u1', 4), ('c', 'u1', 4)])); assert np.abs(V).max() < 4.09, np.abs(V).max()
        e['p'] = np.round(V*8000); e['s'] = st; e['a'] = np.clip(a*255, 0, 255); e['n'] = np.round(N*32767); j = np.argsort(-w, axis=1)[:, :4]; g = np.take_along_axis(w, j, 1); g = g/np.maximum(g.sum(1), 1e-9)[:, None]; g = np.round(g*255); g[:, 0] += (255-g.sum(1))*(w.sum(1) > 0); e['j'] = j; e['w'] = np.clip(g, 0, 255); sk = np.where(np.isin(st, [SN['haar'], SN['linse']]), 4., 1.); e['c'][:, :3] = np.clip(np.round(c*sk[:, None]*255), 0, 255); e['c'][:, 3] = 255
        s.E.append(e.tobytes()); s.I.append(np.asarray(F, '<u4').tobytes()); r = [s.nv, n, s.ni, F.size]; s.nv += n; s.ni += F.size; return r
    def schreibe(s, ziel):
        k = json.dumps(s.kopf, separators=(',', ':')).encode(); k += b' '*(-len(k) % 4); s.kopf.update(); d = b'BAD1'+struct.pack('<4I', len(k), s.nv, s.ni, s.nb)+k+b''.join(s.E)+b''.join(s.I)+b''.join(s.B); open(ziel, 'wb').write(zlib.compress(d, 9) if os.environ.get('DICHT', '1') == '1' and s is GROSS else d); print('DATEI', ziel, os.path.getsize(ziel), 'Ecken', s.nv, 'Dreiecke', s.ni//3)
GROSS, KLEIN = Datei(), Datei()
def dreiecke(F): D, m = [], []; [(D.append([f[0], f[i], f[i+1]]), m.append(s)) for f, s in F for i in range(1, len(f)-1)]; return np.array(D), np.array(m)
def duenner(N, anteil, wahl=None):      # ausgeduennte Fassung; Gewicht, Farbe und Normale wandern beim Ausduennen mit, Stoffraender bleiben stehen
    V, No, st, c, w, a = N.feld(); D, m = dreiecke(N.F); g = np.ones(len(D), bool) if wahl is None else wahl(D, m); D, m = D[g], m[g]; me = bpy.data.meshes.new('d'); me.from_pydata(V.tolist(), [], D.tolist()); [me.materials.append(None) for _ in STOFFE]; me.polygons.foreach_set('material_index', m.astype(np.int32))
    for nn, f in (('q_no', No), ('q_c', c), ('q_a', np.stack([a, a, a], 1))): me.attributes.new(nn, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(f, 'f4').ravel())
    nw = w.shape[1]; [me.attributes.new(f'q_w{k}', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(np.pad(w, ((0, 0), (0, -nw % 3)))[:, k*3:k*3+3], 'f4').ravel()) for k in range((nw+2)//3)]
    o = bpy.data.objects.new('d', me); bpy.context.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.00005); bm.verts.ensure_lookup_table(); rand = [v.index for v in bm.verts if any(len(e.link_faces) == 1 or len({f.material_index for f in e.link_faces}) > 1 for e in v.link_edges) and any(STOFFE[f.material_index] == 'stoff' for f in v.link_faces)]; nz = len(bm.verts); bm.to_mesh(me); bm.free()
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = anteil
    if len(rand) and len(rand) < nz*.5: fr = o.vertex_groups.new(name='frei'); fr.add(range(nz), 1, 'REPLACE'); fr.add(rand, .35, 'REPLACE'); md.vertex_group = 'frei'; md.vertex_group_factor = 4
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); q.calc_loop_triangles(); X = np.array([v.co for v in q.vertices]); T = [(tuple(t.vertices), q.polygons[t.polygon_index].material_index) for t in q.loop_triangles]
    def feld(nn): f = np.empty(len(X)*3, 'f4'); q.attributes[nn].data.foreach_get('vector', f); return f.reshape(-1, 3).astype(float)
    n2, c2, a2 = feld('q_no'), feld('q_c'), feld('q_a')[:, 0]; w2 = np.concatenate([feld(f'q_w{k}') for k in range((nw+2)//3)], 1)[:, :nw].clip(0); n2 /= L(n2, axis=1)[:, None]+1e-9; w2 /= np.maximum(w2.sum(1), 1e-9)[:, None]; e.to_mesh_clear(); bpy.data.objects.remove(o); nr, VI, F = {}, [], []
    for t, s in T:
        f = []
        for x in t:
            if (x, s) not in nr: nr[x, s] = len(VI); VI.append((x, s))
            f.append(nr[x, s])
        F.append(f)
    i = np.array([x[0] for x in VI]); s = np.array([x[1] for x in VI]); I = np.where(st == SN['auge'])[0]; t = KDTree(max(1, len(I))); [t.insert(V[j], int(j)) for j in I]; t.balance(); C = c2[i]
    for j in np.where(s == SN['auge'])[0]: C[j] = c[t.find(X[i[j]])[1]]      # Iris nicht mit dem Weiss vermischen
    return X[i]+n2[i]*(s == SN['stoff'])[:, None]*.0022, n2[i], s, C, w2[i], a2[i], np.array(F)
FPS = 12; ERG = []
def gast(name, k, gr, haut, haarf, kleid, frisur, brille, bart, T, pose, ort, yaw, sitz=None, dinge=(), kleidf=None, blick=0, **mehr):
    """pose(t, zf) -> (Haltungen, Verschiebung des Beckens); zf = Hoehe des Bodens in Koerpermassen; sitz: Hoehe der Sitzflaeche ueber dem Boden, None = steht"""
    if NUR and name not in NUR.split(','): return
    becken = W[:, NR['becken']]+W[:, NR['oberschenkel.L']]+W[:, NR['oberschenkel.R']]; zf = 0. if sitz is None else .79-sitz/gr
    TW.clear()
    for _ in range(3):
        v, weg = pose(0., zf); H = Lage(k, weg).lauf(v); P, Pn = H.haut(k['V'], k['N'], W)
        if sitz is None: break
        zf = P[(np.abs(P[:, 1]-k['J']['becken'][0][1]) < .10) & (becken > .6)][:, 2].min()+.012-sitz/gr
    dz = -zf*gr
    if sitz is None and mehr.get('stand', 1): dz = -P[:, 2].min()*gr+.002
    kl = kleid(k); T_ = koerper(k, 'haut', kl)+kl; N = Netz(); auge = k['auge']
    for t in T_:
        if t.m not in ('haut', 'gasthaut_lippe') and len(t.F) < 330: t.w = t.w.copy(); x = t.w[:, ARM].sum(1); t.w[:, ARM] = 0; t.w[:, NR['brust']] += x
        V, No = H.haut(t.V, t.N if t.N is not None else np.zeros_like(t.V), t.w); No = No if t.N is not None else normalen(V, t.F); hf = t.m in ('haut', 'gasthaut_lippe'); c = hautfarbe(k, t, haut) if hf else kleidf(t) if callable(kleidf) else np.array(kleidf)
        if hf and k['N'] is not None and mehr.get('mann'): c = bw(k, c, t.V)
        atem = np.exp(-(((t.V-v3(0, -.10, k['J']['brust'][0][2]-.02))/v3(.17, .15, .17))**2).sum(1))*(np.abs(t.V[:, 0]) < .22); N.dazu(V*gr+[0, 0, dz], t.F, 'haut' if hf else 'stoff', c, No, t.w@ZU, atem)
    for sd, V, F, m_, c in dinge:      # Gegenstaende in der Hand: Achse z = Zeigefingerseite, Ursprung in der Griffmitte
        ha = f'hand.{sd}'; w = float(L(np.zeros(1))); mi = (H.H[f'm1.{sd}']+H.H[f'd2.{sd}']+H.H[f'r1.{sd}'])/3; fi, kn = handruhe(k, sd); A = achsen(kn, fi); q = H.R[ha]; ax = np.stack([qv(q, A[:, 1]), qv(q, A[:, 2]), qv(q, A[:, 0])], 1); X = np.asarray(V, float)@ax.T+mi*gr+[0, 0, dz]; N.dazu(X, F, m_, c, w=np.tile(np.eye(len(W19))[NR19[ha]], (len(X), 1)))
    # Kopf als starres Stueck
    N2 = Netz(); art = {'haar': 'haar', 'gastauge': 'auge', 'gastiris': 'auge', 'kunststoff_schwarz': 'plast', 'linsenlack': 'linse', 'hemd': 'stoff'}; hf = np.array(HAAR[haarf])
    for t in kopf_teile(k, frisur, brille, bart):
        if t.m == 'haar' and frisur == 'offen' and len(t.V) % 16 == 0 and len(t.V) > 20000:      # Straehnen vor dem Gesicht weglassen
            R = t.V.reshape(-1, 8, 2, 3); q = R.mean(2); vor = ((np.abs(q[..., 0]) < .058) & (q[..., 1] < -.075) & (q[..., 2] < auge[2]+.052) & (q[..., 2] > auge[2]-.16)).any(1); i = np.arange((~vor).sum()); g = (i[:, None]*16+np.arange(7)*2).ravel(); t = Teil(R[~vor].reshape(-1, 3), np.stack([g, g+1, g+3, g+2], 1).tolist(), t.w.reshape(-1, 16, len(NAMEN))[~vor].reshape(-1, len(NAMEN)), t.m, t.N.reshape(-1, 16, 3)[~vor].reshape(-1, 3))
        V, No = H.haut(t.V, t.N if t.N is not None else np.zeros_like(t.V), t.w); No = No if t.N is not None else normalen(V, t.F); n = len(V); c = {'haar': hf*(rg.uniform(.7, 1.35, (n//2+1, 1)).repeat(2, 0)[:n]), 'gastauge': (.60, .56, .52), 'gastiris': mehr.get('iris', (.07, .045, .022)), 'kunststoff_schwarz': (.014, .014, .015), 'linsenlack': (.010, .009, .010), 'hemd': (.05, .05, .06)}[t.m]; N2.dazu(V*gr+[0, 0, dz], t.F, art[t.m], c, No, t.w@ZU)
    TW.clear(); n = int(round(T*FPS)); B = np.zeros((n, len(W19), 7)); h0 = {b: (H.R[b].copy(), H.H[b].copy()) for b in W19}; bruch = []; um = lambda q: (q.x, q.z, -q.y, q.w); alt = None
    for i in range(n):
        v, weg = pose(i/FPS, zf); X = Lage(k, weg).lauf(v); QA = {}
        for j, b in enumerate(W19):
            q = X.R[b] @ h0[b][0].inverted(); q.normalize(); t = X.H[b]*gr+[0, 0, dz]-qv(q, h0[b][1]*gr+[0, 0, dz]); q = np.array(um(q)); pa = X.J[b][2]; q = -q if (q@QA[pa] if pa else (q@alt[j] if alt is not None else q[3])) < 0 else q; QA[b] = q; bruch += [b] if alt is not None and q@alt[j] < 0 else []; B[i, j] = [*q, t[0], t[2], -t[1]]
        alt = B[i, :, :4]
    sp = np.abs(np.diff(np.r_[B, B[:1]], axis=0)[..., 4:]).max(); d = np.r_[np.round(B[..., :4]*32767).reshape(n, -1, 4).astype(int).tolist()] if False else None; q = np.concatenate([np.round(B[..., :4]*32767), np.round(np.clip(B[..., 4:], -4, 4)*8000)], 2).astype('<i2')
    nk = H.H['hals']*gr+[0, 0, dz]; au = H.H['kopf']+qv(H.R['kopf'], auge-np.array(k['J']['kopf'][0])); au = au*gr+[0, 0, dz]; info = dict(n=name, ort=[float(x) for x in ort], yaw=float(yaw), bilder=n, fps=FPS, nacken=[round(float(x), 4) for x in (nk[0], nk[2], -nk[1])], auge=[round(float(x), 4) for x in (au[0], au[2], -au[1])], blick=blick, **{a: b for a, b in mehr.items() if a not in ('mann', 'iris', 'stand', 'strich')})
    for D, leicht in ((GROSS, 0), (KLEIN, 1)):
        x = dict(info)
        if not leicht:
            for nn, m in (('koerper', N), ('kopf', N2)): V, No, st, c, w, a = m.feld(); x[nn] = D.netz(V, No, st, c, w, a, dreiecke(m.F)[0])
        else:
            x['koerper'] = D.netz(*duenner(N, 3300/max(1, len(dreiecke(N.F)[0])))); V2, No2, st2, c2, w2, a2 = N2.feld(); kap = len(N2.V[0]); mu = SN['haar']
            x['kopf'] = D.netz(*duenner(leichthaar(N2, frisur, hf), .55))
        x['bahn0'] = D.nb; D.B.append(q.tobytes()); D.nb += q.size; D.kopf['gaeste'].append(x)
    print('GAST', name, 'Dreiecke', len(dreiecke(N.F)[0]), 'Kopf', len(dreiecke(N2.F)[0]), 'Bilder', n, 'Vorzeichenbruch', bruch, 'Schluss', bool((np.sum(B[-1, :, :4]*B[0, :, :4], 1) > 0).all()), 'Hoehe', (N.feld()[0][:, 2]).min().round(3), N.feld()[0][:, 2].max().round(3), flush=True)
def leichthaar(N2, frisur, hf):      # fuers Handy: Kappe statt Straehnen, dazu jede zehnte Straehne breiter
    M_ = Netz(); o = 0; erst = True
    for V, N_, st, c in zip(N2.V, N2.N, N2.st, N2.c):
        n = len(V); F = [[x-o for x in f] for f, s in N2.F if o <= f[0] < o+n]; m = STOFFE[st[0]]; w = np.tile(np.eye(len(W19))[NR19['kopf']], (n, 1))
        if m == 'haar' and erst: erst = False; M_.dazu(V+N_*(.006 if frisur == 'kurz' else .010), F, m, hf, N_, w)
        elif m == 'haar' and len(F) > 1500:
            je = {4: 8, 8: 16, 12: 24}.get(4 if frisur == 'kurz' else 8, 16) if len(F) != 420*11 else 24
            if je > 8:
                R = V.reshape(-1, je//2, 2, 3); s = 9 if je == 16 else 14; R = R[::s]; mi = R.mean(2, keepdims=True); R = mi+(R-mi)*(7 if je == 16 else 6); x = R[:, ::1 if je == 16 else 2]; kk = x.shape[1]; nn = N_.reshape(-1, je//2, 2, 3)[::s][:, ::1 if je == 16 else 2]; i = (np.arange(len(x))[:, None]*kk*2+np.arange(kk-1)*2).ravel(); M_.dazu(x.reshape(-1, 3), np.stack([i, i+1, i+3, i+2], 1).tolist(), m, hf, nn.reshape(-1, 3), np.tile(np.eye(len(W19))[NR19['kopf']], (x.shape[0]*kk*2, 1)))
        elif m == 'haar' and len(F) <= 300: M_.dazu(mix(V, V.reshape(-1, 6, 3).mean(1).repeat(6, 0) if n % 6 == 0 else V, -.5), F[::2], m, hf*.8, N_, w)
        elif m != 'haar': M_.dazu(V, F, m, c, N_, w)
        o += n
    return M_
# ---------- Dinge: Koerperachsen wie oben (x links, -y vorne, z oben), Meter
def ding(name, N, ort, yaw, anteil=.4, **mehr):
    if NUR and name not in NUR.split(','): return
    V, No, st, c, w, a = N.feld(); GROSS.kopf['dinge'].append(dict(n=name, ort=[float(x) for x in ort], yaw=float(yaw), netz=GROSS.netz(V, No, st, c, w, a, dreiecke(N.F)[0]), **mehr)); q = duenner(N, anteil) if anteil < 1 else (*N.feld(), dreiecke(N.F)[0]); KLEIN.kopf['dinge'].append(dict(n=name, ort=[float(x) for x in ort], yaw=float(yaw), netz=KLEIN.netz(*q), **mehr)); print('DING', name, len(dreiecke(N.F)[0]), len(q[6]), flush=True)
def gitterF(a, b, zu=False): return [[i*b+j, i*b+(j+1) % b, (i+1)*b+(j+1) % b, (i+1)*b+j] for i in range(a-1) for j in range(b if zu else b-1)]
def stange(N, P, r, m, c, n=10, kappe=True):
    P = np.asarray(P, float); t = np.gradient(P, axis=0); t /= L(t, axis=1)[:, None]; up = v3(.13, .21, 1.); V, NN = [], []; rr = np.broadcast_to(r, len(P))
    for i in range(len(P)): a = ein(np.cross(t[i], up)) if L(np.cross(t[i], up)) > .05 else ein(np.cross(t[i], v3(1, .2, 0))); b = np.cross(t[i], a); up = b if i else b; w = np.arange(n)*2*math.pi/n; d = np.cos(w)[:, None]*a+np.sin(w)[:, None]*b; V.append(P[i]+d*rr[i]); NN.append(d)
    N.dazu(np.concatenate(V), gitterF(len(P), n, True), m, c, np.concatenate(NN))
    if kappe:
        for i, s in ((0, -1), (-1, 1)): N.dazu(np.r_[V[i], [P[i]]], [[j, (j+1) % n, n] for j in range(n)], m, c, np.tile(t[i]*s, (n+1, 1)))
def dreher(N, pr, m, c, o=(0, 0, 0), n=28, kante=False):      # Drehkoerper um z; pr von unten nach oben, aussen herum
    pr = np.array(pr, float); w = np.arange(n)*2*math.pi/n; V = np.stack([pr[:, 0:1]*np.cos(w), pr[:, 0:1]*np.sin(w), np.repeat(pr[:, 1:2], n, 1)], 2)+np.array(o)
    if kante: [N.dazu(np.r_[V[i], V[i+1]], gitterF(2, n, True), m, c(pr[i, 1]) if callable(c) else c) for i in range(len(pr)-1)]
    else: N.dazu(V.reshape(-1, 3), gitterF(len(pr), n, True), m, np.repeat([c(z) for z in pr[:, 1]], n, 0) if callable(c) else c)
def kasten(N, c, x, y, z, m, f, r=.006):      # Quader mit gefasten Kanten; x, y, z = halbe Kanten (Vektoren)
    c, x, y, z = [np.asarray(q, float) for q in (c, x, y, z)]; A = np.stack([x, y, z]); l = L(A, axis=1); A /= l[:, None]; V, F = [], []
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); [setattr(v, 'co', Vector((v.co.x*l[0], v.co.y*l[1], v.co.z*l[2]))) for v in bm.verts]; bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(r, l.min()*.45), segments=2, affect='EDGES', profile=.5); bm.verts.index_update(); V = np.array([v.co for v in bm.verts]); F = [[v.index for v in q.verts] for q in bm.faces]; bm.normal_update(); fl = [np.array(q.normal) for q in bm.faces]; ar = [q.calc_area() for q in bm.faces]; bm.free(); no = np.zeros_like(V)
    for f_, n_, a_ in zip(F, fl, ar): no[f_] += n_*a_
    N.dazu(V@A+c, F, m, f, no@A)
def tuch(N, o, x, y, nx, ny, m, farbe, hub=None, dick=.006):      # rechteckiges Tuch, zwei Seiten
    o, x, y = map(lambda q: np.asarray(q, float), (o, x, y)); n = ein(np.cross(x, y)); u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij'); P = o+u[..., None]*x+v[..., None]*y
    if hub is not None: P = P+(hub(u, v)[..., None]*n if hub(u, v).ndim == 2 else hub(u, v))
    c = np.array([[farbe(a, b) for b in np.linspace(-1, 1, ny)] for a in np.linspace(-1, 1, nx)], float).reshape(-1, 3); g = gitterF(nx, ny); Q = P.reshape(-1, 3); no = normalen(Q, g); N.dazu(Q+no*dick/2, g, m, c, no); N.dazu(Q-no*dick/2, [f[::-1] for f in g], m, c, -no)
def kissen(N, o, x, y, dick, felder, farbe, m='polster', nx=46, ny=26):      # Polster mit Absteppungen; x laengs, y quer, Unterseite in der Ebene
    o, x, y = map(lambda q: np.asarray(q, float), (o, x, y)); n = ein(np.cross(x, y)); lx, ly = L(x), L(y); u = np.linspace(-1, 1, nx); v = np.linspace(-1, 1, ny); U, V_ = np.meshgrid(u, v, indexing='ij'); rand = (1-np.abs(U)**(lx/.03))**.35*(1-np.abs(V_)**(ly/.03))**.35; naht = np.abs(np.sin((U+1)/2*felder*math.pi)); h = dick*rand*(.72+.28*naht**.5); P = o+U[..., None]*x+V_[..., None]*y; c = np.array([[farbe(a, b) for b in v] for a in u], float).reshape(-1, 3); g = gitterF(nx, ny); oben = (P+h[..., None]*n).reshape(-1, 3); unten = (P+(dick*.1*(1-rand))[..., None]*n).reshape(-1, 3); N.dazu(oben, g, m, c); N.dazu(unten, [f[::-1] for f in g], m, c)
def klumpen(N, o, r, m, c, seed=0, rau=.15, n=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1); V = np.array([v.co for v in bm.verts]); F = [[v.index for v in q.verts] for q in bm.faces]; bm.free(); q = np.random.default_rng(seed); V = V*(1+rau*sum(np.sin(V@q.normal(0, 1, 3)*q.uniform(1.5, 4)+q.uniform(0, 6)) for _ in range(4))/2)[:, None]; N.dazu(V*np.array(r)+np.array(o), F, m, c(V) if callable(c) else c)
def flasche(N, o, voll=.6, braun=True, um_=None):      # Bierflasche: Boden bei o
    f = v3(.085, .028, .008) if braun else v3(.02, .10, .03); dreher(N, [(.001, 0), (.029, 0), (.0325, .004), (.0325, .125), (.0308, .148), (.021, .180), (.0140, .203), (.0128, .240), (.0142, .241), (.0142, .249), (.0100, .249), (.009, .240)], 'glas', f, o, 22); dreher(N, [(.0329, .035), (.0331, .036), (.0331, .108), (.0329, .109)], 'papier', lambda z: (.72, .45, .04) if .05 < z < .09 else (.75, .73, .66), o, 22)
FLA = Netz(); flasche(FLA, (0, 0, -.075)); GLA = Netz(); dreher(GLA, [(.001, 0), (.027, 0), (.029, .004), (.033, .115), (.0345, .150), (.0325, .150), (.0315, .118), (.001, .118)], 'glas', lambda z: (.62, .22, .015) if z < .12 else (.55, .56, .55), (0, 0, -.07), 22)
def inhand(sd, N): V, No, st, c, w, a = N.feld(); o = 0; r = []; return [(sd, v, [[x-o0 for x in f] for f, s in N.F if o0 <= f[0] < o0+len(v)], STOFFE[int(t[0])], q) for v, t, q, o0 in zip(N.V, N.st, N.c, np.cumsum([0]+[len(v) for v in N.V[:-1]]))]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'badeszene.py'), encoding='utf-8').read(), 'badeszene.py', 'exec'))
GROSS.schreibe(ZIEL); KLEIN.schreibe(LEICHT)
