// Blaetter und Rinde aus der Naehe. Jede Blattflaeche der Vorlage ist nah eine Karte: daraus werden je Art einzelne Blaetter,
// gefiederte Blaetter oder benadelte Zweige ausgeschnitten. Nur der erste Strahl geht durch die Luecken
#define BLATTFERN .018
struct Blattbild { float innen, laengs, quer, z; float2 achse; bool holz, nadel; }; // innen: Abstand zum Rand (Kartenlaengen, > 0 im Blatt); laengs 0..1, quer: seitlich in Blattlaengen
struct Blattort { float2 q; float3 rippe, seite; float saat; };
/// Ort auf der Karte: q.x laengs der Mittelrippe 0..1, q.y seitlich -1..1
Blattort blattort(ByteAddressBuffer vb, uint3 ix, uint sch, Netz n, uint prim, uint stueck, float3 b)
{
    static const float4 LS_[6] = { float4(.30, 1, .67, .74), float4(.67, .74, 1, 0), float4(1, 0, .67, .74), float4(.67, .74, .30, 1), float4(.44, 1, 1, 0), float4(1, 0, .44, 1) };
    bool se = n.b == 0 && (n.a < 7 || n.a > 10); uint t4 = se ? prim & 3 : (prim & 1) == 0 ? 4 : 5; float4 K = LS_[t4]; float3 p0 = asfloat(vb.Load3(ix.x*sch)), e1 = asfloat(vb.Load3(ix.y*sch))-p0, e2 = asfloat(vb.Load3(ix.z*sch))-p0; float s = (se ? t4 < 2 : t4 == 4) ? 1 : -1, det = K.x*K.w-K.z*K.y;
    Blattort o; o.q = float2(b.y*K.x+b.z*K.z, (b.y*K.y+b.z*K.w)*s); o.rippe = (e1*K.w-e2*K.y)/det; o.seite = (e2*K.x-e1*K.z)/det*s; o.saat = h31(floor(float3(prim/(se ? 4 : 2), stueck%977, 1))); return o;
}
float umriss(uint f, float t) { t = saturate(t); float g = 4*t*(1-t); return f == 0 ? pow(g+1e-4, .72)*(1.10-.20*t) : f == 1 ? smoothstep(-.02, .20, t)*pow(1-t+1e-4, .80)*1.22 : pow(g+1e-4, .9)*(1.20-.40*t); } // 0 Oval, 1 Dreieck, 2 Lanzette
void teil(inout Blattbild r, uint f, float2 q, float2 fuss, float2 ri, float l, float br, float zahn, float z)
{
    float2 e = q-fuss; float t = dot(e, ri)/l, y = (e.y*ri.x-e.x*ri.y)/l, w = umriss(f, t)*br; if (zahn > 0) w -= zahn*frac(t*(zahn > .1 ? 6 : 19)-abs(y)*3)*br*smoothstep(1, .7, t)*smoothstep(0, .25, t); float in_ = (w-abs(y))*l-max(max(-t, t-1), 0)*l; if (in_ > r.innen) { r.innen = in_; r.laengs = saturate(t); r.quer = y/max(br, .01); r.z = z; r.achse = ri; }
}
void nadeln(inout Blattbild r, float2 q, float2 fuss, float2 ri, float l, float lang, float zahl, float voll, float z)
{
    float2 e = q-fuss; float s = dot(e, ri), y = e.y*ri.x-e.x*ri.y, a = abs(y), sp = lang*saturate(min((l-s)/(lang*1.2)+.25, s/(lang*.5)+.4)); float k = (s-a*.75)*zahl+(y > 0 ? .5 : 0), f = abs(frac(k)-.5)*2, na = saturate(a/max(sp, 1e-3)); float in_ = min(sp*(.80+.35*h11(floor(k)+z*91+(y > 0 ? 37 : 0)))-a, (voll*(1-na*na*.55)-f)*.5/zahl)-max(max(-s, s-l), 0); float st = .0065*(1.2-s/l)-a-max(max(-s, s-l), 0); if (st > in_) { in_ = st; if (in_ > r.innen) { r.innen = in_; r.laengs = s/l; r.quer = y/.0065; r.z = z; r.achse = ri; r.holz = true; r.nadel = true; } } else if (in_ > r.innen) { r.innen = in_; r.laengs = na; r.quer = (frac(k)-.5)*2/max(voll, .1); r.z = h11(floor(k)*.37+z*7); r.achse = normalize(ri*.8+float2(-ri.y, ri.x)*sign(y)*.75); r.holz = false; r.nadel = true; }
}
Blattbild blattbild(uint a, float2 q0, float saat, float weit)
{
    Blattbild r; r.innen = -1; r.laengs = r.quer = 0; r.z = saat; r.achse = float2(1, 0); r.holz = r.nadel = false; float s2 = frac(saat*37.17), s3 = frac(saat*91.7); float2 q = q0; if (s2 > .5) q.y = -q.y; static const float2 W[5] = { float2(.05, .40), float2(.19, .36), float2(.35, .30), float2(.49, .24), float2(.55, .45) }; uint i;
    if (a == 2 || a == 13) { q.y *= .42; float br = a == 2 ? .235 : .13, sg = sign(q.y); q.y = abs(q.y); float2 f = float2(.17, 0); teil(r, 0, q, f, float2(1, 0), .83, br, .20, saat); teil(r, 0, q, f, float2(.70, .714), .50+.05*(s3-.5), br*1.15, .20, saat); teil(r, 0, q, f, float2(.26, .966), .33, br*1.2, .18, saat); if (q.x < .2) { float st = .008-q.y; if (st > r.innen) { r.innen = st; r.holz = true; } } r.achse.y *= sg; r.quer *= sg; }
    else if (a == 0) { q.y *= .28; float sg = q.y < 0 ? -1 : 1; q.y = abs(q.y); static const float2 E_[4] = { float2(.12, .31), float2(.30, .28), float2(.47, .235), float2(.62, .165) }; [loop] for (i = 0; i < 4; i++) { float w = 1.0+.14*(h11(saat*31+i*3.1+sg)-.5); teil(r, 2, q, float2(E_[i].x, 0), float2(cos(w), sin(w)), E_[i].y, .19, .07, frac(saat*(7+i)+sg*.31)); } teil(r, 2, q, float2(.70, 0), float2(1, 0), .30, .19, .07, saat); float st = .0055-q.y-max(q.x-.72, 0); if (st > r.innen) { r.innen = st; r.holz = true; } r.achse.y *= q0.y < 0 ? -1 : 1; r.quer *= q0.y < 0 ? -1 : 1; return r; }
    else if (a == 1 || a == 14 || a == 4 || a == 6) { q.y *= .28; bool dr = a == 4 || a == 6; [loop] for (i = 0; i < 5; i++) { float hz = h11(saat*53+i*7.3), w = i == 4 ? (hz-.5)*.25 : (.74+.28*(hz-.5))*(i & 1 ? -1 : 1); teil(r, dr ? 1 : 0, q, float2(W[i].x, 0), float2(cos(w), sin(w)), W[i].y*(.88+.18*frac(hz*9)), dr ? .37 : .30, dr ? .09 : .03, hz); } float st = .0075*(1.1-q.x)-abs(q.y)-max(q.x-.58, 0); if (st > r.innen) { r.innen = st; r.holz = true; r.achse = float2(1, 0); } }
    else if (a >= 7 && a <= 12) { bool th = a == 11, ei = a == 12; q.y *= a <= 10 ? .18 : .28; float L_ = th ? .050 : ei ? .080 : a == 9 ? .052 : .045, Z_ = th ? 17 : ei ? 34 : a == 9 ? 46 : 54, V_ = lerp(th ? .80 : .56, 2.4, smoothstep(.0012, .0040, weit)); nadeln(r, q, float2(0, 0), float2(1, 0), 1, L_, Z_, V_, saat); [loop] for (i = 0; i < 5; i++) { float hz = h11(saat*53+i*7.3), w = ((a <= 10 ? .56 : .72)+.2*(hz-.5))*(i & 1 ? -1 : 1); nadeln(r, q, float2(.07+.145*i, 0), float2(cos(w), sin(w)), (a <= 10 ? .30 : .36)-.035*i, L_*.9, Z_, V_, hz); } }
    else { q.y *= .28; teil(r, a == 5 ? 2 : 0, q, float2(.05, 0), float2(1, 0), .95, a == 5 ? .27 : .285, a == 5 ? .04 : .08, saat); if (q.x < .1) { float st = .009-abs(q.y); if (st > r.innen) { r.innen = st; r.holz = true; } } }
    if (s2 > .5) { r.achse.y = -r.achse.y; r.quer = -r.quer; } return r;
}
/// Trifft der Strahl neben das Blatt? Mit der Entfernung wachsen die Luecken zu
bool blattluecke(Treffer h, float weit)
{
    if (!h.fest || weit > BLATTFERN) return false; Netz n = netz(h.netz); if (n.stoff != 2) return false; ByteAddressBuffer ib = ROH(n.ib), vb = ROH(n.vb); uint3 ix = ib.Load3((n.ab+h.prim*3)*4); Blattort o = blattort(vb, ix, schritt(n.form), n, h.prim, h.stueck, float3(1-h.bary.x-h.bary.y, h.bary)); return blattbild(n.a, o.q, o.saat, weit).innen < -.30*sq(smoothstep(.005, BLATTFERN, weit))-.0005;
}
// ---------- Rinde
float2 zellen(float3 p) { float3 i = floor(p-.5), f = p-.5-i; float a = 9, b = 9; [loop] for (uint k = 0; k < 8; k++) { float3 g = float3(k & 1, (k >> 1) & 1, k >> 2), c = i+g; float3 e = g+(float3(gz(int3(c)), gz(int3(c)+31), gz(int3(c)+77))-.5)*.85-f; float d = dot(e, e); if (d < a) { b = a; a = d; } else b = min(b, d); } return float2(sqrt(a), sqrt(b)); }
/// Hoehe der Rinde 0..1. Arten: glatt (Buche), Baender (Birke), Schuppen (Fichte, Obst, Eibe), Laengsrippen (Esche, Weide, Pappel, Ahorn), Fasern (Thuje)
float rindeH(uint a, float3 q)
{
    float fe = rau3(q*float3(70, 45, 70)); if (a == 1 || a == 14 || a >= 15 || a == 13) return .42+.24*rau3(q*float3(6, 52, 6)+rau3(q*9)*1.5)+.18*rau3(q*float3(17, 13, 17))+.18*fe-.22*smoothstep(.74, .80, rau3(q*float3(13, 34, 13)+8));
    if (a == 4) return .7+.16*rau3(q*float3(4, 60, 4))+.08*fe-.5*smoothstep(.60, .70, rau3(q*float3(9, 42, 9)+3))*smoothstep(.45, .6, rau3(q*float3(3, 9, 3)));
    if (a == 9) return .55+.20*rau3(q*float3(18, 26, 18))+.15*fe+.25*smoothstep(.72, .80, rau3(q*38+5));
    float3 v = float3(rau3(q*float3(9, 5, 9)), rau3(q*float3(9, 5, 9)+17), rau3(q*float3(9, 5, 9)+41))-.5;
    if (a == 11) return .25+.55*rau3(q*float3(58, 2.6, 58)+v*2.2)+.2*fe;
    if (a == 7 || a == 8 || a == 3 || a == 12) { float2 z = zellen(q*float3(27, 19, 27)+v*1.1); return smoothstep(.02, .30, z.y-z.x)*(.62+.22*rau3(q*22))+.16*fe; }
    float3 s = q*float3(21, 5.4, 21)+v*1.3+(rau3(q*float3(60, 30, 60))-.5)*.45; float2 z = zellen(s); float k = 1-abs(2*rau3(q*float3(34, 6.5, 34)+v*2)-1); return saturate(smoothstep(-.02, .50, z.y-z.x)*.50+.22*(1-k*k)+.12*rau3(q*float3(50, 14, 50)+v))+.18*fe;
}
