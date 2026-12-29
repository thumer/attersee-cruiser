"""Landesstrassen um den Attersee aus einem OpenStreetMap-Auszug (ODbL) fuer die PC-Fassung.
Aufruf: python tools/strassen.py osm.json pc/daten/strassen.bin
Format: int32 Anzahl; je Zug int32 Punkte, float32 Breite, float32 Klasse (0 Haupt, 1 Neben, 2 Orts), float32 freies Land; dann x, z (float32)."""
import json, sys, math, struct, collections
import numpy as np
from pyproj import Transformer
T = Transformer.from_crs(4326, 32633, always_xy=True)
B = 13000, 14000
wege = []
for w in json.load(open(sys.argv[1], encoding='utf-8'))['elements']:
    t = w.get('tags', {}); h = t.get('highway', '')
    if w['type'] != 'way' or h.split('_')[0] not in ('primary', 'secondary', 'tertiary') or t.get('tunnel') == 'yes' or 'geometry' not in w: continue
    k = {'primary': 0, 'secondary': 1, 'tertiary': 2}[h.split('_')[0]]
    try: l = float(t.get('lanes', 2))
    except ValueError: l = 2
    b = float(str(t['width']).split()[0].replace(',', '.')) if str(t.get('width', '')).replace('.', '').isdigit() else (l * 3.15 + .7 if k == 0 else l * 2.95 + .5 if k == 1 else min(l, 2) * 2.65 + .3)
    if h.endswith('_link') or t.get('oneway') == 'yes' and l == 1: b = 4.6
    v = t.get('maxspeed', '100' if k == 0 else '80'); v = float(v) if v.isdigit() else 50
    x, y = T.transform([p['lon'] for p in w['geometry']], [p['lat'] for p in w['geometry']])
    wege.append(dict(n=list(w.get('nodes', range(-1, -1 - len(x), -1))), p=[(a - 395000, -(c - 5305000)) for a, c in zip(x, y)], b=b, k=k, v=1 if v > 60 else 0))
# Wege gleicher Art an gemeinsamen Endpunkten zusammenhaengen
grad = collections.Counter(n for w in wege for n in w['n'])
def art(w): return round(w['b'], 1), w['k'], w['v']
aend = True
while aend:
    aend = False; an = collections.defaultdict(list)
    for i, w in enumerate(wege): an[w['n'][0]].append(i); an[w['n'][-1]].append(i)
    weg = set()
    for n, l in an.items():
        if len(l) != 2 or l[0] == l[1] or grad[n] != 2 or weg & set(l) or art(wege[l[0]]) != art(wege[l[1]]): continue
        a, c = wege[l[0]], wege[l[1]]
        if a['n'][-1] != n: a['n'].reverse(); a['p'].reverse()
        if c['n'][0] != n: c['n'].reverse(); c['p'].reverse()
        a['n'] += c['n'][1:]; a['p'] += c['p'][1:]; weg |= set(l); c['tot'] = 1; aend = True
    wege = [w for w in wege if 'tot' not in w]
def glatt(p):
    """Catmull-Rom durch die Stuetzpunkte, etwa alle 4 m ein Punkt"""
    p = np.array(p); q = [p[0]]
    p = np.array([p[0]] + [b for a, b in zip(p, p[1:]) if np.hypot(*(b - a)) > .4])
    if len(p) < 2: return None
    e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for a, b, c, d in zip(e, e[1:], e[2:], e[3:]):
        L = np.hypot(*(c - b)); n = max(1, int(round(L / 4))); ta, tb, tc = [max(np.hypot(*v), 1e-3) ** .5 for v in (b - a, c - b, d - c)]
        m1 = ((b - a) / ta - (c - a) / (ta + tb) + (c - b) / tb) * tb; m2 = ((c - b) / tb - (d - b) / (tb + tc) + (d - c) / tc) * tb
        for i in range(n): t = i / n; o.append((2*t**3 - 3*t*t + 1) * b + (t**3 - 2*t*t + t) * m1 + (-2*t**3 + 3*t*t) * c + (t**3 - t*t) * m2)
    return np.array(o + [p[-1]])
aus = []; L = 0
for w in wege:
    p = glatt(w['p'])
    if p is None: continue
    inn = (abs(p[:, 0]) < B[0] - 60) & (abs(p[:, 1]) < B[1] - 60); g = np.split(np.arange(len(p)), np.where(np.diff(inn.astype(int)))[0] + 1)
    for s in g:
        if inn[s[0]] and len(s) > 1: aus.append((w['b'], w['k'], w['v'], p[s])); L += np.hypot(*np.diff(p[s], axis=0).T).sum()
with open(sys.argv[2], 'wb') as f:
    f.write(struct.pack('<i', len(aus)))
    for b, k, v, p in aus: f.write(struct.pack('<ifff', len(p), b, k, v)); f.write(p.astype('<f4').tobytes())
print(len(aus), 'Zuege,', round(L / 1000, 1), 'km,', sum(len(a[3]) for a in aus), 'Punkte'); print(collections.Counter((a[1], round(a[0], 1), a[2]) for a in aus).most_common(12))
