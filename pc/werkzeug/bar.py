"""Sail-in-Bar nach Fotos: flaches Floss auf zwei rostigen Stahlrohren, gruener Filz, Banner, grosser Marktschirm, offene Theke, dunkle Wand mit Glas.
blender -b --factory-startup --python pc/werkzeug/bar.py -- ziel.glb      danach: python tools/glb_tausch.py app/assets/orte.glb ziel.glb
Achsen: x laengs (Wand bei -x, Badeleiter bei +x), y links, z oben. Echte Firmenzeichen von Schirm und Banner sind absichtlich nicht nachgebildet."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
ZIEL = sys.argv[sys.argv.index('--')+1]; TR = Matrix.Translation; R_ = Matrix.Rotation; pi = math.pi; S = random.Random(5)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
# Name: Farbe linear, Rauheit, Deckung
FARBE = dict(aluminium=(.74, .75, .76, .4), stahl=(.60, .61, .62, .25), chrom=(.75, .76, .77, .1), rostrohr=(.21, .115, .065, .85), rosttraeger=(.085, .060, .045, .8), filz=(.022, .078, .046, .95), pvc_hell=(.56, .67, .74, .4), pvc_gelb=(.42, .54, .035, .4), pvc_blau=(.022, .045, .22, .4), pvc_braun=(.20, .030, .014, .4), pvc_schwarz=(.012, .012, .013, .4),
    schirm_navy=(.0085, .0125, .040, .95), schirm_rot=(.55, .030, .022, .8), schirm_weiss=(.70, .70, .68, .8), siebdruck=(.030, .017, .012, .38), kunststoff_schwarz=(.014, .014, .015, .5), rahmen_grau=(.30, .31, .32, .5), lack_weiss=(.70, .72, .73, .3), lack_blau=(.30, .52, .66, .3), glasscheibe=(.86, .92, .92, .04, .10), glasschrift=(.72, .76, .76, .6), geflecht=(.60, .45, .17, .55), geflecht_hell=(.62, .54, .38, .55), rattan=(.035, .020, .013, .6), tischblau=(.022, .032, .070, .35),
    flasche_gruen=(.012, .085, .022, .08), flasche_braun=(.085, .028, .008, .08), flasche_klar=(.42, .47, .45, .06), etikett_weiss=(.70, .69, .64, .6), etikett_gelb=(.68, .42, .03, .6), etikett_rot=(.42, .03, .025, .6), saft=(.72, .26, .015, .2), schale_orange=(.72, .23, .012, .55), schale_limette=(.20, .38, .03, .5), topf_orange=(.62, .16, .025, .4), papier=(.74, .73, .70, .8), seil=(.62, .60, .54, .9), gummi_weiss=(.70, .69, .66, .5), gummi_rot=(.50, .055, .03, .5), segel_gruen=(.012, .16, .045, .8), segel_gelb=(.72, .50, .02, .8), segel_rot=(.48, .022, .018, .8), segel_beige=(.52, .47, .40, .95), segel_hellblau=(.24, .36, .46, .95), glas_trinken=(.86, .90, .90, .04, .16))
M = {}
def mat(n):
    if n not in M:
        m = M[n] = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; f = FARBE[n]; b.inputs['Base Color'].default_value = (*f[:3], 1); b.inputs['Roughness'].default_value = f[3]; b.inputs['Alpha'].default_value = f[4] if len(f) > 4 else 1; b.inputs['Metallic'].default_value = 1. if n in ('stahl', 'aluminium', 'chrom') else 0.
    return M[n]
class Netz:
    def __init__(s, name): s.name, s.d = name, {}
    def roh(s, V, F, m, T=None, bev=0, seg=2, winkel=.65, dick=0):
        bm = bmesh.new(); v = [bm.verts.new(p) for p in V]
        for f in F:
            try: bm.faces.new([v[i] for i in f])
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if dick: bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=dick)
        if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .5], offset=bev, segments=seg, affect='EDGES', profile=.6)
        if T: bm.transform(T)
        s.bm(bm, m, winkel)
    def bm(s, bm, m, winkel=.65):
        for f in bm.faces: f.smooth = True
        for e in bm.edges: e.smooth = e.calc_face_angle(0) < winkel
        me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); s.d.setdefault(m, []).append(o)
    def kiste(s, c, g, m, T=None, bev=.004, seg=2):
        x, y, z = (q/2 for q in g); V = [(a*x, b*y, d*z) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]; s.roh(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, (T or Matrix()) @ TR(c), min(bev, min(g)*.3), seg)
    def rohr(s, P, r, m, n=12, T=None, zu=True, winkel=.65):
        P = [Vector(p) for p in P]; k = len(P); V, F, up = [], [], None; r = r if hasattr(r, '__len__') else [r]*k
        for i, p in enumerate(P):
            t = (P[min(i+1, k-1)]-P[max(i-1, 0)]).normalized(); a = t.cross(Vector((0, 0, 1)) if abs(t.z) < .95 else Vector((1, 0, 0))).normalized() if up is None else (up-t*up.dot(t)).normalized(); up = a; b = t.cross(a); V += [p+(a*math.cos(j*2*pi/n)+b*math.sin(j*2*pi/n))*r[i] for j in range(n)]
        for i in range(k-1): F += [(i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j) for j in range(n)]
        if zu: F += [tuple(range(n))[::-1], tuple(range((k-1)*n, k*n))]
        s.roh(V, F, m, T, winkel=winkel)
    def dreh(s, pr, m, T, n=24, winkel=.6):      # Drehkoerper: (Radius, Hoehe)
        V = [(r*math.cos(j*2*pi/n), r*math.sin(j*2*pi/n), z) for r, z in pr for j in range(n)]; s.roh(V, [(i*n+j, i*n+(j+1) % n, i*n+n+(j+1) % n, i*n+n+j) for i in range(len(pr)-1) for j in range(n)], m, T, winkel=winkel)
    def tuch(s, R, m, T=None, dick=0): n = len(R[0]); s.roh([p for r in R for p in r], [(i*n+j, i*n+j+1, i*n+n+j+1, i*n+n+j) for i in range(len(R)-1) for j in range(n-1)], m, T, winkel=1.2, dick=dick)
    def text(s, t, m, h, ab, font, breit=1, fein=.09, dehn=1):      # ab: (x, y in m) -> Ort
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h; c.align_x = 'LEFT'; c.align_y = 'CENTER'; c.resolution_u = 5; c.fill_mode = 'FRONT'; c.space_character = dehn; c.font = bpy.data.fonts.load('C:/Windows/Fonts/'+font); o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); x0 = min(v.co.x for v in bm.verts); x1 = max(v.co.x for v in bm.verts); k = breit/(x1-x0) if breit else 1; y0 = min(v.co.y for v in bm.verts); y1 = max(v.co.y for v in bm.verts)
        for v in bm.verts: v.co.x = (v.co.x-x0)*k; v.co.y -= (y0+y1)/2
        for _ in range(7):
            e = [e for e in bm.edges if e.calc_length() > fein]
            if not e: break
            bmesh.ops.subdivide_edges(bm, edges=e, cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts: v.co = ab(v.co.x, v.co.y)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); s.bm(bm, m, 1.2)
    def fertig(s):
        A = [o for l in s.d.values() for o in l]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in A]; bpy.context.view_layer.objects.active = A[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = s.name; print('NETZ', s.name, sum(len(p.vertices)-2 for p in o.data.polygons), 'Dreiecke', flush=True); return o
N = Netz('bar'); G = Netz('bar_glas'); ZD = 1.0; LX, LY = 13.0, 6.0; X0, X1, Y1 = -LX/2, LX/2, LY/2
def bogen(P, n=6):      # weiche Kurve durch die Punkte
    P = [Vector(p) for p in P]; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; A = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]
        for j in range(n): t = j/n; A.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return A+[P[-1]]
# ---------- Schwimmrohre mit gewoelbten Boeden, Schweissnaehten und Saetteln
for sd in (-1, 1):
    y = sd*2.36; pr = []; r = .50
    for i in range(9): a = i/8*pi/2; pr.append((X0+.10+.16*(1-math.sin(a)), r*max(.002, math.sin(a))**.5 if i else .004))
    naht = [X0+3.2, X0+6.4, X0+9.6]; x = X0+.30
    while x < X1-.30:
        q = min(abs(x-n) for n in naht); pr.append((x, r+(.007 if q < .012 else 0))); nx = [n+d for n in naht for d in (-.013, -.006, .006, .013) if n+d > x+1e-4]; x = min([x+.4]+nx)
    for i in range(9): a = (8-i)/8*pi/2; pr.append((X1-.10-.16*(1-math.sin(a)), r*max(.002, math.sin(a))**.5 if i < 8 else .004))
    N.rohr([(x, y, .28) for x, _ in pr], [q for _, q in pr], 'rostrohr', n=48, winkel=.5)
    for i in range(8):
        x = X0+.75+i*1.643
        for dx in (-.05, .05): N.kiste((x+dx*.9, y, .77), (.012, .62, .16), 'rosttraeger', bev=.002)
for i in range(8):      # Quertraeger: Doppel-T
    x = X0+.75+i*1.643
    for z, b, h in ((.945, .11, .012), (.795, .11, .012), (.87, .010, .15)): N.kiste((x, 0, z), (b, LY-.16, h), 'rosttraeger', bev=.002)
for y in (-Y1+.06, Y1-.06, -.9, .9): N.kiste((0, y, .905), (LX-.10, .06, .10), 'rosttraeger', bev=.004)
N.kiste((0, 0, .972), (LX-.04, LY-.04, .036), 'siebdruck', bev=.003)
# Filz in Bahnen, am Rand Aluwinkel
bahn = (LY-.12)/3
for i in range(3):
    y0 = -Y1+.06+i*bahn; nx = 66; R = [[(X0+.06+j*(LX-.12)/nx, y0+.004+k*(bahn-.008)/6, ZD-.002+.0035*max(0, math.sin(j*.9+i*2+k*.7)*math.sin(j*.37+k*1.3+i))-(.006 if k in (0, 6) else 0)) for j in range(nx+1)] for k in range(7)]; N.tuch(R, 'filz')
for sd in (-1, 1): N.kiste((0, sd*(Y1-.03), ZD-.03), (LX, .065, .074), 'aluminium', bev=.005); N.kiste((sd*(X1-.03), 0, ZD-.03), (.065, LY-.13, .074), 'aluminium', bev=.005)
for i in range(27):
    for sd in (-1, 1): N.dreh([(.002, .0055), (.007, .0045), (.0085, .0)], 'stahl', TR((X0+.25+i*.48, sd*(Y1-.03), ZD+.0065)), n=10)
# ---------- Banner an beiden Laengsseiten: Plane mit Oesen und Bindern an einem Rohrrahmen
BA, BB, ZU, ZO = X0+1.45, X1-.03, .12, .90
def welle(x, z): return .0055*math.sin(x*4.1+z*2)+.004*math.sin(x*9.7-z*5)*math.sin(z*8)+.012*math.sin((z-ZU)/(ZO-ZU)*pi)*(.5+.5*math.sin(x*1.3+1))
for sd in (-1, 1):
    ort = lambda x, z, d=0: Vector((x, sd*(Y1+.028+welle(x*sd, z)+d), z)); tt = BA+3.15 if sd < 0 else BB-3.15; nx = 150
    for a, b, m in ((BA, tt, 'pvc_hell' if sd < 0 else 'pvc_gelb'), (tt, BB, 'pvc_gelb' if sd < 0 else 'pvc_hell')):
        k = round((b-a)/.075); N.tuch([[ort(a+(b-a)*j/k, ZU+(ZO-ZU)*i/12) for j in range(k+1)] for i in range(13)], m)
    # Leserichtung von aussen: bei -y nach +x, bei +y nach -x
    A0 = BA if sd < 0 else BB; ri = -sd; auf = lambda x0: (lambda x, y: ort(A0+ri*(x0+x), (ZU+ZO)/2+y, .0022))
    N.text('sail in', 'pvc_blau', .80, auf(.34), 'BRUSHSCI.TTF', breit=2.35); N.text('DIE SCHWIMMENDE', 'pvc_braun', .60, auf(3.45), 'ariblk.ttf', breit=5.55); N.text('BAR', 'pvc_schwarz', .60, auf(9.35), 'ariblk.ttf', breit=1.75)
    for z in (ZU, ZO): N.rohr([(BA, sd*(Y1+.010), z+(.03 if z > .5 else -.03)), (BB, sd*(Y1+.010), z+(.03 if z > .5 else -.03))], .017, 'aluminium', n=10)
    for i in range(24):
        x = BA+.08+i*(BB-BA-.16)/23
        for z in (ZU+.03, ZO-.03): p = ort(x, z, .002); T = TR(p) @ R_(pi/2, 4, 'X'); N.dreh([(.006, -.002), (.006, .003), (.011, .003), (.013, -.002)], 'stahl', T, n=12); zz = z+(.055 if z > .5 else -.055); N.rohr(bogen([p, p+Vector((.008, sd*.006, (zz-z)*.5)), (x+.012, sd*(Y1+.022), zz+(.0 if z > .5 else 0))], 3), .0022, 'seil', n=5)
    # dunkle Verkleidung am Wandende
    N.kiste((X0+.72, sd*(Y1+.012), .53), (1.40, .018, .82), 'siebdruck', bev=.002)
# ---------- Wand am -x-Ende: dunkle Platten, helle Pfosten, Glas darueber mit geaetztem Schriftzug
WX = X0+.16; HP, HG = 1.12, 1.92
def feld(a, b, glas=True):      # Wandfeld von a nach b (x, y)
    a, b = Vector((*a, 0)), Vector((*b, 0)); l = (b-a).length; T = TR((a+b)/2+Vector((0, 0, ZD))) @ R_(math.atan2(b.y-a.y, b.x-a.x), 4, 'Z'); N.kiste((0, 0, HP/2+.03), (l-.07, .022, HP-.06), 'siebdruck', T, .002); N.kiste((0, 0, HP+.012), (l-.06, .045, .028), 'aluminium', T, .003); N.kiste((0, 0, .02), (l-.06, .045, .03), 'aluminium', T, .003)
    for i in range(5):
        for z in (.10, HP-.09): N.dreh([(.001, .004), (.006, .003), (.008, 0)], 'stahl', T @ TR((-l/2+.10+i*(l-.20)/4, .0112, z)) @ R_(-pi/2, 4, 'X'), n=8); N.dreh([(.001, .004), (.006, .003), (.008, 0)], 'stahl', T @ TR((-l/2+.10+i*(l-.20)/4, -.0112, z)) @ R_(pi/2, 4, 'X'), n=8)
    if glas:
        G.kiste((0, 0, (HP+HG)/2+.012), (l-.075, .010, HG-HP-.03), 'glasscheibe', T, .0015, 1); N.kiste((0, 0, HG+.012), (l-.06, .026, .018), 'aluminium', T, .003); return T
def pfosten(x, y, h): N.kiste((x, y, ZD+h/2), (.062, .062, h), 'lack_weiss', bev=.006); N.kiste((x, y, ZD+.006), (.14, .14, .012), 'stahl', bev=.003); N.kiste((x, y, ZD+h+.006), (.068, .068, .012), 'kunststoff_schwarz', bev=.004)
YW = Y1-.12; ys = [-YW+i*2*YW/4 for i in range(5)]
for i, (a, b) in enumerate(zip(ys, ys[1:])):
    T = feld((WX, a), (WX, b))
    if i in (1, 2): N.text('sail in', 'glasschrift', .34, lambda x, y, T=T: T @ Vector((x-.45, -.0062, (HP+HG)/2+.02+y)), 'BRUSHSCI.TTF', breit=.90, fein=.2)
for y in ys: pfosten(WX, y, HG+.03)
for sd in (-1, 1): feld((WX, sd*YW), (WX+1.15, sd*YW)); feld((WX+1.15, sd*YW), (WX+2.25, sd*YW), False); pfosten(WX+1.15, sd*YW, HG+.03); pfosten(WX+2.25, sd*YW, HP+.03)
# Kiste, Kuehlschrank und Lautsprecher an der Wand
N.kiste((WX+.48, -2.1, ZD+.46), (.72, 1.15, .90), 'kunststoff_schwarz', bev=.02); N.kiste((WX+.48, -2.1, ZD+.925), (.76, 1.19, .035), 'kunststoff_schwarz', bev=.01)
for y in (-2.4, -1.8): N.kiste((WX+.845, y, ZD+.84), (.018, .07, .10), 'stahl', bev=.004)
N.kiste((WX+.42, 2.15, ZD+.435), (.62, .62, .85), 'lack_weiss', bev=.015); N.kiste((WX+.735, 2.15, ZD+.45), (.02, .58, .78), 'rahmen_grau', bev=.006); G.kiste((WX+.748, 2.15, ZD+.46), (.006, .48, .66), 'glasscheibe', bev=.001)
for z in (.22, .44, .64):
    for i in range(6): pass
for bx, by, bz in ((WX+.45, -2.38, ZD+.945), (WX+.45, 2.15, ZD+.86)):
    N.kiste((bx, by, bz+.30), (.33, .36, .58), 'kunststoff_schwarz', bev=.03, seg=3); N.kiste((bx+.168, by, bz+.30), (.006, .32, .53), 'rahmen_grau', bev=.002)
    for z, r in ((bz+.20, .125), (bz+.45, .055)): N.dreh([(.002, .000), (r*.3, .004), (r*.5, -.012), (r*.9, .004), (r, .007), (r*1.08, 0)], 'kunststoff_schwarz', TR((bx+.171, by, z)) @ R_(pi/2, 4, 'Y'), n=28)
# ---------- Theke: gebogene helle Front zu den Gaesten, Edelstahlplatte, innen dunkle Regale
CX = -2.95; TI = .58; HT = 1.10
def front(y): return CX+.62*math.sqrt(max(0, 1-(y/2.15)**2))-.12
ys = [-1.62+i*3.24/40 for i in range(41)]
N.tuch([[(front(y), y, ZD+z) for y in ys] for z in (.09, .3, .6, .85, HT-.045)], 'lack_weiss', dick=.02); N.tuch([[(front(y)-.03, y, ZD+z) for y in ys] for z in (0, .09)], 'kunststoff_schwarz')
for yy in (-1.08, -.54, 0, .54, 1.08): N.rohr([(front(yy)+.0005, yy, ZD+.10), (front(yy)+.0005, yy, ZD+HT-.05)], .0022, 'rahmen_grau', n=5)
def platte(z, vor, hint, d, m, seit=.0):
    o = [(front(y)+vor, y*(1+seit)) for y in ys]; u = [(CX-TI+.28-hint, y*(1+seit)) for y in ys[::-1]]; P = o+u; n = len(P); N.roh([(x, y, z-d/2) for x, y in P]+[(x, y, z+d/2) for x, y in P], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n)), tuple(range(n, 2*n))], m, bev=min(.008, d*.3))
platte(ZD+HT, .13, .02, .045, 'stahl', .03)
for z in (.10, .46, .78): platte(ZD+z, -.03, 0, .02, 'siebdruck')
for sd in (-1, 1): N.kiste(((front(1.62)+CX-TI+.28)/2, sd*1.62, ZD+HT/2-.02), (front(1.62)-(CX-TI+.28)+.02, .025, HT-.05), 'lack_blau', bev=.004); N.kiste(((front(1.62)+CX-TI+.28)/2, sd*1.635, ZD+HT*.42), (front(1.62)-(CX-TI+.28)-.02, .006, .30), 'lack_weiss', bev=.002)
for y in (-.54, .54): N.kiste((CX-.08, y, ZD+.45), (.50, .02, .70), 'siebdruck', bev=.002)
FL = [(.0025, .0), (.030, .0), (.0325, .004), (.0325, .125), (.0305, .150), (.020, .185), (.0135, .205), (.0125, .235), (.0140, .238), (.0140, .247), (.0125, .249)]
def flasche(x, y, z, m, e=None, k=1., d=1., kopf='stahl', netz=None):
    T = TR((x, y, z)) @ R_(S.random()*6, 4, 'Z'); (netz or N).dreh([(r*d, h*k) for r, h in FL], m, T, n=20); N.dreh([(.0145*d, .236*k), (.0155*d, .252*k), (.012*d, .256*k), (.001, .256*k)], kopf, T, n=14)
    if e: N.dreh([(.0329*d, .035*k), (.0331*d, .036*k), (.0331*d, .110*k), (.0329*d, .111*k)], e, T, n=20)
def glas(x, y, z, h=.12, r=.034, m=None, voll=.7):
    T = TR((x, y, z)); G.dreh([(.001, 0), (r*.82, 0), (r*.86, .004), (r, h), (r-.002, h), (r*.82, .010), (.001, .010)], 'glas_trinken', T, n=20)
    if m: N.dreh([(.001, .011), (r*.81, .011), (r*.80+(r*.19)*voll-.002, h*voll), (.001, h*voll)], m, T, n=18)
ART = [('flasche_gruen', 'etikett_weiss'), ('flasche_braun', 'etikett_gelb'), ('flasche_klar', 'etikett_rot'), ('flasche_gruen', 'etikett_gelb'), ('flasche_klar', 'etikett_weiss'), ('flasche_braun', 'etikett_rot'), ('saft', 'etikett_weiss')]
for z in (.11, .47, .79):      # Regale, von hinten sichtbar
    for i in range(30):
        y = -1.52+i*.105
        if abs(abs(y)-.54) < .05 or S.random() < .18: continue
        m, e = S.choice(ART); flasche(CX-.20+S.uniform(-.02, .02), y, ZD+z, m, e, k=min(1.25, S.choice((.9, 1, 1.15, 1.25)) if z < .7 else .95), d=S.choice((1, 1.1, 1.2)), kopf=S.choice(('stahl', 'etikett_rot', 'kunststoff_schwarz')))
zt = ZD+HT+.0225
for i in range(15): m, e = S.choice(ART); y = .28+i*.078+S.uniform(-.012, .012); flasche(CX+.02+S.uniform(-.09, .09), y, zt, m, e, k=S.choice((1, 1.2, 1.3)), d=S.choice((1, 1.12, 1.22)), kopf=S.choice(('stahl', 'etikett_rot', 'kunststoff_schwarz')))
for i in range(4):
    for j in range(5): glas(CX-.06+i*.075, -1.42+j*.078, zt, .115)
# Zapfsaeule, Obstschale, Topf, Karten
T = TR((CX+.05, -.55, zt)); N.dreh([(.001, .0), (.085, .0), (.085, .012), (.038, .020), (.036, .30), (.045, .31), (.045, .40), (.03, .42), (.001, .425)], 'chrom', T, n=28); N.rohr(bogen([(CX+.09, -.55, zt+.35), (CX+.17, -.55, zt+.345), (CX+.185, -.55, zt+.29)], 5), .010, 'chrom', n=10); N.rohr([(CX+.10, -.55, zt+.36), (CX+.12, -.55, zt+.47)], [.007, .013], 'kunststoff_schwarz', n=10); N.kiste((CX+.17, -.55, zt+.012), (.17, .22, .024), 'stahl', bev=.004)
def schale(x, y, z):
    T = TR((x, y, z)); N.dreh([(.001, .004), (.06, .0), (.065, .006), (.12, .055), (.142, .095), (.146, .096), (.138, .092), (.115, .052), (.06, .010), (.001, .008)], 'stahl', T, n=32)
    for a, r, h, m, q in ((0, .06, .055, 'schale_orange', .040), (1.3, .065, .055, 'schale_orange', .041), (2.6, .06, .055, 'schale_limette', .031), (3.9, .062, .055, 'schale_orange', .040), (5.1, .064, .053, 'schale_limette', .032), (.8, .03, .105, 'schale_orange', .040), (3.2, .035, .10, 'schale_limette', .031)): N.dreh([(max(.0008, q*math.sin(k*pi/12)), -q*math.cos(k*pi/12)) for k in range(13)], m, T @ TR((r*math.cos(a), r*math.sin(a), h+q*.4)), n=18)
schale(CX+.18, -.98, zt); N.dreh([(.001, 0), (.085, 0), (.105, .17), (.112, .175), (.112, .195), (.103, .195), (.082, .02), (.001, .02)], 'topf_orange', TR((CX-.02, 1.50, zt)), n=28)
for y in (-.2, 1.2): N.kiste((0, 0, .10), (.004, .14, .20), 'papier', TR((CX+.34, y, zt)) @ R_(-.2, 4, 'Y'), bev=.0005); N.kiste((0, 0, .10), (.004, .14, .20), 'papier', TR((CX+.385, y, zt)) @ R_(.2, 4, 'Y'), bev=.0005)
N.kiste((CX-.10, .12, zt+.045), (.26, .20, .09), 'kunststoff_schwarz', bev=.01)
# ---------- Marktschirm 4,4 x 4,4 m: Tuch, Rippen, Streben, Mast, Sockel, Abspannseile
UX, UY, UR, UO, UU = -1.62, 0, 2.2, ZD+3.32, ZD+2.38
def dach(x, y):      # Hoehe des Tuchs ueber (x, y) relativ zum Mast, und Randfaktor
    a, b = max(abs(x), abs(y)), min(abs(x), abs(y)); s = a/UR; v = b/a if a > 1e-6 else 0; return UO-(UO-UU)*s**1.05-.055*s*math.sin(pi*v)
for q in range(4):
    c, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]; R = []
    for i in range(1, 17):
        u = i/16*UR; z = []
        for j in range(25): w = j/12-1; ein = 1-.022*(i/16)**2*math.sin(pi*abs(w)); a, b = u*ein, u*w*ein; x, y = c*a-s_*b, s_*a+c*b; z.append((UX+x, UY+y, dach(x, y)))
        R.append(z)
    N.tuch([[(UX, UY, UO)]*25]+R, 'schirm_navy'); N.tuch([R[-1], [(p[0], p[1], p[2]-.035) for p in R[-1]]], 'schirm_navy')
    def ab(x, y, h, dz): b = x; a = h-y; X, Y = c*a+s_*b, s_*a-c*b; return Vector((UX+X, UY+Y, dach(X, Y)+dz))
    for dz in (.004, -.004): N.text('sail in', 'schirm_rot', .52, lambda x, y: ab((x-.62)*-1, y, 1.42, dz), 'BRUSHSCI.TTF', breit=1.24, fein=.06); N.text('ATTERSEE', 'schirm_weiss', .15, lambda x, y: ab((x-.40)*-1, y, 1.80, dz), 'arialbd.ttf', breit=.80, fein=.06)
ma = [(UX, UY, ZD), (UX, UY, UO+.05)]; N.rohr(ma, .036, 'aluminium', n=20); N.dreh([(.001, .14), (.03, .13), (.045, .09), (.05, .05), (.09, .0)], 'schirm_navy', TR((UX, UY, UO-.03)), n=20); gl = ZD+2.28; N.dreh([(.037, -.06), (.062, -.06), (.066, -.02), (.066, .04), (.037, .05)], 'kunststoff_schwarz', TR((UX, UY, gl)), n=20); N.dreh([(.037, -.05), (.058, -.05), (.058, .0), (.037, .0)], 'kunststoff_schwarz', TR((UX, UY, UO-.09)), n=20); N.rohr([(UX+.036, UY, ZD+1.25), (UX+.10, UY, ZD+1.25)], .012, 'stahl', n=10); N.kiste((UX+.055, UY, ZD+1.25), (.07, .09, .13), 'aluminium', bev=.012); N.rohr([(UX+.09, UY, ZD+1.25), (UX+.13, UY, ZD+1.25), (UX+.135, UY, ZD+1.13)], .008, 'stahl', n=8)
for k in range(8):
    w = k*pi/4; r = UR*(1 if k % 2 == 0 else math.sqrt(2)); d = Vector((math.cos(w), math.sin(w), 0)); P = [Vector((UX, UY, 0))+d*(r*t) for t in (.02, .25, .5, .75, .99)]; P = [Vector((p.x, p.y, dach(p.x-UX, p.y-UY)-.022)) for p in P]; N.rohr(P, .012, 'aluminium', n=8); m = P[2]; N.rohr([(UX+d.x*.06, UY+d.y*.06, gl), m-Vector((0, 0, .012))], .010, 'aluminium', n=8); N.kiste(m-Vector((0, 0, .004)), (.035, .035, .035), 'kunststoff_schwarz', bev=.006)
    if k % 2: e = P[-1]; q = Vector((max(X0+2.6, min(X1, e.x+d.x*.35)), max(-Y1+.05, min(Y1-.05, e.y+d.y*.65)), ZD+.01)); N.rohr([e, q], .0035, 'seil', n=5); N.dreh([(.004, 0), (.016, .0), (.016, .03), (.004, .03)], 'stahl', TR(q), n=10)
N.kiste((UX, UY, ZD+.03), (.86, .86, .06), 'stahl', bev=.012); N.dreh([(.037, .30), (.055, .30), (.055, .07), (.09, .06)], 'stahl', TR((UX, UY, ZD)), n=20)
# ---------- Moebel
def weben(T, m, b, t, form, nb=26):      # Flechtwerk: schmale Baender in zwei Richtungen, abwechselnd oben und unten. form(u, v) -> (Ort, Normale), u v in -1..1
    for ri in (0, 1):
        n1 = round((b if ri == 0 else t)/.0155); n2 = round((t if ri == 0 else b)/.0155)
        for i in range(n1):
            c = (i+.5)/n1*2-1; h = .76/n1; R = [[], []]
            for j in range(n2+1):
                w = j/n2*2-1; hub = .0022*(1 if (i+j+ri) % 2 else -1)
                for k, q in ((0, c-h), (1, c+h)): p, no = form(*((q, w) if ri == 0 else (w, q))); R[k].append(T @ (p+no*hub))
            N.tuch(R, m)
def sessel(x, y, a, m, z=ZD):      # Bistrosessel: durchgehendes Alurohr, Armlehnen, geflochtener Sitz und Ruecken
    T = TR((x, y, z)) @ R_(a, 4, 'Z'); r = .0125
    for s in (-1, 1): N.rohr(bogen([(.27, s*.255, .008), (.245, s*.265, .35), (.225, s*.27, .60), (.17, s*.275, .665), (.0, s*.275, .675), (-.13, s*.262, .70), (-.215, s*.20, .765), (-.25, s*.10, .81), (-.258, 0, .82)], 7), r, 'aluminium', n=10, T=T); N.rohr(bogen([(-.13, s*.262, .69), (-.165, s*.255, .50), (-.215, s*.255, .22), (-.275, s*.262, .008)], 6), r, 'aluminium', n=10, T=T); N.rohr([(.235, s*.262, .425), (-.17, s*.254, .405)], .010, 'aluminium', n=8, T=T); [N.dreh([(.001, 0), (.016, 0), (.016, .022), (.013, .026)], 'kunststoff_schwarz', T @ TR((px, s*.258, 0)), n=10) for px in (.27, -.275)]
    N.rohr([(.232, -.262, .425), (.232, .262, .425)], .011, 'aluminium', n=8, T=T); N.rohr([(-.165, -.252, .405), (-.165, .252, .405)], .010, 'aluminium', n=8, T=T)
    def sitz(u, v): return Vector((.03+.205*v, .235*u, .442-.016*(1-u*u)*(1-v*v)+.012*v)), Vector((0, 0, 1))
    def rueck(u, v): w = u*1.12; return Vector((.045-.292*math.cos(w)+.006-.03*(v+1)/2, .262*math.sin(w)/math.sin(1.12)*.97, .605+.082*v+.055*(math.cos(w)-.6)*(v+1)/2)), Vector((math.cos(w), -math.sin(w), 0))
    weben(T, m, .47, .41, sitz); weben(T, m, .56, .165, rueck)
    P = [sitz(*q)[0] for q in [(-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1)]]; N.rohr(P, .009, m, n=6, T=T)
    for v in (-1, 1): N.rohr([rueck(-1+i/8, v)[0] for i in range(17)], .008, m, n=6, T=T)
def ding(x, y, z, k):
    if k == 0: glas(x, y, z, .13, .036, 'saft', .75); N.rohr([(x-.01, y, z+.02), (x+.035, y+.01, z+.20)], .003, 'etikett_rot', n=6)
    elif k == 1: flasche(x, y, z, 'flasche_gruen', None); N.dreh([(.001, -.0005), (.036, .0), (.038, .004), (.038, .125), (.034, .127)], 'rahmen_grau', TR((x, y, z)), n=20)
    elif k == 2: flasche(x, y, z, 'flasche_klar', 'etikett_weiss')
    elif k == 3: N.dreh([(.001, .004), (.035, .003), (.045, .0), (.05, .004), (.053, .028), (.049, .028), (.044, .010), (.001, .010)], 'stahl', TR((x, y, z)), n=24)
    elif k == 4: glas(x, y, z, .15, .033, 'etikett_gelb', .8); N.dreh([(.001, .121), (.026, .121), (.029, .140), (.001, .143)], 'papier', TR((x, y, z)), n=18)
    elif k == 5: N.kiste((x, y, z+.003), (.15, .21, .006), 'etikett_gelb', bev=.001)
    else: N.kiste((x, y, z+.005), (.075, .15, .009), 'kunststoff_schwarz', bev=.003)
def tisch(x, y, h, r, dinge, dreh=.4, z=ZD):
    T = TR((x, y, z)); hh = h; N.dreh([(.001, hh-.016), (r-.01, hh-.016), (r, hh-.012), (r+.002, hh-.004), (r-.004, hh), (r-.012, hh-.003), (.001, hh-.003)], 'aluminium', T, n=56, winkel=.4); N.rohr([(0, 0, .05), (0, 0, hh-.02)], .026, 'aluminium', n=20, T=T); N.dreh([(.027, .13), (.05, .10), (.055, .055), (.001, .05)], 'aluminium', T, n=20)
    for i in range(4): w = dreh+i*pi/2; L = .30 if h < .9 else .33; N.rohr([(.03*math.cos(w), .03*math.sin(w), .075), (.6*L*math.cos(w), .6*L*math.sin(w), .05), (L*math.cos(w), L*math.sin(w), .018)], [.020, .017, .013], 'aluminium', n=10, T=T); N.dreh([(.001, 0), (.018, 0), (.018, .014), (.012, .02)], 'kunststoff_schwarz', T @ TR((L*.97*math.cos(w), L*.97*math.sin(w), 0)), n=10)
    for i, k in enumerate(dinge): w = dreh*2.3+i*2*pi/max(1, len(dinge))+S.uniform(-.25, .25); q = r*S.uniform(.35, .68); ding(x+q*math.cos(w), y+q*math.sin(w), z+hh-.003, k)
TISCHE = [(.75, 1.75), (.70, -1.80), (2.75, 1.62), (2.95, -1.50), (4.85, 1.35)]      # gleiche Liste wie in spiel/flotte.blood
for i, (x, y) in enumerate(TISCHE):
    tisch(x, y, .72, .35, [[0, 1, 1, 3], [2, 2, 5, 3], [4, 0, 6], [1, 1, 3, 6], [4, 2, 0, 3]][i], .4+i)
    for a in (.6, 2.7, 4.7): sessel(x+.74*math.cos(a), y+.74*math.sin(a), a+pi, 'geflecht' if (i+int(a)) % 3 else 'geflecht_hell')
sessel(5.55, -.35, 2.4, 'geflecht_hell'); sessel(4.95, -2.15, 1.1, 'geflecht'); sessel(1.8, .15, -.5, 'geflecht')
for x, y, d in ((-1.15, 2.35, [4, 4, 3]), (4.85, -1.15, [1, 2]), (-4.7, 1.2, [0, 6])): tisch(x, y, 1.10, .35, d, x)
def hocker(x, y, a):      # Barhocker aus dunklem Rattan mit niedriger Lehne
    T = TR((x, y, ZD)) @ R_(a, 4, 'Z')
    for sx in (-1, 1):
        for sy in (-1, 1): N.rohr([(sx*.17, sy*.17, .74), (sx*.205, sy*.205, 0)], .015, 'rattan', n=8, T=T)
    for z in (.22,): N.rohr([(.198, -.198, z), (.198, .198, z), (-.198, .198, z), (-.198, -.198, z), (.198, -.198, z)], .010, 'stahl', n=8, T=T)
    weben(T, 'rattan', .40, .40, lambda u, v: (Vector((.20*v, .20*u, .755-.012*(1-u*u)*(1-v*v))), Vector((0, 0, 1)))); N.kiste((0, 0, .735), (.40, .40, .022), 'rattan', T, .006)
    weben(T, 'rattan', .40, .30, lambda u, v: (Vector((-.20-.02*(v+1), .20*u, .92+.15*v)), Vector((1, 0, 0)))); N.rohr([(-.20, -.205, .74), (-.245, -.205, 1.08), (-.245, .205, 1.08), (-.20, .205, .74)], .014, 'rattan', n=8, T=T)
for y, a in ((-1.5, .5), (.62, .1), (1.42, -.5)): hocker(front(y)+.52, y, pi+a)
# ---------- Badeleiter am +x-Ende, Haltebuegel, Reling mit Handtuechern
LYY = -2.15
for s in (-1, 1): N.rohr(bogen([(X1-.55, LYY+s*.23, ZD+.0), (X1-.50, LYY+s*.23, ZD+.72), (X1-.36, LYY+s*.23, ZD+.92), (X1-.12, LYY+s*.23, ZD+.90), (X1+.06, LYY+s*.23, ZD+.55), (X1+.30, LYY+s*.23, ZD-.10), (X1+.60, LYY+s*.23, ZD-.92), (X1+.86, LYY+s*.23, ZD-1.62)], 7), .0205, 'aluminium', n=14); N.dreh([(.022, .012), (.045, .010), (.048, 0)], 'aluminium', TR((X1-.55, LYY+s*.23, ZD)), n=16); N.dreh([(.001, 0), (.023, 0), (.023, .03)], 'kunststoff_schwarz', TR((X1+.86, LYY+s*.23, ZD-1.63)), n=12)
for i in range(6): z = ZD-.10-i*.27; x = X1+.30+(-.10-(z-ZD))*.366; N.kiste((x, LYY, z), (.075, .46, .022), 'aluminium', bev=.006); [N.kiste((x+dx, LYY, z+.012), (.004, .42, .004), 'aluminium', bev=.001) for dx in (-.026, -.013, 0, .013, .026)]
for y in (.45, 1.65): N.rohr(bogen([(X1-.12, y-.42, ZD), (X1-.12, y-.42, ZD+.55), (X1-.12, y-.30, ZD+.78), (X1-.12, y, ZD+.84), (X1-.12, y+.30, ZD+.78), (X1-.12, y+.42, ZD+.55), (X1-.12, y+.42, ZD)], 6), .019, 'aluminium', n=12); [N.dreh([(.02, .010), (.042, .008), (.045, 0)], 'aluminium', TR((X1-.12, y+q, ZD)), n=16) for q in (-.42, .42)]
for sd in (-1, 1):
    P = [(WX+2.25, sd*YW, ZD+1.0), (WX+4.35, sd*YW, ZD+1.0), (WX+4.45, sd*YW, ZD+.90), (WX+4.45, sd*YW, ZD)]; N.rohr(P[:1]+bogen(P[1:3], 3)+P[3:], .019, 'aluminium', n=12); N.rohr([(WX+3.35, sd*YW, ZD), (WX+3.35, sd*YW, ZD+1.0)], .017, 'aluminium', n=12); N.rohr([(WX+2.25, sd*YW, ZD+.52), (WX+4.45, sd*YW, ZD+.52)], .014, 'aluminium', n=10)
def handtuch(x, y, b, m, l1, l2, ph):
    R = []
    for i in range(25):
        w = i/24; q = []
        for j in range(17):
            u = j/16*b; s = w*(l1+l2+.07)-l1; f = .010*math.sin(u*17+ph)+.006*math.sin(u*41+ph*2)
            if s < 0: p = (x+u, y-.024-f*min(1, -s*6), ZD+1.0+s)
            elif s < .07: a = s/.07*pi; p = (x+u, y-.024*math.cos(a), ZD+1.0+.024*math.sin(a))
            else: p = (x+u, y+.024+f*min(1, (s-.07)*6), ZD+1.0-(s-.07))
            q.append(p)
        R.append(q)
    N.tuch(R, m)
handtuch(WX+2.45, -YW, .72, 'segel_beige', .62, .55, 0); handtuch(WX+3.45, -YW, .68, 'segel_hellblau', .50, .66, 2); handtuch(WX+2.6, YW, .75, 'segel_rot', .55, .60, 4)
# Fender, Rettungsring, Klampen, Festmacher, Flagge
for x, sd in ((-4.93, -1), (-1.86, -1), (4.12, -1), (6.32, 1), (3.30, 1), (-2.70, 1)):
    y = sd*(Y1+.175); N.dreh([(.001, -.02), (.03, .0), (.09, .04), (.115, .10), (.118, .18), (.118, .50), (.115, .58), (.09, .64), (.03, .68), (.022, .72), (.001, .73)], 'gummi_weiss', TR((x, y, .02)), n=26); N.rohr(bogen([(x, y, .74), (x, sd*(Y1+.07), .99), (x, sd*(Y1-.02), ZD+.02), (x+.02, sd*(Y1-.12), ZD+.035)], 5), .006, 'seil', n=7); N.kiste((x+.02, sd*(Y1-.15), ZD+.022), (.05, .05, .03), 'stahl', bev=.006); N.rohr([(x-.10, sd*(Y1-.15), ZD+.047), (x-.05, sd*(Y1-.15), ZD+.055), (x+.09, sd*(Y1-.15), ZD+.055), (x+.14, sd*(Y1-.15), ZD+.047)], .012, 'stahl', n=10)
T = TR((WX+.06, .72, ZD+.62)) @ R_(pi/2, 4, 'Y')
for k in range(8): N.rohr([(.29*math.cos(k*pi/4+j*pi/4/8), .29*math.sin(k*pi/4+j*pi/4/8), 0) for j in range(9)], .052, 'gummi_rot' if k % 2 else 'gummi_weiss', n=16, T=T, zu=False)
for x, y, dx, dy in ((X0+.2, -Y1+.2, -3.2, -2.2), (X0+.2, Y1-.2, -3.2, 2.2), (X1-.2, -Y1+.2, 3.2, -2.2), (X1-.2, Y1-.2, 3.2, 2.2)): N.rohr([(x+dx*t, y+dy*t, ZD+.03-2.3*t-.30*math.sin(pi*t)) for t in [i/12 for i in range(13)]], .008, 'rosttraeger', n=7); N.dreh([(.001, .10), (.045, .10), (.05, .09), (.035, .07), (.035, 0)], 'stahl', TR((x, y, ZD)), n=16)
FX, FY = WX, YW; N.rohr([(FX, FY, ZD+HG), (FX, FY, ZD+4.1)], [.022, .014], 'aluminium', n=12); N.dreh([(max(.001, .03*math.sin(i*pi/8)), -.03*math.cos(i*pi/8)) for i in range(9)], 'stahl', TR((FX, FY, ZD+4.12)), n=14)
for k, m in enumerate(('segel_gruen', 'segel_gelb', 'segel_rot')): N.tuch([[(FX-.02-1.35*u*(1-.06*u), FY+(.05+.10*u)*math.sin(u*8.5+.6*w), ZD+4.0-(k+w)*.28-.16*u*u-.02*math.sin(u*7)) for u in [i/30 for i in range(31)]] for w in [j/5 for j in range(6)]], m)
o = [N.fertig(), G.fertig()]; bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in o]
bpy.ops.export_scene.gltf(filepath=ZIEL, export_format='GLB', use_selection=True, export_animations=False, export_apply=True, export_texcoords=False)
