using System.Numerics;
using Vortice;
using Vortice.Direct2D1;
using Vortice.Mathematics;

namespace SnowGlobe;

/// <summary>Small soft shapes kept in one bitmap so thousands can be drawn in a single call.</summary>
public static class Atlas
{
    public static ID2D1Bitmap1 Bmp;
    public static readonly RawRect Dot64 = new(0, 0, 64, 64), Dot32 = new(64, 0, 96, 32), Dot16 = new(96, 0, 112, 16),
        Dot8 = new(112, 0, 120, 8), Star = new(96, 16, 128, 48), Streak = new(64, 32, 72, 64), Glow = new(0, 64, 64, 128),
        Hard = new(64, 64, 128, 128);
    const int W = 128, Hh = 128;

    public static void Build()
    {
        var px = new uint[W * Hh];
        void Put(int x, int y, float a, float r = 1, float g = 1, float b = 1)
        {
            a = Math.Clamp(a, 0, 1);
            uint A = (uint)(a * 255 + 0.5f), R = (uint)(r * a * 255 + 0.5f), G = (uint)(g * a * 255 + 0.5f), B = (uint)(b * a * 255 + 0.5f);
            px[y * W + x] = (A << 24) | (R << 16) | (G << 8) | B;
        }
        void Dot(RawRect rc, float core, float pow)
        {
            int n = rc.Right - rc.Left; float c = (n - 1) / 2f;
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float d = MathF.Sqrt((x - c) * (x - c) + (y - c) * (y - c)) / (n / 2f);
                    float a = d <= core ? 1 : MathF.Pow(Math.Clamp(1 - (d - core) / (1 - core), 0, 1), pow);
                    Put(rc.Left + x, rc.Top + y, a);
                }
        }
        Dot(Dot64, 0.3f, 1.6f); Dot(Dot32, 0.3f, 1.6f); Dot(Dot16, 0.3f, 1.5f); Dot(Dot8, 0.35f, 1.3f);
        Dot(Glow, 0.0f, 2.4f); Dot(Hard, 0.82f, 1.0f);
        // four-point glint
        for (int y = 0; y < 32; y++)
            for (int x = 0; x < 32; x++)
            {
                float dx = MathF.Abs(x - 15.5f) / 16f, dy = MathF.Abs(y - 15.5f) / 16f;
                float a = MathF.Max(0, 1 - dx * 1.05f) * MathF.Exp(-dy * 16) + MathF.Max(0, 1 - dy * 1.05f) * MathF.Exp(-dx * 16)
                    + MathF.Exp(-(dx * dx + dy * dy) * 60);
                Put(Star.Left + x, Star.Top + y, a);
            }
        // rain streak
        for (int y = 0; y < 32; y++)
            for (int x = 0; x < 8; x++)
            {
                float dx = MathF.Abs(x - 3.5f) / 4f;
                Put(Streak.Left + x, Streak.Top + y, MathF.Max(0, 1 - dx * 1.6f) * (y / 31f) * (y / 31f));
            }
        Bmp = Gfx.BitmapFromPixels(W, Hh, px);
    }

    public static RawRect DotFor(float sizePx) => sizePx < 7 ? Dot8 : sizePx < 14 ? Dot16 : sizePx < 28 ? Dot32 : Dot64;
}

public sealed partial class World
{
    // sprite lists for this frame: [0,SplitA) behind the drifts, [SplitA,SplitB) crest powder, [SplitB,Count) in front
    public RawRectF[] SDst = new RawRectF[8192]; public RawRect[] SSrc = new RawRect[8192]; public Color4[] SCol = new Color4[8192];
    public int SCount, SplitA, SplitB;

    public void Sprite(float x, float y, float half, in RawRect src, float r, float g, float b, float a)
    {
        if (SCount == SDst.Length)
        {
            Array.Resize(ref SDst, SCount * 2); Array.Resize(ref SSrc, SCount * 2); Array.Resize(ref SCol, SCount * 2);
        }
        SDst[SCount] = new RawRectF(x - half, y - half, x + half, y + half);
        SSrc[SCount] = src; SCol[SCount] = new Color4(r, g, b, a); SCount++;
    }
    public void SpriteRect(float l, float t, float rgt, float btm, in RawRect src, float r, float g, float b, float a)
    {
        if (SCount == SDst.Length)
        {
            Array.Resize(ref SDst, SCount * 2); Array.Resize(ref SSrc, SCount * 2); Array.Resize(ref SCol, SCount * 2);
        }
        SDst[SCount] = new RawRectF(l, t, rgt, btm); SSrc[SCount] = src; SCol[SCount] = new Color4(r, g, b, a); SCount++;
    }

    public void BuildFrame()
    {
        SCount = 0;
        for (int i = 0; i < FlakeCount; i++) if (Flayer[i] < 2) DrawParticle(i);
        BackSprites();
        SplitA = SCount;
        float t = (float)Time;
        foreach (var d in Order)
        {
            if (d.Mass < 2) continue;
            BuildGeo(d);
            foreach (var (a, b) in d.Vis)
            {
                int c0 = Math.Max(0, (int)MathF.Ceiling(a / CW)), c1 = Math.Min(d.N - 1, (int)(b / CW) - 1);
                for (int c = c0; c <= c1; c++)
                {
                    float h = d.H[c];
                    if (h < 1.3f) continue;
                    float hx = Hash(c, 11), x = d.DrawX + (c + 0.5f) * CW + (hx - 0.5f) * CW;
                    float r = (1.9f + 1.5f * Hash(c, 5)) * S * MathF.Min(1, h / (3 * S));
                    Sprite(x, d.DrawY - Smooth(d, c) + r * 0.25f, r, Atlas.Dot16, 1, 1, 1, 0.5f);
                    if (Hash(c, 7) > 0.93f && h > 3 * S)
                    {
                        float tw = MathF.Sin(t * (1.4f + hx) + hx * 50);
                        if (tw > 0.72f)
                            Sprite(x, d.DrawY - h * (0.25f + 0.6f * Hash(c, 9)), 3.2f * S, Atlas.Star, 1, 1, 1, (tw - 0.72f) * 3.2f);
                    }
                }
            }
        }
        SplitB = SCount;
        for (int i = 0; i < FlakeCount; i++) if (Flayer[i] == 2) DrawParticle(i);
        for (int i = 0; i < LumpCount; i++)
        {
            ref Lump l = ref Lumps[i];
            float a = l.Powder ? 0.55f : 0.96f;
            Sprite(l.X, l.Y, l.R * 1.25f, Atlas.DotFor(l.R * 2.5f), 1, 1, 1, a);
            if (!l.Powder) Sprite(l.X - l.Vx * 0.012f, l.Y - l.Vy * 0.012f, l.R * 0.9f, Atlas.Dot16, 1, 1, 1, 0.5f);
        }
        for (int i = 0; i < PuffCount; i++)
        {
            ref Puff p = ref Puffs[i];
            float k = p.Life / p.Max;
            Sprite(p.X, p.Y, p.R, Atlas.Dot32, 1, 1, 1, 0.42f * k);
        }
        FrontSprites();
    }

    float Smooth(Drift d, int c)
    {
        // a soft crest: average of five columns, plus slow rolling bumps and a little fine grain
        float[] h = d.H; int n = d.N;
        float h0 = h[c], l1 = c > 0 ? h[c - 1] : h0, r1 = c < n - 1 ? h[c + 1] : h0, l2 = c > 1 ? h[c - 2] : l1, r2 = c < n - 2 ? h[c + 2] : r1;
        float s = (l2 + 2 * l1 + 3 * h0 + 2 * r1 + r2) / 9f;
        float k = MathF.Min(1, s / (4 * S));
        float roll = MathF.Sin(c * 0.37f + d.Width * 0.01f) * 0.9f + MathF.Sin(c * 0.113f + 1.7f) * 1.3f;
        return s + (roll + (Hash(c, 3) - 0.5f) * 1.0f) * S * k;
    }

    readonly List<Vector2> pts = new();
    void BuildGeo(Drift d)
    {
        if (d.GeoVersion == d.Version && d.Geo != null) return;
        if (!d.Fast && d.Geo != null && Time - d.GeoAt < 0.2) return;
        d.Fast = false; d.GeoAt = Time;
        d.GeoVersion = d.Version;
        d.DropShape();
        var geo = Gfx.D2DFactory.CreatePathGeometry();
        using (var sink = geo.Open())
        {
            foreach (var (a, b) in d.Vis)
            {
                int c0 = Math.Max(0, (int)(a / CW)), c1 = Math.Min(d.N - 1, (int)MathF.Ceiling(b / CW) - 1);
                if (c1 <= c0) continue;
                pts.Clear();
                float peak = 0;
                pts.Add(new Vector2(a, -Smooth(d, c0)));
                for (int c = c0; c <= c1; c++)
                {
                    float x = (c + 0.5f) * CW;
                    if (x <= a || x >= b) continue;
                    float h = Smooth(d, c); peak = MathF.Max(peak, h);
                    pts.Add(new Vector2(x, -h));
                }
                pts.Add(new Vector2(b, -Smooth(d, c1)));
                pts.Add(new Vector2(b, 1));
                if (peak < 0.8f) continue;
                sink.BeginFigure(new Vector2(a, 1), FigureBegin.Filled);
                sink.AddLines(pts.ToArray());
                sink.EndFigure(FigureEnd.Closed);
            }
            sink.Close();
        }
        d.Geo = geo;
    }
}

/// <summary>One click-through window per monitor that the snow is drawn into.</summary>
public sealed class Overlay
{
    public Mon Mon; public IntPtr Hwnd; public Layer Layer; public bool Shown = true;
    ID2D1SpriteBatch batch;
    ID2D1SolidColorBrush shadow, outline, white, testGreen;
    ID2D1LinearGradientBrush body;
    public ID2D1DeviceContext DC => Layer.DC;

    public Overlay(Mon m)
    {
        Mon = m;
        Hwnd = N.CreateWindowExW(
            N.WS_EX_NOREDIRECTIONBITMAP | N.WS_EX_LAYERED | N.WS_EX_TRANSPARENT | N.WS_EX_TOOLWINDOW | N.WS_EX_TOPMOST | N.WS_EX_NOACTIVATE,
            "SnowGlobeOverlay", "SnowGlobe", N.WS_POPUP, m.Rc.L, m.Rc.T, m.Rc.W, m.Rc.H, IntPtr.Zero, IntPtr.Zero, App.Instance, IntPtr.Zero);
        Layer = new Layer(Hwnd, m.Rc.W, m.Rc.H, true);
        var dc = Layer.DC;
        float s = Desktop.Scale;
        shadow = dc.CreateSolidColorBrush(new Color4(0.02f, 0.05f, 0.12f, 0.13f));
        outline = dc.CreateSolidColorBrush(new Color4(0.42f, 0.55f, 0.76f, 0.42f));
        white = dc.CreateSolidColorBrush(new Color4(1, 1, 1, 1));
        using var stops = dc.CreateGradientStopCollection(new[]
        {
            new GradientStop { Position = 0f, Color = new Color4(0.80f, 0.87f, 0.97f, 1) },
            new GradientStop { Position = 0.45f, Color = new Color4(0.93f, 0.96f, 1f, 1) },
            new GradientStop { Position = 1f, Color = new Color4(1, 1, 1, 1) },
        });
        body = dc.CreateLinearGradientBrush(new LinearGradientBrushProperties { StartPoint = new Vector2(0, 1), EndPoint = new Vector2(0, -20 * s) }, stops);
        if (App.Flag("--test-color")) testGreen = dc.CreateSolidColorBrush(new Color4(0, 1, 0, 1));
        batch = Layer.DC3.CreateSpriteBatch();
        N.ShowWindow(Hwnd, N.SW_SHOWNOACTIVATE);
    }

    public void SetShown(bool on)
    {
        if (on == Shown) return;
        Shown = on;
        N.SetWindowPos(Hwnd, N.HWND_TOPMOST, 0, 0, 0, 0,
            N.SWP_NOMOVE | N.SWP_NOSIZE | N.SWP_NOACTIVATE | N.SWP_ASYNCWINDOWPOS | (on ? N.SWP_SHOWWINDOW : N.SWP_HIDEWINDOW));
    }

    public void KeepOnTop() =>
        N.SetWindowPos(Hwnd, N.HWND_TOPMOST, 0, 0, 0, 0, N.SWP_NOMOVE | N.SWP_NOSIZE | N.SWP_NOACTIVATE | N.SWP_ASYNCWINDOWPOS);

    public void Draw(World w, int interval)
    {
        var dc = Layer.DC;
        float ox = -Mon.Rc.L, oy = -Mon.Rc.T, s = w.S;
        dc.BeginDraw();
        dc.Clear(new Color4(0, 0, 0, 0));
        dc.Transform = Matrix3x2.CreateTranslation(ox, oy);
        w.DrawUnder(this);

        batch.Clear();
        if (w.SCount > 0) batch.AddSprites((uint)w.SCount, w.SDst, w.SSrc, w.SCol, null, 16, 16, 16, 0);
        dc.AntialiasMode = AntialiasMode.Aliased;
        if (w.SplitA > 0) Layer.DC3.DrawSpriteBatch(batch, 0, (uint)w.SplitA, Atlas.Bmp, BitmapInterpolationMode.Linear, SpriteOptions.None);

        dc.AntialiasMode = AntialiasMode.PerPrimitive;
        foreach (var d in w.Order)
        {
            if (d.Geo == null || d.Mass < 2) continue;
            float x = d.DrawX + ox, y = d.DrawY + oy;
            if (x > Mon.Rc.W || x + d.Width < 0 || y < -4 || y - d.MaxH > Mon.Rc.H + 400) continue;
            var dc3 = Layer.DC3;
            d.Fill ??= dc3.CreateFilledGeometryRealization(d.Geo, 0.25f);
            dc.Transform = Matrix3x2.CreateTranslation(x, y + 2.6f * s);
            dc3.DrawGeometryRealization(d.Fill, shadow);
            dc.Transform = Matrix3x2.CreateTranslation(x, y + 1.2f * s);
            dc3.DrawGeometryRealization(d.Fill, shadow);
            dc.Transform = Matrix3x2.CreateTranslation(x, y);
            if (testGreen != null) { dc3.DrawGeometryRealization(d.Fill, testGreen); continue; }
            dc3.DrawGeometryRealization(d.Fill, body);
            d.Stroke ??= dc3.CreateStrokedGeometryRealization(d.Geo, 0.25f, 1f, null);
            dc3.DrawGeometryRealization(d.Stroke, outline);
        }
        dc.Transform = Matrix3x2.CreateTranslation(ox, oy);
        w.DrawMiddle(this);

        dc.AntialiasMode = AntialiasMode.Aliased;
        if (w.SCount > w.SplitA)
            Layer.DC3.DrawSpriteBatch(batch, (uint)w.SplitA, (uint)(w.SCount - w.SplitA), Atlas.Bmp, BitmapInterpolationMode.Linear, SpriteOptions.None);
        dc.AntialiasMode = AntialiasMode.PerPrimitive;
        w.DrawOver(this);
        dc.Transform = Matrix3x2.Identity;
        dc.EndDraw();
        Layer.Present(interval);
    }

    // ---- small helpers for the features
    ID2D1SolidColorBrush tint, panelFill, panelEdge, labelRed, labelGreen;
    Vortice.DirectWrite.IDWriteTextFormat labelFont;
    readonly Dictionary<ID2D1Bitmap, ID2D1BitmapBrush> texBrushes = new();

    public void Flash(float a)
    {
        tint ??= DC.CreateSolidColorBrush(new Color4(1, 1, 1, 1));
        tint.Color = new Color4(0.9f, 0.93f, 1, 1); tint.Opacity = a;
        DC.FillRectangle(new Rect(Mon.Rc.L, Mon.Rc.T, Mon.Rc.W, Mon.Rc.H), tint);
    }

    public void Streak(float x0, float y0, float x1, float y1, float a, float width)
    {
        tint ??= DC.CreateSolidColorBrush(new Color4(1, 1, 1, 1));
        tint.Color = new Color4(1, 1, 1, 1);
        for (int i = 0; i < 4; i++)
        {
            float k0 = i / 4f, k1 = (i + 1) / 4f;
            tint.Opacity = a * (1 - k0) * (1 - k0);
            DC.DrawLine(new Vector2(x0 + (x1 - x0) * k0, y0 + (y1 - y0) * k0), new Vector2(x0 + (x1 - x0) * k1, y0 + (y1 - y0) * k1), tint, width * (1 - k0 * 0.7f));
        }
    }

    public void FillPanel(Rect r)
    {
        panelFill ??= DC.CreateSolidColorBrush(new Color4(0.23f, 0.12f, 0.06f, 0.93f));
        panelEdge ??= DC.CreateSolidColorBrush(new Color4(1f, 0.95f, 0.87f, 0.9f));
        float rad = 14 * Desktop.Scale;
        var rr = new RoundedRectangle { Rect = new System.Drawing.RectangleF(r.X, r.Y, r.Width, r.Height), RadiusX = rad, RadiusY = rad };
        DC.FillRoundedRectangle(rr, panelFill); DC.DrawRoundedRectangle(rr, panelEdge, 2 * Desktop.Scale);
    }

    public void Label(string text, Rect r, bool green)
    {
        labelRed ??= DC.CreateSolidColorBrush(new Color4(0.72f, 0.13f, 0.12f, 1));
        labelGreen ??= DC.CreateSolidColorBrush(new Color4(0.13f, 0.42f, 0.22f, 1));
        tint ??= DC.CreateSolidColorBrush(new Color4(1, 1, 1, 1));
        if (labelFont == null)
        {
            labelFont = Gfx.Text("Fredoka", 14 * Desktop.Scale, 600);
            labelFont.TextAlignment = Vortice.DirectWrite.TextAlignment.Center; labelFont.ParagraphAlignment = Vortice.DirectWrite.ParagraphAlignment.Center;
        }
        float rad = r.Height / 2;
        DC.FillRoundedRectangle(new RoundedRectangle { Rect = new System.Drawing.RectangleF(r.X, r.Y, r.Width, r.Height), RadiusX = rad, RadiusY = rad }, green ? labelGreen : labelRed);
        tint.Color = new Color4(1, 1, 1, 1); tint.Opacity = 1;
        DC.DrawText(text, labelFont, r, tint);
    }

    /// <summary>Fills a rectangle with a tiled picture, visible only where the mask bitmap is opaque.</summary>
    public void DrawMasked(ID2D1Bitmap tex, ID2D1Bitmap mask, Rect r, float opacity)
    {
        if (!texBrushes.TryGetValue(tex, out var b))
            texBrushes[tex] = b = DC.CreateBitmapBrush(tex, new BitmapBrushProperties { ExtendModeX = ExtendMode.Mirror, ExtendModeY = ExtendMode.Mirror, InterpolationMode = BitmapInterpolationMode.Linear });
        float k = 512f * Desktop.Scale / tex.PixelSize.Width;
        b.Transform = Matrix3x2.CreateScale(k) * Matrix3x2.CreateTranslation(r.X, r.Y);
        b.Opacity = opacity;
        var aa = DC.AntialiasMode; DC.AntialiasMode = AntialiasMode.Aliased;
        DC.FillOpacityMask(mask, b, OpacityMaskContent.Graphics, r, null);
        DC.AntialiasMode = aa;
    }

    public void DrawEmpty()
    {
        Layer.DC.BeginDraw(); Layer.DC.Clear(new Color4(0, 0, 0, 0)); Layer.DC.EndDraw(); Layer.Present(1);
    }
}
