#include "gemein.hlsli"
// Skelett: uK[0] = Ziel, Quelle, Knochen, Anzahl
[numthreads(64, 1, 1)] void haut(uint i : SV_DispatchThreadID)
{
    if (i >= uK[0].w) return; ByteAddressBuffer Q = ROH(uK[0].y), K = ROH(uK[0].z); RWByteAddressBuffer Z = ResourceDescriptorHeap[uK[0].x]; uint a = i*40; float3 p = asfloat(Q.Load3(a)); uint2 q = Q.Load2(a+12); float3 n = float3(int(q.x << 16) >> 16, int(q.x) >> 16, int(q.y << 16) >> 16)/32767.; uint j = Q.Load(a+20), w = Q.Load(a+24); float4 r0 = 0, r1 = 0, r2 = 0;
    for (uint k = 0; k < 4; k++) { uint b = ((j >> (k*8)) & 255)*48; float g = ((w >> (k*8)) & 255)/255.; r0 += asfloat(K.Load4(b))*g; r1 += asfloat(K.Load4(b+16))*g; r2 += asfloat(K.Load4(b+32))*g; } float4 h = float4(p, 1); float3 P = float3(dot(r0, h), dot(r1, h), dot(r2, h)), N = normalize(float3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n))); int3 m = int3(round(N*32767));
    Z.Store3(a, asuint(P)); Z.Store2(a+12, uint2((m.x & 0xffff) | (m.y << 16), (m.z & 0xffff) | (q.y & 0xffff0000))); Z.Store4(a+20, Q.Load4(a+20)); Z.Store(a+36, Q.Load(a+36));
}
/// Badegaeste: Dual-Quaternionen, dazu Atem. uK[1] = erste Ecke, Knochen ab Byte, Atem ab Byte
[numthreads(64, 1, 1)] void gast(uint i : SV_DispatchThreadID)
{
    if (i >= uK[0].w) return; i += uK[1].x; ByteAddressBuffer Q = ROH(uK[0].y), K = ROH(uK[0].z); RWByteAddressBuffer Z = ResourceDescriptorHeap[uK[0].x]; uint a = i*40; float3 p = asfloat(Q.Load3(a)); uint2 q = Q.Load2(a+12); float3 n = float3(int(q.x << 16) >> 16, int(q.x) >> 16, int(q.y << 16) >> 16)/32767.; uint j = Q.Load(a+20), w = Q.Load(a+24); p += n*asfloat(Q.Load(a+32))*asfloat(K.Load(uK[1].z)); float4 r = 0, d = 0;
    for (uint k = 0; k < 4; k++) { uint b = uK[1].y+((j >> (k*8)) & 255)*32; float g = ((w >> (k*8)) & 255)/255.; r += asfloat(K.Load4(b))*g; d += asfloat(K.Load4(b+16))*g; } float l = 1/length(r); r *= l; d *= l; float3 P = p+2*cross(r.xyz, cross(r.xyz, p)+r.w*p)+2*(r.w*d.xyz-d.w*r.xyz+cross(r.xyz, d.xyz)), N = normalize(n+2*cross(r.xyz, cross(r.xyz, n)+r.w*n)); int3 m = int3(round(N*32767));
    Z.Store3(a, asuint(P)); Z.Store2(a+12, uint2((m.x & 0xffff) | (m.y << 16), (m.z & 0xffff) | (q.y & 0xffff0000))); Z.Store4(a+20, Q.Load4(a+20)); Z.Store(a+36, Q.Load(a+36));
}
/// Dellen im eigenen Rumpf: Knotenmatrix und Stoesse stehen im Puffer uK[0].z
[numthreads(64, 1, 1)] void delle(uint i : SV_DispatchThreadID)
{
    if (i >= uK[0].w) return; i += uK[1].x; ByteAddressBuffer Q = ROH(uK[0].y), K = ROH(uK[0].z); RWByteAddressBuffer Z = ResourceDescriptorHeap[uK[0].x]; uint a = i*20; float3 p0 = asfloat(Q.Load3(a)); float4 h = float4(p0, 1); uint o = uK[1].z; float4 c0 = asfloat(K.Load4(o)), c1 = asfloat(K.Load4(o+16)), c2 = asfloat(K.Load4(o+32)), c3 = asfloat(K.Load4(o+48)); float3 p = c0.xyz*h.x+c1.xyz*h.y+c2.xyz*h.z+c3.xyz, v = 0;
    for (uint k = 0; k < uK[1].y; k++) { float4 D = asfloat(K.Load4(k*32)), R = asfloat(K.Load4(k*32+16)); float3 q = p-D.xyz; q.y *= 1.35; float d = length(q)/D.w; if (d < 1) { float f = sq(1-d*d), w = sin(p.x*7+p.y*9)*sin(p.z*8+p.y*5); v += R.xyz*f*(1+.35*w); } } float3x3 M = float3x3(c0.xyz, c1.xyz, c2.xyz); float s = max(dot(c0.xyz, c0.xyz), 1e-6); Z.Store3(a, asuint(p0+mul(M, v)/s)); Z.Store2(a+12, Q.Load2(a+12));
}
