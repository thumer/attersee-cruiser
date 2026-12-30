using System.Diagnostics;
using System.Runtime.InteropServices;
namespace AtterseeReal;

static class Start
{
    public static string App()
    {
        for (var d = new DirectoryInfo(AppContext.BaseDirectory); d != null; d = d.Parent) { var p = Path.Combine(d.FullName, "app"); if (File.Exists(Path.Combine(p, "cruiser.wasm"))) return p; }
        throw new Exception("Der Ordner app mit cruiser.wasm fehlt.");
    }
    /// <summary>Spielkern laden und laufen lassen, bis er bereit ist</summary>
    public static Kern Laden(int w, int h, int flags = 1, double x = double.NaN, double z = double.NaN, double th = double.NaN)
    {
        var k = new Kern(App()); bool bereit = false; k.Tu += (w_, _) => { if (w_ == "bereit") bereit = true; }; k.Start("", w, h, flags, x, z, th); var u = Stopwatch.StartNew();
        while (!bereit && k.Absturz == null && u.Elapsed.TotalSeconds < 60) { k.Takt(1 / 60.0); if (k.Offen > 0) Thread.Sleep(1); } if (!bereit) throw new Exception("Spielkern nicht bereit: " + (k.Absturz ?? k.Stand)); for (int i = 0; i < 600 && k.Offen > 0; i++) { k.Lade(); Thread.Sleep(5); } k.Lade(); k.Namen(); return k;
    }
    /// <summary>Bilder ohne Fenster: bild ordner/ [allgemeines] -- name [kam x y z zx zy zz fov | blick ... relativ zum Boot | grund x z hoehe zx zz zhoehe fov ueber dem Boden] [wetter zeit wolke wind regen] [bilder n] [gas] [lenk] [taste CODE] -- name ...</summary>
    static int Bildmodus(string[] a0)
    {
        var teile = new List<string[]>(); { var l = new List<string>(); foreach (var s in a0) if (s == "--") { teile.Add(l.ToArray()); l = new(); } else l.Add(s); teile.Add(l.ToArray()); } var a = teile[0];
        double[] Z(string n, int k) { int i = Array.IndexOf(a, n); return i < 0 ? null : a.Skip(i + 1).Take(k).Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray(); } var g = Z("gr", 2) ?? [1920, 1080]; int w = (int)g[0], h = (int)g[1]; var ort = Z("ort", 3) ?? [double.NaN, double.NaN, double.NaN]; var ziel = a[1]; var alles = a;
        Bildner b = null; Gpu G = null; var bau = Task.Run(() => { G = new Gpu(alles.Contains("pruef")); b = new Bildner(G); var te = Z("teiler", 1) ?? [2]; if (Z("proben", 1) is { } pr) b.Proben = (int)pr[0]; b.Groesse(w, h, (float)te[0]); if (!alles.Contains("ohneland")) b.Land = new Land(G, b); }); var k = Laden(w, h, a.Contains("gta") ? 3 : 1, ort[0], ort[1], ort[2]); bau.Wait(); b.Kleid(k); Console.WriteLine($"{G.Name}, {b.B}x{b.H} -> {w}x{h}, Entrauscher {b.RR} {b.Meldung}"); double[] we = Z("wetter", 4);
        foreach (var teil in teile.Skip(1))
        {
            a = teil; b.Neustart(); if (Z("ort", 3) is { } o2) k.Test("ort", o2); we = Z("wetter", 4) ?? we; if (we != null) { k.Test("wetter", we); } for (int i = 0; i < a.Length; i++) if (a[i] == "taste") { k.Taste(a[i + 1], true); k.Takt(1 / 60.0); k.Taste(a[i + 1], false); }
            int n = (int)(Z("bilder", 1) ?? [48])[0], vor = (int)(Z("vor", 1) ?? [3])[0]; if (a.Contains("gas")) k.Taste("KeyW", true); if (a.Contains("lenk")) k.Taste("KeyD", true); if (Z("stelle", 4) is { } sl) k.Test("stelle", sl); for (int i = 0; i < vor; i++) { k.Takt(1 / 60.0); if (a.Contains("gang") && i % 20 == 0) Console.Write($" {k.Test("fx"):0.0}/{k.Test("fz"):0.0}:{k.Test("fy"):0.00}{(k.Test("modus") == 2 ? "s" : "")}"); } if (a.Contains("gang")) { Console.WriteLine($"  <- {teil[0]}"); k.Taste("KeyW", false); }
            for (int i = 0; i < n; i++) { var ka = Z("kam", 7); var bz = Z("blick", 7); if (bz != null) { double x = k.Test("x"), y = k.Test("y"), z = k.Test("z"), t = k.Test("th"), c = Math.Cos(t), s = Math.Sin(t); double[] P(int o) => [x + bz[o] * c + bz[o + 2] * s, y + bz[o + 1], z - bz[o] * s + bz[o + 2] * c]; var p = P(0); var q = P(3); ka = [p[0], p[1], p[2], q[0], q[1], q[2], bz[6]]; } if (Z("grund", 7) is { } gz && b.Land != null) ka = [gz[0], b.Land.H_((float)gz[0], (float)gz[1]) + gz[2], gz[1], gz[3], b.Land.H_((float)gz[3], (float)gz[4]) + gz[5], gz[4], gz[6]]; if (ka != null) k.Test("kam", ka); k.Takt(1 / 60.0); G.Beginne(); b.Rechne(k, 1 / 60f); G.Schicke(); }
            k.Taste("KeyW", false); k.Taste("KeyD", false); G.WarteAlle(); var dn = ziel + teil[0] + ".png"; b.Speichere(dn); for (int i = 0; i < a.Length; i++) if (a[i] == "zeige") b.Zeige(a[i + 1], dn.Replace(".png", "_" + a[i + 1] + ".png"), float.Parse(a[i + 2], System.Globalization.CultureInfo.InvariantCulture)); Console.WriteLine($"{teil[0]}: " + string.Join(", ", G.Zeiten.Select(x => $"{x.Key} {x.Value:0.00}")) + $" | Boot {k.Test("x"):0.0} {k.Test("z"):0.0} {k.Test("th"):0.00} {b.Meldung}");
        }
        return 0;
    }
    [STAThread]
    static int Main(string[] a)
    {
        Console.OutputEncoding = System.Text.Encoding.UTF8;
        try
        {
            if (a.Length > 0 && a[0] == "kern")
            {
                var u = Stopwatch.StartNew(); var k = Laden(1280, 720); Console.WriteLine($"bereit nach {u.Elapsed.TotalSeconds:0.0} s, Stoffe {k.Stoffnamen.Count}"); for (int i = 0; i < 60; i++) k.Takt(1 / 60.0); u.Restart(); for (int i = 0; i < 120; i++) k.Takt(1 / 60.0); Console.WriteLine($"Takt {u.Elapsed.TotalMilliseconds / 120:0.00} ms");
                foreach (var g in k.Zuege.GroupBy(z => (z.Art, z.Durch))) Console.WriteLine($"{g.Key}: {g.Count()} Zuege, {g.Sum(z => (long)z.N / 3 * z.Stueck)} Dreiecke, vao {string.Join(",", g.Select(z => z.Vao).Distinct().Take(20))}");
                Console.WriteLine("Szene C " + string.Join(" ", k.Szene.Skip(64).Take(40))); var t = MemoryMarshal.Cast<byte, float>(k.StoffTab); for (int i = 0; i < k.Stoffnamen.Count; i++) Console.WriteLine($"{i,3} {k.Stoffnamen[i],-26} " + string.Join(" ", t.Slice(i * 16, 16).ToArray().Select(x => x.ToString("0.###")))); return 0;
            }
            if (a.Length > 0 && a[0] == "shader") { using var g = new Gpu(); Parallel.ForEach(a.Skip(1), s => { var u = Stopwatch.StartNew(); var t = s.Split(":"); try { g.Rechner(t[0] + ".hlsl", t[1], t.Skip(2).ToArray()); Console.WriteLine($"{s} ok {u.Elapsed.TotalSeconds:0.0} s"); } catch (Exception e) { Console.WriteLine(e.Message); } }); return 0; }
            if (a.Length > 0 && a[0] == "baum") { var u = Stopwatch.StartNew(); var r = new string[48]; Parallel.For(0, 48, i => { var b = new Baum(i / 3, 0, i % 3); r[i] = $"{Baum.Arten[i / 3],-10} {i % 3}  Blätter {b.Laub.N / 4,8:n0}  Holz {b.Holz.I.Count / 3,8:n0}  Höhe {b.Hoehe:0.0}"; }); foreach (var s in r) Console.WriteLine(s); Console.WriteLine($"{u.Elapsed.TotalSeconds:0.0} s"); return 0; }
            if (a.Length > 1 && a[0] == "figur")
            { // Pose und Umgebung fuer werkzeug/kleid.py: Knochenmatrizen, Dreiecke des Boots in Weltachsen
                var k = Laden(1280, 720, 1, double.NaN, double.NaN, double.NaN); for (int i = 0; i < 90; i++) k.Takt(1 / 60.0); File.WriteAllBytes(a[1] + "/knochen.bin", k.Knochen); var l = new List<float>();
                foreach (var z in k.Zuege) { if (z.Art != Art.Boot || z.Durch != 0) continue; var v = k.Vao(z.Vao); var d = k.Puffer(v.A[0].B).D; var ix = MemoryMarshal.Cast<byte, uint>(k.Puffer(v.Index).D); int s = v.A[0].Schritt; float[] K = z.Knoten, B = z.Boot; for (int i = 0; i < z.N; i++) { var p = MemoryMarshal.Cast<byte, float>(d.AsSpan((int)ix[z.Ab + i] * s, 12)); var q = Mal(K, p[0], p[1], p[2]); q = Mal(B, q.X, q.Y, q.Z); l.Add(q.X); l.Add(q.Y); l.Add(q.Z); } }
                static System.Numerics.Vector3 Mal(float[] m, float x, float y, float z) => new(m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]);
                File.WriteAllBytes(a[1] + "/boot.bin", MemoryMarshal.AsBytes(CollectionsMarshal.AsSpan(l)).ToArray()); Console.WriteLine($"{l.Count / 9} Dreiecke, Boot {string.Join(" ", k.Zuege.First(z => z.Art == Art.Boot).Boot.Select(x => x.ToString("0.00")))}"); return 0;
            }
            if (a.Length > 0 && a[0] == "bild") return Bildmodus(a);
            Application.SetHighDpiMode(HighDpiMode.PerMonitorV2); Application.EnableVisualStyles(); Application.Run(new Fenster(a)); return 0;
        }
        catch (Exception e) { Console.Error.WriteLine(e); return 1; }
        return 0;
    }
}
