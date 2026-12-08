namespace SnowGlobe;

public sealed class Mon
{
    public IntPtr Handle; public RECT Rc; public float Scale = 1; public int Hz = 60; public bool Primary; public bool Fullscreen;
}

public struct WinInfo { public IntPtr Hwnd; public RECT Rc; public bool Max; }

/// <summary>What is on the desktop right now: monitors, windows in z-order (top first), taskbars.</summary>
public static class Desktop
{
    public static List<Mon> Monitors = new();
    public static WinInfo[] Wins = new WinInfo[0];
    public static int WinCount;
    public static List<WinInfo> Bars = new();
    public static RECT Virtual;
    public static float Scale = 1;      // primary monitor scale
    static readonly uint myPid = N.GetCurrentProcessId();
    static readonly List<WinInfo> scratch = new();
    static readonly EnumWindowsProc enumProc = OnWindow;
    static readonly HashSet<string> shell = new()
    {
        "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "NotifyIconOverflowWindow",
        "TopLevelWindowForOverflowXamlIsland", "XamlExplorerHostIslandWindow", "Windows.UI.Core.CoreWindow",
        "MultitaskingViewFrame", "ForegroundStaging", "Shell_InputSwitchTopLevelWindow", "TaskListThumbnailWnd",
        "SnowGlobeOverlay", "SnowGlobePanel", "SnowGlobeMsg", "SnowGlobeHit", "SnowGlobeTree",
    };

    public static void ScanMonitors()
    {
        var list = new List<Mon>();
        N.EnumDisplayMonitors(IntPtr.Zero, IntPtr.Zero, (IntPtr h, IntPtr dc, ref RECT rc, IntPtr d) =>
        {
            var mi = new MONITORINFOEX { cbSize = System.Runtime.InteropServices.Marshal.SizeOf<MONITORINFOEX>() };
            N.GetMonitorInfoW(h, ref mi);
            var m = new Mon { Handle = h, Rc = mi.rcMonitor, Primary = (mi.dwFlags & 1) != 0 };
            if (N.GetDpiForMonitor(h, 0, out uint dx, out _) == 0) m.Scale = dx / 96f;
            var dm = new DEVMODE { dmSize = (short)System.Runtime.InteropServices.Marshal.SizeOf<DEVMODE>() };
            if (N.EnumDisplaySettingsW(mi.szDevice, -1, ref dm) && dm.dmDisplayFrequency > 1) m.Hz = dm.dmDisplayFrequency;
            list.Add(m);
            return true;
        }, IntPtr.Zero);
        list.Sort((a, b) => b.Primary.CompareTo(a.Primary));
        var v = list[0].Rc;
        foreach (var m in list)
        {
            v.L = Math.Min(v.L, m.Rc.L); v.T = Math.Min(v.T, m.Rc.T); v.R = Math.Max(v.R, m.Rc.R); v.B = Math.Max(v.B, m.Rc.B);
        }
        Virtual = v; Scale = list[0].Scale; Monitors = list;
    }

    static bool OnWindow(IntPtr h, IntPtr l)
    {
        if (!N.IsWindowVisible(h) || N.IsIconic(h)) return true;
        long ex = (long)N.GetWindowLongPtr(h, N.GWL_EXSTYLE);
        if ((ex & N.WS_EX_TOOLWINDOW) != 0) return true;
        if (N.DwmGetWindowAttributeInt(h, N.DWMWA_CLOAKED, out int cloaked, 4) == 0 && cloaked != 0) return true;
        N.GetWindowThreadProcessId(h, out uint pid);
        if (pid == myPid) return true;
        string cls = N.ClassName(h);
        if (shell.Contains(cls)) return true;
        if (N.GetWindowTextLengthW(h) == 0) return true;
        if (N.DwmGetWindowAttribute(h, N.DWMWA_EXTENDED_FRAME_BOUNDS, out RECT rc, 16) != 0) return true;
        if (rc.W < 40 || rc.H < 40) return true;
        scratch.Add(new WinInfo { Hwnd = h, Rc = rc, Max = N.IsZoomed(h) });
        return true;
    }

    public static void FullScan()
    {
        scratch.Clear();
        N.EnumWindows(enumProc, IntPtr.Zero);
        if (Wins.Length < scratch.Count) Wins = new WinInfo[scratch.Count + 16];
        scratch.CopyTo(Wins);
        WinCount = scratch.Count;

        Bars.Clear();
        IntPtr t = N.FindWindowW("Shell_TrayWnd", null);
        if (t != IntPtr.Zero && N.IsWindowVisible(t) && N.GetWindowRect(t, out RECT tr)) Bars.Add(new WinInfo { Hwnd = t, Rc = tr });
        IntPtr s = IntPtr.Zero;
        while ((s = N.FindWindowExW(IntPtr.Zero, s, "Shell_SecondaryTrayWnd", null)) != IntPtr.Zero)
            if (N.IsWindowVisible(s) && N.GetWindowRect(s, out RECT sr)) Bars.Add(new WinInfo { Hwnd = s, Rc = sr });

        // fullscreen: the foreground window covers a whole monitor and is not the shell
        IntPtr fg = N.GetForegroundWindow();
        bool fgOk = fg != IntPtr.Zero && !shell.Contains(N.ClassName(fg)) && N.GetWindowRect(fg, out _);
        RECT fr = default;
        if (fgOk) N.GetWindowRect(fg, out fr);
        foreach (var m in Monitors)
            m.Fullscreen = fgOk && fr.L <= m.Rc.L && fr.T <= m.Rc.T && fr.R >= m.Rc.R && fr.B >= m.Rc.B;
    }

    /// <summary>Cheap per-frame update of the rectangles we already know. Returns false when a full scan is needed.</summary>
    public static bool RefreshRects()
    {
        bool ok = true;
        for (int i = 0; i < WinCount; i++)
        {
            IntPtr h = Wins[i].Hwnd;
            if (N.DwmGetWindowAttribute(h, N.DWMWA_EXTENDED_FRAME_BOUNDS, out RECT rc, 16) != 0) { ok = false; continue; }
            Wins[i].Rc = rc;
        }
        return ok;
    }

    public static Mon MonitorAt(int x, int y)
    {
        foreach (var m in Monitors) if (m.Rc.Has(x, y)) return m;
        return null;
    }
}
