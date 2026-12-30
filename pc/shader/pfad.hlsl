#include "gemein.hlsli"
#include "himmel.hlsli"
#include "wasser.hlsli"
#include "stoffe.hlsli"
// Ausgaben: uK[0] = Farbe, Albedo, Glanzalbedo, Normale+Rauheit; uK[1] = Tiefe, Bewegung, Glanzweite, -
#define M_DICHT 1
#define M_GLAS 2
#define M_RUMPF 4
#define M_MENSCH 8
#define M_FERN 16
#define ALLE 0xFD
float D_(float a, float nh) { float a2 = a*a, d = nh*nh*(a2-1)+1; return a2/(PI*d*d); } float V_(float a, float nl, float nv) { float a2 = a*a; return .5/max(nl*sqrt(a2+(1-a2)*nv*nv)+nv*sqrt(a2+(1-a2)*nl*nl), 1e-6); }
float3 F_(float3 f0, float c) { return f0+(1-f0)*pow(saturate(1-c), 5); } float2 dfg(float r, float nv) { float4 a = r*float4(-1, -.0275, -.572, .022)+float4(1, .0425, 1.04, -.04); float b = min(a.x*a.x, exp2(-9.28*nv))*a.x+a.y; return float2(-1.04, 1.04)*b+a.zw; }
float3 ggx(float3 N, float3 V, float a, float2 u) { float3 t, b; basis(N, t, b); float3 v = normalize(float3(dot(V, t)*a, dot(V, b)*a, dot(V, N))); float p = 2*PI*u.x, z = (1-u.y)*(1+v.z)-v.z, s = sqrt(saturate(1-z*z)); float3 c = float3(s*cos(p), s*sin(p), z)+v; float3 h = normalize(float3(c.xy*a, max(c.z, 1e-5))); return normalize(t*h.x+b*h.y+N*h.z); }
float3 f0von(Ob o) { return lerp(.04*o.spez, o.alb, o.metall); }
/// Licht der Sonne aus Richtung L auf die Oberflaeche (ohne Schatten)
float3 bsdf(Ob o, float3 L)
{
    float nl = dot(o.N, L); float3 dif = o.alb*(1-o.metall); if (nl <= 0 && o.haut < .5) return any(o.lichtdurch > 0) ? o.lichtdurch*IPI*-nl : 0; float3 H = normalize(L+o.V); float nv = max(dot(o.N, o.V), 1e-3), nh = saturate(dot(o.N, H)), vh = saturate(dot(o.V, H)), n = max(nl, 0); float a = sqrt(sq(o.rau*o.rau)+2e-5*4); float3 f = F_(f0von(o), vh);
    float3 dn = o.haut > .5 && o.kl == 6 ? sq(saturate((nl+float3(.20, .11, .08))/(1+float3(.20, .11, .08))))*.35+saturate((nl+float3(.10, .04, .02))/(1+float3(.10, .04, .02)))*.65 : n; float fd = .5+2*vh*vh*o.rau; float bu = lerp(1, (1+(fd-1)*pow(1-n, 5))*(1+(fd-1)*pow(1-nv, 5)), .8); float3 c = dif*IPI*bu*dn*(1-f)+f*D_(a, nh)*V_(a, n, nv)*n;
    if (o.samt > 0) { float i = 1/max(o.samt*o.samt, .01), s = max(1-nh*nh, .008); c += (2+i)*pow(s, i*.5)*.5*IPI/(4*max(n+nv-n*nv, .02))*n*.10*(.3+.7*dif/max(hell(dif), .02)*hell(dif)); }
    if (o.lack > 0) { float g = saturate(dot(o.N, L)); float Fc = (.04+.96*pow(1-vh, 5))*o.lack, al = sqrt(sq(o.lackrau*o.lackrau)+2e-5*4); c = c*(1-Fc)+Fc*D_(al, nh)*V_(al, g, nv)*g; }
    return c;
}
float3 sonnenstrahl() { return kegel(uSonne, zuf2(), .0047); }
/// direktes Licht: Sonne (mit Halbschatten), Lichtflecken vom Wasser, Feuer
float3 direkt(Ob o, bool genau)
{
    float3 L = sonnenstrahl(), L0 = L; float3 s = 0; float3 P = o.Ps+o.Ng*(.0006+o.weit*.3)+o.V*.0004; bool hin = dot(o.Ng, L0) < 0 && dot(o.N, L0) <= 0; 
    if (uSonneE.g > 1e-4) {
        float3 f = bsdf(o, L); float tn = .0005; if (o.haut > .5 && o.kl == 6) { tn = .001+.021*smoothstep(.30, -.02, dot(o.N, L)); float3 t, b; basis(o.N, t, b); float2 u = zuf2(); P += (t*cos(u.x*6.28)+b*sin(u.x*6.28))*.0035*-log(max(u.y, .02))*.5+o.N*(.001+.0045*smoothstep(.35, 0, dot(o.N, L))); } // Abstand am Schattenrand: die Dreiecke werfen dort keine Zacken
        if (any(f > 0)) { float3 q = o.P+o.Ng*(dot(o.Ng, L) < 0 ? -.004 : 0); if (frei(any(o.lichtdurch > 0) || hin ? q+L*.012 : P, L, tn, 30000, ALLE, 255)) s += f*uSonneE*wolkenschatten(o.P); }
        // Sonne, vom See zurueckgeworfen: tanzende Lichter an Bordwand und Ufermauern
        if (genau && o.P.y < 3.2 && o.P.y > .01 && uSonne.y > .05) { float3 R = float3(L.x, -L.y, L.z); float nl = dot(o.N, R); if (nl > 0) { float w = o.P.y/max(L.y, .05); float3 Q = o.P+R*w; if (w < 14 && frei(P, R, .002, w*.985, ALLE, 255) && frei(Q+float3(0, .02, 0), L, .01, 60, ALLE, 255)) { float2 e = float2(.02+w*.012, 0); float2 a = wellen(Q.xz-e.xy, e.x).s, b = wellen(Q.xz+e.xy, e.x).s, c = wellen(Q.xz-e.yx, e.x).s, g = wellen(Q.xz+e.yx, e.x).s; float k = 2*w/(2*e.x); float J = abs((1+(b.x-a.x)*k)*(1+(g.y-c.y)*k)-(b.y-a.y)*(g.x-c.x)*k*k); s += o.alb*(1-o.metall)*IPI*nl*uSonneE*fres(L.y, 1.33)*min(1/(J+.12), 7); } } }
    }
    if (uFeuer.w > 0) { float3 q = uFeuer.xyz+(h33(float3(zuf(), zuf(), 1))-.5)*.8-o.P; float d = length(q); q /= d; float3 f = bsdf(o, q); if (d < 60 && any(f > 0) && frei(P, q, .001, d-.5, ALLE, 255)) s += f*float3(1, .30, .06)*uFeuer.w*28/(d*d+.4); }
    if (uNacht > .05 && uMond.w > 0) { float3 f = bsdf(o, uMond.xyz); if (any(f > 0) && frei(P, uMond.xyz, .001, 30000, ALLE, 255)) s += f*uMond.w*float3(.75, .85, 1); }
    return s;
}
bool imBoot(float3 P) { return !frei(P+float3(0, .012, 0), float3(0, -1, 0), 0, 1.6, M_RUMPF, 0); }
/// Wasser als zweiter Treffer: Spiegelung des Himmels, Sonnenglanz, Eigenfarbe
float3 seeFern(float3 P, float3 d, float fuss) { See w = wellen(P.xz, fuss); float3 N = normalize(float3(-w.s.x, 1, -w.s.y)); float c = max(dot(N, -d), .03); float3 R = reflect(d, N); R.y = abs(R.y); float F = fres(c, 1.33); float a2 = w.rest+.0004; float3 H = normalize(uSonne-d); float t2 = (1-H.y*H.y)/(H.y*H.y); float3 Hn = float3(dot(H, float3(1, 0, 0)), H.y, H.z); float2 sl = -Hn.xz/max(Hn.y, .05)-w.s; float g = exp(-dot(sl, sl)/a2)/(PI*a2*sq(sq(max(H.y, .1))))*fres(saturate(dot(H, uSonne)), 1.33)/(4*max(c, .05)); float3 k = lerp(wasserFarbe(), himmelK(normalize(R), 2).rgb, F)+min(g, 60)*uSonneE*wolkenschatten(P); return lerp(k, (uSonneE*uSonne.y+shIrr(float3(0, 1, 0)))*IPI*.8, w.schaum < .02 ? 0 : smoothstep(1.02-w.schaum*.95, 1.30-w.schaum*.80, fbm2((P.xz+uC.xz-floor(uC.xz/256)*256)*2.3, 4)*1.35)); }
/// Strahldichte entlang eines gestreuten Strahls (bis zu zwei weitere Treffer)
float3 strahlung(float3 o, float3 d, float weit, float oeff, bool glanz, out float weite)
{
    float3 L = 0, W = 1; weite = 1e4; [loop] for (int b = 0; b < 2; b++) {
        float tm = 30000, tw = -1; if (d.y < -1e-4 && o.y > 0) { tw = -o.y/d.y; if (tw > 9000) tw = -1; } Treffer h = triff(o, d, .0008, tw > 0 ? tw : tm, ALLE, 255); float f = weit+oeff*(h.t > 0 ? h.t : 0);
        if (h.t < 0) { if (b == 0) weite = tw > 0 ? tw : 1e4; if (tw > 0) { float3 P = o+d*tw; float3 st, T = dunst(o, d, tw, st); L += W*(st+T*seeFern(P, d, max(.006, (weit+oeff*tw)*(glanz && b == 0 ? 1 : 3)))); } else L += W*min(himmelK(d, glanz && b == 0 ? 0 : 3).rgb, 60); return L; }
        if (b == 0) weite = h.t; Ob q = oberflaeche(h, o, d, f, glanz && b == 0 ? 0 : 1); if (h.t > 60) { float3 st, T = dunst(o, d, h.t, st); L += W*st; W *= T; } if (!(glanz && b == 0)) { q.rau = max(q.rau, .5); q.lack = 0; } L += W*(q.leucht+direkt(q, false)); float3 al = q.alb*(1-q.metall)+f0von(q)*q.metall; W *= al; if (b == 0) { float p = clamp(max(W.x, max(W.y, W.z))*2.2, .12, 1); if (zuf() >= p) return L; W /= p; } if (b == 1) { L += W*shIrr(q.N)*IPI*.5; return L; } if (any(q.lichtdurch > 0) && zuf() < .4) { d = kosinus(-q.N, zuf2()); o = q.P-q.Ng*.004; } else { d = kosinus(q.N, zuf2()); if (dot(d, q.Ng) < 0) d = reflect(d, q.Ng); o = q.P+q.Ng*(.001+f*.3); } weit = f; oeff = .35; glanz = false; }
    return L;
}
struct Ast { float3 o, d, W; float weit, oeff; bool nass, sp; }; // sp: im Wasser gespiegelt, Feinstruktur ist dort nicht zu sehen
[numthreads(8, 8, 1)] void main(uint2 p : SV_DispatchThreadID)
{
    if (any(p >= uint2(uGr))) return; saat(p, uBildNr); float2 q = ((p+.5+uJit)/uGr*2-1)*float2(1, -1); float3 d0 = normalize(mul(float3(q.x*uTan.x, q.y*uTan.y, -1), (float3x3)uV)), oo = float3(0, uC.y, 0);
    float3 L = 0; float3 gA = 0, gS = 0, gN = -d0; float gR = 1, gT = 1e6, gW = 0; float2 gM = 0; float3 gPa = 0; bool erst = true;
    float3 Ls = 0; uint pz = max(uK[1].w, 1); bool imW = uC.y < hoehe(float2(0, 0), .05);
    [loop] for (uint pr = 0; pr < pz; pr++) { L = 0; erst = true; gW = 0;
    Ast s[3]; int n = 1; s[0].o = oo; s[0].d = d0; s[0].W = 1; s[0].weit = 0; s[0].oeff = uPix; s[0].nass = imW; s[0].sp = false; int runde = 0; float tGes = 0;
    [loop] while (n > 0 && runde++ < 7) {
        Ast a = s[--n]; bool haupt = erst; float tS = !haupt && (a.nass ? a.d.y <= 0 : a.d.y >= 0) ? -1 : seeSchnitt(a.o, a.d, a.oeff, 30000); if (tS > 0 && tS < .002) tS = -1; Treffer h = triff(a.o, a.d, .0005, tS > 0 ? tS : a.nass ? 60 : 30000, 255, 255); if (haupt) [loop] for (uint lu = 0; lu < 12 && h.t > 0 && blattluecke(h, a.weit+a.oeff*h.t); lu++) h = triff(a.o, a.d, h.t+.0002, tS > 0 ? tS : a.nass ? 60 : 30000, 255, 255); float t = h.t > 0 ? h.t : tS; float f = a.weit+a.oeff*max(t, 0);
        // Wasserraum: Schwaechung und Streulicht, ein Schattenstrahl irgendwo auf dem Weg
        if (a.nass) { float te = t > 0 ? t : 60; float3 ex = WA+WS; float sig = ex.g; float u = zuf(), x = -log(1-u*(1-exp(-sig*te)))/sig; float pdf = sig*exp(-sig*x)/(1-exp(-sig*te)); float3 X = a.o+a.d*x; float ti = max(hoehe(X.xz, .1)-X.y, 0); float3 Lw = refract(-uSonne, float3(0, 1, 0), 1/1.33); float wg = ti/max(-Lw.y, .3); float si = frei(X, -Lw, .001, 40, ALLE, 0) ? 1 : 0; float ka = ti < 6 ? kaustik(X.xz-Lw.xz*wg, wg) : 1; float3 E = uSonneE*wolkenschatten(X)*(1-fres(max(uSonne.y, .02), 1.33))*exp(-ex*wg)*si*lerp(1, ka, .75); float co = dot(a.d, -Lw); float ph = lerp(1/(4*PI), hg(co, .6), .35); L += a.W*WS*exp(-ex*x)/pdf*(E*ph+shIrr(float3(0, 1, 0))*exp(-ex*ti*1.25)*(si*.35+.65)*.115)*1.12; a.W *= exp(-ex*te); if (t < 0) { if (haupt) { erst = false; gT = 60; gPa = a.o+a.d*60; } continue; } }
        else if (t > 25 || t < 0) { if (t > 0) { float3 st, T = dunst(a.o, a.d, t, st); L += a.W*st; a.W *= T; } }
        if (t < 0) { float4 k = himmelK(a.d, 0); float3 c = k.rgb; if (a.d.y < 0) c *= 1; float cs = dot(a.d, uSonne); if (cs > .99998 && a.d.y > -.01) c += uSonneE/6.8e-5*.02*k.w; else if (cs > .9999) c += 0; if (uNacht > .02) { float3 g = floor(a.d*260); float r = h31(g); float3 z = (g+.5+(h33(g)-.5)*.6)/260; float st = smoothstep(.0016, .0003, length(normalize(z)-a.d))*step(.982, r); c += st*uNacht*k.w*.05*sq(h31(g+7)); if (uMond.w > 0) { float m = dot(a.d, uMond.xyz); c += smoothstep(.999988, .999991, m)*uNacht*k.w*.5*(.75+.4*fbm3(a.d*900, 3)); } } L += a.W*c; if (haupt) { erst = false; gA = 0; gS = 0; gPa = oo+a.d*20000; gT = 20000; gR = 1; } continue; }
        float3 P = a.o+a.d*t;
        if (h.t < 0) { // Wasseroberflaeche
            if (!a.nass && t < 500 && imBoot(P)) { a.o = P+a.d*.002; a.weit = f; Treffer g = triff(a.o, a.d, .0005, 40, ALLE, 0); if (g.t > 0) { s[n].o = a.o; s[n].d = a.d; s[n].W = a.W; s[n].weit = f; s[n].oeff = a.oeff; s[n].nass = false; s[n].sp = a.sp; Ob b = oberflaeche(g, a.o, a.d, f); L += a.W*(b.leucht+direkt(b, false)+b.alb*shIrr(b.N)*IPI*.35); if (haupt) { erst = false; gA = b.alb; gN = b.N; gR = b.rau; gT = t+g.t; gPa = b.Pa; } } continue; }
            float fw = f/max(abs(a.d.y), .06); fw = lerp(f, fw, .5); See w = wellen(P.xz, fw); float3 N = normalize(float3(-w.s.x, 1, -w.s.y)); float2 mg = float2(sqrt(-2*log(max(zuf(), 1e-5))), 2*PI*zuf()); float2 ms = float2(cos(mg.y), sin(mg.y))*mg.x*sqrt(w.rest*.5); float3 Nm = normalize(float3(-w.s.x-ms.x, 1, -w.s.y-ms.y)); float3 V = -a.d; if (a.nass) { N = -N; Nm = -Nm; } if (dot(Nm, V) < .02) Nm = normalize(Nm+V*(.02-dot(Nm, V))*1.6); float c = max(dot(Nm, V), .01), F = fres(c, a.nass ? 1/1.33 : 1.33);
            float sch = 0, relief = .5, dichte = 0; if (!a.nass) { float2 X = P.xz+uC.xz-floor(uC.xz/256)*256; if (w.schaum > .01) { float2 ve = (float2(fbm2(X*1.9+uZeit*.1, 3), fbm2(X.yx*1.9-uZeit*.1, 3))-.45)*.9; float2 Y = X+ve; float r1 = fbm2(Y*3.1, 5), z = fbm2(X*.9, 3); float ne = 1-abs(2*fbm2(Y*5.3+3, 4)-.95)*1.6, n2_ = 1-abs(2*fbm2(Y*13+uZeit*.1, 3)-.9)*1.5; float di = saturate(w.schaum*(.45+.75*z)); float mu = r1*.55+ne*.35+n2_*.22; relief = mu; sch = smoothstep(1.02-di*1.0, 1.24-di*.86, mu+.10)*smoothstep(.02, .2, w.schaum); float fein = fbm2(X*46, 2); sch *= lerp(1, smoothstep(.12, .5, fein+di*.3), smoothstep(.02, .004, fw)); sch = lerp(sch, di*.62, smoothstep(.10, .5, fw)); dichte = di; } if (uWind > .65) { float kr = smoothstep(.12, .34, w.h)*smoothstep(.08, .32, length(w.s)); sch = max(sch, kr*smoothstep(.45, .75, fbm2(X*3+uZeit*.1, 5))*(uWind-.6)*1.7); } float dT = 9; if (t < 250) { Treffer g = triff(P+float3(0, .001, 0), float3(0, -1, 0), 0, .5, 0, 255); if (g.t > 0) { float sa = smoothstep(.05+.03*sin(X.x*1.3+X.y*1.7+uZeit*1.4), .0, g.t); sch = max(sch, sa*smoothstep(.42, .7, fbm2(X*9+uZeit*.2, 4))*.55); } } }
            if (haupt) { erst = false; gN = N; gT = t; gR = clamp(sqrt(sqrt(w.rest*2)), .02, .6); gPa = P+uCneu*float3(1, 0, 1); gS = lerp(fres(max(dot(N, V), .02), 1.33), .05, sch); }
            if (sch > .004) { Ob b = (Ob)0; b.P = P; b.V = V; { float2 X = P.xz+uC.xz-floor(uC.xz/256)*256; float e = .02; float h0 = fbm2(X*5.5+uZeit*.2, 4)+.5*fbm2(X*19, 3), hx = fbm2((X+float2(e, 0))*5.5+uZeit*.2, 4)+.5*fbm2((X+float2(e, 0))*19, 3), hz = fbm2((X+float2(0, e))*5.5+uZeit*.2, 4)+.5*fbm2((X+float2(0, e))*19, 3); b.N = normalize(N-float3(hx-h0, 0, hz-h0)/e*.22*(.4+dichte)); } b.Ng = float3(0, 1, 0); b.alb = lerp(float3(.26, .40, .41), float3(.74, .755, .76), smoothstep(.36, .86, relief)*saturate(.35+sch*.65)); b.Ps = P; b.rau = .8; b.spez = .5; b.weit = f; L += a.W*sch*(direkt(b, false)+b.alb*shIrr(b.N)*IPI*.85); if (haupt) gA = b.alb*sch; a.W *= 1-sch; }
            if (!a.nass && uSonneE.g > 1e-4) { float3 H = normalize(uSonne+V); if (H.y > .05) { float2 sl = -H.xz/H.y-w.s; float a2 = w.rest+.00007; float g = exp(-dot(sl, sl)/a2)/(PI*a2*sq(sq(H.y)))*fres(saturate(dot(H, uSonne)), 1.33)/(4*max(V.y, .06)); if (g > 1e-3 && frei(P+float3(0, .01, 0), uSonne, .001, 30000, ALLE, 255)) L += a.W*min(g, 400)*uSonneE*wolkenschatten(P); } }
            float3 wb = a.W*(1-F); float ei = a.nass ? 1.33 : 1/1.33; float3 T = refract(a.d, Nm, ei);
            if (F > .004 && n < 3) { float3 R = reflect(a.d, Nm); if (!a.nass) R.y = max(abs(R.y), .001); R = normalize(R); s[n].o = P+float3(0, a.nass ? -.002 : .002, 0); s[n].d = R; s[n].W = a.W*F; s[n].weit = f; s[n].oeff = a.oeff+(haupt ? .4*sqrt(w.rest) : .02); s[n].nass = a.nass; s[n].sp = !a.nass; n++; }
            if (haupt && !a.nass && F > .004) { gW = 0; }
            float wm = max(wb.x, max(wb.y, wb.z)), wp = clamp(wm*3, .3, 1); if (wp < 1) { if (zuf() < wp) wb /= wp; else wm = 0; }
            if (dot(T, T) > .5 && n < 3 && wm > .004) { if (!a.nass && t > 700) { float3 fa = wasserFarbe(); L += wb*fa; } else { float ka = w.blasen*.35*(1-sch); if (!a.nass && ka > .01) { L += wb*ka*(uSonneE*max(uSonne.y, 0)+shIrr(float3(0, 1, 0)))*float3(.30, .52, .50)*IPI*.75; wb *= 1-ka; } s[n].o = P+float3(0, a.nass ? .002 : -.002, 0); s[n].d = T; s[n].W = wb; s[n].weit = f; s[n].oeff = a.oeff*.8+.3*sqrt(w.rest)*.25; s[n].nass = !a.nass; s[n].sp = a.sp; n++; } }
            continue; }
        Ob o = oberflaeche(h, a.o, a.d, f, a.sp ? 2 : 0); float3 V = o.V;
        // Gestreutes Licht: hier nur vormerken, gerechnet wird es einmal am Ende der Runde
        float3 qo = 0, qd = 0, qW = 0; float qe = .3; bool qg = false, qh = false;
        if (o.alpha < .985 && n < 3) { // duenne Scheibe, Glas, Haarrand
            float F = o.zwei ? 0 : lerp(fres(max(dot(o.N, V), .01), 1.5)*1.7, 1, 0); F = saturate(F); float3 du = o.zwei ? 1-o.alpha : lerp(1, saturate(o.alb*2.2/max(max(o.alb.r, o.alb.g), max(o.alb.b, .02))), .35)*(1-o.alpha); if (!o.zwei && F > .003) { qo = o.P+o.Ng*.001; qd = reflect(a.d, o.N); qW = a.W*F; qe = a.oeff; qg = true; Ob b = o; b.alb = 0; b.rau = .06; b.metall = 0; b.lack = 0; b.spez = 1; L += a.W*direkt(b, false); } if (o.zwei) { L += a.W*o.alpha*(direkt(o, false)+o.alb*shIrr(o.N)*IPI*.7); } s[n] = a; s[n].o = o.P+a.d*.0008; s[n].W = a.W*du*(1-F); s[n].weit = f; n++; if (haupt && o.alpha > .8) { erst = false; gA = o.alb; gS = F; gN = o.N; gR = .05; gT = t; gPa = o.Pa; } } else {
        float3 lw = 1; if (a.nass) { float ti = max(hoehe(P.xz, .05)-P.y, 0); float3 Lw = refract(-uSonne, float3(0, 1, 0), 1/1.33); float wg = ti/max(-Lw.y, .3); lw = exp(-(WA+WS)*wg)*(1-fres(max(uSonne.y, .02), 1.33))*kaustik(P.xz-Lw.xz*wg, wg); o.rau = .9; o.lack = 0; o.spez *= .1; float3 am = shIrr(o.N)*exp(-(WA+WS)*ti*1.3)*.8; float nl = saturate(dot(o.N, -Lw)); float si = nl > 0 && frei(o.P+o.Ng*.002, -Lw, .001, 60, ALLE, 0) ? 1 : 0; float ao = frei(o.P+o.Ng*.003, kosinus(o.N, zuf2()), .002, 6, ALLE, 255) ? 1 : .15; L += a.W*o.alb*IPI*(uSonneE*wolkenschatten(P)*nl*si*lw+am*ao); if (haupt) { erst = false; gA = o.alb; gN = o.N; gT = t; gPa = o.Pa; } else if (runde == 2) gA = max(gA, a.W*o.alb); continue; }
        L += a.W*(o.leucht+direkt(o, haupt && t < 60)); float3 f0 = f0von(o); float nv = max(dot(o.N, V), .001); float2 ab = dfg(o.rau, nv); float3 Es = f0*ab.x+ab.y*saturate(max(f0.g*50, o.metall)); float Fc = o.lack*(.04+.96*pow(1-nv, 5)); float3 Ed = o.alb*(1-o.metall)*(1-Es);
        if (haupt) { erst = false; gA = Ed*(1-Fc); gS = Es*(1-Fc)+Fc; gN = o.N; gR = o.lack > .3 && hell(Ed) < .2 ? lerp(o.rau, o.lackrau, saturate(Fc*4+.5)) : o.rau; gT = t; gPa = o.Pa; }
        float ws = hell(Es)*(1-Fc), wd = hell(Ed)*(1-Fc), su = ws+wd+Fc+1e-6; float pc = Fc > 0 ? clamp(Fc/su, .15, .6) : 0, ps = max(ws/su, .08)*(1-pc), u = zuf(); if (wd < 1e-4) ps = 1-pc; float3 ur = o.Ps+o.Ng*(.0006+f*.3), W = a.W, r; if (haupt || runde < 4) {
            if (u < pc) { float3 H = ggx(o.N, V, sq(o.lackrau), zuf2()); r = reflect(-V, H); if (dot(r, o.Ng) <= 0) r = normalize(r-o.Ng*(dot(r, o.Ng)*1.02-.01)); qo = ur; qd = r; qW = W*Fc/pc; qe = a.oeff+o.lackrau*.1; qg = true; qh = haupt; }
            else if (u < pc+ps) { float al = max(sq(o.rau), .0009); float3 H = ggx(o.N, V, al, zuf2()); r = reflect(-V, H); if (dot(r, o.Ng) > 0) { float nl = max(dot(o.N, r), .001); float sv = sqrt(al*al+(1-al*al)*nv*nv); float3 g = F_(f0, saturate(dot(V, H)))*nl*(nv+sv)/max(nl*sv+nv*sqrt(al*al+(1-al*al)*nl*nl), 1e-5); qo = ur; qd = r; qW = W*(1-Fc)*min(g, 4)/ps; qe = a.oeff+al*.5; qg = o.rau < .35; qh = haupt; } }
            else { bool du = any(o.lichtdurch > 0) && zuf() < .5; if (du) { r = kosinus(-o.N, zuf2()); qo = o.P-o.Ng*.003; qd = r; qW = W*o.lichtdurch*2/(1-pc-ps); } else { r = kosinus(o.N, zuf2()); if (dot(r, o.Ng) < 0) r = reflect(r, o.Ng); qo = ur; qd = r; qW = W*Ed*(1-Fc)/(1-pc-ps)*(any(o.lichtdurch > 0) ? 2 : 1); } } } }
        float qm = max(qW.x, max(qW.y, qW.z)); if (qm > 0) { float p = haupt ? 1 : clamp(qm*3, .2, 1); if (p >= 1 || zuf() < p) { float w0; L += qW/p*strahlung(qo, qd, f, qe, qg, w0); if (qh) gW = w0; } }
    }
    if (any(isnan(L)) || any(isinf(L))) L = 0; L = min(L, 900); L *= uBel; float m = max(L.r, max(L.g, L.b)); if (m > 60) L *= 60/m; Ls += L; }
    L = Ls/pz;
    float4 cj = mul(uVP, float4(oo+d0*gT-oo, 1)); float4 ca = mul(uVPalt, float4(gPa-float3(0, uC.y-uCneu.y, 0), 1)); float2 n0 = (p+.5+uJit)/uGr, n1 = float2(ca.x/ca.w*.5+.5, .5-ca.y/ca.w*.5); gM = ca.w > 0 ? (n1-n0)*uGr : 0; float vz = gT*dot(d0, -float3(uV[2][0], uV[2][1], uV[2][2]));
    setze(uK[0].x, p, float4(L, 1)); setze(uK[0].y, p, float4(saturate(gA), 1)); setze(uK[0].z, p, float4(saturate(gS), 1)); setze(uK[0].w, p, float4(gN, gR)); setze(uK[1].x, p, .1/max(vz, .1)); setze(uK[1].y, p, float4(gM, 0, 0)); setze(uK[1].z, p, min(gW, 6e4));
}
