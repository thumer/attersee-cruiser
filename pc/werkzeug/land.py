"""Gelaendedaten fuer die PC-Fassung: Boden ohne Bewuchs, Kronenhoehen mit Baumart (nur was man vom See aus sieht), Detailtexturen.
Quellen: BEV (Hoehenmodelle), basemap.at (Orthofoto), Poly Haven (CC0). Aufruf im Ordner pc: python werkzeug/land.py <geo/raw> <ph_tex>"""
import sys, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
RAW, TEX = sys.argv[1], sys.argv[2]; A = 'app/data/'; Z = 'daten/'; EB = 468.96; H, B = 2800, 2600
def land():
    dsm, dtm = np.load(RAW+'/dsm10.npy'), np.load(RAW+'/dtm10.npy'); alt = np.array(Image.open(A+'height10.png').convert('RGB')).astype('i4'); alt = (alt[..., 0]*256+alt[..., 1])*.05-200
    see = (alt < -.3) & (np.abs(dtm-EB) < 3); bo = np.where(see, alt, np.maximum(dtm-EB, -200)); k = np.clip(dsm-dtm, 0, 50); k[see] = 0
    u = np.clip(np.round((bo+200)/.05), 0, 65535).astype('u2'); Image.fromarray(np.stack([u >> 8, u & 255, u*0], -1).astype('u1')).save(Z+'boden.png', optimize=True)
    # Sicht vom See: strahlenweise den hoechsten Winkel mitfuehren
    ob = np.where(see, 0, bo+k); da = np.zeros((H, B), bool); ys, xs = np.nonzero(see); r = np.random.default_rng(3); P = r.permutation(len(ys))[:4000]; pk = []
    for i in P:      # gleichmaessig verteilte Standpunkte
        q = np.array([xs[i], ys[i]]);
        if all(np.hypot(*(q-p)) > 105 for p in pk): pk.append(q)
    w = np.linspace(0, 2*np.pi, 5200, endpoint=False)[:, None]; d = np.arange(2, 1500)[None, :]*1.0
    for x, y in pk:
        X = np.round(x+np.cos(w)*d).astype('i4'); Y = np.round(y+np.sin(w)*d).astype('i4'); ok = (X >= 0) & (X < B) & (Y >= 0) & (Y < H); X, Y = np.where(ok, X, 0), np.where(ok, Y, 0); e = (np.where(ok, ob[Y, X], -500)-4)/(d*10); m = np.maximum.accumulate(e, 1); v = np.zeros_like(ok); v[:, 1:] = e[:, 1:] >= m[:, :-1]-14/(d[:, 1:]*10); v &= ok; da[Y[v], X[v]] = True
    print('Standpunkte', len(pk), 'sichtbar', da.mean().round(3))
    for _ in range(2): q = da.copy(); q[1:] |= da[:-1]; q[:-1] |= da[1:]; q[:, 1:] |= da[:, :-1]; q[:, :-1] |= da[:, 1:]; da = q
    # Baumart aus Farbe und Hoehe; wo die Uferliste Baeume hat, keine zweiten setzen
    o = np.array(Image.open(A+'ortho_8k.jpg').resize((B, H), Image.BOX)).astype('f4')/255; hell = o.mean(-1); gr = (o[..., 1]-o[..., 2])*3+hell; nadel = 1/(1+np.exp((gr-np.median(gr[k > 8]))*22-(bo-250)/420)); z = r.random((H, B)); art = np.full((H, B), 1, 'u1'); q = r.random((H, B)); art[q < .30] = 2; art[q < .12] = 0; art[q < .03] = 4; art[(q < .75) & (k < 9)] = 15
    n = z < nadel; art[n] = 7; art[n & (q < .45)] = 8; art[n & (q > .82)] = 9; T = np.fromfile(A+'trees.bin', '<f4').reshape(-1, 4); f = np.zeros((H, B), bool); f[np.clip(((-T[:, 1]+14000)/10).astype(int), 0, H-1), np.clip(((T[:, 0]+13000)/10).astype(int), 0, B-1)] = True
    q = f.copy(); q[1:] |= f[:-1]; q[:-1] |= f[1:]; q[:, 1:] |= f[:, :-1]; q[:, :-1] |= f[:, 1:]; hs = np.where(da & ~q & (k > 4), k, 0); print('ferne Baeume', (hs > 0).sum())
    Image.fromarray(np.stack([np.round(hs*5), art, (k > 4)*255], -1).clip(0, 255).astype('u1')).save(Z+'krone.png', optimize=True)
LAGEN = ['leafy_grass', 'white_rough_plaster', 'sparse_grass', 'clay_roof_tiles_02', 'painted_plaster_wall', 'gravel_floor', 'rustic_stone_wall', 'rock_face_03', 'forrest_ground_01', 'cliff_side', 'grey_roof_tiles', 'weathered_brown_planks', 'wood_planks_grey', 'wood_floor_deck', 'asphalt_02', 'forest_leaves_03']
def detail():      # je Kanal auf Mittel .4 (linear) gebracht: Farbe kommt aus dem Material
    from concurrent.futures import ThreadPoolExecutor
    def eine(a):
        i, n = a; c = np.array(Image.open(f'{TEX}/{n}_Diff.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS)).astype('f4')/255; c = np.where(c < .04045, c/12.92, ((c+.055)/1.055)**2.4); m = c.reshape(-1, 3).mean(0); c = np.clip(c/m*.4, 0, 1); c = np.where(c < .0031308, c*12.92, 1.055*c**(1/2.4)-.055); d = np.array(Image.open(f'{TEX}/{n}_Disp.jpg').convert('L').resize((1024, 1024), Image.LANCZOS)).astype('f4'); lo, hi = np.percentile(d, [.5, 99.5]); d = np.clip((d-lo)/(hi-lo+1e-3), 0, 1)
        Image.fromarray(np.dstack([c, d*.0+1])[..., :3].__mul__(255).round().astype('u1')).save(f'{Z}detail_{i:02d}.webp', quality=88); Image.fromarray((d*255).round().astype('u1')).save(f'{Z}detail_{i:02d}h.webp', quality=90); return n, m.round(3)
    for x in ThreadPoolExecutor(6).map(eine, enumerate(LAGEN)): print(*x)
if len(sys.argv) < 4 or sys.argv[3] == 'land': land()
if len(sys.argv) < 4 or sys.argv[3] == 'detail': detail()
