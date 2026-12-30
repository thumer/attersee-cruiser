using System.Numerics; using System.Runtime.InteropServices;
namespace AtterseeReal;
/// <summary>Einzelhaare aus den Haarbaendern der Figur: jedes Band wird zur Leitstraehne fuer mehrere duenne Haare. Der Kopf ist starr, darum genuegt eine feste Struktur mit der Kopfmatrix.</summary>
static class Haar
{
    /// <param name="d">Ecken der Figur (40 Byte)</param><param name="stoff">Stoffnummer</param><param name="k">Punkte je Band</param><param name="mal">Haare je Band</param><param name="streu">Streuung der Wurzeln in m</param>
    public static void Dazu(List<byte[]> ecken, List<uint> ix, byte[] d, int stoff, int k, int mal, float streu, float buschel, float breite, float marke)
    {
        var o = new List<int>(); for (int a = 0; a + 40 <= d.Length; a += 40) if (BitConverter.ToUInt16(d, a + 18) == stoff) o.Add(a); int n = o.Count / (2 * k); if (stoff < 0 || n == 0 || o.Count != n * 2 * k) return;
        Vector3 P(int a) => new(BitConverter.ToSingle(d, a), BitConverter.ToSingle(d, a + 4), BitConverter.ToSingle(d, a + 8)); Vector3 N(int a) => new(BitConverter.ToInt16(d, a + 12), BitConverter.ToInt16(d, a + 14), BitConverter.ToInt16(d, a + 16));
        var r = new Random(7); float G() => MathF.Sqrt(-2 * MathF.Log(1 - r.NextSingle())) * MathF.Cos(6.2832f * r.NextSingle()); int kk = k == 5 ? 6 : 4; uint basis = (uint)(ecken.Sum(e => e.Length) / 40); var e = new byte[n * mal * kk * 2 * 40]; int z = 0; var c = new Vector3[k]; var q = new Vector3[kk]; float tief = 9; for (int i = 0; i < n; i++) { var w = P(o[i * k * 2]); if (w.Z < 0) tief = MathF.Min(tief, w.Y); }
        for (int i = 0; i < n; i++)
        {
            for (int j = 0; j < k; j++) c[j] = (P(o[(i * k + j) * 2]) + P(o[(i * k + j) * 2 + 1])) / 2; var aus = Vector3.Normalize(N(o[i * k * 2])); var t0 = Vector3.Normalize(Vector3.Cross(aus, MathF.Abs(aus.Y) < .8f ? Vector3.UnitY : Vector3.UnitX)); var b0 = Vector3.Cross(aus, t0); float lang = 0; for (int j = 1; j < k; j++) lang += Vector3.Distance(c[j], c[j - 1]);
            for (int m = 0; m < mal; m++)
            {   // im Nacken laeuft der Ansatz aus: kuerzer und duenner
                float an = c[0].Z < .01f && k == 5 ? Math.Clamp((c[0].Y - tief + .006f * G()) / .026f, 0, 1) : 1; bool weg = r.NextSingle() > .30f + .70f * an;
                bool frei = r.NextSingle() < .025f; var st = (t0 * G() + b0 * G()) * streu * (m == 0 ? .2f : 1); float zu = Math.Clamp(buschel + .25f * G(), 0, .95f) * Math.Clamp(lang / .03f, .25f, 1), kurz = (.80f + .25f * r.NextSingle()) * (r.NextSingle() < .15f ? .65f : 1) * (.45f + .55f * an) * (weg ? .02f : 1), am = lang * (frei ? .22f : .045f); var w1 = (t0 * G() + b0 * G() + aus * (frei ? MathF.Abs(G()) : .5f * G())) * am; var w2 = (t0 * G() + b0 * G() + aus * .5f * G()) * am * .4f; float ph = r.NextSingle() * 6.28f, zf = r.NextSingle(), br = breite * (.75f + .5f * r.NextSingle());
                for (int j = 0; j < kk; j++)
                {
                    float t = j / (kk - 1f), u = t * kurz * (k - 1); int a = Math.Min((int)u, k - 2); float f = u - a; var p0 = c[Math.Max(0, a - 1)]; var p1 = c[a]; var p2 = c[a + 1]; var p3 = c[Math.Min(k - 1, a + 2)];
                    var p = .5f * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f * f * f); q[j] = p + st * (1 - zu * MathF.Pow(t, .9f)) + w1 * t * MathF.Sqrt(t) + w2 * MathF.Sin(t * 6 + ph) * t - aus * (.0008f * (1 - t));
                }
                for (int j = 0; j < kk; j++)
                {
                    float t = j / (kk - 1f); var l = Vector3.Normalize(q[Math.Min(kk - 1, j + 1)] - q[Math.Max(0, j - 1)]); var v = Vector3.Normalize(Vector3.Cross(l, aus * MathF.Cos(ph * .25f - .78f) + t0 * MathF.Sin(ph * .25f - .78f) + b0 * .1f)); var vo = Vector3.Cross(v, l); if (Vector3.Dot(vo, aus) < 0) vo = -vo; float h = br * .5f * (1 - .8f * t * t * t);
                    for (int s = -1; s <= 1; s += 2) { Ecke(e.AsSpan(z, 40), q[j] + v * h * s, Vector3.Normalize(vo + v * s * 1.2f), stoff, t, marke + zf * .99f); z += 40; }
                    if (j < kk - 1) { uint a = basis + (uint)(z / 40) - 2; ix.AddRange([a, a + 1, a + 3, a, a + 3, a + 2]); }
                }
            }
        }
        ecken.Add(e);
    }
    static void Ecke(Span<byte> b, Vector3 p, Vector3 n, int stoff, float u, float v)
    {
        MemoryMarshal.Write(b, in p); var s = MemoryMarshal.Cast<byte, short>(b.Slice(12, 6)); s[0] = (short)(n.X * 32767); s[1] = (short)(n.Y * 32767); s[2] = (short)(n.Z * 32767); BitConverter.TryWriteBytes(b.Slice(18, 2), (ushort)stoff); BitConverter.TryWriteBytes(b.Slice(28, 4), u); BitConverter.TryWriteBytes(b.Slice(32, 4), v); b.Slice(36, 4).Fill(255);
    }
}
