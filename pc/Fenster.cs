// Spielfenster: Bild (Direct3D 12) und durchsichtige Weboberflaeche liegen als zwei Ebenen uebereinander (DirectComposition).
// Der Spielkern und das Rechnen laufen in einem eigenen Faden, die Oberflaeche im Hauptfaden.
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using Microsoft.Web.WebView2.Core;
using Vortice.Direct3D12;
using Vortice.DirectComposition;
using Vortice.DXGI;
namespace AtterseeReal;

public sealed class Fenster : Form
{
    [DllImport("user32.dll")] static extern IntPtr SetCursor(IntPtr c); [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint f); [DllImport("gdi32.dll")] static extern int D3DKMTSetProcessSchedulingPriorityClass(IntPtr p, int k); [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int w, int n);
    readonly string[] arg; readonly BlockingCollection<int> _ = new(); readonly ConcurrentQueue<Action<Kern>> ein = new(); readonly ConcurrentQueue<string> aus = new(); Thread faden; volatile bool ende; volatile int fb, fh, ib = 1280, ih = 720; volatile bool klein;
    CoreWebView2CompositionController web; bool seiteDa; IDCompositionDevice dc; IDCompositionTarget ziel; IDCompositionVisual wurzel, vBild, vWeb; Action losgelassen; volatile string probe; int tasten;
    static readonly string Ablage = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AtterseeReal"); readonly Dictionary<string, string> merk = new();
    public Fenster(string[] a)
    {
        arg = a; Text = "Attersee Real"; BackColor = Color.FromArgb(4, 56, 74); SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.Opaque, true); StartPosition = FormStartPosition.CenterScreen; ClientSize = new Size(1600, 900); MinimumSize = new Size(960, 600); KeyPreview = true; AutoScaleMode = AutoScaleMode.None;
        try { var i = Path.Combine(Start.App(), "icon-192.png"); if (File.Exists(i)) { using var b = new Bitmap(i); Icon = Icon.FromHandle(b.GetHicon()); } } catch { } try { foreach (var (k, v) in JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(Path.Combine(Ablage, "stand.json")))) merk[k] = v; } catch { }
        if (Zahl("breite") is { } br && Zahl("hoehe") is { } ho) ClientSize = new Size((int)br, (int)ho); else if (!a.Contains("fenster")) WindowState = FormWindowState.Maximized;
    }
    double? Zahl(string n) { int i = Array.IndexOf(arg, n); return i >= 0 && i + 1 < arg.Length && double.TryParse(arg[i + 1], CultureInfo.InvariantCulture, out var x) ? x : null; }
    protected override CreateParams CreateParams { get { var c = base.CreateParams; c.ExStyle |= 0x00200000; return c; } } // WS_EX_NOREDIRECTIONBITMAP
    protected override void OnPaint(PaintEventArgs e) { } protected override void OnPaintBackground(PaintEventArgs e) { }
    protected override async void OnLoad(EventArgs e)
    {
        base.OnLoad(e); int d = 1; DwmSetWindowAttribute(Handle, 20, ref d, 4); Masse(); SetThreadExecutionState(0x80000003); losgelassen = () => ein.Enqueue(k => k.Ruf("e_los"));
        dc = DComp.DCompositionCreateDevice<IDCompositionDevice>(null); dc.CreateTargetForHwnd(Handle, true, out ziel).CheckError(); wurzel = dc.CreateVisual(); vBild = dc.CreateVisual(); vWeb = dc.CreateVisual(); wurzel.AddVisual(vBild, false, null); wurzel.AddVisual(vWeb, true, vBild); ziel.SetRoot(wurzel); dc.Commit();
        faden = new Thread(Lauf) { IsBackground = true, Name = "Spiel", Priority = ThreadPriority.AboveNormal }; faden.SetApartmentState(ApartmentState.MTA); faden.Start(); await Oberflaeche();
    }
    /// <summary>Bedienoberflaeche starten. Beendet sich der Browser darunter (etwa weil sich ein eben geschlossenes Spiel noch verabschiedet), wird er neu gestartet</summary>
    int webZahl; async Task Oberflaeche()
    {
        for (int versuch = 0; !ende && !IsDisposed; versuch++) try
        {
            var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Ablage, "oberflaeche"), new CoreWebView2EnvironmentOptions("--autoplay-policy=no-user-gesture-required --disable-features=msSmartScreenProtection")); web = await env.CreateCoreWebView2CompositionControllerAsync(Handle);
            web.DefaultBackgroundColor = Color.Transparent; var o = Marshal.GetObjectForIUnknown(vWeb.NativePointer); web.RootVisualTarget = o; web.Bounds = new Rectangle(Point.Empty, ClientSize); web.CursorChanged += (_, _) => { if (web.Cursor != IntPtr.Zero) Cursor = new Cursor(web.Cursor); }; dc.Commit();
            var w = web.CoreWebView2; w.Settings.AreDefaultContextMenusEnabled = false; w.Settings.IsStatusBarEnabled = false; w.Settings.IsZoomControlEnabled = false; w.Settings.AreBrowserAcceleratorKeysEnabled = false; w.Settings.IsPasswordAutosaveEnabled = false; w.Settings.IsGeneralAutofillEnabled = false;
            var app = Path.GetFullPath(Start.App()); w.AddWebResourceRequestedFilter("https://attersee.real/*", CoreWebView2WebResourceContext.All); // alle Dateien kommen aus dem Ordner app, nur wirt.js aus pc/ui
            w.WebResourceRequested += (_, r) =>
            {
                var n = Uri.UnescapeDataString(new Uri(r.Request.Uri).AbsolutePath).TrimStart('/'); var f = n == "wirt.js" ? Path.Combine(Land.Wo("ui"), "wirt.js") : Path.GetFullPath(Path.Combine(app, n)); if (n != "wirt.js" && !f.StartsWith(app + Path.DirectorySeparatorChar) || !File.Exists(f)) { r.Response = env.CreateWebResourceResponse(null, 404, "Not Found", ""); return; }
                string typ = Path.GetExtension(f) switch { ".html" => "text/html; charset=utf-8", ".js" => "text/javascript; charset=utf-8", ".css" => "text/css; charset=utf-8", ".wasm" => "application/wasm", ".jpg" => "image/jpeg", ".png" => "image/png", ".webmanifest" => "application/manifest+json", _ => "application/octet-stream" }; r.Response = env.CreateWebResourceResponse(new MemoryStream(File.ReadAllBytes(f)), 200, "OK", "Content-Type: " + typ + "\r\nCache-Control: no-store");
            };
            w.WebMessageReceived += (_, m) => { try { Nachricht(JsonDocument.Parse(m.WebMessageAsJson).RootElement); } catch (Exception x) { Console.Error.WriteLine("Oberfläche: " + x.Message); } }; w.NewWindowRequested += (_, n) => n.Handled = true; w.ProcessFailed += async (_, f) => { if (f.ProcessFailedKind != CoreWebView2ProcessFailedKind.BrowserProcessExited || ende) return; web = null; seiteDa = false; if (++webZahl > 5) return; await Task.Delay(700); await Oberflaeche(); }; w.Navigate("https://attersee.real/index.html"); return;
        }
        catch (Exception) when (versuch < 4) { web = null; seiteDa = false; await Task.Delay(700); }
        catch (Exception x) { MessageBox.Show(this, "Die Oberfläche braucht die Microsoft-Edge-WebView2-Laufzeit.\n\n" + x.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error); Close(); return; }
    }
    // ---------- Nachrichten der Oberflaeche
    void Nachricht(JsonElement m)
    {
        string t = m[0].GetString(); double Z(int i) => m[i].GetDouble(); string S(int i) => m[i].GetString();
        switch (t)
        {
            case "da": seiteDa = true; Weiter(); break;
            case "groesse": ib = Math.Max(1, (int)Z(1)); ih = Math.Max(1, (int)Z(2)); break;
            case "klick": { var (k, x, y) = (S(1), Z(2), Z(3)); ein.Enqueue(q => q.Klick(k, x, y)); break; }
            case "regler": { var (k, x) = (S(1), Z(2)); ein.Enqueue(q => q.MitText(k, (p, n) => q.Ruf("e_regler", p, n, x))); break; }
            case "taste": Taste(S(1), Z(2) > 0); break;
            case "schau": { var (x, y) = (Z(1), Z(2)); ein.Enqueue(q => q.Ruf("e_schau", x, y)); break; }
            case "rad": { var x = Z(1); ein.Enqueue(q => q.Ruf("e_rad", x)); break; }
            case "gehoert": Console.WriteLine($"Ton: {S(1)}, Zeit {Z(2):0.0} s, Pegel {Z(3):0.000}, Seite {ib}x{ih}, Fenster {fb}x{fh}"); break; case "ton": ein.Enqueue(q => q.Ruf("e_ton")); break; case "fokus": Focus(); break; case "ende": Close(); break;
            case "guete": wahl = (int)Z(1); neuW = true; lock (merk) merk["guete7"] = wahl.ToString(); Sichern(); break;
        }
    }
    void Weiter() { if (!seiteDa || web == null) return; try { while (aus.TryDequeue(out var s)) web.CoreWebView2.PostWebMessageAsJson(s); } catch (Exception x) when (x is InvalidOperationException or COMException) { } }
    void Sag(string s) { aus.Enqueue(s); if (IsHandleCreated && !ende) try { BeginInvoke(Weiter); } catch { } }
    static string J(params object[] a) => "[[" + string.Join(",", a.Select(x => JsonSerializer.Serialize(x))) + "]]";
    // ---------- Eingabe
    static readonly Dictionary<int, string> SC = Codes(); static Dictionary<int, string> Codes() { var d = new Dictionary<int, string> { [1] = "Escape", [12] = "Minus", [13] = "Equal", [14] = "Backspace", [15] = "Tab", [28] = "Enter", [29] = "ControlLeft", [42] = "ShiftLeft", [54] = "ShiftRight", [56] = "AltLeft", [57] = "Space", [51] = "Comma", [52] = "Period", [53] = "Slash", [0x148] = "ArrowUp", [0x150] = "ArrowDown", [0x14B] = "ArrowLeft", [0x14D] = "ArrowRight", [0x11C] = "NumpadEnter", [0x147] = "Home", [0x14F] = "End", [0x149] = "PageUp", [0x151] = "PageDown", [0x11D] = "ControlRight", [87] = "F11", [88] = "F12" }; string[] r = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]; int[] a = [16, 30, 44]; for (int i = 0; i < 3; i++) for (int k = 0; k < r[i].Length; k++) d[a[i] + k] = "Key" + r[i][k]; for (int i = 1; i <= 10; i++) d[1 + i] = "Digit" + i % 10; for (int i = 1; i <= 10; i++) d[58 + i] = "F" + i; return d; }
    void Taste(string c, bool an) { if (an && c == "F11") { Voll(); return; } if (an && c == "F3") { messen = !messen; if (!messen) Sag(J("mess", "")); return; } if (an) Interlocked.Increment(ref tasten); ein.Enqueue(q => q.Taste(c, an)); }
    protected override bool ProcessCmdKey(ref Message m, Keys k) { if ((k & Keys.Alt) != 0) { if ((k & Keys.KeyCode) == Keys.Return) { Voll(); return true; } return base.ProcessCmdKey(ref m, k); } if (m.Msg is 0x100 or 0x104) { long l = m.LParam.ToInt64(); if ((l & 1L << 30) == 0) { int s = (int)(l >> 16) & 0x1ff; if (SC.TryGetValue(s, out var c)) Taste(c, true); } return true; } return base.ProcessCmdKey(ref m, k); }
    protected override void OnDeactivate(EventArgs e) { base.OnDeactivate(e); losgelassen?.Invoke(); }
    protected override void WndProc(ref Message m)
    {
        const int WM_MOUSEFIRST = 0x200, WM_MOUSELAST = 0x20E; if (web != null && m.Msg >= WM_MOUSEFIRST && m.Msg <= WM_MOUSELAST)
        {
            int x = (short)(m.LParam.ToInt64() & 0xffff), y = (short)(m.LParam.ToInt64() >> 16 & 0xffff); uint daten = 0; if (m.Msg is 0x20A or 0x20E) { var p = PointToClient(new Point(x, y)); x = p.X; y = p.Y; daten = (uint)(short)(m.WParam.ToInt64() >> 16 & 0xffff); }
            try { web.SendMouseInput((CoreWebView2MouseEventKind)m.Msg, (CoreWebView2MouseEventVirtualKeys)(m.WParam.ToInt64() & 0xffff), daten, new Point(x, y)); } catch { } if (m.Msg is 0x201 or 0x204) Capture = true; else if (m.Msg is 0x202 or 0x205) Capture = false; if (m.Msg != 0x200) { m.Result = 0; return; }
        }
        else if (web != null && m.Msg == 0x2A3) try { web.SendMouseInput(CoreWebView2MouseEventKind.Leave, 0, 0, Point.Empty); } catch { }
        else if (m.Msg is 0x101 or 0x105) { int s = (int)(m.LParam.ToInt64() >> 16) & 0x1ff; if (SC.TryGetValue(s, out var c)) Taste(c, false); }
        base.WndProc(ref m);
    }
    FormBorderStyle rand; FormWindowState zust; Rectangle lage; bool voll;
    void Voll() { if (!voll) { rand = FormBorderStyle; zust = WindowState; WindowState = FormWindowState.Normal; lage = Bounds; FormBorderStyle = FormBorderStyle.None; Bounds = Screen.FromHandle(Handle).Bounds; voll = true; } else { FormBorderStyle = rand; Bounds = lage; WindowState = zust; voll = false; } Focus(); }
    void Masse() { klein = WindowState == FormWindowState.Minimized; if (klein) return; fb = Math.Max(64, ClientSize.Width); fh = Math.Max(64, ClientSize.Height); if (web != null) try { web.Bounds = new Rectangle(Point.Empty, ClientSize); } catch (Exception x) when (x is InvalidOperationException or COMException) { } }
    protected override void OnResize(EventArgs e) { base.OnResize(e); if (IsHandleCreated) Masse(); } protected override void OnMove(EventArgs e) { base.OnMove(e); try { web?.NotifyParentWindowPositionChanged(); } catch { } }
    protected override void OnFormClosing(FormClosingEventArgs e) { ende = true; faden?.Join(4000); try { web?.Close(); } catch { } base.OnFormClosing(e); }
    void Sichern() { try { Directory.CreateDirectory(Ablage); string s; lock (merk) s = JsonSerializer.Serialize(merk); File.WriteAllText(Path.Combine(Ablage, "stand.json"), s); } catch (Exception x) { Console.Error.WriteLine(x.Message); } }

    // ---------- Spielfaden
    static readonly (float teiler, int proben)[] STUFE = [(1, 3), (1, 2), (1, 1), (1.5f, 1), (1.7f, 1), (2, 1), (3, 1)]; int wahl = -1, stufe = 3; volatile bool neuW, messen; const Format BF = Format.R8G8B8A8_UNorm;
    void Lauf()
    {
        try { Spiel(); } catch (Exception x) { Console.Error.WriteLine(x); Sag(J("fehler", "Fehler: " + x.Message)); if (arg.Contains("probe")) Environment.Exit(1); }
    }
    void Spiel()
    {
        Kern k = null; var kf = Task.Run(() => new Kern(Start.App())); string Lade(string t, int p) => "[[\"t\",\"stand\"," + JsonSerializer.Serialize(t) + "],[\"s\",\"#balken i\",\"width\",\"" + p + "%\"]]"; Sag(Lade("Grafikkarte wird vorbereitet.", 6)); { int r = D3DKMTSetProcessSchedulingPriorityClass(Process.GetCurrentProcess().Handle, 4); if (r != 0) r = D3DKMTSetProcessSchedulingPriorityClass(Process.GetCurrentProcess().Handle, 3); if (arg.Contains("probe")) Console.WriteLine($"Vorrang {r:x}"); } using var G = new Gpu(); var b = new Bildner(G);
        var sd = new SwapChainDescription1((uint)fb, (uint)fh, BF, false, Usage.RenderTargetOutput, 3, Scaling.Stretch, SwapEffect.FlipDiscard, AlphaMode.Ignore, SwapChainFlags.FrameLatencyWaitableObject); using var s1 = G.F.CreateSwapChainForComposition(G.Q, sd, null); using var sc = s1.QueryInterface<IDXGISwapChain3>(); sc.MaximumFrameLatency = 1; var wart = new EventWaitHandle(false, EventResetMode.AutoReset) { SafeWaitHandle = new Microsoft.Win32.SafeHandles.SafeWaitHandle(sc.FrameLatencyWaitableObject, true) }; Invoke(() => { vBild.SetContent(sc); dc.Commit(); });
        int w = fb, h = fh; lock (merk) if (merk.TryGetValue("guete7", out var gw)) int.TryParse(gw, out wahl); else if (merk.TryGetValue("guete", out gw) && int.TryParse(gw, out wahl) && wahl > 3) wahl++; if (Zahl("stufe") is { } st0) wahl = (int)st0; if (wahl >= 0) stufe = Math.Min(wahl, STUFE.Length - 1); b.Proben = STUFE[stufe].proben; b.Groesse(w, h, STUFE[stufe].teiler);
        Sag(Lade("Berge, Wälder und Orte werden gebaut.", 24)); var fertig = false; var lauf = Task.Run(() => { for (int p = 24; p < 92 && !fertig; p++) { Sag("[[\"s\",\"#balken i\",\"width\",\"" + p + "%\"]]"); Thread.Sleep(90); } }); b.Land = new Land(G, b); fertig = true;
        Sag(Lade("Das Boot wird ins Wasser gelassen.", 95)); k = kf.Result; bool bereit = false; k.Tu += (t, x) => { switch (t) { case "bereit": bereit = true; break; case "vollbild": if (x == 0) BeginInvoke(Voll); break; case "unscharf": BeginInvoke(() => { Focus(); Weiter(); }); Sag(J("unscharf")); break; case "zittern": Pad.Ruettle(x); break; case "neuladen": BeginInvoke(() => { Process.Start(Environment.ProcessPath, x > 0 ? "gta" : ""); Close(); }); break; } }; k.Merke += (n, v) => { lock (merk) merk[n] = v; Sichern(); };
        string m0; int fl; lock (merk) { m0 = merk.GetValueOrDefault("attersee-cruiser", ""); fl = (arg.Contains("sofort") ? 1 : 0) | (arg.Contains("gta") ? 2 : 0) | (merk.ContainsKey("gta-hilfe") ? 4 : 0) | (merk.ContainsKey("gta-gekapert") ? 8 : 0); } k.Start(m0, w, h, fl, Zahl("x") ?? double.NaN, Zahl("z") ?? double.NaN, Zahl("th") ?? double.NaN); var u = Stopwatch.StartNew();
        while (!bereit && k.Absturz == null && u.Elapsed.TotalSeconds < 60) { k.Takt(1 / 60.0); if (k.Offen > 0) Thread.Sleep(1); } if (!bereit) throw new Exception(k.Absturz ?? "Spielkern nicht bereit"); k.Lade(); k.Namen(); b.Kleid(k); int iw = 0, ihh = 0; double alt = u.Elapsed.TotalSeconds, summe = 0, gpu = 0; int zahl = 0, bilder = 0; double ruhe = alt + 3, sperre = 0; var lang = new List<double>(); string probeD = null; { int i = Array.IndexOf(arg, "probe"); if (i >= 0) probeD = arg[i + 1]; } double t0 = alt; bool frei = arg.Contains("messlauf"); var messS = new Dictionary<string, double>(); int messZ = 0; int drehbuch = 0; double uiZ = 0, zw = 0, zp = 0, zk = 0, zb = 0; var pfad = new List<string>(); { int i = Array.IndexOf(arg, "folge"); if (i >= 0) pfad.AddRange(arg.Skip(i + 1)); } Sag(J("stufe", wahl));
        while (!ende)
        {
            if (klein) { Thread.Sleep(50); while (ein.TryDequeue(out var e0)) e0(k); alt = u.Elapsed.TotalSeconds; continue; } { var q0 = u.Elapsed.TotalMilliseconds; if (!frei) wart.WaitOne(200); zw += u.Elapsed.TotalMilliseconds - q0; }
            if (fb != w || fh != h || neuW) { if (neuW) { neuW = false; if (wahl >= 0) stufe = Math.Min(wahl, STUFE.Length - 1); } w = fb; h = fh; G.WarteAlle(); if (sc.Description1.Width != w || sc.Description1.Height != h) { sc.ResizeBuffers(3, (uint)w, (uint)h, BF, SwapChainFlags.FrameLatencyWaitableObject).CheckError(); } b.Proben = STUFE[stufe].proben; b.Groesse(w, h, STUFE[stufe].teiler); iw = 0; ruhe = u.Elapsed.TotalSeconds + 2; summe = 0; zahl = 0; }
            if (iw != ib || ihh != ih) { iw = ib; ihh = ih; k.Groesse(w, h, iw, ihh); }
            // Drehbuch fuer Pruefungen: folge 3 taste KeyW 1 4 klick los 9 bild name ...
            while (drehbuch < pfad.Count && double.TryParse(pfad[drehbuch], CultureInfo.InvariantCulture, out var wann) && u.Elapsed.TotalSeconds - t0 >= wann) { var was = pfad[drehbuch + 1]; if (was == "taste") { k.Taste(pfad[drehbuch + 2], pfad[drehbuch + 3] == "1"); drehbuch += 4; } else if (was == "klick") { k.Klick(pfad[drehbuch + 2]); drehbuch += 3; } else if (was == "test") { int n = pfad.Skip(drehbuch + 3).TakeWhile(x => x != ".").Count(); var erg = k.Test(pfad[drehbuch + 2], pfad.Skip(drehbuch + 3).Take(n).Select(x => double.Parse(x, CultureInfo.InvariantCulture)).ToArray()); if (n == 0) Console.WriteLine($"{pfad[drehbuch + 2]} = {erg}"); drehbuch += 4 + n; } else if (was == "bild") { b.Speichere(probeD + pfad[drehbuch + 2] + ".png"); drehbuch += 3; } else if (was == "voll") { BeginInvoke(Voll); drehbuch += 2; } else if (was == "gross") { int nb = int.Parse(pfad[drehbuch + 2]), nh = int.Parse(pfad[drehbuch + 3]); BeginInvoke(() => ClientSize = new Size(nb, nh)); drehbuch += 4; } else if (was == "stufe") { wahl = int.Parse(pfad[drehbuch + 2]); neuW = true; drehbuch += 3; } else if (was == "schalt") { b.Schalt = int.Parse(pfad[drehbuch + 2]); drehbuch += 3; } else if (was == "mess") { messS.Clear(); messZ = 0; drehbuch += 2; } else if (was == "zeit") { Console.WriteLine($"{pfad[drehbuch + 2],-8} Stufe {stufe} {b.B}x{b.H}: {messS.Values.Sum() / Math.Max(messZ, 1):0.0} ms = " + string.Join(", ", messS.Select(x => $"{x.Key} {x.Value / messZ:0.00}"))); drehbuch += 3; } else if (was == "hoer") { Sag(J("hoer")); drehbuch += 2; } else if (was == "ende") { Console.WriteLine($"Bilder {bilder}, Mittel {1000 * (u.Elapsed.TotalSeconds - t0) / bilder:0.0} ms, längste {string.Join(" ", lang.OrderDescending().Take(6).Select(x => (x * 1000).ToString("0")))} ms, Warten {zw / bilder:0.0}, Kern {zk / bilder:0.0}, Karte frei {zb / bilder:0.0}, Zeigen {zp / bilder:0.0}, Stufe {stufe}, {b.B}x{b.H} -> {w}x{h}, " + string.Join(", ", G.Zeiten.Select(x => $"{x.Key} {x.Value:0.0}"))); ende = true; BeginInvoke(Close); break; } else break; }
            var jetzt = u.Elapsed.TotalSeconds; var dt = Math.Clamp(jetzt - alt, .0005, .05); if (jetzt - t0 > 3) lang.Add(jetzt - alt); alt = jetzt; while (ein.TryDequeue(out var e1)) e1(k); Pad.Lies(k); k.Takt(dt); if (k.Absturz != null) throw new Exception(k.Absturz);
            { var q0 = u.Elapsed.TotalMilliseconds; zk += q0 - jetzt * 1000; G.Beginne(); zb += u.Elapsed.TotalMilliseconds - q0; } b.Rechne(k, (float)dt); var bb = sc.GetBuffer<ID3D12Resource>(sc.CurrentBackBufferIndex); G.Schranke(b.Ende, ResourceStates.CopySource); G.L.ResourceBarrierTransition(bb, ResourceStates.Present, ResourceStates.CopyDest); G.L.CopyResource(bb, b.Ende.R); G.L.ResourceBarrierTransition(bb, ResourceStates.CopyDest, ResourceStates.Present); { var q0 = u.Elapsed.TotalMilliseconds; G.Schicke(); if (!frei) sc.Present(1, PresentFlags.None); zp += u.Elapsed.TotalMilliseconds - q0; } bb.Dispose(); bilder++;
            if (jetzt - uiZ > .04 && k.HoleUi() is { } ui) { uiZ = jetzt; Sag(ui); }
            // Guete an die Rechenzeit anpassen
            if (frei) { foreach (var (n9, w9) in G.Zeiten) messS[n9] = messS.GetValueOrDefault(n9) + w9; messZ++; } gpu = G.Zeiten.Values.Sum(); summe += gpu; zahl++; if (jetzt > ruhe && zahl > 40) { double g = summe / zahl; summe = 0; zahl = 0; ruhe = jetzt + 1.5; if (wahl < 0) { if (g > 15.6 && stufe < STUFE.Length - 1) { stufe++; neuW = true; sperre = jetzt + 45; } else if (stufe > 1 && jetzt > sperre) { double Kost(int i) => STUFE[i].proben / (double)(STUFE[i].teiler * STUFE[i].teiler); double pf = G.Zeiten.GetValueOrDefault("Pfade"); if (g - pf + pf * Kost(stufe - 1) / Kost(stufe) < 13.2) { stufe--; neuW = true; sperre = jetzt + 6; } } } }
            if (messen && bilder % 20 == 0) Sag(J("mess", $"{1 / Math.Max(dt, 1e-4),5:0} Bilder/s   Grafik {gpu:0.0} ms\nStufe {stufe}: {b.B}x{b.H} -> {w}x{h}, {b.Proben} Strahl(en)\n" + string.Join("\n", G.Zeiten.Select(x => $"{x.Key,-14}{x.Value,6:0.00}")) + (b.Meldung != "" ? "\n" + b.Meldung : "")));
        }
        G.WarteAlle(); b.Dispose();
    }
}
/// <summary>Gamepad (XInput), Reihenfolge wie im Browser</summary>
static class Pad
{
    [StructLayout(LayoutKind.Sequential)] struct Zst { public uint nr; public ushort kn; public byte l, r; public short lx, ly, rx, ry; } [DllImport("xinput1_4.dll")] static extern int XInputGetState(int i, out Zst z); [StructLayout(LayoutKind.Sequential)] struct Vib { public ushort l, r; } [DllImport("xinput1_4.dll")] static extern int XInputSetState(int i, ref Vib v);
    static int nr = -1, pause; static bool war; static long bis; static readonly float[] p = new float[24]; static readonly int[] BIT = [0x1000, 0x2000, 0x4000, 0x8000, 0x100, 0x200, 0, 0, 0x20, 0x10, 0x40, 0x80, 1, 2, 4, 8, 0x400];
    public static void Lies(Kern k)
    {
        try
        {
            if (nr < 0) { if (pause-- > 0) return; pause = 120; for (int i = 0; i < 4; i++) if (XInputGetState(i, out _) == 0) { nr = i; break; } if (nr < 0) return; } if (XInputGetState(nr, out var z) != 0) { nr = -1; if (war) { war = false; Array.Clear(p); Sende(k); } return; } if (bis != 0 && Environment.TickCount64 > bis) { bis = 0; var v = new Vib(); XInputSetState(nr, ref v); }
            static float A(short s) => Math.Clamp(s / 32767f, -1, 1); p[0] = 1; p[1] = A(z.lx); p[2] = -A(z.ly); p[3] = A(z.rx); p[4] = -A(z.ry); for (int i = 0; i < 17; i++) p[5 + i] = i == 6 ? z.l / 255f : i == 7 ? z.r / 255f : (z.kn & BIT[i]) != 0 ? 1 : 0; war = true; Sende(k);
        }
        catch (DllNotFoundException) { pause = int.MaxValue; }
    }
    static void Sende(Kern k) => k.Mit(MemoryMarshal.AsBytes(p.AsSpan()), (q, _) => k.Ruf("e_pad", q, 24));
    public static void Ruettle(double ms) { if (nr < 0) return; var v = new Vib { l = 26000, r = 18000 }; XInputSetState(nr, ref v); bis = Environment.TickCount64 + (long)ms * 2; }
}
