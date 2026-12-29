"""Hemdkragen im Nacken fuer die stehende Figur: Steg und Umschlag, laeuft vorne unter die Kragenspitzen aus. Im Sitzen traegt sie ein T-Shirt ohne Kragen,
darum steht er in kleid.bin ganz hinten beim Bruststueck, das auch nur im Stehen gezeichnet wird. Ersetzt einen frueher gebauten Kragen (erkennbar an uv.x >= 5000).
python pc/werkzeug/kragen.py pc/daten/kleid.bin"""
import sys, struct
import numpy as np
f = sys.argv[1]; d = open(f, 'rb').read(); n, m, mh, br = struct.unpack('<4I', d[:16]); T = np.dtype([('p', '<f4', 3), ('n', '<i2', 3), ('m', '<u2'), ('g', 'u1', 4), ('w', 'u1', 4), ('u', '<f4', 2), ('c', '<u4')])
v = np.frombuffer(d, T, n, 16).copy(); ix = np.frombuffer(d, '<u4', m, 16+n*40).copy()
alt = (v['m'] == 1) & (v['u'][:, 0] >= 5000)
if alt.any(): t = ix.reshape(-1, 3); g = ~alt[t[:, 0]]; br -= int((~g).sum()*3); ix = t[g].ravel(); n = int(np.where(~alt)[0].max()+1); v = v[:n]      # Kragen steht immer am Ende
H = np.unique(ix[:mh]); H = H[v['m'][H] == 1]; H = H[(v['p'][H, 1] > 1.34) & (np.abs(v['p'][H, 0]) < .2)]; P = v['p'][H].astype(float); NO = v['n'][H]/32767.; Z0 = .004; aw = np.arctan2(P[:, 0], P[:, 2]-Z0); ra = np.hypot(P[:, 0], P[:, 2]-Z0)
def hoch(x, z, r=.007):      # Hemdoberflaeche als Hoehenfeld
    e = np.hypot(P[:, 0]-x, P[:, 2]-z); i = e < r; return P[i, 1].max() if i.any() else P[np.argmin(e), 1]
K = 121; A0 = np.radians(52); A = np.linspace(-np.pi+A0-np.pi*0, np.pi-A0, K); A = np.linspace(A0, 2*np.pi-A0, K); R, Y, I = [], [], []
for a in A:
    w = np.abs((aw-a+np.pi) % (2*np.pi)-np.pi) < .07; j = np.where(w)[0]; o = P[j, 1].max(); j = j[P[j, 1] > o-.010]; k = j[ra[j].argmin()]; R.append(ra[k]); Y.append(o); I.append(k)
gl = lambda x, q: np.convolve(np.pad(x, q, mode='edge'), np.hanning(2*q+3)[1:-1]/np.hanning(2*q+3)[1:-1].sum(), 'valid'); R, Y = gl(np.array(R), 9), gl(np.array(Y), 9); print('Oeffnung', R.min().round(3), R.max().round(3), 'Hoehe', Y.min().round(3), Y.max().round(3))
t = np.abs(np.linspace(-1, 1, K)); spitze = 0*t; ende = np.clip((t-.62)/.38, 0, 1)**1.5; steg = .025*(1-.75*ende); breit = .070-.036*ende; Y = Y-.010*ende; ks = np.linspace(0, 1, 13); V = np.zeros((K, 0, 3)); aus = np.stack([np.sin(A), 0*A, np.cos(A)], 1); mitte = np.array([0, 0, Z0]); vor = np.sign(np.pi-A)[:, None]*np.stack([np.cos(A), 0*A, -np.sin(A)], 1)*-1      # Richtung zur Vorderkante
S = []
for q in np.linspace(0, 1, 5): S.append(mitte+aus*(R+.0005-.0035*q)[:, None]+np.array([0, 1, 0])*(Y-.012+(steg+.012)*q)[:, None])      # Steg
kopf = S[-1]
for w in np.linspace(0, np.pi, 6)[1:]: S.append(kopf+aus*(.0032*(1-np.cos(w)))+np.array([0, 1, 0])*.0032*np.sin(w))      # Falz
rand = S[-1]; F = [rand]
for i, q in enumerate(ks[1:]):      # Umschlag faellt aussen herab und liegt auf dem Hemd auf
    p = F[-1].copy(); ds = breit/12
    for j in range(K):
        r_ = aus[j]*(.52-.10*spitze[j])-vor[j]*(.22*spitze[j]); x = p[j]+r_*ds[j]; fall = p[j, 1]-ds[j]*1.05; p[j] = [x[0], max(fall, hoch(x[0], x[2])+.0042), x[2]]
    p[:, 1] = np.maximum(gl(p[:, 1], 4), p[:, 1]-.002); F.append(p)
aussen = np.array(F[1:]); dick = .0016
def nm(X): a = np.gradient(X, axis=0); b = np.gradient(X, axis=1); c = np.cross(a, b); return c/np.linalg.norm(c, axis=2)[..., None]
X = np.array(S+F[1:]); X[-1] -= [0, .0012, 0]; NX = nm(X); s = np.sign((NX[-6]*[0, 1, 0]).sum()+(NX[-6]*aus).sum()); NX *= s; innen = X-NX*dick; r = len(X)
alle = np.concatenate([X, innen]); N = np.concatenate([NX, -NX]); G = []
for l, um in ((0, False), (r, True)):
    for i in range(r-1):
        for j in range(K-1): a, b, c, e = (l+i)*K+j, (l+i)*K+j+1, (l+i+1)*K+j+1, (l+i+1)*K+j; G += [[a, b, c], [a, c, e]] if (s > 0) != um else [[a, c, b], [a, e, c]]
for i in range(r-1):      # Vorderkanten schliessen
    for j in (0, K-1): a, b, c, e = i*K+j, (i+1)*K+j, (r+i+1)*K+j, (r+i)*K+j; G += [[a, b, c], [a, c, e]]
for j in range(K-1): a, b, c, e = (r-1)*K+j, (r-1)*K+j+1, (2*r-1)*K+j+1, (2*r-1)*K+j; G += [[a, b, c], [a, c, e]]
q = np.zeros(len(alle)*K, T); q['p'] = alle.reshape(-1, 3); q['n'] = (N.reshape(-1, 3)*32767).astype(np.int16); q['m'] = 1; W = np.zeros((K, 256))
for j in range(K):
    e = np.argsort(np.linalg.norm(P-(mitte+aus[j]*R[j]+[0, Y[j]-.01, 0]), axis=1))[:24]
    for i in H[e]: np.add.at(W[j], v['g'][i], v['w'][i].astype(float))
W = np.stack([gl(W[:, i], 6) if W[:, i].any() else W[:, i] for i in range(256)], 1); g4 = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, g4, 1); w4 = np.round(w4/w4.sum(1)[:, None]*255).astype(int); w4[:, 0] += 255-w4.sum(1); q['g'] = np.tile(g4, (len(alle), 1)); q['w'] = np.tile(w4, (len(alle), 1)); L = np.cumsum(np.r_[0, np.linalg.norm(np.diff(X[r//2], axis=0), axis=1)]); q['u'][:, 0] = np.tile(5000+L, len(alle)); q['u'][:, 1] = np.repeat(np.r_[np.arange(r), np.arange(r)]*.004, K); q['c'] = np.bincount(v['c'][H].astype(np.int64) & 0xff).argmax()*0+v['c'][H[len(H)//2]]
G = np.array(G, np.uint32)+n; ix = np.concatenate([ix, G.ravel()]).astype('<u4'); v = np.concatenate([v, q]); open(f, 'wb').write(struct.pack('<4I', len(v), len(ix), mh, br+G.size)+v.tobytes()+ix.tobytes()); print('Kragen', len(q), 'Ecken', len(G), 'Dreiecke', X.min((0, 1)).round(3), X.max((0, 1)).round(3))
