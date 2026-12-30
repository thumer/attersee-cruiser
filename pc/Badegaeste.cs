// Badegaeste: Leute mit Bewegung am Badeplatz, dazu Griller, Liegen und Kleinkram. Daten aus werkzeug/badegaeste.py
using System.IO.Compression;
using System.Numerics;
using System.Runtime.InteropServices;
using System.Text.Json;
using Vortice.Direct3D12;
namespace AtterseeReal;

public sealed unsafe partial class Bildner
{
    sealed class Gast
    {
        public string Name; public Vector3 Ort, Nacken, Auge; public float Yaw, Blick, Fps, Phase; public int Bilder, Bahn, V0, N; public bool Schwimmt; public float[] Runde; public BlasG Koerper, Kopf; public int KopfI, KopfN, Zahl; public readonly Quaternion[] Q = new Quaternion[32]; public readonly Vector3[] T = new Vector3[32];
        public Matrix4x4 Lage, KopfLage; public float Drehung; public Vector2 Weg;
    }
    sealed class Ding { public string Name; public Vector3 Ort; public float Yaw; public BlasG B; public int I, N; public bool Schwimmt; }
    const int KNOCHEN = 19, HALS = 3, KOPF = 4; const float BADWEIT = 260;
    List<Gast> gaeste; readonly List<Ding> dinge = new(); Puf badV, badI, badA, badB, badK; int badEcken; short[] bahnen; bool badNeu = true, badRuht; double badZeit = -1; readonly float[] badKn = new float[13 * KNOCHEN * 8 + 64]; Vector3 glut; readonly Vector3 badMitte = new(-2812, 1, 3364);
    void GaesteLaden()
    {
        gaeste = new(); var f = Path.Combine(AtterseeReal.Land.Wo("daten"), "badegaeste.bin"); if (!File.Exists(f)) return;
        byte[] d; using (var z = new ZLibStream(File.OpenRead(f), CompressionMode.Decompress)) { var m = new MemoryStream(); z.CopyTo(m); d = m.ToArray(); }
        int kl = BitConverter.ToInt32(d, 4), nv = BitConverter.ToInt32(d, 8), ni = BitConverter.ToInt32(d, 12), nb = BitConverter.ToInt32(d, 16), o = 20; using var js = JsonDocument.Parse(d.AsMemory(o, kl)); o += kl; var w = js.RootElement;
        // auf die 40 Byte der Figur bringen: Ort, Normale + Stoff, Knochen, Gewichte, Atem, frei, Farbe
        var v = new byte[nv * 40]; Parallel.For(0, nv, i => { var q = d.AsSpan(20 + kl + i * 28, 28); var z = v.AsSpan(i * 40, 40); for (int j = 0; j < 3; j++) BitConverter.TryWriteBytes(z[(j * 4)..], BitConverter.ToInt16(q[(j * 2)..]) / 8000f); q.Slice(8, 6).CopyTo(z[12..]); BitConverter.TryWriteBytes(z[18..], (ushort)(Stoffe.BAD + q[6])); q.Slice(16, 8).CopyTo(z[20..]); BitConverter.TryWriteBytes(z[28..], 0f); BitConverter.TryWriteBytes(z[32..], q[7] / 255f); q.Slice(24, 4).CopyTo(z[36..]); });
        o += nv * 28; var ix = MemoryMarshal.Cast<byte, uint>(d.AsSpan(o, ni * 4)).ToArray(); o += ni * 4; bahnen = MemoryMarshal.Cast<byte, short>(d.AsSpan(o, nb * 2)).ToArray();
        Vector3 V3(JsonElement e) => new(e[0].GetSingle(), e[1].GetSingle(), e[2].GetSingle()); (int v0, int n, int i0, int m) Netz(JsonElement e) { var r = (e[0].GetInt32(), e[1].GetInt32(), e[2].GetInt32(), e[3].GetInt32()); for (int i = r.Item3; i < r.Item3 + r.Item4; i++) ix[i] += (uint)r.Item1; return r; }
        BlasG Neu(bool weich, int ab) => new() { Weich = weich, Netz = NetzNeu([0, 0, (uint)ab, 2, 0, 0, 0, 0]) }; int nr = 0;
        foreach (var e in w.GetProperty("gaeste").EnumerateArray()) { var a = Netz(e.GetProperty("koerper")); var b = Netz(e.GetProperty("kopf")); var g = new Gast { Name = e.GetProperty("n").GetString(), Ort = V3(e.GetProperty("ort")), Nacken = V3(e.GetProperty("nacken")), Auge = V3(e.GetProperty("auge")), Yaw = e.GetProperty("yaw").GetSingle(), Blick = e.GetProperty("blick").GetSingle(), Fps = e.GetProperty("fps").GetSingle(), Bilder = e.GetProperty("bilder").GetInt32(), Bahn = e.GetProperty("bahn0").GetInt32(), V0 = a.v0, Zahl = a.n, N = a.m, Koerper = Neu(true, a.i0), Kopf = Neu(false, b.i0), KopfI = b.i0, KopfN = b.m, Schwimmt = e.TryGetProperty("schwimmt", out _), Phase = nr++ * 3.7f }; if (e.TryGetProperty("bahn", out var r)) g.Runde = r.EnumerateArray().Select(x => x.GetSingle()).ToArray(); g.Drehung = 0; badEcken = Math.Max(badEcken, a.v0 + a.n); g.Koerper.Fassung = a.i0; gaeste.Add(g); }
        foreach (var e in w.GetProperty("dinge").EnumerateArray()) { var a = Netz(e.GetProperty("netz")); var g = new Ding { Name = e.GetProperty("n").GetString(), Ort = V3(e.GetProperty("ort")), Yaw = e.GetProperty("yaw").GetSingle(), B = Neu(false, a.i0), I = a.i0, N = a.m, Schwimmt = e.TryGetProperty("schwimmt", out _) }; if (g.Name == "grill") glut = g.Ort + new Vector3(0, .80f, 0); dinge.Add(g); }
        badEcken = nv; badV = Hoch(v); badI = Hoch(MemoryMarshal.AsBytes<uint>(ix).ToArray()); badA = G.Puffer(v.Length, true); badB = G.Puffer(v.Length, true); badK = G.Puffer(badKn.Length * 4); foreach (var g in gaeste) NetzSetze(g.Kopf.Netz, [(uint)badV.Srv, (uint)badI.Srv, (uint)g.KopfI, 2, 0, 0, 0, 0]); foreach (var g in dinge) NetzSetze(g.B.Netz, [(uint)badV.Srv, (uint)badI.Srv, (uint)g.I, 2, 0, 0, 0, 0]);
        Console.WriteLine($"  Badeplatz: {gaeste.Count} Leute, {dinge.Count} Dinge, {ni / 3000} Tsd. Dreiecke");
    }
    static Quaternion Um(float w) => new(0, MathF.Sin(w / 2), 0, MathF.Cos(w / 2));
    void Bewege(Gast g, float zeit, float dt, Kern k)
    {
        // Platz im Raum: Schwimmer zieht seine Runde, die Luftmatratze schaukelt; beide weichen dem Boot aus
        var p = g.Ort; float yaw = g.Yaw; var kipp = Matrix4x4.Identity;
        if (g.Runde is { } b) { float w = zeit * 6.2831853f / b[2] + 1.3f; var (s, c) = MathF.SinCos(w); const float cx = -.4216f, cz = .9068f; float u = b[0] * c, v = b[1] * s, du = -b[0] * s, dv = b[1] * c; p += new Vector3(cx * u - cz * v, 0, cz * u + cx * v); yaw = MathF.Atan2(cx * du - cz * dv, cz * du + cx * dv); }
        if (g.Runde != null || g.Schwimmt) p = Wasserlage(k, ref g.Weg, p, yaw, g.Schwimmt, dt, out kipp);
        if (g.Runde != null || g.Schwimmt || p.Y < -.5f) k.Test("bad", MathF.Round(g.Phase / 3.7f), Da(g) ? p.X : 1e9, p.Z); // die Schwaene schwimmen herum
        // Knochen zwischen zwei gespeicherten Bildern
        float t = (zeit + g.Phase) * g.Fps; t -= MathF.Floor(t / g.Bilder) * g.Bilder; int i0 = (int)t % g.Bilder, i1 = (i0 + 1) % g.Bilder; float f = t - MathF.Floor(t);
        for (int j = 0; j < KNOCHEN; j++)
        {
            int a = g.Bahn + (i0 * KNOCHEN + j) * 7, c = g.Bahn + (i1 * KNOCHEN + j) * 7; Quaternion Q(int o) => new(bahnen[o], bahnen[o + 1], bahnen[o + 2], bahnen[o + 3]); Vector3 T(int o) => new Vector3(bahnen[o + 4], bahnen[o + 5], bahnen[o + 6]) / 8000;
            var q0 = Q(a); var q1 = Q(c); if (Quaternion.Dot(q0, q1) < 0) q1 = -q1; g.Q[j] = Quaternion.Normalize(q0 * (1 - f) + q1 * f); g.T[j] = Vector3.Lerp(T(a), T(c), f);
        }
        g.Lage = new Matrix4x4(MathF.Cos(yaw), 0, MathF.Sin(yaw), p.X - C.X, 0, 1, 0, p.Y, -MathF.Sin(yaw), 0, MathF.Cos(yaw), p.Z - C.Z, 0, 0, 0, 1) * kipp;
        // wer angesprochen wird, schaut her: Kopf dreht sich langsam zur Kamera, wenn man nahe steht
        if (g.Blick > 0)
        {
            var na = Vector3.Transform(g.Nacken, g.Q[HALS]) + g.T[HALS]; var hin = C - p; hin = new(hin.X * MathF.Cos(yaw) - hin.Z * MathF.Sin(yaw), hin.Y, hin.X * MathF.Sin(yaw) + hin.Z * MathF.Cos(yaw)); hin -= na; float weit = hin.Length(); var v0 = g.Auge - g.Nacken; v0.Y = 0; var vk = Vector3.Transform(Vector3.Normalize(v0), g.Q[KOPF]); float soll = 0;
            if (weit < 7.5f) { float w = MathF.IEEERemainder(MathF.Atan2(hin.X, hin.Z) - MathF.Atan2(vk.X, vk.Z), 6.2831853f); float grenze = 1.05f - .5f * MathF.Abs(MathF.Atan2(vk.X, vk.Z)); if (MathF.Abs(w) < 2.1f) soll = Math.Clamp(w, -grenze, grenze) * Math.Clamp((7.5f - weit) / 2.5f, 0, 1) * g.Blick * (.55f + .45f * MathF.Sin(zeit * .43f + g.Phase)); }
            g.Drehung += (soll - g.Drehung) * (1 - MathF.Exp(-dt * 2.6f)); if (MathF.Abs(g.Drehung) > 1e-4f) foreach (var (j, a) in new[] { (HALS, .4f), (KOPF, 1f) }) { var r = Um(g.Drehung * a); g.Q[j] = r * g.Q[j]; g.T[j] = Vector3.Transform(g.T[j] - na, r) + na; }
        }
        var m = Matrix4x4.Transpose(Matrix4x4.CreateFromQuaternion(g.Q[KOPF])); m.M14 = g.T[KOPF].X; m.M24 = g.T[KOPF].Y; m.M34 = g.T[KOPF].Z; g.KopfLage = g.Lage * m;
    }
    Vector3 Wasserlage(Kern k, ref Vector2 weg, Vector3 p, float yaw, bool flach, float dt, out Matrix4x4 kipp)
    {
        var e = new Vector2(p.X + weg.X - (float)k.Test("x"), p.Z + weg.Y - (float)k.Test("z")); float l = e.Length(); if (l < 7) weg += e / MathF.Max(l, .3f) * MathF.Min(2.6f, 7 - l) * dt; else weg *= MathF.Exp(-dt * .12f); p.X += weg.X; p.Z += weg.Y;
        double H(float a, float b) => k.Test("see", p.X + a * MathF.Cos(yaw) + b * MathF.Sin(yaw), p.Z - a * MathF.Sin(yaw) + b * MathF.Cos(yaw)); kipp = Matrix4x4.Identity;
        if (flach) { double v = H(0, .85f), h = H(0, -.75f), li = H(.32f, 0), re = H(-.32f, 0); p.Y += (float)(v + h + li + re) / 4; float nx = -(float)(li - re) / .64f * .7f, nz = -(float)(v - h) / 1.6f * .8f; kipp = new Matrix4x4(1, nx, 0, 0, -nx, 1, -nz, 0, 0, nz, 1, 0, 0, 0, 0, 1); } else p.Y += (float)H(0, .3f) * .8f; return p;
    }
    /// <summary>Haut neu rechnen und Teile zum Bauen anmelden; weiter weg als BADWEIT steht alles still</summary>
    void GaesteRechnen(Kern k, List<(BlasG, RaytracingGeometryDescription[])> weich, float zeit)
    {
        float dt = badZeit < 0 ? 0 : (float)Math.Clamp(zeit - badZeit, 0, .1); badZeit = zeit; badRegen = k.Regen > .3f; badNacht = k.Szene[69] < -.06f; if (gaeste == null) GaesteLaden(); if (gaeste.Count == 0) return; float ab = new Vector2(C.X - badMitte.X, C.Z - badMitte.Z).Length(); bool ruht = ab > BADWEIT && !badNeu; if (ruht && badRuht) { foreach (var g in gaeste) Bewege(g, zeit, 0, k); return; } badRuht = ruht; (badA, badB) = (badB, badA); int n = 0;
        foreach (var g in gaeste) { Bewege(g, zeit, dt, k); float at = MathF.Sin((zeit + g.Phase) * (1.35f + .05f * (n % 4))); for (int j = 0; j < KNOCHEN; j++) { int o = (n * KNOCHEN + j) * 8; var q = g.Q[j]; var t = g.T[j]; badKn[o] = q.X; badKn[o + 1] = q.Y; badKn[o + 2] = q.Z; badKn[o + 3] = q.W; badKn[o + 4] = .5f * (t.X * q.W + t.Y * q.Z - t.Z * q.Y); badKn[o + 5] = .5f * (t.Y * q.W + t.Z * q.X - t.X * q.Z); badKn[o + 6] = .5f * (t.Z * q.W + t.X * q.Y - t.Y * q.X); badKn[o + 7] = -.5f * (t.X * q.X + t.Y * q.Y + t.Z * q.Z); } badKn[gaeste.Count * KNOCHEN * 8 + n++] = at * .0045f; }
        G.Schranke(badK, ResourceStates.CopyDest); G.Lade(badK, (ReadOnlySpan<float>)badKn.AsSpan(0, gaeste.Count * (KNOCHEN * 8 + 1))); G.Schranke(badK, ResourceStates.NonPixelShaderResource); G.Schranke(badA, ResourceStates.UnorderedAccess); n = 0;
        foreach (var g in gaeste) { int zahl = g.Zahl; G.Rechne(pGast, 0, [(uint)badA.Uav, (uint)badV.Srv, (uint)badK.Srv, (uint)zahl, (uint)g.V0, (uint)(n * KNOCHEN * 32), (uint)(gaeste.Count * KNOCHEN * 32 + n * 4), 0], (zahl + 63) / 64, 1); n++; }
        G.Schranke(badA, ResourceStates.NonPixelShaderResource); G.Schranke(badB, ResourceStates.NonPixelShaderResource); var alt = badNeu || ruht ? badA : badB;
        foreach (var g in gaeste) { NetzSetze(g.Koerper.Netz, [(uint)badA.Srv, (uint)badI.Srv, (uint)g.Koerper.Fassung, 2, (uint)alt.Srv, 0, (uint)badV.Srv, 0]); weich.Add((g.Koerper, [Gpu.Dreiecke(badA.Ort, 40, badEcken, badI.Ort + (ulong)g.Koerper.Fassung * 4, g.N)])); if (g.Kopf.P == null) weich.Add((g.Kopf, [Gpu.Dreiecke(badV.Ort, 40, badEcken, badI.Ort + (ulong)g.KopfI * 4, g.KopfN)])); }
        foreach (var g in dinge) if (g.B.P == null) weich.Add((g.B, [Gpu.Dreiecke(badV.Ort, 40, badEcken, badI.Ort + (ulong)g.I * 4, g.N)])); badNeu = false;
    }
    /// <summary>Bei Regen gehen alle heim, nach Sonnenuntergang bleiben nur die an den Tischen und am Griller</summary>
    bool badRegen, badNacht; bool Da(Gast g) => !badRegen && (!badNacht || g.Name[0] is 't' or 'r' or 'g');
    void GaesteStellen(Action<int, Matrix4x4, (int, int, int, int), byte, ulong, float, float, Vector4, Vector4, Vector4, bool> stueck)
    {
        if (gaeste == null || gaeste.Count == 0 || badRuht && new Vector2(C.X - badMitte.X, C.Z - badMitte.Z).Length() > 900) return; int n = 0; Matrix4x4 floss = default;
        foreach (var g in gaeste) { if (g.Schwimmt) floss = g.Lage; if (g.Koerper.P == null || !Da(g)) { n++; continue; } stueck(g.Koerper.Netz, g.Lage, (7, n, 0, 0), 1, g.Koerper.P.Ort, 4, 0, new(-1), default, default, false); stueck(g.Kopf.Netz, g.KopfLage, (7, n, 1, 0), 1, g.Kopf.P.Ort, 4, 0, new(-1), default, default, true); n++; }
        foreach (var g in dinge) { if (g.B.P == null) continue; var m = g.Schwimmt ? floss : new Matrix4x4(MathF.Cos(g.Yaw), 0, MathF.Sin(g.Yaw), g.Ort.X - C.X, 0, 1, 0, g.Ort.Y, -MathF.Sin(g.Yaw), 0, MathF.Cos(g.Yaw), g.Ort.Z - C.Z, 0, 0, 0, 1); stueck(g.B.Netz, m, (8, n++, 0, 0), 1, g.B.P.Ort, 4, 0, new(-1), default, default, true); }
    }
    /// <summary>Duenner Rauch ueber dem Griller: Teilchen im Format des Spielkerns</summary>
    byte[] Grillrauch(out int zahl, float zeit, float wind)
    {
        zahl = 0; if (gaeste == null || gaeste.Count == 0 || badRegen || (C - glut).Length() > 120) return null; const int N = 34; var z = new byte[N * 48]; var f = MemoryMarshal.Cast<byte, float>(z.AsSpan()); var liste = new (float weit, int i)[N]; Vector3 P(int i, out float t, out float z0) { float a = zeit / 3.4f + i / (float)N; int r = (int)MathF.Floor(a); t = a - r; z0 = Frac((r * 7 + i) * .61803f); float w = z0 * 6.2832f; return glut + new Vector3(MathF.Cos(w) * .13f + t * t * (.35f + 2.2f * wind) + .05f * MathF.Sin(t * 7 + w), .08f + t * (1.35f + .5f * z0), MathF.Sin(w) * .13f + t * t * (.1f + .9f * wind) + .05f * MathF.Cos(t * 6 + w)); }
        for (int i = 0; i < N; i++) liste[i] = (-(P(i, out _, out _) - C).LengthSquared(), i); Array.Sort(liste, (a, b) => a.weit.CompareTo(b.weit)); for (int n = 0; n < N; n++) { int i = liste[n].i; var p = P(i, out var t, out var s); int o = n * 12; f[o] = p.X - C.X; f[o + 1] = p.Y; f[o + 2] = p.Z - C.Z; f[o + 3] = .07f + .42f * t; f[o + 4] = 1; f[o + 5] = t; f[o + 6] = s * 6 + t * .7f; f[o + 7] = .11f; f[o + 8] = .62f; f[o + 9] = 0; f[o + 10] = 0; f[o + 11] = s; }
        zahl = N; return z; static float Frac(float x) => x - MathF.Floor(x);
    }
}
