// Oberflaechen: Geometrie am Treffer und feine, gerechnete Struktur je Material (Klasse kommt aus dem Materialnamen, siehe Stoffe.cs)
struct Ob { float3 P, Ps, Pa, N, Ng, V; float3 alb; float rau, metall, lack, lackrau, samt, spez, durch, haut; float3 leucht, lichtdurch; float alpha; uint kl; float weit; bool zwei; };
struct Ecke { float3 p, n; float2 uv; float3 c; uint m; };
Ecke ecke(ByteAddressBuffer v, uint i, uint form)
{
    Ecke e; uint a = i*schritt(form); uint2 q; e.p = asfloat(v.Load3(a)); q = v.Load2(a+12); e.n = float3(int(q.x << 16) >> 16, int(q.x) >> 16, int(q.y << 16) >> 16)/32767.; e.m = q.y >> 16; e.uv = 0; e.c = 1; uint f = form & 15; if (f == 1) e.uv = asfloat(v.Load2(a+20)); else if (f == 2) { e.uv = asfloat(v.Load2(a+28)); uint c = v.Load(a+36); e.c = float3(c & 255, (c >> 8) & 255, (c >> 16) & 255)/255.; } return e;
}
float3 rgb24(float f) { float3 c = float3(floor(f/65536), floor(fmod(f, 65536)/256), fmod(f, 256))/255; return lerp(c/12.92, pow((c+.055)/1.055, 2.4), step(.04045, c)); }
/// Normale aus einem gerechneten Hoehenfeld stoeren: g = Ableitung der Hoehe im Objektraum
float3 kippe(float3 n, float3 g) { return normalize(n-(g-n*dot(g, n))); }
#define ABL(F, q, e) (float3(F((q)+float3(e, 0, 0))-F((q)-float3(e, 0, 0)), F((q)+float3(0, e, 0))-F((q)-float3(0, e, 0)), F((q)+float3(0, 0, e))-F((q)-float3(0, 0, e)))/(2*(e)))
float zell(float3 p, out float rand) { float3 i = floor(p), f = p-i; float a = 9, b = 9; [loop] for (int k = 0; k < 27; k++) { float3 g = float3(k%3, (k/3)%3, k/9)-1; float3 d = g+h33(i+g)*.9-f; float l = dot(d, d); if (l < a) { b = a; a = l; } else b = min(b, l); } rand = sqrt(b)-sqrt(a); return sqrt(a); }
float hLeder(float3 p) { float r; zell(p*620, r); return smoothstep(0, .32, r)*.00016+fbm3(p*70, 3)*.0006+rau3(p*1500)*.00003; }
float hKorn(float3 p) { return fbm3(p*900, 2)*.00010; }
float hWelle(float3 p) { return fbm3(p*float3(7, 9, 7), 2)*.00045+fbm3(p*55, 2)*.0000060; } // Orangenhaut im Lack
float hFalte(float3 p) { float3 q = p*float3(1, .72, 1); float a = fbm3(q*float3(9, 5, 9)+fbm3(q*4.1, 2)*2.4, 3), b = 1-abs(2*rau3(q*float3(17, 8, 17)+a*3)-1); return a*.012+b*b*.0028; }
float2 dreh2(float2 p, float w) { float s, c; sincos(w, s, c); return float2(p.x*c-p.y*s, p.x*s+p.y*c); }
/// Gewebe: u in Metern, n = Faeden je Meter; liefert Hoehe 0..1 und Neigung
float3 gewebe(float2 u, float n, bool koeper) { float2 q = u*n; float2 i = floor(q), f = q-i-.5; bool oben = koeper ? frac((i.x+i.y)/3.) < .34 : frac((i.x+i.y)*.5) < .25; float2 s = oben ? float2(f.x*2, f.y*.7) : float2(f.x*.7, f.y*2); float h = (1-dot(s, s)*.55)*(oben ? 1 : .8); return float3(h, -s*(oben ? float2(1.4, .4) : float2(.4, 1.4))); }
float2 ebene(float3 p, float3 n, out float3 tu, out float3 tv) { float3 a = abs(n); if (a.y > a.x && a.y > a.z) { tu = float3(1, 0, 0); tv = float3(0, 0, 1); return p.xz; } if (a.x > a.z) { tu = float3(0, 0, 1); tv = float3(0, 1, 0); return p.zy; } tu = float3(1, 0, 0); tv = float3(0, 1, 0); return p.xy; }
/// Detailtexturen: Feld aus Farbe (rgb) und Hoehe (a), dreiseitig aufgelegt
float4 detail(float3 p, float3 n, float lage, float gr, float fuss, out float3 gN) { float3 tu, tv; float2 u = ebene(p, n, tu, tv)*gr; float l = log2(max(fuss*gr*1024, 1e-3)); float4 t = B2A(tDetail).SampleLevel(sW, float3(u, lage), max(l, 0)); float e = 1/1024.*max(1, exp2(l)); float hx = B2A(tDetail).SampleLevel(sW, float3(u+float2(e, 0), lage), max(l, 0)).a, hy = B2A(tDetail).SampleLevel(sW, float3(u+float2(0, e), lage), max(l, 0)).a; gN = (tu*(hx-t.a)+tv*(hy-t.a))/e*gr; return t; }
#include "land.hlsli"

void feinheit(inout Ob o, float3 p, float3 n0, float fuss, float2 uv, inout float3 nO)
{
    float nah = saturate(1-fuss/.0016); uint k = o.kl; float3 n = nO;
    if (k == 1) { if (fuss < .03) n = kippe(n, ABL(hWelle, p, .004)); float st = fbm3(p*float3(2.1, 5, 2.1), 4); o.rau = lerp(o.rau, .30, smoothstep(.5, .8, st)*.12); o.alb *= lerp(.96, 1.03, st); }
    else if (k == 2) { if (nah > 0) { float3 tu, tv; float2 u = ebene(p, n0, tu, tv)*420; float2 q = float2(u.x+u.y, u.x-u.y)*.5; float2 i = floor(q), f = q-i-.5; float d = max(abs(f.x), abs(f.y)); float2 g = (abs(f.x) > abs(f.y) ? float2(sign(f.x), 0) : float2(0, sign(f.y)))*smoothstep(.22, .46, d); g = float2(g.x+g.y, g.x-g.y)*.5; n = normalize(n+(tu*g.x+tv*g.y)*.75*nah+(h33(floor(p*2600))-.5)*.10*nah); o.alb *= lerp(1, lerp(1.05, .80, smoothstep(.36, .5, d)), nah); } o.alb *= .93+.13*fbm3(p*2.6, 4); o.alb = lerp(o.alb, o.alb*float3(.80, .77, .70), smoothstep(.56, .82, fbm3(p*float3(1.4, 3, 1.4)+5, 5))*.5); o.rau = lerp(.62, o.rau, .5); }
    else if (k == 3) { if (fuss < .004) n = kippe(n, ABL(hLeder, p, .00035)*saturate(1.6-fuss/.0022)); float r; if (nah > 0) { zell(p*620, r); o.alb *= lerp(1, lerp(.86, 1.02, smoothstep(0, .22, r)), nah); } o.alb *= .95+.09*fbm3(p*5, 4); o.rau = clamp(.42+.16*fbm3(p*21, 3), .3, .7); o.lack = 0; }
    else if (k == 4 && o.haut > .5) { // Hemd: Jersey, Saeume mit Naht, geripptes Buendchen (uv = Bogenlaenge, Abstand vom Rand)
        float3 tu, tv; float2 u = ebene(p, n0, tu, tv); bool hals = uv.x >= 9.9; float rd = uv.y; n = kippe(n, float3(fbm3(p*38, 3)-fbm3(p*38+float3(.12, 0, 0), 3), fbm3(p*38, 3)-fbm3(p*38+float3(0, .12, 0), 3), fbm3(p*38, 3)-fbm3(p*38+float3(0, 0, .12), 3))*.10); o.alb *= .955+.06*fbm3(p*6, 3);
        float breite = hals ? .018 : .022; if (rd < breite+.004 && fuss < .003) { float w = saturate(1.5-fuss/.0018); float rinne = smoothstep(.0011, .0002, abs(rd-breite)), stich = smoothstep(.0007, .0003, abs(rd-breite+.0035))*step(.35, frac(uv.x*330)); o.alb *= 1-.32*rinne*w; o.alb *= 1-.12*stich*w; if (hals && rd < breite) { float r = frac(uv.x*620); o.alb *= 1-.20*smoothstep(.3, 0, min(r, 1-r))*saturate(1.6-fuss/.0008); } }
        if (fuss < .0007) { float w = saturate(1.5-fuss/.00045); float2 q = u*float2(1500, 1900); float2 f = float2(frac(q.x)-.5, frac(q.y+abs(frac(q.x)-.5)*.9)-.5); float h = 1-dot(f, f)*2.2; o.alb *= lerp(1, .74+.30*h, w); n = normalize(n-(tu*f.x+tv*f.y)*.55*w); } o.rau = .95; o.samt = .5; }
    else if (k == 4 || k == 5) { float3 tu, tv; float2 u = ebene(p, n0, tu, tv); float fa = 0; if (k == 4 && o.haut > .5) { n = kippe(n, ABL(hFalte, p, .004)*.9); fa = hFalte(p)*60; o.alb *= .90+.12*saturate(fa); } if (fuss < .0009) { float w = saturate(1.5-fuss/.0006); float3 g = gewebe(k == 5 ? dreh2(u, .1) : u, k == 5 ? 1500 : 1900, k == 5); n = normalize(n+(tu*g.y+tv*g.z)*.42*w); o.alb *= lerp(1, lerp(.62, 1.12, g.x), w*.7); } if (k == 5) { float ab = fbm3(p*float3(14, 5, 14), 4); o.alb *= .80+.42*ab; o.alb = lerp(o.alb, o.alb*1.5, smoothstep(.6, .85, ab)*.3); } o.rau = .92; o.samt = .5; }
    else if (k == 6) { float po = 0; if (fuss < .0012) { float r; zell(p*1500, r); float w = saturate(1.6-fuss/.0008); n = normalize(n+((h33(floor(p*2200))-.5)*.07+(rau3(p*900)-.5)*n.yzx*.10)*w); po = (1-smoothstep(0, .30, r))*w; } o.alb *= .95+.10*fbm3(p*37, 4); o.alb = lerp(o.alb, o.alb*float3(1.06, .90, .88), smoothstep(.45, .75, fbm3(p*13+4, 3))*.5); o.alb *= 1-po*.14; o.rau = clamp(.40+.14*rau3(p*260)+po*.15, .3, .7); o.haut = 1; o.lack = .0; }
    else if (k == 7) { float f = rau2(float2(dot(p, float3(1700, 60, 900)), p.y*30)); o.alb *= .7+.75*f; n = normalize(n+(h33(floor(p*float3(2600, 90, 2600)))-.5)*.65); o.rau = .42; }
    else if (k == 8) { float3 tu, tv; float2 u = ebene(p, n0, tu, tv); n = normalize(n+tv*(rau2(u*float2(35, 5200))-.5)*.035*saturate(2-fuss/.0008)); o.rau += .05*fbm3(p*18, 3); }
    else if (k == 9) { if (nah > 0) n = kippe(n, ABL(hKorn, p, .0004)*nah*1.6); o.rau = saturate(o.rau+.10*(fbm3(p*25, 3)-.5)); }
    else if (k == 10) { float3 q = float3(p.x*1.4, p.y*9, p.z*9); float j = fbm3(q*2.2, 4), ma = sin((p.z*70+p.y*50+j*9)*2)*.5+.5; float po = smoothstep(.62, .8, rau3(float3(p.x*60, p.y*900, p.z*900))); o.alb *= lerp(.62, 1.15, ma*.6+j*.5)*(1-po*.35*nah); n = kippe(n, (h33(floor(p*float3(90, 1500, 1500)))-.5)*.22*nah); }
    else if (k == 11) { n = normalize(n+(h33(floor(p*2300))-.5)*1.1*saturate(1.6-fuss/.002)); o.alb *= .55+.9*lerp(.5, h31(floor(p*1500)), nah); o.rau = 1; o.samt = .6; }
    else if (k == 13) { float3 g; float4 t = detail(p, n0, 6, .8, fuss, g); o.alb *= t.rgb*2.1; n = kippe(n, g*.03); o.rau = .9; }
    else if (k == 14 || k == 15 || k == 16) { float la = k == 14 ? 3 : k == 15 ? 1 : 4, gr = k == 14 ? .45 : k == 15 ? .35 : .5; float3 g; float4 t = detail(p, n0, la, gr, fuss, g); o.alb *= lerp(1, t.rgb*2.2, .75); n = kippe(n, g*(k == 14 ? .055 : .012)); o.rau = .88; }
    nO = n;
}
/// Oberflaeche am Treffer aufbauen
Ob oberflaeche(Treffer h, float3 ro, float3 d, float weit)
{
    Ob o = (Ob)0; o.V = -d; o.P = o.Ps = ro+d*h.t; o.Pa = o.P+uCneu*float3(1, 0, 1); o.weit = weit; o.alpha = 1; o.spez = 1; o.lichtdurch = 0; Netz n = netz(h.netz);
    if (h.fest) { land(o, h, n, d); return o; }
    ByteAddressBuffer ib = ROH(n.ib), vb = ROH(n.vb); uint3 ix = ib.Load3((n.ab+h.prim*3)*4); float3 b = float3(1-h.bary.x-h.bary.y, h.bary); Ecke e0 = ecke(vb, ix.x, n.form), e1 = ecke(vb, ix.y, n.form), e2 = ecke(vb, ix.z, n.form);
    float3 po = e0.p*b.x+e1.p*b.y+e2.p*b.z, no = normalize(e0.n*b.x+e1.n*b.y+e2.n*b.z+1e-7), ng = cross(e1.p-e0.p, e2.p-e0.p); float2 uv = e0.uv*b.x+e1.uv*b.y+e2.uv*b.z; float3 vc = e0.c*b.x+e1.c*b.y+e2.c*b.z; uint m = e0.m; float3x3 R = (float3x3)h.M;
    { float se = dot(ng, e0.n+e1.n+e2.n) < 0 ? -1 : 1; float3 a0 = po-e0.p, a1 = po-e1.p, a2 = po-e2.p; float aus = dot(mul(R, ng*se), d) > 0 ? -1 : 1; a0 -= e0.n*min(0, dot(a0, e0.n*aus))*aus; a1 -= e1.n*min(0, dot(a1, e1.n*aus))*aus; a2 -= e2.n*min(0, dot(a2, e2.n*aus))*aus; float3 v = (e0.p+a0)*b.x+(e1.p+a1)*b.y+(e2.p+a2)*b.z-po; float lv = length(v); v *= min(1, .02/max(lv, 1e-6)); o.Ps = o.P+mul(R, v); }
    ByteAddressBuffer I = ROH(iD); uint a = h.stueck*128; float3 pa = po; if (n.valt != 0) { ByteAddressBuffer va = ROH(n.valt); uint s = schritt(n.form); pa = asfloat(va.Load3(ix.x*s))*b.x+asfloat(va.Load3(ix.y*s))*b.y+asfloat(va.Load3(ix.z*s))*b.z; }
    row_major float3x4 Ma; Ma[0] = asfloat(I.Load4(a)); Ma[1] = asfloat(I.Load4(a+16)); Ma[2] = asfloat(I.Load4(a+32)); o.Pa = mul(Ma, float4(pa, 1)); float4 q1 = asfloat(I.Load4(a+48)), F = asfloat(I.Load4(a+64)), D = asfloat(I.Load4(a+80)), X = asfloat(I.Load4(a+96));
    float3 po0 = po, no0 = no; if (n.a != 0) { ByteAddressBuffer v0 = ROH(n.a); Ecke c0 = ecke(v0, ix.x, n.form), c1 = ecke(v0, ix.y, n.form), c2 = ecke(v0, ix.z, n.form); po0 = c0.p*b.x+c1.p*b.y+c2.p*b.z; no0 = normalize(c0.n*b.x+c1.n*b.y+c2.n*b.z+1e-7); }
    float4 s0 = asfloat(ROH(tStoff).Load4(m*80)), s1 = asfloat(ROH(tStoff).Load4(m*80+16)), s2 = asfloat(ROH(tStoff).Load4(m*80+32)), s3 = asfloat(ROH(tStoff).Load4(m*80+48)), s4 = asfloat(ROH(tStoff).Load4(m*80+64)); uint fl = uint(s2.y+.5);
    o.alb = s0.rgb; o.rau = s0.w; o.metall = s1.x; o.lack = s1.y; o.lackrau = max(s1.z, .03); o.samt = s1.w; o.spez = s2.x; o.alpha = s3.w; o.kl = uint(s4.x+.5); o.haut = s4.y;
    if ((fl & 4096) != 0) { if (F.x >= 0) o.alb = rgb24(F.x); } else if ((fl & 8192) != 0) { if (F.y >= 0) o.alb = rgb24(F.y); } else if ((fl & 16384) != 0 && F.z >= 0) o.alb = rgb24(F.z);
    float fu = weit/max(.12, abs(dot(normalize(mul(R, no)), d)))*.5;
    if ((fl & 2048) != 0) { uint tx = (fl & 32768) != 0 ? tIris : uint(X.z); if (tx != 0) { uint tb, th, ml; B2(tx).GetDimensions(0, tb, th, ml); float2 tg = float2(tb, th); float2 du = abs(e1.uv-e0.uv)+abs(e2.uv-e0.uv); float ds = length(e1.p-e0.p)+length(e2.p-e0.p); float4 t = B2(tx).SampleLevel(sW, uv, max(0, log2(max(fu, 1e-6)*max(du.x*tg.x, du.y*tg.y)/max(ds, 1e-6)*1.4))); o.alb *= t.rgb; o.alpha *= (fl & 65536) != 0 ? 1 : t.a; } }
    if ((fl & 1024) != 0) o.alb *= vc;
    if ((fl & 524288) != 0) { o.durch = 0; }
    if ((fl & 262144) != 0) { float2 q = frac(uv)-.5, g = frac(uv*2)-.5; float l = length(g), w = length(q); float2 z = floor(frac(uv)*2); float gr = z.x == z.y ? smoothstep(.15, .125, l)*smoothstep(.065, .09, l) : smoothstep(.07, .05, l); float mi = max(smoothstep(.045, .032, w), smoothstep(.03, .018, min(length(frac(uv+float2(.5, 0))-.5), length(frac(uv+float2(0, .5))-.5)))); o.alb = lerp(float3(.376, .005, .010), float3(.896, .823, .687), max(gr, mi)); }
    if ((fl & 4) != 0 && X.x > .5) { float2 q = float2(atan2(po0.x, po0.z)*.42, po0.y)*7.5, z = floor(q), f = frac(q)-.5; float r = h21(z); f += (h22(z+3)-.5)*.35; float w = atan2(f.y, f.x)+r*6.3, l = length(f)/(.30+.09*cos(w*5)); float3 g = lerp(float3(.55, .02, .03), float3(.60, .06, .02), saturate(po0.y)); float bl = abs(sin(q.x*2.1+sin(q.y*3)*1.3)); g = lerp(g, float3(.02, .16, .08), smoothstep(.85, .95, bl)*.8); float3 c = r < .5 ? float3(.85, .80, .70) : r < .75 ? float3(.90, .55, .04) : float3(.85, .25, .35); g = lerp(g, c, smoothstep(1, .92, l)); o.alb = lerp(g, float3(.85, .55, .05), smoothstep(.28, .22, l)); }
    o.leucht = o.alb*s2.w*2; if ((fl & 512) != 0) o.leucht *= .15+1.6*step(.5, frac(uZeit*1.7+step(0, po.z)*.5))*step(.35, frac(uZeit*8.5));
    feinheit(o, po0, no0, fu, uv, no0); if (n.a != 0) { float3 dn = no0-normalize(ecke(ROH(n.a), ix.x, n.form).n*b.x+ecke(ROH(n.a), ix.y, n.form).n*b.y+ecke(ROH(n.a), ix.z, n.form).n*b.z+1e-7); no = normalize(no+dn); } else no = no0;
    if (X.y > 0 && o.kl >= 4 && o.kl <= 7) { o.alb *= lerp(1, o.kl == 6 ? .92 : .55, X.y); o.rau = lerp(o.rau, .14, X.y); }
    // Dellen und Russ
    float de = X.w; if (D.w > .01) { float3 q = po-D.xyz; q.y *= .8; float df = sq(max(0, 1-dot(q, q)/1.7)); de = max(de, df*D.w); no = normalize(no+(h33(floor(po*9))-.5)*df*D.w*.5); } if (de > .02) { float n1 = fbm3(po*float3(3, 40, 5), 3), n2 = fbm3(po*8, 3); o.alb = lerp(o.alb, lerp(.30, .085, n2), smoothstep(.8-de*.6, .95-de*.6, n1*.8+n2*.35)*min(1, de*2)); o.lack *= 1-de; } if (q1.z > .01) { float ru = q1.z*smoothstep(0, .6, fbm3(po*2.5, 4)+q1.z*.5); o.alb *= 1-.93*ru; o.rau = lerp(o.rau, .95, ru); o.lack *= 1-ru; o.leucht *= 1-q1.z; }
    o.zwei = (fl & 16) != 0; o.N = normalize(mul(R, no)); o.Ng = normalize(mul(R, ng)); if (dot(o.Ng, mul(R, e0.n+e1.n+e2.n)) < 0) o.Ng = -o.Ng; if (dot(o.Ng, d) > 0) { o.Ng = -o.Ng; o.N = -o.N; } float nv = dot(o.N, o.V); if (nv < .01) o.N = normalize(o.N+o.V*(.011-nv));
    if (o.P.y < .10 && o.P.y > -.02 && o.haut < .5) { float na = smoothstep(.10, .0, o.P.y-hoehe(o.P.xz, .05)); o.rau = lerp(o.rau, min(o.rau, .08), na); o.alb *= 1-.18*na; }
    o.leucht *= 1; return o;
}
