// Luft nach Hillaire 2020 (Kilometer), Himmelskarte: x = Richtung, y = Wurzel der Hoehe
static const float RB = 6360, RO = 6460; static const float3 bR = float3(5.802, 13.558, 33.1)*1e-3; static const float3 bO = float3(.650, 1.881, .085)*1e-3; static const float bM = 3.996e-3, bMa = 4.44e-3;
void luft(float h, float mie, out float3 r, out float m, out float3 ext) { float dR = exp(-h/8.), dM = exp(-h/1.2)*mie, dO = max(0, 1-abs(h-25)/15); r = bR*dR; m = bM*dM; ext = r+(bM+bMa*.12)*dM+bO*dO; }
float kugel(float3 o, float3 d, float R) { float b = dot(o, d), c = dot(o, o)-R*R, e = b*b-c; if (e < 0) return -1; e = sqrt(e); return -b-e > 0 ? -b-e : -b+e > 0 ? -b+e : -1; }
float phR(float c) { return 3/(16*PI)*(1+c*c); } float hg(float c, float g) { return (1-g*g)/(4*PI*pow(max(1e-4, 1+g*g-2*g*c), 1.5)); } float phM(float c) { return lerp(hg(c, .80), hg(c, .35), .25); }
float2 karteUv(float3 d) { float el = asin(clamp(d.y, 0, 1))/(PI*.5); return float2(atan2(d.x, -d.z)/(2*PI)+.5, sqrt(el)); }
float3 karteD(float2 uv) { float el = uv.y*uv.y*PI*.5, a = (uv.x-.5)*2*PI; return float3(sin(a)*cos(el), sin(el), -cos(a)*cos(el)); }
/// Himmel mit Wolken; w = Durchlass der Wolken
float4 himmelK(float3 d, float lod = 0) { float2 u = karteUv(d); u.y = clamp(u.y, .5/1024, 1-.5/1024); return B2(tHimmel).SampleLevel(sW, float2(u.x, u.y), lod); }
float3 shIrr(float3 n) { n.y = max(n.y, -1); float3 c = uSH[0].rgb*.886227+2*.511664*(uSH[1].rgb*n.y+uSH[2].rgb*n.z+uSH[3].rgb*n.x)+2*.429043*(uSH[4].rgb*n.x*n.y+uSH[5].rgb*n.y*n.z+uSH[7].rgb*n.x*n.z)+uSH[6].rgb*(.743125*n.z*n.z-.247708)+.429043*uSH[8].rgb*(n.x*n.x-n.y*n.y); return max(c, 0); } // Bestrahlung (E)
float3 himmelMittel() { return max(uSH[0].rgb*.282095*2, 0); }
/// Dunst zwischen Kamera und Punkt: liefert Durchlass, addiert Streulicht. Laengen in Metern
float3 dunst(float3 o, float3 d, float t, out float3 streu)
{
    float Hr = 8000, Hm = uHaze.y; float y = max(o.y, 0), k = d.y; float fr = abs(k*t/Hr) < 1e-3 ? t : Hr/k*(1-exp(-k*t/Hr)); float fm = abs(k*t/Hm) < 1e-3 ? t : Hm/k*(1-exp(-k*t/Hm)); float3 R = bR*1e-3*exp(-y/Hr); float M = bM*1e-3*uHaze.x*exp(-y/Hm);
    float3 od = R*fr+M*1.11*fm, T = exp(-od); float c = dot(d, uSonne); float3 s = (R*fr*phR(c)+M*fm*phM(c))*uSonneE+(R*fr+M*fm)*himmelMittel()*1.15; streu = s*(1-T)/max(od, 1e-7); return T;
}
/// Schatten der Wolken auf dem Boden
float wolkenschatten(float3 P) { if (uSonne.y < .03) return 1; float2 q = P.xz+uC.xz+uSonne.xz/uSonne.y*(2000-P.y); return B2(tWolkS).SampleLevel(sW, q/32768., 0).x; }
