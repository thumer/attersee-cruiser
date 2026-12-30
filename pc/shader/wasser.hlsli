// Seeoberflaeche: Hoehe, Neigung, Schnitt mit dem Strahl, Farbe des Wassers
static const float3 WA = float3(.42, .088, .100), WS = float3(.0052, .0122, .0168);
struct See { float h; float2 s; float rest; float schaum, blasen; };
float boe(float2 X) { return .80+.42*(fbm2(X*.011+uZeit*.02, 3)*1.15)*(.55+.9*rau2(X*.0031+uZeit*.004)); }
float langW(float k) { return smoothstep(3.3, 2.7, k); }
float hoehe(float2 p, float fuss)
{
    float2 X = p+uC.xz; float h = 0; [loop] for (int i = 0; i < 12; i++) { float k = length(uW[i].xy), w = langW(k)*smoothstep(2.2, .7, fuss*k); if (w > 0) h += w*uW[i].w*sin(dot(uW[i].xy, X)-uW[i].z*uZeit+uPh[i].x); }
    [unroll] for (int c = 0; c < 2; c++) { float l = log2(max(fuss, 1e-4)*512*uKach[c].z); if (l < 7) h += B2A(tWellen).SampleLevel(sW, float3(p*uKach[c].z+uKach[c].xy, c), max(l, 0)).x*uKach[c].w; }
    if (uFen.w > 0) { float2 f = (float2(X.x, -X.y)-uFen.xy)/uFen.z; if (all(f > 0) && all(f < 1)) h += B2(tBug).SampleLevel(sK, f, 0).x; } return h;
}
See wellen(float2 p, float fuss)
{
    See r; r.h = 0; r.s = 0; r.rest = 0; r.schaum = r.blasen = 0; float2 X = p+uC.xz; [loop] for (int i = 0; i < 12; i++) { float2 K = uW[i].xy; float k = length(K), l = langW(k), w = smoothstep(2.2, .7, fuss*k), a = uW[i].w*k; if (l <= 0) continue; float ph = dot(K, X)-uW[i].z*uZeit+uPh[i].x; r.s += K*uW[i].w*cos(ph)*w*l; r.h += uW[i].w*sin(ph)*w*l; r.rest += a*a*.5*(1-w*w)*l; }
    float g = boe(X); float2 dr[3] = { float2(1, 0), float2(.966, .259), float2(.819, -.574) };
    [unroll] for (int c = 0; c < 3; c++) { float l = log2(max(fuss, 1e-4)*512*uKach[c].z); float4 t = B2A(tWellen).SampleLevel(sW, float3(p*uKach[c].z+uKach[c].xy, c), clamp(l, 0, 9)); float a = uKach[c].w*(c == 0 ? 1.10 : c == 1 ? 2.05*g : 2.6*g); r.h += c < 2 ? t.x*a : 0; r.s += t.yz*a; r.rest += max(t.w-dot(t.yz, t.yz), 0)*a*a; }
    r.s *= 1+clamp(r.h*5, -.45, .8);
    if (uFen.w > 0) { float2 f = (float2(X.x, -X.y)-uFen.xy)/uFen.z; if (all(f > 0) && all(f < 1)) { float4 w = B2(tBug).SampleLevel(sK, f, 0); r.h += w.x; r.s += float2(w.y, -w.z); float4 c = B2(tSchaum).SampleLevel(sK, f, 0); r.schaum = c.x; r.blasen = c.y; } }
    if (uSpurF.w > 0) { float2 f = (p-uSpurF.xy)*uSpurF.z; if (all(f > 0) && all(f < 1)) { float s = B2(tSpur).SampleLevel(sK, f, 0).r; r.schaum = max(r.schaum, s); r.blasen = max(r.blasen, s*.5); } }
    if (uRegen > .02 && fuss < .05) { float2 q = X*3.2; for (int k = 0; k < 2; k++) { float2 i2 = floor(q), f2 = q-i2-.5; float3 z = h33(float3(i2, floor(uZeit*2.2+h21(i2)))); float al = frac(uZeit*2.2+h21(i2)), d = length(f2-(z.xy-.5)*.5); if (z.z < uRegen) r.s += normalize(f2-(z.xy-.5)*.5+1e-4)*sin((d-al*.45)*60)*exp(-sq((d-al*.45)*14))*.20*(1-al); q = q*1.7+13.1; } r.rest += uRegen*.004; } else r.rest += uRegen*.02;
    return r;
}
/// Schnitt mit der Oberflaeche; -1 = keiner
float seeSchnitt(float3 o, float3 d, float oeff, float weit)
{
    float A = .10+uFen.w*.55; [loop] for (int i = 0; i < 12; i++) A += abs(uW[i].w)*langW(length(uW[i].xy)); bool oben = o.y > 0; if (abs(d.y) < 1e-5) return -1; if (o.y > A && d.y >= 0) return -1; if (o.y < -A && d.y <= 0) return -1;
    float a = (A-o.y)/d.y, b = (-A-o.y)/d.y, t0 = max(min(a, b), 0), t1 = min(max(a, b), weit); if (t0 >= weit || t1 <= t0) return -1; float tm = -o.y/d.y;
    if (tm > 90 && o.y > A) { float t = tm; for (int k = 0; k < 2; k++) t = (hoehe((o+d*t).xz, t*oeff/max(-d.y, .05))-o.y)/d.y; return t < weit ? t : -1; }
    float t = t0, dt = (t1-t0)/14; float3 p = o+d*t; float v = p.y-hoehe(p.xz, max(.01, t*oeff)); float s = v > 0 ? 1 : -1; [loop] for (int k2 = 0; k2 < 14; k2++) { float tn = t+dt; p = o+d*tn; float w = p.y-hoehe(p.xz, max(.01, tn*oeff)); if (w*s <= 0) { float u0 = t, u1 = tn, w0 = v, w1 = w; for (int m = 0; m < 4; m++) { float u = u0+(u1-u0)*w0/(w0-w1); p = o+d*u; float x = p.y-hoehe(p.xz, max(.004, u*oeff)); if (x*s <= 0) { u1 = u; w1 = x; } else { u0 = u; w0 = x; } } float u2 = u0+(u1-u0)*w0/(w0-w1); return u2 < weit ? u2 : -1; } t = tn; v = w; } return -1;
}
float fres(float c, float n) { float g = sqrt(max(0, n*n-1+c*c)); if (n < 1 && n*n-1+c*c < 0) return 1; float a = (g-c)/(g+c), b = (c*(g+c)-1)/(c*(g-c)+1); return .5*a*a*(1+b*b); }
/// Streulicht des tiefen Wassers (Strahldichte) bei ungestoertem Licht
float3 wasserFarbe() { float3 ex = WA+WS, E = uSonneE*max(uSonne.y, 0)*.95+shIrr(float3(0, 1, 0)); return E*WS/(ex*1.9)*.105*IPI*PI; }
/// Kaustik: Buendelung des Sonnenlichts durch die Wellen, d = Weg im Wasser
float kaustik(float2 p, float d) { float f = max(.012, d*.022); float2 e = float2(f, 0); float2 a = wellen(p-e.xy, f).s, b = wellen(p+e.xy, f).s, c = wellen(p-e.yx, f).s, g = wellen(p+e.yx, f).s; float k = d*.248/(2*f); float2x2 J = float2x2(1+(b.x-a.x)*k, (b.y-a.y)*k, (g.x-c.x)*k, 1+(g.y-c.y)*k); float D = abs(determinant(J)); return lerp(min(1/(D+.10+.02*d), 6)*(1.06+.02*d), 1, .85*smoothstep(1.8, 7, d)); }
