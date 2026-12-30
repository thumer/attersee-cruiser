#include "gemein.hlsli"
// Wellen: Seegangsspektrum in drei Kacheln und die Bugwelle des eigenen Boots (gleiche Rechnung wie im Spielkern), beides per FFT
cbuffer Bug : register(b0) { uint4 k0, k1; float4 bA, bB, bC, bD; float4 bE; uint4 kF; }
#define ZIEL k0.x
#define QU k0.y
#define NN k0.z
#define SCH k0.w
float2 cm(float2 a, float2 b) { return float2(a.x*b.x-a.y*b.y, a.x*b.y+a.y*b.x); } float2 ex(float w) { return float2(cos(w), sin(w)); }
static const float LK[3] = { 61, 11.3, 2.37 };
float B(float k, float wi) { float kp = 2*PI/2.2, w = sqrt(k/kp), sg = w < 1 ? .07 : .09, J = pow(2.2, exp(-sq(w-1)/(2*sg*sg))); return (.0100*exp(-1.25*sq(kp/k))*J*pow(1+sq(k/7.5), -.80)+.0003*exp(-.5*sq(log(k/250)/.75)))*exp(-sq(k/1300)); }
float2 gau(float4 r) { return float2(sqrt(-2*log(max(r.x, 1e-9)))*cos(2*PI*r.y), sqrt(-2*log(max(r.z, 1e-9)))*cos(2*PI*r.w)); }
/// Startspektrum: xy = h0(k), zw = konj(h0(-k))
float2 h0(int2 n, uint c, uint N) { float L = LK[c]; float2 K = float2(n)*2*PI/L; float k = length(K); if (k < 1e-6 || k > PI*N/L*.9) return 0; float kp = 2*PI/2.2, th = atan2(K.y, K.x)-1.9, s = clamp(7*pow(k/kp, -.45), 1.3, 9), D = pow(abs(cos(th*.5)), 2*s)+.06; float nrm = .06*2*PI+2*sqrt(PI)*sqrt(1/(s+.25)); D /= nrm; float P = B(k, 0)/pow(k, 4)*D, lo = c ? 2*PI/LK[c]*5 : 0, hi = c < 2 ? 2*PI/LK[c+1]*5 : 1e9; float w = c ? saturate((k/lo-.8)/.4) : 1; w *= saturate((1.2-k/hi)/.4); uint2 m = uint2(n+int2(4096, 4096)); saat(m, c*77+5); float4 r = float4(zuf(), zuf(), zuf(), zuf()); return gau(r)*sqrt(.5*P*w)*2*PI/L; }
int2 wz(uint2 p, uint N) { return int2(p)-int2(select(p >= N/2, N, 0u)); }
[numthreads(8, 8, 1)] void start(uint3 p : SV_DispatchThreadID) { int2 n = wz(p.xy, NN); RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL]; float2 a = h0(n, p.z, NN), b = h0(-n, p.z, NN); Z[p] = float4(a, b.x, -b.y); }
[numthreads(8, 8, 1)] void lauf(uint3 p : SV_DispatchThreadID)
{
    int2 n = wz(p.xy, NN); float2 K = float2(n)*2*PI/LK[p.z]; float k = length(K); float4 z = B2A(QU).Load(int4(p, 0)); float w = fmod(sqrt(9.81*k+7.3e-5*k*k*k)*uZeit, 2*PI); float2 h = (cm(z.xy, ex(-w))+cm(z.zw, ex(w)))/sqrt(2.)*1.0; float2 hx = float2(-h.y, h.x)*K.x, hy = float2(-h.y, h.x)*K.y; RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL]; Z[p] = float4(h.x-hx.y, h.y+hx.x, hy);
}
#ifndef GN
#define GN 512
#endif
groupshared float4 g[GN];
[numthreads(GN, 1, 1)] void fft(uint3 id : SV_GroupID, uint i : SV_GroupIndex)
{
    RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL]; uint lg = firstbithigh(uint(GN)), r = reversebits(i) >> (32-lg); bool hor = SCH == 0; g[i] = Z[hor ? uint3(r, id.x, id.y) : uint3(id.x, r, id.y)]; GroupMemoryBarrierWithGroupSync();
    [unroll] for (uint s = 1; s < uint(GN); s <<= 1) { if (i < GN/2) { uint a = (i/s)*2*s+i%s, b = a+s; float2 w = ex(PI*float(i%s)/float(s)); float4 x = g[a], y = g[b]; y = float4(cm(w, y.xy), cm(w, y.zw)); g[a] = x+y; g[b] = x-y; } GroupMemoryBarrierWithGroupSync(); }
    Z[hor ? uint3(i, id.x, id.y) : uint3(id.x, i, id.y)] = g[i];
}
[numthreads(8, 8, 1)] void raus(uint3 p : SV_DispatchThreadID) { RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL]; float4 a = B2A(QU).Load(int4(p, 0)); Z[p] = float4(a.xyz, dot(a.yz, a.yz)); }
[numthreads(8, 8, 1)] void mip(uint3 p : SV_DispatchThreadID) { RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL], Q = ResourceDescriptorHeap[QU]; uint2 q = p.xy*2; Z[p] = (Q[uint3(q, p.z)]+Q[uint3(q+uint2(1, 0), p.z)]+Q[uint3(q+uint2(0, 1), p.z)]+Q[uint3(q+1, p.z)])*.25; }
// ---------- Bugwelle: bA = L, dt, mu, -; bB = dO, bug; bC = heck, vor; bD = prop, gischt, tempo, neu
float4 q7(uint i) { return asfloat(ROH(k1.x).Load4(i*16)); }
[numthreads(8, 8, 1)] void bschritt(uint2 p : SV_DispatchThreadID)
{
    float L = bA.x, dt = bA.y; float2 K = float2(wz(p, NN))*2*PI/L; float kk = dot(K, K), a = sqrt(kk); RWTexture2DArray<float4> Z = ResourceDescriptorHeap[ZIEL], F = ResourceDescriptorHeap[k1.y]; if (kk < 1e-9) { Z[uint3(p, 0)] = 0; F[uint3(p, 0)] = 0; return; } float4 s = bD.w > .5 ? 0 : Z[uint3(p, 0)]; float w = sqrt(9.81*a+7.3e-5*a*kk); float2 e = ex(dot(K, bB.xy)), h = cm(s.xy, e), v = cm(s.zw, e), P = 0, P2 = 0;
    for (uint i = 0; i < 7; i++) { float4 q = q7(i); float g2 = kk*q.w*q.w*.5; if (g2 > 24) continue; float2 x = q.z*2*PI*q.w*q.w/(L*L)*exp(-g2)*ex(-dot(K, q.xy)); P += x; }
    float2 y = h+P; float c = cos(w*dt), S = sin(w*dt); float2 g3 = y*c+v/w*S, v2 = -y*w*S+v*c; float d = exp(-(bA.z+.00035*kk)*dt); float4 n = float4((g3-P)*d, v2*d); Z[uint3(p, 0)] = n; h = n.xy+.92*P; float2 hx = float2(-h.y, h.x)*K.x, hy = float2(-h.y, h.x)*K.y; F[uint3(p, 0)] = float4(h.x-hx.y, h.y+hx.x, hy);
}
[numthreads(8, 8, 1)] void braus(uint2 p : SV_DispatchThreadID) { RWTexture2DArray<float4> F = ResourceDescriptorHeap[QU]; float2 u = (p+.5)/NN, d = min(u, 1-u); float r = smoothstep(0, .1, min(d.x, d.y)); float4 a = F[uint3(p, 0)]; setze(ZIEL, p, float4(a.xyz*r, dot(a.yz, a.yz)*r)); }
float seg(float2 p, float2 a, float2 b) { float2 q = p-a, d = b-a; return length(q-d*saturate(dot(q, d)/dot(d, d))); }
[numthreads(8, 8, 1)] void bschaum(uint2 px : SV_DispatchThreadID)
{
    float L = bA.x, dt = bA.y, e = 1./NN; float2 u0 = (px+.5)*e, u = u0+bB.xy/L; Texture2D<float4> T = ResourceDescriptorHeap[QU]; float4 s = T.SampleLevel(sK, u, 0), n = (T.SampleLevel(sK, u+float2(e, 0), 0)+T.SampleLevel(sK, u-float2(e, 0), 0)+T.SampleLevel(sK, u+float2(0, e), 0)+T.SampleLevel(sK, u-float2(0, e), 0))*.25; s = lerp(s, n, clamp(dt*1.5, 0, .5)); if (any(u < 0) || any(u > 1) || bD.w > .5) s = 0; float2 p = u0*L, bug = bB.zw, heck = bC.xy, vor = bC.zw, nor = float2(-vor.y, vor.x); s.x *= exp(-dt*.50); s.y *= exp(-dt*.12);
    if (length(p-heck) < 9) { float ra = rau2(p*5+uZeit*3), h = smoothstep(.75, .15, length(p-heck)); s.x += h*bD.x*dt*3.6*(1+bD.z*.26)*(.4+1.2*ra); s.y += h*bD.x*dt*3*(1+bD.z*.12); float2 m = lerp(heck, bug, .62); float se = min(seg(p, bug, m+nor*.95), seg(p, bug, m-nor*.95)); s.x += smoothstep(.34, .06, se)*bD.y*dt*3.2*(1+bD.z*.10)*(.4+1.2*ra); float s2 = min(seg(p, m+nor, heck+nor*1.15), seg(p, m-nor, heck-nor*1.15)); s.x += smoothstep(.30, .05, s2)*bD.y*dt*1.3*(1+bD.z*.14)*(.4+1.2*ra); } setze(ZIEL, px, float4(min(s.xy, 1.3), 0, 1));
}
