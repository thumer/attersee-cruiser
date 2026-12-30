// Feuer, Rauch, Gischt und Kielwasser: wird ueber das entrauschte Bild gemalt bzw. in die Schaumkarte des Wassers
using System.Numerics;
using System.Runtime.InteropServices;
using Vortice.Direct3D12;
using Vortice.DXGI;
namespace AtterseeReal;

public unsafe sealed partial class Bildner
{
    ID3D12PipelineState mTeil, mGischt, mSaeule, mSpur; Bild spurT; Puf teilP, gischtP, rauchP, spurV, spurI; int spurFassung = -1; const int SN = 1024; const float SK = 720;
    void EffektShader(Action<Action> P)
    {
        P(() => mTeil = G.Maler("effekt.hlsl", "teil", Format.R16G16B16A16_Float)); P(() => mGischt = G.Maler("effekt.hlsl", "gischt", Format.R16G16B16A16_Float)); P(() => mSaeule = G.Maler("effekt.hlsl", "saeule", Format.R16G16B16A16_Float)); P(() => mSpur = G.Maler("effekt.hlsl", "spur", Format.R8_UNorm));
        spurT = G.Textur(SN, SN, Format.R8_UNorm, malen: true);
    }
    Puf Hoch(ref Puf p, byte[] d, int n) { if (p == null || p.N < n) { G.Weg(p); p = G.Puffer(Math.Max(n + n / 2, 4096)); } G.Schranke(p, ResourceStates.CopyDest); G.Lade(p, d.AsSpan(0, n)); G.Schranke(p, ResourceStates.NonPixelShaderResource | ResourceStates.PixelShaderResource); return p; }
    static byte[] Daten(Kern k, Zug z) => k.Vao(z.Vao) is { } v && k.Puffer(v.A[0].B) is { } p ? p.D : null;
    Vector4 SpurFenster(Kern k) { bool da = false; foreach (var z in k.Zuege) if (z.Art == Art.Spur) da = true; float t = SK / SN; return new((float)(Math.Floor((C.X - SK / 2) / t) * t - C.X), (float)(Math.Floor((C.Z - SK / 2) / t) * t - C.Z), 1 / SK, da ? 1 : 0); }
    void Spur(Kern k, ulong rk, Vector4 f)
    {
        if (f.W > 0) { G.Male(spurT, 1); G.L.ClearRenderTargetView(new CpuDescriptorHandle(G.MalPlatz, 1, G.MalSchritt), new Vortice.Mathematics.Color4(0, 0, 0, 0)); foreach (var z in k.Zuege) { if (z.Art != Art.Spur) continue; var d = Daten(k, z); if (d == null) continue; Hoch(ref spurV, d, d.Length); var ix = k.Puffer(k.Vao(z.Vao).Index); if (ix.Fassung + ix.D.Length * 7 != spurFassung) { spurFassung = ix.Fassung + ix.D.Length * 7; Hoch(ref spurI, ix.D, ix.D.Length); } G.Zeichne(mSpur, rk, [(uint)spurV.Srv, (uint)spurI.Srv, 0, 0, 0, 0, 0, 0, U(f.X), U(f.Y), U(f.Z), 0], z.N); } } G.Lesen(spurT);
    }
    void Effekte(Kern k, ulong rk)
    {
        bool da = false; foreach (var z in k.Zuege) da |= z.Art is Art.Teilchen or Art.Gischt or Art.Saeule; var rauch = Grillrauch(out int rz, k.Szene[88], k.Szene[100]); if (!da && rz == 0) return; if (rz > 0) Hoch(ref rauchP, rauch, rauch.Length); var q = RR ? aus : farbe; const ResourceStates LES = ResourceStates.NonPixelShaderResource | ResourceStates.PixelShaderResource;
        foreach (var z in k.Zuege) { if (z.Art == Art.Teilchen && Daten(k, z) is { } a) Hoch(ref teilP, a, z.Stueck * 48); else if (z.Art == Art.Gischt && Daten(k, z) is { } b) Hoch(ref gischtP, b, z.Stueck * 28); }
        G.Schranke(tiefe, LES); G.Schranke(wolkS, LES); G.Male(q, 0); uint[] K(uint d, params float[] w) { var r = new uint[12]; r[0] = d; r[1] = (uint)tiefe.Srv; r[4] = U(ZB); r[5] = U(ZH); for (int i = 0; i < w.Length; i++) r[8 + i] = U(w[i]); return r; }
        if (rz > 0) G.Zeichne(mTeil, rk, K((uint)rauchP.Srv), 6, rz);
        foreach (var z in k.Zuege) if (z.Art == Art.Gischt && gischtP != null) G.Zeichne(mGischt, rk, K((uint)gischtP.Srv), 6, z.Stueck); else if (z.Art == Art.Teilchen && teilP != null) G.Zeichne(mTeil, rk, K((uint)teilP.Srv), 6, z.Stueck); else if (z.Art == Art.Saeule && z.D is { Length: 4 } o) G.Zeichne(mSaeule, rk, K(0, o), 28 * 6);
        G.Lesen(q, tiefe, wolkS);
    }

    // ---------- Dellen nach Zusammenstoessen: verbogene Kopie der Bootsecken, neu gerechnet nur bei neuen Stoessen
    sealed class Beule { public Puf V, K; public int Stand; public bool An; public float[] D = [], R = []; } readonly Dictionary<int, Beule> dellen = new(); readonly Dictionary<(int, int, int), (int ab, int n)> ecken = new();
    void Dellen(Kern k)
    {
        foreach (var gr in k.Zuege.Where(z => z.Art == Art.Boot && k.Vao(z.Vao)?.A[0].Schritt == 20).GroupBy(z => k.Vao(z.Vao).A[0].B))
        {
            var mit = gr.FirstOrDefault(z => z.Anz > 0); dellen.TryGetValue(gr.Key, out var b); if (mit == null) { if (b != null && b.An) { b.An = false; b.Stand++; b.D = []; } continue; } if (b == null) dellen[gr.Key] = b = new Beule(); int m = Math.Min(mit.Anz, 14), nd = m * 4; if (b.An && b.D.AsSpan().SequenceEqual(mit.D.AsSpan(0, nd)) && b.R.AsSpan().SequenceEqual(mit.Dr.AsSpan(0, nd))) continue;
            b.D = mit.D[..nd]; b.R = mit.Dr[..nd]; b.An = true; b.Stand++; var vs = k.Puffer(gr.Key); var q = Lager(vbs, gr.Key, vs, out _); if (b.V == null || b.V.N < vs.D.Length) { G.Weg(b.V); b.V = G.Puffer(vs.D.Length, true); } var zl = gr.Where(z => z.Anz > 0).ToList(); var kd = new float[14 * 8 + zl.Count * 16]; for (int i = 0; i < m; i++) { b.D.AsSpan(i * 4, 4).CopyTo(kd.AsSpan(i * 8)); b.R.AsSpan(i * 4, 4).CopyTo(kd.AsSpan(i * 8 + 4)); } for (int i = 0; i < zl.Count; i++) zl[i].Knoten.AsSpan(0, 16).CopyTo(kd.AsSpan(14 * 8 + i * 16)); if (b.K == null || b.K.N < kd.Length * 4) { G.Weg(b.K); b.K = G.Puffer(kd.Length * 4 + 4096); }
            G.Schranke(b.K, ResourceStates.CopyDest); G.Lade(b.K, (ReadOnlySpan<float>)kd); G.Schranke(b.K, ResourceStates.NonPixelShaderResource); G.Schranke(q, ResourceStates.CopySource); G.Schranke(b.V, ResourceStates.CopyDest); G.L.CopyBufferRegion(b.V.R, 0, q.R, 0, (ulong)vs.D.Length); G.Schranke(q, ResourceStates.NonPixelShaderResource); G.Schranke(b.V, ResourceStates.UnorderedAccess);
            for (int i = 0; i < zl.Count; i++) { var z = zl[i]; var key = (z.Vao, z.Ab, z.N); if (!ecken.TryGetValue(key, out var e)) { var ix = MemoryMarshal.Cast<byte, uint>(k.Puffer(k.Vao(z.Vao).Index).D).Slice(z.Ab, z.N); uint lo = uint.MaxValue, hi = 0; foreach (var x in ix) { lo = Math.Min(lo, x); hi = Math.Max(hi, x); } ecken[key] = e = ((int)lo, (int)(hi - lo + 1)); } G.Rechne(pDelle, 0, [(uint)b.V.Uav, (uint)q.Srv, (uint)b.K.Srv, (uint)e.n, (uint)e.ab, (uint)m, (uint)(14 * 32 + i * 64), 0], (e.n + 63) / 64, 1); }
            G.Schranke(b.V, ResourceStates.NonPixelShaderResource);
        }
    }
}
