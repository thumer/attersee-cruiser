// Ausgabe des Badeplatzes fuer die Webseite (Ordner app im Hauptverzeichnis): Umgebung WEBPLATZ=Datei setzen und das Spiel einmal starten, dann tools/platz.py im Hauptverzeichnis
using System.Numerics;
using System.Runtime.InteropServices;
namespace AtterseeReal;

public unsafe sealed partial class Land
{
    static readonly string webZiel = Environment.GetEnvironmentVariable("WEBPLATZ"); readonly List<float> webV = new(), webS = new(), webB = new(); readonly List<uint> webI = new(); int webAb;
    void WebStein(Matrix4x4 m, Vector3 p, uint ton) { if (webZiel != null) webS.AddRange([p.X, p.Y, p.Z, m.M11, m.M12, m.M13, m.M21, m.M22, m.M23, m.M31, m.M32, m.M33, ton]); }
    void WebBaum(float x, float z, float h, int art, float breit) { if (webZiel != null) webB.AddRange([x, PlatzH(x, z), z, h, art, breit]); }
    // gepackte Werte (Normale, Farbe) nicht anruehren: selbst + 0 kippt bei ihnen ein Bit
    void WebTeile(Bau k) { if (webZiel == null) return; for (int i = webAb; i < k.I.Count; i++) { int o = (int)k.I[i] * 6; webV.Add(k.V[o] + k.ox); webV.Add(k.V[o + 1]); webV.Add(k.V[o + 2] + k.oz); for (int j = 3; j < 6; j++) webV.Add(k.V[o + j]); } }
    void WebSchreiben(double[] tritt, float x0, float z0, float d, int nx, int nz)
    {
        if (webZiel == null) return; using var w = new BinaryWriter(File.Create(webZiel)); void Feld<T>(ReadOnlySpan<T> a) where T : unmanaged { w.Write(a.Length); w.Write(MemoryMarshal.AsBytes(a)); }
        w.Write(PX); w.Write(PZ); w.Write(PN); w.Write(PD); Feld<float>(ph); Feld<byte>(pk); Feld<float>(CollectionsMarshal.AsSpan(webV)); Feld<float>(CollectionsMarshal.AsSpan(webS)); Feld<float>(CollectionsMarshal.AsSpan(webB)); w.Write(x0); w.Write(z0); w.Write(d); w.Write(nx); w.Write(nz); Feld<float>(tritt.Take(nx * nz).Select(x => (float)x).ToArray());
        Console.WriteLine($"  Webplatz: {webV.Count / 18} Dreiecke, {webS.Count / 13} Steine, {webB.Count / 6} Pflanzen");
    }
}
