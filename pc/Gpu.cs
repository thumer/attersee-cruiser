// Duenne Schicht ueber Direct3D 12: Geraet, Befehlslisten, Puffer, Texturen, bindungsfreie Beschreibungen, Shader, Raytracing-Strukturen
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using Vortice.Direct3D;
using Vortice.Direct3D12;
using Vortice.Dxc;
using Vortice.DXGI;
namespace AtterseeReal;

public sealed class Puf { public ID3D12Resource R; public long N; public int Srv = -1, Uav = -1; public ResourceStates Z; public ulong Ort => R.GPUVirtualAddress; }
public sealed class Bild { public ID3D12Resource R; public int B, H, T = 1, Mips = 1; public Format F; public int Srv = -1; public int[] Uav = []; public ResourceStates Z; public int U => Uav[0]; }

public unsafe sealed class Gpu : IDisposable
{
    public const int Bilder = 2;
    public IDXGIFactory6 F; public ID3D12Device5 D; public ID3D12CommandQueue Q; public ID3D12GraphicsCommandList4 L; public string Name;
    readonly ID3D12CommandAllocator[] al = new ID3D12CommandAllocator[Bilder]; readonly ulong[] stand = new ulong[Bilder]; ID3D12Fence fence; ulong wert; readonly AutoResetEvent ev = new(false); public int I;
    public ID3D12DescriptorHeap Heap; readonly int schritt; int frei; readonly Stack<int> lose = new();
    readonly Puf[] ring = new Puf[Bilder]; readonly byte*[] ringP = new byte*[Bilder]; long ringN; const long RING = 384L << 20;
    readonly List<(ulong, IDisposable)> muell = new(); readonly List<(ulong, int)> muellD = new();
    public ID3D12RootSignature Wurzel; public ulong Stand => wert;
    ID3D12QueryHeap zeitH; Puf zeitP; readonly List<string>[] zeitN = { new(), new() }; public readonly Dictionary<string, double> Zeiten = new(); ulong takt;

    public Gpu(bool pruef = false)
    {
        if (pruef && D3D12.D3D12GetDebugInterface(out Vortice.Direct3D12.Debug.ID3D12Debug dbg).Success) dbg.EnableDebugLayer();
        F = DXGI.CreateDXGIFactory2<IDXGIFactory6>(false); F.EnumAdapterByGpuPreference(0, GpuPreference.HighPerformance, out IDXGIAdapter1 ad); Name = ad.Description1.Description;
        D = D3D12.D3D12CreateDevice<ID3D12Device5>(ad, FeatureLevel.Level_12_1);
        if (D.CheckFeatureSupport<FeatureDataD3D12Options5>(Vortice.Direct3D12.Feature.Options5).RaytracingTier < RaytracingTier.Tier1_1) throw new Exception("Diese Grafikkarte kann kein Raytracing (DXR 1.1). Nötig ist eine GeForce RTX oder vergleichbar.");
        Q = D.CreateCommandQueue<ID3D12CommandQueue>(new CommandQueueDescription(CommandListType.Direct, CommandQueuePriority.High)); fence = D.CreateFence<ID3D12Fence>(0);
        for (int i = 0; i < Bilder; i++) al[i] = D.CreateCommandAllocator<ID3D12CommandAllocator>(CommandListType.Direct);
        L = D.CreateCommandList<ID3D12GraphicsCommandList4>(0, CommandListType.Direct, al[0], null); L.Close();
        Heap = D.CreateDescriptorHeap<ID3D12DescriptorHeap>(new DescriptorHeapDescription(DescriptorHeapType.ConstantBufferViewShaderResourceViewUnorderedAccessView, 60000, DescriptorHeapFlags.ShaderVisible)); schritt = (int)D.GetDescriptorHandleIncrementSize(DescriptorHeapType.ConstantBufferViewShaderResourceViewUnorderedAccessView);
        for (int i = 0; i < Bilder; i++) { ring[i] = new Puf { R = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Upload), HeapFlags.None, ResourceDescription.Buffer((ulong)RING), ResourceStates.GenericRead), N = RING }; void* p; ring[i].R.Map(0, null, &p); ringP[i] = (byte*)p; }
        StaticSamplerDescription S(int r, Filter f, TextureAddressMode m) => new(ShaderVisibility.All, (uint)r, 0) { Filter = f, AddressU = m, AddressV = m, AddressW = m, MaxAnisotropy = 8, MaxLOD = float.MaxValue };
        var fl = RootSignatureFlags.ConstantBufferViewShaderResourceViewUnorderedAccessViewHeapDirectlyIndexed;
        var rs = new RootSignatureDescription1(fl, new[] { new RootParameter1(new RootConstants(0, 0, 32), ShaderVisibility.All), new RootParameter1(RootParameterType.ConstantBufferView, new RootDescriptor1(1, 0), ShaderVisibility.All) },
            new[] { S(0, Filter.MinMagMipLinear, TextureAddressMode.Wrap), S(1, Filter.MinMagMipLinear, TextureAddressMode.Clamp), S(2, Filter.MinMagMipPoint, TextureAddressMode.Clamp), S(3, Filter.Anisotropic, TextureAddressMode.Wrap) });
        Wurzel = D.CreateRootSignature(new VersionedRootSignatureDescription(rs));
        zeitH = D.CreateQueryHeap<ID3D12QueryHeap>(new QueryHeapDescription(QueryHeapType.Timestamp, 128 * Bilder)); zeitP = new Puf { R = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Readback), HeapFlags.None, ResourceDescription.Buffer(128 * 8 * Bilder), ResourceStates.CopyDest) }; Q.GetTimestampFrequency(out takt);
    }
    // ---------- Bildtakt
    public void Beginne()
    {
        Warte(stand[I]); Aufraeumen(); LiesZeiten(); al[I].Reset(); L.Reset(al[I], null); ringN = 0; Setze(); zeitN[I].Clear();
    }
    public void Setze() { L.SetDescriptorHeaps(Heap); L.SetComputeRootSignature(Wurzel); }
    public void Schicke() { if (zeitN[I].Count > 0) L.ResolveQueryData(zeitH, QueryType.Timestamp, (uint)(I * 128), (uint)zeitN[I].Count, zeitP.R, (ulong)(I * 1024)); L.Close(); Q.ExecuteCommandList(L); Q.Signal(fence, ++wert); stand[I] = wert; I = (I + 1) % Bilder; }
    public void WarteAlle() { Q.Signal(fence, ++wert); Warte(wert); Aufraeumen(); }
    void Warte(ulong w) { if (fence.CompletedValue >= w) return; fence.SetEventOnCompletion(w, ev); ev.WaitOne(); }
    /// <summary>Einmalige Arbeit sofort ausfuehren</summary>
    public void Jetzt(Action a) { WarteAlle(); Beginne(); a(); Schicke(); WarteAlle(); }
    public void Marke(string n) { if (zeitN[I].Count < 120) { L.EndQuery(zeitH, QueryType.Timestamp, (uint)(I * 128 + zeitN[I].Count)); zeitN[I].Add(n); } }
    void LiesZeiten() { var n = zeitN[I]; if (n.Count < 2 || stand[I] == 0) return; void* p; zeitP.R.Map(0, null, &p); var t = (ulong*)p + I * 128; for (int k = 1; k < n.Count; k++) { var ms = (t[k] - t[k - 1]) * 1000.0 / takt; Zeiten[n[k]] = Zeiten.TryGetValue(n[k], out var a) ? a * .9 + ms * .1 : ms; } zeitP.R.Unmap(0); }
    void Aufraeumen() { var f = fence.CompletedValue; for (int i = muell.Count - 1; i >= 0; i--) if (muell[i].Item1 <= f) { muell[i].Item2.Dispose(); muell.RemoveAt(i); } for (int i = muellD.Count - 1; i >= 0; i--) if (muellD[i].Item1 <= f) { lose.Push(muellD[i].Item2); muellD.RemoveAt(i); } }
    public void Weg(Puf p) { if (p == null) return; muell.Add((wert + 1, p.R)); if (p.Srv >= 0) muellD.Add((wert + 1, p.Srv)); if (p.Uav >= 0) muellD.Add((wert + 1, p.Uav)); }
    public void Weg(Bild p) { if (p == null) return; muell.Add((wert + 1, p.R)); if (p.Srv >= 0) muellD.Add((wert + 1, p.Srv)); foreach (var u in p.Uav) muellD.Add((wert + 1, u)); }
    // ---------- Beschreibungen
    int Neu() => lose.Count > 0 ? lose.Pop() : frei++;
    public CpuDescriptorHandle Cpu(int i) => new(Heap.GetCPUDescriptorHandleForHeapStart(), i, (uint)schritt);
    public GpuDescriptorHandle GpuH(int i) => new(Heap.GetGPUDescriptorHandleForHeapStart(), i, (uint)schritt);
    // ---------- Puffer
    public Puf Puffer(long n, bool uav = false, ResourceStates z = ResourceStates.Common, bool roh = true, string name = null)
    {
        n = Math.Max(16, (n + 3) & ~3L); var p = new Puf { N = n, Z = z }; p.R = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Default), HeapFlags.None, ResourceDescription.Buffer((ulong)n, uav ? ResourceFlags.AllowUnorderedAccess : ResourceFlags.None), z == ResourceStates.RaytracingAccelerationStructure ? z : ResourceStates.Common); if (name != null) p.R.Name = name;
        if (roh && n < 1L << 32) { p.Srv = Neu(); D.CreateShaderResourceView(p.R, new ShaderResourceViewDescription { Format = Format.R32_Typeless, ViewDimension = Vortice.Direct3D12.ShaderResourceViewDimension.Buffer, Shader4ComponentMapping = ShaderComponentMapping.Default, Buffer = new BufferShaderResourceView { NumElements = (uint)(n / 4), Flags = BufferShaderResourceViewFlags.Raw } }, Cpu(p.Srv)); if (uav) { p.Uav = Neu(); D.CreateUnorderedAccessView(p.R, null, new UnorderedAccessViewDescription { Format = Format.R32_Typeless, ViewDimension = Vortice.Direct3D12.UnorderedAccessViewDimension.Buffer, Buffer = new BufferUnorderedAccessView { NumElements = (uint)(n / 4), Flags = BufferUnorderedAccessViewFlags.Raw } }, Cpu(p.Uav)); } }
        return p;
    }
    /// <summary>Daten in diesem Bild hochladen (Ziel muss danach mit Schranke lesbar gemacht werden)</summary>
    public void Lade(Puf ziel, ReadOnlySpan<byte> d, long ab = 0) { if (d.Length == 0) return; var o = Platz(d.Length, 16); d.CopyTo(new Span<byte>(ringP[I] + o, d.Length)); L.CopyBufferRegion(ziel.R, (ulong)ab, ring[I].R, (ulong)o, (ulong)d.Length); }
    public void Lade<T>(Puf ziel, ReadOnlySpan<T> d, long ab = 0) where T : unmanaged => Lade(ziel, MemoryMarshal.AsBytes(d), ab);
    long Platz(long n, int al) { ringN = (ringN + al - 1) / al * al; if (ringN + n > RING) throw new Exception($"Upload voll ({n})"); var o = ringN; ringN += n; return o; }
    public ulong Konst<T>(in T x) where T : unmanaged { var o = Platz(sizeof(T), 256); *(T*)(ringP[I] + o) = x; return ring[I].Ort + (ulong)o; }
    /// <summary>Fluechtige Daten direkt aus dem Upload-Speicher (nur fuer dieses Bild)</summary>
    public ulong Fluechtig<T>(ReadOnlySpan<T> d, int al = 16) where T : unmanaged { var b = MemoryMarshal.AsBytes(d); var o = Platz(Math.Max(16, b.Length), al); b.CopyTo(new Span<byte>(ringP[I] + o, b.Length)); return ring[I].Ort + (ulong)o; }
    public Puf Fest<T>(ReadOnlySpan<T> d, string name = null) where T : unmanaged
    {
        var b = MemoryMarshal.AsBytes(d); var p = Puffer(b.Length, name: name); int i = 0; const int T_ = 256 << 20;
        while (i < b.Length) { int n = Math.Min(T_, b.Length - i); int j = i; var ptr = (nint)Unsafe.AsPointer(ref MemoryMarshal.GetReference(b)); Jetzt(() => Lade(p, new ReadOnlySpan<byte>((byte*)ptr + j, n), j)); i += n; }
        return p;
    }
    // ---------- Bilder
    public Bild Textur(int b, int h, Format f, bool uav = false, int mips = 1, int t = 1, bool feld = false, Format sicht = Format.Unknown, bool wuerfel = false, bool malen = false)
    {
        if (mips == 0) mips = 1 + (int)Math.Log2(Math.Max(b, h)); var x = new Bild { B = b, H = h, T = t, Mips = mips, F = f, Z = ResourceStates.Common }; if (sicht == Format.Unknown) sicht = f; bool d3 = t > 1 && !feld;
        var de = d3 ? ResourceDescription.Texture3D(f, (uint)b, (uint)h, (ushort)t, (ushort)mips, uav ? ResourceFlags.AllowUnorderedAccess : 0) : ResourceDescription.Texture2D(f, (uint)b, (uint)h, (ushort)t, (ushort)mips, 1, 0, (uav ? ResourceFlags.AllowUnorderedAccess : 0) | (malen ? ResourceFlags.AllowRenderTarget : 0));
        x.R = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Default), HeapFlags.None, de, ResourceStates.Common); x.Srv = Neu(); var sd = new ShaderResourceViewDescription { Format = sicht, Shader4ComponentMapping = ShaderComponentMapping.Default };
        if (d3) { sd.ViewDimension = Vortice.Direct3D12.ShaderResourceViewDimension.Texture3D; sd.Texture3D.MipLevels = (uint)mips; } else if (feld) { sd.ViewDimension = Vortice.Direct3D12.ShaderResourceViewDimension.Texture2DArray; sd.Texture2DArray.MipLevels = (uint)mips; sd.Texture2DArray.ArraySize = (uint)t; } else { sd.ViewDimension = Vortice.Direct3D12.ShaderResourceViewDimension.Texture2D; sd.Texture2D.MipLevels = (uint)mips; }
        D.CreateShaderResourceView(x.R, sd, Cpu(x.Srv));
        if (uav) { x.Uav = new int[mips]; for (int m = 0; m < mips; m++) { x.Uav[m] = Neu(); var ud = new UnorderedAccessViewDescription { Format = f }; if (d3) { ud.ViewDimension = Vortice.Direct3D12.UnorderedAccessViewDimension.Texture3D; ud.Texture3D.MipSlice = (uint)m; ud.Texture3D.WSize = (uint)Math.Max(1, t >> m); } else if (feld) { ud.ViewDimension = Vortice.Direct3D12.UnorderedAccessViewDimension.Texture2DArray; ud.Texture2DArray.MipSlice = (uint)m; ud.Texture2DArray.ArraySize = (uint)t; } else { ud.ViewDimension = Vortice.Direct3D12.UnorderedAccessViewDimension.Texture2D; ud.Texture2D.MipSlice = (uint)m; } D.CreateUnorderedAccessView(x.R, null, ud, Cpu(x.Uav[m])); } }
        return x;
    }
    /// <summary>Eine Bildebene hochladen; innerhalb von Beginne/Schicke</summary>
    public void LadeBild(Bild x, ReadOnlySpan<byte> d, int zeile, int mip = 0, int schicht = 0)
    {
        Schranke(x, ResourceStates.CopyDest); int block = x.F is Format.BC7_UNorm or Format.BC7_UNorm_SRgb or Format.BC5_UNorm or Format.BC1_UNorm_SRgb or Format.BC1_UNorm or Format.BC4_UNorm or Format.BC3_UNorm_SRgb ? 4 : 1; int b = Math.Max(1, x.B >> mip), h = Math.Max(1, x.H >> mip), hz = (h + block - 1) / block; int zp = (zeile + 255) & ~255; var o = Platz((long)zp * hz, 512);
        for (int y = 0; y < hz; y++) d.Slice(y * zeile, zeile).CopyTo(new Span<byte>(ringP[I] + o + (long)y * zp, zeile));
        var fp = new PlacedSubresourceFootPrint { Offset = (ulong)o, Footprint = new SubresourceFootPrint(x.F, (uint)((b + block - 1) / block * block), (uint)(hz * block), 1, (uint)zp) }; L.CopyTextureRegion(new TextureCopyLocation(x.R, (uint)(mip + schicht * x.Mips)), 0, 0, 0, new TextureCopyLocation(ring[I].R, fp));
    }
    public byte[] Hole(Bild x, int bpp)
    {
        int zp = (x.B * bpp + 255) & ~255; var rb = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Readback), HeapFlags.None, ResourceDescription.Buffer((ulong)((long)zp * x.H)), ResourceStates.CopyDest);
        Jetzt(() => { Schranke(x, ResourceStates.CopySource); L.CopyTextureRegion(new TextureCopyLocation(rb, new PlacedSubresourceFootPrint { Footprint = new SubresourceFootPrint(x.F, (uint)x.B, (uint)x.H, 1, (uint)zp) }), 0, 0, 0, new TextureCopyLocation(x.R, 0)); });
        void* p; rb.Map(0, null, &p); var r = new byte[x.B * bpp * x.H]; for (int y = 0; y < x.H; y++) new ReadOnlySpan<byte>((byte*)p + (long)y * zp, x.B * bpp).CopyTo(r.AsSpan(y * x.B * bpp)); rb.Unmap(0); rb.Dispose(); return r;
    }
    public byte[] Hole(Puf x, long n) { var rb = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Readback), HeapFlags.None, ResourceDescription.Buffer((ulong)n), ResourceStates.CopyDest); Jetzt(() => { Schranke(x, ResourceStates.CopySource); L.CopyBufferRegion(rb, 0, x.R, 0, (ulong)n); }); void* p; rb.Map(0, null, &p); var r = new byte[n]; new ReadOnlySpan<byte>(p, (int)n).CopyTo(r); rb.Unmap(0); rb.Dispose(); return r; }
    // ---------- Schranken
    public void Schranke(Bild x, ResourceStates z) { if (x.Z == z) { if (z == ResourceStates.UnorderedAccess) L.ResourceBarrierUnorderedAccessView(x.R); return; } L.ResourceBarrierTransition(x.R, x.Z, z); x.Z = z; }
    public void Schranke(Puf x, ResourceStates z) { if (x.Z == z) { if (z == ResourceStates.UnorderedAccess) L.ResourceBarrierUnorderedAccessView(x.R); return; } L.ResourceBarrierTransition(x.R, x.Z, z); x.Z = z; }
    public void Lesen(params Bild[] x) { foreach (var b in x) Schranke(b, ResourceStates.NonPixelShaderResource); }
    public void Schreiben(params Bild[] x) { foreach (var b in x) Schranke(b, ResourceStates.UnorderedAccess); }
    // ---------- Shader
    static readonly string Ord = Path.Combine(AppContext.BaseDirectory, "shader"), Lager = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AtterseeReal", "shader");
    public ID3D12PipelineState Rechner(string datei, string einstieg = "main", params string[] def) => D.CreateComputePipelineState<ID3D12PipelineState>(new ComputePipelineStateDescription { RootSignature = Wurzel, ComputeShader = Code("cs_6_8", datei, einstieg, def) });
    /// <summary>Zeichenschritt ueber dem fertigen Bild; Farben sind schon mit der Deckkraft malgenommen</summary>
    public ID3D12PipelineState Maler(string datei, string name, Format ziel)
    {
        var b = new BlendDescription(Blend.One, Blend.InverseSourceAlpha); return D.CreateGraphicsPipelineState<ID3D12PipelineState>(new GraphicsPipelineStateDescription { RootSignature = Wurzel, VertexShader = Code("vs_6_8", datei, name + "V"), PixelShader = Code("ps_6_8", datei, name + "P"), BlendState = b, SampleMask = uint.MaxValue, RasterizerState = RasterizerDescription.CullNone, DepthStencilState = DepthStencilDescription.None, PrimitiveTopologyType = PrimitiveTopologyType.Triangle, RenderTargetFormats = [ziel], SampleDescription = SampleDescription.Default });
    }
    ID3D12DescriptorHeap malH; public CpuDescriptorHandle MalPlatz => malH.GetCPUDescriptorHandleForHeapStart(); public uint MalSchritt => D.GetDescriptorHandleIncrementSize(DescriptorHeapType.RenderTargetView); public void Male(Bild ziel, int platz) { malH ??= D.CreateDescriptorHeap<ID3D12DescriptorHeap>(new DescriptorHeapDescription(DescriptorHeapType.RenderTargetView, 8)); var h = new CpuDescriptorHandle(malH.GetCPUDescriptorHandleForHeapStart(), platz, D.GetDescriptorHandleIncrementSize(DescriptorHeapType.RenderTargetView)); D.CreateRenderTargetView(ziel.R, null, h); Schranke(ziel, ResourceStates.RenderTarget); L.OMSetRenderTargets(h, null); L.RSSetViewport(0, 0, ziel.B, ziel.H, 0, 1); L.RSSetScissorRect(ziel.B, ziel.H); L.IASetPrimitiveTopology(PrimitiveTopology.TriangleList); L.SetGraphicsRootSignature(Wurzel); }
    public void Zeichne(ID3D12PipelineState p, ulong rahmen, ReadOnlySpan<uint> k, int ecken, int stueck = 1) { L.SetPipelineState(p); L.SetGraphicsRootConstantBufferView(1, rahmen); fixed (uint* q = k) L.SetGraphicsRoot32BitConstants(0, (uint)k.Length, q, 0); L.DrawInstanced((uint)ecken, (uint)stueck, 0, 0); }
    byte[] Code(string profil, string datei, string einstieg, params string[] def)
    {
        var alles = new StringBuilder((Environment.GetEnvironmentVariable("AR_O") ?? "") + (profil[0] == 'c' ? "" : profil) + einstieg + string.Join(";", def)); foreach (var f in Directory.GetFiles(Ord, "*.hlsl*").Order()) if (f.EndsWith(".hlsli") || Path.GetFileName(f) == datei) alles.Append(File.ReadAllText(f));
        var k = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(alles.ToString())))[..24]; Directory.CreateDirectory(Lager); var ziel = Path.Combine(Lager, k + ".cso"); byte[] c;
        if (File.Exists(ziel)) c = File.ReadAllBytes(ziel);
        else
        {
            var a = new List<string> { "-E", einstieg, "-T", profil, Environment.GetEnvironmentVariable("AR_O") ?? "-O3", "-I", Ord, "-HV", "2021", "-enable-16bit-types", "-all-resources-bound", "-Wno-ambig-lit-shift" }; foreach (var d in def) { a.Add("-D"); a.Add(d); }
            using var inc = new Inc(); using var r = DxcCompiler.Compile(File.ReadAllText(Path.Combine(Ord, datei)), a.ToArray(), inc); var f = r.GetErrors(); if (r.GetStatus().Failure) throw new Exception(datei + ":\n" + f); c = r.GetOutput(DxcOutKind.Object).AsBytes(); File.WriteAllBytes(ziel, c);
        }
        return c;
    }
    sealed class Inc : SharpGen.Runtime.CallbackBase, IDxcIncludeHandler { public SharpGen.Runtime.Result LoadSource(string f, out IDxcBlob b) { var q = File.ReadAllBytes(Path.Combine(Ord, Path.GetFileName(f))); fixed (byte* p = q) b = DxcCompiler.Utils.CreateBlob((nint)p, (uint)q.Length, 65001); return SharpGen.Runtime.Result.Ok; } }
    public void Rechne(ID3D12PipelineState p, ulong rahmen, ReadOnlySpan<uint> k, int x, int y, int z = 1) { L.SetPipelineState(p); if (rahmen != 0) L.SetComputeRootConstantBufferView(1, rahmen); fixed (uint* q = k) if (k.Length > 0) L.SetComputeRoot32BitConstants(0, (uint)k.Length, q, 0); L.Dispatch((uint)x, (uint)y, (uint)z); }
    public static uint F32(float f) => BitConverter.SingleToUInt32Bits(f);
    // ---------- Raytracing
    Puf kratz; public ulong Kratz(long n) { if (kratz == null || kratz.N < n) { Weg(kratz); kratz = Puffer(Math.Max(n, 64L << 20), true, roh: false); } return kratz.Ort; }
    public static RaytracingGeometryDescription Dreiecke(ulong vb, int schritt, int ecken, ulong ib, int indizes, bool dicht = true, Format fi = Format.R32_UInt) => new(new RaytracingGeometryTrianglesDescription(new GpuVirtualAddressAndStride(vb, (ulong)schritt), Format.R32G32B32_Float, (uint)ecken, 0, ib, ib == 0 ? Format.Unknown : fi, (uint)indizes), dicht ? RaytracingGeometryFlags.Opaque : RaytracingGeometryFlags.NoDuplicateAnyHitInvocation);
    public (long gross, long kratz, long neu) Mass(BuildRaytracingAccelerationStructureInputs e) { var i = D.GetRaytracingAccelerationStructurePrebuildInfo(e); return ((long)i.ResultDataMaxSizeInBytes, (long)i.ScratchDataSizeInBytes, (long)i.UpdateScratchDataSizeInBytes); }
    public void Baue(BuildRaytracingAccelerationStructureInputs e, Puf ziel, ulong kr, ulong quelle = 0) { L.BuildRaytracingAccelerationStructure(new BuildRaytracingAccelerationStructureDescription { DestinationAccelerationStructureData = ziel.Ort, Inputs = e, SourceAccelerationStructureData = quelle, ScratchAccelerationStructureData = kr }); }
    /// <summary>Feste Struktur bauen und verdichten</summary>
    public Puf BlasFest(RaytracingGeometryDescription[] g, string name = null)
    {
        var e = new BuildRaytracingAccelerationStructureInputs { Type = RaytracingAccelerationStructureType.BottomLevel, Layout = ElementsLayout.Array, DescriptorsCount = (uint)g.Length, GeometryDescriptions = g, Flags = RaytracingAccelerationStructureBuildFlags.PreferFastTrace | RaytracingAccelerationStructureBuildFlags.AllowCompaction }; var (n, k, _) = Mass(e);
        var a = Puffer(n, true, ResourceStates.RaytracingAccelerationStructure, false); var info = Puffer(16, true, roh: false); var rb = D.CreateCommittedResource<ID3D12Resource>(new HeapProperties(HeapType.Readback), HeapFlags.None, ResourceDescription.Buffer(16), ResourceStates.CopyDest); var kr = Puffer(k, true, roh: false);
        Jetzt(() => { Schranke(info, ResourceStates.UnorderedAccess); L.BuildRaytracingAccelerationStructure(new BuildRaytracingAccelerationStructureDescription { DestinationAccelerationStructureData = a.Ort, Inputs = e, ScratchAccelerationStructureData = kr.Ort }, new[] { new RaytracingAccelerationStructurePostBuildInfoDescription { DestBuffer = info.Ort, InfoType = RaytracingAccelerationStructurePostBuildInfoType.CompactedSize } }); L.ResourceBarrierUnorderedAccessView(null); Schranke(info, ResourceStates.CopySource); L.CopyBufferRegion(rb, 0, info.R, 0, 8); });
        void* p; rb.Map(0, null, &p); long m = *(long*)p; rb.Unmap(0); rb.Dispose(); var z = Puffer(m, true, ResourceStates.RaytracingAccelerationStructure, false, name); Jetzt(() => { L.CopyRaytracingAccelerationStructure(z.Ort, a.Ort, RaytracingAccelerationStructureCopyMode.Compact); L.ResourceBarrierUnorderedAccessView(null); }); a.R.Dispose(); info.R.Dispose(); kr.R.Dispose(); return z;
    }
    public int SrvTlas(Puf p, int alt = -1) { var i = alt >= 0 ? alt : Neu(); D.CreateShaderResourceView(null, new ShaderResourceViewDescription { ViewDimension = Vortice.Direct3D12.ShaderResourceViewDimension.RaytracingAccelerationStructure, Shader4ComponentMapping = ShaderComponentMapping.Default, RaytracingAccelerationStructure = new RaytracingAccelerationStructureShaderResourceView { Location = p.Ort } }, Cpu(i)); return i; }
    public void Dispose() { WarteAlle(); }
}
