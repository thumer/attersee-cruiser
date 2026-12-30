#include "gemein.hlsli"
#include "himmel.hlsli"
// Effekte nach dem Entrauschen: Feuer, Rauch, Funken, Spritzer, Gischt, Zielsaeule; dazu Kielwasser der anderen Boote als Schaumkarte
// uK[0]: Daten, Tiefe, Art, Schritt   uK[1]: Zielgroesse, -, -   uK[2..5]: frei
struct R { float4 p : SV_Position; float2 q : TEXCOORD0; nointerpolation float4 a : TEXCOORD1; nointerpolation float4 b : TEXCOORD2; float3 P : TEXCOORD3; };
static const float2 ECK[6] = { float2(-1, 1), float2(-1, -1), float2(1, 1), float2(1, 1), float2(-1, -1), float2(1, -1) };
float4 lage(float3 P) { return mul(uVP, float4(P-float3(0, uC.y, 0), 1)); }
float3 sonnig() { return uSonneE*IPI; }
float3 rundum() { return shIrr(float3(0, 1, 0))*IPI; }
/// weiches Verdecken: vier Tiefenwerte gewichtet, sonst zeigt Rauch hinter einer Person die groben Rechenpunkte
float frei(float2 pix, float w, float weich) { Texture2D<float4> T = B2(uK[0].y); float2 u = pix/asfloat(uK[1].xy), gr; T.GetDimensions(gr.x, gr.y); float2 q = u*gr-.5, f = frac(q); f = f*f*(3-2*f); int2 b = int2(floor(q)); float4 d; for (int i = 0; i < 4; i++) { float t = T.Load(int3(clamp(b+int2(i & 1, i >> 1), 0, int2(gr)-1), 0)).r; d[i] = saturate(((t > 1e-7 ? .1/t : 1e6)-w)/weich); } return lerp(lerp(d.x, d.y, f.x), lerp(d.z, d.w, f.x), f.y); }
float ferne(float2 pix) { float d = B2(uK[0].y).SampleLevel(sP, pix/asfloat(uK[1].xy), 0).r; return d > 1e-7 ? .1/d : 1e6; }

R teilV(uint v : SV_VertexID, uint n : SV_InstanceID)
{
    R o = (R)0; ByteAddressBuffer D = ROH(uK[0].x); uint k = n*48; float4 A = asfloat(D.Load4(k)), B = asfloat(D.Load4(k+16)), C = asfloat(D.Load4(k+32)); float2 q = ECK[v]; o.q = q; o.a = B; o.b = C; float3 P = A.xyz; float z = dot(P-float3(0, uC.y, 0), -uV[2].xyz); float s, c; sincos(B.z, s, c); float2 r = float2(q.x*c-q.y*s, q.x*s+q.y*c);
    if (B.x > 1.5 && B.x < 2.5) { float2 w = float2(dot(uV[0].xyz, C.xyz), dot(uV[1].xyz, C.xyz)); float l = length(w); w = l > .01 ? w/l : float2(0, 1); r = w*q.y*(1+l*.6)+float2(-w.y, w.x)*q.x; }
    float nah = smoothstep(.6, 2.2+A.w*1.6, z); if (nah < .01) { o.p = float4(2, 2, 2, 1); return o; } P += (uV[0].xyz*r.x+uV[1].xyz*r.y)*A.w; o.P = P; o.p = lage(P); o.a.z = nah; o.b.w = C.w; return o;
}
float4 teilP(R i) : SV_Target
{
    float t = i.a.y, st = i.a.w, l = dot(i.q, i.q), z = i.b.w*31.7; int a = int(i.a.x+.5); if (l > 1 && a < 3) discard; float2 q = i.q; float w = i.p.w, weich = a == 0 || a == 1 || a == 4 || a == 5 ? .5 : .02; float k = frei(i.p.xy, w, weich); if (k <= 0) discard; k *= i.a.z;
    float3 licht = sonnig()*wolkenschatten(i.P), um = rundum(); float4 c = 0;
    if (a == 0) { float2 u = q*1.6; u.y -= t*2.7; float2 v = float2(fbm2(u*1.1+z, 3), fbm2(u*1.3-z, 3))-.5; float n1 = fbm2(u*1.5+v*1.4+z, 4), n2 = fbm2(u*4.1+v*2-float2(0, t*3)+z*2, 3), f = (1-l)*1.35+n1*1.5+n2*.8-1.3; f *= smoothstep(0, .10, t)*(1-t); f = saturate(f*1.7); float3 g = lerp(float3(1, .09, .006), float3(1, .27, .025), smoothstep(.08, .42, f)); g = lerp(g, float3(1, .62, .17), smoothstep(.55, 1, f)); float s = smoothstep(.05, .35, f); float dk = smoothstep(.25, .75, n2+(n1-.5)*.8); c = float4(g*s*(.35+f*f*4.2)*lerp(.35, 1.15, dk)*st*2.1, s*.82); }
    else if (a == 1) { float2 u = q*1.5; float2 v = float2(fbm2(u*.9+z+float2(0, -t*.7), 3), fbm2(u*1.1-z, 3))-.5; float2 U = u+v*1.5; float n1 = fbm2(U*1.3+z+float2(0, -t*.6), 5), d = saturate((1-l)*1.5+n1*2.1-1.55); float2 sl = float2(dot(uV[0].xyz, uSonne), dot(uV[1].xyz, uSonne)); float n2 = fbm2((U+sl*.22)*1.3+z+float2(0, -t*.6), 4), schatten = exp(-max((1-dot(q+sl*.3, q+sl*.3))*1.2+n2*2.1-1.4, 0)*1.5); d *= smoothstep(0, .08, t)*pow(1-t, 1.15)*st; float3 g = i.b.x*(um*1.1+licht*(.15+1.1*schatten)); c = float4(g*d, d); }
    else if (a == 2) { float s = (1-abs(q.x))*smoothstep(1, .2, abs(q.y))*(1-t); c = float4(float3(1, .5, .12)*s*40*st, 0); }
    else if (a == 3) { if (abs(q.x) > .35+.4*frac(z) || abs(q.y) > .9) discard; float3 g = lerp(float3(.25, .11, .05), .05, step(.6, frac(z*3.1)))*(licht*.7+um+.02); c = float4(g, 1)*smoothstep(1, .85, t); }
    else if (a == 4) { float n1 = fbm2(q*1.9+z, 3), n2 = fbm2(q*8.7+z*2.3, 3), kn = smoothstep(.58, .74, fbm2(q*21+z*3, 2)); float d = saturate(1-l)*(smoothstep(.42, .72, n2*.8+n1*.35)*.8+kn*.9+.20*n1)*(1-t)*(1-t*.4)*st; d = saturate(d); float vor = pow(saturate(dot(normalize(i.P-float3(0, uC.y, 0)), uSonne)), 6); float3 g = licht*(.75+3*vor)+um*.9; c = float4(g*d, d)*.8; }
    else if (a == 5) { float d = sq(max(0, 1-l))*sq(1-t); c = float4(float3(1, .62, .25)*d*22*st, 0); }
    else if (a == 6) { if (abs(q.x) > .95 || abs(q.y) > .5) discard; float r = max(abs(q.x)/.95, abs(q.y)/.5); float3 g = lerp(float3(.10, .32, .10), float3(.45, .62, .35), step(.86, r)+smoothstep(.30, .24, length(q*float2(1, 1.2)))); c = float4(g*(licht*.7+um+.05), 1)*smoothstep(1, .8, t); }
    else { if (abs(q.x) > .5) discard; float3 g = .5+.5*cos(6.283*(frac(z)+float3(0, .33, .67))); c = float4(g*(licht*.8+um+.1), 1)*smoothstep(1, .85, t); }
    return c*k;
}
// Gischt: einzelne Tropfen, in Flugrichtung gestreckt
R gischtV(uint v : SV_VertexID, uint n : SV_InstanceID)
{
    R o = (R)0; ByteAddressBuffer D = ROH(uK[0].x); uint k = n*28; float4 A = asfloat(D.Load4(k)); float3 w3 = asfloat(D.Load3(k+16)); float2 q = ECK[v]; o.q = q; float il = A.w, s = frac(A.x*37+w3.y*11); float2 r = float2(dot(uV[0].xyz, w3), dot(uV[1].xyz, w3)); float L = length(r); r = L > .01 ? r/L : float2(1, 0); float z = max(dot(A.xyz-float3(0, uC.y, 0), -uV[2].xyz), .1), w = lerp(.002, .010, s*s*s)*(.6+il*.6), kl = min(1, w/(z*uPix*.7)); w = max(w, z*uPix*.7); float l = w+L*.0032; float2 d = r*q.x*l+float2(-r.y, r.x)*q.y*w; o.a = min(1, il*3)*lerp(.8, .35, s*s)*kl; float3 P = A.xyz+uV[0].xyz*d.x+uV[1].xyz*d.y; o.P = P; o.p = lage(P); return o;
}
float4 gischtP(R i) : SV_Target { float d = 1-dot(i.q, i.q); if (d <= 0 || ferne(i.p.xy) < i.p.w) discard; float vor = pow(saturate(dot(normalize(i.P-float3(0, uC.y, 0)), uSonne)), 8); float3 g = sonnig()*(.55+5*vor)+rundum()*.85; float a = saturate(i.a.x*d*1.2); return float4(g*a, a); }
// Lichtsaeule am Ziel: uK[2] = Ort, Weite
R saeuleV(uint v : SV_VertexID) { R o = (R)0; float4 O = asfloat(uK[2]); uint s = v/6, k = v%6; float h = k == 1 || k == 2 || k == 4 ? 60 : 0, w = (s+(k == 0 || k == 1 || k == 3 ? 0. : 1.))/28.*6.2831853; float3 P = O.xyz+float3(sin(w)*3*O.w, h, cos(w)*3*O.w)+float3(0, uC.y, 0); o.P = P; o.a.x = 0; o.q = float2(0, h); o.p = lage(P); return o; }
float4 saeuleP(R i) : SV_Target { float k = saturate((ferne(i.p.xy)-i.p.w)/.4), a = pow(1-i.q.y/60, 2.5)*(.55+.45*sin(i.q.y*1.4-uZeit*4)); return float4(float3(1, .72, .10)*a*k*2/max(uBel, .15), 0); }
// Kielwasser von oben in die Schaumkarte: uK[2] = Ursprung relativ, 1/Kante
R spurV(uint v : SV_VertexID) { R o = (R)0; ByteAddressBuffer D = ROH(uK[0].x), I = ROH(uK[0].y); uint k = I.Load(v*4)*20; float3 P = asfloat(D.Load3(k)); o.q = asfloat(D.Load2(k+12)); float2 f = (P.xz-asfloat(uK[2].xy))*asfloat(uK[2].z); o.P = P; o.p = float4(f.x*2-1, 1-f.y*2, .5, 1); return o; }
float4 spurP(R i) : SV_Target { float a = abs(i.q.x*2-1), rand = smoothstep(.50, .86, a)*smoothstep(1, .90, a), mitte = smoothstep(.45, 0, a); float d = (rand*.8+mitte*.95*(1-i.q.y*.5))*pow(1-i.q.y, 1.3)*smoothstep(0, .02, i.q.y+.01); return saturate(d*.9); }
