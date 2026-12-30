// Wirt fuer den Spielkern (cruiser.wasm): stellt dieselben Dienste bereit wie app/wirt.js im Browser.
// Statt zu zeichnen wird mitgeschrieben, WAS gezeichnet werden soll; daraus baut der Path-Tracer sein Bild.
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using SkiaSharp;
using Wasmtime;
namespace AtterseeReal;

public enum Art { Nichts, Boot, Figur, Teil, Flotte, Teilchen, Gischt, Saeule, Spur }
public sealed class Speicher { public byte[] D = []; public int Fassung; }
public struct Attr { public int B, N, Typ, Schritt, Ab, Teiler; public bool Norm, Ganz; }
public sealed class Feld { public Attr[] A = new Attr[8]; public int Index; public uint An; }
public sealed class Prog { public Art Art; public bool Tiefe; public Dictionary<string, float[]> U = new(); }
public sealed class TexD { public int B, H; public byte[] D; public float[] F; public int Fassung; }
/// <summary>Bugwelle: Eingaben der Wellenrechnung</summary>
public sealed class Bugw { public bool Da; public float L = 150, dt, mu, prop, gischt, tempo; public float[] dO = new float[2], q = new float[28], bug = new float[2], heck = new float[2], vor = new float[2]; }
public sealed class BildD { public int B, H; public byte[] D; }
/// <summary>Ein mitgeschriebener Zeichenbefehl</summary>
public sealed class Zug { public Art Art; public int Vao, Ab, N, Stueck, Inst, T8, T9; public float[] Knoten, Boot, D, Dr; public int Anz; public float Russ, Pegel, Tracht, Nass, Durch; }

public unsafe sealed class Kern : IDisposable
{
    delegate void Dienst(ReadOnlySpan<ValueBox> a, Span<ValueBox> r);
    readonly Engine eng; readonly Store st; readonly Module mod; readonly Instance ins; readonly Memory mem; public readonly string App; long H; public string Absturz;
    readonly Dictionary<string, Dienst> D = new(); readonly Dictionary<string, Function> fn = new();
    // Lager: Nummern wie im Browser
    sealed class Lager<T> where T : class { public readonly List<T> A = [null]; readonly Stack<int> frei = new(); public int Neu(T x) { if (frei.Count > 0) { var i = frei.Pop(); A[i] = x; return i; } A.Add(x); return A.Count - 1; } public T Weg(int i) { if (i <= 0 || A[i] == null) return null; var x = A[i]; A[i] = null; frei.Push(i); return x; } public T this[int i] => A[i]; }
    readonly Lager<Prog> Pr = new(); readonly Lager<Speicher> Pu = new(); readonly Lager<Feld> Va = new(); readonly Lager<TexD> Te = new(); readonly Lager<BildD> Bi = new(); readonly Lager<object> Sonst = new(); readonly List<(Prog p, string n)> Or = [(null, null)];
    int prog, vao; readonly int[] einheit = new int[16]; readonly int[] ubo = new int[8]; int szene0; bool misch;
    // Mitschrift des laufenden Bilds
    public readonly List<Zug> Zuege = new(); public readonly float[] Szene = new float[104]; public readonly float[] Wellen = new float[100]; public byte[] Knochen => Pu[ubo[2]]?.D; public byte[] StoffTab => ubo[1] > 0 ? Pu[ubo[1]].D : null; public int StoffFassung => ubo[1] > 0 ? Pu[ubo[1]].Fassung : 0;
    public readonly List<string> Stoffnamen = new(); bool sammle; public float[] Boot_i = new float[16];
    // Oberflaeche und Ton: Auftraege fuer die Weboberflaeche
    public readonly StringBuilder Ui = new(); readonly Dictionary<string, string> zuletzt = new(); public Action<string, double> Tu; public Action<string, string> Merke; public readonly Stopwatch Uhr = Stopwatch.StartNew(); readonly Random rnd = new(4); public string Stand = ""; public readonly Bugw Bug = new(); Prog pSchritt, pSchaum, pEnde; public float Regen;
    readonly ConcurrentQueue<Action> fertig = new(); int offen; public int Offen => offen + fertig.Count;

    public Speicher Puffer(int i) => Pu[i]; public Feld Vao(int i) => Va[i]; public TexD Tex(int i) => Te[i];
    ValueKind[] K; // Arten der Werte des laufenden Aufrufs
    static float F(ValueBox v) => (float)v.AsDouble();
    Span<byte> S(int p, int n) => new((byte*)mem.GetPointer() + (uint)p, n);
    string Str(int p, int n) => Encoding.UTF8.GetString(S(p, n));
    static string J(string s) => JsonSerializer.Serialize(s);
    void O(params object[] a) { if (Ui.Length > 0) Ui.Append(','); Ui.Append('['); for (int i = 0; i < a.Length; i++) { if (i > 0) Ui.Append(','); Ui.Append(a[i] switch { string s => J(s), double d => d.ToString("R", System.Globalization.CultureInfo.InvariantCulture), float d => d.ToString("R", System.Globalization.CultureInfo.InvariantCulture), _ => a[i].ToString() }); } Ui.Append(']'); }
    void Neu(string k, string w, params object[] a) { if (zuletzt.TryGetValue(k, out var x) && x == w) return; zuletzt[k] = w; O(a); }

    public Kern(string app, bool gta = false)
    {
        App = app; eng = new Engine(new Config().WithSIMD(true).WithBulkMemory(true).WithOptimizationLevel(OptimizationLevel.Speed).WithCompilerStrategy(CompilerStrategy.Cranelift)); st = new Store(eng);
        var wasm = Path.Combine(app, "cruiser.wasm"); mod = Module.FromFile(eng, wasm); Dienste(); var im = new List<object>();
        foreach (var i in mod.Imports) { var f = (FunctionImport)i; if (!D.TryGetValue(f.Name, out var d)) d = (_, r) => { if (r.Length > 0) r[0] = 0; }; var k = f.Parameters.ToArray(); im.Add(Function.FromCallback(st, (c, a, r) => { K = k; d(a, r); }, f.Parameters, f.Results)); }
        ins = new Instance(st, mod, im.ToArray()); mem = ins.GetMemory("memory"); foreach (var (n, f) in ins.GetFunctions()) fn[n] = f; if (fn.TryGetValue("__wasm_call_ctors", out var c0)) c0.Invoke();
    }
    int Alloc(int n) => Convert.ToInt32(fn["blood_alloc"].Invoke(Args("blood_alloc", n, 16))); void Frei(int p, int n) => fn["blood_free"].Invoke(Args("blood_free", p, n));
    readonly Dictionary<string, ValueKind[]> arten = new();
    ReadOnlySpan<ValueBox> Args(string n, params object[] a) { if (!arten.TryGetValue(n, out var k)) arten[n] = k = fn[n].Parameters.ToArray(); var v = new ValueBox[a.Length]; for (int i = 0; i < a.Length; i++) v[i] = k[i] switch { ValueKind.Int32 => (ValueBox)(a[i] is uint u ? (int)u : Convert.ToInt32(a[i])), ValueKind.Int64 => (ValueBox)Convert.ToInt64(a[i]), ValueKind.Float32 => (ValueBox)Convert.ToSingle(a[i]), _ => (ValueBox)Convert.ToDouble(a[i]) }; return v; }
    public object Ruf(string n, params object[] a)
    {
        if (Absturz != null) return null; try { var b = new object[a.Length + 1]; b[0] = H; a.CopyTo(b, 1); return fn[n].Invoke(Args(n, b)); }
        catch (Exception e) { var t = e.Message; try { var p = Convert.ToInt32(fn["__blood_last_trap_ptr"].Invoke()); if (p != 0) { var s = S(p, 400); var l = s.IndexOf((byte)0); t += " | " + Encoding.UTF8.GetString(s[..(l < 0 ? 400 : l)]); } } catch { } Absturz = n + ": " + t; Console.Error.WriteLine("Spiel angehalten: " + Absturz); return null; }
    }
    public object Mit(ReadOnlySpan<byte> d, Func<int, int, object> f) { int n = d.Length, g = Math.Max(16, n), p = Alloc(g); d.CopyTo(S(p, n)); var r = f(p, n); if (Absturz == null) Frei(p, g); return r; }
    public object MitText(string t, Func<int, int, object> f) => Mit(Encoding.UTF8.GetBytes(t), f);
    public double Test(string was, params double[] a) { var q = new double[7]; a.CopyTo(q, 0); return Convert.ToDouble(MitText(was, (p, n) => Ruf("e_test", p, n, q[0], q[1], q[2], q[3], q[4], q[5], q[6])) ?? 0); }
    public void Klick(string id, double x = 0, double y = 0) => MitText(id, (p, n) => Ruf("e_klick", p, n, x, y));
    public bool Taste(string c, bool an) => Convert.ToInt32(MitText(c, (p, n) => Ruf("e_taste", p, n, an ? 1 : 0)) ?? 0) != 0;
    public void Start(string gemerkt, int w, int h, int flags, double x = double.NaN, double z = double.NaN, double th = double.NaN) { var r = Mit(Encoding.UTF8.GetBytes(gemerkt), (p, n) => fn["e_start"].Invoke(Args("e_start", p, n, 0, w, h, flags, x, z, th))); H = Convert.ToInt64(r); if (H == 0) throw new Exception("Spielkern startet nicht"); Groesse(w, h, w, h); }
    public void Groesse(int w, int h, int iw, int ih) => Ruf("e_groesse", w, h, iw, ih);
    public void Lade() { while (fertig.TryDequeue(out var a)) a(); }
    public void Takt(double dt) { Lade(); Zuege.Clear(); Ruf("e_takt", dt); Welle(); }
    void Welle() { if (pEnde != null && pEnde.U.TryGetValue("regen", out var rg)) Regen = rg[0]; if (pSchritt == null || !pSchritt.U.ContainsKey("L") || !pSchaum.U.ContainsKey("vor")) return; var u = pSchritt.U; var s = pSchaum.U; Bug.Da = true; Bug.L = u["L"][0]; Bug.dt = u["dt"][0]; Bug.mu = u["mu"][0]; Bug.dO = u["dO"]; Bug.q = u["q"]; Bug.prop = s["prop"][0]; Bug.gischt = s["gischt"][0]; Bug.tempo = s["tempo"][0]; Bug.bug = s["bug"]; Bug.heck = s["heck"]; Bug.vor = s["vor"]; }
    public void Zeichne(double dt) { Lade(); Zuege.Clear(); Ruf("e_zeichne", dt); Welle(); }
    public void Namen() { sammle = true; Stoffnamen.Clear(); Test("stoffe"); sammle = false; }

    void Holen(string u, Action<byte[]> f, uint nr) { Interlocked.Increment(ref offen); Task.Run(() => { byte[] d = null; try { d = File.ReadAllBytes(Path.Combine(App, u.Split('?')[0])); } catch (Exception e) { Console.Error.WriteLine(e.Message); } fertig.Enqueue(() => { if (d == null) Ruf("e_fehlt", nr); else f(d); }); Interlocked.Decrement(ref offen); }); }
    static BildD Entpacke(byte[] d, bool kippen, int kante)
    {
        using var c = SKCodec.Create(new SKMemoryStream(d)) ?? throw new Exception("Bildformat"); var inf = new SKImageInfo(c.Info.Width, c.Info.Height, SKColorType.Rgba8888, SKAlphaType.Unpremul, null); var bm = new SKBitmap(inf); var r = c.GetPixels(inf, bm.GetPixels()); if (r != SKCodecResult.Success && r != SKCodecResult.IncompleteInput) throw new Exception("Bild: " + r);
        if (kante > 0 && kante != bm.Width) { var k = bm.Resize(new SKImageInfo(kante, kante, SKColorType.Rgba8888, SKAlphaType.Unpremul), new SKSamplingOptions(SKFilterMode.Linear, SKMipmapMode.Linear)); bm.Dispose(); bm = k; }
        var b = new BildD { B = bm.Width, H = bm.Height, D = bm.GetPixelSpan().ToArray() }; bm.Dispose(); if (kippen) { int z = b.B * 4; var t = new byte[z]; for (int y = 0; y < b.H / 2; y++) { var o = b.D.AsSpan(y * z, z); var u = b.D.AsSpan((b.H - 1 - y) * z, z); o.CopyTo(t); u.CopyTo(o); t.CopyTo(u); } } return b;
    }
    void HoleBild(Func<byte[]> q, uint nr, bool kippen, int kante) { Interlocked.Increment(ref offen); Task.Run(() => { BildD b = null; try { b = Entpacke(q(), kippen, kante); } catch (Exception e) { Console.Error.WriteLine("Bild " + nr + ": " + e.Message); } fertig.Enqueue(() => { if (b == null) Ruf("e_fehlt", nr); else Ruf("e_bild", nr, Bi.Neu(b), b.B, b.H); }); Interlocked.Decrement(ref offen); }); }

    void Zeichne_(int n, int ab, int stueck)
    {
        var p = Pr[prog]; if (p == null || p.Art == Art.Nichts || p.Tiefe || ubo[0] != szene0) return; var U = p.U; float[] g(string k) => U.TryGetValue(k, out var x) ? x : null; float f(string k) => g(k)?[0] ?? 0;
        var z = new Zug { Art = p.Art, Vao = vao, Ab = ab, N = n, Stueck = stueck, Durch = misch ? 1 : 0, T8 = einheit[8], T9 = einheit[9] };
        if (p.Art == Art.Boot) { z.Knoten = g("uKnoten"); z.Boot = g("uBoot"); z.Anz = (int)f("uAnz"); if (z.Anz > 0) { z.D = (float[])g("uD").Clone(); z.Dr = (float[])g("uDr").Clone(); } z.Russ = f("uRuss"); }
        else if (p.Art == Art.Teil) { z.Boot = g("uBoot"); z.Pegel = f("uPegel"); } else if (p.Art == Art.Flotte) z.Inst = (int)f("uAb"); else if (p.Art == Art.Figur) { z.Tracht = f("uTracht"); z.Nass = f("uNass"); } else if (p.Art == Art.Saeule) { z.D = (float[])g("uO")?.Clone(); }
        Zuege.Add(z);
    }
    void Teil(int b, int ab, ReadOnlySpan<byte> d) { var x = Pu[b]; if (x == null) return; if (x.D.Length < ab + d.Length) Array.Resize(ref x.D, ab + d.Length); d.CopyTo(x.D.AsSpan(ab)); x.Fassung++; }
    void Uni(int l, float[] w) { if (l <= 0) return; var (p, n) = Or[l]; p.U[n] = w; }
    int PufNeu(ReadOnlySpan<byte> d) => Pu.Neu(new Speicher { D = d.ToArray() });

    void Dienste()
    {
        D["js_prog"] = (a, r) => { string v = Str(a[0].AsInt32(), a[1].AsInt32()), f = Str(a[2].AsInt32(), a[3].AsInt32()); var p = new Prog { Tiefe = f.Contains("void main(){}") }; p.Art = v.Contains("#define BOOT\n") ? Art.Boot : v.Contains("#define HAUT\n") ? Art.Figur : v.Contains("#define FLOTTE\n") ? Art.Flotte : v.Contains("#define TEIL\n") ? Art.Teil : v.Contains("out float vS, vC, vN") ? Art.Teilchen : v.Contains("in vec3 iv; out vec2 q; out float a") ? Art.Gischt : v.Contains("SAEULE") || f.Contains("SAEULE") || v.Contains("vY = o*60.") ? Art.Saeule : f.Contains("uGischtT") && f.Contains("rand*.85") ? Art.Spur : Art.Nichts; if (f.Contains("uniform float dt, mu")) pSchritt = p; else if (f.Contains("gischt, N, tempo")) pSchaum = p; else if (f.Contains("uniform float bel, regen")) pEnde = p; r[0] = Pr.Neu(p); };
        D["js_ort"] = (a, r) => { Or.Add((Pr[a[0].AsInt32()], Str(a[1].AsInt32(), a[2].AsInt32()))); r[0] = Or.Count - 1; };
        D["js_nutze"] = (a, _) => prog = a[0].AsInt32(); D["js_i1"] = D["js_f1"] = (a, _) => Uni(a[0].AsInt32(), [K[1] == ValueKind.Int32 ? a[1].AsInt32() : F(a[1])]);
        D["js_f2"] = D["js_f3"] = D["js_f4"] = (a, _) => { var w = new float[a.Length - 1]; for (int i = 1; i < a.Length; i++) w[i - 1] = F(a[i]); Uni(a[0].AsInt32(), w); };
        D["js_fv"] = (a, _) => Uni(a[0].AsInt32(), MemoryMarshal.Cast<byte, float>(S(a[2].AsInt32(), a[3].AsInt32() * 4)).ToArray()); D["js_m4"] = (a, _) => Uni(a[0].AsInt32(), MemoryMarshal.Cast<byte, float>(S(a[1].AsInt32(), a[2].AsInt32() * 4)).ToArray());
        D["js_puffer"] = (a, r) => r[0] = PufNeu(S(a[1].AsInt32(), a[2].AsInt32())); D["js_puffer_f"] = D["js_puffer_u"] = (a, r) => r[0] = PufNeu(S(a[1].AsInt32(), a[2].AsInt32() * 4)); D["js_puffer_leer"] = (a, r) => { r[0] = Pu.Neu(new Speicher { D = new byte[a[1].AsInt32()] }); if (szene0 == 0 && a[0].AsInt32() == 0x8A11 && a[1].AsInt32() == 416) szene0 = r[0].AsInt32(); };
        D["js_puffer_teil"] = (a, _) => Teil(a[1].AsInt32(), a[2].AsInt32(), S(a[3].AsInt32(), a[4].AsInt32())); D["js_puffer_teil_f"] = D["js_puffer_teil_u"] = (a, _) => { var b = a[1].AsInt32(); var d = S(a[3].AsInt32(), a[4].AsInt32() * 4); Teil(b, a[2].AsInt32(), d); if (b == szene0) d.CopyTo(MemoryMarshal.AsBytes(Szene.AsSpan())); else if (b == ubo[3]) d[..Math.Min(d.Length, 400)].CopyTo(MemoryMarshal.AsBytes(Wellen.AsSpan())); }; D["js_puffer_weg"] = (a, _) => Pu.Weg(a[0].AsInt32());
        D["js_ubo"] = (a, _) => ubo[a[0].AsInt32()] = a[1].AsInt32(); D["js_vao"] = (_, r) => r[0] = vao = Va.Neu(new Feld()); D["js_vao_an"] = (a, _) => vao = a[0].AsInt32(); D["js_vao_weg"] = (a, _) => Va.Weg(a[0].AsInt32());
        D["js_attr"] = (a, _) => { int i = a[0].AsInt32(); if (Va[vao] is { } v && i < 8) { v.A[i] = new Attr { B = a[1].AsInt32(), N = a[2].AsInt32(), Typ = a[3].AsInt32(), Norm = a[4].AsInt32() != 0, Ganz = a[5].AsInt32() != 0, Schritt = a[6].AsInt32(), Ab = a[7].AsInt32(), Teiler = a[8].AsInt32() }; v.An |= 1u << i; } }; D["js_index"] = (a, _) => { if (Va[vao] is { } v) v.Index = a[0].AsInt32(); };
        D["js_tex"] = (_, r) => r[0] = Te.Neu(new TexD()); D["js_tex_an"] = (a, _) => einheit[a[0].AsInt32() & 15] = a[2].AsInt32(); D["js_tex_weg"] = (a, _) => Te.Weg(a[0].AsInt32());
        D["js_tex_bild"] = (a, _) => { var t = Te[a[1].AsInt32()]; var b = Bi[a[2].AsInt32()]; if (t == null || b == null) return; t.B = b.B; t.H = b.H; if (b.B <= 4096 && b.H <= 4096) t.D = b.D; t.Fassung++; };
        D["js_tex_speicher"] = (a, _) => { if (a[3].AsInt32() == 0x8814 && Te[a[1].AsInt32()] is { } t) { t.B = a[4].AsInt32(); t.H = a[5].AsInt32(); t.F = new float[t.B * t.H * 4]; } };
        D["js_tex_teil_f"] = (a, _) => { if (Te[a[1].AsInt32()] is { F: not null } t && a[2].AsInt32() == 0 && a[4].AsInt32() == t.B) { MemoryMarshal.Cast<byte, float>(S(a[7].AsInt32(), a[8].AsInt32() * 4)).CopyTo(t.F.AsSpan(a[3].AsInt32() * t.B * 4)); t.Fassung++; } };
        D["js_rb"] = D["js_fbo"] = (_, r) => r[0] = Sonst.Neu(this); D["js_rb_weg"] = D["js_fbo_weg"] = (a, _) => Sonst.Weg(a[0].AsInt32()); D["js_fbo_ok"] = (_, r) => r[0] = 1; D["js_an"] = (a, _) => { if (a[0].AsInt32() == 0x0BE2) misch = true; }; D["js_aus"] = (a, _) => { if (a[0].AsInt32() == 0x0BE2) misch = false; };
        D["js_elemente"] = (a, _) => Zeichne_(a[1].AsInt32(), a[3].AsInt32() / 4, 1); D["js_elemente_n"] = (a, _) => Zeichne_(a[1].AsInt32(), a[3].AsInt32() / 4, a[4].AsInt32()); D["js_felder"] = (a, _) => Zeichne_(a[2].AsInt32(), a[1].AsInt32(), 1); D["js_felder_n"] = (a, _) => Zeichne_(a[1].AsInt32(), 0, a[2].AsInt32());
        D["js_wert"] = (a, r) => r[0] = a[0].AsInt32() switch { 0x0D33 => 16384, 0x8D57 => 4, 0x88FF => 2048, _ => 16 }; D["js_zusatz"] = (_, r) => r[0] = 1;
        D["js_sag"] = (a, _) => { var t = Str(a[0].AsInt32(), a[1].AsInt32()); if (sammle) Stoffnamen.Add(t); else Console.WriteLine("Spiel: " + t); }; D["js_zeit"] = (_, r) => r[0] = Uhr.Elapsed.TotalSeconds; D["js_zufall"] = (_, r) => r[0] = rnd.NextDouble();
        D["js_lade"] = (a, _) => { var nr = (uint)a[2].AsInt32(); Holen(Str(a[0].AsInt32(), a[1].AsInt32()), d => Mit(d, (p, n) => Ruf("e_daten", nr, p, n)), nr); }; D["js_lade_bild"] = (a, _) => { var u = Str(a[0].AsInt32(), a[1].AsInt32()); HoleBild(() => File.ReadAllBytes(Path.Combine(App, u.Split('?')[0])), (uint)a[2].AsInt32(), a[3].AsInt32() != 0, a[4].AsInt32()); }; D["js_bild_aus"] = (a, _) => { var d = S(a[0].AsInt32(), a[1].AsInt32()).ToArray(); HoleBild(() => d, (uint)a[2].AsInt32(), false, 0); };
        D["js_pixel"] = (a, _) => { var b = Bi.Weg(a[0].AsInt32()); var nr = (uint)a[1].AsInt32(); if (b != null) fertig.Enqueue(() => Mit(b.D, (p, n) => Ruf("e_daten", nr, p, n))); }; D["js_bild_weg"] = (a, _) => Bi.Weg(a[0].AsInt32());
        D["js_text"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()), t = Str(a[2].AsInt32(), a[3].AsInt32()); if (i == "stand") Stand = t; Neu("t" + i, t, "t", i, t); }; D["js_html"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()); zuletzt.Remove("t" + i); O("h", i, Str(a[2].AsInt32(), a[3].AsInt32())); };
        D["js_klasse"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()), k = Str(a[2].AsInt32(), a[3].AsInt32()); var an = a[4].AsInt32() != 0 ? 1 : 0; Neu("k" + i + "|" + k, an.ToString(), "k", i, k, an); }; D["js_stil"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()), k = Str(a[2].AsInt32(), a[3].AsInt32()), w = Str(a[4].AsInt32(), a[5].AsInt32()); Neu("s" + i + "|" + k, w, "s", i, k, w); };
        D["js_dattr"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()), k = Str(a[2].AsInt32(), a[3].AsInt32()), w = Str(a[4].AsInt32(), a[5].AsInt32()); Neu("a" + i + "|" + k, w, "a", i, k, w); }; D["js_versteckt"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()); var v = a[2].AsInt32() != 0 ? 1 : 0; Neu("v" + i, v.ToString(), "v", i, v); }; D["js_dwert"] = (a, _) => { string i = Str(a[0].AsInt32(), a[1].AsInt32()); double w = a[2].AsDouble(); Neu("w" + i, w.ToString("R"), "w", i, w); };
        D["js_merke"] = (a, _) => Merke?.Invoke(Str(a[0].AsInt32(), a[1].AsInt32()), Str(a[2].AsInt32(), a[3].AsInt32())); D["js_tu"] = (a, _) => Tu?.Invoke(Str(a[0].AsInt32(), a[1].AsInt32()), a[2].AsDouble());
        D["js_z_flaeche"] = (a, r) => { int i = Sonst.Neu(this); O("zf", i, Str(a[0].AsInt32(), a[1].AsInt32()), a[2].AsInt32(), a[3].AsInt32()); r[0] = i; };
        foreach (var n in new[] { "leer", "neu", "ende", "zu", "nach", "ring", "male", "eck", "lage", "bild" }) D["js_z_" + n] = (a, _) => { var o = new object[a.Length + 1]; o[0] = "z" + n; for (int i = 0; i < a.Length; i++) o[i + 1] = K[i] == ValueKind.Int32 ? a[i].AsInt32() : (object)a[i].AsDouble(); O(o); };
        D["js_z_fuell"] = (a, _) => O("zfuell", a[0].AsInt32(), Str(a[1].AsInt32(), a[2].AsInt32())); D["js_z_strich"] = (a, _) => O("zstrich", a[0].AsInt32(), Str(a[1].AsInt32(), a[2].AsInt32()), a[3].AsDouble()); D["js_z_schrift"] = (a, _) => O("zschrift", a[0].AsInt32(), Str(a[1].AsInt32(), a[2].AsInt32()), a[3].AsInt32()); D["js_z_text"] = (a, _) => O("ztext", a[0].AsInt32(), Str(a[1].AsInt32(), a[2].AsInt32()), a[3].AsDouble(), a[4].AsDouble());
        D["js_ton_start"] = (_, _) => O("T"); D["js_ton_wach"] = (a, _) => O("Tw", a[0].AsInt32()); D["js_ton_spiele"] = (a, _) => O("Ts", a[0].AsInt32(), a[1].AsDouble(), a[2].AsDouble()); D["js_ton_radio"] = (a, _) => O("Tr", a[0].AsInt32()); D["js_ton_werte"] = (a, _) => { var w = MemoryMarshal.Cast<byte, float>(S(a[0].AsInt32(), a[1].AsInt32() * 4)); var s = "[" + string.Join(",", w.ToArray().Select(x => float.IsFinite(x) ? x.ToString("R", System.Globalization.CultureInfo.InvariantCulture) : "0")) + "]"; if (Ui.Length > 0) Ui.Append(','); Ui.Append("[\"Tp\",").Append(s).Append(']'); };
    }
    public string HoleUi() { if (Ui.Length == 0) return null; var s = "[" + Ui + "]"; Ui.Clear(); return s; }
    public void Dispose() { st.Dispose(); eng.Dispose(); }
}
