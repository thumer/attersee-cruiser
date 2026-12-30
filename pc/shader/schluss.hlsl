#include "gemein.hlsli"
// Kamera: Belichtung messen, Ueberstrahlung, Filmkurve, Koernung. uK[0]: Ziel, Quelle, Ueberstrahlung, Mess-Puffer
[numthreads(1, 1, 1)] void messen()
{
    Texture2D<float4> Q = ResourceDescriptorHeap[uK[0].y]; float s = 0, w = 0, am = 0; [loop] for (int y = 0; y < 40; y++) [loop] for (int x = 0; x < 64; x++) { float2 u = (float2(x, y)+.5)/float2(64, 40); float g = exp(-dot((u-float2(.5, .55))*float2(1.6, 1.9), (u-float2(.5, .55))*float2(1.6, 1.9))*1.6)+.12; float l = hell(Q.SampleLevel(sK, u, 0).rgb)/uBel; l = clamp(l, 1e-4, 1e3); s += g*log2(l); am += g*l; w += g; }
    RWByteAddressBuffer A = ResourceDescriptorHeap[uK[0].w]; float z = s/w; z += .8*max(0, log2(am/w)-z-1.7)*smoothstep(-6.5, -4, z); /* Sonnenflecken im dunklen Wald: auf die Lichter ruecksicht nehmen */ float a = asfloat(A.Load(0)); a = uK[1].x != 0 ? z : lerp(a, z, 1-exp(-uDt*1.7)); A.Store(0, asuint(a));
}
[numthreads(8, 8, 1)] void runter(uint2 p : SV_DispatchThreadID)
{
    float2 g = asfloat(uK[1].xy), u = (p+.5)*g; Texture2D<float4> Q = ResourceDescriptorHeap[uK[0].y]; float2 e = g*.5; float3 c = 0; float w = 0; [unroll] for (int i = 0; i < 9; i++) { float2 o = float2(i%3-1, i/3-1); float3 q = Q.SampleLevel(sK, u+o*e, 0).rgb; float k = (o.x == 0 ? 2 : 1)*(o.y == 0 ? 2 : 1); if (uK[1].z != 0) { q = min(q, 40); k /= 1+hell(q)*.35; } c += q*k; w += k; } setze(uK[0].x, p, float4(c/w, 1));
}
[numthreads(8, 8, 1)] void rauf(uint2 p : SV_DispatchThreadID)
{
    float2 g = asfloat(uK[1].xy), u = (p+.5)*g; Texture2D<float4> Q = ResourceDescriptorHeap[uK[0].y], K = ResourceDescriptorHeap[uK[0].z]; float2 e = asfloat(uK[2].xy); float3 c = 0; [unroll] for (int i = 0; i < 9; i++) { float2 o = float2(i%3-1, i/3-1); c += Q.SampleLevel(sK, u+o*e, 0).rgb*(o.x == 0 ? 2 : 1)*(o.y == 0 ? 2 : 1)/16; } setze(uK[0].x, p, float4(lerp(K.SampleLevel(sK, u, 0).rgb, c, asfloat(uK[1].z)), 1));
}
// AgX (Troy Sobotka), Naeherung nach Benjamin Wrensch
float3 agx(float3 v) { const float3x3 M = float3x3(.842479062253094, .0784335999999992, .0792237451477643, .0423282422610123, .878468636469772, .0791661274605434, .0423756549057051, .0784336, .879142973793104); v = mul(M, v); v = clamp(log2(max(v, 1e-10)), -12.47393, 4.026069); v = (v+12.47393)/16.5; float3 x2 = v*v, x4 = x2*x2; return 15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232; }
float3 agxZ(float3 v) { const float3x3 M = float3x3(1.19687900512017, -.0980208811401368, -.0990297440797205, -.0528968517574562, 1.15190312990417, -.0989611768448433, -.0529716355144438, -.0980434501171241, 1.15107367264116); return mul(M, v); }
[numthreads(8, 8, 1)] void ende(uint2 p : SV_DispatchThreadID)
{
    float2 g = asfloat(uK[1].xy); if (any(p >= uint2(g))) return; float2 u = (p+.5)/g; Texture2D<float4> Q = ResourceDescriptorHeap[uK[0].y]; float3 c = Q.Load(int3(p, 0)).rgb;
    if (uUnter > .5) { float2 v = u+float2(sin(u.y*18+uZeit*1.7), cos(u.x*15+uZeit*1.3))*.0028; c = Q.SampleLevel(sK, v, 0).rgb; }
    else if (uRegen > .03) { float2 v = u*float2(g.x/g.y, 1)*7; float2 off = 0; for (int k = 0; k < 2; k++) { float2 i = floor(v), f = frac(v)-.5; float3 z = h33(float3(i, k)); float al = frac(uZeit*.09*(.5+z.z)+z.z); if (z.x < uRegen*.30) { float2 d = f-(z.yz-.5)*.6; float r = .10*(1-al)+.02, l = length(d); if (l < r) off += d/r*.022*(1-al); } v = v*1.6+5.2; } if (any(off != 0)) c = Q.SampleLevel(sK, u-off*3, 0).rgb*.97; }
    if (uRegen > .02 && uUnter < .5) { // fallende Tropfen: drei Entfernungen, leicht schraeg im Wind
        float2 q = u*float2(g.x/g.y, 1); float R = 0; for (int i = 1; i < 5; i++) { float2 v = (q+float2(q.y*(.06+uWind*.10), 0)+i*.37)*float2(26*i, 1.7*i); v.y -= uZeit*(7.5+i*1.2)-h21(float2(floor(v.x), i))*9; float2 id = floor(v), f = frac(v)-.5; float3 z = h33(float3(id, i)); float br = .030+.012*i; R += step(1-uRegen*.62, z.x)*smoothstep(br, 0, abs(f.x+(z.y-.5)*.7))*smoothstep(.5, .15, abs(f.y))*(.5+.5*z.z)/sqrt(i); }
        float3 h = Q.SampleLevel(sK, float2(u.x, u.y*.4), 0).rgb*.5+Q.SampleLevel(sK, float2(.5, .15), 0).rgb*.5; c = lerp(c, h*1.05, saturate(R*.30)); }
    { float3 n = (Q.Load(int3(p+int2(1, 0), 0)).rgb+Q.Load(int3(p-int2(1, 0), 0)).rgb+Q.Load(int3(p+int2(0, 1), 0)).rgb+Q.Load(int3(p-int2(0, 1), 0)).rgb)*.25; float3 d = c-n; float l = hell(c)+.02; c = max(c+clamp(d, -l*.35, l*.35)*.22, 0); }
    c = lerp(c, B2(uK[0].z).SampleLevel(sK, u, 0).rgb, .045); float m = asfloat(ROH(uK[0].w).Load(0)); float ev = exp2(-(m*.86)-1.78-1.55*smoothstep(-1.2, -7.5, m))/uBel*asfloat(uK[1].z); c *= ev; float2 q = u-.5; c *= 1-dot(q, q)*.32;
    // Kennlinie wie bei einer Kamera: kraeftige Mitten, weiche Lichter, Farbe laeuft oben aus
    c *= 1.18; float3 k1 = mul(float3x3(.59719, .35458, .04823, .07600, .90834, .01566, .02840, .13383, .83777), c); k1 = (k1*(k1+.0245786)-.000090537)/(k1*(.983729*k1+.4329510)+.238081); k1 = mul(float3x3(1.60475, -.53108, -.07367, -.10208, 1.10813, -.00605, -.00327, -.07276, 1.07602), k1); c = saturate(k1); float l = hell(c); c = saturate(l+(c-l)*1.05); c = select(c <= .0031308, c*12.92, 1.055*pow(max(c, 1e-5), 1/2.4)-.055); l = hell(c);
    if (uUnter > .5) c *= float3(.86, 1, 1.02); saat(p, uBildNr); float ko = (zuf()+zuf()-1)*(.010+.012*(1-l)); c += ko*.8+(zuf()-.5)/255; setze(uK[0].x, p, float4(saturate(c), 1));
}
