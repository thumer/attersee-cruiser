// DLSS Ray Reconstruction direkt ueber die NGX-Bibliothek des Grafiktreibers (kein SDK noetig, nichts wird mitgeliefert)
using System.Runtime.InteropServices;
using System.Text;
using Vortice.Direct3D12;
namespace AtterseeReal;

public unsafe sealed class Ngx : IDisposable
{
    [DllImport("bruecke", CallingConvention = CallingConvention.Cdecl)] static extern uint b_init(nint f, byte* id, int motor, byte* v, char* pfad, nint geraet, int version, void* info);
    [DllImport("bruecke", CallingConvention = CallingConvention.Cdecl)] static extern uint b_1(nint f, void* a);
    [DllImport("bruecke", CallingConvention = CallingConvention.Cdecl)] static extern uint b_neu(nint f, nint liste, int was, nint par, nint* griff);
    [DllImport("bruecke", CallingConvention = CallingConvention.Cdecl)] static extern uint b_rechne(nint f, nint liste, nint griff, nint par, nint ruf);
    nint fInit, fParam, fNeu, fRechne, fWeg, fSchluss;
    nint geraet, griff; nint* par; readonly Dictionary<string, nint> namen = new();
    public bool Da; public string Fehler = "";
    public int Breite, Hoehe, ZielB, ZielH;

    [StructLayout(LayoutKind.Sequential)] struct Info { public char** Pfade; public uint Anzahl; public void* Intern; public delegate* unmanaged[Cdecl]<byte*, int, int, void> Log; public int Stufe; public byte NurHier; }
    public static readonly List<string> Protokoll = new();
    [UnmanagedCallersOnly(CallConvs = [typeof(System.Runtime.CompilerServices.CallConvCdecl)])]
    static void LogAn(byte* t, int stufe, int teil) { lock (Protokoll) if (Protokoll.Count < 400) Protokoll.Add(Marshal.PtrToStringUTF8((nint)t)?.TrimEnd()); }

    static string Ordner()
    {
        foreach (var k in new[] { @"SYSTEM\CurrentControlSet\Services\nvlddmkm\NGXCore", @"SOFTWARE\NVIDIA Corporation\Global\NGXCore" })
            using (var r = Microsoft.Win32.Registry.LocalMachine.OpenSubKey(k))
                foreach (var n in new[] { "NGXPath", "FullPath" })
                    if (r?.GetValue(n) is string p && File.Exists(Path.Combine(p, "_nvngx.dll"))) return p;
        var f = Directory.GetDirectories(@"C:\Windows\System32\DriverStore\FileRepository", "nv_disp*").Where(d => File.Exists(d + @"\_nvngx.dll")).OrderByDescending(Directory.GetLastWriteTime).FirstOrDefault();
        return f;
    }
    public Ngx(ID3D12Device d)
    {
        try
        {
            geraet = d.NativePointer; var o = Ordner(); if (o == null) { Fehler = "keine NVIDIA-Bibliothek gefunden"; return; }
            var m = NativeLibrary.Load(Path.Combine(o, "_nvngx.dll")); nint F(string n) => NativeLibrary.GetExport(m, "NVSDK_NGX_D3D12_" + n);
            fInit = F("Init_ProjectID"); fParam = F("GetCapabilityParameters"); fNeu = F("CreateFeature"); fRechne = F("EvaluateFeature"); fWeg = F("ReleaseFeature"); fSchluss = F("Shutdown1");
            var daten = Path.Combine(Path.GetTempPath(), "AtterseeReal"); Directory.CreateDirectory(daten);
            var pfade = new[] { AppContext.BaseDirectory, Path.Combine(o, "ngx-builtins"), o }; var pp = (char**)Marshal.AllocHGlobal(8 * pfade.Length);
            for (int i = 0; i < pfade.Length; i++) pp[i] = (char*)Marshal.StringToHGlobalUni(pfade[i]);
            var info = (Info*)Marshal.AllocHGlobal(sizeof(Info)); *info = new Info { Pfade = pp, Anzahl = (uint)pfade.Length, Log = &LogAn, Stufe = 1, NurHier = 1 };
            fixed (byte* id = "7d3a1c52-6b0e-4f0b-9a53-3c8f0a61e610\0"u8) fixed (byte* v = "1.0\0"u8) fixed (char* dp = daten)
            { var r = b_init(fInit, id, 0, v, dp, geraet, 0x15, info); if (r != 1) { Fehler = $"Init {r:X8}"; return; } }
            nint q; var r2 = b_1(fParam, &q); if (r2 != 1) { Fehler = $"Parameter {r2:X8}"; return; }
            par = (nint*)q; Setze("Probe", 1234); if (Lies("Probe") != 1234) { Fehler = "Parameterliste unerwartet"; return; }
            Da = true;
        }
        catch (Exception e) { Fehler = e.Message; }
    }
    // MSVC legt ueberladene virtuelle Methoden rueckwaerts in die Tabelle: void*, D3D12, D3D11, int, uint, double, float, ull
    nint N(string s) { if (!namen.TryGetValue(s, out var p)) namen[s] = p = Marshal.StringToHGlobalAnsi(s); return p; }
    nint* V => *(nint**)par;
    public void Setze(string n, int x) => ((delegate* unmanaged[Cdecl]<nint*, nint, int, void>)V[3])(par, N(n), x);
    public void SetzeU(string n, uint x) => ((delegate* unmanaged[Cdecl]<nint*, nint, uint, void>)V[4])(par, N(n), x);
    public void Setze(string n, float x) => ((delegate* unmanaged[Cdecl]<nint*, nint, float, void>)V[6])(par, N(n), x);
    public void Setze(string n, ID3D12Resource x) => ((delegate* unmanaged[Cdecl]<nint*, nint, nint, void>)V[1])(par, N(n), x?.NativePointer ?? 0);
    public void SetzeP(string n, void* x) => ((delegate* unmanaged[Cdecl]<nint*, nint, void*, void>)V[0])(par, N(n), x);
    public int Lies(string n) { int x = -1; ((delegate* unmanaged[Cdecl]<nint*, nint, int*, uint>)V[11])(par, N(n), &x); return x; }

    /// <summary>Entrauscher fuer eine Bildgroesse anlegen. guete: 0 Leistung, 1 ausgewogen, 2 Qualitaet, 5 DLAA</summary>
    public bool Lege(ID3D12GraphicsCommandList l, int w, int h, int zw, int zh, int guete, int modell)
    {
        if (!Da) return false; Loese(); Breite = w; Hoehe = h; ZielB = zw; ZielH = zh;
        SetzeU("CreationNodeMask", 1); SetzeU("VisibilityNodeMask", 1); SetzeU("Width", (uint)w); SetzeU("Height", (uint)h); SetzeU("OutWidth", (uint)zw); SetzeU("OutHeight", (uint)zh);
        Setze("PerfQualityValue", guete); Setze("DLSS.Feature.Create.Flags", 1 | 2 | 8); Setze("DLSS.Enable.Output.Subrects", 0); Setze("DLSS.Denoise.Mode", 1); SetzeU("DLSS.Roughness.Mode", 1); SetzeU("DLSS.Use.HW.Depth", 1);
        foreach (var k in new[] { "DLAA", "Quality", "Balanced", "Performance", "UltraPerformance" }) SetzeU("RayReconstruction.Hint.Render.Preset." + k, (uint)modell);
        nint g; var r = b_neu(fNeu, l.NativePointer, 13, (nint)par, &g); if (r != 1) { Fehler = $"Entrauscher {r:X8}"; return false; }
        griff = g; return true;
    }
    public bool Rechne(ID3D12GraphicsCommandList l) { var r = b_rechne(fRechne, l.NativePointer, griff, (nint)par, 0); if (r != 1) Fehler = $"Rechnen {r:X8}"; return r == 1; }
    void Loese() { if (griff != 0) { b_1(fWeg, (void*)griff); griff = 0; } }
    public void Dispose() { Loese(); if (Da) b_1(fSchluss, (void*)geraet); Da = false; }
}
