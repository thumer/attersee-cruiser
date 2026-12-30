// Heimische Baeume als Geometrie: Stamm, Aeste, Zweige und einzelne Blaetter. Drei Feinheiten je Art und Spielart
using System.Numerics;
namespace AtterseeReal;

/// <summary>Ein Netz im 16-Byte-Format: Ort, Normale (3 x 8 Bit) und ein freies Byte</summary>
public sealed class Netz16
{
    public readonly List<float> P = new(); public readonly List<uint> W = new(), I = new(); public int N => W.Count;
    public static uint Pack(Vector3 n, int b) => (uint)(byte)(sbyte)MathF.Round(n.X * 127) | (uint)(byte)(sbyte)MathF.Round(n.Y * 127) << 8 | (uint)(byte)(sbyte)MathF.Round(n.Z * 127) << 16 | (uint)Math.Clamp(b, 0, 255) << 24;
    public void Ecke(Vector3 p, Vector3 n, int b) { P.Add(p.X); P.Add(p.Y); P.Add(p.Z); W.Add(Pack(n, b)); }
    public byte[] Bytes() { var r = new byte[N * 16]; for (int i = 0; i < N; i++) { BitConverter.TryWriteBytes(r.AsSpan(i * 16), P[i * 3]); BitConverter.TryWriteBytes(r.AsSpan(i * 16 + 4), P[i * 3 + 1]); BitConverter.TryWriteBytes(r.AsSpan(i * 16 + 8), P[i * 3 + 2]); BitConverter.TryWriteBytes(r.AsSpan(i * 16 + 12), W[i]); } return r; }
}
public struct Wuerfel
{
    ulong s; public Wuerfel(int n) { s = (ulong)n * 0x9E3779B97F4A7C15 + 0x1234567; for (int i = 0; i < 4; i++) Z(); }
    ulong Z() { s ^= s >> 12; s ^= s << 25; s ^= s >> 27; return s * 2685821657736338717; }
    public float R() => (Z() >> 40) / 16777216f; public float U(float a, float b) => a + (b - a) * R(); public int G(int n) => (int)(Z() >> 33) % Math.Max(1, n);
    public float N() => MathF.Sqrt(-2 * MathF.Log(MathF.Max(R(), 1e-7f))) * MathF.Cos(6.2831853f * R()); public Vector3 N3() => new(N(), N(), N());
}
public sealed class Baum
{
    public static readonly string[] Arten = ["esche", "buche", "ahorn", "obst", "birke", "weide", "pappel", "fichte1", "fichte2", "tanne", "zeder", "thuja", "eibe", "rotahorn", "blutbuche", "strauch"];
    /// <summary>Blattfarbe je Art, linear</summary>
    public static readonly Vector3[] Laubfarbe = [new(.072f, .118f, .026f), new(.052f, .098f, .020f), new(.064f, .116f, .022f), new(.070f, .116f, .032f), new(.086f, .128f, .032f), new(.110f, .150f, .040f), new(.056f, .098f, .022f), new(.024f, .044f, .017f), new(.031f, .054f, .020f), new(.020f, .039f, .018f), new(.072f, .100f, .088f), new(.036f, .060f, .020f), new(.030f, .050f, .015f), new(.105f, .016f, .018f), new(.040f, .015f, .018f), new(.060f, .102f, .025f)];
    public static readonly Vector3[] Rinde = [new(.13f, .11f, .09f), new(.17f, .165f, .15f), new(.12f, .10f, .08f), new(.12f, .10f, .08f), new(.55f, .53f, .49f), new(.13f, .10f, .075f), new(.14f, .13f, .105f), new(.12f, .085f, .062f), new(.12f, .085f, .062f), new(.15f, .13f, .115f), new(.10f, .085f, .07f), new(.10f, .075f, .06f), new(.10f, .06f, .042f), new(.10f, .08f, .07f), new(.11f, .10f, .09f), new(.12f, .095f, .075f)];
    /// <summary>Ovale Blaetter nur ganz nah und nicht bei Nadelbaeumen</summary>
    public static bool Sechs(int art, int stufe) => stufe == 0 && art is < 7 or > 10 && stufe == 0; bool sechs; readonly float breit;
    public readonly Netz16 Laub = new(), Holz = new(); Wuerfel r; readonly float fein; readonly int stufe; float viel, gross; public float Hoehe;
    readonly List<(Vector3 p, Vector3 n, Vector3 t, float l, float b, int h)> bl = new(); readonly List<(Vector3[] p, float[] r)> aeste = new();
    // hier gilt z nach oben (wie im Entwurf), erst beim Schreiben wird gedreht
    static Vector3 E(Vector3 v) => v / MathF.Max(v.Length(), 1e-9f); static Vector3 Um(Vector3 v) => new(v.X, v.Z, -v.Y); static float Sin(float x) => MathF.Sin(x);
    void Blatt(Vector3 p, Vector3 n, float l, float b, float hell, Vector3? achse = null) { n = E(n); var a = achse ?? r.N3(); var t = E(a - n * Vector3.Dot(a, n)); bl.Add((p, n, t, l, b, (int)(128 * (1 + hell + r.N() * .12f)))); }
    void Ast(Vector3 a, Vector3 b, float r0, float r1, float bieg = .12f, int n = 6) { float L = (b - a).Length(); var q = r.N3() * L * bieg; var P = new Vector3[n]; var R = new float[n]; for (int i = 0; i < n; i++) { float t = i / (n - 1f), s = Sin(t * MathF.PI); P[i] = a + (b - a) * t + q * s * .5f + new Vector3(0, 0, -L * .05f) * s; R[i] = r0 + (r1 - r0) * t; } aeste.Add((P, R)); }
    void Krone(Func<float, float, float> huelle, float H, float z0, int n, float gr, float dicht, float blattm, float flach = .72f, float stamm = .022f, float innen = .35f, float steil = .55f, float zweig = 1, float hoch = .35f)
    {
        var Z = new List<(Vector3 p, float g)>(); int tries = 0; var ma = new Vector3(1, 1, 1.25f);
        while (Z.Count < n && tries++ < n * 60) { float t = MathF.Pow(r.R(), .9f), w = r.U(0, 6.2832f), R = huelle(t, w), q = r.R() < .82f ? MathF.Pow(r.U(innen, 1), .6f) : r.U(0, .7f); var p = new Vector3(MathF.Cos(w) * R * q, Sin(w) * R * q, z0 + (H - z0) * t); float g = gr * (.65f + .7f * r.R()) * (.75f + .5f * (1 - t)); bool ok = true; foreach (var (c, k) in Z) if (((p - c) * ma).Length() <= (g + k) * .52f) { ok = false; break; } if (ok) Z.Add((p, g)); }
        float lx = r.N() * .012f * H, ly = r.N() * .012f * H; var S = new Vector3[14]; var Sr = new float[14]; for (int i = 0; i < 14; i++) { float u = i / 13f; S[i] = new(lx * u * u, ly * u * u, u * H * .86f); Sr[i] = H * stamm * MathF.Pow(1 - u, .8f) + .015f + (i == 0 ? H * stamm * .5f : 0); } aeste.Add((S, Sr)); var K = new List<(Vector3 p, float r)>(); for (int i = 0; i < 14; i++) if (S[i].Z > z0 * .55f) K.Add((S[i], Sr[i]));
        foreach (var (p, g) in Z.OrderBy(q => MathF.Sqrt(q.p.X * q.p.X + q.p.Y * q.p.Y) + q.p.Z * .15f)) { float best = 1e9f; int bi = 0; for (int i = 0; i < K.Count; i++) { var k = K[i].p; var d = (p - k) * new Vector3(1, 1, .8f); float ko = d.Length() + MathF.Max(0, k.Z - p.Z + steil * MathF.Sqrt((p.X - k.X) * (p.X - k.X) + (p.Y - k.Y) * (p.Y - k.Y))) * 1.4f; if (ko < best) { best = ko; bi = i; } } var (kp, rk) = K[bi]; float L = (p - kp).Length(), r1 = MathF.Min(rk * .72f, .018f * g + .012f * L); Ast(kp, p, r1, .012f, .14f, stufe == 2 ? 3 : 6); K.Add((kp + (p - kp) * .55f, r1 * .75f)); K.Add((p, .018f + .01f * g)); }
        foreach (var (p, g) in Z)
        {
            float hz = r.N() * .07f; int k = stufe == 2 ? 4 : 9; for (int j = 0; j < k; j++)
            {
                var d0 = E(r.N3()); d0.Z = d0.Z * .75f + .12f; float sg = g * (stufe == 2 ? r.U(.5f, .85f) : r.U(.34f, .66f)); var c = p + d0 * g * r.U(.45f, 1) * new Vector3(1, 1, flach); float mf = dicht * sg * sg * 1.35f * viel; int m = (int)(mf + r.R()); float he = r.N() * .06f; var pr = new Vector3[Math.Min(3, m)];
                for (int i = 0; i < m; i++) { float bl_; var d = E(r.N3()); float u = MathF.Pow(r.R(), .55f), za = 1 + .30f * Sin(d.X * 7 + c.X * 3) * Sin(d.Y * 7 + c.Y * 3 + d.Z * 6); var P = c + d * sg * u * za * new Vector3(1, 1, .5f + .5f * flach) + (r.R() < .25f ? r.N3() * .06f * g : default); if (i < pr.Length) pr[i] = P; float hell = .26f * (d.Z * .5f + (u - .6f)) + .14f * d0.Z + .10f * (P.Z / H - .5f) + hz + he; Blatt(P, d * .45f + d0 * .35f + r.N3() * .55f + new Vector3(0, 0, hoch), bl_ = blattm * gross * r.U(.6f, 1.3f), breit > 0 ? bl_ * breit * r.U(.88f, 1.14f) : blattm * gross * .60f * r.U(.7f, 1.3f), hell); }
                if (zweig > 0 && stufe < 2) { Ast(p, c, .010f + .006f * g, .006f, .15f, 3); if (stufe == 0) foreach (var q in pr) if (r.R() < zweig) Ast(c, q, .007f, .003f, .15f, 3); }
            }
        }
    }
    /// <summary>Lange Schoesslinge, die aus der Strauchkrone herausragen, mit Blaettern in zwei Zeilen</summary>
    void Triebe(int n, float H, float R, float blattm)
    {
        for (int i = 0; i < n; i++)
        {
            float w = r.U(0, 6.2832f), st = r.U(.15f, 1), hh = H * r.U(.75f, 1.18f) * (.55f + .45f * st); var a = new Vector3(MathF.Cos(w), Sin(w), 0); var p0 = a * R * .15f + new Vector3(0, 0, .15f); var p2 = a * R * r.U(.95f, 1.22f) * MathF.Sqrt(MathF.Max(.05f, 1.15f - st)) + new Vector3(r.N() * .1f, r.N() * .1f, hh); var p1 = (p0 + p2) / 2 + new Vector3(-a.X * .1f, -a.Y * .1f, .35f); Vector3 Q(float t) => p0 * (1 - t) * (1 - t) + p1 * 2 * t * (1 - t) + p2 * t * t - new Vector3(0, 0, .22f * t * t * t * (1.2f - st)); if (stufe < 2) for (int k = 0; k < 3; k++) Ast(Q(.4f + k * .2f), Q(.6f + k * .2f), .008f - k * .002f, .006f - k * .002f, .02f, 3);
            int m = (int)((stufe == 0 ? 34 : stufe == 1 ? 10 : 3) * (H / 2.6f)); for (int j = 0; j < m; j++) { float t = .45f + .55f * (j + r.R() * .5f) / m; var c = Q(t); var d = E(Q(MathF.Min(1, t + .02f)) - Q(t - .02f)); var s = E(Vector3.Cross(d, new Vector3(0, 0, 1)) + r.N3() * .15f) * (j % 2 * 2 - 1); float l = blattm * gross * r.U(.75f, 1.3f) * (1.15f - .5f * (t - .45f)); var ax = E(s + d * .45f + new Vector3(0, 0, .1f)); Blatt(c + ax * l * .55f, new Vector3(0, 0, 1) + r.N3() * .28f + d * .2f, l, l * .62f, .10f + .14f * (t - .5f), ax); }
        }
    }
    void Straehnen(int n, Func<float, float, float> huelle, float H, float z0, float laenge, float blattm)
    {
        if (stufe == 2) n /= 4; for (int j = 0; j < n; j++) { float t = r.U(.25f, 1), w = r.U(0, 6.2832f), R = huelle(t, w) * r.U(.45f, 1.02f); var p = new Vector3(MathF.Cos(w) * R, Sin(w) * R, z0 + (H - z0) * t); float L = MathF.Min(p.Z - .25f, laenge * r.U(.5f, 1.2f)); int m = Math.Max(2, (int)(L * 16 * MathF.Min(1, viel * 1.6f))); var aus = new Vector3(MathF.Cos(w), Sin(w), 0); Vector3 e = p; for (int i = 0; i < m; i++) { float u = (i + r.R()) / m; e = p + aus * .35f * Sin(u * 1.3f) * L * .25f + new Vector3(0, 0, -u * L) + r.N3() * .05f; Blatt(e, r.N3() + aus + new Vector3(0, 0, .3f), blattm * gross * r.U(.8f, 1.3f), blattm * gross * .30f, .15f * (1 - u), new Vector3(0, 0, -1) + r.N3() * .35f); } if (stufe == 0) Ast(p, e, .012f, .004f, .04f, 4); }
    }
    void Nadel(float H, float R, Func<float, float> form, float abst, int n, float haeng, float spitz, float luecke, float z0, float nl, float dicht, float unreg)
    {
        float z = z0 * H; var S = new Vector3[12]; var Sr = new float[12]; for (int i = 0; i < 12; i++) { float u = i / 11f; S[i] = new(0, 0, u * H); Sr[i] = H * .013f * (1 - u) + .01f + (i == 0 ? H * .006f : 0); } aeste.Add((S, Sr)); if (stufe == 2) { abst *= 1.45f; n = n * 3 / 4; } else if (stufe == 1) abst *= 1.3f;
        while (z < H * .985f)
        {
            float t = z / H, L0 = R * form(t), w0 = r.U(0, 6.28f); int k = Math.Max(4, (int)(n * (1 - t * .45f))); for (int i = 0; i < k; i++)
            {
                if (r.R() < luecke) continue; float w = w0 + i * 6.2832f / k + r.N() * .12f, L = MathF.Max(.12f, L0 * r.U(1 - unreg * 2, 1 + unreg)); var a = new Vector3(MathF.Cos(w), Sin(w), 0); var q = new Vector3(-a.Y, a.X, 0); int m = Math.Max(stufe == 2 ? 4 : 10, (int)((40 + 150 * L) * dicht * viel)); float hz = haeng * (1 - t) * L; float Prof(float u) => -hz * Sin(MathF.Min(u * 1.25f, 1.25f) * 1.35f) + spitz * L * u * u * u + .22f * L * t * u;
                for (int j = 0; j < m; j++) { float u = MathF.Pow(r.R(), .75f), v = r.U(-1, 1), bre = .42f * L * Sin(MathF.Pow(Math.Clamp(u, .03f, 1), .75f) * MathF.PI * .93f) + .10f, x = r.R(); var P = a * u * L + q * v * bre + new Vector3(0, 0, z + Prof(u) - MathF.Abs(v) * bre * .42f - x * x * .42f * MathF.Min(1, L) + r.N() * .04f); Blatt(P, new Vector3(0, 0, 1) + r.N3() * .38f + a * .35f, nl * gross * r.U(.6f, 1.2f), nl * gross * .36f * r.U(.7f, 1.2f), .55f * (u - .55f) + .12f * (t - .5f), a * .75f + q * v * .95f + new Vector3(0, 0, -.30f) + r.N3() * .16f); }
                if (stufe < 2) Ast(new(0, 0, z), a * L * .85f + new Vector3(0, 0, z + Prof(.85f)), .012f * L + .006f, .005f, .02f, 5);
            }
            z += abst * (1 - .45f * t) * r.U(.8f, 1.2f);
        }
    }
    // Blattzahl nach dem Blattflaechenindex (etwa 6): Ziel je Art und was der Entwurf ohne Bremse lieferte
    static readonly float[] ZIEL = [200, 240, 200, 90, 130, 210, 120, 1, 1, 1, 1, 170, 170, 110, 200, 75], BASIS = [795, 1596, 922, 298, 284, 557, 397, 1, 1, 1, 1, 880, 1044, 496, 999, 296];
    public Baum(int art, int spielart, int stufe)
    {
        this.stufe = stufe; fein = stufe; r = new Wuerfel(art * 131 + spielart * 7919 + 17); (viel, gross) = (ZIEL[art] / BASIS[art] * (stufe == 0 ? 1 : stufe == 1 ? .20f : .040f), stufe == 0 ? .64f : stufe == 1 ? 1.38f : 3.3f); if (stufe == 0 && art is 2 or 13 && stufe == 0) viel *= .80f; breit = stufe == 0 ? art is 2 or 13 ? .90f : .60f : 0; const float PI = MathF.PI; float P(float a, float b) => MathF.Pow(MathF.Max(a, 0), b); bool nadelig = art is >= 7 and <= 10; if (nadelig) (viel, gross) = stufe == 0 ? (2.6f, .60f) : stufe == 1 ? (.55f, 1.25f) : (.075f, 3.1f);
        float vs = 1 + (spielart - 1) * .07f; Vector3 _ = default;
        switch (art)
        {
            case 0: Krone((t, w) => 6.8f * vs * P(Sin(PI * (t * .80f + .17f)), .75f) * (1 + .18f * Sin(w * 2 + 1 + spielart) + .12f * Sin(w * 3 + t * 5)), 21, 3.4f, 84, 1.8f, 900, .23f, stamm: .020f, innen: .45f, steil: .9f); break;
            case 1: Krone((t, w) => 7.6f * vs * P(Sin(PI * (t * .78f + .20f)), .62f) * (1 + .08f * Sin(w * 3 + t * 4 + spielart)), 20, 2.6f, 125, 1.9f, 1150, .24f, stamm: .021f, innen: .6f); break;
            case 2: Krone((t, w) => 6.6f * vs * P(Sin(PI * (t * .74f + .22f)), .6f) * (1 + .10f * Sin(w * 2 + t * 3 + spielart)), 16, 2.6f, 105, 1.75f, 1000, .30f, stamm: .021f, innen: .6f); break;
            case 3: Krone((t, w) => 3.4f * vs * P(Sin(PI * (t * .72f + .24f)), .6f) * (1 + .14f * Sin(w * 3 + t * 4 + spielart)), 6, 1.5f, 48, .95f, 2100, .15f, stamm: .026f, innen: .5f); break;
            case 4: { float f(float t, float w) => 4.1f * vs * P(Sin(PI * (t * .80f + .14f)), .8f) * (1 + .15f * Sin(w * 3 + t * 6 + spielart)); Krone(f, 19, 4.2f, 66, 1.15f, 900, .17f, stamm: .013f, innen: .2f, steil: 1.2f, flach: .9f); Straehnen(900, f, 18.5f, 4, 2, .17f); break; }
            case 5: { float f(float t, float w) => 7.2f * vs * P(Sin(PI * (t * .62f + .30f)), .6f) * (1 + .10f * Sin(w * 3 + spielart)); Krone(f, 14, 5, 60, 1.5f, 700, .22f, stamm: .034f, innen: .4f); Straehnen(2300, f, 13.6f, 4.5f, 7.5f, .26f); break; }
            case 6: Krone((t, w) => 2.2f * vs * P(Sin(PI * (t * .86f + .10f)), .55f) * (1 + .12f * Sin(w * 3 + t * 9 + spielart)), 24, 1.6f, 105, 1.1f, 1150, .20f, stamm: .013f, innen: .3f, steil: 2.2f, flach: 1.5f); break;
            case 7: Nadel(26, 5.0f * vs, t => P(1 - t, .86f) * (1 + .09f * Sin(t * 37 + spielart) + .07f * Sin(t * 17 + 1)) + .02f, .74f, 9, .42f, .30f, .10f, .05f, .40f, .62f, .2f); break;
            case 8: Nadel(22, 4.1f * vs, t => P(1 - t, .93f) * (1 + .14f * Sin(t * 31 + spielart) + .10f * Sin(t * 13)) + .02f, .72f, 8, .55f, .34f, .16f, .05f, .42f, .55f, .24f); break;
            case 9: Nadel(24, 3.8f * vs, t => P(1 - P(t, 1.5f), .9f) * .95f + .03f, .78f, 8, .20f, .12f, .22f, .16f, .38f, .60f, .26f); break;
            case 10: Nadel(15, 5.2f * vs, t => P(1 - t, .66f) * (1 + .16f * Sin(t * 26 + spielart)) + .05f, .70f, 10, .10f, -.16f, .08f, .05f, .28f, 1.3f, .2f); break;
            case 11: Krone((t, w) => 2.7f * vs * P(1 - t, .62f) * (1 - .25f * MathF.Max(0, .2f - t) * 5) * (1 + .06f * Sin(w * 4 + t * 9)), 11.5f, .25f, 165, .85f, 2700, .17f, stamm: .012f, innen: .72f, steil: 1.6f, flach: 1.35f, zweig: .2f, hoch: .6f); break;
            case 12: Krone((t, w) => 4.9f * vs * P(Sin(PI * (t * .66f + .30f)), .7f) * (1 + .14f * Sin(w * 3 + t * 4 + spielart)), 8.5f, .5f, 120, 1.25f, 1900, .16f, stamm: .02f, innen: .6f, zweig: .4f, hoch: .5f); break;
            case 13: Krone((t, w) => 4.1f * vs * P(Sin(PI * (t * .66f + .28f)), .62f) * (1 + .14f * Sin(w * 3 + t * 3 + spielart)), 7, .9f, 82, 1.0f, 2000, .17f, stamm: .018f, innen: .55f, flach: .62f, hoch: .8f); break;
            case 14: Krone((t, w) => 5.8f * vs * P(Sin(PI * (t * .76f + .20f)), .62f) * (1 + .08f * Sin(w * 3 + t * 4 + spielart)), 15, 1.6f, 105, 1.65f, 1250, .22f, stamm: .02f, innen: .6f); break;
            default: Krone((t, w) => 1.75f * vs * P(Sin(PI * (t * .62f + .34f)), .55f) * (1 + .16f * Sin(w * 3 + t * 4 + spielart) + .08f * Sin(w * 5)), 2.45f, .12f, 58, .43f, 5000, .115f, stamm: .012f, innen: .45f, zweig: .6f); Triebe(34, 2.6f, 1.75f * vs, .125f); break;
        }
        // Blatt: nah ein spitzes Oval aus vier Dreiecken, sonst eine Raute; an der Mittelrippe leicht gefaltet
        sechs = Sechs(art, stufe);
        foreach (var (p, n, t, l, b, h) in bl) { if (p.Z < -.2f) continue; var s = Vector3.Cross(n, t); var x = t * l * .5f; var y = s * b * .5f; var hoch = n * b * .14f; int hh = Math.Clamp(h, 20, 255); var N = Um(n);
            if (sechs) { var yb = y * .92f; var nl = Um(E(n - s * .3f)); var nr = Um(E(n + s * .3f)); Laub.Ecke(Um(p - x), N, hh); Laub.Ecke(Um(p + yb - x * .40f + hoch), nl, hh); Laub.Ecke(Um(p + yb * .74f + x * .34f + hoch * .8f), nl, hh); Laub.Ecke(Um(p + x - n * l * .05f), Um(E(n + t * .2f)), hh); Laub.Ecke(Um(p - yb * .74f + x * .34f + hoch * .8f), nr, hh); Laub.Ecke(Um(p - yb - x * .40f + hoch), nr, hh); Hoehe = MathF.Max(Hoehe, p.Z); continue; }
            Laub.Ecke(Um(p - x), N, hh); Laub.Ecke(Um(p + y - x * .12f + hoch), Um(E(n - s * .3f)), hh); Laub.Ecke(Um(p + x), N, hh); Laub.Ecke(Um(p - y - x * .12f + hoch), Um(E(n + s * .3f)), hh); Hoehe = MathF.Max(Hoehe, p.Z); }
        int k = stufe == 0 ? 7 : stufe == 1 ? 4 : 3; if (stufe == 0 && aeste[0].r[0] > .08f) { Stamm(art, spielart, aeste[0].p, aeste[0].r); }
        foreach (var (Q, R) in aeste) { int a0 = Holz.N; int kk = R[0] > .06f && stufe == 0 ? 12 : R[0] > .08f && stufe == 1 ? 8 : R[0] < .012f ? 3 : k; for (int i = 0; i < Q.Length; i++) { var t = E(Q[Math.Min(i + 1, Q.Length - 1)] - Q[Math.Max(i - 1, 0)]); var x = E(Vector3.Cross(t, new(.31f, .95f, .02f))); var y = Vector3.Cross(t, x); for (int j = 0; j < kk; j++) { var d = x * MathF.Cos(j * 6.2832f / kk) + y * Sin(j * 6.2832f / kk); Holz.Ecke(Um(Q[i] + d * R[i]), Um(d), (int)MathF.Min(255, R[i] * 400)); } if (i > 0) for (int j = 0; j < kk; j++) { uint a = (uint)(a0 + (i - 1) * kk + j), b = (uint)(a0 + (i - 1) * kk + (j + 1) % kk); Holz.I.AddRange([a, b, b + (uint)kk, a, b + (uint)kk, a + (uint)kk]); } } }
        bl.Clear(); aeste.Clear();
    }
    static float Gz(int x, int y, int z) { uint n = (uint)x * 374761393u + (uint)y * 668265263u + (uint)z * 2147483647u + 12345; n = (n ^ n >> 13) * 1274126177u; return ((n ^ n >> 16) & 0xffff) / 65536f; }
    static float Rau(Vector3 p) { int x = (int)MathF.Floor(p.X), y = (int)MathF.Floor(p.Y), z = (int)MathF.Floor(p.Z); float a = p.X - x, b = p.Y - y, c = p.Z - z; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c); float L(int j, int k) => Gz(x, y + j, z + k) * (1 - a) + Gz(x + 1, y + j, z + k) * a; return (L(0, 0) * (1 - b) + L(1, 0) * b) * (1 - c) + (L(0, 1) * (1 - b) + L(1, 1) * b) * c; }
    /// <summary>Grobe Furchen des Stamms als Anteil am Halbmesser, je Art</summary>
    static readonly float[] FURCHE = [.10f, .035f, .07f, .09f, .04f, .16f, .11f, .06f, .06f, .035f, .10f, .16f, .18f, .06f, .035f, .04f];
    /// <summary>Unterer Stamm der vollen Vorlage: Wurzelanlaeufe, Wuelste und Furchen als echte Form; der alte Stammring beginnt erst darueber</summary>
    void Stamm(int art, int spielart, Vector3[] Q, float[] R)
    {
        float H = Q[^1].Z / .86f, r0 = R[1] + (R[1] - R[2]) * .6f, oben = MathF.Min(5.2f, Q[^1].Z * .55f), fu = FURCHE[art], ph = r.U(0, 6.28f), ph2 = r.U(0, 6.28f); int wz = 4 + r.G(3); const int W = 64; float saat = art * 13.7f + spielart * 5.1f;
        (Vector3 c, float r) An(float z) { int i = 0; while (i < Q.Length - 2 && Q[i + 1].Z < z) i++; float t = (z - Q[i].Z) / MathF.Max(1e-4f, Q[i + 1].Z - Q[i].Z); var c = Q[i] + (Q[i + 1] - Q[i]) * MathF.Max(t, 0); c.Z = z; return (c, i == 0 ? r0 + (R[1] - r0) * Math.Clamp(t, 0, 1) : R[i] + (R[i + 1] - R[i]) * t); }
        Vector3 F(float w, float z) { var (c, ra) = An(z); float h = MathF.Max(z, -.1f), a = MathF.Exp(-h / (r0 * 1.5f + .08f)), wul = MathF.Pow(.5f + .5f * MathF.Cos(w * wz + ph + .5f * MathF.Sin(w * 2 + ph2)), 1.6f); var e = new Vector3(MathF.Cos(w), Sin(w), 0); var q = new Vector3(e.X * r0 * 7 + saat, e.Y * r0 * 7, z * 1.6f); float n = Rau(q) - .5f, n2 = 1 - MathF.Abs(2 * Rau(new(e.X * r0 * 17 + saat, e.Y * r0 * 17 + 9, z * 2.4f)) - 1); ra *= 1 + a * (.16f + .85f * wul) + n * fu * 1.1f + (n2 - .5f) * fu * .7f + .05f * MathF.Cos(w * 2 + ph2 + z * .5f); return c + e * ra; }
        var zs = new List<float>(); for (float z = -.45f; z < oben;) { zs.Add(z); z += z < 1 ? .05f : .05f + (z - 1) * .035f; } zs.Add(oben); int a0 = Holz.N;
        for (int j = 0; j < zs.Count; j++) for (int i = 0; i < W; i++) { float w = i * 6.2831853f / W, z = zs[j]; var p = F(w, z); if (j == zs.Count - 1) { var (c, ra) = An(z); p = c + (p - c) * .96f; } var n = E(Vector3.Cross(F(w + .05f, z) - F(w - .05f, z), F(w, z + .02f) - F(w, z - .02f))); Holz.Ecke(Um(p), Um(n), (int)MathF.Min(255, r0 * 400)); }
        for (int j = 1; j < zs.Count; j++) for (int i = 0; i < W; i++) { uint a = (uint)(a0 + (j - 1) * W + i), b = (uint)(a0 + (j - 1) * W + (i + 1) % W); Holz.I.AddRange([a, b, b + W, a, b + W, a + W]); }
        var P2 = new List<Vector3>(); var R2 = new List<float>(); { var (c, ra) = An(oben - .12f); P2.Add(c); R2.Add(ra); } for (int i = 1; i < Q.Length; i++) if (Q[i].Z > oben + .1f) { P2.Add(Q[i]); R2.Add(R[i]); } aeste[0] = (P2.ToArray(), R2.ToArray());
    }
}
