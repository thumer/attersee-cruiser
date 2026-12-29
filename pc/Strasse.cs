using System.Numerics;
using System.Runtime.InteropServices;
namespace AtterseeReal;

/// <summary>Landesstrassen rund um den See: Fahrbahn, Markierung, Bankett, Leitpfloecke. Lage aus OpenStreetMap (ODbL), Hoehe aus dem Gelaende.</summary>
public sealed partial class Land
{
    sealed class Zug { public Vector2[] p; public float[] y; public float b; public int k; public bool frei; }
    readonly List<(int k, float h)> eben = new();
    readonly List<Zug> zuege = new(); readonly Dictionary<int, List<(int z, int i)>> strGit = new(); const float SG = 24;
    static int Gk(float x, float z) => (int)((x + 13000) / SG) + (int)((z + 14000) / SG) * 4096;
    void StrassenLesen()
    {
        var d = File.ReadAllBytes(Path.Combine(D, "strassen.bin")); int o = 4; int I() { o += 4; return BitConverter.ToInt32(d, o - 4); } float Fl_() { o += 4; return BitConverter.ToSingle(d, o - 4); }
        for (int n = BitConverter.ToInt32(d, 0); n > 0; n--)
        {
            int m = I(); var z = new Zug { b = Fl_(), k = (int)Fl_(), frei = Fl_() > .5f, p = new Vector2[m] }; for (int i = 0; i < m; i++) z.p[i] = new(Fl_(), Fl_());
            // Am vermessenen Badeplatz schliesst die Strasse an die genaue Fahrbahn an
            for (int i = 0; i + 1 < m; i++) { bool a = ImPlatz(z.p[i].X, z.p[i].Y, 3.6f), b = ImPlatz(z.p[i + 1].X, z.p[i + 1].Y, 3.6f); if (a == b) continue; int s = a ? i + 1 : i, r = a ? 1 : -1; var q = z.p[s]; float best = 1e9f; Vector2 off = default; for (int j = 0; j + 1 < STRASSE.Length; j++) { var e = STRASSE[j + 1] - STRASSE[j]; float t = Math.Clamp(Vector2.Dot(q - STRASSE[j], e) / e.LengthSquared(), 0, 1); var v = STRASSE[j] + e * t - q; if (v.Length() < best) { best = v.Length(); off = v; } } if (best > 8) continue; float L = 0; for (int j = s; j >= 0 && j < m && L < 80; j += r) { if (j != s) L += (z.p[j] - z.p[j - r]).Length(); if (!ImPlatz(z.p[j].X, z.p[j].Y, 3.6f)) z.p[j] += off * (1 - Glatt(0, 80, L)); } }
            for (int i = 0; i + 1 < m; i++) foreach (int k in new HashSet<int> { Gk(z.p[i].X, z.p[i].Y), Gk(z.p[i + 1].X, z.p[i + 1].Y) }) { if (!strGit.TryGetValue(k, out var l)) strGit[k] = l = new(); l.Add((zuege.Count, i)); }
            zuege.Add(z);
        }
        Profil(); Einschneiden();
    }
    /// <summary>Laengsprofil je Zug: geglaettetes Gelaende; Nebenstrassen laufen an der Einmuendung auf die Hoehe der groesseren aus</summary>
    void Profil()
    {
        Parallel.ForEach(zuege, w => { int n = w.p.Length; var h = new float[n]; float hb = w.b / 2 * .7f; for (int i = 0; i < n; i++) { var d = Vector2.Normalize(w.p[Math.Min(i + 1, n - 1)] - w.p[Math.Max(i - 1, 0)]); var q = new Vector2(-d.Y, d.X) * hb; h[i] = (H_(w.p[i].X, w.p[i].Y) * 2 + H_(w.p[i].X + q.X, w.p[i].Y + q.Y) + H_(w.p[i].X - q.X, w.p[i].Y - q.Y)) / 4; } for (int m = 0; m < 3; m++) { var g = new float[n]; for (int i = 0; i < n; i++) { float a = 0, c = 0; for (int j = Math.Max(0, i - 4); j <= Math.Min(n - 1, i + 4); j++) { float v = 5 - Math.Abs(j - i); a += h[j] * v; c += v; } g[i] = a / c; } h = g; } for (int i = 0; i < n; i++) if (ImPlatz(w.p[i].X, w.p[i].Y)) h[i] = H_(w.p[i].X, w.p[i].Y); w.y = h; });
        foreach (int n in Enumerable.Range(0, zuege.Count).OrderBy(i => zuege[i].k).ThenByDescending(i => zuege[i].p.Length))
        {
            var w = zuege[n]; int m = w.p.Length; if (m < 3) continue; foreach (bool vorn in new[] { true, false })
            {
                int e = vorn ? 0 : m - 1; float best = 2.5f, yy = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (strGit.TryGetValue(Gk(w.p[e].X + i * SG, w.p[e].Y + j * SG), out var l)) foreach (var (o, s) in l) { if (o == n || zuege[o].k > w.k || zuege[o].k == w.k && zuege[o].p.Length < m) continue; var z = zuege[o]; var d = z.p[s + 1] - z.p[s]; float t = Math.Clamp(Vector2.Dot(w.p[e] - z.p[s], d) / MathF.Max(d.LengthSquared(), 1e-4f), 0, 1), a = (z.p[s] + d * t - w.p[e]).Length(); if (a < best) { best = a; yy = Mix(z.y[s], z.y[s + 1], t); } }
                if (best > 2.4f) continue; float dy = yy - w.y[e], L = 0; for (int i = e, r = vorn ? 1 : -1; i >= 0 && i < m && L < 45; i += r) { if (i != e) L += (w.p[i] - w.p[i - r]).Length(); w.y[i] += dy * (1 - Glatt(6, 45, L)); }
            }
        }
    }
    /// <summary>Strassenbett: Gelaende im 2-m-Raster auf Fahrbahnhoehe, daneben Einschnitt oder Damm mit natuerlicher Boeschung. Das Wasser bleibt unberuehrt.</summary>
    void Einschneiden()
    {
        var ab = new float[fh.Length]; var zi = new float[fh.Length]; var au = new bool[fh.Length]; Array.Fill(ab, 1e9f); const float R = 11;
        foreach (var w in zuege) for (int s = 0; s + 1 < w.p.Length; s++)
        {
            Vector2 a = w.p[s], b = w.p[s + 1], d = b - a; float hb = w.b / 2, q = hb + R, L2 = MathF.Max(d.LengthSquared(), 1e-4f), x0 = MathF.Min(a.X, b.X) - q, x1 = MathF.Max(a.X, b.X) + q, z0 = MathF.Min(a.Y, b.Y) - q, z1 = MathF.Max(a.Y, b.Y) + q;
            for (int kz = Math.Max(0, (int)((z0 + 14000) / 256)); kz <= Math.Min(K - 1, (int)((z1 + 14000) / 256)); kz++) for (int kx = Math.Max(0, (int)((x0 + 13000) / 256)); kx <= Math.Min(K - 1, (int)((x1 + 13000) / 256)); kx++)
            {
                int f = fi[kz * K + kx]; if (f < 0) continue; float X = kx * 256 - 13000, Z = kz * 256 - 14000; int i0 = Math.Max(0, (int)MathF.Ceiling((x0 - X) / 2)), i1 = Math.Min(128, (int)((x1 - X) / 2)), j0 = Math.Max(0, (int)MathF.Ceiling((z0 - Z) / 2)), j1 = Math.Min(128, (int)((z1 - Z) / 2));
                for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { var p = new Vector2(X + i * 2, Z + j * 2) - a; float t = Math.Clamp(Vector2.Dot(p, d) / L2, 0, 1), dd = (p - d * t).Length() - hb; int k = f * 16641 + j * 129 + i; if (dd < ab[k]) { ab[k] = dd; zi[k] = Mix(w.y[s], w.y[s + 1], t); } }
            }
        }
        var fl = new int[nf]; for (int i = 0; i < K * K; i++) if (fi[i] >= 0) fl[fi[i]] = i;
        for (int k = 0; k < fh.Length; k++)
        {
            float d = ab[k]; if (d > R) continue; int f = fl[k / 16641], o = k % 16641; float x = f % K * 256 - 13000 + o % 129 * 2, z = f / K * 256 - 14000 + o / 129 * 2; float h = fh[k]; if (h < .3f) continue; float pr = MathF.Max(MathF.Max(PX - x, x - PX - 104), MathF.Max(PZ - z, z - PZ - 104)), w = Glatt(0, 9, pr); if (w <= 0) continue;
            float e = MathF.Max(0, d - 1.6f), t = zi[k] - .02f, g = Math.Clamp(h, t - e * 1.1f, t + e * .85f); g = Mix(h, g, w * (1 - Glatt(R - 3, R, d))); if (d < 1.6f || MathF.Abs(g - h) > .024f) { fh[k] = g; eben.Add((k, g + (d < .6f ? .05f * w : 0))); }
        }
    }
    /// <summary>Dieselben Hoehen fuer den Spielkern, damit man auf der Strasse auch wirklich auf ihr geht</summary>
    void StrassenAn(Kern k)
    {
        for (int i = 0; i < eben.Count; i += 3) { var a = new double[7]; for (int j = 0; j < 3; j++) { var e = eben[Math.Min(i + j, eben.Count - 1)]; a[j * 2] = e.k; a[j * 2 + 1] = Math.Round(e.h * 20); } if (k.Test("boden", a) == 0) { Console.WriteLine("  Straßenhöhen: Kern hat noch keine Höhen"); return; } }
    }
    /// <summary>Abstand zum Fahrbahnrand (negativ auf der Fahrbahn), gross wenn keine Strasse in der Naehe ist</summary>
    float Rand(float x, float z)
    {
        float b = 99; var q = new Vector2(x, z); for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (strGit.TryGetValue(Gk(x + i * SG, z + j * SG), out var l)) foreach (var (n, s) in l) { var w = zuege[n]; var a = w.p[s]; var d = w.p[s + 1] - a; float t = Math.Clamp(Vector2.Dot(q - a, d) / MathF.Max(d.LengthSquared(), 1e-4f), 0, 1); b = MathF.Min(b, (a + d * t - q).Length() - w.b / 2); } return b;
    }
    void StrassenBau()
    {
        long vor = 0; uint asph = F(.046f, .047f, .049f), asph2 = F(.066f, .065f, .064f), weiss = F(.60f, .60f, .58f), dunkel = F(.02f, .02f, .02f); var r = new Wuerfel(515); int nr = 0;
        foreach (var w in zuege)
        {
            var p = w.p; int n = p.Length; if (n < 2) continue; nr++; var q = new Vector2[n]; var L = new float[n]; float hb = w.b / 2, dy = .055f + (2 - w.k) * .006f + nr % 3 * .0015f; int st = Math.Max(4, (int)MathF.Ceiling(w.b / 2.6f) * 2); uint fa = w.k == 0 ? asph : w.k == 1 ? Ton(asph, ref r, .12f) : Ton(asph2, ref r, .15f);
            for (int i = 0; i < n; i++) { var d = Vector2.Normalize(p[Math.Min(i + 1, n - 1)] - p[Math.Max(i - 1, 0)]); q[i] = new(-d.Y, d.X); if (i > 0) L[i] = L[i - 1] + (p[i] - p[i - 1]).Length(); }
            var gl = w.y;
            Vector3 O(int i, float s, float y) { var o = p[i] + q[i] * s; float h = H_(o.X, o.Y), g = gl[i] + dy - MathF.Abs(s) * .018f; return new(o.X, (MathF.Abs(s) > hb + .01f ? Mix(MathF.Max(g, h + .02f), h + (MathF.Abs(s) > hb + 1 ? -.05f : .03f), Math.Clamp((MathF.Abs(s) - hb) / .9f, 0, 1)) : Kachel(o.X, o.Y) >= 0 && !ImPlatz(o.X, o.Y, -9) ? g : MathF.Max(g, h + .03f)) + y, o.Y); }
            void Band(float s0, float s1, int stu, float y, int m, uint f, Func<int, bool> an) { for (int i = 0; i + 1 < n; i++) { if (ImPlatz(p[i].X, p[i].Y, 3.6f) && ImPlatz(p[i + 1].X, p[i + 1].Y, 3.6f) || !an(i)) continue; var k = Stelle(p[i].X, p[i].Y); for (int j = 0; j < stu; j++) { float a = Mix(s0, s1, j / (float)stu), b = Mix(s0, s1, (j + 1) / (float)stu); var (e, g, h, c) = (O(i, a, y), O(i, b, y), O(i + 1, b, y), O(i + 1, a, y)); if (Vector3.Cross(g - e, h - e).Y > 0) k.Vier(e, g, h, c, m, f); else k.Vier(c, h, g, e, m, f); vor += 2; } } }
            Band(-hb, hb, st, 0, 16, fa, _ => true); Band(-hb - 1.4f, -hb, 4, 0, 20, F(.2f, .19f, .16f), _ => true); Band(hb, hb + 1.4f, 4, 0, 20, F(.2f, .19f, .16f), _ => true);
            if (w.k < 2 && w.b > 5.5f) foreach (float s in new[] { -hb + .22f, hb - .22f }) Band(s - .06f, s + .06f, 1, .004f, 17, weiss, _ => true);
            if (w.b > 5.5f && (w.k < 2 || w.frei)) { float m = w.b > 8.5f ? hb - 3.5f : 0; Band(m - .06f, m + .06f, 1, .004f, 17, weiss, i => L[i] % 12 < 7.5f); if (w.b > 8.5f) Band(m - 3.1f, m - 2.98f, 1, .004f, 17, weiss, i => L[i] % 12 < 7.5f); }
            if (w.frei && w.k < 2) for (int i = 4; i < n - 4; i++) { if ((int)(L[i] / 33) == (int)(L[i - 1] / 33) || ImPlatz(p[i].X, p[i].Y, -6) || Kachel(p[i].X, p[i].Y) < 0) continue; foreach (float s in new[] { -hb - .75f, hb + .75f }) { var o = p[i] + q[i] * s; if (Rand(o.X, o.Y) < .5f) continue; var c = new Vector3(o.X, H_(o.X, o.Y), o.Y); var l = new Vector3(q[i].Y, 0, -q[i].X); var k = Stelle(o.X, o.Y); var a = new Vector3(q[i].X, 0, q[i].Y); k.Kiste(c + HOCH * .45f, l * .05f, HOCH * .52f, a * .06f, RAHMEN, F(.62f, .62f, .60f)); k.Kiste(c + HOCH * .80f, l * .052f, HOCH * .09f, a * .062f, RAHMEN, dunkel); } }
        }
        Console.WriteLine($"  Straßen: {zuege.Sum(z => z.p.Length * 4L) / 1000} km, {vor / 1e6:0.0} Mio. Dreiecke");
    }
}
