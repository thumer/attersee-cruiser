// Gemeinsames: Rahmendaten, Zufall, Geometrie holen, Strahlen
static const float PI = 3.14159265, IPI = .318309886;
cbuffer Zahl : register(b0) { uint4 uK[8]; }
cbuffer Rahmen : register(b1)
{
    row_major float4x4 uVP, uVPalt, uV; // kamerarelativ (Ursprung: Kamera); alt: Kamera des letzten Bilds
    float3 uC; float uZeit;             // Kamera in der Welt
    float3 uCneu; float uDt;            // Kamera jetzt minus Kamera vorher
    float3 uSonne; float uWolke;
    float3 uSonneE; float uWind;        // Bestrahlung am Boden, schon durch die Luft geschwaecht
    float4 uSH[9];
    float2 uGr; float2 uJit;            // Rechengroesse, Versatz in Pixeln
    float2 uTan; float uPix; uint uBildNr;
    float4 uKach[3];                    // je Wellenkachel: Versatz xy, 1/Laenge, Staerke
    float4 uW[12]; float4 uPh[12];      // grosse Wellen aus dem Spielkern
    float4 uFen;                        // Bugwellenfenster: Ursprung xy (Welt), Kante, an
    float4 uFeuer;                      // Lichtquelle relativ, Staerke
    float4 uTiefe;                      // Boot: Ort relativ, Laenge
    float uRegen, uNacht, uBel, uUnter;
    uint tD, tS, iD, iS;                // Beschleunigung und Stueckliste: beweglich, fest
    uint tNetz, tStoff, tHimmel, tWellen;
    uint tBug, tSchaum, tRausch3, tRauschF;
    uint tGesicht, tIris, tLicht, tWolkS;
    uint tDetail, tOrtho, tUfer, tUferT;
    uint tKaust, tSpur, nSpur, uSchalt;
    float4 uHaze;                       // Mie-Dichte, Hoehe, -, -
    float4 uMond;
    uint tHoehe, tKlasse, tFeinO, uFrei; float4 uSpurF;
}
SamplerState sW : register(s0); SamplerState sK : register(s1); SamplerState sP : register(s2); SamplerState sA : register(s3);
Texture2D<float4> B2(uint i) { Texture2D<float4> t = ResourceDescriptorHeap[NonUniformResourceIndex(i)]; return t; }
Texture2DArray<float4> B2A(uint i) { Texture2DArray<float4> t = ResourceDescriptorHeap[NonUniformResourceIndex(i)]; return t; }
Texture3D<float4> B3(uint i) { Texture3D<float4> t = ResourceDescriptorHeap[NonUniformResourceIndex(i)]; return t; }
ByteAddressBuffer ROH(uint i) { ByteAddressBuffer t = ResourceDescriptorHeap[NonUniformResourceIndex(i)]; return t; }
void setze(uint i, uint2 p, float4 w) { RWTexture2D<float4> t = ResourceDescriptorHeap[i]; t[p] = w; }
float sq(float x) { return x*x; } float2 sq(float2 x) { return x*x; } float3 sq(float3 x) { return x*x; } float hell(float3 c) { return dot(c, float3(.2126, .7152, .0722)); }
// ---------- Zufall
static uint zz; void saat(uint2 p, uint n) { zz = p.x*1973u+p.y*9277u+n*26699u|1u; zz ^= zz >> 16; zz *= 0x7feb352d; zz ^= zz >> 15; zz *= 0x846ca68b; zz ^= zz >> 16; }
float zuf() { zz = zz*747796405u+2891336453u; uint w = ((zz >> ((zz >> 28u)+4u)) ^ zz)*277803737u; return ((w >> 22u)^w)*2.3283064365e-10; } float2 zuf2() { float a = zuf(); return float2(a, zuf()); }
float h11(float p) { p = frac(p*.1031); p *= p+33.33; p *= p+p; return frac(p); } float h21(float2 p) { float3 q = frac(p.xyx*.1031); q += dot(q, q.yzx+33.33); return frac((q.x+q.y)*q.z); } float h31(float3 p) { p = frac(p*.1031); p += dot(p, p.zyx+31.32); return frac((p.x+p.y)*p.z); } float3 h33(float3 p) { p = frac(p*float3(.1031, .1030, .0973)); p += dot(p, p.yxz+33.33); return frac((p.xxy+p.yxx)*p.zyx); } float2 h22(float2 p) { float3 q = frac(p.xyx*float3(.1031, .1030, .0973)); q += dot(q, q.yzx+33.33); return frac((q.xx+q.yz)*q.zy); }
// Gitterzufall ganzzahlig: bei Weltkoordinaten in Tausenden bliebe sonst an jeder Zellgrenze ein Riss (Rundung)
float gz(int2 i) { uint n = uint(i.x)*374761393u+uint(i.y)*668265263u; n = (n^(n >> 13))*1274126177u; return ((n^(n >> 16)) & 0xffffff)/16777216.; } float gz(int3 i) { return gz(int2(i.x+i.z*7919, i.y-i.z*104729)); }
float rau2(float2 p) { float2 e = floor(p), f = p-e; int2 i = int2(e); f = f*f*(3-2*f); return lerp(lerp(gz(i), gz(i+int2(1, 0)), f.x), lerp(gz(i+int2(0, 1)), gz(i+1), f.x), f.y); }
float rau3(float3 p) { float3 e = floor(p), f = p-e; int3 i = int3(e); f = f*f*(3-2*f); return lerp(lerp(lerp(gz(i), gz(i+int3(1, 0, 0)), f.x), lerp(gz(i+int3(0, 1, 0)), gz(i+int3(1, 1, 0)), f.x), f.y), lerp(lerp(gz(i+int3(0, 0, 1)), gz(i+int3(1, 0, 1)), f.x), lerp(gz(i+int3(0, 1, 1)), gz(i+1), f.x), f.y), f.z); }
float fbm2(float2 p, int n) { float a = .5, s = 0; [loop] for (int i = 0; i < n; i++) { s += a*rau2(p); p = mul(float2x2(1.6, 1.2, -1.2, 1.6), p)+7.3; a *= .5; } return s; } float fbm3(float3 p, int n) { float a = .5, s = 0; [loop] for (int i = 0; i < n; i++) { s += a*rau3(p); p = p.yzx*2.03+11.7; a *= .5; } return s; }
void basis(float3 n, out float3 t, out float3 b) { float s = n.z >= 0 ? 1 : -1, a = -1/(s+n.z), c = n.x*n.y*a; t = float3(1+s*n.x*n.x*a, s*c, -s*n.x); b = float3(c, s+n.y*n.y*a, -n.y); }
float3 kosinus(float3 n, float2 u) { float3 t, b; basis(n, t, b); float r = sqrt(u.x), p = 2*PI*u.y; return normalize(t*r*cos(p)+b*r*sin(p)+n*sqrt(max(0, 1-u.x))); }
float3 kegel(float3 n, float2 u, float sinr) { float3 t, b; basis(n, t, b); float r = sqrt(u.x)*sinr, p = 2*PI*u.y; return normalize(t*r*cos(p)+b*r*sin(p)+n); }
// ---------- Geometrie. Stueck: 128 Byte beweglich {M alt 3x4, Netz, Farben...}, fest: 16 Byte {Netz, Toenung, Saat, -}
struct Netz { uint vb, ib, ab, form; uint valt, stoff, a, b; };
Netz netz(uint i) { ByteAddressBuffer q = ROH(tNetz); uint4 a = q.Load4(i*32), b = q.Load4(i*32+16); Netz n; n.vb = a.x; n.ib = a.y; n.ab = a.z; n.form = a.w; n.valt = b.x; n.stoff = b.y; n.a = b.z; n.b = b.w; return n; }
uint schritt(uint form) { uint f = form & 15; return f == 0 ? 20 : f == 1 ? 28 : f == 2 ? 40 : f == 3 ? 24 : 16; }
struct Strahl { float3 o, d; float weit, oeff; }; // Kegel: Breite am Start, Oeffnung je Meter
struct Treffer { float t; uint stueck, netz, prim; float2 bary; bool fest, vorn; float3x4 M; };
#define FL RAY_FLAG_SKIP_PROCEDURAL_PRIMITIVES|RAY_FLAG_FORCE_OPAQUE
Treffer triff(float3 o, float3 d, float tmin, float tmax, uint maske, uint maskeF)
{
    Treffer r; r.t = -1; r.fest = false; r.vorn = true; r.stueck = r.netz = r.prim = 0; r.bary = 0; r.M = 0; RayDesc q; q.Origin = o; q.Direction = d; q.TMin = tmin; q.TMax = tmax;
    if (maske != 0) { RaytracingAccelerationStructure T = ResourceDescriptorHeap[tD]; RayQuery<FL> a; a.TraceRayInline(T, 0, maske, q); a.Proceed(); if (a.CommittedStatus() == COMMITTED_TRIANGLE_HIT) { r.t = a.CommittedRayT(); r.stueck = a.CommittedInstanceID(); r.prim = a.CommittedPrimitiveIndex(); r.bary = a.CommittedTriangleBarycentrics(); r.vorn = a.CommittedTriangleFrontFace(); r.M = a.CommittedObjectToWorld3x4(); q.TMax = r.t; if (r.stueck & 0x800000) { r.fest = true; r.stueck &= 0x7fffff; r.netz = ROH(iS).Load(r.stueck*16); } else r.netz = ROH(iD).Load(r.stueck*128+48); } } // Marke: Bodenbewuchs, liegt in der beweglichen Struktur und zaehlt als Landschaft
    if (maskeF != 0 && tS != 0) { q.Origin = o+float3(uC.x, 0, uC.z); RaytracingAccelerationStructure T = ResourceDescriptorHeap[tS]; RayQuery<FL> a; a.TraceRayInline(T, 0, maskeF, q); a.Proceed(); if (a.CommittedStatus() == COMMITTED_TRIANGLE_HIT) { r.t = a.CommittedRayT(); r.fest = true; r.stueck = a.CommittedInstanceID(); r.prim = a.CommittedPrimitiveIndex(); r.bary = a.CommittedTriangleBarycentrics(); r.vorn = a.CommittedTriangleFrontFace(); r.M = a.CommittedObjectToWorld3x4(); r.netz = ROH(iS).Load(r.stueck*16)+a.CommittedGeometryIndex(); } }
    return r;
}
bool frei(float3 o, float3 d, float tmin, float tmax, uint maske, uint maskeF)
{
    RayDesc q; q.Origin = o; q.Direction = d; q.TMin = tmin; q.TMax = tmax;
    if (maske != 0) { RaytracingAccelerationStructure T = ResourceDescriptorHeap[tD]; RayQuery<FL|RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH> a; a.TraceRayInline(T, 0, maske, q); a.Proceed(); if (a.CommittedStatus() == COMMITTED_TRIANGLE_HIT) return false; }
    if (maskeF != 0 && tS != 0) { q.Origin = o+float3(uC.x, 0, uC.z); RaytracingAccelerationStructure T = ResourceDescriptorHeap[tS]; RayQuery<FL|RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH> a; a.TraceRayInline(T, 0, maskeF, q); a.Proceed(); if (a.CommittedStatus() == COMMITTED_TRIANGLE_HIT) return false; }
    return true;
}
