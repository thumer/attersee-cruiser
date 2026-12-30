// Baeume im Landesinneren: grobe Vorlage in der Ferne, volle Vorlage rund um die Kamera.
// Getauscht wird in der festen Struktur selbst (Ort und Vorlage eines Teils), danach wird sie nachgefuehrt statt neu gebaut
using System.Numerics;
using System.Runtime.InteropServices;
using Vortice.Direct3D12;
namespace AtterseeReal;

public unsafe sealed partial class Land
{
    const float NAHZELLE = 32, NAHREIN = 46, NAHRAUS = 62; const int TAUSCHMAX = 400;
    /// <summary>Ein Baum mit grober Vorlage: Teil in der Liste, feine Vorlage und Verhaeltnis der Hoehen</summary>
    struct Fernbaum { public int Teil, Netz, Bn; public float K; }
    readonly Dictionary<int, List<Fernbaum>> fernZellen = new(); readonly Dictionary<int, Fernbaum> fein = new(); readonly List<(int teil, RaytracingInstanceDescription d, uint netz)> tausch = new(); Puf teileP, tlasP; BuildRaytracingAccelerationStructureInputs tlasE; long tlasK; float nahX = 1e9f, nahZ; public int Getauscht;
    static int Nz(float x, float z) => (int)MathF.Floor((x + 13000) / NAHZELLE) + (int)MathF.Floor((z + 14000) / NAHZELLE) * 4096;
    void Fernbaum_(float x, float z, int teil, int art, int sp, int st) { int k = Nz(x, z); if (!fernZellen.TryGetValue(k, out var l)) fernZellen[k] = l = new(); var f = bn[art, sp, 0]; l.Add(new Fernbaum { Teil = teil, Netz = f.netz, Bn = art * 3 + sp, K = bn[art, sp, st].hoehe / f.hoehe }); }
    RaytracingInstanceDescription Voll(Fernbaum f) { var d = liste[f.Teil]; var m = d.Transform; float k = f.K; d.Transform = new Vortice.Mathematics.Matrix3x4(m.M11 * k, m.M12 * k, m.M13 * k, m.M14, m.M21 * k, m.M22 * k, m.M23 * k, m.M24, m.M31 * k, m.M32 * k, m.M33 * k, m.M34); d.AccelerationStructure = bn[f.Bn / 3, f.Bn % 3, 0].blas.Ort; return d; }
    /// <summary>Vor dem Zeichnen: Baeume in Reichweite fein, die anderen wieder grob</summary>
    public void NahTausch(Vector3 C)
    {
        if (teileP == null) return; float bx = C.X - nahX, bz = C.Z - nahZ; if (bx * bx + bz * bz < 36) return; nahX = C.X; nahZ = C.Z; bool hoch = C.Y - MathF.Max(Grob(C.X, C.Z), 0) > 70; tausch.Clear();
        foreach (var (t, f) in fein) { var m = liste[t].Transform; float dx = m.M14 - C.X, dz = m.M34 - C.Z; if (hoch || dx * dx + dz * dz > NAHRAUS * NAHRAUS) tausch.Add((t, liste[t], stueck[t * 4])); } foreach (var (t, _, _) in tausch) fein.Remove(t);
        if (!hoch) for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) if (fernZellen.TryGetValue(Nz(C.X + i * NAHZELLE, C.Z + j * NAHZELLE), out var l)) foreach (var f in l) { var m = liste[f.Teil].Transform; float dx = m.M14 - C.X, dz = m.M34 - C.Z; if (dx * dx + dz * dz > NAHREIN * NAHREIN || tausch.Count >= TAUSCHMAX || !fein.TryAdd(f.Teil, f)) continue; tausch.Add((f.Teil, Voll(f), (uint)f.Netz)); }
        if (tausch.Count == 0) return; Getauscht += tausch.Count; G.Schranke(teileP, ResourceStates.CopyDest); G.Schranke(Stuecke, ResourceStates.CopyDest);
        foreach (var (t, d, n) in tausch) { var e = d; uint q = n; G.Lade(teileP, new ReadOnlySpan<RaytracingInstanceDescription>(in e), (long)t * sizeof(RaytracingInstanceDescription)); G.Lade(Stuecke, new ReadOnlySpan<uint>(in q), (long)t * 16); }
        G.Schranke(teileP, ResourceStates.NonPixelShaderResource); G.Schranke(Stuecke, ResourceStates.NonPixelShaderResource); var u = tlasE; u.Flags |= RaytracingAccelerationStructureBuildFlags.PerformUpdate; G.Baue(u, tlasP, G.Kratz(tlasK), tlasP.Ort); G.L.ResourceBarrierUnorderedAccessView(null);
    }
}
