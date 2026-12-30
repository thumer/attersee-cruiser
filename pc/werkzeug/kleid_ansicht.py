"""Schnelle Ansicht von kleid.bin in der Fahrpose: python kleid_ansicht.py <ordner> <figur.glb> <bild.png>"""
import sys, json, struct, numpy as np
from PIL import Image
O, GLB, Z = sys.argv[1:4]; d = open(O+'/kleid.bin', 'rb').read(); n, m, mh, _ = struct.unpack('<4I', d[:16]); v = np.frombuffer(d, np.dtype([('p', '<f4', 3), ('n', '<i2', 3), ('m', '<u2'), ('g', 'u1', 4), ('w', 'u1', 4), ('u', '<f4', 2), ('c', '<u4')]), n, 16); T = np.frombuffer(d, '<u4', m, 16+n*40).reshape(-1, 3)
K = np.fromfile(O+'/knochen.bin', np.float32).reshape(60, 3, 4); h = np.concatenate([v['p'], np.ones((n, 1))], 1); w = v['w']/255.; P = np.einsum('vk,vkij,vj->vi', w, K[v['g']], h); R = np.concatenate([v['p'].astype(float)], 1)
f = K[0][:, :3]@np.array([0, 0, 1.]); f[1] = 0; f /= np.linalg.norm(f); s = np.array([f[2], 0, -f[0]]); c = P.mean(0); B = []
def bild(Q, r, u, b, g=520, k=620):
    q = Q-Q.mean(0); X = np.stack([q@r, q@u, q@b], 1); t = X[T]; nn = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]+1e-12; li = np.abs(nn@np.array([.4, .6, .69]))
    im = np.zeros((g, g, 3), np.uint8)+40; zb = np.full((g, g), -9.); ba = np.random.default_rng(1).dirichlet((1, 1, 1), 14)
    for a in ba:
        p = (t*a[None, :, None]).sum(1); i = (g/2+p[:, 0]*k).astype(int); j = (g/2-p[:, 1]*k).astype(int); ok = (i >= 0) & (i < g) & (j >= 0) & (j < g); o = np.argsort(p[:, 2]); o = o[ok[o]]; vor = zb[j[o], i[o]] < p[o, 2]; o = o[vor]; far = np.where((np.arange(len(T)) < mh//3)[:, None], [225, 228, 235], [215, 150, 115]); zb[j[o], i[o]] = p[o, 2]; im[j[o], i[o]] = (far[o]*(.25+.75*li[o])[:, None]).astype(np.uint8)
    return im
y = np.array([0, 1., 0]); x = np.array([1., 0, 0]); z = np.array([0, 0, 1.]); Image.fromarray(np.concatenate([bild(P, s, y, f), bild(P, -f, y, s), bild(P, -s, y, -f), bild(R, x, y, z, k=300)], 1)).save(Z)
