using System.Numerics;
using Vortice.Direct2D1;
using Vortice.DirectWrite;
using Vortice.Mathematics;

namespace SnowGlobe;

/// <summary>The menu that pops up from the tray. Drawn with Direct2D from the rendered Christmas art.</summary>
public static class Menu
{
    public static IntPtr Hwnd; static Layer layer; public static bool Visible;
    static float u = 1;                      // px per menu unit
    const float PW = 372, PH = 712, PADX = 16, PADT = 30, PADB = 10;
    static int tab; static int hover = -1, pressed = -1; static float mx, my;
    static readonly List<(Rect r, Action a, string snd)> hits = new();
    static readonly Dictionary<string, IDWriteTextFormat> fonts = new();
    static ID2D1SolidColorBrush cream, dim, ink, shade, line, white;
    static ID2D1BitmapBrush1 woodBrush, heroBrush;
    static readonly WndProc proc = Proc;
    static bool dragWind; static Rect windRect; static string editCity; static double shownAt;
    static readonly float[] fx = new float[40], fy = new float[40], fs = new float[40];
    static readonly System.Diagnostics.Stopwatch clock = System.Diagnostics.Stopwatch.StartNew();
    static double T => clock.Elapsed.TotalSeconds;
    static readonly string[] weatherNames = { "snow", "rain", "storm", "leaves", "petals", "fireflies", "meteors", "mist", "city" };
    static readonly string[] weatherLabels = { "Always snow", "Rain", "Storm", "Leaves", "Petals", "Fireflies", "Meteors", "Mist", "Follow my city" };
    static readonly string[] folderStyles = { "snowy", "gift", "gingerbread", "frosted", "sweater", "cabin" };
    static readonly string[] wallpapers = { "cabin_night", "snowy_forest", "fireside" };

    public static void Create()
    {
        var wc = new WNDCLASSEX
        {
            cbSize = System.Runtime.InteropServices.Marshal.SizeOf<WNDCLASSEX>(),
            lpfnWndProc = System.Runtime.InteropServices.Marshal.GetFunctionPointerForDelegate(proc), hInstance = App.Instance,
            lpszClassName = "SnowGlobePanel", hCursor = N.LoadCursorW(IntPtr.Zero, (IntPtr)32512),
        };
        N.RegisterClassExW(ref wc);
        Hwnd = N.CreateWindowExW(N.WS_EX_NOREDIRECTIONBITMAP | N.WS_EX_TOOLWINDOW | N.WS_EX_TOPMOST, "SnowGlobePanel", "SnowGlobe menu",
            N.WS_POPUP, 0, 0, 100, 100, IntPtr.Zero, IntPtr.Zero, App.Instance, IntPtr.Zero);
        var r = new Random(5);
        for (int i = 0; i < fx.Length; i++) { fx[i] = (float)r.NextDouble() * PW; fy[i] = (float)r.NextDouble() * PH; fs[i] = 0.8f + (float)r.NextDouble() * 1.5f; }
    }

    public static void Toggle() { if (Visible && T - shownAt > 0.25) Hide(); else Show(); }

    public static void Show()
    {
        N.GetCursorPos(out POINT p);
        var mon = Desktop.MonitorAt(p.X, p.Y) ?? Desktop.Monitors[0];
        var mi = new MONITORINFOEX { cbSize = System.Runtime.InteropServices.Marshal.SizeOf<MONITORINFOEX>() };
        N.GetMonitorInfoW(mon.Handle, ref mi);
        RECT work = mi.rcWork;
        u = MathF.Min(mon.Scale, (work.H - 16) / (PH + PADT + PADB));
        int w = (int)((PW + PADX * 2) * u), h = (int)((PH + PADT + PADB) * u);
        int x = Math.Clamp(p.X - w / 2, work.L + 4, work.R - w - 4), y = work.B - h - 4;
        if (p.Y < work.T + work.H / 2) y = work.T + 4;       // taskbar on top
        if (App.Flag("--menu"))                               // test: fixed place, chosen tab, rect written for the screenshot
        {
            x = work.L + 60; tab = App.Flag("--tab2") ? 2 : App.Flag("--tab1") ? 1 : 0;
            try { System.IO.File.WriteAllText(System.IO.Path.Combine(Settings.Dir, "menu_rect.txt"), $"{x} {y} {w} {h}"); } catch { }
        }
        N.SetWindowPos(Hwnd, N.HWND_TOPMOST, x, y, w, h, N.SWP_SHOWWINDOW);
        if (layer == null) { layer = new Layer(Hwnd, w, h, false); MakeBrushes(); } else layer.Resize(w, h);
        N.SetForegroundWindow(Hwnd);
        Visible = true; shownAt = T; editCity = null;
        N.SetTimer(Hwnd, (IntPtr)1, 16, IntPtr.Zero);
        Draw();
    }

    public static void Hide()
    {
        if (!Visible) return;
        Visible = false; N.KillTimer(Hwnd, (IntPtr)1); N.ShowWindow(Hwnd, N.SW_HIDE); App.Cfg.Save();
    }

    static void MakeBrushes()
    {
        var dc = layer.DC;
        cream = dc.CreateSolidColorBrush(new Color4(1f, 0.953f, 0.875f, 1)); dim = dc.CreateSolidColorBrush(new Color4(0.90f, 0.79f, 0.64f, 1));
        ink = dc.CreateSolidColorBrush(new Color4(0.17f, 0.08f, 0.03f, 1)); shade = dc.CreateSolidColorBrush(new Color4(0.08f, 0.03f, 0.01f, 0.75f));
        line = dc.CreateSolidColorBrush(new Color4(0.08f, 0.03f, 0.01f, 0.6f)); white = dc.CreateSolidColorBrush(new Color4(1, 1, 1, 1));
        var bbp = new BitmapBrushProperties1 { ExtendModeX = ExtendMode.Clamp, ExtendModeY = ExtendMode.Mirror, InterpolationMode = InterpolationMode.Linear };
        var wood = Gfx.Bitmap("ui/wood.png"); var hero = Gfx.Bitmap("ui/header.png");
        if (wood != null) woodBrush = dc.CreateBitmapBrush(wood, bbp);
        if (hero != null) heroBrush = dc.CreateBitmapBrush(hero, bbp);
    }

    static IDWriteTextFormat Font(string fam, float size, int weight, TextAlignment al = TextAlignment.Leading)
    {
        string key = fam + size + "/" + weight + al;
        if (!fonts.TryGetValue(key, out var f))
        {
            f = Gfx.Text(fam, size, weight); f.TextAlignment = al; f.ParagraphAlignment = ParagraphAlignment.Center;
            fonts[key] = f;
        }
        return f;
    }

    static void Txt(string s, float x, float y, float w, float h, IDWriteTextFormat f, ID2D1Brush b, bool shadow = true)
    {
        if (shadow) layer.DC.DrawText(s, f, new Rect(x, y + 1, w, h), shade);
        layer.DC.DrawText(s, f, new Rect(x, y, w, h), b);
    }

    static void Img(string rel, float x, float y, float w, float h, float op = 1)
    {
        var b = Gfx.Bitmap(rel);
        if (b != null) layer.DC.DrawBitmap(b, new Rect(x, y, w, h), op, InterpolationMode.HighQualityCubic, null, null);
    }

    /// <summary>Stretches only the middle of an image so end caps (rounded corners, ribbons) keep their shape.</summary>
    static void Slice(string rel, float x, float y, float w, float h, float capL, float capR)
    {
        var b = Gfx.Bitmap(rel);
        if (b == null) return;
        float sw = b.PixelSize.Width, sh = b.PixelSize.Height, k = h / sh;
        float sl = capL * sh, sr = capR * sh, dl = sl * k, dr = sr * k;
        if (dl + dr > w) { float q = w / (dl + dr); dl *= q; dr *= q; }
        var dc = layer.DC;
        dc.DrawBitmap(b, new Rect(x, y, dl, h), 1, InterpolationMode.HighQualityCubic, new Rect(0, 0, sl, sh), null);
        dc.DrawBitmap(b, new Rect(x + dl, y, w - dl - dr, h), 1, InterpolationMode.HighQualityCubic, new Rect(sl, 0, sw - sl - sr, sh), null);
        dc.DrawBitmap(b, new Rect(x + w - dr, y, dr, h), 1, InterpolationMode.HighQualityCubic, new Rect(sw - sr, 0, sr, sh), null);
    }

    static bool Hit(float x, float y, float w, float h, Action a, string snd = "click")
    {
        hits.Add((new Rect(x, y, w, h), a, snd));
        return hover == hits.Count - 1;
    }

    static void Tag(string text, float x, float y, float w, float h, string kind, Action a, float size = 13, string snd = "click")
    {
        bool hot = Hit(x, y, w, h, a, snd), down = hot && pressed == hits.Count - 1;
        float o = down ? 1 : hot ? -1 : 0;
        Slice("ui/tag_" + kind + ".png", x, y + o, w, h, 0.42f, 0.42f);
        Txt(text, x, y + o - 1, w, h, Font("Fredoka", size, 600, TextAlignment.Center), kind == "snow" ? ink : cream, kind != "snow");
    }

    static float TagW(string text, float size = 13)
    {
        using var l = Gfx.DW.CreateTextLayout(text, Font("Fredoka", size, 600), 400, 40);
        return l.Metrics.Width + 28;
    }

    static void Gift(string text, float x, float y, float w, float h, string img, float capR, Action a, float size)
    {
        bool hot = Hit(x, y, w, h, a), down = hot && pressed == hits.Count - 1;
        float o = down ? 1.5f : hot ? -1 : 0;
        Slice("ui/" + img + ".png", x, y + o, w, h, 0.35f, capR);
        layer.DC.DrawText(text, Font("Fredoka", size, 600), new Rect(x + 15, y + o, w - 20, h - 2), shade);
        layer.DC.DrawText(text, Font("Fredoka", size, 600), new Rect(x + 15, y + o - 1, w - 20, h - 2), white);
    }

    static void Bulb(bool on, float x, float y, Action a)
    {
        Hit(x - 8, y - 4, 43, 42, a, on ? "toggle_off" : "toggle_on");
        if (on)
        {
            float pulse = 0.75f + 0.25f * MathF.Sin((float)T * 2.2f + x);
            var g = Atlas.Bmp;
            layer.DC.DrawBitmap(g, new Rect(x - 12, y - 6, 51, 51), 0.55f * pulse, InterpolationMode.Linear, new Rect(0, 64, 64, 64), null);
        }
        Img(on ? "ui/bulb_on.png" : "ui/bulb_off.png", x, y, 27, 34);
    }

    static void Row(string title, string sub, float y, float h = 52)
    {
        float ty = sub == null ? y : y - 9;
        Txt(title, 17, ty, 230, h, Font("Fredoka", 15, 500), cream);
        if (sub != null) Txt(sub, 17, y + 10, 250, h, Font("Nunito", 12, 600), dim);
        layer.DC.FillRectangle(new Rect(14, y + h - 1, PW - 28, 1), line);
    }

    static int DaysToChristmas()
    {
        var now = DateTime.Now.Date; var x = new DateTime(now.Year, 12, 25);
        if (now > x) x = x.AddYears(1);
        return (int)(x - now).TotalDays;
    }

    static void Draw()
    {
        if (!Visible || layer == null) return;
        var dc = layer.DC; var cfg = App.Cfg; var w = App.World;
        hits.Clear();
        float t = (float)T;
        dc.BeginDraw();
        dc.Clear(new Color4(0, 0, 0, 0));
        dc.Transform = Matrix3x2.CreateScale(u) * Matrix3x2.CreateTranslation(PADX * u, PADT * u);

        // wooden wall
        var panel = new RoundedRectangle { Rect = new System.Drawing.RectangleF(0, 0, PW, PH), RadiusX = 16, RadiusY = 16 };
        if (woodBrush != null) { woodBrush.Transform = Matrix3x2.CreateScale(PW / 744f); dc.FillRoundedRectangle(panel, woodBrush); }
        else dc.FillRoundedRectangle(panel, ink);
        dc.DrawRoundedRectangle(panel, ink, 1.5f);

        // title row
        Img("ui/icon.png", 12, 10, 36, 36);
        Txt("SnowGlobe", 54, 10, 200, 36, Font("Fredoka", 19, 600), cream);
        Tag(cfg.Paused ? "Resume" : "Pause", PW - 14 - 74, 13, 74, 30, "wood", () => { cfg.Paused = !cfg.Paused; });

        // cabin picture with the countdown
        var hero = new RoundedRectangle { Rect = new System.Drawing.RectangleF(10, 54, PW - 20, 150), RadiusX = 12, RadiusY = 12 };
        if (heroBrush != null)
        {
            float k = (PW - 20) / 1080f;
            heroBrush.Transform = Matrix3x2.CreateScale(k) * Matrix3x2.CreateTranslation(10, 54 - (480 * k - 150) * 0.62f);
            dc.FillRoundedRectangle(hero, heroBrush);
        }
        dc.DrawRoundedRectangle(hero, ink, 3f);
        int days = DaysToChristmas();
        if (days == 0) Txt("Merry Christmas", 22, 150, 300, 50, Font("Fredoka", 30, 700), white);
        else
        {
            string ds = days.ToString();
            Txt(ds, 22, 146, 120, 56, Font("Fredoka", 46, 700), white);
            Txt(days == 1 ? "day to Christmas" : "days to Christmas", 28 + ds.Length * 27, 160, 220, 40, Font("Fredoka", 16, 500), white);
        }

        // garland with twinkling lights
        float gw = PW * 1.04f, gh = gw * 320f / 1560f, gx = -PW * 0.02f, gy = 186;
        Img("ui/garland.png", gx, gy, gw, gh);
        for (int i = 0; i < 13; i++)
        {
            float wx = -3.0f + i * 0.5f, f = (((wx + 3.2f) / 6.4f) * 3) % 1f;
            float wz = 0.2f - 0.3f * (1 - (2 * f - 1) * (2 * f - 1)) - 0.06f;
            float px = gx + (wx + 3.2f) / 6.4f * gw, py = gy + gh / 2 - (wz - 0.02f) / 6.4f * gw;
            float tw = 0.35f + 0.65f * MathF.Pow(0.5f + 0.5f * MathF.Sin(t * (1.1f + (i % 4) * 0.35f) + i * 1.9f), 2);
            dc.DrawBitmap(Atlas.Bmp, new Rect(px - 13, py - 13, 26, 26), 0.6f * tw, InterpolationMode.Linear, new Rect(0, 64, 64, 64), null);
        }

        // tabs
        string[] tabs = { "Snow", "Decorations", "Settings" };
        float tw3 = (PW - 24 - 16) / 3f;
        for (int i = 0; i < 3; i++)
        {
            int k = i;
            Tag(tabs[i], 12 + i * (tw3 + 8), 262, tw3, 34, i == tab ? "red" : "wood", () => { tab = k; editCity = null; }, 14, "tab");
        }

        if (tab == 0) SnowTab(cfg, w);
        else if (tab == 1) DecorTab(cfg, w);
        else SettingsTab(cfg, w);

        // snow lying on the floor of the menu and on its roof, and a little snowfall inside
        var strip = Gfx.Bitmap("ui/snow_strip.png");
        if (strip != null)
        {
            dc.Transform = Matrix3x2.CreateScale(-1, -1) * Matrix3x2.CreateTranslation(PW, PH + 6) * Matrix3x2.CreateScale(u) * Matrix3x2.CreateTranslation(PADX * u, PADT * u);
            dc.DrawBitmap(strip, new Rect(0, 0, PW, 30), 1, InterpolationMode.HighQualityCubic, null, null);
            dc.Transform = Matrix3x2.CreateScale(u) * Matrix3x2.CreateTranslation(PADX * u, PADT * u);
            dc.DrawBitmap(strip, new Rect(-PW * 0.03f, -27, PW * 1.06f, 54), 1, InterpolationMode.HighQualityCubic, null, null);
        }
        for (int i = 0; i < fx.Length; i++)
        {
            fy[i] += fs[i] * 0.45f; fx[i] += MathF.Sin(t * 0.8f + i) * 0.18f;
            if (fy[i] > PH - 8) { fy[i] = 8; fx[i] = (i * 97.3f + t * 31) % PW; }
            float r = fs[i] * 1.5f;
            dc.DrawBitmap(Atlas.Bmp, new Rect(fx[i] - r, fy[i] - r, r * 2, r * 2), 0.55f, InterpolationMode.Linear, new Rect(96, 0, 16, 16), null);
        }
        dc.Transform = Matrix3x2.Identity;
        dc.EndDraw();
        layer.Present(1);
    }

    static void SnowTab(Settings cfg, World w)
    {
        var dc = layer.DC;
        Txt("Snowfall", 17, 304, 200, 24, Font("Fredoka", 14, 500), dim);
        string[] names = { "Light", "Medium", "Heavy" };
        float sw = (PW - 28 - 14) / 3f;
        for (int i = 0; i < 3; i++) { int k = i; Tag(names[i], 14 + i * (sw + 7), 330, sw, 36, cfg.Snowfall == i ? "snow" : "wood", () => cfg.Snowfall = k, 14); }
        Txt("Wind", 17, 374, 200, 24, Font("Fredoka", 14, 500), dim);
        Txt("Calm", 14, 398, 40, 30, Font("Nunito", 13, 600), dim);
        Txt("Gusty", PW - 14 - 42, 398, 42, 30, Font("Nunito", 13, 600, TextAlignment.Trailing), dim);
        windRect = new Rect(58, 398, PW - 58 - 62, 30);
        Img("ui/candy.png", windRect.X, 406, windRect.Width, 14);
        float bx = windRect.X + 8 + cfg.Wind * (windRect.Width - 16);
        Img("ui/bauble_gold.png", bx - 17, 391, 34, 38);
        Hit(windRect.X - 6, 390, windRect.Width + 12, 42, () => { }, null);

        Gift("Shake the snow globe", 10, 440, PW - 20, 58, "gift_wide", 1.35f, () => w.Do("globe"), 17);
        Img("ui/snow_strip.png", 14, 431, PW - 28, 24);
        float gw = (PW - 20 - 6) / 2f;
        Gift("Bury my desktop", 10, 502, gw, 50, "gift_green", 0.9f, () => w.Do("bury"), 13.5f);
        Gift("Freeze the screen", 10 + gw + 6, 502, gw, 50, "gift_red", 0.9f, () => w.Do("freeze"), 13.5f);
        Gift("Call Santa", 10, 554, gw, 50, "gift_red", 0.9f, () => w.Do("santa"), 13.5f);
        Gift("Send the plough", 10 + gw + 6, 554, gw, 50, "gift_green", 0.9f, () => w.Do("plough"), 13.5f);
        var f = Font("Nunito", 12.5f, 600); f.ParagraphAlignment = ParagraphAlignment.Near;
        Txt("Shake the mouse to shake the globe too. Push the snow on your taskbar with the cursor. Hold " + cfg.SnowballKey +
            " and sweep a drift to roll a snowball. Stack three for a snowman.", 17, 612, PW - 34, 80, f, dim);
    }

    static void DecorTab(Settings cfg, World w)
    {
        float y = 300;
        Row("Fireplace", "Melts the snow near it", y); Bulb(cfg.Fireplace, PW - 48, y + 9, () => cfg.Fireplace = !cfg.Fireplace); y += 52;
        Row("Fairy lights", null, y);
        Tag("Twinkle", PW - 206, y + 11, 74, 30, cfg.LightsToMusic ? "wood" : "snow", () => cfg.LightsToMusic = false, 12.5f);
        Tag("To music", PW - 128, y + 11, 76, 30, cfg.LightsToMusic ? "snow" : "wood", () => cfg.LightsToMusic = true, 12.5f);
        Bulb(cfg.FairyLights, PW - 48, y + 9, () => cfg.FairyLights = !cfg.FairyLights); y += 52;
        int n = cfg.Ornaments.Count;
        Row("Christmas tree", cfg.Tree ? (n == 0 ? "Not decorated yet" : n + (n == 1 ? " decoration" : " decorations")) : "On your wallpaper", y);
        if (cfg.Tree) Tag("Decorate", PW - 138, y + 11, 82, 30, "wood", () => { Hide(); w.Do("decorate"); });
        Bulb(cfg.Tree, PW - 48, y + 9, () => { cfg.Tree = !cfg.Tree; w.Do("tree"); }); y += 52;
        int wi = Math.Max(0, Array.IndexOf(weatherNames, cfg.Weather));
        Row("Weather", wi == 8 ? (cfg.City == "" ? "Set a city in Settings" : cfg.City + ": " + w.CityNow) : "Tap to change", y);
        float ww = TagW(weatherLabels[wi]);
        Tag(weatherLabels[wi], PW - 14 - ww, y + 11, ww, 30, "wood", () => { cfg.Weather = weatherNames[(wi + 1) % weatherNames.Length]; w.Do("weather"); }); y += 52;

        Txt("Folder icons", 17, y, 200, 36, Font("Fredoka", 15, 500), cream);
        if (cfg.Folders.Count > 0) { float bw = TagW("Put the originals back", 12.5f); Tag("Put the originals back", PW - 14 - bw, y + 3, bw, 30, "wood", () => Folders.Restore(), 12.5f); }
        else Txt("Pick a style, then a folder", PW - 214, y, 200, 36, Font("Nunito", 12, 600, TextAlignment.Trailing), dim);
        y += 36;
        for (int i = 0; i < 6; i++)
        {
            int k = i; float x = 16 + i * 57;
            bool hot = Hit(x, y, 50, 50, () => { Hide(); Folders.PickAndApply(k); });
            Img("folders/" + folderStyles[i] + ".png", x, y + (hot ? -2 : 0), 50, 50);
        }
        y += 55;
        layer.DC.FillRectangle(new Rect(14, y - 1, PW - 28, 1), line);
        Txt("Wallpaper", 17, y, 200, 34, Font("Fredoka", 15, 500), cream);
        if (cfg.OldWallpaper != null) { float bw = TagW("Put mine back", 12.5f); Tag("Put mine back", PW - 14 - bw, y + 2, bw, 30, "wood", () => Folders.RestoreWallpaper(), 12.5f); }
        y += 34;
        for (int i = 0; i < 3; i++)
        {
            int k = i; float x = 16 + i * 116;
            bool hot = Hit(x, y, 108, 58, () => Folders.SetWallpaper(k));
            Img("wallpapers/" + wallpapers[i] + "_thumb.jpg", x, y + (hot ? -2 : 0), 108, 58);
            if (cfg.Wallpaper == i) layer.DC.DrawRectangle(new Rect(x, y, 108, 58), cream, 2);
        }
    }

    static void SettingsTab(Settings cfg, World w)
    {
        float y = 300;
        Row("Pause in fullscreen games and video", null, y); Bulb(cfg.PauseFullscreen, PW - 48, y + 9, () => cfg.PauseFullscreen = !cfg.PauseFullscreen); y += 52;
        Row("Start with Windows", null, y); Bulb(cfg.StartWithWindows, PW - 48, y + 9, () => { cfg.StartWithWindows = !cfg.StartWithWindows; Shell.ApplyAutostart(); }); y += 52;
        Row("Sounds", "Chimes, crackle, soft snow thumps", y); Bulb(cfg.Sounds, PW - 48, y + 9, () => { cfg.Sounds = !cfg.Sounds; Audio.Enabled = cfg.Sounds; if (!cfg.Sounds) Audio.StopAll(); }); y += 52;
        Row("Santa drops by now and then", null, y); Bulb(cfg.SantaVisits, PW - 48, y + 9, () => cfg.SantaVisits = !cfg.SantaVisits); y += 52;
        Row("Weather city", editCity != null ? "Type a city, then press Enter" : w.CityNote, y);
        string ct = editCity != null ? editCity + (((int)(T * 2) & 1) == 0 ? "|" : " ") : cfg.City == "" ? "Not set" : cfg.City;
        float cw = MathF.Max(80, TagW(ct));
        Tag(ct, PW - 14 - cw, y + 11, cw, 30, editCity != null ? "snow" : "wood", () => editCity = editCity == null ? "" : null); y += 52;
        Row("Snowball key", null, y);
        Tag(cfg.SnowballKey, PW - 14 - 70, y + 11, 70, 30, "wood", () => cfg.SnowballKey = cfg.SnowballKey == "Shift" ? "Ctrl" : cfg.SnowballKey == "Ctrl" ? "Alt" : "Shift"); y += 52;
        Txt("Presents opened: " + cfg.PresentsOpened, 17, y, 200, 40, Font("Nunito", 12.5f, 600), dim);
        y += 40;
        Txt("Free and open source. Version 1.0", 17, y, 230, 34, Font("Nunito", 12, 600), dim);
        Tag("Quit", PW - 14 - 62, y + 2, 62, 30, "red", App.Quit);
        Tag("GitHub", PW - 14 - 62 - 78, y + 2, 72, 30, "wood", () => Shell.OpenUrl("https://github.com/0HBrar0/SnowGlobe"), 12.5f);
    }

    static int HitAt(float x, float y)
    {
        for (int i = hits.Count - 1; i >= 0; i--) { var r = hits[i].r; if (x >= r.X && x < r.X + r.Width && y >= r.Y && y < r.Y + r.Height) return i; }
        return -1;
    }

    static void SetWind(float x)
    {
        App.Cfg.Wind = Math.Clamp((x - windRect.X - 8) / (windRect.Width - 16), 0, 1);
    }

    static IntPtr Proc(IntPtr h, uint m, IntPtr wp, IntPtr lp)
    {
        switch (m)
        {
            case N.WM_TIMER: Draw(); return IntPtr.Zero;
            case N.WM_ACTIVATE: if (((long)wp & 0xFFFF) == 0 && T - shownAt > 0.2) Hide(); return IntPtr.Zero;
            case N.WM_MOUSEMOVE:
                mx = ((short)((long)lp & 0xFFFF)) / u - PADX; my = ((short)(((long)lp >> 16) & 0xFFFF)) / u - PADT;
                if (dragWind) { float before = App.Cfg.Wind; SetWind(mx); if ((int)(before * 20) != (int)(App.Cfg.Wind * 20)) Audio.Play("slider", 0.5f); }
                hover = HitAt(mx, my);
                return IntPtr.Zero;
            case N.WM_LBUTTONDOWN:
                pressed = hover = HitAt(mx, my);
                if (tab == 0 && mx >= windRect.X - 6 && mx <= windRect.X + windRect.Width + 6 && my >= 390 && my <= 432) { dragWind = true; N.SetCapture(h); SetWind(mx); }
                return IntPtr.Zero;
            case N.WM_LBUTTONUP:
                if (dragWind) { dragWind = false; N.ReleaseCapture(); pressed = -1; return IntPtr.Zero; }
                int i = HitAt(mx, my);
                if (i >= 0 && i == pressed && i < hits.Count)
                {
                    var hit = hits[i];
                    if (hit.snd != null) Audio.Play(hit.snd, 0.7f);
                    try { hit.a(); } catch (Exception e) { Log.Write("menu: " + e); }
                }
                pressed = -1;
                return IntPtr.Zero;
            case 0x102: // WM_CHAR
                if (editCity == null) break;
                char c = (char)(long)wp;
                if (c == 13) { string city = editCity.Trim(); editCity = null; if (city.Length > 0) App.World.SetCity(city); else { App.Cfg.City = ""; } }
                else if (c == 27) editCity = null;
                else if (c == 8) { if (editCity.Length > 0) editCity = editCity[..^1]; }
                else if (c >= 32 && editCity.Length < 28) editCity += c;
                return IntPtr.Zero;
            case N.WM_KEYDOWN: if ((long)wp == 27 && editCity == null) Hide(); break;
        }
        return N.DefWindowProcW(h, m, wp, lp);
    }
}
