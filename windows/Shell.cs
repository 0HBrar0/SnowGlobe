using System.Runtime.InteropServices;
using System.Text;

namespace SnowGlobe;

/// <summary>Tray icon, start with Windows, opening links.</summary>
public static class Shell
{
    static NOTIFYICONDATA nid; static uint taskbarCreated; static IntPtr icon;

    public static void Start()
    {
        Menu.Create();
        Audio.Enabled = App.Cfg.Sounds; Audio.Volume = App.Cfg.Volume;
        App.World.Sound = (n, v, p) => Audio.Play(n, v, p);
        taskbarCreated = N.RegisterWindowMessageW("TaskbarCreated");
        string ico = Path.Combine(Gfx.AssetDir, "icon", "tray.ico");
        int size = (int)(16 * Desktop.Scale + 0.5f);
        icon = File.Exists(ico) ? N.LoadImageW(IntPtr.Zero, ico, 1, size, size, 0x10) : IntPtr.Zero;
        if (icon == IntPtr.Zero) icon = N.LoadImageW(IntPtr.Zero, "#32512", 1, 0, 0, 0x8040);
        AddIcon();
        if (!App.Flag("--quiet")) Audio.Play("hello", 0.6f);
        if (!App.Cfg.FirstRunDone && !App.Flag("--quiet")) { App.Cfg.FirstRunDone = true; App.Cfg.Save(); App.OnMain(Menu.Show); }
        if (App.Flag("--menu")) App.OnMain(Menu.Show);
        int ft = Array.IndexOf(App.Args, "--folder-test");                 // test: dress a folder up, then put it back 6 s later
        if (ft >= 0 && ft + 1 < App.Args.Length)
        {
            string dir = App.Args[ft + 1];
            App.OnMain(() => Log.Write("folder test apply: " + Folders.Apply(dir, 3)));
            System.Threading.Tasks.Task.Delay(6000).ContinueWith(_ => App.OnMain(() => { Folders.Restore(); Log.Write("folder test restored"); }));
        }
    }

    static void AddIcon()
    {
        nid = new NOTIFYICONDATA
        {
            cbSize = Marshal.SizeOf<NOTIFYICONDATA>(), hWnd = App.MsgWnd, uID = 1, uFlags = 1 | 2 | 4,
            uCallbackMessage = App.WM_TRAY, hIcon = icon, szTip = "SnowGlobe",
        };
        N.Shell_NotifyIconW(0, ref nid);
    }

    public static void Stop()
    {
        N.Shell_NotifyIconW(2, ref nid);
        Audio.StopAll();
    }

    public static bool Handle(IntPtr h, uint m, IntPtr w, IntPtr l, out IntPtr r)
    {
        r = IntPtr.Zero;
        if (m == taskbarCreated && m != 0) { AddIcon(); return true; }
        if (m != App.WM_TRAY) return false;
        uint ev = (uint)((long)l & 0xFFFF);
        if (ev == N.WM_LBUTTONUP) Menu.Toggle();
        else if (ev == N.WM_RBUTTONUP)
        {
            IntPtr menu = N.CreatePopupMenu();
            N.AppendMenuW(menu, 0, (UIntPtr)1, "Open SnowGlobe");
            N.AppendMenuW(menu, 0, (UIntPtr)2, App.Cfg.Paused ? "Resume snow" : "Pause snow");
            N.AppendMenuW(menu, 0, (UIntPtr)3, "Shake the snow globe");
            N.AppendMenuW(menu, 0x800, UIntPtr.Zero, null);
            N.AppendMenuW(menu, 0, (UIntPtr)9, "Quit");
            N.GetCursorPos(out POINT p);
            N.SetForegroundWindow(h);
            int cmd = N.TrackPopupMenu(menu, 0x100 | 0x20, p.X, p.Y, 0, h, IntPtr.Zero);
            N.DestroyMenu(menu);
            if (cmd == 1) Menu.Show();
            else if (cmd == 2) { App.Cfg.Paused = !App.Cfg.Paused; App.Cfg.Save(); }
            else if (cmd == 3) App.World.Do("globe");
            else if (cmd == 9) App.Quit();
        }
        return true;
    }

    public static void ApplyAutostart()
    {
        try
        {
            using var key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run", true);
            if (App.Cfg.StartWithWindows) key.SetValue("SnowGlobe", "\"" + Environment.ProcessPath + "\" --quiet");
            else key.DeleteValue("SnowGlobe", false);
        }
        catch (Exception e) { Log.Write("autostart: " + e.Message); }
    }

    public static void OpenUrl(string url)
    {
        try { System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(url) { UseShellExecute = true }); } catch { }
    }
}

/// <summary>Christmas folder icons and wallpapers, each with a way back to what the user had.</summary>
public static class Folders
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct BROWSEINFO { public IntPtr hwndOwner, pidlRoot; public IntPtr pszDisplayName; public string lpszTitle; public uint ulFlags; public IntPtr lpfn, lParam; public int iImage; }
    [DllImport("shell32", CharSet = CharSet.Unicode)] static extern IntPtr SHBrowseForFolderW(ref BROWSEINFO bi);
    [DllImport("shell32", CharSet = CharSet.Unicode)] static extern bool SHGetPathFromIDListW(IntPtr pidl, StringBuilder path);
    [DllImport("ole32")] static extern void CoTaskMemFree(IntPtr p);
    static readonly string[] styles = { "snowy", "gift", "gingerbread", "frosted", "sweater", "cabin" };

    public static void PickAndApply(int style)
    {
        var bi = new BROWSEINFO { lpszTitle = "Choose a folder to dress up for Christmas", ulFlags = 0x1 | 0x40 };
        IntPtr pidl = SHBrowseForFolderW(ref bi);
        if (pidl == IntPtr.Zero) return;
        var sb = new StringBuilder(520);
        bool ok = SHGetPathFromIDListW(pidl, sb);
        CoTaskMemFree(pidl);
        if (ok) Apply(sb.ToString(), style);
    }

    public static bool Apply(string dir, int style)
    {
        try
        {
            string src = Path.Combine(Gfx.AssetDir, "folders", styles[style] + ".ico");
            if (!File.Exists(src) || !Directory.Exists(dir)) return false;
            string keep = Path.Combine(Settings.Dir, "folders");
            Directory.CreateDirectory(keep);
            string ico = Path.Combine(keep, styles[style] + ".ico");
            File.Copy(src, ico, true);
            string ini = Path.Combine(dir, "desktop.ini");
            var cfg = App.Cfg;
            var rec = cfg.Folders.Find(f => string.Equals(f.Path, dir, StringComparison.OrdinalIgnoreCase));
            if (rec == null)
            {
                rec = new FolderChange { Path = dir, HadIni = File.Exists(ini), OldAttr = (int)File.GetAttributes(dir) };
                if (rec.HadIni) rec.OldIni = File.ReadAllText(ini);
                cfg.Folders.Add(rec);
            }
            var lines = new List<string>();
            if (rec.HadIni)
                foreach (var ln in rec.OldIni.Split('\n'))
                {
                    string t = ln.TrimEnd('\r');
                    if (t.StartsWith("IconResource", StringComparison.OrdinalIgnoreCase) || t.StartsWith("IconFile", StringComparison.OrdinalIgnoreCase) || t.StartsWith("IconIndex", StringComparison.OrdinalIgnoreCase)) continue;
                    lines.Add(t);
                }
            int at = lines.FindIndex(x => x.Trim().Equals("[.ShellClassInfo]", StringComparison.OrdinalIgnoreCase));
            if (at < 0) { lines.Insert(0, "[.ShellClassInfo]"); at = 0; }
            lines.Insert(at + 1, "IconResource=" + ico + ",0");
            if (File.Exists(ini)) File.SetAttributes(ini, FileAttributes.Normal);
            File.WriteAllText(ini, string.Join("\r\n", lines) + "\r\n", Encoding.Unicode);
            File.SetAttributes(ini, FileAttributes.Hidden | FileAttributes.System);
            File.SetAttributes(dir, File.GetAttributes(dir) | FileAttributes.ReadOnly);
            cfg.FolderStyle = style; cfg.Save();
            N.SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
            Audio.Play("bauble", 0.6f);
            return true;
        }
        catch (Exception e) { Log.Write("folder icon: " + e.Message); return false; }
    }

    public static void Restore()
    {
        var cfg = App.Cfg;
        foreach (var rec in cfg.Folders)
        {
            try
            {
                if (!Directory.Exists(rec.Path)) continue;
                string ini = Path.Combine(rec.Path, "desktop.ini");
                if (File.Exists(ini)) File.SetAttributes(ini, FileAttributes.Normal);
                if (rec.HadIni) { File.WriteAllText(ini, rec.OldIni, Encoding.Unicode); File.SetAttributes(ini, FileAttributes.Hidden | FileAttributes.System); }
                else if (File.Exists(ini)) File.Delete(ini);
                File.SetAttributes(rec.Path, (FileAttributes)rec.OldAttr);
            }
            catch (Exception e) { Log.Write("folder restore: " + e.Message); }
        }
        cfg.Folders.Clear(); cfg.FolderStyle = -1; cfg.Save();
        N.SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
    }

    static readonly string[] papers = { "cabin_night", "snowy_forest", "fireside" };
    public static void SetWallpaper(int i)
    {
        try
        {
            string src = Path.Combine(Gfx.AssetDir, "wallpapers", papers[i] + ".jpg");
            if (!File.Exists(src)) return;
            var cfg = App.Cfg;
            if (cfg.OldWallpaper == null)
            {
                var sb = new StringBuilder(520);
                N.SystemParametersInfoW(0x73, 520, sb, 0);
                cfg.OldWallpaper = sb.ToString();
            }
            string keep = Path.Combine(Settings.Dir, "wallpapers");
            Directory.CreateDirectory(keep);
            string dst = Path.Combine(keep, papers[i] + ".jpg");
            File.Copy(src, dst, true);
            N.SystemParametersInfoSet(0x14, 0, dst, 3);
            cfg.Wallpaper = i; cfg.Save();
        }
        catch (Exception e) { Log.Write("wallpaper: " + e.Message); }
    }

    public static void RestoreWallpaper()
    {
        var cfg = App.Cfg;
        if (cfg.OldWallpaper == null) return;
        try { N.SystemParametersInfoSet(0x14, 0, cfg.OldWallpaper, 3); } catch { }
        cfg.OldWallpaper = null; cfg.Wallpaper = -1; cfg.Save();
    }
}
