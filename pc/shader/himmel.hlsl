#include "gemein.hlsli"
#include "himmel.hlsli"
// uK[0].x Ziel, y Durchlass-LUT, z Mehrfachstreuung, w Lauf
#define LUTT uK[0].y
#define LUTM uK[0].z
float2 lutUv(float h, float mu) { float H = sqrt(RO*RO-RB*RB), r = RB+h, rho = sqrt(max(0, r*r-RB*RB)), dis = r*r*(mu*mu-1)+RO*RO, d = max(0, -r*mu+sqrt(max(0, dis))), dmin = RO-r, dmax = rho+H; return float2((d-dmin)/(dmax-dmin), rho/H); }
float3 durch(float h, float mu) { return B2(LUTT).SampleLevel(sK, lutUv(h, mu), 0).rgb; }
[numthreads(8, 8, 1)] void durchlass(uint2 p : SV_DispatchThreadID)
{
    float2 g = float2(256, 64), uv = (p+.5)/g; float H = sqrt(RO*RO-RB*RB), rho = H*uv.y, r = sqrt(rho*rho+RB*RB), dmin = RO-r, dmax = rho+H, d = dmin+uv.x*(dmax-dmin), mu = d == 0 ? 1 : clamp((H*H-rho*rho-d*d)/(2*r*d), -1, 1); float3 od = 0; for (int i = 0; i < 64; i++) { float t = (i+.5)*d/64, h = sqrt(r*r+t*t+2*r*mu*t)-RB; float3 a, e; float m; luft(h, uHaze.x, a, m, e); od += e*d/64; } setze(uK[0].x, p, float4(exp(-od), 1));
}
[numthreads(8, 8, 1)] void mehrfach(uint2 p : SV_DispatchThreadID)
{
    float2 uv = (p+.5)/32; float mu = uv.x*2-1, h = uv.y*(RO-RB)*.999+.01; float3 o = float3(0, RB+h, 0), S = float3(sqrt(1-mu*mu), mu, 0), L = 0, F = 0;
    for (int i = 0; i < 64; i++) { float2 q = float2((i%8+.5)/8, (i/8+.5)/8); float c = 1-2*q.x, s = sqrt(1-c*c), a = q.y*2*PI; float3 d = float3(cos(a)*s, c, sin(a)*s); float tb = kugel(o, d, RB), t = tb > 0 ? tb : kugel(o, d, RO); float3 T = 1; const int N = 20; for (int k = 0; k < N; k++) { float3 x = o+d*(k+.5)*t/N; float r = length(x), hh = r-RB; float3 R, e; float m; luft(hh, uHaze.x, R, m, e); float3 sT = exp(-e*t/N), sun = durch(hh, dot(x, S)/r)*(kugel(x, S, RB) > 0 ? 0 : 1), si = (1-sT)/max(e, 1e-7); L += T*(R+m)*sun*si/(4*PI)/64; F += T*(R+m)*si/64; T *= sT; } if (tb > 0) { float3 x = o+d*tb; L += T*durch(0, dot(normalize(x), S))*saturate(dot(normalize(x), S))*.2*IPI/64; } }
    setze(uK[0].x, p, float4(L/(1-F)*4*PI/(4*PI), 1));
}
// ---------- Rauschfelder fuer Wolken: r = Perlin-Worley, g,b,a = Worley
float wor(float3 p, float n) { float3 i = floor(p*n), f = p*n-i; float m = 1; for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) { float3 g = float3(x, y, z), q = i+g; q -= floor(q/n)*n; float3 d = g+h33(q+n*7.1)-f; m = min(m, dot(d, d)); } return 1-sqrt(m); }
float3 gr3(float3 i, float n) { i -= floor(i/n)*n; return normalize(h33(i+n*3.3)*2-1+1e-4); }
float per(float3 p, float n) { float3 q = p*n, i = floor(q), f = q-i, u = f*f*f*(f*(f*6-15)+10); float r = 0; [unroll] for (int k = 0; k < 8; k++) { float3 g = float3(k & 1, (k >> 1) & 1, k >> 2), w = lerp(1-u, u, g); r += w.x*w.y*w.z*dot(gr3(i+g, n), f-g); } return r; }
[numthreads(4, 4, 4)] void rausch(uint3 p : SV_DispatchThreadID)
{
    float N = asfloat(uK[1].x); float3 q = (p+.5)/N; RWTexture3D<float4> Z = ResourceDescriptorHeap[uK[0].x];
    if (N > 64) { float pf = 0, a = 1, s = 0; float n = 4; for (int i = 0; i < 6; i++) { pf += a*per(q, n); s += a; a *= .55; n *= 2; } pf = saturate(pf/s*1.7+.5); float w = wor(q, 6)*.625+wor(q, 12)*.25+wor(q, 24)*.125; Z[p] = float4(saturate((pf-(w-1))/(1-(w-1))*1.0), wor(q, 8)*.625+wor(q, 16)*.25+wor(q, 32)*.125, wor(q, 16)*.625+wor(q, 32)*.25+wor(q, 64)*.125, pf); }
    else Z[p] = float4(wor(q, 3)*.625+wor(q, 6)*.25+wor(q, 12)*.125, wor(q, 6)*.625+wor(q, 12)*.25+wor(q, 24)*.125, wor(q, 12), 1);
}
// ---------- Wolken
static const float UN = 1.55, OB = 4.1; // km ueber dem See
float rem(float x, float a, float b, float c, float d) { return c+(x-a)/(b-a)*(d-c); }
float decke(float2 x) { float n = fbm2(x*.115+3.7, 5)*1.08, m = fbm2(x*.031+17, 3); float be = uWolke; return saturate((n*.75+m*.45)-(.92-be*.42)); }
float dichte(float3 p, bool fein, out float ho)
{
    ho = saturate((p.y-UN)/(OB-UN)); float2 x = p.xz+float2(uZeit*.0045, uZeit*.0015); float c = decke(x); if (c <= .001) return 0; float st = saturate(uWolke-1), top = lerp(saturate(.22+c*1.9), .55, st); if (ho > top) return 0; float hh = ho/top;
    float4 r = B3(tRausch3).SampleLevel(sW, float3(x.x, p.y*1.15, x.y)/5.2, 0); float form = smoothstep(0, .10, hh)*smoothstep(1, .35, hh); float k = saturate(c*2.6+st*.4); float b = saturate(rem(r.x*form, 1-k*.80, 1, 0, 1)); if (b <= 0) return 0;
    if (fein) { float3 q = float3(x.x, p.y, x.y); float4 f = B3(tRauschF).SampleLevel(sW, q/.62+float3(0, -uZeit*.003, 0), 0), f2 = B3(tRauschF).SampleLevel(sW, q/.171, 0); float w = f.x*.5+f.y*.25+f2.x*.25; w = lerp(1-w, w, saturate(hh*4)); b = saturate(rem(b, w*.42*(1-b*.55), 1, 0, 1)); }
    return b*lerp(.6, 1.15, hh)*lerp(1, .55, st);
}
[numthreads(8, 8, 1)] void schattenkarte(uint2 p : SV_DispatchThreadID)
{
    float2 q = ((p+.5)/512)*32.768; q -= step(16.384, q)*32.768; q += uC.xz*1e-3-frac(uC.xz*1e-3/32.768+.5)*32.768+16.384; float2 w = ((p+.5)/512)*32.768; w = w+floor((uC.xz*1e-3-w)/32.768+.5)*32.768; float3 o = float3(w.x, 2, w.y); float s = 0; float3 d = uSonne/max(uSonne.y, .08); [loop] for (int i = 0; i < 16; i++) { float y = UN+(i+.5)*(OB-UN)/16, h; s += dichte(o+d*(y-2), false, h)*(OB-UN)/16*length(d); } setze(uK[0].x, p, lerp(.12, 1, exp(-s*9)));
}
float3 sonneBei(float h, float3 x) { float mu = dot(normalize(float3(0, RB+h, 0)+float3(x.x, 0, x.z)), uSonne), tief = -sqrt(1-sq(RB/(RB+h))); return durch(h, max(mu, tief+.0015))*smoothstep(tief-.006, tief+.006, mu); } // unter dem Horizont liegt der Erdschatten
[numthreads(8, 8, 1)] void karte(uint2 p : SV_DispatchThreadID)
{
    p.y += uK[1].x; float2 g = asfloat(uK[1].yz), uv = (p+.5)/g; float3 d = karteD(uv); saat(p, uBildNr); float3 o = float3(0, RB+.47+.002, 0), S = uSonne; float c = dot(d, S); float3 E0 = 20*float3(1, .98, .94);
    // Wolkenschicht auf der gekruemmten Erde
    float t0 = kugel(o, d, RB+.47+UN), t1 = kugel(o, d, RB+.47+OB); float3 W = 0; float Tw = 1, tm = 0, tw = 0; float3 amb = max(shIrr(float3(0, 1, 0)), .0005)*IPI, ambU = amb*.35+uSonneE*saturate(uSonne.y)*.035;
    if (t0 > 0 && t1 > t0 && t0 < 75 && uWolke > .02) {
        int N = int(lerp(150, 64, smoothstep(.02, .5, d.y))); float ds = (min(t1, t0+14)-t0)/N, t = t0+ds*zuf(); float ph0 = lerp(hg(c, .82), hg(c, -.18), .34), ph1 = lerp(hg(c, .55), hg(c, -.1), .4), ph2 = 1/(4*PI);
        [loop] for (int i = 0; i < N && Tw > .012; i++, t += ds) {
            float3 x = o+d*t; float h = length(x)-RB-.47, ho; float3 P = float3(x.x+uC.x*1e-3, h, x.z+uC.z*1e-3); float de = dichte(P, true, ho); if (de < .003) continue; float se = 0, l = .035; float3 y = P; [loop] for (int k = 0; k < 7; k++) { y += S*l*.5; float hq; se += dichte(y, k < 3, hq)*l; y += S*l*.5; l *= 1.75; }
            float sig = 26, od = se*sig; float3 sun = E0*sonneBei(h+.47, x); float3 li = sun*(ph0*exp(-od)+.55*ph1*exp(-od*.38)+.36*ph2*exp(-od*.12))*(1-.55*exp(-de*7)*(1-saturate(c*.5+.5))); li += lerp(ambU, amb*1.25, saturate(ho*1.5))*.72*(.35+.65*exp(-de*2.2)); float Ts = exp(-de*sig*ds); W += Tw*li*(1-Ts); tm += t*Tw*(1-Ts); tw += Tw*(1-Ts); Tw *= Ts; }
    }
    float ci = 0; { float tc = kugel(o, d, RB+9.5); float3 x = o+d*tc; float2 q = (x.xz+uC.xz*1e-3)*.045+uZeit*.0002; float w = fbm2(q*float2(1, 2.4)+fbm2(q*2.1, 4)*1.7, 6), dk = fbm2(q*.37+5, 3); ci = saturate((w-.46)*2.4)*smoothstep(.34, .70, dk)*.42*smoothstep(.0, .5, uWolke)*smoothstep(0, .12, d.y); float3 sun = E0*sonneBei(9.5, x); float pc = lerp(hg(c, .75), 1/(4*PI), .5); W += Tw*ci*(sun*pc*1.15+amb*.5); }
    float Tc = Tw*(1-ci), tq = tw > 0 ? tm/tw : 1e5;
    // Luft davor und dahinter
    float tb = kugel(o, d, RB), te = tb > 0 ? tb : kugel(o, d, RO); float3 L = 0, T = 1, TW = 1; const int M = 48; float tv = 0; bool hinter = false; for (int i = 0; i < M; i++) { float a = sq((i+1.)/M)*te, dt = a-tv, tt = tv+dt*.5; if (!hinter && a > tq) { TW = T; hinter = true; } tv = a; float3 x = o+d*tt; float r = length(x), h = max(0, r-RB); float3 R, e; float m; luft(h, uHaze.x, R, m, e); float3 sT = exp(-e*dt), si = (1-sT)/max(e, 1e-7); float mu = dot(x, S)/r; float3 sun = durch(h, mu)*(kugel(x, S, RB) > 0 ? 0 : 1), ms = B2(LUTM).SampleLevel(sK, float2(mu*.5+.5, h/(RO-RB)), 0).rgb; L += (hinter ? Tc : 1)*T*(sun*(R*phR(c)+m*phM(c))+(R+m)*ms)*si*E0*lerp(1, .55, saturate(uWolke-1)); T *= sT; }
    if (!hinter) TW = T; L += W*TW; float st = saturate(uWolke-1); if (st > 0) { float3 grau = hell(amb)*float3(.93, .98, 1.05); L = lerp(L, max(L*.7, grau*lerp(.85, 1.15, fbm2(uv*float2(24, 10), 4)))*.9, st*.55*(1-Tc*.4)); }
    L += float3(.0010, .0014, .0026)*(1-.6*saturate(uWolke-.8))*uNacht*Tc; setze(uK[0].x, p, float4(max(L, 0), Tc*hell(T)));
}
[numthreads(8, 8, 1)] void mipmap(uint2 p : SV_DispatchThreadID) { setze(uK[0].x, p, B2(uK[0].y).SampleLevel(sW, (p+.5)*float2(asfloat(uK[1].x), asfloat(uK[1].y)), uK[0].z)); }
/// Kugelflaechen-Koeffizienten des Himmels, Bodenhaelfte aus Boden- und Wasserrueckstrahlung geschaetzt
[numthreads(1, 1, 1)] void kugelf()
{
    float3 s[9]; for (int k = 0; k < 9; k++) s[k] = 0; const int X = 64, Y = 32; float w = 0; float3 unten = 0; float wu = 0; [loop] for (int y = 0; y < Y/2; y++) [loop] for (int x = 0; x < X; x++) { float el = (y+.5)/Y*PI, a = (x+.5)/X*2*PI, dw = cos(el)*2*PI*PI/(X*Y); float3 d = float3(sin(a)*cos(el), sin(el), -cos(a)*cos(el)), c = min(himmelK(d, 5).rgb, 60);
        float b[9] = { .282095, .488603*d.y, .488603*d.z, .488603*d.x, 1.092548*d.x*d.y, 1.092548*d.y*d.z, .315392*(3*d.z*d.z-1), 1.092548*d.x*d.z, .546274*(d.x*d.x-d.y*d.y) }; for (int k = 0; k < 9; k++) s[k] += c*b[k]*dw; unten += c*d.y*dw; }
    float3 bo = (unten*IPI+uSonneE*saturate(uSonne.y)*IPI)*float3(.055, .085, .075); for (int y2 = 0; y2 < Y/2; y2++) for (int x2 = 0; x2 < X; x2++) { float el = -(y2+.5)/Y*PI, a = (x2+.5)/X*2*PI, dw = cos(el)*2*PI*PI/(X*Y); float3 d = float3(sin(a)*cos(el), sin(el), -cos(a)*cos(el)); float b[9] = { .282095, .488603*d.y, .488603*d.z, .488603*d.x, 1.092548*d.x*d.y, 1.092548*d.y*d.z, .315392*(3*d.z*d.z-1), 1.092548*d.x*d.z, .546274*(d.x*d.x-d.y*d.y) }; for (int k = 0; k < 9; k++) s[k] += bo*b[k]*dw; }
    RWByteAddressBuffer A = ResourceDescriptorHeap[uK[0].x]; for (int k3 = 0; k3 < 9; k3++) A.Store4(k3*16, asuint(float4(s[k3], 0)));
}
