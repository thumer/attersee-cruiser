// Feste Landschaft: Gelaende aus dem Laser-Hoehenmodell, jeder Baum einzeln, Haeuser, Ufer. Wird einmal gebaut und liegt dann in einer eigenen Struktur
using System.Numerics;
using System.Runtime.InteropServices;
using System.Text.Json;
using SkiaSharp;
using Vortice.Direct3D12;
using Vortice.DXGI;
namespace AtterseeReal;

public unsafe sealed partial class Land
{
    public int TlasSrv, Ortho, Ufer, UferT, Hoehe, Klasse, Fein; public Puf Stuecke;
    readonly Gpu G; readonly string A = Wo("app", "data"), D = Wo("daten"); readonly List<uint[]> netze = new(); int netz0; readonly List<RaytracingInstanceDescription> liste = new(); readonly List<uint> stueck = new(); public long Speicher; public int Zahl => liste.Count;
    public const int B = 2600, H = 2800, K = 128; float[] grob; readonly int[] fi = new int[K * K]; float[] fh; int nf; byte[] krone; Puf ibQ;
    internal static string Wo(params string[] t) { var o = AppContext.BaseDirectory; for (int i = 0; i < 8 && o != null; i++, o = Path.GetDirectoryName(o)) { var p = Path.Combine(new[] { o }.Concat(t).ToArray()); if (Directory.Exists(p)) return p; if (t[0] == "daten" && Directory.Exists(p = Path.Combine(o, "pc", "daten"))) return p; } throw new Exception("Ordner fehlt: " + string.Join("/", t)); }
    public static (byte[] d, int b, int h) Bild(string f) { using var b0 = SKBitmap.Decode(f) ?? throw new Exception("Bild fehlt: " + f); var inf = new SKImageInfo(b0.Width, b0.Height, SKColorType.Rgba8888, SKAlphaType.Unpremul); if (b0.ColorType == SKColorType.Rgba8888) return (b0.Bytes, b0.Width, b0.Height); using var b1 = new SKBitmap(inf); if (b0.ColorType == SKColorType.Bgra8888) { var q = b0.Bytes; for (int i = 0; i < q.Length; i += 4) (q[i], q[i + 2]) = (q[i + 2], q[i]); return (q, b0.Width, b0.Height); } b0.CopyTo(b1, SKColorType.Rgba8888); return (b1.Bytes, b1.Width, b1.Height); }
    public float Grob(float x, float z) { float u = Math.Clamp((x + 13000) / 10 - .5f, 0, B - 1.001f), v = Math.Clamp((z + 14000) / 10 - .5f, 0, H - 1.001f); int i = (int)u, j = (int)v; float a = u - i, b = v - j; int q = j * B + i; return (grob[q] * (1 - a) + grob[q + 1] * a) * (1 - b) + (grob[q + B] * (1 - a) + grob[q + B + 1] * a) * b; }
    int Kachel(float x, float z) { float u = (x + 13000) / 256, v = (z + 14000) / 256; return u < 0 || v < 0 || u >= K || v >= K ? -1 : fi[(int)v * K + (int)u]; }
    public float H_(float x, float z) => ph != null && ImPlatz(x, z) ? PlatzH(x, z) : H0(x, z);
    float H0(float x, float z) { int f = Kachel(x, z); if (f < 0) return Grob(x, z); float p = (x + 13000) % 256 * .5f, q = (z + 14000) % 256 * .5f; int i = (int)MathF.Min(p, 127), j = (int)MathF.Min(q, 127); float a = p - i, b = q - j; int k = f * 16641 + j * 129 + i; return (fh[k] * (1 - a) + fh[k + 1] * a) * (1 - b) + (fh[k + 129] * (1 - a) + fh[k + 130] * a) * b; }

    public Land(Gpu g, Bildner bild)
    {
        G = g; var uhr = System.Diagnostics.Stopwatch.StartNew(); void Zeit(string n) { Console.WriteLine($"  {n,-12} {uhr.Elapsed.TotalSeconds,5:0.0} s"); } netz0 = Bildner.NETZ_FEST;
        Lies(); for (int j = -80; j <= 80; j++) for (int i = -80; i <= 80; i++) { float x = -2856 + i * 2, z = 3372 + j * 2, w = 1 - Glatt(60, 155, MathF.Sqrt(i * i + j * j) * 2); int f = Kachel(x, z); if (f < 0 || w <= 0) continue; int q = f * 16641 + (int)MathF.Round((z + 14000) % 256 / 2) * 129 + (int)MathF.Round((x + 13000) % 256 / 2); float h = fh[q]; if (h < -.9f) fh[q] = h - (-h - .9f) * 1.6f * w; } /* Halde vor dem Badeplatz ist steiler als das Tiefenmodell */ PlatzRechnen(); StrassenLesen(); Zeit("Daten"); Bilder(bild); Zeit("Bilder"); Gelaende(); Zeit("Gelände"); Baeume(); Zeit("Bäume"); Haeuser(); Zeit("Häuser"); Uferzone(); Zeit("Ufer"); uferG = new byte[uferD.Length][]; Parallel.For(0, uferD.Length, i => { var d = uferD[i].d; var g = uferG[i] = new byte[65536]; for (int q = 0; q < 65536; q++) g[q] = (byte)(Bewachsen(d, (q / 256 * 2 * 512 + q % 256 * 2) * 4) ? 1 : 0); }); uferD = null; BewuchsBau(); Zeit("Bewuchs");
        Fertig(bild); Zeit("Struktur"); Console.WriteLine($"  Landschaft: {liste.Count:n0} Teile, {netze.Count} Netze, {Speicher / 1048576} MB");
    }
    void Lies()
    {
        Parallel.Invoke(() => { var (d, _, _) = Bild(Path.Combine(D, "boden.png")); grob = new float[B * H]; for (int i = 0; i < B * H; i++) grob[i] = (d[i * 4] * 256 + d[i * 4 + 1]) * .05f - 200; }, () => krone = Bild(Path.Combine(D, "krone.png")).d, () =>
        {
            Array.Fill(fi, -1); using var j = JsonDocument.Parse(File.ReadAllText(Path.Combine(A, "ufer_h.json"))); int sp = j.RootElement.GetProperty("spalten").GetInt32(); var l = j.RootElement.GetProperty("liste").EnumerateArray().Select(e => e.GetString().Split('_').Select(int.Parse).ToArray()).ToArray(); var (d, bw, _) = Bild(Path.Combine(A, "ufer_h.webp")); nf = l.Length; fh = new float[nf * 16641];
            for (int i = 0; i < nf; i++) { fi[l[i][1] * K + l[i][0]] = i; int ox = i % sp * 129, oy = i / sp * 129; for (int y = 0; y < 129; y++) for (int x = 0; x < 129; x++) { int q = ((oy + y) * bw + ox + x) * 4; fh[i * 16641 + y * 129 + x] = (d[q] * 256 + d[q + 1] - 1200) * .05f; } }
        });
    }
    // ---------- Bilder: Orthofoto, Uferluftbilder, Detailtexturen
    void Bilder(Bildner bild)
    {
        (byte[] d, int b, int h) or = default; var de = new byte[16][]; (byte[] d, int b, int h)[] uf = null; string[] ul = null;
        Parallel.Invoke(() => or = Bild(Path.Combine(A, "ortho_8k.jpg")), () => Parallel.For(0, 16, i => { var c = Bild(Path.Combine(D, $"detail_{i:00}.webp")).d; var h = Bild(Path.Combine(D, $"detail_{i:00}h.webp")).d; for (int q = 0; q < c.Length; q += 4) c[q + 3] = h[q]; de[i] = c; }), () => { ul = JsonSerializer.Deserialize<string[]>(File.ReadAllText(Path.Combine(A, "ufer", "liste.json"))); uf = new (byte[], int, int)[ul.Length]; Parallel.For(0, ul.Length, i => uf[i] = Bild(Path.Combine(A, "ufer", ul[i] + ".webp"))); });
        Bild o = null; G.Jetzt(() => o = bild.Mips(or.b, or.h, or.d)); Ortho = o.Srv; orB = or.b / 2; orH = or.h / 2; orthoG = new byte[orB * orH]; Parallel.For(0, orH, y => { for (int x = 0; x < orB; x++) { int q = (y * 2 * or.b + x * 2) * 4; orthoG[y * orB + x] = (byte)(Bewachsen(or.d, q) ? 1 : 0); } }); var dt = G.Textur(1024, 1024, Format.R8G8B8A8_UNorm_SRgb, false, 0, 16, true); Feld(dt, de); bild.Detailtexturen(dt);
        var ut = G.Textur(512, 512, Format.R8G8B8A8_UNorm_SRgb, false, 0, uf.Length, true); Feld(ut, uf.Select(x => x.d).ToArray()); Ufer = ut.Srv; var id = new byte[K * K * 2]; var ti = G.Textur(K, K, Format.R16_UNorm); for (int i = 0; i < ul.Length; i++) { var p = ul[i].Split('_'); int o_ = int.Parse(p[1]) * K + int.Parse(p[0]); BitConverter.TryWriteBytes(id.AsSpan(o_ * 2), (ushort)(i + 1)); uferNr[o_] = i + 1; } uferD = uf; G.Jetzt(() => { G.LadeBild(ti, id, K * 2); G.Lesen(ti); }); UferT = ti.Srv;
        // Karte: Kronenhoehe (Waldboden), 10 m
        NadelAnteil(); var kl = new byte[B * H * 2]; for (int i = 0; i < B * H; i++) { kl[i * 2] = krone[i * 4 + 2]; kl[i * 2 + 1] = nadelA[i]; } var tk = G.Textur(B, H, Format.R8G8_UNorm); G.Jetzt(() => { G.LadeBild(tk, kl, B * 2); G.Lesen(tk); }); Klasse = tk.Srv;
    }
    /// <summary>Anteil Nadelbaeume je 10-m-Feld, ueber die Nachbarschaft gemittelt: bestimmt Streu und Farbe des Waldbodens</summary>
    void NadelAnteil()
    {
        var n = new float[B * H]; var m = new float[B * H]; void Dazu(int i, int j, int art, float h) { if (i < 0 || j < 0 || i >= B || j >= H) return; int q = j * B + i; m[q] += h; if (art is >= 7 and <= 12) n[q] += h; } var T = MemoryMarshal.Cast<byte, float>(File.ReadAllBytes(Path.Combine(A, "trees.bin"))); var ar = File.ReadAllBytes(Path.Combine(A, "trees_art.bin")); for (int i = 0; i < T.Length / 4; i++) Dazu((int)((T[i * 4] + 13000) / 10), (int)((-T[i * 4 + 1] * ZV + 14000) / 10), ar[i] & 15, T[i * 4 + 3]); for (int i = 0; i < B * H; i++) if (krone[i * 4] != 0) Dazu(i % B, i / B, krone[i * 4 + 1], krone[i * 4] / 5f);
        foreach (var f in new[] { n, m }) for (int p = 0; p < 2; p++) { var t = (float[])f.Clone(); Parallel.For(1, H - 1, j => { for (int i = 1; i < B - 1; i++) { int q = j * B + i; f[q] = t[q] * .28f + (t[q - 1] + t[q + 1] + t[q - B] + t[q + B]) * .18f; } }); } nadelA = new byte[B * H]; for (int i = 0; i < B * H; i++) nadelA[i] = (byte)(m[i] < .5f ? 90 : 255 * n[i] / m[i]);
    }
    void Feld(Bild t, byte[][] d)
    {
        var st = new byte[d.Length][][]; Parallel.For(0, d.Length, i => { var l = new List<byte[]> { d[i] }; int w = t.B; while (w > 1) { l.Add(Halb(l[^1], w)); w /= 2; } st[i] = l.ToArray(); });
        for (int a = 0; a < d.Length; a += 40) G.Jetzt(() => { for (int i = a; i < Math.Min(a + 40, d.Length); i++) for (int m = 0; m < t.Mips; m++) G.LadeBild(t, st[i][m], Math.Max(1, t.B >> m) * 4, m, i); }); G.Jetzt(() => G.Lesen(t)); Speicher += (long)t.B * t.H * 4 * d.Length * 4 / 3;
    }
    static readonly float[] LIN = Enumerable.Range(0, 256).Select(i => i <= 10 ? i / 255f / 12.92f : MathF.Pow((i / 255f + .055f) / 1.055f, 2.4f)).ToArray(); static readonly byte[] SRGB = Enumerable.Range(0, 4097).Select(i => { float l = i / 4096f; return (byte)Math.Clamp((l <= .0031308f ? l * 12.92f : 1.055f * MathF.Pow(l, 1 / 2.4f) - .055f) * 255 + .5f, 0, 255); }).ToArray();
    static byte[] Halb(byte[] q, int w) { int h = w / 2; var z = new byte[h * h * 4]; for (int y = 0; y < h; y++) for (int x = 0; x < h; x++) for (int c = 0; c < 4; c++) { int a = (y * 2 * w + x * 2) * 4 + c, b = a + w * 4; z[(y * h + x) * 4 + c] = c == 3 ? (byte)((q[a] + q[a + 4] + q[b] + q[b + 4] + 2) / 4) : SRGB[(int)((LIN[q[a]] + LIN[q[a + 4]] + LIN[q[b]] + LIN[q[b + 4]]) * 1024)]; } return z; }

    // ---------- Netze und Stuecke
    int Netz(Puf vb, Puf ib, int ab, int form, int art, uint a = 0, uint b = 0) { netze.Add([(uint)vb.Srv, ib == null ? 0 : (uint)ib.Srv, (uint)ab, (uint)form, 0, (uint)art, a, b]); return netz0 + netze.Count - 1; }
    void Stueck(int netz, Puf blas, Matrix4x4 m, byte maske, uint ton = 0xffffff, uint saat = 0) { liste.Add(new RaytracingInstanceDescription { Transform = new Vortice.Mathematics.Matrix3x4(m.M11, m.M12, m.M13, m.M14, m.M21, m.M22, m.M23, m.M24, m.M31, m.M32, m.M33, m.M34), InstanceID = new Vortice.UInt24((uint)liste.Count), InstanceMask = maske, Flags = RaytracingInstanceFlags.TriangleCullDisable, AccelerationStructure = blas.Ort }); stueck.Add((uint)netz); stueck.Add(ton); stueck.Add(saat); stueck.Add(0); }
    static Matrix4x4 Ort(float x, float y, float z) { var m = Matrix4x4.Identity; m.M14 = x; m.M24 = y; m.M34 = z; return m; }
    Puf Bau_(params RaytracingGeometryDescription[] g) { var b = G.BlasFest(g); Speicher += b.N; return b; }

    // ---------- Gelaende: 256-m-Kacheln, am Ufer 2 m, sonst 10 m, weit weg 20 m; je 8 x 8 Kacheln ein Netz
    const int RAND = 8; int kx = 104, kz = 112; public bool[] nahe;
    void Gelaende()
    {
        nahe = new bool[kx * kz]; for (int z = 0; z < kz; z++) for (int x = 0; x < kx; x++) for (int dz = -9; dz <= 9 && !nahe[z * kx + x]; dz++) for (int dx = -9; dx <= 9; dx++) { int a = x + dx, b = z + dz; if (a >= 0 && b >= 0 && a < K && b < K && fi[b * K + a] >= 0) { nahe[z * kx + x] = true; break; } }
        var erg = new (List<float> v, List<uint> i, float ox, float oz)[(kx / RAND) * (kz / RAND)]; Parallel.For(0, erg.Length, r =>
        {
            int rx = r % (kx / RAND), rz = r / (kx / RAND); float ox = rx * RAND * 256 - 13000 + 1024, oz = rz * RAND * 256 - 14000 + 1024; var V = new List<float>(); var I = new List<uint>();
            for (int tz = rz * RAND; tz < (rz + 1) * RAND; tz++) for (int tx = rx * RAND; tx < (rx + 1) * RAND; tx++)
            {
                float x0 = tx * 256 - 13000, z0 = tz * 256 - 14000; if (x0 > 12990 || z0 > 13990) continue; bool f = fi[tz * K + tx] >= 0; int n = f ? 128 : nahe[tz * kx + tx] ? 26 : 13; float d = 256f / n, e = f ? 2 : 10; float hi = -999; uint a0 = (uint)(V.Count / 5); int m = n + 1; var h = new float[m * m]; for (int j = 0; j < m; j++) for (int i = 0; i < m; i++) { float x = x0 + MathF.Min(i * d, 255.999f), z = z0 + MathF.Min(j * d, 255.999f); hi = MathF.Max(hi, h[j * m + i] = f ? H_(x, z) : Grob(x, z)); } if (hi < -26) continue;
                void Ecke(int i, int j, float tief) { float x = x0 + MathF.Min(i * d, 255.999f), z = z0 + MathF.Min(j * d, 255.999f); float a = f ? H_(x - e, z) - H_(x + e, z) : Grob(x - e, z) - Grob(x + e, z), c = f ? H_(x, z - e) - H_(x, z + e) : Grob(x, z - e) - Grob(x, z + e), l = 1 / MathF.Sqrt(a * a + 4 * e * e + c * c); V.Add(x0 + i * d - ox); V.Add(h[j * m + i] - tief); V.Add(z0 + j * d - oz); int nx = (int)(a * l * 32767), ny = (int)(2 * e * l * 32767), nz = (int)(c * l * 32767); V.Add(BitConverter.Int32BitsToSingle((nx & 0xffff) | (ny << 16))); V.Add(BitConverter.Int32BitsToSingle(nz & 0xffff)); }
                for (int j = 0; j < m; j++) for (int i = 0; i < m; i++) Ecke(i, j, 0); for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { if (f && ImPlatz(x0 + i * 2 + 1, z0 + j * 2 + 1)) continue; uint a = a0 + (uint)(j * m + i), M = (uint)m; if (((i + j) & 1) == 0) I.AddRange([a, a + M, a + 1, a + 1, a + M, a + M + 1]); else I.AddRange([a, a + M, a + M + 1, a, a + M + 1, a + 1]); }
                for (int s = 0; s < 4; s++) { uint b = (uint)(V.Count / 5); for (int k = 0; k < m; k++) { var (i, j) = s == 0 ? (0, k) : s == 1 ? (n, k) : s == 2 ? (k, 0) : (k, n); Ecke(i, j, 0); Ecke(i, j, f ? 5 : 12); } for (uint k = 0; k < n; k++) { uint a = b + k * 2; I.AddRange([a, a + 1, a + 2, a + 2, a + 1, a + 3]); } }
            }
            erg[r] = (V, I, ox, oz);
        });
        long dr = 0; foreach (var (v, i, ox, oz) in erg) { if (i.Count == 0) continue; var vb = G.Fest<float>(CollectionsMarshal.AsSpan(v)); var ib = G.Fest<uint>(CollectionsMarshal.AsSpan(i)); Speicher += vb.N + ib.N; dr += i.Count / 3; Stueck(Netz(vb, ib, 0, 0, 1), Bau_(Gpu.Dreiecke(vb.Ort, 20, v.Count / 5, ib.Ort, i.Count)), Ort(ox, 0, oz), 1); } PlatzNetz(); Console.WriteLine($"  Gelände {dr / 1e6:0.0} Mio. Dreiecke");
    }

    // ---------- Baeume
    readonly (int netz, Puf blas, float hoehe)[,,] bn = new (int, Puf, float)[16, 3, 3];
    void Baeume()
    {
        const int QN = 1 << 19; var q = new uint[QN * 6]; for (uint i = 0; i < QN; i++) { uint a = i * 4, o = i * 6; q[o] = a; q[o + 1] = a + 1; q[o + 2] = a + 2; q[o + 3] = a; q[o + 4] = a + 2; q[o + 5] = a + 3; } ibQ = G.Fest<uint>(q); q = new uint[QN * 12]; for (uint i = 0; i < QN; i++) for (uint j = 0; j < 4; j++) { uint a = i * 6, o = i * 12 + j * 3; q[o] = a; q[o + 1] = a + j + 1; q[o + 2] = a + j + 2; } var ibS = G.Fest<uint>(q); var bau = new Baum[16 * 9]; Parallel.For(0, 144, i => bau[i] = new Baum(i / 9, i / 3 % 3, i % 3)); long bl = 0;
        for (int i = 0; i < 144; i++) { var b = bau[i]; bool se = Baum.Sechs(i / 9, i % 3); int je = se ? 6 : 4; var iq = se ? ibS : ibQ; if (b.Laub.N / je > QN) throw new Exception($"Zu viele Blätter: {Baum.Arten[i / 9]}"); var v = G.Fest<byte>(b.Laub.Bytes()); var h = G.Fest<byte>(b.Holz.Bytes()); var hi = G.Fest<uint>(CollectionsMarshal.AsSpan(b.Holz.I)); Speicher += v.N + h.N + hi.N; bl += b.Laub.N / je; int nr = Netz(v, iq, 0, 4, 2, (uint)(i / 9), (uint)(i % 3)); Netz(h, hi, 0, 4, 3, (uint)(i / 9), (uint)(i % 3)); bn[i / 9, i / 3 % 3, i % 3] = (nr, Bau_(Gpu.Dreiecke(v.Ort, 16, b.Laub.N, iq.Ort, b.Laub.N / je * (se ? 12 : 6)), Gpu.Dreiecke(h.Ort, 16, b.Holz.N, hi.Ort, b.Holz.I.Count)), b.Hoehe); bau[i] = null; }
        var T = MemoryMarshal.Cast<byte, float>(File.ReadAllBytes(Path.Combine(A, "trees.bin"))); var ar = File.ReadAllBytes(Path.Combine(A, "trees_art.bin")); int nah = 0; Console.WriteLine($"  {bl / 1e6:0.0} Mio. Blätter in 144 Vorlagen");
        void Baum_(float x, float z, float h, int art, int ton, uint s) { var r = new Wuerfel((int)s); int sp = r.G(3); float y = H_(x, z); if (y < -.4f || Rand(x, z) < (h < 5 ? 1.6f : 1.5f + MathF.Min(h, 22) * .11f)) return; float u = Ufernaehe(x, z); int st = u < 170 ? 0 : u < 900 ? 1 : 2; var (nr, bl_, hv) = bn[art, sp, st]; h = Math.Clamp(h, 1.2f, 46); { float gx = H_(x + 1.5f, z) - H_(x - 1.5f, z), gz = H_(x, z + 1.5f) - H_(x, z - 1.5f); y -= MathF.Min(MathF.Sqrt(gx * gx + gz * gz) / 3 * h * .045f, .9f); } /* am Hang steckt der Stammfuss auch talseitig im Boden */ float sy = h / hv, sr = sy * r.U(.86f, 1.14f) * Math.Clamp(MathF.Pow(.9f / MathF.Max(sy, .2f), .22f), .8f, 1.25f), w = r.U(0, 6.2832f), c = MathF.Cos(w) * sr, si = MathF.Sin(w) * sr; var m = new Matrix4x4(c, 0, si, x, 0, sy, 0, y - .12f, -si, 0, c, z, 0, 0, 0, 1); Stueck(nr, bl_, m, 4, (uint)Math.Clamp(128 + ton * 22 + (int)(r.N() * 19), 60, 220) | (uint)Math.Clamp(128 + (int)(r.N() * 12), 96, 160) << 8, s); if (st > 0) Fernbaum_(x, z, liste.Count - 1, art, sp, st); if (st == 0) { nah++; Laubkugel(x, y, z, h, 1); } }
        PlatzBaeume(); for (int i = 0; i < T.Length / 4; i++) if (!PlatzBaumWeg(T[i * 4], -T[i * 4 + 1] * ZV)) Baum_(T[i * 4], -T[i * 4 + 1] * ZV, T[i * 4 + 3], ar[i] & 15, (ar[i] >> 4) - 1, (uint)i * 7 + 1);
        // Unterholz: im geschlossenen Bestand am Ufer stehen Straeucher und Jungwuchs unter den Baeumen
        var dicht = new Dictionary<int, int>(); static int Dk(float x, float z) => (int)((x + 13000) / 12) + (int)((z + 14000) / 12) * 4096; for (int i = 0; i < T.Length / 4; i++) if (T[i * 4 + 3] > 5) { int k = Dk(T[i * 4], -T[i * 4 + 1] * ZV); dicht[k] = dicht.GetValueOrDefault(k) + 1; }
        int uh = 0; for (int i = 0; i < T.Length / 4; i++) { float x = T[i * 4], z = -T[i * 4 + 1] * ZV; if (T[i * 4 + 3] < 6 || PlatzBaumWeg(x, z) || Ufernaehe(x, z) >= 170) continue; int nb = 0, k = Dk(x, z); for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) nb += dicht.GetValueOrDefault(k + a + b * 4096); if (nb < 5) continue; var r = new Wuerfel(i * 13 + 5); for (int m = r.G(3) + 1; m > 0; m--) { float w = r.U(0, 6.28f), d = r.U(1.6f, 5.5f), bx = x + MathF.Cos(w) * d, bz = z + MathF.Sin(w) * d; if (PlatzBaumWeg(bx, bz) || H_(bx, bz) < .5f) continue; Baum_(bx, bz, r.U(1.2f, 2.7f), r.R() < .75f ? 15 : 3, -1, (uint)(i * 19 + m * 7 + 3)); uh++; } } Console.WriteLine($"  Unterholz: {uh:n0} Sträucher");
        for (int j = 0; j < H; j++) for (int i = 0; i < B; i++) { int o = (j * B + i) * 4; if (krone[o] == 0 || PlatzBaumWeg(i * 10 - 12995, j * 10 - 13995)) continue; uint s = (uint)(j * B + i) + 900001; var r = new Wuerfel((int)s); Baum_(i * 10 - 13000 + r.U(.5f, 9.5f), j * 10 - 14000 + r.U(.5f, 9.5f), krone[o] / 5f * r.U(.92f, 1.12f), krone[o + 1], 0, s); }
        Console.WriteLine($"  {liste.Count:n0} Bäume, davon {nah:n0} mit allen Blättern");
    }
    public static float ZV = 1; float[] un; // Abstand zum Wasser, 20-m-Raster
    float Ufernaehe(float x, float z)
    {
        const int W = 1300, HH = 1400; if (un == null) { un = new float[W * HH]; for (int j = 0; j < HH; j++) for (int i = 0; i < W; i++) un[j * W + i] = grob[(j * 2 + 1) * B + i * 2 + 1] < -.3f ? 0 : 1e6f; for (int p = 0; p < 2; p++) { for (int j = 1; j < HH; j++) for (int i = 1; i < W - 1; i++) un[j * W + i] = MathF.Min(un[j * W + i], MathF.Min(MathF.Min(un[j * W + i - 1], un[(j - 1) * W + i]) + 20, MathF.Min(un[(j - 1) * W + i - 1], un[(j - 1) * W + i + 1]) + 28)); for (int j = HH - 2; j >= 0; j--) for (int i = W - 2; i > 0; i--) un[j * W + i] = MathF.Min(un[j * W + i], MathF.Min(MathF.Min(un[j * W + i + 1], un[(j + 1) * W + i]) + 20, MathF.Min(un[(j + 1) * W + i - 1], un[(j + 1) * W + i + 1]) + 28)); } }
        return un[Math.Clamp((int)((z + 14000) / 20), 0, HH - 1) * W + Math.Clamp((int)((x + 13000) / 20), 0, W - 1)];
    }
    void Fertig(Bildner bild)
    {
        Stuecke = G.Fest<uint>(CollectionsMarshal.AsSpan(stueck)); bild.FestNetze(netze); int n = liste.Count; var ip = G.Fest<RaytracingInstanceDescription>(CollectionsMarshal.AsSpan(liste)); var e = new BuildRaytracingAccelerationStructureInputs { Type = RaytracingAccelerationStructureType.TopLevel, Layout = ElementsLayout.Array, DescriptorsCount = (uint)n, InstanceDescriptions = ip.Ort, Flags = RaytracingAccelerationStructureBuildFlags.PreferFastTrace | RaytracingAccelerationStructureBuildFlags.AllowUpdate }; var (gr, kr, up) = G.Mass(e); var t = G.Puffer(gr, true, ResourceStates.RaytracingAccelerationStructure, false); var k = G.Puffer(kr, true, roh: false); G.Jetzt(() => { G.Baue(e, t, k.Ort); G.L.ResourceBarrierUnorderedAccessView(null); }); k.R.Dispose(); (teileP, tlasP, tlasE, tlasK) = (ip, t, e, up); Console.WriteLine($"  Struktur der Teile {gr >> 20} MB, Teile {ip.N >> 20} MB, Nachführen {up >> 20} MB, {fernZellen.Values.Sum(l => l.Count):n0} Bäume mit zwei Vorlagen"); TlasSrv = G.SrvTlas(t); Speicher += gr + Stuecke.N + ip.N;
    }
}
