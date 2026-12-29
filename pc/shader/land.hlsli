// Landschaft: Boden, Blaetter, Rinde, Haeuser. Netz.stoff: 1 Gelaende, 2 Laub, 3 Holz, 4 Haus, 5 Stein, 6 Halm
static const float3 LAUB[16] = { float3(.072, .118, .026), float3(.052, .098, .020), float3(.064, .116, .022), float3(.070, .116, .032), float3(.086, .128, .032), float3(.110, .150, .040), float3(.056, .098, .022), float3(.024, .044, .017), float3(.031, .054, .020), float3(.020, .039, .018), float3(.072, .100, .088), float3(.036, .060, .020), float3(.030, .050, .015), float3(.105, .016, .018), float3(.040, .015, .018), float3(.060, .102, .025) };
static const float3 RINDE[16] = { float3(.13, .11, .09), float3(.17, .165, .15), float3(.12, .10, .08), float3(.12, .10, .08), float3(.55, .53, .49), float3(.13, .10, .075), float3(.14, .13, .105), float3(.12, .085, .062), float3(.12, .085, .062), float3(.15, .13, .115), float3(.10, .085, .07), float3(.10, .075, .06), float3(.10, .06, .042), float3(.10, .08, .07), float3(.11, .10, .09), float3(.12, .095, .075) };
float3 snorm8(uint w) { return float3(int(w << 24) >> 24, int(w << 16) >> 24, int(w << 8) >> 24)/127.; }
/// Orthofoto an der Weltstelle X; a = 1 am Ufer (0,5 m), 0 weit weg
float4 luftbild(float2 X, float fuss)
{
    float2 q = X+float2(13000, 14000), k = q/256; float3 fern = B2(tOrtho).SampleLevel(sK, q/float2(26000, 28000), max(0, log2(max(fuss, .01)/3.4))).rgb; if (any(k < 0) || any(k >= 128)) return float4(fern, 0); uint id = uint(B2(tUferT).Load(int3(k, 0)).x*65535+.5); if (id == 0) return float4(fern, 0);
    float3 c = B2A(tUfer).SampleLevel(sK, float3(clamp(frac(k), .5/512, 1-.5/512), id-1), clamp(log2(max(fuss, .01)*2), 0, 9)).rgb; return float4(c, 1);
}
void boden(inout Ob o, float3 n0, float fu)
{
    float2 X = o.P.xz+uC.xz; float y = o.P.y, st = 1-n0.y; float4 L = luftbild(X, fu); float3 c = L.rgb; float wald = B2(tKlasse).SampleLevel(sK, (X+float2(13000, 14000))/float2(26000, 28000), 0).x; float gr = c.g-max(c.r, c.b), h = hell(c); float3 q = float3(X.x, y, X.y), g = 0, g2; float nah = saturate(1.4-fu/.35);
    float fels = saturate(smoothstep(.28, .50, st+(fbm3(q*.05, 3)-.45)*.3)+smoothstep(.02, -.015, gr)*smoothstep(.16, .30, h)*smoothstep(250, 500, y)); float n = fbm2(X*.35, 4);
    float3 al;
    if (y > .06+.25*(n-.45)) {
        // Wiese, Weg, Waldboden, Fels
        float wiese = smoothstep(.002, .018, gr)*(1-wald); al = c*float3(.92, .95, .90); if (wiese > .3) al = lerp(al, hell(al)*float3(.80, 1.25, .30)*1.02, .35); float3 wb = float3(.055, .042, .026)*(.7+.6*n); al = lerp(al, wb, wald*.92); al = lerp(al, float3(.36, .345, .315)*lerp(.55, 1.2, fbm3(q*float3(.06, .25, .06), 5))*(.8+.4*h), fels*.8);
        if (nah > 0) { float lage = fels > .5 ? 7 : wald > .5 ? 8 : wiese > .5 ? (rau2(X*.21) > .55 ? 2 : 0) : h > .22 ? 14 : 2; float4 t = detail(q, n0, lage, fels > .5 ? .22 : .55, fu, g2); al *= lerp(1, t.rgb*2.5, nah*.9); g += g2*(fels > .5 ? .10 : .05)*nah; } if (wiese > .4 && fu < .3) { g += (h33(floor(q*float3(55, 1, 55)))-.5)*.9*saturate(1.5-fu/.12); }
        al *= .86+.28*fbm2(X*.021+3, 3); float sp = smoothstep(1.1, .1, y); al = lerp(al, float3(.30, .28, .235)*(.7+.6*n), sp*(1-wiese*.7)*.8); if (sp > .2 && nah > 0) { float4 t = detail(q, n0, 5, .8, fu, g2); al = lerp(al, al*t.rgb*2.5, sp*nah); g += g2*.05*sp; } o.rau = .92; float na = smoothstep(.16, .02, y); al *= 1-.45*na; o.rau = lerp(o.rau, .35, na); o.spez = .4+.6*na;
    } else {
        // Seegrund: heller Kies und Seekreide, dunkle bewachsene Steine
        float ti = -y; float st1 = smoothstep(.42, .62, fbm2(X*.12+9, 4)), kr = smoothstep(1.2, 5, ti); float3 kies = float3(.42, .40, .33), kreide = float3(.50, .50, .43), tang = float3(.075, .085, .035); al = lerp(kies, kreide, kr)*(.75+.45*n); float al2 = saturate(st1*.75+smoothstep(3, 9, ti)*.35*fbm2(X*.05, 3)*2-.05); al = lerp(al, tang, al2*.8); if (fu < .5) { float4 t = detail(q, n0, 5, .55, fu, g2), t2 = detail(q+3.7, n0, 6, .28, fu, g2); al *= lerp(1, t.rgb*2.5*lerp(1, t2.rgb*2.5, .4), saturate(1.3-fu/.3)*(1-kr*.6)); g += g2*.05; } al = lerp(al, float3(.20, .19, .10), smoothstep(.9, .1, ti)*.45*n*2); o.rau = .9; o.spez = .2;
    }
    o.alb = clamp(al, .004, .75); o.N = kippe(n0, g); if (dot(o.N, o.V) < .01) o.N = n0;
}
void land(inout Ob o, Treffer h, Netz n, float3 d)
{
    ByteAddressBuffer ib = ROH(n.ib), vb = ROH(n.vb); uint3 ix = ib.Load3((n.ab+h.prim*3)*4); float3 b = float3(1-h.bary.x-h.bary.y, h.bary); uint4 S = ROH(iS).Load4(h.stueck*16); uint s = schritt(n.form); float3 p0 = asfloat(vb.Load3(ix.x*s)), p1 = asfloat(vb.Load3(ix.y*s)), p2 = asfloat(vb.Load3(ix.z*s)); float3x3 R = (float3x3)h.M; float3 ng = cross(p1-p0, p2-p0), no; o.weit = max(o.weit, .003); o.alpha = 1;
    float3x3 Rn = float3x3(R[0]/dot(R[0], R[0]), R[1]/dot(R[1], R[1]), R[2]/dot(R[2], R[2])); float3 Ng = normalize(mul(Rn, ng));
    if (n.stoff == 1) { no = ecke(vb, ix.x, 0).n*b.x+ecke(vb, ix.y, 0).n*b.y+ecke(vb, ix.z, 0).n*b.z; no = normalize(no); if (Ng.y < 0) Ng = -Ng; o.Ng = Ng; o.N = no; boden(o, no, o.weit/max(.15, abs(dot(no, d)))*.6); return; }
    uint w0 = vb.Load(ix.x*16+12), w1 = vb.Load(ix.y*16+12), w2 = vb.Load(ix.z*16+12); no = snorm8(w0)*b.x+snorm8(w1)*b.y+snorm8(w2)*b.z; float ho = ((w0 >> 24)*b.x+(w1 >> 24)*b.y+(w2 >> 24)*b.z)/128.; no = normalize(mul(Rn, no)); if (dot(Ng, no) < 0) Ng = -Ng;
    float3 po = p0*b.x+p1*b.y+p2*b.z; float t0 = (S.y & 255)/128., t1 = ((S.y >> 8) & 255)/128.;
    if (n.stoff == 2) { if (dot(no, d) > 0) no = -no; if (dot(Ng, d) > 0) Ng = -Ng; float z = h31(floor(float3(h.prim/2, h.stueck%977, 1))); float3 c = LAUB[n.a]*ho*t0*float3(t1*t1, 1, 2-t1)*(.85+.3*z); float na = n.a >= 7 && n.a <= 10 ? 1 : 0; o.alb = c*lerp(.95, 1.0, na); o.lichtdurch = c*lerp(float3(1.05, 1.25, .45), float3(.35, .4, .2), na); o.rau = lerp(.42, .55, na); o.spez = .7; }
    else { float3 c = RINDE[n.a]*(.8+.4*t0); float r = fbm3(po*float3(16, 3.2, 16), 4); if (n.a == 4) { float f = smoothstep(.56, .66, fbm3(po*float3(5, 21, 5), 3)); c = lerp(c, .05, f); } else c *= .45+1.1*r; c = lerp(c, float3(.10, .12, .05), smoothstep(.55, .75, fbm3(po*1.3, 3))*.5*smoothstep(8, 0, po.y)); no = kippe(no, (h33(floor(po*float3(40, 9, 40)))-.5)*.5); o.alb = c; o.rau = .9; o.spez = .4; if (dot(no, d) > 0) no = Ng; }
    o.N = normalize(no); o.Ng = Ng; if (dot(o.Ng, d) > 0) o.Ng = -o.Ng; if (dot(o.N, o.V) < .02) o.N = normalize(o.N+o.V*(.03-dot(o.N, o.V)));
}
