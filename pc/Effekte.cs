// Feuer, Rauch, Gischt und Kielwasser: wird ueber das entrauschte Bild gemalt bzw. in die Schaumkarte des Wassers
using System.Numerics;
using System.Runtime.InteropServices;
using Vortice.Direct3D12;
using Vortice.DXGI;
namespace AtterseeReal;

public unsafe sealed partial class Bildner
{
    ID3D12PipelineState mTeil, mGischt, mSaeule, mSpur; Bild spurT; Puf teilP, gischtP, spurV, spurI; int spurFassung = -1; const int SN = 1024; const float SK = 720;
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
        bool da = false; foreach (var z in k.Zuege) da |= z.Art is Art.Teilchen or Art.Gischt or Art.Saeule; if (!da) return; var q = RR ? aus : farbe; const ResourceStates LES = ResourceStates.NonPixelShaderResource | ResourceStates.PixelShaderResource;
        foreach (var z in k.Zuege) { if (z.Art == Art.Teilchen && Daten(k, z) is { } a) Hoch(ref teilP, a, z.Stueck * 48); else if (z.Art == Art.Gischt && Daten(k, z) is { } b) Hoch(ref gischtP, b, z.Stueck * 28); }
        G.Schranke(tiefe, LES); G.Schranke(wolkS, LES); G.Male(q, 0); uint[] K(uint d, params float[] w) { var r = new uint[12]; r[0] = d; r[1] = (uint)tiefe.Srv; r[4] = U(ZB); r[5] = U(ZH); for (int i = 0; i < w.Length; i++) r[8 + i] = U(w[i]); return r; }
        foreach (var z in k.Zuege) if (z.Art == Art.Gischt && gischtP != null) G.Zeichne(mGischt, rk, K((uint)gischtP.Srv), 6, z.Stueck); else if (z.Art == Art.Teilchen && teilP != null) G.Zeichne(mTeil, rk, K((uint)teilP.Srv), 6, z.Stueck); else if (z.Art == Art.Saeule && z.D is { Length: 4 } o) G.Zeichne(mSaeule, rk, K(0, o), 28 * 6);
        G.Lesen(q, tiefe, wolkS);
    }
}
