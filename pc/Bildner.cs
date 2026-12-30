// Der Path-Tracer: baut aus der Mitschrift des Spielkerns und der festen Landschaft die Szene, rechnet sie und entrauscht sie
using System.Numerics;
using System.Runtime.InteropServices;
using Vortice.Direct3D12;
using Vortice.DXGI;
namespace AtterseeReal;

public unsafe sealed partial class Bildner : IDisposable
{
    public readonly Gpu G; public readonly Ngx N; public Land Land; public int B, H, ZB, ZH; public bool RR; public int Guete = 0, Proben = 1; public float Belichtung = 1; public string Meldung = "";
    // Shader
    ID3D12PipelineState pPfad, pDurch, pMehr, pRausch, pKarte, pSchatten, pMip, pKugel, pStart, pLauf, pFft, pFftB, pRaus, pWMip, pBSchritt, pBRaus, pBSchaum, pMess, pRunter, pRauf, pEnde, pHaut, pGast, pDelle;
    // Bilder
    Bild farbe, albD, albS, norm, tiefe, bew, weite, aus, lut, mehr, himmel, himmelNeu, rausch3, rauschF, wolkS, wStart, wAus, wFft, bugZ, bugF, bug, schaumA, schaumB; public Bild Ende; readonly List<Bild> glanz = new(); Bild leer, detail; Puf shP, messP, netzP, stoffP, instP, bugP; readonly Puf[] rueck = new Puf[2];
    int himmelZeile; bool himmelDa, neu = true, bugNeu = true; int bildNr; float messung = -3; float sWolke = -9, sEl = -9, sDunst = 1; readonly float[] sh = new float[36]; double fenX, fenY; Vector3 cAlt; Matrix4x4 vpAlt; int stoffStand = -1; double zeitAlt;
    const int HB = 4096, HH = 1024, WN = 512, BN = 1024;
    static uint U(float f) => BitConverter.SingleToUInt32Bits(f);

    public Bildner(Gpu g)
    {
        G = g; N = new Ngx(g.D); var u = System.Diagnostics.Stopwatch.StartNew(); var t = new List<Task>(); void P(Action a) => t.Add(Task.Run(a));
        P(() => pPfad = G.Rechner("pfad.hlsl")); foreach (var (n, s) in new (string, Action<ID3D12PipelineState>)[] { ("durchlass", x => pDurch = x), ("mehrfach", x => pMehr = x), ("rausch", x => pRausch = x), ("karte", x => pKarte = x), ("schattenkarte", x => pSchatten = x), ("mipmap", x => pMip = x), ("kugelf", x => pKugel = x) }) P(() => s(G.Rechner("himmel.hlsl", n)));
        foreach (var (n, s) in new (string, Action<ID3D12PipelineState>)[] { ("start", x => pStart = x), ("lauf", x => pLauf = x), ("fft", x => pFft = x), ("raus", x => pRaus = x), ("mip", x => pWMip = x), ("bschritt", x => pBSchritt = x), ("braus", x => pBRaus = x), ("bschaum", x => pBSchaum = x) }) P(() => s(G.Rechner("wellen.hlsl", n))); P(() => pFftB = G.Rechner("wellen.hlsl", "fft", "GN=1024"));
        foreach (var (n, s) in new (string, Action<ID3D12PipelineState>)[] { ("messen", x => pMess = x), ("runter", x => pRunter = x), ("rauf", x => pRauf = x), ("ende", x => pEnde = x) }) P(() => s(G.Rechner("schluss.hlsl", n))); P(() => pHaut = G.Rechner("haut.hlsl", "haut")); P(() => pGast = G.Rechner("haut.hlsl", "gast")); P(() => pDelle = G.Rechner("haut.hlsl", "delle")); EffektShader(P); Task.WaitAll(t.ToArray()); Console.WriteLine($"Shader {u.Elapsed.TotalSeconds:0.0} s");
        const Format HDR = Format.R16G16B16A16_Float; lut = G.Textur(256, 64, HDR, true); mehr = G.Textur(32, 32, HDR, true); himmel = G.Textur(HB, HH, HDR, true, 7); himmelNeu = G.Textur(HB, HH, HDR, true); rausch3 = G.Textur(128, 128, Format.R8G8B8A8_UNorm, true, 1, 128); rauschF = G.Textur(32, 32, Format.R8G8B8A8_UNorm, true, 1, 32); wolkS = G.Textur(512, 512, Format.R16_Float, true);
        wStart = G.Textur(WN, WN, Format.R32G32B32A32_Float, true, 1, 3, true); wFft = G.Textur(WN, WN, Format.R32G32B32A32_Float, true, 1, 3, true); wAus = G.Textur(WN, WN, HDR, true, 10, 3, true); bugZ = G.Textur(BN, BN, Format.R32G32B32A32_Float, true, 1, 1, true); bugF = G.Textur(BN, BN, Format.R32G32B32A32_Float, true, 1, 1, true); bug = G.Textur(BN, BN, HDR, true); schaumA = G.Textur(BN, BN, Format.R16G16_Float, true); schaumB = G.Textur(BN, BN, Format.R16G16_Float, true);
        shP = G.Puffer(256, true); messP = G.Puffer(16, true); netzP = G.Puffer(32 * 60000, name: "Netze"); stoffP = G.Puffer(256 * 80); instP = G.Puffer(128 * 8192); bugP = G.Puffer(256); leer = G.Textur(4, 4, Format.R8G8B8A8_UNorm, false, 1, 1); detail = G.Textur(4, 4, Format.R8G8B8A8_UNorm, false, 1, 16, true);
        for (int i = 0; i < 2; i++) rueck[i] = new Puf { R = G.D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Readback), HeapFlags.None, ResourceDescription.Buffer(256), ResourceStates.CopyDest) };
        G.Jetzt(() => { var gr = new byte[64]; Array.Fill(gr, (byte)128); G.LadeBild(leer, gr, 16); for (int i = 0; i < 16; i++) G.LadeBild(detail, gr, 16, 0, i); G.Lesen(leer, detail); });
        G.Jetzt(() => { G.Schreiben(rausch3, rauschF, wStart); G.Rechne(pRausch, 0, [(uint)rausch3.U, 0, 0, 0, U(128)], 32, 32, 32); G.Rechne(pRausch, 0, [(uint)rauschF.U, 0, 0, 0, U(32)], 8, 8, 8); G.Rechne(pStart, 0, [(uint)wStart.U, 0, WN, 0], WN / 8, WN / 8, 3); G.Lesen(rausch3, rauschF, wStart); });
    }
    public void Detailtexturen(Bild d) { detail = d; }
    public void Groesse(int zb, int zh, float teiler)
    {
        G.WarteAlle(); foreach (var b in new[] { farbe, albD, albS, norm, tiefe, bew, weite, aus, Ende }.Concat(glanz)) G.Weg(b); glanz.Clear(); ZB = zb; ZH = zh; B = Math.Max(64, (int)Math.Round(zb / teiler)); H = Math.Max(64, (int)Math.Round(zh / teiler)); const Format HDR = Format.R16G16B16A16_Float;
        farbe = G.Textur(B, H, HDR, true, malen: true); albD = G.Textur(B, H, HDR, true); albS = G.Textur(B, H, HDR, true); norm = G.Textur(B, H, HDR, true); tiefe = G.Textur(B, H, Format.R32_Float, true); bew = G.Textur(B, H, Format.R16G16_Float, true); weite = G.Textur(B, H, Format.R16_Float, true); aus = G.Textur(ZB, ZH, HDR, true, malen: true); Ende = G.Textur(ZB, ZH, Format.R8G8B8A8_UNorm, true);
        int w = ZB / 2, h = ZH / 2; for (int i = 0; i < 6 && w > 8 && h > 8; i++, w /= 2, h /= 2) { glanz.Add(G.Textur(w, h, Format.R11G11B10_Float, true)); glanz.Add(G.Textur(w, h, Format.R11G11B10_Float, true)); }
        RR = false; int g = teiler <= 1.01f ? 5 : teiler <= 1.55f ? 2 : teiler <= 1.75f ? 1 : teiler <= 2.1f ? 0 : 3; if (N.Da) G.Jetzt(() => RR = N.Lege(G.L, B, H, ZB, ZH, g, 0)); if (!RR) Meldung = "Entrauscher fehlt: " + N.Fehler; neu = true;
    }

    // ---------- bewegliche Szene
    sealed class VbG { public Puf P; public int Fassung = -1, Schritt, Ecken; public Puf Ib; public int IFassung = -1; } readonly Dictionary<int, VbG> vbs = new(), ibs = new();
    sealed class BlasG { public Puf P; public int Netz, Fassung = -1; public bool Weich; } readonly Dictionary<(int, int, int), BlasG> blas = new();
    readonly List<uint[]> netze = new(); bool netzNeu; readonly Dictionary<(int, int, int, int, int), Matrix4x4> altM = new(), neuM = new(); Puf tlas; int tlasSrv = -1; Puf hautA, hautB, knP, hautBlas; readonly Dictionary<int, Bild> texe = new(); readonly Dictionary<int, int> texF = new(); readonly byte[] instD = new byte[128 * 8192]; readonly List<RaytracingInstanceDescription> liste = new();
    public const int NETZ_FEST = 20000; public void FestNetze(List<uint[]> l) { var d = l.SelectMany(x => x).ToArray(); G.Jetzt(() => { G.Schranke(netzP, ResourceStates.CopyDest); G.Lade(netzP, (ReadOnlySpan<uint>)d, NETZ_FEST * 32L); G.Schranke(netzP, ResourceStates.NonPixelShaderResource); }); }
    int NetzNeu(uint[] n) { netze.Add(n); netzNeu = true; return netze.Count - 1; }
    void NetzSetze(int i, uint[] n) { if (!netze[i].AsSpan().SequenceEqual(n)) { netze[i] = n; netzNeu = true; } }
    Puf Lager(Dictionary<int, VbG> d, int nr, Speicher s, out bool neuer) { if (!d.TryGetValue(nr, out var v)) d[nr] = v = new VbG(); neuer = v.Fassung != s.Fassung; if (neuer) { if (v.P == null || v.P.N < s.D.Length) { G.Weg(v.P); v.P = G.Puffer(s.D.Length); } G.Schranke(v.P, ResourceStates.CopyDest); G.Lade(v.P, s.D); G.Schranke(v.P, ResourceStates.NonPixelShaderResource); v.Fassung = s.Fassung; } return v.P; }
    static Matrix4x4 M(float[] m) => new(m[0], m[4], m[8], m[12], m[1], m[5], m[9], m[13], m[2], m[6], m[10], m[14], 0, 0, 0, 1); // Zeilen
    int TexNr(Kern k, int t) { var x = t > 0 ? k.Tex(t) : null; if (x?.D == null) return leer.Srv; if (!texe.TryGetValue(t, out var b) || texF[t] != x.Fassung) { if (b != null) G.Weg(b); b = Mips(x.B, x.H, x.D); texe[t] = b; texF[t] = x.Fassung; } return b.Srv; }
    /// <summary>sRGB-Textur mit Stufen</summary>
    public Bild Mips(int w, int h, byte[] d) { var b = G.Textur(w, h, Format.R8G8B8A8_UNorm_SRgb, false, 0); var q = d; int m = 0; float[] lin = new float[256]; for (int i = 0; i < 256; i++) lin[i] = i <= 10 ? i / 255f / 12.92f : MathF.Pow((i / 255f + .055f) / 1.055f, 2.4f); while (true) { G.LadeBild(b, q, w * 4, m); if (++m >= b.Mips) break; int w2 = Math.Max(1, w / 2), h2 = Math.Max(1, h / 2); var z = new byte[w2 * h2 * 4]; int W = w, HH_ = h; var q0 = q; Parallel.For(0, h2, y => { for (int x = 0; x < w2; x++) for (int c = 0; c < 4; c++) { int x0 = Math.Min(x * 2, W - 1), x1 = Math.Min(x * 2 + 1, W - 1), y0 = Math.Min(y * 2, HH_ - 1), y1 = Math.Min(y * 2 + 1, HH_ - 1); int a = q0[(y0 * W + x0) * 4 + c], b1 = q0[(y0 * W + x1) * 4 + c], c1 = q0[(y1 * W + x0) * 4 + c], d1 = q0[(y1 * W + x1) * 4 + c]; if (c == 3) z[(y * w2 + x) * 4 + 3] = (byte)((a + b1 + c1 + d1 + 2) / 4); else { float l = (lin[a] + lin[b1] + lin[c1] + lin[d1]) / 4; z[(y * w2 + x) * 4 + c] = (byte)Math.Clamp((l <= .0031308f ? l * 12.92f : 1.055f * MathF.Pow(l, 1 / 2.4f) - .055f) * 255 + .5f, 0, 255); } } }); q = z; w = w2; h = h2; } G.Lesen(b); return b; }

    void Baue(Kern k)
    {
        liste.Clear(); neuM.Clear(); var weich = new List<(BlasG, RaytracingGeometryDescription[])>(); int ni = 0; var zahl = new Dictionary<(int, int, int, int), int>(); var L = G.L;
        void Stueck(int netz, Matrix4x4 m, (int, int, int, int) key, byte maske, ulong bl, float art, float russ, Vector4 F, Vector4 D, Vector4 X, bool zwei)
        {
            if (ni >= 8190 || bl == 0) return; zahl.TryGetValue(key, out var z); zahl[key] = z + 1; var k5 = (key.Item1, key.Item2, key.Item3, key.Item4, z); neuM[k5] = m; if (!altM.TryGetValue(k5, out var a) || new Vector3(a.M14 - m.M14 + (cAlt.X - C.X), a.M24 - m.M24, a.M34 - m.M34 + (cAlt.Z - C.Z)).Length() > 4) { a = m; a.M14 += C.X - cAlt.X; a.M34 += C.Z - cAlt.Z; }
            var f = MemoryMarshal.Cast<byte, float>(instD.AsSpan(ni * 128, 128)); f[0] = a.M11; f[1] = a.M12; f[2] = a.M13; f[3] = a.M14; f[4] = a.M21; f[5] = a.M22; f[6] = a.M23; f[7] = a.M24; f[8] = a.M31; f[9] = a.M32; f[10] = a.M33; f[11] = a.M34; MemoryMarshal.Cast<float, uint>(f)[12] = (uint)netz; f[13] = art; f[14] = russ; f[15] = 0; void V(int i, Vector4 v) { var g = MemoryMarshal.Cast<byte, float>(instD.AsSpan(ni * 128, 128)); g[i] = v.X; g[i + 1] = v.Y; g[i + 2] = v.Z; g[i + 3] = v.W; } V(16, F); V(20, D); V(24, X);
            liste.Add(new RaytracingInstanceDescription { Transform = new Vortice.Mathematics.Matrix3x4(m.M11, m.M12, m.M13, m.M14, m.M21, m.M22, m.M23, m.M24, m.M31, m.M32, m.M33, m.M34), InstanceID = new Vortice.UInt24((uint)ni), InstanceMask = maske, Flags = RaytracingInstanceFlags.TriangleCullDisable, AccelerationStructure = bl }); ni++;
        }
        // Flottenteile ganz aus durchsichtigem Glas (Name am Stoff der ersten Ecke) werfen keinen vollen Schatten
        static bool Glasig(Kern k, Zug z) { var v = k.Vao(z.Vao); var vs = k.Puffer(v.A[0].B); var ip = k.Puffer(v.Index); int e = z.Ab * 4 + 4 <= ip.D.Length ? BitConverter.ToInt32(ip.D, z.Ab * 4) * v.A[0].Schritt + 18 : -1; if (e < 0 || e + 2 > vs.D.Length) return false; int m = BitConverter.ToUInt16(vs.D, e); return m < k.Stoffnamen.Count && k.Stoffnamen[m] is "f:glasscheibe" or "f:glas_trinken"; }
        BlasG Hol(int vao, int ab, int n, out bool neuer)
        {
            var v = k.Vao(vao); var vs = k.Puffer(v.A[0].B); var ip = k.Puffer(v.Index); var vb = Lager(vbs, v.A[0].B, vs, out _); var ib = Lager(ibs, v.Index, ip, out _); int beule = 0; if (dellen.TryGetValue(v.A[0].B, out var dl) && dl.An) { vb = dl.V; beule = dl.Stand; } int s = v.A[0].Schritt, f = s == 20 ? 0 : s == 28 ? 1 : 2; var key = (vao, ab, n); neuer = false; if (!blas.TryGetValue(key, out var b)) { blas[key] = b = new BlasG(); b.Netz = NetzNeu([(uint)vb.Srv, (uint)ib.Srv, (uint)ab, (uint)f, 0, 0, 0, 0]); }
            NetzSetze(b.Netz, [(uint)vb.Srv, (uint)ib.Srv, (uint)ab, (uint)f, 0, 0, 0, 0]); int fa = vs.Fassung * 65537 + ip.Fassung + beule * 7919; if (b.Fassung != fa) { bool fest = b.Fassung == -1 && !b.Weich; if (!fest) b.Weich = true; b.Fassung = fa; var g = new[] { Gpu.Dreiecke(vb.Ort, s, vs.D.Length / s, ib.Ort + (ulong)ab * 4, n) }; weich.Add((b, g)); neuer = true; } return b;
        }
        // Figur: ein Skelett, zusammenhaengende Bereiche
        var fig = k.Zuege.Where(z => z.Art == Art.Figur && z.Durch == 0).OrderBy(z => z.Ab).ToList(); var figD = k.Zuege.Where(z => z.Art == Art.Figur && z.Durch == 1).ToList(); RaytracingGeometryDescription[] fg = null, fgD = null; int fN0 = -1, fN1 = -1;
        if (fig.Count > 0)
        {
            var v = k.Vao(fig[0].Vao); var vs = k.Puffer(v.A[0].B); if (hemdRoh != null) { var st = new HashSet<int>(); for (int i = 0; i < k.Stoffnamen.Count; i++) if (k.Stoffnamen[i].StartsWith("e:kopf_")) st.Add(i); Unterziehen(hemdRoh, hemdN, vs.D, st); int hw = k.Stoffnamen.IndexOf("e:hemd_weiss"); for (int o = 0; o + 40 <= vs.D.Length; o += 40) if (BitConverter.ToUInt16(vs.D, o + 18) == hw) { BitConverter.TryWriteBytes(vs.D.AsSpan(o + 28, 4), 5f); BitConverter.TryWriteBytes(vs.D.AsSpan(o + 32, 4), 5f); } hemdRoh = null; Haare(vs.D, k); } var vb = Lager(vbs, v.A[0].B, vs, out _); var ip = k.Puffer(v.Index); var ib = Lager(ibs, v.Index, ip, out _); int ecken = vs.D.Length / 40; if (hautA == null || hautA.N < vs.D.Length) { hautA = G.Puffer(vs.D.Length, true); hautB = G.Puffer(vs.D.Length, true); knP = G.Puffer(2880); hautNeu = true; } (hautA, hautB) = (hautB, hautA);
            G.Schranke(knP, ResourceStates.CopyDest); G.Lade(knP, k.Knochen.AsSpan(0, 2880)); G.Schranke(knP, ResourceStates.NonPixelShaderResource); G.Schranke(hautA, ResourceStates.UnorderedAccess); G.Rechne(pHaut, 0, [(uint)hautA.Uav, (uint)vb.Srv, (uint)knP.Srv, (uint)ecken], (ecken + 63) / 64, 1); G.Schranke(hautA, ResourceStates.NonPixelShaderResource); G.Schranke(hautB, ResourceStates.NonPixelShaderResource); var alt = hautNeu ? hautA : hautB; hautNeu = false;
var ber = new List<(int ab, int n)>(); kleid ??= new(); bool sitzt = kleid.Ecken > 0 && k.Test("modus") == 0; var ixs = MemoryMarshal.Cast<byte, uint>(ip.D); foreach (var z in fig) { int stf = BitConverter.ToUInt16(vs.D, (int)ixs[z.Ab] * 40 + 18); if (stf < k.Stoffnamen.Count && kleid.Ecken > 0 && k.Stoffnamen[stf] is var sn && (sn == "e:haut" || sitzt && sn is "e:hemd_weiss" or "e:knopf" || haar != null && sn is "e:haar_m" or "e:bart_m")) continue; if (ber.Count > 0 && ber[^1].ab + ber[^1].n == z.Ab) ber[^1] = (ber[^1].ab, ber[^1].n + z.N); else ber.Add((z.Ab, z.N)); }
            void Teile(List<(int ab, int n)> r, byte maske, int basis, float durch) { for (int i = 0; i < r.Count; i++) { var key = (-1 - basis, i, 0); if (!blas.TryGetValue(key, out var b)) { blas[key] = b = new BlasG { Weich = true }; b.Netz = NetzNeu([0, 0, 0, 0, 0, 0, 0, 0]); } NetzSetze(b.Netz, [(uint)hautA.Srv, (uint)ib.Srv, (uint)r[i].ab, 2, (uint)alt.Srv, 0, (uint)vb.Srv, 0]); weich.Add((b, [Gpu.Dreiecke(hautA.Ort, 40, ecken, ib.Ort + (ulong)r[i].ab * 4, r[i].n)])); var fz = fig[0]; figT.Add((b, maske, new Vector4(fz.Tracht, fz.Nass, TexNr(k, fz.T8), 0), basis * 100 + i)); } }
            figT.Clear(); Teile(ber, 1 | 8, 0, 0);
            if (kleid.Ecken > 0)
            { // Koerper mit feinen Haenden und T-Shirt aus der Stoffsimulation, gleiches Skelett; die Falten passen nur im Sitzen, sonst nur die Haut
                var q = kleid; (q.A, q.B) = (q.B, q.A); G.Schranke(q.A, ResourceStates.UnorderedAccess); G.Rechne(pHaut, 0, [(uint)q.A.Uav, (uint)q.V.Srv, (uint)knP.Srv, (uint)q.Ecken], (q.Ecken + 63) / 64, 1); G.Schranke(q.A, ResourceStates.NonPixelShaderResource); G.Schranke(q.B, ResourceStates.NonPixelShaderResource); var al = q.Neu ? q.A : q.B; q.Neu = false; q.Blas ??= new BlasG { Weich = true, Netz = NetzNeu([0, 0, 0, 0, 0, 0, 0, 0]) }; int ab = sitzt ? 0 : q.Hemd; NetzSetze(q.Blas.Netz, [(uint)q.A.Srv, (uint)q.I.Srv, (uint)ab, 2, (uint)al.Srv, 0, (uint)q.V.Srv, 0]); weich.Add((q.Blas, [Gpu.Dreiecke(q.A.Ort, 40, q.Ecken, q.I.Ort + (ulong)ab * 4, q.Zahl - ab - (sitzt ? q.Brust : 0))])); figT.Add((q.Blas, 1 | 8, new Vector4(fig[0].Tracht, fig[0].Nass, 0, 0), 900));
            }
            if (haar != null)
            { // Einzelhaare: fest gebaut, bewegen sich mit dem Kopfknochen
                var b = haar.Blas; if (b.P == null) weich.Add((b, [Gpu.Dreiecke(haar.V.Ort, 40, haar.Ecken, haar.I.Ort, haar.Zahl)])); var f = MemoryMarshal.Cast<byte, float>(k.Knochen.AsSpan(4 * 48, 48)); haarM = new Matrix4x4(f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8], f[9], f[10], f[11], 0, 0, 0, 1); haarX = new Vector4(fig[0].Tracht, fig[0].Nass, 0, 0);
            } Teile(figD.Select(z => (z.Ab, z.N)).ToList(), 2 | 8, 1, 1); k.Vao(fig[0].Vao); if (fig[0].T9 > 0) iris = TexNr(k, fig[0].T9);
        } else figT.Clear();
        Dellen(k);
        var boot = new List<(BlasG, Matrix4x4, byte, Zug)>();
        foreach (var z in k.Zuege)
        {
            if (z.Art is Art.Nichts or Art.Figur or Art.Teilchen or Art.Gischt or Art.Saeule or Art.Spur) continue; var b = Hol(z.Vao, z.Ab, z.N, out _); byte ma = (byte)(z.Durch > 0 ? 2 : 1);
            if (z.Art == Art.Boot) { if (z.N > 30000 && z.Durch == 0) ma |= 4; boot.Add((b, M(z.Boot) * M(z.Knoten), ma, z)); } else if (z.Art == Art.Teil) boot.Add((b, M(z.Boot), ma, z)); else if (z.Art == Art.Flotte) { if (Glasig(k, z)) ma = 2; boot.Add((b, default, ma, z)); }
        }
        GaesteRechnen(k, weich, k.Szene[88]);
        // Strukturen bauen: feste einmal verdichtet, weiche jedes Bild
        if (weich.Count > 0)
        {
            long kz = 0; var w = new List<(BuildRaytracingAccelerationStructureInputs, Puf, long)>(); foreach (var (b, g) in weich) { var e = new BuildRaytracingAccelerationStructureInputs { Type = RaytracingAccelerationStructureType.BottomLevel, Layout = ElementsLayout.Array, DescriptorsCount = 1, GeometryDescriptions = g, Flags = b.Weich ? RaytracingAccelerationStructureBuildFlags.PreferFastBuild : RaytracingAccelerationStructureBuildFlags.PreferFastTrace }; var (n, kr, _) = G.Mass(e); if (b.P == null || b.P.N < n) { G.Weg(b.P); b.P = G.Puffer(n + n / 8, true, ResourceStates.RaytracingAccelerationStructure, false); } w.Add((e, b.P, kz)); kz += (kr + 255) & ~255L; }
            var o = G.Kratz(kz); foreach (var (e, p, a) in w) G.Baue(e, p, o + (ulong)a); L.ResourceBarrierUnorderedAccessView(null);
        }
        var eins = Matrix4x4.Identity; foreach (var (b, ma, X, nr) in figT) Stueck(b.Netz, eins, (1, nr, 0, 0), ma, b.P.Ort, 2, 0, default, default, X, false); if (haar?.Blas.P != null && figT.Count > 0) Stueck(haar.Blas.Netz, haarM, (1, 950, 0, 0), 1 | 8, haar.Blas.P.Ort, 2, 0, default, default, haarX, true);
        foreach (var (b, m, ma, z) in boot)
        {
            if (z.Art == Art.Boot) Stueck(b.Netz, m, (2, z.Ab, z.N, 0), ma, b.P.Ort, 1, z.Russ, new(-1), default, default, false); else if (z.Art == Art.Teil) Stueck(b.Netz, m, (3, z.Vao, z.Ab, 0), ma, b.P.Ort, 3, 0, new(-1), default, new(0, 0, TexNr(k, z.T8), 0), false);
            else { var t = k.Tex(instTex(k))?.F; if (t == null) continue; for (int i = 0; i < z.Stueck; i++) { int o = (z.Inst + i) * 20; if (o + 20 > t.Length) break; var im = new Matrix4x4(t[o], t[o + 1], t[o + 2], t[o + 3], t[o + 4], t[o + 5], t[o + 6], t[o + 7], t[o + 8], t[o + 9], t[o + 10], t[o + 11], 0, 0, 0, 1); bool rumpf = z.N > 600 && MathF.Abs(im.M22) > .8f; Stueck(b.Netz, im, (4, z.Vao, z.Ab, 0), (byte)(ma | (rumpf ? 4 : 0)), b.P.Ort, 4, t[o + 19], new(t[o + 16], t[o + 17], t[o + 18], 0), new(t[o + 12], t[o + 13], t[o + 14], t[o + 15]), default, false); } }
        }
        GaesteStellen(Stueck); altM.Clear(); foreach (var (a, b) in neuM) altM[a] = b;
        G.Schranke(instP, ResourceStates.CopyDest); G.Lade(instP, instD.AsSpan(0, Math.Max(1, ni) * 128)); G.Schranke(instP, ResourceStates.NonPixelShaderResource);
        if (netzNeu) { netzNeu = false; var d = new uint[netze.Count * 8]; for (int i = 0; i < netze.Count; i++) netze[i].CopyTo(d, i * 8); G.Schranke(netzP, ResourceStates.CopyDest); G.Lade(netzP, (ReadOnlySpan<uint>)d); G.Schranke(netzP, ResourceStates.NonPixelShaderResource); }
        Land?.NahTausch(C); Land?.Ring(C, liste); var inst = G.Fluechtig<RaytracingInstanceDescription>(CollectionsMarshal.AsSpan(liste), 16); var te = new BuildRaytracingAccelerationStructureInputs { Type = RaytracingAccelerationStructureType.TopLevel, Layout = ElementsLayout.Array, DescriptorsCount = (uint)liste.Count, InstanceDescriptions = inst, Flags = RaytracingAccelerationStructureBuildFlags.PreferFastTrace }; if (tlas == null) { var (n, _, _) = G.Mass(new BuildRaytracingAccelerationStructureInputs { Type = RaytracingAccelerationStructureType.TopLevel, Layout = ElementsLayout.Array, DescriptorsCount = 8192 + Land.RINGMAX, Flags = te.Flags }); tlas = G.Puffer(n, true, ResourceStates.RaytracingAccelerationStructure, false); tlasSrv = G.SrvTlas(tlas); }
        G.Baue(te, tlas, G.Kratz(G.Mass(te).kratz)); L.ResourceBarrierUnorderedAccessView(null);
    }
    /// <summary>Nackenteil des Kopfes, das ueber dem Kragen liegt, unter den Stoff legen. ziel: Ecken der Figur, d: T-Shirt (Kopf 16 Bytes)</summary>
    static void Unterziehen(byte[] d, int n, byte[] ziel, HashSet<int> stoff)
    {
        static Vector3 P(byte[] d, int o) => new(BitConverter.ToSingle(d, o), BitConverter.ToSingle(d, o + 4), BitConverter.ToSingle(d, o + 8)); static Vector3 N(byte[] d, int o) => new(BitConverter.ToInt16(d, o + 12), BitConverter.ToInt16(d, o + 14), BitConverter.ToInt16(d, o + 16));
        const float Z = .05f; static (int, int, int) Zk(Vector3 p) => ((int)MathF.Floor(p.X / Z), (int)MathF.Floor(p.Y / Z), (int)MathF.Floor(p.Z / Z)); var git = new Dictionary<(int, int, int), List<int>>(); for (int i = 0; i < n; i++) if (BitConverter.ToUInt16(d, 34 + i * 40) == 1) { var k = Zk(P(d, 16 + i * 40)); if (!git.TryGetValue(k, out var l)) git[k] = l = new(); l.Add(16 + i * 40); } int weg = 0; float mt = 0; var pk = new List<(int o, Vector3 p, Vector3 v)>();
        for (int o = 0; o + 40 <= ziel.Length; o += 40) { if (!stoff.Contains(BitConverter.ToUInt16(ziel, o + 18))) continue; var p = P(ziel, o); if (MathF.Abs(p.X) > .19f) continue; var nh = Vector3.Normalize(N(ziel, o)); var (a, b, c) = Zk(p); float best = Z * Z, tief = 0; Vector3 rn = default; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) if (git.TryGetValue((a + x, b + y, c + z), out var l)) foreach (int j in l) { var v = p - P(d, j); float q = v.LengthSquared(); if (q >= best) continue; var m = Vector3.Normalize(N(d, j)); if (Vector3.Dot(m, nh) < 0) m = -m; best = q; rn = m; float h = Vector3.Dot(v, m), quer = (v - m * h).Length(); tief = MathF.Max(0, h + .006f) * (1 - Math.Clamp((quer - .012f) / .022f, 0, 1)); } if (p.Y > 1.36f && p.Y < 1.60f) pk.Add((o, p, tief > 0 ? -rn * tief : default)); if (tief > 0) { weg++; mt = MathF.Max(mt, tief); } }
        // Nachbarn ziehen mit, sonst stehen einzelne Ecken als Spitzen heraus
        for (int lauf = 0; lauf < 6; lauf++) { var neu = new Vector3[pk.Count]; for (int i = 0; i < pk.Count; i++) { Vector3 su = default; float gw = 0; foreach (var (_, q, v) in pk) { float r2 = (q - pk[i].p).LengthSquared(); if (r2 > .0009f) continue; float w = 1 - r2 / .0009f; su += v * w; gw += w; } var m = su / gw; float a = pk[i].v.Length(), l = m.Length(); neu[i] = l > 1e-5f ? Vector3.Normalize(m + pk[i].v) * MathF.Max(l, MathF.Min(a, l * 1.35f + .002f)) : pk[i].v; } for (int i = 0; i < pk.Count; i++) pk[i] = (pk[i].o, pk[i].p, neu[i]); }
        foreach (var (o, q, v) in pk) { var p = q + v; BitConverter.TryWriteBytes(ziel.AsSpan(o, 4), p.X); BitConverter.TryWriteBytes(ziel.AsSpan(o + 4, 4), p.Y); BitConverter.TryWriteBytes(ziel.AsSpan(o + 8, 4), p.Z); }
        Console.WriteLine($"  Hemd: {weg} Punkte unter den Stoff gelegt, höchstens {mt * 1000:0} mm");
    }
    KleidNetz haar; Matrix4x4 haarM; Vector4 haarX;
    Puf Hoch(byte[] b) { var p = G.Puffer(b.Length); G.Schranke(p, ResourceStates.CopyDest); G.Lade(p, b); G.Schranke(p, ResourceStates.NonPixelShaderResource); return p; } // mitten im Bild
    void Haare(byte[] d, Kern k)
    {
        var e = new List<byte[]>(); var ix = new List<uint>(); Haar.Dazu(e, ix, d, k.Stoffnamen.IndexOf("e:haar_m"), 5, 7, .0017f, .45f, .00011f, 5); Haar.Dazu(e, ix, d, k.Stoffnamen.IndexOf("e:bart_m"), 3, 4, .0011f, .1f, .00010f, 6); if (ix.Count == 0) return;
        var v = new byte[e.Sum(x => x.Length)]; int o = 0; foreach (var x in e) { x.CopyTo(v, o); o += x.Length; } haar = new() { V = Hoch(v), I = Hoch(MemoryMarshal.AsBytes(CollectionsMarshal.AsSpan(ix)).ToArray()), Ecken = v.Length / 40, Zahl = ix.Count }; haar.Blas = new BlasG { Netz = NetzNeu([(uint)haar.V.Srv, (uint)haar.I.Srv, 0, 2, 0, 0, 0, 0]) }; Console.WriteLine($"  Haare: {haar.Zahl / 3} Dreiecke");
    }
    byte[] hemdRoh; int hemdN;
    sealed class KleidNetz { public Puf V, I, A, B; public int Ecken, Zahl, Hemd, Brust; public bool Neu = true; public BlasG Blas; } KleidNetz kleid;
    public void Kleid(Kern k)
    { Land?.TrittAn(k);
        kleid = new(); var f = Path.Combine(AtterseeReal.Land.Wo("daten"), "kleid.bin"); if (!File.Exists(f)) return; var d = File.ReadAllBytes(f); int n = BitConverter.ToInt32(d, 0), m = BitConverter.ToInt32(d, 4); int[] st = [k.Stoffnamen.IndexOf("e:haut"), k.Stoffnamen.IndexOf("e:hemd_weiss"), k.Stoffnamen.IndexOf("e:haar_m")]; if (st[0] < 0 || st[1] < 0) return;
        hemdRoh = (byte[])d.Clone(); hemdN = n; while (hemdN > 0 && BitConverter.ToSingle(d, 16 + (hemdN - 1) * 40 + 28) >= 5000) hemdN--; // ohne den Kragen am Ende
        for (int i = 0; i < n; i++) { int o = 16 + i * 40 + 18; BitConverter.TryWriteBytes(d.AsSpan(o, 2), (ushort)Math.Max(0, st[BitConverter.ToUInt16(d, o)])); } kleid.V = G.Fest<byte>(d.AsSpan(16, n * 40)); kleid.I = G.Fest<byte>(d.AsSpan(16 + n * 40, m * 4)); kleid.A = G.Puffer(n * 40, true); kleid.B = G.Puffer(n * 40, true); kleid.Ecken = n; kleid.Zahl = m; kleid.Hemd = BitConverter.ToInt32(d, 8); kleid.Brust = BitConverter.ToInt32(d, 12);
    }
    bool hautNeu; int iris; readonly List<(BlasG, byte, Vector4, int)> figT = new(); Vector3 C; int instTexNr; int instTex(Kern k) { if (instTexNr == 0) for (int i = 1; i < 400; i++) { try { if (k.Tex(i)?.F != null && k.Tex(i).B == 5) { instTexNr = i; break; } } catch { break; } } return instTexNr; }

    static readonly float[,] LUFT = { { 5.802e-3f, 13.558e-3f, 33.1e-3f }, { .650e-3f, 1.881e-3f, .085e-3f } };
    static Vector3 Durchlass(float h, Vector3 s, float mie) { double R = 6360, x = s.X, y = s.Y; var od = new double[3]; double r0 = R + h, b = r0 * y, c = r0 * r0 - 6460.0 * 6460, t = -b + Math.Sqrt(b * b - c), g = b * b - (r0 * r0 - R * R); if (y < 0 && g > 0) return Vector3.Zero; for (int i = 0; i < 200; i++) { double d = (i + .5) * t / 200, hh = Math.Sqrt(r0 * r0 + d * d + 2 * r0 * y * d) - R, eR = Math.Exp(-hh / 8), eM = Math.Exp(-hh / 1.2) * mie, eO = Math.Max(0, 1 - Math.Abs(hh - 25) / 15); for (int k = 0; k < 3; k++) od[k] += (LUFT[0, k] * eR + (3.996e-3 + 4.44e-3 * .12) * eM + LUFT[1, k] * eO) * t / 200; } return new((float)Math.Exp(-od[0]), (float)Math.Exp(-od[1]), (float)Math.Exp(-od[2])); }

    /// <summary>Ein Bild rechnen; Ergebnis steht in Ende. Innerhalb von Beginne/Schicke rufen</summary>
    public void Rechne(Kern k, float dt)
    {
        var S = k.Szene; C = new(S[64], S[65], S[66]); if (neu) { cAlt = C; } bildNr++; float zeit = S[88], wolke = S[75], tx = S[102], ty = S[103], wind = S[100]; var sonne = new Vector3(S[68], S[69], S[70]); float regen = k.Regen;
        var L = G.L; G.Marke("a"); { void* p; rueck[G.I].R.Map(0, null, &p); var f = (float*)p; if (f[36] != 0) { new Span<float>(f, 36).CopyTo(sh); if (float.IsFinite(f[36])) messung = f[36]; } rueck[G.I].R.Unmap(0); }
        if (k.StoffFassung != stoffStand && k.StoffTab != null) { stoffStand = k.StoffFassung; G.Schranke(stoffP, ResourceStates.CopyDest); G.Lade(stoffP, (ReadOnlySpan<float>)Stoffe.Tabelle(k.StoffTab, k.Stoffnamen)); G.Schranke(stoffP, ResourceStates.NonPixelShaderResource); }
        Baue(k); G.Marke("Szene bauen");
        float bed = Math.Clamp(wolke - 1, 0, 1), mie = 1.15f + bed * 1.2f + regen * 4; var T = Durchlass(.47f, sonne, mie); var E = new Vector3(20 * T.X, 20 * T.Y * .98f, 20 * T.Z * .94f); if (sonne.Y < 0) E *= Math.Max(0, 1 + sonne.Y * 60);
        // Ansicht
        float[] v = S.AsSpan(16, 16).ToArray(); var V = M(v); float n0 = .1f; var P = new Matrix4x4(1 / tx, 0, 0, 0, 0, 1 / ty, 0, 0, 0, 0, 0, n0, 0, 0, -1, 0); var VP = P * V; if (neu) vpAlt = VP; float jx = Halton(bildNr % 64 + 1, 2) - .5f, jy = Halton(bildNr % 64 + 1, 3) - .5f; float amp = (.12f + wind * 1.05f) / .5925f;
        uint[] r = new uint[8 * 64]; int i = 0; void F(params float[] a) { foreach (var x in a) r[i++] = U(x); } void Mx(Matrix4x4 m) => F(m.M11, m.M12, m.M13, m.M14, m.M21, m.M22, m.M23, m.M24, m.M31, m.M32, m.M33, m.M34, m.M41, m.M42, m.M43, m.M44); void Z(params int[] a) { foreach (var x in a) r[i++] = (uint)x; }
        Mx(VP); Mx(vpAlt); Mx(V); F(C.X, C.Y, C.Z, zeit); var d = C - cAlt; F(d.X, d.Y, d.Z, dt); F(sonne.X, sonne.Y, sonne.Z, wolke); F(E.X, E.Y, E.Z, wind); F(sh); F(B, H, jx, jy); F(tx, ty, 2 * ty / H, 0); r[i - 1] = (uint)bildNr; float[] lk = [61, 11.3f, 2.37f]; for (int c = 0; c < 3; c++) F((float)Frac(C.X / (double)lk[c]), (float)Frac(C.Z / (double)lk[c]), 1 / lk[c], amp); F(k.Wellen.AsSpan(0, 96).ToArray());
        F((float)k.Wellen[96], k.Wellen[97], k.Wellen[98], k.Bug.Da ? 1 : 0); F(S[96], S[97], S[98], S[99]); F(0, 0, 0, 3.05f); float nacht = Math.Clamp((-sonne.Y - .03f) / .15f, 0, 1); F(regen, nacht, neu ? Math.Clamp(MathF.Pow(2, -messung) * .2f, .02f, 60) : bel, C.Y < 0 ? 1 : 0); int bi = i - 2;
        Z(tlasSrv, Land?.TlasSrv ?? 0, instP.Srv, Land?.Stuecke.Srv ?? 0, netzP.Srv, stoffP.Srv, himmel.Srv, wAus.Srv, bug.Srv, schaumA.Srv, rausch3.Srv, rauschF.Srv, leer.Srv, iris == 0 ? leer.Srv : iris, 0, wolkS.Srv, detail.Srv, Land?.Ortho ?? 0, Land?.Ufer ?? 0, Land?.UferT ?? 0, 0, spurT.Srv, 0, Schalt); F(mie, 1200, 0, 0); var mond = Vector3.Normalize(new(.45f, .38f, .62f)); F(mond.X, mond.Y, mond.Z, nacht * .02f); Z(Land?.Hoehe ?? 0, Land?.Klasse ?? 0, Land?.Fein ?? 0, 0); var sp = SpurFenster(k); F(sp.X, sp.Y, sp.Z, sp.W);
        bel = Math.Clamp(MathF.Pow(2, -messung) * .2f, .02f, 60); r[bi] = U(bel); if (r.Length < i) throw new Exception("Rahmen"); ulong rk = G.Fluechtig<uint>(r.AsSpan(0, i), 256);
        // Himmel
        float el = sonne.Y; bool alles = !himmelDa || Math.Abs(el - sEl) > .03f || Math.Abs(wolke - sWolke) > .08f || neu;
        if (alles || Math.Abs(el - sEl) > .0005f || Math.Abs(mie - sDunst) > .01f) { G.Schreiben(lut); G.Rechne(pDurch, rk, [(uint)lut.U], 32, 8); G.Lesen(lut); G.Schreiben(mehr); G.Rechne(pMehr, rk, [(uint)mehr.U, (uint)lut.Srv], 4, 4); G.Lesen(mehr); sDunst = mie; }
        const int ST = 16; if (bildNr % 6 == 0 || alles) { G.Schreiben(wolkS); G.Rechne(pSchatten, rk, [(uint)wolkS.U], 64, 64); } G.Lesen(wolkS); G.Lesen(lut, mehr);
        for (int lauf = 0; lauf < (alles ? 2 : 1); lauf++) { int ze = alles ? HH : ST; if (alles) himmelZeile = 0; G.Schreiben(himmelNeu); G.Rechne(pKarte, rk, [(uint)himmelNeu.U, (uint)lut.Srv, (uint)mehr.Srv, 0, (uint)himmelZeile, U(HB), U(HH)], HB / 8, ze / 8); himmelZeile += ze;
            if (himmelZeile >= HH) { himmelZeile = 0; sEl = el; sWolke = wolke; himmelDa = true; G.Schranke(himmelNeu, ResourceStates.CopySource); G.Schranke(himmel, ResourceStates.CopyDest); L.CopyTextureRegion(new TextureCopyLocation(himmel.R, 0), 0, 0, 0, new TextureCopyLocation(himmelNeu.R, 0)); MipKette(himmel, rk); }
            G.Schranke(himmel, ResourceStates.NonPixelShaderResource); G.Schranke(shP, ResourceStates.UnorderedAccess); G.Rechne(pKugel, rk, [(uint)shP.Uav], 1, 1); G.Schranke(shP, ResourceStates.UnorderedAccess); }
        G.Marke("Himmel"); Spur(k, rk, sp); Wellen(k, rk, dt); G.Marke("Wellen");
        // Pfade
        G.Schreiben(farbe, albD, albS, norm, tiefe, bew, weite); G.Rechne(pPfad, rk, [(uint)farbe.U, (uint)albD.U, (uint)albS.U, (uint)norm.U, (uint)tiefe.U, (uint)bew.U, (uint)weite.U, (uint)Proben], (B + 7) / 8, (H + 7) / 8); G.Lesen(farbe, albD, albS, norm, tiefe, bew, weite); G.Marke("Pfade");
        if (RR)
        {
            G.Schreiben(aus); N.Setze("Color", farbe.R); N.Setze("Output", aus.R); N.Setze("Depth", tiefe.R); N.Setze("MotionVectors", bew.R); N.Setze("DLSS.Input.DiffuseAlbedo", albD.R); N.Setze("DLSS.Input.SpecularAlbedo", albS.R); N.Setze("GBuffer.Normals", norm.R); N.Setze("GBuffer.Roughness", norm.R); N.Setze("DLSSD.SpecularHitDistance", weite.R);
            N.Setze("Jitter.Offset.X", -jx); N.Setze("Jitter.Offset.Y", -jy); N.Setze("Reset", neu ? 1 : 0); N.Setze("MV.Scale.X", 1f); N.Setze("MV.Scale.Y", 1f); N.SetzeU("DLSS.Render.Subrect.Dimensions.Width", (uint)B); N.SetzeU("DLSS.Render.Subrect.Dimensions.Height", (uint)H); N.Setze("DLSS.Pre.Exposure", 1f); N.Setze("DLSS.Exposure.Scale", 1f); N.Setze("FrameTimeDeltaInMsec", dt * 1000);
            var w2v = Matrix4x4.Transpose(V); var v2c = Matrix4x4.Transpose(P); mw = w2v; mp = v2c; fixed (Matrix4x4* a = &mw, b = &mp) { N.SetzeP("WorldToViewMatrix", a); N.SetzeP("ViewToClipMatrix", b); if (!N.Rechne(L)) { Meldung = N.Fehler; } } G.Setze(); G.Lesen(aus);
        }
        G.Marke("Entrauschen"); Effekte(k, rk); Schluss(rk); G.Marke("Kamera");
        G.Schranke(shP, ResourceStates.CopySource); L.CopyBufferRegion(rueck[G.I].R, 0, shP.R, 0, 144); L.CopyBufferRegion(rueck[G.I].R, 144, messP.R, 0, 4); cAlt = C; vpAlt = VP; neu = false;
    }
    public int Schalt; Matrix4x4 mw, mp; float bel = 1; static double Frac(double x) => x - Math.Floor(x); static float Halton(int i, int b) { float f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i /= b; } return r; }
    public void Neustart() => neu = true;
    void MipKette(Bild x, ulong rk) { for (int m = 1; m < x.Mips; m++) { StufeSchranke(x, m - 1, ResourceStates.NonPixelShaderResource, m == 1 ? x.Z : ResourceStates.UnorderedAccess); StufeSchranke(x, m, ResourceStates.UnorderedAccess, x.Z); int w = Math.Max(1, x.B >> m), h = Math.Max(1, x.H >> m); G.Rechne(pMip, rk, [(uint)x.Uav[m], (uint)x.Srv, (uint)(m - 1), 0, U(1f / w), U(1f / h)], (w + 7) / 8, (h + 7) / 8); } StufeSchranke(x, x.Mips - 1, ResourceStates.NonPixelShaderResource, ResourceStates.UnorderedAccess); x.Z = ResourceStates.NonPixelShaderResource; }
    void StufeSchranke(Bild x, int m, ResourceStates z, ResourceStates von) { if (von != z) G.L.ResourceBarrier(new ResourceBarrier(new ResourceTransitionBarrier(x.R, von, z, (uint)m))); }
    void Wellen(Kern k, ulong rk, float dt)
    {
        G.Schreiben(wFft); G.Rechne(pLauf, rk, [(uint)wFft.U, (uint)wStart.Srv, WN, 0], WN / 8, WN / 8, 3); Fft(wFft, pFft, 1, WN, 3); G.Lesen(wFft); G.Schreiben(wAus); G.Rechne(pRaus, rk, [(uint)wAus.U, (uint)wFft.Srv, WN, 0], WN / 8, WN / 8, 3); for (int m = 1; m < wAus.Mips; m++) { G.Schreiben(wAus); int n = Math.Max(1, WN >> m); G.Rechne(pWMip, rk, [(uint)wAus.Uav[m], (uint)wAus.Uav[m - 1]], (n + 7) / 8, (n + 7) / 8, 3); } G.Lesen(wAus);
        var b = k.Bug; if (!b.Da) { G.Lesen(bug, schaumA); return; } double dx = b.dO[0], dy = b.dO[1]; bool n_ = bugNeu || Math.Abs(b.dO[0]) + Math.Abs(b.dO[1]) < 1e-9 && Math.Abs(k.Wellen[96] - fenX) + Math.Abs(k.Wellen[97] - fenY) > 1; fenX = k.Wellen[96]; fenY = k.Wellen[97]; bugNeu = false;
        G.Schranke(bugP, ResourceStates.CopyDest); G.Lade(bugP, (ReadOnlySpan<float>)b.q); G.Schranke(bugP, ResourceStates.NonPixelShaderResource); uint[] K(uint z, uint q, uint s) => [z, q, BN, s, (uint)bugP.Srv, (uint)bugF.U, 0, 0, U(b.L), U(b.dt), U(b.mu), 0, U(b.dO[0]), U(b.dO[1]), U(b.bug[0]), U(b.bug[1]), U(b.heck[0]), U(b.heck[1]), U(b.vor[0]), U(b.vor[1]), U(b.prop), U(b.gischt), U(b.tempo), U(n_ ? 1 : 0)];
        G.Schreiben(bugZ, bugF); G.Rechne(pBSchritt, rk, K((uint)bugZ.U, 0, 0), BN / 8, BN / 8); Fft(bugF, pFftB, 1, BN, 1); G.Schreiben(bug); G.Rechne(pBRaus, rk, K((uint)bug.U, (uint)bugF.U, 0), BN / 8, BN / 8); G.Lesen(bug); G.Lesen(schaumA); G.Schreiben(schaumB); G.Rechne(pBSchaum, rk, K((uint)schaumB.U, (uint)schaumA.Srv, 0), BN / 8, BN / 8); (schaumA, schaumB) = (schaumB, schaumA); G.Lesen(schaumA);
        void Fft(Bild x, ID3D12PipelineState p, int _, int n, int t) { G.Schreiben(x); G.Rechne(p, rk, [(uint)x.U, 0, (uint)n, 0], n, t); G.Schreiben(x); G.Rechne(p, rk, [(uint)x.U, 0, (uint)n, 1], n, t); G.Schreiben(x); }
    }
    void Schluss(ulong rk)
    {
        var q = RR ? aus : farbe; G.Schranke(messP, ResourceStates.UnorderedAccess); G.Rechne(pMess, rk, [0, (uint)q.Srv, 0, (uint)messP.Uav, neu ? 1u : 0u], 1, 1); int n = glanz.Count / 2; for (int i = 0; i < n; i++) { var z = glanz[i * 2]; var s = i == 0 ? q : glanz[i * 2 - 2]; G.Lesen(s); G.Schreiben(z); G.Rechne(pRunter, rk, [(uint)z.U, (uint)s.Srv, 0, 0, U(1f / z.B), U(1f / z.H), i == 0 ? 1u : 0], (z.B + 7) / 8, (z.H + 7) / 8); G.Lesen(z); }
        var o = glanz[(n - 1) * 2]; for (int i = n - 2; i >= 0; i--) { var z = glanz[i * 2 + 1]; G.Schreiben(z); G.Rechne(pRauf, rk, [(uint)z.U, (uint)o.Srv, (uint)glanz[i * 2].Srv, 0, U(1f / z.B), U(1f / z.H), U(.62f), 0, U(1f / o.B), U(1f / o.H)], (z.B + 7) / 8, (z.H + 7) / 8); G.Lesen(z); o = z; }
        G.Schranke(messP, ResourceStates.NonPixelShaderResource); G.Schreiben(Ende); G.Rechne(pEnde, rk, [(uint)Ende.U, (uint)q.Srv, (uint)o.Srv, (uint)messP.Srv, U(ZB), U(ZH), U(Belichtung)], (ZB + 7) / 8, (ZH + 7) / 8); G.Schranke(messP, ResourceStates.CopySource);
    }
    public void Speichere(string datei) { var d = G.Hole(Ende, 4); using var b = new SkiaSharp.SKBitmap(new SkiaSharp.SKImageInfo(ZB, ZH, SkiaSharp.SKColorType.Rgba8888, SkiaSharp.SKAlphaType.Opaque)); Marshal.Copy(d, 0, b.GetPixels(), d.Length); using var s = File.Create(datei); b.Encode(s, datei.EndsWith("jpg") ? SkiaSharp.SKEncodedImageFormat.Jpeg : SkiaSharp.SKEncodedImageFormat.Png, 93); }
    /// <summary>Zwischenbild zur Kontrolle speichern (nur 16-Bit-Gleitkomma)</summary>
    public void Zeige(string was, string datei, float mal) { var x = was switch { "himmel" => himmel, "farbe" => farbe, "wellen" => wAus, "bug" => bug, "albedo" => albD, "norm" => norm, "glanz" => albS, _ => aus }; var d = MemoryMarshal.Cast<byte, Half>(G.Hole(x, 8)); var z = new byte[x.B * x.H * 4]; for (int i = 0; i < z.Length; i++) z[i] = (i & 3) == 3 ? (byte)255 : (byte)(Math.Pow(Math.Clamp(Math.Abs((float)d[i]) * mal, 0, 1), 1 / 2.2) * 255); using var b = new SkiaSharp.SKBitmap(new SkiaSharp.SKImageInfo(x.B, x.H, SkiaSharp.SKColorType.Rgba8888, SkiaSharp.SKAlphaType.Opaque)); Marshal.Copy(z, 0, b.GetPixels(), z.Length); using var s = File.Create(datei); b.Encode(s, SkiaSharp.SKEncodedImageFormat.Png, 90); Console.WriteLine($"{was} Mitte {d[(x.H / 2 * x.B + x.B / 2) * 4]} {d[(x.H / 2 * x.B + x.B / 2) * 4 + 1]} {d[(x.H / 2 * x.B + x.B / 2) * 4 + 2]}  SH0 {sh[0]:0.00} {sh[1]:0.00} {sh[2]:0.00} Messung {messung:0.00} Bel {bel:0.000}"); }
    public void Dispose() { G.WarteAlle(); }
}
