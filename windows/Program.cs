using System.Diagnostics;
using System.Runtime.InteropServices;

namespace SnowGlobe;

public static class App
{
    public static IntPtr Instance;
    public static World World = new();
    public static Settings Cfg;
    public static List<Overlay> Overlays = new();
    public static volatile bool Running = true, DisplaysChanged;
    public static IntPtr MsgWnd;
    public static string[] Args;
    public static double Fps, FrameMs;
    public static bool JustInTime = true;
    static readonly WndProc overlayProc = OverlayProc, msgProc = MsgProc;
    static readonly List<Action> queue = new();
    public const uint WM_TRAY = N.WM_APP + 1, WM_RUN = N.WM_APP + 2;

    public static bool Flag(string name) => Array.IndexOf(Args, name) >= 0;
    public static string Opt(string name) { int i = Array.IndexOf(Args, name); return i >= 0 && i + 1 < Args.Length ? Args[i + 1] : null; }

    /// <summary>Runs something on the main (window) thread.</summary>
    public static void OnMain(Action a) { lock (queue) queue.Add(a); N.PostMessageW(MsgWnd, WM_RUN, IntPtr.Zero, IntPtr.Zero); }

    [STAThread]
    static void Main(string[] args)
    {
        Args = args;
        Cfg = Settings.Load();
        IntPtr mutex = N.CreateMutexW(IntPtr.Zero, true, "SnowGlobe.SingleInstance");
        if (N.GetLastError() == 183 && !Flag("--second")) return;
        try { Run(); }
        catch (Exception e) { Log.Write("fatal: " + e); }
        GC.KeepAlive(mutex);
    }

    static void Register(string name, WndProc proc, bool dblClk = false)
    {
        var wc = new WNDCLASSEX
        {
            cbSize = Marshal.SizeOf<WNDCLASSEX>(), lpfnWndProc = Marshal.GetFunctionPointerForDelegate(proc), hInstance = Instance,
            lpszClassName = name, hCursor = N.LoadCursorW(IntPtr.Zero, (IntPtr)32512), style = dblClk ? 8u : 0u,
        };
        N.RegisterClassExW(ref wc);
    }

    static void Run()
    {
        Instance = N.GetModuleHandleW(null);
        N.timeBeginPeriod(1);
        Register("SnowGlobeOverlay", overlayProc);
        Register("SnowGlobeMsg", msgProc);
        MsgWnd = N.CreateWindowExW(0, "SnowGlobeMsg", "SnowGlobe", 0, 0, 0, 0, 0, IntPtr.Zero, IntPtr.Zero, Instance, IntPtr.Zero);
        Gfx.Init();
        Atlas.Build();
        Desktop.ScanMonitors();
        Desktop.FullScan();
        World.Setup(Cfg);
        if (Opt("--predict") is string p) World.PredictFrames = float.Parse(p, System.Globalization.CultureInfo.InvariantCulture);
        if (Opt("--seed") is string sd) World.SeedHeight = float.Parse(sd, System.Globalization.CultureInfo.InvariantCulture);
        World.Rigid = Flag("--rigid");
        JustInTime = !Flag("--no-jit");
        // test switches: --on fire,lights,music,tree,weather=rain   --do santa@3,globe@6
        if (Opt("--on") is string on)
        {
            Settings.NoSave = true;
            foreach (var k in on.Split(','))
            {
                if (k == "fire") Cfg.Fireplace = true; else if (k == "lights") Cfg.FairyLights = true; else if (k == "music") Cfg.LightsToMusic = true;
                else if (k == "tree") Cfg.Tree = true; else if (k == "nosanta") Cfg.SantaVisits = false; else if (k == "heavy") Cfg.Snowfall = 2;
                else if (k.StartsWith("weather=")) Cfg.Weather = k.Substring(8);
                else if (k.StartsWith("city=")) { string c = k.Substring(5); new Thread(() => { Thread.Sleep(2500); World.SetCity(c); Thread.Sleep(5000); Log.Write("city test: " + Cfg.City + " -> " + World.CityNow + " / " + World.WeatherKind + " note " + World.CityNote); }) { IsBackground = true }.Start(); }
            }
        }
        if (Opt("--do") is string todo)
            new Thread(() =>
            {
                var t = Stopwatch.StartNew();
                foreach (var part in todo.Split(','))
                {
                    var kv = part.Split('@');
                    double wait = double.Parse(kv[1], System.Globalization.CultureInfo.InvariantCulture) - t.Elapsed.TotalSeconds;
                    if (wait > 0) Thread.Sleep((int)(wait * 1000));
                    World.Do(kv[0]);
                }
            }) { IsBackground = true }.Start();
        foreach (var m in Desktop.Monitors) Overlays.Add(new Overlay(m));
        Shell.Start();

        var render = new Thread(RenderLoop) { IsBackground = true, Name = "render", Priority = ThreadPriority.AboveNormal };
        render.Start();
        if (Opt("--quit-after") is string q)
            new Thread(() => { Thread.Sleep((int)(double.Parse(q, System.Globalization.CultureInfo.InvariantCulture) * 1000)); Quit(); }) { IsBackground = true }.Start();

        while (N.GetMessageW(out MSG msg, IntPtr.Zero, 0, 0) > 0)
        {
            N.TranslateMessage(ref msg);
            N.DispatchMessageW(ref msg);
        }
        Running = false;
        render.Join(600);
        Shell.Stop();
        Cfg.Save();
    }

    public static void Quit() => N.PostMessageW(MsgWnd, N.WM_CLOSE, IntPtr.Zero, IntPtr.Zero);

    static IntPtr OverlayProc(IntPtr h, uint m, IntPtr w, IntPtr l)
    {
        if (m == N.WM_NCHITTEST) return N.HTTRANSPARENT;
        return N.DefWindowProcW(h, m, w, l);
    }

    static IntPtr MsgProc(IntPtr h, uint m, IntPtr w, IntPtr l)
    {
        switch (m)
        {
            case WM_RUN:
                Action[] todo;
                lock (queue) { todo = queue.ToArray(); queue.Clear(); }
                foreach (var a in todo) { try { a(); } catch (Exception e) { Log.Write("main: " + e); } }
                return IntPtr.Zero;
            case N.WM_DISPLAYCHANGE: case N.WM_DPICHANGED: DisplaysChanged = true; return IntPtr.Zero;
            case N.WM_CLOSE: N.DestroyWindow(h); return IntPtr.Zero;
            case N.WM_DESTROY: N.PostQuitMessage(0); return IntPtr.Zero;
        }
        if (Shell.Handle(h, m, w, l, out IntPtr r)) return r;
        return N.DefWindowProcW(h, m, w, l);
    }

    static void RebuildOverlays()
    {
        // monitors changed: start the windows again on the main thread
        var done = new ManualResetEventSlim();
        OnMain(() =>
        {
            foreach (var o in Overlays) { o.Layer.Dispose(); N.DestroyWindow(o.Hwnd); }
            Overlays.Clear();
            Desktop.ScanMonitors();
            foreach (var m in Desktop.Monitors) Overlays.Add(new Overlay(m));
            done.Set();
        });
        done.Wait(3000);
        Desktop.FullScan();
        World.Setup(Cfg);
    }

    static void RenderLoop()
    {
        var sw = Stopwatch.StartNew();
        double last = sw.Elapsed.TotalSeconds, lastScan = -1, lastTop = 0, statAt = last; int statFrames = 0; double busy = 0;
        bool needScan = true, wasIdle = false;
        bool stats = Flag("--stats"); int statMoving = 0, statLively = 0; double tScan = 0, tStep = 0, tBuild = 0;
        while (Running)
        {
            try
            {
                if (DisplaysChanged) { DisplaysChanged = false; Thread.Sleep(400); RebuildOverlays(); needScan = true; }
                Overlay primary = null;
                foreach (var o in Overlays)
                {
                    bool show = !Cfg.Paused && !(o.Mon.Fullscreen && Cfg.PauseFullscreen);
                    if (show != o.Shown) { if (!show) o.DrawEmpty(); o.SetShown(show); }
                    if (show && primary == null) primary = o;
                }
                if (primary == null)
                {
                    // nothing to draw (paused, or a game or video is fullscreen): sleep, look again
                    Thread.Sleep(250);
                    Desktop.FullScan();
                    last = sw.Elapsed.TotalSeconds; wasIdle = true;
                    World.Idle();
                    continue;
                }
                N.WaitForSingleObject(primary.Layer.Waitable, 100);
                if (World.AnyWindowMoving && JustInTime)
                {
                    // a window is being dragged: read its position as late as possible before the next
                    // screen refresh, so the snow is drawn exactly where the window will be shown
                    double target = sw.Elapsed.TotalSeconds + 1.0 / primary.Mon.Hz - 0.0027;
                    double rem;
                    while ((rem = target - sw.Elapsed.TotalSeconds) > 0) { if (rem > 0.0019) Thread.Sleep(1); else Thread.SpinWait(40); }
                }
                double now = sw.Elapsed.TotalSeconds;
                float dt = (float)Math.Clamp(now - last, 0.001, wasIdle ? 0.001 : 0.05);
                last = now; wasIdle = false;

                if (needScan || now - lastScan > 0.14) { Desktop.FullScan(); lastScan = now; needScan = false; }
                else needScan = !Desktop.RefreshRects();
                if (now - lastTop > 2) { lastTop = now; foreach (var o in Overlays) if (o.Shown) o.KeepOnTop(); }

                double t0 = sw.Elapsed.TotalSeconds; tScan += t0 - now; World.Step(dt); double t1 = sw.Elapsed.TotalSeconds; tStep += t1 - t0;
                World.BuildFrame(); double t2 = sw.Elapsed.TotalSeconds; tBuild += t2 - t1;
                int interval = World.AnyWindowMoving || World.Lively ? 1 : Math.Max(1, (int)Math.Round(primary.Mon.Hz / 60.0));
                foreach (var o in Overlays)
                    if (o.Shown) o.Draw(World, o == primary ? interval : 0);

                double end = sw.Elapsed.TotalSeconds;
                busy += end - now; statFrames++; if (World.AnyWindowMoving) statMoving++; if (World.Lively) statLively++;
                if (end - statAt >= 2)
                {
                    Fps = statFrames / (end - statAt); FrameMs = busy / statFrames * 1000;
                    if (stats) Log.Write($"fps {Fps:F1} work {FrameMs:F2} ms flakes {World.FlakeCount} lumps {World.LumpCount} drifts {World.Order.Count} sprites {World.SCount} moving {statMoving} lively {statLively}  scan {tScan/statFrames*1000:F2} step {tStep/statFrames*1000:F2} build {tBuild/statFrames*1000:F2} cpu {System.Diagnostics.Process.GetCurrentProcess().TotalProcessorTime.TotalSeconds:F2}"); statMoving = statLively = 0; tScan = tStep = tBuild = 0;
                    statAt = end; statFrames = 0; busy = 0;
                }
            }
            catch (Exception e)
            {
                Log.Write("render: " + e);
                Thread.Sleep(500);
                DisplaysChanged = true;
            }
        }
    }
}
