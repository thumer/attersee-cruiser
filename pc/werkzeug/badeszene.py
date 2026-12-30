# Wer am Badeplatz was tut, und was herumsteht. Wird von badegaeste.py ausgefuehrt. Orte: Welt x (Osten), y (Hoehe ueber dem See), z (Sueden)
LN, LS = v3(.9068, 0, .4216), v3(-.4216, 0, .9068); SEE = -LN; HOCH = v3(0, 1, 0)      # landeinwaerts, am Ufer entlang (nach rechts vom See aus gesehen: +LS)
gier = lambda f: math.atan2(f[0], f[2]); S2 = lambda t, T, n=1, p=0.: math.sin(2*math.pi*n*t/T+p)
def bogen(a, m_, b, u): return (1-u)**2*np.asarray(a, float)+2*u*(1-u)*np.asarray(m_, float)+u*u*np.asarray(b, float)
def trinke(k, gr, sd, t_fl, c0, u, kipp, lang=.174, a0=(0, 0, 1), f0=None):      # Flasche oder Glas vom Tisch zum Mund: u = Weg 0..1, kipp = 0..1
    s_ = 1 if sd == 'L' else -1; a1 = ein(v3(-.10*s_, .95, .30-.55*kipp)); a = lambda s: bogen(a0, (-.15*s_, .75, .85), a1, u); f0 = f0 or (-.55*s_, -.85, .1); M_ = mund(k, v3(0, -.004, -.002))
    return dict(c=lambda s: bogen(c0, mix(c0, M_(s)-a1*lang/gr, .5)+v3(.03*s_, -.05, .04), M_(s)-a1*lang/gr, u), auf=a, finger=mix(f0, (-.80*s_, -.15, .55), u))
def sitzbeine(zf, l=(.13, -.42), r=(.15, -.38), hl=.085, hr=.085): return bein('L', (l[0], l[1], zf+hl), (.12, -1, .5), (.14, -1, -.42)) | bein('R', (-r[0], r[1], zf+hr), (-.12, -1, .5), (-.16, -1, -.42))
def lachen(t, T, a, b, hz=4.): n = round(hz*T); return an(t, T, a, b, .4)*S2(t, T, n)
def bad(unten=.60, seed=3, oben=.03, eng=1.): return lambda k: [shorts(k, 'hemd', unten, seed, oben, eng)]
def streif(c1, c2, wo=.105, br=.012): return lambda t: np.where((np.abs(np.abs(t.V[:, 0])-wo-.05) < br)[:, None], np.array(c2, float), np.array(c1, float))      # Seitenstreifen
# ---------- Oben: dunkler Tisch (Platte 3,755 m), roter Tisch (3,64 m), Griller
dt, ot = v3(-2805.22, 2.985, 3371.1), v3(-2808.75, 2.88, 3376.15)
m1 = mensch('male', 21, .35, .5)
def p_tisch1(t, zf, k=m1, gr=1.07, T=16.):
    tp = zf+.772/gr; u = an(t, T, 1.6, 4.4, 1.15); ki = an(t, T, 2.6, 4.1, .5); g = an(t, T, 8., 12.4, .8); la = lachen(t, T, 13.2, 15); w1, w2 = wack(t, T, 5), wack(t, T, 6)
    v = rumpf(.13-.10*u+.012*la+.015*w1, .12, (.10*w2+.12*g, .02-.22*u*ki-.05*la+.04*wack(t, T, 7, 6, 3)*g, .05*w1), .015*w2, .05*w1) | sitzbeine(zf) | schulter(.03*g, .06*u)
    v |= halte(k, 'R', **trinke(k, gr, 'R', 0, (-.17, -.41, tp+.078/gr), u, ki), ell=(-.8, .25, -.75), w=.62)
    v |= hand(k, 'L', mix((.17, -.36, tp+.036), (.27+.03*S2(t, T, 9), -.40, tp+.17+.045*S2(t, T, 12)), g), (.9, .4, -.7), mix((-.85, -.55, .0), (-.35, -.85, .30+.15*S2(t, T, 12, 1)), g), mix((0, .1, -1), (-.9, .1, .35), g), .28+.1*g)
    return v, (0, 0, 0)
gast('tisch1', m1, 1.07, (.47, .262, .170), 'braun', bad(.62, 3), 'kurz', 0, True, 16., p_tisch1, dt-LS*.83+LN*.10, gier(LS), .458, inhand('R', FLA), streif((.012, .035, .11), (.62, .62, .60)), .6, mann=1)
f2 = mensch('female', 31)
def p_tisch2(t, zf, k=f2, gr=1.03, T=14.):
    tp = zf+.772/gr; g = an(t, T, 2.6, 7.2, .8); la = lachen(t, T, 9.2, 11.2, 4.4); w1, w2 = wack(t, T, 15), wack(t, T, 16)
    v = rumpf(.20-.08*g+.012*la+.012*w1, .14, (.10*w2, -.02+.05*wack(t, T, 17, 5, 4)-.06*la, -.06+.05*w1), .015*w2, .05*w1) | sitzbeine(zf, (.05, -.40), (.02, -.47)) | schulter(0, .05*g)
    v |= hand(k, 'L', (.08, -.36, tp+.036), (.9, .2, -.7), (-1, -.30, .0), (0, .1, -1), .25)
    v |= hand(k, 'R', mix((-.11, -.34, tp+.034), (-.24+.05*S2(t, T, 7), -.38+.02*S2(t, T, 7, 1.6), tp+.21+.04*S2(t, T, 7, .8)), g), (-.9, .3, -.7), mix((1, -.35, .02), (.35, -.80, .50), g), mix((0, .1, -1), (.85, .2, .45+.3*S2(t, T, 7)), g), .22+.1*g)
    return v, (0, 0, 0)
gast('tisch2', f2, 1.03, (.52, .305, .210), 'blond', bikini, 'zopf', 2, False, 14., p_tisch2, dt+LS*.90-LN*.05, gier(-LS), .458, (), (.42, .012, .030), .6)
f3 = mensch('female', 41, 0, .4)
GAB = Netz(); stange(GAB, [(0, 0, z) for z in (-.055, 0, .06)], .0032, 'metall', (.62, .62, .63), 8); [stange(GAB, [(x*.4, 0, .06), (x, .001, .075), (x, .004, .118)], .0013, 'metall', (.62, .62, .63), 6) for x in (-.0085, -.003, .003, .0085)]; klumpen(GAB, (0, 0, .112), (.012, .009, .011), 'essen', (.42, .13, .045), 3)
def p_rot1(t, zf, k=f3, gr=1.045, T=13.):
    tp = zf+.765/gr; u = an(t, T, 2.2, 3.4, .9)+an(t, T, 8.2, 9.4, .9); g = an(t, T, 4.9, 6.4, .5); w1, w2 = wack(t, T, 25), wack(t, T, 26); M_ = mund(k, v3(0, -.006, .001)); a1 = ein(v3(.30, .90, .22)); a = bogen((.10, -.72, -.66), (1.1, -.1, .5), a1, u); te = v3(.0+.02*S2(t, T, 6)*(1-u), -.45, tp+.035)
    v = rumpf(.16+.05*u+.01*w1, .13, (.08*w2-.25*an(t, T, 10.6, 12, .6), .10-.05*u+.03*wack(t, T, 27, 4, 5)*(1-u), .04*w1), .01*w2, .04*w1) | sitzbeine(zf, (.06, -.36), (.03, -.44)) | schulter(0, .04*u)
    v |= halte(k, 'R', lambda s: bogen(te-ein(a)*.12/gr, mix(te, M_(s), .5)+v3(-.10, -.05, .02), M_(s)-a1*.118/gr, u), a, mix((.75, -.55, .15), (.65, -.05, .75), u), (-.9, .3, -.7), .75, .25)
    v |= hand(k, 'L', (.16+.02*w1, -.37, tp+.036), (.9, .3, -.7), (-.9, -.45, .0), (0, .1, -1), .30)
    return v, (0, 0, 0)
gast('rot1', f3, 1.045, (.455, .250, .160), 'dunkel', bikini, 'offen', 1, False, 13., p_rot1, ot-LS*.80+LN*.05, gier(LS), .458, inhand('R', GAB), (.020, .16, .19), .5)
m4 = mensch('male', 52, .15, .2)
def p_rot2(t, zf, k=m4, gr=1.06, T=15.):
    tp = zf+.765/gr; g = an(t, T, 3.0, 8.2, .9); gross = .21+.10*an(t, T, 5.0, 8.2, .7)+.012*S2(t, T, 30)*g; la = lachen(t, T, 9.6, 12.2, 4.); w1, w2 = wack(t, T, 35), wack(t, T, 36)
    v = rumpf(-.10+.16*g+.014*la+.01*w1, .12, (.12*w2, -.02+.05*S2(t, T, 21)*g-.06*la, .05*w1), .012*w2, .04*w1) | sitzbeine(zf, (.20, -.43), (.22, -.36)) | schulter(.05*g, .05*g)
    for sd, x in (('L', 1), ('R', -1)): v |= hand(k, sd, mix((x*.19, -.30, zf+.458/gr+.165) if sd == 'L' else (-.20, -.38, tp+.036), (x*gross, -.40, tp+.19), g), (x*.9, .4, -.7), mix((x*-.15, -1, -.2) if sd == 'L' else (.55, -.85, 0), (x*.05, -.95, .35), g), mix((.1, 0, -1), (-x, 0, -.05), g), .3-.12*g)
    return v, (0, 0, 0)
gast('rot2', m4, 1.06, (.42, .222, .135), 'schwarz', bad(.60, 5), 'kurz', 0, True, 15., p_rot2, ot+LS*.80-LN*.05, gier(-LS), .458, (), streif((.035, .20, .19), (.62, .55, .36)), .5, mann=1)
# Griller: steht landeinwaerts vom Grill und schaut zum See
GRO = v3(-2804.15, 2.845, 3366.98); m5 = mensch('male', 63, 1.0, 1.0)
ZAN = Netz()
for x in (-1, 1): stange(ZAN, [(x*(.004+.012*q), 0, -.085+.405*p) for p, q in ((0, 0), (.12, .7), (.35, 1.0), (.65, 1.05), (.92, .8), (1, .45))], .0034, 'metall', (.60, .61, .62), 7); klumpen(ZAN, (x*.009, 0, .322), (.0035, .010, .013), 'metall', (.6, .6, .61), 1, 0)
klumpen(ZAN, (0, 0, .322), (.0065, .009, .012), 'essen', (.24, .075, .028), 2, .1)
def p_grill(t, zf, k=m5, gr=1.085, T=16.):
    zg = (GRO[1]+.835-2.965)/gr; ga = -.63/gr; ts = [0., 2.2, 4.4, 6.6]; xs = [(-.10, .05), (-.02, -.04), (.08, .03), (.13, -.06)]; kf = []
    for i, (x, y) in enumerate(xs): p = v3(x, ga+y, zg+.028); kf += [(ts[i], p+v3(0, .01, .09)), (ts[i]+.55, p), (ts[i]+1.35, p+v3(.0, .0, .006)), (ts[i]+1.75, p+v3(.02, .0, .10))]
    ruhe = v3(-.06, ga+.12, zg+.17); kf += [(9.2, ruhe), (14.6, ruhe)]; te = folge(t, *kf, T); w1, w2 = wack(t, T, 45), wack(t, T, 46, 2); wd = sum(an(t, T, q+.6, q+1.15, .35) for q in ts); u = an(t, T, 10.4, 12.6, 1.1); ki = an(t, T, 11.3, 12.4, .45); bl = an(t, T, 9., 13.8, .7)
    a = ein(v3(.16, -.70, -.62)+v3(.10*wd, 0, .10*wd)); v = rumpf(.13-.12*bl+.01*w1, .10, (.75*bl*(1-u)+.06*w2, .42-.40*bl-.20*u*ki, .04*w1), .025*w2, .04*w1+.12*bl) | schulter(.05*u, 0)
    v |= bein('L', (.15, .03, .087), (.10, -1, 0), (.30, -1, -.50)) | bein('R', (-.17, -.05, .087), (-.12, -1, 0), (-.32, -1, -.50))
    v |= halte(k, 'R', te-a*.318/gr, a, (.80-.5*wd, -.45, .45+.35*wd), (-.75, .55, -.8), .72, .25)
    v |= halte(k, 'L', **trinke(k, gr, 'L', 0, (.25+.012*w1, -.27, .905+.19), u, ki, f0=(-.65, -.75, .05)), ell=(.75, .45, -.8), w=.62)
    return v, (.022*w2, -.004, -.018-.006*abs(w2))
gast('griller', m5, 1.085, (.50, .262, .172), 'grau', bad(.58, 7, .02, 1.1), 'kurz', 1, True, 16., p_grill, v3(-2803.57, 2.965, 3367.25), gier(SEE), None, inhand('R', ZAN)+inhand('L', FLA), streif((.42, .030, .018), (.66, .62, .52)), .35, mann=1)
# ---------- Unten: Liege links, Campingsessel, Liege rechts
LI1 = v3(-2805.24, .455, 3353.23)-LS*.17; LI2 = v3(-2812.12, .80, 3367.78)+LN*.17; SES = v3(-2806.98, .465, 3356.62); SITZ = .385
f6 = mensch('female', 74); W1, W2 = math.radians(46), math.radians(20)
BUCH = Netz()
for x, q in ((.105, 1), (-.028, -1)):      # zwei Seitenbloecke, leicht gewoelbt; Seiten schauen zur Handflaeche (-y)
    u = np.linspace(-1, 1, 9); P = np.array([[(x+.066*a, -.020-.010*math.cos(a*q*.8+.8)-.002, z) for z in (-.095, .095)] for a in u]); BUCH.dazu(P.reshape(-1, 3), gitterF(9, 2), 'papier', (.74, .71, .62)); kasten(BUCH, (x, -.014, 0), (.068, 0, 0), (0, .005, 0), (0, 0, .098), 'papier', (.05, .16, .30), .002)
def p_liege1(t, zf, k=f6, gr=1.04, T=20.):
    sh = zf+SITZ/gr; w1, w2 = wack(t, T, 55), wack(t, T, 56, 2); bl = an(t, T, 9.0, 10.3, .8); r_ = -(math.pi/2-W1); weg = an(t, T, 15., 17.6, .8)
    v = ruecken((r_-.10, r_-.04, r_+.03, r_+.20, r_+.42), (.06*w2+.55*weg, .10+.02*w1-.18*weg, .03*w1), 0, 0)
    v |= bein('R', (-.10, -.80, sh+.075), (-.15, -.2, 1), (-.10-.10*S2(t, T, 14)*an(t, T, 2, 8, 1.), -.35, .9)) | bein('L', (.09, -.42, sh+.085), (.05+.06*w2, -.3, 1), (.05, -1, -.12))
    o = v3(0, -.045, sh+.545); v |= halte(k, 'L', o+v3(.115, 0, 0), (0, -.55, .78), (-1, .0, .0), (.9, .35, -.8), .32, .15)
    v |= halte(k, 'R', bogen(o+v3(-.118, 0, 0), o+v3(-.05, .10, .06), o+v3(.06, .035, .02), bl), (0, -.55, .78), bogen((1, .0, .0), (.9, .3, .4), (.9, -.1, .4), bl), (-.9, .35, -.8), .32, .15)
    return v, (0, 0, 0)
gast('liege1', f6, 1.04, (.50, .285, .190), 'braun', bikini, 'zopf', 2, False, 20., p_liege1, LI1, gier(LS), SITZ, inhand('L', BUCH), (.60, .60, .57), .8)
m7 = mensch('male', 85, .6, .6)
def p_camping(t, zf, k=m7, gr=1.06, T=15.):
    lh = zf+.655/gr; u = an(t, T, 3.4, 6.2, 1.15); ki = an(t, T, 4.5, 5.9, .5); w1, w2 = wack(t, T, 65), wack(t, T, 66, 2); wp = max(0, S2(t, T, 24))*an(t, T, 7.5, 14, .8)
    v = ruecken((-.26, -.30, -.22+.06*u, -.06, .02), (.22*w2, .02-.22*u*ki+.02*w1, .05*w1), 0, .03*w2) | bein('L', (.19, -.47, zf+.087+.030*wp), (.15, -1, .5), (.20, -1, -.45-.32*wp)) | bein('R', (-.22, -.54, zf+.087), (-.15, -1, .5), (-.25, -1, -.42))
    v |= halte(k, 'R', **trinke(k, gr, 'R', 0, (-.315, -.30, lh+.10), u, ki, f0=(-.05, -1, .05)), ell=(-.9, .5, -.6), w=.62)
    v |= hand(k, 'L', (.315, -.20, lh+.030), (.9, .6, -.5), (-.05, -1, -.06), (0, 0, -1), .30)
    return v, (0, 0, 0)
gast('camping', m7, 1.06, (.53, .275, .185), 'rot', bad(.60, 9), 'kurz', 1, True, 15., p_camping, SES, gier(SEE*.95+LS*.25), .40, inhand('R', FLA), streif((.022, .024, .028), (.70, .28, .02)), .8, mann=1)
m8 = mensch('male', 96, 0, .3)
def p_liege2(t, zf, k=m8, gr=1.075, T=18.):
    sh = zf+SITZ/gr; r_ = -(math.pi/2-W2); w1, w2 = wack(t, T, 75), wack(t, T, 76, 2); dr = an(t, T, 8., 12.5, 1.4)
    v = ruecken((r_-.17, r_-.10, r_+.02, r_+.16, r_+.30), (.50*dr+.05*w2, .02*w1, .02*w1)) | schulter(.50, .50) | bein('L', (.10, -.80, sh+.075), (.1, 0, 1), (.32, -.42, .85)) | bein('R', (-.12, -.43, sh+.085), (-.10+.20*w2, -.2, 1), (-.10, -1, -.12))
    for sd, x in (('L', 1), ('R', -1)):
        o = (lambda s, x=x: s.H['kopf']+qv(s.R['kopf'], (x*.115, .080, .115+.02*x))); v |= arm(k, sd, o, (x, .55, .10), lambda s, x=x, sd=sd: lage_hand(k, sd, qv(s.R['kopf'], (-x*.95, .12, .25)), handflach(sd, qv(s.R['kopf'], ein((-x*.95, .12, .25))), qv(s.R['kopf'], (0, -1, 0))))) | greif(sd, .22, .2)
    return v, (0, 0, 0)
gast('liege2', m8, 1.075, (.375, .195, .118), 'dunkel', bad(.66, 11, .02, .8), 'kurz', 1, False, 18., p_liege2, LI2, gier(SEE), SITZ, (), (.018, .16, .33), 0, mann=1)
# ---------- Holzdeck: Frau schaut unter der Hand auf den See und winkt
f9 = mensch('female', 107)
def p_deck(t, zf, k=f9, gr=1.055, T=20.):
    b = k['J']['becken'][0][2]; au = an(t, T, 4.2, 8.6, 1.0); wi = an(t, T, 9.8, 14.0, 1.0); w1, w2 = wack(t, T, 85), wack(t, T, 86, 2); q = S2(t, T, 34)*wi; hf = lambda s: s.H['kopf']+qv(s.R['kopf'], v3(-.125, -.135, .165)); r0 = v3(-.185, -.045, b+.055); wo = v3(-.34, -.16, b+.80)
    def ziel(s): return mix(mix(r0, hf(s), au)+v3(-.12, -.10, 0)*4*au*(1-au), wo+v3(.05*q, 0, 0), wi)
    v = rumpf(.0+.01*w1, .03, (.12*w2-.15*au, -.02+.02*w1, .05*w1), .035*w2, .04*w2) | schulter(0, .16*max(au, wi))
    v |= bein('L', (.095, .02, .087), (.1, -1, 0), (.22, -1, -.50)) | bein('R', (-.115, -.05, .087), (-.12, -1, 0), (-.30, -1, -.50))
    fi = mix(mix((.55, -.75, -.35), (.92, -.25, .12), au), (.35*q, .05, 1), wi); fl = mix(mix((.75, .60, -.1), (.05, .35, -1), au), (.05, -1, .02), wi)
    v |= hand(k, 'R', ziel, (-1, .35, -.25), fi, fl, .3-.18*max(au, wi), .2) | hand(k, 'L', (.178, -.045, b+.058), (1, .55, 0), (-.55, -.75, -.35), (-.75, .6, -.1), .3)
    return v, (.028*w2, 0, -.012-.008*abs(w2))
gast('deck', f9, 1.055, (.40, .212, .130), 'braun', bikini, 'offen', 0, False, 20., p_deck, v3(-2814.55, .865, 3375.45), gier(SEE), None, (), (.62, .33, .02), .5)
# ---------- Am Brett ueber den Stegbalken, Fuesse ueber dem Wasser
f11 = mensch('female', 118, .15, .3)
def p_brett(t, zf, k=f11, gr=1.03, T=16.):
    sh = zf+.45/gr; w1, w2 = wack(t, T, 95), wack(t, T, 96, 2); a = S2(t, T, 9); an_ = .45+.55*an(t, T, 2, 12, 2.); r_ = lambda q: ((lambda y: (0, -math.sin(y), -math.cos(y)))(.12+.30*q*an_))
    v = rumpf(.14+.02*w1, .16, (.45*wack(t, T, 97, 2), .04+.03*w1, .06*w2), .01*w2, .05*w2) | schulter(.16, .16) | bein_r('L', (.13, -1, -.05), r_(a), (.10, -.80, -.60)) | bein_r('R', (-.13, -1, -.04), r_(-a), (-.10, -.80, -.60))
    v |= hand(k, 'L', (.235, .02, sh+.075), (.4, 1, .1), (.25, -1, -.20), (0, -.05, -1), .30) | hand(k, 'R', (-.235, .02, sh+.075), (-.4, 1, .1), (-.25, -1, -.20), (0, -.05, -1), .30)
    return v, (0, 0, 0)
gast('brett', f11, 1.03, (.54, .318, .222), 'rot', bikini, 'offen', 2, False, 16., p_brett, v3(-2812.45, .955-.45, 3365.10), gier(SEE), .45, (), (.05, .03, .16), .8)
# ---------- Im Wasser: einer steht bis zum Bauch drin, eine liegt auf der Luftmatratze, einer schwimmt
m10 = mensch('male', 129, .2, .5)
def p_wasser(t, zf, k=m10, gr=1.07, T=12.):
    zw = .97/gr; w1, w2 = wack(t, T, 105), wack(t, T, 106, 2); g = an(t, T, 6.2, 9.6, .7); wi = 2*math.pi*3*t/T; s_ = math.sin(2*math.pi*5*t/T)
    v = rumpf(.10+.06*g, .10, (.18*w2, .10*g, .04*w1), .02*w2, .16*math.sin(wi)*(1-g)) | bein('L', (.17, .04, .087), (.1, -1, 0), (.25, -1, -.5)) | bein('R', (-.17, -.06, .087), (-.1, -1, 0), (-.25, -1, -.5))
    for sd, x in (('L', 1), ('R', -1)): v |= hand(k, sd, mix((x*(.36+.07*math.cos(wi)), -.30-.16*math.sin(wi)*x, zw+.02), (x*(.09+.02*s_), -.235, zw+.20+.12*s_), g), (x*.9, .5, -.2), mix((x*.15, -.95, -.10), (-x*.55, .25, .75), g), mix((x*-.1, 0, -1), (-x*.1, 1, .1), g), .18+.2*g)
    return v, (0, 0, -.03)
gast('wasser', m10, 1.07, (.45, .245, .155), 'blond', bad(.60, 13), 'kurz', 0, False, 12., p_wasser, v3(-2816.55, -.97, 3360.85), gier(-LN*.3+LS*.95), None, (), (.42, .05, .02), .7, mann=1)
f12 = mensch('female', 130)
def p_matratze(t, zf, k=f12, gr=1.04, T=14.):
    sh = zf+.115/gr; w1, w2 = wack(t, T, 115), wack(t, T, 116, 2); p = 2*math.pi*4*t/T
    v = ruecken((-1.56, -1.52, -1.46, -1.30, -1.16), (.22*w2, .02*w1, .04*w1)) | schulter(.10, .0) | bein('L', (.045, -.80, sh+.060), (.05, 0, 1), (.05, -.45, .85)) | bein('R', (.0, -.785, sh+.135), (-.12, 0, 1), (.10+.08*S2(t, T, 11), -.50, .85))
    v |= hand(k, 'L', (.50, .28+.13*math.sin(p), sh-.105+.045*math.cos(p)), (.7, .3, .6), (.35, -.75+.2*math.sin(p), -.55), (0, .9, -.4), .2) | hand(k, 'R', (-.13, .05, sh+.235), (-1, .3, .1), (.90, -.35, -.18), (.05, -.05, -1), .25)
    return v, (0, 0, 0)
MAT = v3(-2821.2, 0, 3369.2); gast('matratze', f12, 1.04, (.49, .275, .180), 'schwarz', bikini, 'zopf', 1, False, 14., p_matratze, MAT, gier(LS*.8+LN*.6), .115, (), (.70, .46, .03), 0, schwimmt=1)
m13 = mensch('male', 141)
def p_schwimm(t, zf, k=m13, gr=1.06, T=3.5):
    p = t/T; arme = [(0., (-.02, -.555, .03)), (.16, (-.02, -.555, .02)), (.34, (.32, -.36, -.03)), (.48, (.20, -.12, -.17)), (.62, (-.10, -.20, -.17)), (.86, (-.06, -.52, -.02)), 1.]; be = [(0., (-.02, .79, -.02)), (.36, (-.02, .78, .0)), (.60, (.15, .36, .02)), (.72, (.34, .46, .0)), (.84, (.22, .72, .0)), (.94, (.0, .79, -.02)), 1.]
    A = folge(p, *arme); B = folge(p, *be); hub = an(p, 1., .36, .52, .16); fw = an(p, 1., .50, .74, .10)
    v = ruecken((1.36-.05*hub, 1.30-.10*hub, 1.20-.16*hub, .72-.10*hub, .16), (0, .02-.05*hub, 0)) | schulter(.42, .42, .10)
    for sd, x in (('L', 1), ('R', -1)):
        v |= arm(k, sd, lambda s, x=x, sd=sd: s.H[f'oberarm.{sd}']+A*[x, 1, 1], (x*.8, .3, -.4), lage_hand(k, sd, (x*(A[0]*.6-.05), -1, -.25-.9*hub), handflach(sd, ein((x*(A[0]*.6-.05), -1, -.25-.9*hub)), ein((x*.35, .3, -1))))) | greif(sd, .10, .15)
        o, u, f = f'oberschenkel.{sd}', f'unterschenkel.{sd}', f'fuss.{sd}'; zi = lambda s, x=x, o=o, u=u: zwei(s, o, u, s.H[o]+B*[x, 1, 1], (x*.9, -.35, -.55)); v |= {o: lambda s, zi=zi, o=o: s.richte(o, zi(s)[0]), u: lambda s, zi=zi, u=u: s.richte(u, zi(s)[1]), f: lambda s, x=x, f=f: s.richte(f, (x*(.1+.9*fw), 1-.75*fw, -.15))}
    return v, (0, 0, .0)
def schwimmhoehe(k=m13, gr=1.06): v, w = p_schwimm(0, 0); H = Lage(k, w).lauf(v); return -(H.H['kopf'][2])*gr-.015
gast('schwimmer', m13, 1.06, (.46, .252, .160), 'braun', bad(.64, 15, .02, .7), 'kurz', 0, False, 3.5, p_schwimm, v3(-2833.0, schwimmhoehe(), 3358.4), 0, None, (), (.03, .08, .05), .3, stand=0, mann=1, bahn=[6.2, 3.4, 62.])
# ---------- Griller: rechteckiger Holzkohlengrill auf vier Beinen mit Windschutz, Glut, Wuerstel, Fleisch; Vorderseite (-y) zum Griller
G_ = Netz(); em = (.012, .012, .013); st_ = (.42, .43, .44); XA, YA = .385, .250; ZO = .815
def wanne(N, xo, yo, xu, yu, zo, zu, c, boden=True):      # offener Kasten aus Blech, nach unten enger
    ob = [v3(x*xo, y*yo, zo) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; un = [v3(x*xu, y*yu, zu) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): j = (i+1) % 4; F = [[0, 1, 2, 3]]; V = [un[i], un[j], ob[j], ob[i]]; N.dazu(V, F, 'plast', c); V = [q*v3(.985, .978, 1)+v3(0, 0, .001) for q in V]; N.dazu(V, [f[::-1] for f in F], 'plast', (.030, .027, .025))
    if boden: N.dazu(un, [[3, 2, 1, 0]], 'plast', c); N.dazu([q+v3(0, 0, .004) for q in un], [[0, 1, 2, 3]], 'papier', (.05, .047, .044))
wanne(G_, XA, YA, XA-.030, YA-.028, ZO, .655, em)
ecke = lambda x, y, z: [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
for i in range(4): p, q = ecke(XA, YA, ZO)[i], ecke(XA, YA, ZO)[(i+1) % 4]; stange(G_, [p, q], .0065, 'plast', em, 8)
# Windschutz: hinten hoch, seitlich schraeg auslaufend
for V in ([(-XA, YA, ZO), (XA, YA, ZO), (XA, YA+.012, ZO+.125), (-XA, YA+.012, ZO+.125)], [(XA, YA, ZO), (XA, -.02, ZO), (XA+.006, .03, ZO+.075), (XA+.006, YA+.012, ZO+.125)], [(-XA, -.02, ZO), (-XA, YA, ZO), (-XA-.006, YA+.012, ZO+.125), (-XA-.006, .03, ZO+.075)]): V = np.array(V, float); G_.dazu(V, [[0, 1, 2, 3]], 'plast', em); G_.dazu(V+v3(0, -.003, 0), [[3, 2, 1, 0]], 'plast', (.035, .032, .030))
stange(G_, [(-XA-.006, .03, ZO+.075), (-XA-.006, YA+.012, ZO+.125), (XA+.006, YA+.012, ZO+.125), (XA+.006, .03, ZO+.075)], .004, 'metall', st_, 6)
for x in (-1, 1):      # Beine, unten auseinander; an der Tischseite zwei Raeder
    for y in (-1, 1): stange(G_, [(x*(XA-.035), y*(YA-.035), .70), (x*(XA+.015), y*(YA+.010), .015 if x < 0 else .075)], .011, 'metall', st_, 10)
    stange(G_, [(x*(XA+.002), -YA+.002, .26), (x*(XA+.002), YA-.002, .26)], .008, 'metall', st_, 8)
stange(G_, [(XA+.015, -YA-.055, .075), (XA+.015, YA+.055, .075)], .007, 'metall', st_, 8)
for y in (-1, 1): stange(G_, [(XA+.015, y*(YA+.030)-.016, .075), (XA+.015, y*(YA+.030)+.016, .075)], .075, 'plast', (.02, .02, .021), 24); stange(G_, [(XA+.015, y*(YA+.030)-.018, .075), (XA+.015, y*(YA+.030)+.018, .075)], .030, 'metall', st_, 14)
for i in range(6): y = -.19+.076*i; stange(G_, [(-XA, y, .262), (XA, y, .262)], .0045, 'metall', st_, 6)      # Ablage mit Kohlensack
kasten(G_, (.10, .0, .352), (.17, .02, 0), (-.012, .115, .008), (0, .004, .085), 'papier', (.40, .27, .13), .04); kasten(G_, (.098, -.114, .355), (.10, .010, 0), (0, .004, 0), (0, .004, .050), 'papier', (.10, .09, .08), .003)
for x in (-1, 1): stange(G_, [(x*(XA-.004), -.09, .755), (x*(XA+.055), -.09, .765), (x*(XA+.055), .09, .765), (x*(XA-.004), .09, .755)], .0085, 'holz' if x > 0 else 'metall', (.16, .09, .045) if x > 0 else st_, 8)
for i in range(4): kasten(G_, (-XA-.085-.0, -.165+.11*i, .800), (.075, 0, 0), (0, .050, 0), (0, 0, .009), 'holz', (.26-.02*(i % 2), .16, .085), .003)      # Seitenbrett
r_ = np.random.default_rng(3)
for i in range(120): x, y = r_.uniform(-.325, .325), r_.uniform(-.195, .195); gl = r_.random() < .62; klumpen(G_, (x, y, .690+r_.uniform(0, .035)+.035*(1-max(abs(x)/.33, abs(y)/.2)**2)), r_.uniform(.014, .029, 3), 'glut' if gl else 'papier', (lambda V, i=i: np.clip(.5-V[:, 2:]*.55+r_.uniform(-.1, .3), .05, 1)*v3(1., .19, .022)) if gl else (.11, .105, .10), i, .35, 1)
for x in np.arange(-.363, .3631, .0165): stange(G_, [(x, -YA+.012, .826), (x, YA-.012, .826)], .0022, 'metall', (.30, .29, .28), 6, False)
for y in (-.14, .0, .14): stange(G_, [(-XA+.012, y, .8225), (XA-.012, y, .8225)], .0030, 'metall', (.30, .29, .28), 6, False)
for i in range(4): stange(G_, [ecke(XA-.012, YA-.012, .826)[i], ecke(XA-.012, YA-.012, .826)[(i+1) % 4]], .0036, 'metall', (.30, .29, .28), 6)
for x in (-.15, .15): stange(G_, [(x-.05, -YA+.012, .826), (x-.05, -YA-.045, .838), (x+.05, -YA-.045, .838), (x+.05, -YA+.012, .826)], .0036, 'metall', (.30, .29, .28), 6)
def wurst(N, o, d, l=.125, r=.0125, c=(.36, .115, .040), kr=.012):
    d = ein(d); q = v3(-d[1], d[0], 0); s = np.linspace(-1, 1, 15); P = np.array(o)+np.outer(s*l/2, d)+np.outer((1-s*s)*kr, q); V0 = len(N.V); stange(N, P, r*np.sqrt(np.clip(1-np.abs(s)**7, .03, 1)), 'essen', c, 12, False); V = N.V[V0]; h = np.sin((V@d)*2*math.pi/.021)*.5+.5; k_ = np.clip((V[:, 2]-o[2])/r, -1, 1); N.c[V0] = N.c[V0]*(1-.55*np.clip(h*1.7-.9, 0, 1)*np.abs(k_))[:, None]*(1-.18*(r_.random(len(V))))[:, None]
def steak(N, o, r, c=(.17, .060, .028), seed=1):
    V0 = len(N.V); klumpen(N, o, (r, r*.72, .011), 'essen', c, seed, .16, 3); V = N.V[V0]; N.c[V0] = N.c[V0]*(1-.65*np.clip(np.sin((V[:, 0]+V[:, 1])*2*math.pi/.023)*2-.8, 0, 1))[:, None]*np.clip(.85+.3*r_.random(len(V)), 0, 2)[:, None]
for i in range(6): wurst(G_, (-.15+.052*i, .055-.012*(i % 2), .8415), (.12, 1, 0), c=mix((.40, .135, .048), (.24, .070, .028), i/5))
for i, (x, y) in enumerate(((-.145, -.115), (-.02, -.13), (.115, -.105))): steak(G_, (x, y, .840), .056, seed=i+5)
for i in range(2):      # Spiesse
    y = .17+.045*i; stange(G_, [(-.20, y, .845), (.19, y, .845)], .0014, 'metall', (.6, .6, .6), 6)
    for j in range(7): klumpen(G_, (-.13+.043*j, y, .846), (.019, .017, .015), 'essen', [(.30, .11, .05), (.45, .05, .025), (.62, .50, .22), (.12, .26, .04)][(j*3+i) % 4], j+9*i, .2)
ding('grill', G_, GRO, gier(LN), .45, glut=1)
# Beistelltisch mit Fleischteller, Semmeln, Bier
B_ = Netz(); hz = (.33, .22, .12)
for i in range(5): kasten(B_, (0, -.20+.10*i, .70), (.33, 0, 0), (0, .046, 0), (0, 0, .011), 'holz', np.array(hz)*(.9+.05*i))
for x in (-.25, .25): [stange(B_, [(x, y*.24, .69), (x, -y*.24, .02)], .012, 'holz', (.27, .18, .10)) for y in (-1, 1)]; stange(B_, [(x, -.2, .675), (x, .2, .675)], .012, 'holz', (.27, .18, .10))
te = lambda N, o, r: dreher(N, [(.001, .0), (r*.55, .0), (r*.62, .003), (r, .016), (r*.985, .019), (r*.62, .008), (.001, .006)], 'plast', (.72, .72, .70), o, 40)
te(B_, (-.13, -.02, .711), .135); [wurst(B_, (-.13+.026*i-.05, -.03, .735+.012*(i % 2)), (.2, 1, 0), c=(.50, .20, .115)) for i in range(5)]; [klumpen(B_, (x, y, .745), (.045, .04, .032), 'essen', (.52, .27, .085), i+40, .06, 3) for i, (x, y) in enumerate(((.10, .13), (.19, .11), (.15, .19), (.235, .17)))]; flasche(B_, (.24, -.10, .711)); flasche(B_, (.17, -.17, .711)); dreher(B_, [(.001, 0), (.024, 0), (.025, .005), (.025, .115), (.016, .135), (.006, .165), (.001, .166)], 'plast', lambda z: (.62, .30, .015) if z < .12 else (.45, .03, .02), (.02, -.17, .711), 20); dreher(B_, [(.001, 0), (.024, 0), (.025, .005), (.025, .115), (.016, .135), (.006, .165), (.001, .166)], 'plast', (.42, .015, .012), (.075, -.18, .711), 20)
ding('beistelltisch', B_, v3(-2804.42, 2.835, 3367.72)-LS*1.86+LN*.05, gier(LN*.9+LS*.2), .5)
# ---------- Auf den Tischen; Achsen: x = landeinwaerts (LN), -y = +LS
def auf_tisch(name, o, teile, anteil=.5): N = Netz(); teile(N); ding(name, N, o, gier(LS), anteil)
def d1(N):
    flasche(N, (-.32, .14, 0)); flasche(N, (-.42, .02, 0)); [N.dazu(V+v3(.17, -.26, .07), F, STOFFE[int(st[0])], c) for V, F, st, c in [(v, [[x-o for x in f] for f, s in GLA.F if o <= f[0] < o+len(v)], t, q) for v, t, q, o in zip(GLA.V, GLA.st, GLA.c, np.cumsum([0]+[len(v) for v in GLA.V[:-1]]))]]
    dreher(N, [(.001, 0), (.05, 0), (.095, .055), (.092, .057), (.05, .008), (.001, .006)], 'plast', (.03, .22, .30), (-.05, .0, 0), 32); q = np.random.default_rng(4); [klumpen(N, (-.05+q.normal(0, .035), q.normal(0, .035), .035+.022*q.random()), (.022, .018, .004), 'essen', (.62, .40, .10), i, .3, 1) for i in range(26)]
    dreher(N, [(.001, 0), (.028, 0), (.029, .01), (.027, .13), (.018, .145), (.014, .146), (.014, .175), (.001, .176)], 'plast', lambda z: (.68, .27, .02) if z < .146 else (.06, .09, .25), (.40, .10, 0), 22); kasten(N, (.30, -.02, .004), (.037, .015, 0), (-.03, .068, 0), (0, 0, .004), 'plast', (.012, .012, .014), .003); kasten(N, (.55, -.12, .012), (.045, .0, 0), (.0, .031, 0), (0, 0, .011), 'papier', (.55, .03, .03), .002)
auf_tisch('tischzeug1', dt+HOCH*.771, d1)
def d2(N):
    te(N, (.06, .27, 0), .125); klumpen(N, (.02, .29, .016), (.035, .028, .014), 'essen', (.20, .075, .032), 3, .2); [klumpen(N, (.09+.013*(i % 3), .25+.014*(i//3), .014), (.010, .010, .009), 'essen', (.60, .36, .09), i, .2, 1) for i in range(9)]; [klumpen(N, (.07+.02*i, .31, .015), (.017, .015, .010), 'essen', (.10, .27, .03), i+20, .4) for i in range(3)]
    te(N, (-.28, -.10, 0), .15)      # Melonenspalten
    for i in range(4):
        a = np.linspace(0, math.pi, 13); o = v3(-.28+.035*(i-1.5), -.10, .008); P = np.array([[(o[0]+d*.013*rr, o[1]+.085*rr*math.cos(w), o[2]+.085*rr*math.sin(w)) for rr in (0, .84, .87, 1.)] for w in a for d in (-1, 1)]).reshape(13, 2, 4, 3); V = P.reshape(-1, 3); ix = lambda i, d, r: i*8+d*4+r; F = {'e': [], 'w': [], 'g': []}
        for q in range(12):
            for r, m_ in ((0, 'e'), (1, 'w'), (2, 'g')): F[m_] += [[ix(q, 0, r), ix(q, 0, r+1), ix(q+1, 0, r+1), ix(q+1, 0, r)], [ix(q, 1, r), ix(q+1, 1, r), ix(q+1, 1, r+1), ix(q, 1, r+1)]]
            F['g'].append([ix(q, 0, 3), ix(q, 1, 3), ix(q+1, 1, 3), ix(q+1, 0, 3)])
        [N.dazu(V, F[m_], 'essen', c) for m_, c in (('e', (.62, .035, .030)), ('w', (.60, .58, .36)), ('g', (.03, .13, .025)))]
    flasche(N, (.24, -.22, 0)); [N.dazu(V+v3(-.12, .24, .07), F, STOFFE[int(st[0])], c) for V, F, st, c in [(v, [[x-o for x in f] for f, s in GLA.F if o <= f[0] < o+len(v)], t, q) for v, t, q, o in zip(GLA.V, GLA.st, GLA.c, np.cumsum([0]+[len(v) for v in GLA.V[:-1]]))]]
    dreher(N, [(.001, 0), (.045, 0), (.047, .005), (.052, .19), (.040, .225), (.043, .235), (.040, .236), (.036, .22), (.048, .185), (.001, .184)], 'glas', lambda z: (.55, .30, .04) if z < .185 else (.5, .5, .5), (-.45, .10, 0), 26)
auf_tisch('tischzeug2', ot+HOCH*.761, d2)
# ---------- Liegen: Holzrahmen, Latten, gestreifte Polster; Ursprung unter der Huefte, Fuesse nach -y
def liege(name, o, yaw, w, f1, f2):
    N = Netz(); hz = (.36, .22, .115); h = .30; y0 = .12
    for x in (-.31, .31): kasten(N, (x, -.14, h-.012), (.018, 0, 0), (0, 1.04, 0), (0, 0, .038), 'holz', hz); [kasten(N, (x*.93, y, (h-.03)/2), (.022, 0, 0), (0, .028, 0), (0, 0, (h-.03)/2), 'holz', np.array(hz)*.92) for y in (-1.05, .72)]
    for y in np.arange(-1.13, y0-.03, .083): kasten(N, (0, y, h+.017), (.325, 0, 0), (0, .032, 0), (0, 0, .010), 'holz', np.array(hz)*r_.uniform(.88, 1.1), .003)
    c, s = math.cos(w), math.sin(w); R_ = v3(0, c, s); q = v3(0, -s, c); A = v3(0, y0, h+.02)
    for x in (-.27, .27): kasten(N, A+R_*.38+v3(x, 0, 0), (.015, 0, 0), R_*.39, q*.022, 'holz', hz); stange(N, [A+R_*.45+v3(x, 0, 0), (x, y0+.45*c+.10, h-.03)], .010, 'metall', (.5, .5, .5))
    for d in np.arange(.05, .78, .083): kasten(N, A+R_*d+q*.030, (.285, 0, 0), R_*.032, q*.009, 'holz', np.array(hz)*r_.uniform(.88, 1.1), .003)
    st = lambda u, v: np.array(f1) if (abs(v)*4.5+.25) % 1 < .5 else np.array(f2)
    kissen(N, (0, (y0-1.14)/2, h+.028), (0, -(y0+1.14)/2, 0), (.285, 0, 0), .058, 5, st); kissen(N, A+R_*.385+q*.040, R_*-.385, (.285, 0, 0), .058, 3, st); kissen(N, A+R_*.69+q*.085, R_*-.10, (.20, 0, 0), .075, 1, lambda u, v: np.array(f2), nx=22)
    ding(name, N, o, yaw, .45)
liege('liege_links', LI1, gier(LS), W1, (.62, .60, .54), (.045, .14, .30)); liege('liege_rechts', LI2, gier(SEE), W2, (.62, .60, .54), (.40, .10, .035))
# ---------- Campingsessel: Stahlrohr ueberkreuz, Stoffbahn, Armlehnen mit Dosenhalter
C_ = Netz(); st = (.055, .057, .06); sf = (.018, .075, .14); y1, y2, xb = -.27, .20, .31
for x in (-1, 1): stange(C_, [(x*xb, y1, .02), (-x*xb*.86, y1, .40)], .0085, 'metall', st); stange(C_, [(x*xb, y2+.06, .02), (-x*xb*.86, y2+.03, .40)], .0085, 'metall', st); stange(C_, [(x*xb, y1, .02), (x*xb*.92, y2, .42)], .0085, 'metall', st); stange(C_, [(x*xb, y2+.06, .02), (x*xb*.92, y1, .42)], .0085, 'metall', st); stange(C_, [(x*xb*.95, y2, .40), (x*xb, y2+.21, .93)], .0095, 'metall', st); stange(C_, [(x*xb, y1, .40), (x*xb*1.03, y1-.01, .635)], .0095, 'metall', st); [klumpen(C_, (x*xb, y, .015), (.02, .02, .016), 'plast', (.02, .02, .02), 1, 0) for y in (y1, y2+.06)]
nx, ny = 15, 15; S_ = np.array([[(u*.275, mix(y1, y2, (v+1)/2), .405-.048*(1-u*u)*(1-.35*v*v)) for v in np.linspace(-1, 1, ny)] for u in np.linspace(-1, 1, nx)]); R_ = np.array([[(u*.285, mix(y2+.02, y2+.205, (v+1)/2)+.052*(1-u*u), mix(.43, .92, (v+1)/2)-.02*(1-u*u)*(v > .9)) for v in np.linspace(-1, 1, ny)] for u in np.linspace(-1, 1, nx)])
for P in (S_, R_): Q = P.reshape(-1, 3); g = gitterF(nx, ny); no = normalen(Q, g); no *= np.sign(no[:, 2:]+1e-6) if P is S_ else -np.sign(no[:, 1:2]+1e-6); c = np.where((np.abs(Q[:, 0]) > .245)[:, None], v3(.012, .014, .018), v3(*sf)); C_.dazu(Q+no*.003, g, 'polster', c, no); C_.dazu(Q-no*.003, g, 'polster', c, -no)
for x in (-1, 1): tuch(C_, (x*xb, -.03, .640), (0, .27, .02), (.034, 0, 0), 14, 5, 'polster', lambda a, b: (.012, .014, .018), lambda u, v: -.018*(1-u*u), .006)
ding('sessel', C_, SES, gier(SEE*.95+LS*.25), .6)
# ---------- Luftmatratze, zwei mal zwei Meter: Laengsrippen, Kopfteil; sie liegt am linken Rand und paddelt; Ursprung unter der Huefte, Wasser bei z = 0
M_ = Netz(); nx, ny, RI = 72, 169, 14; u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny), indexing='ij'); ri = np.abs(np.sin((v+1)/2*RI*math.pi))**.45; ra = (1-np.abs(u)**26)**.5*(1-np.abs(v)**44)**.5; ko = np.exp(-((u-.86)/.10)**2); kn = 1-.75*np.exp(-((u-.70)/.018)**2)
o = np.stack([v*1.0-.64, -.17+u*1.0, .050+(.030+.026*ri*kn+.035*ko)*ra-.004], 2).reshape(-1, 3); q = np.stack([v*1.0-.64, -.17+u*1.0, .050-(.030+.040*ri*kn)*ra-.004], 2).reshape(-1, 3); fa = np.where((((v+1)/2*RI).astype(int).clip(0, RI-1) % 2 == 0)[..., None], v3(.62, .035, .05), v3(.74, .72, .68)); fa = np.where((u > .72)[..., None], v3(.62, .035, .05), fa).reshape(-1, 3); g = gitterF(nx, ny)
no = normalen(o, g); no *= np.sign(no[:, 2:]+1e-9); M_.dazu(o, g, 'plast', fa, no); no = normalen(q, g); no *= -np.sign(no[:, 2:]+1e-9); M_.dazu(q, g, 'plast', fa*.8, no); ding('luftmatratze', M_, MAT, gier(LS*.8+LN*.6), .22, schwimmt=1)
# ---------- Kleinkram: Badetuecher, Kuehlbox, Tasche, Schlapfen, Ball
def badetuch(name, o, yaw, f1, f2, l=.85, b=.45, seed=1):
    N = Netz(); q = np.random.default_rng(seed); K_ = [(q.normal(0, 1, 2)*3.2, q.uniform(0, 6)) for _ in range(5)]; hub = lambda u, v: .012+.007*sum(np.sin(u*a[0]+v*a[1]+p) for a, p in K_)/2; tuch(N, (0, 0, .004), (0, -l, 0), (b, 0, 0), 60, 34, 'polster', lambda u, v: f1 if abs(u) > .93 or (abs(u)*6) % 1 < .5 else f2, hub, .010); ding(name, N, o, yaw, .35)
badetuch('tuch1', v3(-2815.05, .862, 3376.75), gier(LS*.98-LN*.15), (.70, .68, .62), (.03, .26, .33), seed=2); badetuch('tuch2', v3(-2811.75, .815, 3366.35), gier(SEE*.96+LS*.28), (.68, .42, .05), (.62, .60, .55), seed=3)
def kuehl(N):
    kasten(N, (0, 0, .15), (.19, 0, 0), (0, .125, 0), (0, 0, .145), 'plast', (.025, .10, .30), .022); kasten(N, (0, 0, .325), (.198, 0, 0), (0, .133, 0), (0, 0, .030), 'plast', (.70, .70, .68), .018); stange(N, [(-.205, 0, .27), (-.207, -.02, .36), (-.19, -.03, .385), (.19, -.03, .385), (.207, -.02, .36), (.205, 0, .27)], .008, 'plast', (.70, .70, .68))
N = Netz(); kuehl(N); ding('kuehlbox', N, SES+LS*.62+LN*.10-HOCH*.0, gier(LN*.8+LS*.3), .6)
def tasche(N):      # Badetasche, offen, mit Handtuch
    a = np.linspace(0, 2*math.pi, 41)[:-1]; z = np.linspace(0, 1, 12); f = lambda w, h: (np.sign(math.cos(w))*abs(math.cos(w))**.6*(.20+.03*math.sin(h*3)), np.sign(math.sin(w))*abs(math.sin(w))**.7*(.085+.02*math.sin(h*3.14)), h*.30+.012*math.sin(3*w)*h); V = np.array([f(w, h) for h in z for w in a]); N.dazu(V, gitterF(12, 40, True), 'polster', np.array([(.60, .53, .40) if h > .32 else (.05, .09, .19) for h in z for w in a])); N.dazu(V*.97+[0, 0, .006], [q[::-1] for q in gitterF(12, 40, True)], 'polster', (.35, .31, .24)); klumpen(N, (.03, .0, .27), (.13, .055, .055), 'polster', (.60, .10, .16), 5, .18, 3)
    for y in (-.06, .06): stange(N, [(x, y*(1+.25*(1-abs(x)/.11)), .28+.17*math.sqrt(max(0, 1-(x/.11)**2))) for x in np.linspace(-.11, .11, 13)], .006, 'polster', (.60, .53, .40), 8)
N = Netz(); tasche(N); ding('tasche', N, LI1-LS*.35+LN*-.62-HOCH*.0, gier(LN), .5)
def schlapfen(name, o, yaw, f):
    N = Netz()
    for x, w in ((-.065, .12), (.075, -.2)):
        a = np.linspace(-1, 1, 15); c, s = math.cos(w), math.sin(w); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); br = lambda q: .047*math.sqrt(max(0, 1-abs(q)**3.2))*(1-.16*math.exp(-((q-.15)/.3)**2)); V = np.array([(r*br(q), q*.135, z) for z in (0, .016) for q in a for r in (-1, 1)])@Rz.T+[x, 0, 0]; n = 30; F = [[i*2, i*2+1, i*2+3, i*2+2] for i in range(14)]; N.dazu(V, [f_[::-1] for f_ in F]+[[n+x_ for x_ in f_] for f_ in F]+[[i*2+j, i*2+2+j, n+i*2+2+j, n+i*2+j] for i in range(14) for j in (0, 1)], 'plast', f)
        for sd in (-1, 1): stange(N, np.array([(0, -.075, .017), (sd*.022, -.045, .045), (sd*.040, .005, .016)])@Rz.T+[x, 0, 0], .0042, 'plast', np.array(f)*.35, 8)
    ding(name, N, o, yaw, 1)
schlapfen('schlapfen1', LI2+SEE*.55+LS*.52, gier(SEE), (.05, .07, .22)); schlapfen('schlapfen2', LI1+LS*.55-LN*.50, gier(LS*.9-LN*.3), (.55, .08, .16)); schlapfen('schlapfen3', v3(-2814.15, .862, 3374.95), gier(LS*.3+LN), (.60, .30, .02))
N = Netz(); w = np.linspace(0, math.pi, 25); q = np.arange(36)*2*math.pi/36; V = np.array([(.17*math.sin(a)*math.cos(b_), .17*math.sin(a)*math.sin(b_), .17-.17*math.cos(a)) for a in w for b_ in q]); no = V-[0, 0, .17]; fb = [(.70, .68, .64), (.55, .03, .03), (.70, .68, .64), (.68, .42, .03), (.70, .68, .64), (.03, .16, .42)]; N.dazu(V, gitterF(25, 36, True), 'plast', np.array([fb[int(j//6)] if .12 < a < 3.02 else fb[0] for a in w for j in range(36)]), no); ding('ball', N, v3(-2800.6, 3.045, 3369.4), .5, .5)
