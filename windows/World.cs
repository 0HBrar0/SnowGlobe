using System.Numerics;
using Vortice.Direct2D1;
using Vortice.Mathematics;

namespace SnowGlobe;

/// <summary>Snow resting on one surface: the top edge of a window or a taskbar.</summary>
public sealed class Drift
{
    public IntPtr Key; public bool IsBar;
    public float[] H = new float[0]; public int N;       // column heights, px
    public float X, Y;                                    // exact top-left of the edge this frame
    public float DrawX, DrawY;                            // with prediction
    public float Vx, Vy, Ax, Ay, U;                       // smoothed window motion and snow slide speed
    public float LastX, LastY, PVx, PVy; public bool HasLast;
    public int Width;
    public readonly List<(float a, float b)> Vis = new(); // visible parts, local px
    public int Seen; public float Mass; public float MaxH;
    public int Version = 1, GeoVersion; public int VisHash;
    public ID2D1PathGeometry Geo; public bool Moving;
    public bool Fresh;
    public bool Fast = true; public double GeoAt; public ID2D1GeometryRealization Fill, Stroke;
    public void Touch() { Version++; Fast = true; }
    public void TouchSlow() => Version++;      // slow changes (snowfall, melting): the shape is rebuilt a few times a second
    public void DropShape() { Fill?.Dispose(); Stroke?.Dispose(); Fill = Stroke = null; Geo?.Dispose(); Geo = null; }
}

public struct Lump { public float X, Y, Vx, Vy, M, R; public bool Powder; public float Life; }
public struct Puff { public float X, Y, Vx, Vy, R, Life, Max; }

public sealed partial class World
{
    public float S = 1;            // px per logical unit
    public int CW = 4;             // column width, px
    public float G;                // gravity, px/s²
    public RECT Area;
    public readonly Dictionary<IntPtr, Drift> Drifts = new();
    public readonly List<Drift> Order = new();   // drifts in z-order, top first
    public Lump[] Lumps = new Lump[2048]; public int LumpCount;
    public Puff[] Puffs = new Puff[2048]; public int PuffCount;
    public double Time; public int Frame;
    public Settings Cfg;
    public readonly Random Rng = new(1234);
    public bool AnyWindowMoving;
    public float CursorX, CursorY, CursorVx, CursorVy; bool hasCursor;
    public float Wind;             // current wind, px/s
    public float PredictFrames = 0f;
    public float SeedHeight; public bool Rigid;   // test switches
    public Action<string, float, float> Sound = (_, _, _) => { };   // name, volume, pan

    // flakes
    public int FlakeCount;
    public float[] Fx = new float[0], Fy, Fvy, Fex, Fey, Fsize, Fphase, Falpha; public byte[] Flayer;

    float R01() => (float)Rng.NextDouble();
    float RR(float a, float b) => a + (b - a) * R01();
    public static float Hash(int i, int k)
    {
        uint h = (uint)(i * 374761393 + k * 668265263);
        h = (h ^ (h >> 13)) * 1274126177;
        return ((h ^ (h >> 16)) & 0xFFFFFF) / 16777216f;
    }

    public void Setup(Settings cfg)
    {
        Cfg = cfg;
        S = Desktop.Scale; CW = Math.Max(2, (int)MathF.Round(3 * S)); G = 1900 * S; Area = Desktop.Virtual;
        ResizeFlakes();
    }

    public int TargetFlakes()
    {
        if (Cfg.Weather != "snow" && WeatherKind != "snow") return WeatherCount();
        float area = (float)Area.W * Area.H / (S * S) / (1707f * 960f);
        int n = Cfg.Snowfall switch { 0 => 260, 1 => 620, _ => 1300 };
        if (BuryActive) n = 2600;
        else if (GlobeSwirl > 0) n += (int)(1500 * MathF.Min(1, GlobeSwirl / 1.2f));   // a shaken globe is full of snow
        return (int)(n * Math.Clamp(area, 0.5f, 4f));
    }

    public void ResizeFlakes()
    {
        int n = TargetFlakes();
        if (Fx.Length < n)
        {
            int cap = n + 256;
            Array.Resize(ref Fx, cap); Array.Resize(ref Fy, cap); Array.Resize(ref Fvy, cap); Array.Resize(ref Fex, cap);
            Array.Resize(ref Fey, cap); Array.Resize(ref Fsize, cap); Array.Resize(ref Fphase, cap); Array.Resize(ref Falpha, cap);
            Array.Resize(ref Flayer, cap);
        }
        for (int i = FlakeCount; i < n; i++) SpawnFlake(i, true);
        FlakeCount = n;
    }

    void SpawnFlake(int i, bool anywhere)
    {
        float r = R01();
        byte layer = (byte)(r < 0.42f ? 0 : r < 0.76f ? 1 : 2);
        Flayer[i] = layer;
        Fx[i] = RR(Area.L - 60 * S, Area.R + 60 * S);
        Fy[i] = anywhere ? RR(Area.T, Area.B) : Area.T - RR(4, 60) * S;
        Fex[i] = Fey[i] = 0; Fphase[i] = RR(0, 6.28f);
        InitParticle(i, layer);
    }

    // ------------------------------------------------------------------ drifts
    Drift GetDrift(IntPtr key, bool bar)
    {
        if (!Drifts.TryGetValue(key, out var d)) { d = new Drift { Key = key, IsBar = bar, Fresh = true }; Drifts[key] = d; }
        return d;
    }

    void SyncDrifts(float dt)
    {
        Order.Clear();
        AnyWindowMoving = false;
        for (int i = 0; i < Desktop.WinCount; i++)
        {
            ref WinInfo w = ref Desktop.Wins[i];
            var mon = Desktop.MonitorAt(w.Rc.L + w.Rc.W / 2, w.Rc.T + 8);
            if (mon == null || mon.Fullscreen) continue;
            if (w.Rc.T <= mon.Rc.T + 2 || w.Rc.W < 120 * S) continue;     // maximised or tiny
            var d = GetDrift(w.Hwnd, false);
            Place(d, w.Rc.L, w.Rc.T, w.Rc.W, dt, 24 * S);
            Order.Add(d);
        }
        foreach (var b in Desktop.Bars)
        {
            if (b.Rc.W < b.Rc.H) continue;                                 // vertical taskbar: no ledge
            var d = GetDrift(b.Hwnd, true);
            Place(d, b.Rc.L, b.Rc.T, b.Rc.W, dt, BuryActive ? 4000 * S : 34 * S);
            Order.Add(d);
        }
        // windows that went away: their snow drops
        if (Drifts.Count != Order.Count)
        {
            List<IntPtr> dead = null;
            foreach (var kv in Drifts) if (kv.Value.Seen != Frame) (dead ??= new()).Add(kv.Key);
            if (dead != null) foreach (var k in dead)
            {
                var d = Drifts[k];
                Detach(d, 0, d.N, 0, 0, 0.4f);
                d.DropShape();
                Attached.RemoveAll(o => o.On == d);
                Drifts.Remove(k);
            }
        }
    }

    void Place(Drift d, int x, int y, int width, float dt, float maxH)
    {
        d.Seen = Frame; d.MaxH = maxH;
        int n = Math.Max(1, width / CW);
        if (n != d.N)
        {
            var h = new float[n];
            Array.Copy(d.H, h, Math.Min(n, d.N));
            if (n < d.N) Detach(d, n, d.N, 0, 0, 0.3f);
            if (d.Fresh && SeedHeight > 0) Array.Fill(h, SeedHeight * S);
            d.Fresh = false;
            d.H = h; d.N = n; d.Touch();
        }
        d.Width = width;
        if (!d.HasLast) { d.LastX = x; d.LastY = y; d.HasLast = true; }
        float rvx = (x - d.LastX) / dt, rvy = (y - d.LastY) / dt;
        bool teleport = MathF.Abs(x - d.LastX) > 500 * S || MathF.Abs(y - d.LastY) > 500 * S;
        if (teleport) { rvx = rvy = 0; d.Vx = d.Vy = d.Ax = d.Ay = d.U = 0; }
        d.PVx = d.Vx; d.PVy = d.Vy;
        float kv = 1 - MathF.Exp(-dt / 0.035f), ka = 1 - MathF.Exp(-dt / 0.045f);
        float nvx = d.Vx + (rvx - d.Vx) * kv, nvy = d.Vy + (rvy - d.Vy) * kv;
        d.Ax += ((nvx - d.Vx) / dt - d.Ax) * ka;
        d.Ay += ((nvy - d.Vy) / dt - d.Ay) * ka;
        d.Vx = nvx; d.Vy = nvy;
        d.Moving = x != d.LastX || y != d.LastY || MathF.Abs(d.Vx) + MathF.Abs(d.Vy) > 2;
        if (d.Moving) AnyWindowMoving = true;
        d.LastX = x; d.LastY = y; d.X = x; d.Y = y;
        float p = d.Moving ? PredictFrames * dt : 0;
        d.DrawX = x + rvx * p; d.DrawY = y + rvy * p;
    }

    void ComputeVisibility()
    {
        // a part of an edge is hidden when a window above it in z-order covers the strip just over the edge
        for (int i = 0; i < Order.Count; i++)
        {
            var d = Order[i];
            d.Vis.Clear();
            d.Vis.Add((0, d.Width));
            int ey = (int)d.Y - 2;
            for (int j = 0; j < Desktop.WinCount; j++)
            {
                ref WinInfo w = ref Desktop.Wins[j];
                if (d.IsBar) break;                          // the taskbar is always on top: its snow shows over maximised windows too
                if (w.Hwnd == d.Key) break;
                if (ey < w.Rc.T || ey >= w.Rc.B) continue;
                Cut(d.Vis, w.Rc.L - d.X, w.Rc.R - d.X);
            }
            // off-screen parts
            var mon = Desktop.MonitorAt((int)d.X + d.Width / 2, Math.Max((int)d.Y, Area.T + 1));
            int hash = d.Vis.Count;
            foreach (var v in d.Vis) hash = hash * 31 + (int)v.a * 7 + (int)v.b;
            if (hash != d.VisHash) { d.VisHash = hash; d.Touch(); }
        }
    }

    static void Cut(List<(float a, float b)> list, float a, float b)
    {
        for (int i = list.Count - 1; i >= 0; i--)
        {
            var (x0, x1) = list[i];
            if (b <= x0 || a >= x1) continue;
            list.RemoveAt(i);
            if (a > x0 + 6) list.Insert(i, (x0, a));
            if (b < x1 - 6) list.Insert(i, (b, x1));
        }
    }

    static bool Visible(Drift d, float localX)
    {
        foreach (var (a, b) in d.Vis) if (localX >= a && localX < b) return true;
        return false;
    }

    /// <summary>Finds the snow surface under world point x. Returns the drift and the surface y.</summary>
    Drift SurfaceAt(float x, float yPrev, float yNow, out float surfY, out int col)
    {
        for (int i = 0; i < Order.Count; i++)
        {
            var d = Order[i];
            float lx = x - d.X;
            if (lx < 0 || lx >= d.N * CW) continue;
            if (yNow < d.Y - d.MaxH - 4 || yPrev > d.Y + 14 * S) continue;
            int c = (int)(lx / CW);
            float sy = d.Y - d.H[c];
            if (yNow >= sy && yPrev <= sy + 10 * S && Visible(d, lx)) { surfY = sy; col = c; return d; }
        }
        surfY = 0; col = 0; return null;
    }

    public void Deposit(Drift d, int col, float area, int spread = 1)
    {
        // area in px², spread over a few columns
        float total = 0;
        for (int k = -spread; k <= spread; k++) total += spread + 1 - Math.Abs(k);
        for (int k = -spread; k <= spread; k++)
        {
            int c = col + k;
            if (c < 0 || c >= d.N) continue;
            float room = 1 - d.H[c] / d.MaxH;
            if (room <= 0) continue;
            d.H[c] += area * (spread + 1 - Math.Abs(k)) / total / CW * MathF.Min(1, room * 3);
        }
        d.TouchSlow();
    }

    /// <summary>Turns columns [a,b) of a drift into loose lumps that keep the given velocity.</summary>
    public void Detach(Drift d, int a, int b, float vx, float vy, float scatter, float keep = 0)
    {
        a = Math.Max(0, a); b = Math.Min(d.N, b);
        int step = Math.Max(2, (int)(9 * S / CW));
        for (int i = a; i < b; i += step)
        {
            float m = 0, top = 0;
            int e = Math.Min(b, i + step);
            for (int j = i; j < e; j++)
            {
                float take = d.H[j] * (1 - keep);
                m += take * CW; top = MathF.Max(top, d.H[j]); d.H[j] -= take;
            }
            if (m < 3 * S * S) continue;
            float lx = (i + (e - i) * 0.5f) * CW;
            if (!Visible(d, lx)) continue;
            int parts = m > 260 * S * S ? 3 : m > 90 * S * S ? 2 : 1;
            for (int p = 0; p < parts; p++)
                AddLump(d.X + lx + RR(-3, 3) * S, d.Y - top * RR(0.3f, 0.9f), vx + RR(-1, 1) * scatter * 160 * S,
                    vy - RR(0, 1) * scatter * 220 * S, m / parts);
        }
        d.Touch();
    }

    public void AddLump(float x, float y, float vx, float vy, float m, bool powder = false)
    {
        if (LumpCount == Lumps.Length) Array.Resize(ref Lumps, LumpCount * 2);
        float r = Math.Clamp(MathF.Sqrt(m / 3.14f) * 0.9f, 1.6f * S, 9 * S);
        Lumps[LumpCount++] = new Lump { X = x, Y = y, Vx = vx, Vy = vy, M = m, R = r, Powder = powder, Life = 0 };
    }

    public void AddPuff(float x, float y, float vx, float vy, float r, float life)
    {
        if (PuffCount == Puffs.Length) Array.Resize(ref Puffs, PuffCount * 2);
        Puffs[PuffCount++] = new Puff { X = x, Y = y, Vx = vx, Vy = vy, R = r, Life = life, Max = life };
    }

    void DriftPhysics(float dt)
    {
        float mu = 0.42f;
        foreach (var d in Order)
        {
            float mass = 0;
            for (int i = 0; i < d.N; i++) mass += d.H[i];
            d.Mass = mass * CW;
            if (d.Mass < 1) { d.U = 0; continue; }

            if (!d.IsBar && !Rigid)
            {
                // yanked down faster than gravity, or thrown upward and stopped: the snow leaves the window
                if (d.Ay > 1.15f * G)
                {
                    Detach(d, 0, d.N, d.PVx, d.PVy, 0.25f);
                    Sound("whump", 0.5f, Pan(d.X + d.Width / 2f));
                    continue;
                }
                // a violent shake breaks the whole drift loose
                if (MathF.Abs(d.Ax) > 9f * G)
                {
                    Detach(d, 0, d.N, d.PVx * 0.9f, d.PVy - 60 * S, 0.9f);
                    Sound("whump", 0.7f, Pan(d.X + d.Width / 2f));
                    d.U = 0;
                    continue;
                }
                // inertia: the snow lags behind a window that accelerates sideways
                float push = -d.Ax;
                if (d.U == 0 && MathF.Abs(push) <= mu * G) { }
                else
                {
                    d.U += push * dt;
                    float fr = mu * G * dt;
                    d.U = MathF.Abs(d.U) <= fr && MathF.Abs(push) <= mu * G ? 0 : d.U - MathF.Sign(d.U) * fr;
                    d.U = Math.Clamp(d.U, -2600 * S, 2600 * S);
                }
                if (d.U != 0) Slide(d, d.U * dt);
            }
            Relax(d, dt);
        }
    }

    float[] tmp = new float[0];
    void Slide(Drift d, float shiftPx)
    {
        if (tmp.Length < d.N) tmp = new float[d.N + 64];
        Array.Clear(tmp, 0, d.N);
        float s = shiftPx / CW, left = 0, right = 0;
        int whole = (int)MathF.Floor(s); float frac = s - whole;
        for (int i = 0; i < d.N; i++)
        {
            float h = d.H[i];
            if (h <= 0) continue;
            int j = i + whole;
            if (j < 0) left += h * (1 - frac); else if (j >= d.N) right += h * (1 - frac); else tmp[j] += h * (1 - frac);
            j++;
            if (j < 0) left += h * frac; else if (j >= d.N) right += h * frac; else tmp[j] += h * frac;
        }
        Array.Copy(tmp, d.H, d.N);
        float vx = d.Vx + d.U * 0.75f;
        if (left > 0.5f && Visible(d, 1)) Spill(d.X - 2 * S, d.Y, vx, d.Vy, left * CW);
        if (right > 0.5f && Visible(d, d.Width - 2)) Spill(d.X + d.Width + 2 * S, d.Y, vx, d.Vy, right * CW);
        d.Touch();
    }

    void Spill(float x, float y, float vx, float vy, float m)
    {
        while (m > 0)
        {
            float part = MathF.Min(m, RR(20, 110) * S * S);
            AddLump(x + RR(-2, 2) * S, y - RR(0, 8) * S, vx + RR(-40, 40) * S, vy - RR(0, 50) * S, part, part < 30 * S * S);
            m -= part;
        }
    }

    void Relax(Drift d, float dt)
    {
        // powder cannot hold a steep face: it avalanches to its neighbour, and off the ends of the ledge
        float maxStep = 0.72f * CW, rate = MathF.Min(0.5f, dt * 24f);
        bool changed = false, big = false;
        float[] h = d.H; int n = d.N;
        for (int pass = 0; pass < 4; pass++)
        {
            for (int k = 0; k < n - 1; k++)
            {
                int i = (pass & 1) == 0 ? k : n - 2 - k;
                float diff = h[i] - h[i + 1];
                if (diff > maxStep) { float m = (diff - maxStep) * rate; h[i] -= m; h[i + 1] += m; changed = true; if (diff > 4 * maxStep) big = true; }
                else if (diff < -maxStep) { float m = (-diff - maxStep) * rate; h[i] += m; h[i + 1] -= m; changed = true; if (diff < -4 * maxStep) big = true; }
            }
        }
        if (!d.IsBar)
        {
            float edge = 0.8f * CW;
            if (h[0] > edge) { float m = (h[0] - edge) * rate; h[0] -= m; EdgeDust(d, d.X - S, m); changed = true; }
            if (h[n - 1] > edge) { float m = (h[n - 1] - edge) * rate; h[n - 1] -= m; EdgeDust(d, d.X + d.Width + S, m); changed = true; }
        }
        if (big) d.Touch(); else if (changed) d.TouchSlow();
    }

    float dust;
    void EdgeDust(Drift d, float x, float colHeight)
    {
        dust += colHeight * CW;
        if (dust > 10 * S * S)
        {
            if (Visible(d, x < d.X ? 1 : d.Width - 2)) AddLump(x, d.Y - 2 * S, d.Vx + RR(-12, 12) * S, d.Vy, dust, true);
            dust = 0;
        }
    }

    public float Pan(float x) => Math.Clamp((x - Area.L) / Math.Max(1, Area.W) * 2 - 1, -1, 1);

    // ------------------------------------------------------------------ loose snow
    double lastThump;
    void LumpPhysics(float dt)
    {
        for (int i = LumpCount - 1; i >= 0; i--)
        {
            ref Lump l = ref Lumps[i];
            float py = l.Y;
            float drag = l.Powder ? 2.2f : 0.35f;
            l.Vx += (Wind * (l.Powder ? 0.8f : 0.15f) - l.Vx) * MathF.Min(1, drag * dt);
            l.Vy += G * (l.Powder ? 0.35f : 1f) * dt;
            if (l.Powder && l.Vy > 240 * S) l.Vy = 240 * S;
            l.X += l.Vx * dt; l.Y += l.Vy * dt; l.Life += dt;
            bool gone = l.Y > Area.B + 40 || l.X < Area.L - 200 || l.X > Area.R + 200;
            if (!gone && l.Vy > 0)
            {
                var d = SurfaceAt(l.X, py - 2, l.Y + l.R * 0.5f, out float sy, out int col);
                if (d != null)
                {
                    Deposit(d, col, l.M, Math.Max(2, (int)(l.R * 1.7f / CW))); d.Touch();
                    if (!l.Powder)
                    {
                        int n = Math.Clamp((int)(l.M / (26 * S * S)) + 2, 2, 7);
                        float sp = MathF.Min(260 * S, l.Vy * 0.28f);
                        for (int k = 0; k < n; k++)
                            AddPuff(l.X + RR(-1, 1) * l.R, sy - RR(0, 3) * S, RR(-1, 1) * sp + d.Vx, -RR(0.15f, 0.8f) * sp + d.Vy, RR(2.5f, 5.5f) * S, RR(0.35f, 0.75f));
                        if (l.M > 60 * S * S && Time - lastThump > 0.07)
                        {
                            lastThump = Time;
                            Sound("thump", Math.Clamp(l.M / (500 * S * S), 0.12f, 0.6f), Pan(l.X));
                        }
                    }
                    gone = true;
                }
            }
            if (gone) Lumps[i] = Lumps[--LumpCount];
        }
        for (int i = PuffCount - 1; i >= 0; i--)
        {
            ref Puff p = ref Puffs[i];
            p.Life -= dt;
            if (p.Life <= 0) { Puffs[i] = Puffs[--PuffCount]; continue; }
            p.Vx *= MathF.Exp(-3.5f * dt); p.Vy = p.Vy * MathF.Exp(-3.5f * dt) + 120 * S * dt;
            p.X += (p.Vx + Wind * 0.3f) * dt; p.Y += p.Vy * dt; p.R += 9 * S * dt;
        }
    }

    // ------------------------------------------------------------------ flakes
    double gustUntil, nextGust = 6; float gust;
    void UpdateWind(float dt)
    {
        float w = Cfg.Wind;
        if (Time > nextGust) { gustUntil = Time + RR(1.5f, 4f); nextGust = gustUntil + RR(5, 16) / (0.4f + w); gustDir = R01() < 0.75f ? 1 : -1; }
        float target = Time < gustUntil ? 1 : 0;
        gust += (target - gust) * MathF.Min(1, dt * 1.6f);
        float slow = MathF.Sin((float)Time * 0.21f) * 0.5f + MathF.Sin((float)Time * 0.063f + 1.7f) * 0.5f;
        Wind = S * (w * (55 + 45 * slow) + gust * gustDir * (40 + 260 * w)) + GlobeWind;
    }
    float gustDir = 1;

    void FlakePhysics(float dt)
    {
        float t = (float)Time;
        float cr = 120 * S, cr2 = cr * cr;
        bool stir = hasCursor && (MathF.Abs(CursorVx) + MathF.Abs(CursorVy)) > 60 * S;
        float decay = MathF.Exp(-1.6f * dt);
        float left = Area.L - 70 * S, right = Area.R + 70 * S, span = right - left;
        float depA = 7.5f * S * S * DepositScale;
        for (int i = 0; i < FlakeCount; i++)
        {
            byte layer = Flayer[i];
            float depth = layer == 2 ? 1f : layer == 1 ? 0.7f : 0.45f;
            float py = Fy[i];
            ParticleMove(i, layer, depth, t, dt);
            if (stir && layer > 0)
            {
                float dx = Fx[i] - CursorX, dy = Fy[i] - CursorY, q = dx * dx + dy * dy;
                if (q < cr2)
                {
                    float f = (1 - q / cr2); f *= f * depth;
                    Fex[i] += (CursorVx * 0.9f - dy * 2.2f * MathF.Sign(CursorVx + 0.01f)) * f * dt * 7f;
                    Fey[i] += (CursorVy * 0.9f + dx * 2.2f * MathF.Sign(CursorVx + 0.01f)) * f * dt * 7f;
                }
            }
            if (GlobeSwirl > 0) GlobeForce(i, dt);
            Fex[i] *= decay; Fey[i] *= decay;
            if (Fx[i] < left) Fx[i] += span; else if (Fx[i] > right) Fx[i] -= span;
            if (Fy[i] > Area.B + 10) { RespawnTop(i); continue; }
            if (Fy[i] < Area.T - 200 * S) Fy[i] = Area.T - 200 * S;
            if (layer == 2 && Lands && Fy[i] > py)
            {
                var d = SurfaceAt(Fx[i], py, Fy[i], out _, out int col);
                if (d != null)
                {
                    if (Melts(Fx[i], Fy[i])) { RespawnTop(i); continue; }
                    Deposit(d, col, depA * Fsize[i] / (3 * S));
                    RespawnTop(i);
                }
            }
        }
    }

    void RespawnTop(int i)
    {
        Fy[i] = Area.T - RR(4, 70) * S;
        Fx[i] = RR(Area.L - 60 * S, Area.R + 60 * S);
        Fex[i] = Fey[i] = 0;
    }

    // ------------------------------------------------------------------ cursor play
    float lastCx, lastCy; public double CursorStill;
    // test only: a scripted cursor, so play can be checked without touching the real mouse
    public List<(double t, float x, float y, bool key)> FakePath; public double FakeStart; public bool FakeKey;
    POINT FakePoint(POINT real)
    {
        double t = Time - FakeStart; var path = FakePath;
        if (t >= path[^1].t) { FakePath = null; FakeKey = false; return real; }
        int i = 0; while (i < path.Count - 2 && path[i + 1].t <= t) i++;
        var a = path[i]; var b = path[i + 1];
        float k = (float)Math.Clamp((t - a.t) / Math.Max(1e-3, b.t - a.t), 0, 1);
        FakeKey = a.key;
        return new POINT { X = (int)(a.x + (b.x - a.x) * k), Y = (int)(a.y + (b.y - a.y) * k) };
    }
    void UpdateCursor(float dt)
    {
        N.GetCursorPos(out POINT p);
        if (FakePath != null) p = FakePoint(p);
        if (!hasCursor) { lastCx = p.X; lastCy = p.Y; hasCursor = true; }
        float vx = (p.X - lastCx) / dt, vy = (p.Y - lastCy) / dt;
        CursorVx += (vx - CursorVx) * 0.5f; CursorVy += (vy - CursorVy) * 0.5f;
        float px = lastCx, py = lastCy;
        lastCx = p.X; lastCy = p.Y; CursorX = p.X; CursorY = p.Y;
        if (p.X != px || p.Y != py) { Plough(px, py, p.X, p.Y, vx, vy); CursorStill = 0; } else CursorStill += dt;
        DetectShake(vx, dt);
    }

    /// <summary>The cursor is a small ball that snow cannot occupy: moving it through a drift pushes, scoops or flicks the snow.</summary>
    void Plough(float x0, float y0, float x1, float y1, float vx, float vy)
    {
        float R = 12 * S;
        float speed = MathF.Sqrt(vx * vx + vy * vy);
        foreach (var d in Order)
        {
            if (d.Mass < 2) continue;
            if (y1 + R < d.Y - d.MaxH - 2 || y1 - R > d.Y + 4 * S) continue;
            float lx = x1 - d.X;
            if (lx < -R || lx > d.Width + R) continue;
            if (SnowballTick(d, x1, y1, vx, vy)) continue;
            int c0 = Math.Max(0, (int)((lx - R) / CW)), c1 = Math.Min(d.N - 1, (int)((lx + R) / CW));
            float moved = 0;
            for (int c = c0; c <= c1; c++)
            {
                float dx = (c + 0.5f) * CW - lx;
                float half = MathF.Sqrt(MathF.Max(0, R * R - dx * dx));
                float ballBottom = y1 + half, ballTop = y1 - half;
                float top = d.Y - d.H[c];
                if (ballBottom <= top || ballTop >= d.Y) continue;        // ball not in the snow here
                float allowed = MathF.Max(0, d.Y - ballBottom);           // snow may remain under the ball
                float take = d.H[c] - allowed;
                if (take <= 0.2f) continue;
                d.H[c] = allowed; moved += take * CW;
            }
            if (moved <= 0) continue;
            d.Touch();
            int dir = vx > 0 ? 1 : -1;
            if (speed > 850 * S || vy < -420 * S)
            {
                // flick or scoop: the snow flies with the cursor
                float m = moved;
                while (m > 0)
                {
                    float part = MathF.Min(m, RR(14, 60) * S * S);
                    AddLump(x1 + RR(-0.5f, 0.5f) * R, MathF.Min(y1, d.Y - 2 * S), vx * RR(0.45f, 0.8f), vy * RR(0.4f, 0.75f) - RR(40, 200) * S, part, part < 22 * S * S);
                    m -= part;
                }
                if (Time - lastThump > 0.12) { lastThump = Time; Sound("swish", Math.Clamp(moved / (900 * S * S), 0.08f, 0.35f), Pan(x1)); }
            }
            else if (MathF.Abs(vx) > MathF.Abs(vy) * 0.5f)
            {
                // plough: pile it up just ahead of the cursor
                int tc = (int)((lx + dir * (R + CW * 1.5f)) / CW);
                if (tc < 0 || tc >= d.N) Spill(tc < 0 ? d.X - 2 * S : d.X + d.Width + 2 * S, d.Y, vx * 0.5f, 0, moved);
                else { d.H[tc] += moved * 0.6f / CW; int t2 = Math.Clamp(tc + dir, 0, d.N - 1); d.H[t2] += moved * 0.4f / CW; }
                if (Time - lastThump > 0.25 && moved > 30 * S * S) { lastThump = Time; Sound("crunch", 0.16f, Pan(x1)); }
            }
            else
            {
                // pressed straight down: squeezed out to both sides
                int a = (int)((lx - R - CW) / CW), b = (int)((lx + R + CW) / CW);
                if (a >= 0) d.H[a] += moved * 0.5f / CW;
                if (b < d.N) d.H[b] += moved * 0.5f / CW;
            }
        }
    }

    // ------------------------------------------------------------------ frame
    public void Step(float dt)
    {
        Frame++; Time += dt;
        if (TargetFlakes() != FlakeCount) { if (TargetFlakes() < FlakeCount) FlakeCount = TargetFlakes(); else ResizeFlakes(); }
        UpdateWind(dt);
        SyncDrifts(dt);
        ComputeVisibility();
        UpdateCursor(dt);
        DriftPhysics(dt);
        FlakePhysics(dt);
        LumpPhysics(dt);
        FeatureStep(dt);
    }
}
