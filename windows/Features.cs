using System.Collections.Concurrent;
using System.Numerics;
using System.Text.Json;
using Vortice.Direct2D1;
using Vortice.Mathematics;

namespace SnowGlobe;

/// <summary>Things that sit on a drift and ride with it (snowballs, snowmen, presents).</summary>
public sealed class Thing
{
    public string Kind; public Drift On; public float LocalX; public float Age; public int Style;
    public readonly List<float> Balls = new();      // radii, bottom first
    public bool Rolling, Opening; public float OpenT; public string Gift;
}

public sealed partial class World
{
    public readonly List<Thing> Attached = new();
    public string WeatherKind = "snow";
    public bool BuryActive;
    public bool Lands => WeatherKind == "snow";
    public float DepositScale = 1;
    public float GlobeWind, GlobeSwirl;
    public string CityNow = "", CityNote;
    readonly ConcurrentQueue<string> commands = new();
    public void Do(string cmd) => commands.Enqueue(cmd);
    Mon Primary => Desktop.Monitors[0];
    Drift Bar => Order.Find(d => d.IsBar);

    // =========================================================== weather particles
    int WeatherCount()
    {
        float area = Math.Clamp((float)Area.W * Area.H / (S * S) / (1707f * 960f), 0.5f, 4f);
        return (int)(area * WeatherKind switch { "rain" => 520, "storm" => 900, "leaves" => 70, "petals" => 110, "fireflies" => 60, "meteors" => 90, "mist" => 46, _ => 600 });
    }

    void InitParticle(int i, byte layer)
    {
        switch (WeatherKind)
        {
            case "rain": case "storm":
                Fsize[i] = RR(9, 17) * S * (0.5f + layer * 0.25f); Fvy[i] = RR(900, 1350) * S * (0.6f + layer * 0.2f); Falpha[i] = 0.34f + layer * 0.2f; return;
            case "leaves": Fsize[i] = RR(13, 22) * S; Fvy[i] = RR(45, 95) * S; Falpha[i] = 1; Flayer[i] = (byte)Rng.Next(3); return;
            case "petals": Fsize[i] = RR(6, 11) * S; Fvy[i] = RR(35, 75) * S; Falpha[i] = 0.95f; return;
            case "fireflies": Fsize[i] = RR(5, 10) * S; Fvy[i] = 0; Falpha[i] = 1; Fy[i] = RR(Area.T + Area.H * 0.25f, Area.B); return;
            case "meteors": Fsize[i] = RR(0.8f, 1.8f) * S; Fvy[i] = 0; Falpha[i] = RR(0.2f, 0.8f); Fy[i] = RR(Area.T, Area.T + Area.H * 0.7f); return;
            case "mist": Fsize[i] = RR(170, 380) * S; Fvy[i] = 0; Falpha[i] = RR(0.03f, 0.075f); Fy[i] = RR(Area.T + Area.H * 0.35f, Area.B); return;
        }
        switch (layer)
        {
            case 2: Fsize[i] = RR(2.3f, 4.3f) * S; Fvy[i] = RR(70, 125) * S; Falpha[i] = 0.95f; break;
            case 1: Fsize[i] = RR(1.5f, 2.7f) * S; Fvy[i] = RR(45, 78) * S; Falpha[i] = 0.7f; break;
            default: Fsize[i] = RR(1.0f, 1.8f) * S; Fvy[i] = RR(26, 46) * S; Falpha[i] = 0.42f; break;
        }
    }

    void ParticleMove(int i, byte layer, float depth, float t, float dt)
    {
        float ph = Fphase[i];
        switch (WeatherKind)
        {
            case "rain": case "storm":
                Fx[i] += (Wind * 1.4f + Fex[i]) * dt; Fy[i] += Fvy[i] * dt; return;
            case "leaves": case "petals":
                float sway = MathF.Sin(ph + t * 1.3f);
                Fx[i] += (Wind * 1.1f + sway * 70 * S + Fex[i]) * dt;
                Fy[i] += (Fvy[i] * (0.65f + 0.5f * MathF.Abs(MathF.Cos(ph + t * 1.3f))) + Fey[i]) * dt; return;
            case "fireflies":
                Fx[i] += (MathF.Sin(ph * 3 + t * 0.7f) * 28 * S + Fex[i]) * dt; Fy[i] += (MathF.Cos(ph * 5 + t * 0.53f) * 20 * S + Fey[i]) * dt;
                if (Fy[i] > Area.B - 4) Fy[i] = Area.B - 4;
                return;
            case "meteors": return;
            case "mist": Fx[i] += (10 * S + Wind * 0.25f) * dt * (0.4f + (i & 3) * 0.3f); return;
        }
        float flutter = MathF.Sin(ph + t * (0.9f + (i & 7) * 0.12f)) * 20 * S * depth;
        Fx[i] += (Wind * depth + flutter + Fex[i]) * dt;
        Fy[i] += (Fvy[i] * (1 + 0.16f * MathF.Sin(t * 1.3f + ph * 2)) + Fey[i]) * dt;
    }

    void DrawParticle(int i)
    {
        float sz = Fsize[i], x = Fx[i], y = Fy[i], t = (float)Time;
        switch (WeatherKind)
        {
            case "rain": case "storm":
                SpriteRect(x - 1.4f * S, y - sz * 2.4f, x + 1.4f * S, y, Atlas.Streak, 0.8f, 0.9f, 1, Falpha[i]); return;
            case "leaves": case "petals": return;                       // drawn as rotated pictures in DrawOver
            case "fireflies":
                float p = MathF.Pow(0.5f + 0.5f * MathF.Sin(t * (1.2f + (i % 5) * 0.3f) + Fphase[i] * 4), 3);
                Sprite(x, y, sz * 2.4f, Atlas.Glow, 0.85f, 1f, 0.35f, 0.5f * p); Sprite(x, y, sz * 0.32f, Atlas.Dot16, 1, 1, 0.75f, p); return;
            case "meteors":
                float tw = 0.55f + 0.45f * MathF.Sin(t * (0.8f + (i % 7) * 0.2f) + Fphase[i] * 9);
                Sprite(x, y, sz * 2.8f, Atlas.Star, 1, 1, 1, Falpha[i] * tw); return;
            case "mist": Sprite(x, y, sz, Atlas.Glow, 0.92f, 0.95f, 1, Falpha[i]); return;
        }
        Sprite(x, y, sz * 0.8f, Atlas.DotFor(sz * 1.6f), 1, 1, 1, Falpha[i]);
    }

    // shooting stars and lightning
    struct Meteor { public float X, Y, Vx, Vy, Life, Max; }
    readonly List<Meteor> meteors = new(); double nextMeteor = 2, nextBolt = 6; float flash;

    void WeatherStep(float dt)
    {
        string want = App.Cfg.Weather == "city" ? cityKind : App.Cfg.Weather;
        if (BuryActive) want = "snow";
        if (want != WeatherKind) { WeatherKind = want; FlakeCount = 0; ResizeFlakes(); meteors.Clear(); }
        Sound2.Loop("rain", WeatherKind is "rain" or "storm" ? 0.22f : 0);
        Sound2.Loop("wind", WeatherKind == "snow" && Cfg.Wind > 0.75f ? (Cfg.Wind - 0.75f) * 0.5f : 0);
        if (WeatherKind == "meteors")
        {
            if (Time > nextMeteor)
            {
                nextMeteor = Time + RR(1.5f, 6);
                float a = RR(0.35f, 0.75f), sp = RR(900, 1500) * S;
                meteors.Add(new Meteor { X = RR(Area.L, Area.R), Y = Area.T + RR(0, Area.H * 0.35f), Vx = MathF.Cos(a) * sp * (R01() < 0.5f ? -1 : 1), Vy = MathF.Sin(a) * sp, Life = RR(0.6f, 1.1f) });
            }
            for (int i = meteors.Count - 1; i >= 0; i--)
            {
                var m = meteors[i]; if (m.Max == 0) m.Max = m.Life;
                m.X += m.Vx * dt; m.Y += m.Vy * dt; m.Life -= dt;
                if (m.Life <= 0) meteors.RemoveAt(i); else meteors[i] = m;
            }
        }
        if (WeatherKind == "storm" && Time > nextBolt) { nextBolt = Time + RR(7, 20); flash = 1; Sound("thunder", 0.5f, RR(-0.6f, 0.6f)); }
        flash = MathF.Max(0, flash - dt * 2.8f);
        // snow does not last in other weather
        if (WeatherKind != "snow" && (Frame & 3) == 0)
        {
            float melt = (WeatherKind is "rain" or "storm" ? 5f : 1.2f) * S * dt * 4;
            foreach (var d in Order) { if (d.Mass < 1) continue; for (int c = 0; c < d.N; c++) if (d.H[c] > 0) d.H[c] = MathF.Max(0, d.H[c] - melt); d.TouchSlow(); }
        }
        CityStep();
    }

    // ---- weather that follows a city (open-meteo.com, no key, no account)
    string cityKind = "snow"; double cityCheckAt; bool cityBusy;
    static readonly HttpClient http = new() { Timeout = TimeSpan.FromSeconds(10) };

    public void SetCity(string name)
    {
        CityNote = "Looking it up...";
        Task.Run(async () =>
        {
            try
            {
                string url = "https://geocoding-api.open-meteo.com/v1/search?count=1&name=" + Uri.EscapeDataString(name);
                using var doc = JsonDocument.Parse(await http.GetStringAsync(url));
                if (!doc.RootElement.TryGetProperty("results", out var res) || res.GetArrayLength() == 0) { CityNote = "Could not find that city"; return; }
                var r = res[0];
                Cfg.City = r.GetProperty("name").GetString(); Cfg.CityLat = r.GetProperty("latitude").GetDouble(); Cfg.CityLon = r.GetProperty("longitude").GetDouble();
                Cfg.Weather = "city"; CityNote = null; cityCheckAt = 0; Cfg.Save();
            }
            catch { CityNote = "No internet connection"; }
        });
    }

    void CityStep()
    {
        if (Cfg.Weather != "city" || Cfg.City == "" || cityBusy || Time < cityCheckAt) return;
        cityBusy = true; cityCheckAt = Time + 1800;
        Task.Run(async () =>
        {
            try
            {
                var inv = System.Globalization.CultureInfo.InvariantCulture;
                string url = $"https://api.open-meteo.com/v1/forecast?latitude={Cfg.CityLat.ToString(inv)}&longitude={Cfg.CityLon.ToString(inv)}&current=weather_code,temperature_2m,is_day";
                using var doc = JsonDocument.Parse(await http.GetStringAsync(url));
                var cur = doc.RootElement.GetProperty("current");
                int code = cur.GetProperty("weather_code").GetInt32(); double temp = cur.GetProperty("temperature_2m").GetDouble(); bool day = cur.GetProperty("is_day").GetInt32() == 1;
                string k = code is >= 71 and <= 77 or 85 or 86 ? "snow" : code >= 95 ? "storm" : code is >= 51 and <= 67 or >= 80 and <= 82 ? "rain"
                    : code is 45 or 48 ? "mist" : !day && code <= 1 ? (temp >= 18 ? "fireflies" : "meteors") : temp <= 2 ? "snow" : temp <= 14 ? "leaves" : "petals";
                cityKind = k; CityNow = $"{k}, {temp:F0}°C";
            }
            catch { cityCheckAt = Time + 120; CityNow = "offline"; }
            cityBusy = false;
        });
    }

    // =========================================================== snow globe shake
    double globeCooldown; int reversals; double reversalWindow; float lastDir;
    void StartGlobe()
    {
        if (Time < globeCooldown) return;
        globeCooldown = Time + 3.5; GlobeSwirl = 2.6f;
        Sound("globe", 0.8f, 0);
        float cx = Area.L + Area.W / 2f;
        foreach (var d in Order)
        {
            float mid = d.X + d.Width / 2f;
            Detach(d, 0, d.N, (cx - mid) * 0.5f + RR(-250, 250) * S, -RR(380, 820) * S, 1.6f);
            PopThings(d);
        }
    }

    void GlobeForce(int i, float dt)
    {
        float cx = Area.L + Area.W / 2f, cy = Area.T + Area.H / 2f;
        float dx = Fx[i] - cx, dy = Fy[i] - cy, len = MathF.Sqrt(dx * dx + dy * dy) + 1;
        float a = 330 * S * MathF.Min(1, GlobeSwirl) * (0.5f + MathF.Min(1, len / (Area.H * 0.5f)));
        Fex[i] += (-dy / len * a - dx / len * a * 0.3f) * dt * 3.2f;
        Fey[i] += (dx / len * a - dy / len * a * 0.3f - a * 0.08f) * dt * 3.2f;
    }

    void DetectShake(float vx, float dt)
    {
        if (N.KeyDown(1)) { reversals = 0; return; }           // dragging something: not a globe shake
        float dir = MathF.Abs(vx) > 1400 * S ? MathF.Sign(vx) : 0;
        if (dir != 0 && dir != lastDir)
        {
            if (Time > reversalWindow) { reversals = 0; reversalWindow = Time + 0.9; }
            lastDir = dir; reversals++;
            if (reversals >= 6) { reversals = 0; StartGlobe(); }
        }
    }

    // =========================================================== snowballs and snowmen
    Thing rolling; double lastRollSound;
    int SnowKey => Cfg.SnowballKey == "Ctrl" ? 0x11 : Cfg.SnowballKey == "Alt" ? 0x12 : 0x10;

    bool SnowHeld => FakeKey || N.KeyDown(SnowKey);

    bool SnowballTick(Drift d, float x, float y, float vx, float vy)
    {
        if (!SnowHeld) return false;
        float lx = x - d.X;
        if (lx < 0 || lx > d.Width || !Visible(d, lx)) return true;
        if (rolling == null)
        {
            rolling = new Thing { Kind = "ball", On = d, LocalX = lx, Rolling = true };
            rolling.Balls.Add(5 * S);
            Attached.Add(rolling);
        }
        if (rolling.On != d) return true;
        rolling.LocalX = lx;
        float r = rolling.Balls[0];
        int c0 = Math.Max(0, (int)((lx - r) / CW)), c1 = Math.Min(d.N - 1, (int)((lx + r) / CW));
        float got = 0;
        for (int c = c0; c <= c1; c++) { float take = d.H[c] * 0.55f; d.H[c] -= take; got += take * CW; }
        if (got > 0)
        {
            d.Touch();
            rolling.Balls[0] = MathF.Min(27 * S, MathF.Sqrt(r * r + got / 3.14f * 1.6f));
            if (Time - lastRollSound > 0.22) { lastRollSound = Time; Sound("crunch", 0.2f, Pan(x)); }
        }
        return true;
    }

    void SnowballStep(float dt)
    {
        if (rolling != null && !SnowHeld)
        {
            var b = rolling; rolling = null; b.Rolling = false;
            Thing under = null;
            foreach (var o in Attached)
                if (o != b && o.On == b.On && o.Kind is "ball" && MathF.Abs(o.LocalX - b.LocalX) < o.Balls[0] * 1.3f) { under = o; break; }
            if (b.Balls[0] < 7 * S) { Attached.Remove(b); return; }
            if (under != null && under.Balls.Count < 3)
            {
                Attached.Remove(b);
                under.Balls.Add(MathF.Min(b.Balls[0], under.Balls[^1] * 0.8f));
                if (under.Balls.Count == 3)
                {
                    under.Kind = "snowman"; under.Age = 0;
                    Sound("snowman", 0.8f, Pan(under.On.X + under.LocalX));
                    for (int i = 0; i < 14; i++) AddPuff(under.On.X + under.LocalX + RR(-30, 30) * S, under.On.Y - RR(10, 90) * S, RR(-60, 60) * S, -RR(20, 120) * S, RR(3, 6) * S, RR(0.5f, 1.1f));
                }
                else Sound("pop", 0.6f, Pan(under.On.X + under.LocalX));
            }
            else Sound("pop", 0.5f, Pan(b.On.X + b.LocalX));
        }
        foreach (var o in Attached) o.Age += dt;
    }

    /// <summary>Everything standing on a drift tumbles off with the snow.</summary>
    public void PopThings(Drift d)
    {
        for (int i = Attached.Count - 1; i >= 0; i--)
        {
            var o = Attached[i];
            if (o.On != d || o.Kind == "present") continue;
            float x = d.X + o.LocalX, y = d.Y;
            foreach (float r in o.Balls)
            {
                for (int k = 0; k < 5; k++) AddLump(x + RR(-1, 1) * r, y - r + RR(-1, 1) * r, d.PVx + RR(-200, 200) * S, d.PVy - RR(50, 400) * S, r * r * 0.9f);
                y -= r * 1.7f;
            }
            if (o == rolling) rolling = null;
            Attached.RemoveAt(i);
        }
    }

    float ThingBaseY(Thing o) => o.On.DrawY - o.On.H[Math.Clamp((int)(o.LocalX / CW), 0, o.On.N - 1)] * 0.45f;

    // =========================================================== Santa and presents
    bool santaOn; float santaX, santaY, santaDropX; bool santaDropped; double nextSanta = 400;
    struct Falling { public float X, Y, Vx, Vy, Rot; public int Style; }
    readonly List<Falling> falling = new();
    static readonly string[] gifts = { "orn_bauble_red", "orn_bauble_gold", "orn_bauble_blue", "orn_candycane", "orn_bell", "orn_gingerbread", "orn_star", "orn_minigift" };
    struct Floaty { public float X, Y, Age; public string Img; }
    readonly List<Floaty> floaties = new();
    bool wasDown; double lastClick;

    void StartSanta()
    {
        if (santaOn) return;
        santaOn = true; santaDropped = false; santaX = Area.L - 320 * S; santaY = Primary.Rc.T + Primary.Rc.H * 0.16f;
        float under = santaY + 150 * S;
        var targets = Order.FindAll(d => !d.IsBar && d.Vis.Count > 0 && d.Width > 200 * S && d.Y > under);
        if (targets.Count == 0) targets = Order.FindAll(d => d.Vis.Count > 0 && d.Y > under);
        if (targets.Count > 0)
        {
            var d = targets[Rng.Next(targets.Count)]; var v = d.Vis[Rng.Next(d.Vis.Count)];
            santaDropX = d.X + RR(v.a + 20 * S, MathF.Max(v.a + 21 * S, v.b - 20 * S));
        }
        else santaDropX = Area.L + Area.W * 0.5f;
        Sound2.Loop("santa", 0.5f);
    }

    void SantaStep(float dt)
    {
        if (Cfg.SantaVisits && Time > nextSanta) { nextSanta = Time + RR(900, 1800); StartSanta(); }
        if (santaOn)
        {
            santaX += 430 * S * dt;
            if (!santaDropped && santaX + 60 * S >= santaDropX)
            {
                santaDropped = true;
                falling.Add(new Falling { X = santaDropX, Y = santaY + 50 * S + MathF.Sin(santaX * 0.004f) * 26 * S, Vx = 60 * S, Vy = 0, Style = Rng.Next(3) });
            }
            if (santaX > Area.R + 340 * S) { santaOn = false; Sound2.Loop("santa", 0); }
        }
        for (int i = falling.Count - 1; i >= 0; i--)
        {
            var f = falling[i]; float py = f.Y;
            f.Vy += G * 0.45f * dt; f.Vx *= MathF.Exp(-1.2f * dt); f.X += f.Vx * dt; f.Y += f.Vy * dt; f.Rot = MathF.Sin((float)Time * 6) * 0.2f;
            var d = SurfaceAt(f.X, py - 4, f.Y + 14 * S, out float sy, out _);
            if (d != null)
            {
                Attached.Add(new Thing { Kind = "present", On = d, LocalX = f.X - d.X, Style = f.Style });
                Sound("present_drop", 0.7f, Pan(f.X));
                for (int k = 0; k < 6; k++) AddPuff(f.X + RR(-12, 12) * S, sy, RR(-90, 90) * S, -RR(20, 110) * S, RR(3, 6) * S, RR(0.4f, 0.8f));
                falling.RemoveAt(i);
            }
            else if (f.Y > Area.B + 60) falling.RemoveAt(i);
            else falling[i] = f;
        }
        // click a present to open it (the click still reaches whatever is under it)
        bool down = N.KeyDown(1);
        if (down && !wasDown)
        {
            foreach (var o in Attached)
            {
                if (o.Kind != "present" || o.Opening) continue;
                float x = o.On.X + o.LocalX, y = ThingBaseY(o), half = 22 * S;
                if (MathF.Abs(CursorX - x) < half && CursorY > y - half * 2.1f && CursorY < y + 4 * S)
                {
                    o.Opening = true; o.OpenT = 0; o.Gift = gifts[Rng.Next(gifts.Length)];
                    Sound("present_open", 0.8f, Pan(x)); Cfg.PresentsOpened++;
                    floaties.Add(new Floaty { X = x, Y = y - half, Img = o.Gift });
                    break;
                }
            }
            if (frostOn && Time - lastClick < 0.42) Thaw();
            lastClick = Time;
        }
        wasDown = down;
        for (int i = Attached.Count - 1; i >= 0; i--)
        {
            var o = Attached[i];
            if (!o.Opening) continue;
            o.OpenT += dt;
            if (o.OpenT < 0.6f && (Frame & 1) == 0) AddPuff(o.On.X + o.LocalX + RR(-14, 14) * S, ThingBaseY(o) - RR(10, 40) * S, RR(-120, 120) * S, -RR(60, 260) * S, RR(2, 4) * S, RR(0.4f, 0.9f));
            if (o.OpenT > 2.4f) Attached.RemoveAt(i);
        }
        for (int i = floaties.Count - 1; i >= 0; i--)
        {
            var f = floaties[i]; f.Age += dt; f.Y -= 46 * S * dt * MathF.Max(0, 1 - f.Age * 0.45f);
            if (f.Age > 2.6f) floaties.RemoveAt(i); else floaties[i] = f;
        }
    }

    // =========================================================== plough, bury
    bool ploughOn; float ploughX, ploughScale = 1; double buryStart; bool buryDig;

    void StartPlough(float scale)
    {
        var bar = Bar; if (bar == null || ploughOn) return;
        ploughOn = true; ploughScale = scale; ploughX = bar.X - 130 * S * scale;
        Sound2.Loop("plough", 0.4f);
    }

    void PloughStep(float dt)
    {
        var bar = Bar;
        if (ploughOn && bar != null)
        {
            ploughX += (ploughScale > 1 ? 520 : 250) * S * dt;
            float blade = ploughX + 112 * S * ploughScale - bar.X;
            int c1 = Math.Clamp((int)(blade / CW), 0, bar.N), c0 = Math.Max(0, c1 - Math.Max(3, (int)(40 * S / CW)));
            float m = 0;
            for (int c = c0; c < c1; c++) { m += bar.H[c] * CW; bar.H[c] = 0; }
            if (m > 0)
            {
                bar.Touch();
                int n = Math.Clamp((int)(m / (120 * S * S)), 1, ploughScale > 1 ? 14 : 5);
                for (int k = 0; k < n; k++)
                    AddLump(bar.X + blade + RR(0, 14) * S, bar.Y - RR(4, 40) * S * ploughScale, RR(250, 700) * S, -RR(300, 900) * S * (ploughScale > 1 ? 1.4f : 1), MathF.Min(m / n, 420 * S * S), R01() < 0.3f);
            }
            if (ploughX > bar.X + bar.Width + 40 * S)
            {
                ploughOn = false; Sound2.Loop("plough", 0);
                if (buryDig) { buryDig = false; BuryActive = false; DepositScale = 1; for (int c = 0; c < bar.N; c++) bar.H[c] = MathF.Min(bar.H[c], 3 * S); bar.Touch(); }
            }
        }
        if (BuryActive && !buryDig && bar != null)
        {
            float min = float.MaxValue;
            for (int c = 0; c < bar.N; c += 8) min = MathF.Min(min, bar.H[c]);
            float full = bar.Y - Area.T + 30 * S;
            // snowfall alone would take minutes: the pile also rises on its own, unevenly, like a filling globe
            float rise = full / 13f * dt;
            for (int c = 0; c < bar.N; c++) bar.H[c] = MathF.Min(full, bar.H[c] + rise * (0.8f + 0.4f * MathF.Sin(c * 0.021f + (float)Time * 0.7f)));
            bar.Touch();
            if (min >= full - 2 || Time - buryStart > 22) { buryDig = true; StartPlough(4.2f); }
        }
    }

    // =========================================================== frozen screen
    bool frostOn; float frostGrow, frostFade = 1; float[] frost, scraped; const int FW = 320, FH = 180; uint[] frostPx; bool frostDirty;
    ID2D1Bitmap1 frostBmp; double lastScrape;

    static float Soft(float x, float y)
    {
        int xi = (int)MathF.Floor(x), yi = (int)MathF.Floor(y);
        float fx = x - xi, fy = y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
        float a = Hash(xi, yi), b = Hash(xi + 1, yi), c = Hash(xi, yi + 1), d = Hash(xi + 1, yi + 1);
        return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
    }

    void StartFreeze()
    {
        frost ??= new float[FW * FH]; scraped ??= new float[FW * FH]; frostPx ??= new uint[FW * FH];
        Array.Clear(frost); Array.Clear(scraped);
        frostOn = true; frostGrow = 0; frostFade = 1; frostDirty = true;
        Sound("freeze", 0.7f, 0);
    }
    void Thaw() { if (frostOn && frostFade == 1) { frostFade = 0.999f; Sound("thaw", 0.7f, 0); Sound2.Loop("scrape", 0); } }

    void FrostStep(float dt)
    {
        if (!frostOn) return;
        var m = Primary.Rc;
        if (frostFade < 1) { frostFade -= dt / 1.3f; if (frostFade <= 0) { frostOn = false; return; } }
        if (frostGrow < 1)
        {
            frostGrow = MathF.Min(1, frostGrow + dt / 2.6f);
            for (int y = 0; y < FH; y++)
                for (int x = 0; x < FW; x++)
                {
                    float ex = MathF.Min(x, FW - 1 - x) / (FW * 0.5f), ey = MathF.Min(y, FH - 1 - y) / (FH * 0.5f);
                    float edge = MathF.Min(ex, ey) + (Soft(x / 15f, y / 15f) - 0.5f) * 0.5f + (Soft(x / 5f + 40, y / 5f) - 0.5f) * 0.14f;
                    float want = Math.Clamp((frostGrow * 1.5f - edge) * 4, 0, 1) * (0.82f + 0.18f * Soft(x / 6f, y / 6f + 77));
                    int i = y * FW + x;
                    if (want > frost[i]) frost[i] = want;
                }
            frostDirty = true;
        }
        // the cursor scrapes it clear
        float speed = MathF.Abs(CursorVx) + MathF.Abs(CursorVy);
        if (speed > 20 * S && frostFade == 1 && m.Has((int)CursorX, (int)CursorY))
        {
            float fx = (CursorX - m.L) / m.W * FW, fy = (CursorY - m.T) / m.H * FH, r = 6.5f;
            bool any = false;
            for (int y = (int)(fy - r); y <= fy + r; y++)
                for (int x = (int)(fx - r); x <= fx + r; x++)
                {
                    if (x < 0 || y < 0 || x >= FW || y >= FH) continue;
                    float d = MathF.Sqrt((x - fx) * (x - fx) + (y - fy) * (y - fy));
                    if (d > r) continue;
                    int i = y * FW + x;
                    float k = 1 - d / r; k = MathF.Min(1, k * 2.2f);        // soft rim, clear middle
                    if (k > scraped[i]) { if (frost[i] > 0.05f) any = true; scraped[i] = k; }   // scraped: stays clear
                }
            if (any) { frostDirty = true; lastScrape = Time; if (R01() < 0.3f) AddPuff(CursorX, CursorY, RR(-40, 40) * S, RR(10, 80) * S, RR(2, 4) * S, 0.5f); }
        }
        Sound2.Loop("scrape", Time - lastScrape < 0.12 ? 0.3f : 0);
    }

    void DrawFrost(Overlay o)
    {
        if (!frostOn || o.Mon != Primary) return;
        if (frostDirty || frostBmp == null)
        {
            frostDirty = false;
            for (int i = 0; i < frost.Length; i++)
            {
                float a = frost[i] * (1 - scraped[i]) * 0.86f;
                uint A = (uint)(a * 255), R = (uint)(a * 226), G = (uint)(a * 240), B = (uint)(a * 255);
                frostPx[i] = (A << 24) | (R << 16) | (G << 8) | B;
            }
            unsafe
            {
                fixed (uint* p = frostPx)
                {
                    if (frostBmp == null) frostBmp = Gfx.BitmapFromPixels(FW, FH, frostPx);
                    else lock (Gfx.Lock) frostBmp.CopyFromMemory((IntPtr)p, FW * 4);
                }
            }
        }
        var rc = new Rect(o.Mon.Rc.L, o.Mon.Rc.T, o.Mon.Rc.W, o.Mon.Rc.H);
        o.DC.DrawBitmap(frostBmp, rc, frostFade, InterpolationMode.HighQualityCubic, null, null);
        var tex = Gfx.Bitmap("sprites/frost.png");
        if (tex != null) o.DrawMasked(tex, frostBmp, rc, frostFade * 0.85f);
    }

    // =========================================================== fireplace, fairy lights
    struct Flame { public float X, Y, Vx, Vy, Life, Max, R; public bool Ember; }
    readonly List<Flame> flames = new();
    float fireX, fireY, fireW, fireH; bool fireReady; float[] fireBox;
    static readonly (float r, float g, float b)[] lightCols = { (1, 0.25f, 0.15f), (1, 0.75f, 0.2f), (0.25f, 0.95f, 0.4f), (0.3f, 0.6f, 1f), (1, 0.45f, 0.85f) };

    void FireStep(float dt)
    {
        var bar = Bar;
        fireReady = Cfg.Fireplace && bar != null && !BuryActive;
        Sound2.Loop("fire", fireReady ? 0.32f : 0);
        if (!fireReady) { flames.Clear(); return; }
        if (fireBox == null)
        {
            fireBox = new[] { 0.3f, 0.42f, 0.4f, 0.4f };
            try
            {
                var bmp = Gfx.Bitmap("sprites/fireplace.png");
                var nums = System.Text.RegularExpressions.Regex.Matches(File.ReadAllText(Path.Combine(Gfx.AssetDir, "sprites", "fireplace_meta.txt")).Split("opening=")[^1], @"\d+(\.\d+)?");
                if (bmp != null && nums.Count >= 4)
                {
                    float pw = bmp.PixelSize.Width, ph = bmp.PixelSize.Height;
                    float P(int i) => float.Parse(nums[i].Value, System.Globalization.CultureInfo.InvariantCulture);
                    fireBox = new[] { P(0) / pw, P(1) / ph, P(2) / pw, P(3) / ph };
                }
            }
            catch { }
        }
        fireH = 190 * S; fireW = fireH * 600f / 520f;
        fireX = bar.X + bar.Width * 0.7f - fireW / 2; fireY = bar.Y - fireH + 2 * S;
        float ox = fireX + fireBox[0] * fireW, oy = fireY + fireBox[1] * fireH, ow = fireBox[2] * fireW, oh = fireBox[3] * fireH;
        for (int k = 0; k < 3; k++)
            flames.Add(new Flame { X = ox + ow * RR(0.18f, 0.82f), Y = oy + oh * RR(0.78f, 0.95f), Vx = RR(-10, 10) * S, Vy = -RR(60, 150) * S, Life = RR(0.35f, 0.75f), R = RR(9, 17) * S });
        if (R01() < dt * 5) flames.Add(new Flame { X = ox + ow * RR(0.2f, 0.8f), Y = oy + oh * 0.5f, Vx = RR(-40, 40) * S, Vy = -RR(120, 260) * S, Life = RR(0.8f, 1.6f), R = RR(1.2f, 2.2f) * S, Ember = true });
        for (int i = flames.Count - 1; i >= 0; i--)
        {
            var f = flames[i]; if (f.Max == 0) f.Max = f.Life;
            f.Life -= dt; f.X += (f.Vx + (f.Ember ? Wind * 0.3f : 0)) * dt; f.Y += f.Vy * dt;
            if (!f.Ember) { f.R *= MathF.Exp(-1.4f * dt); f.Vx += (ox + ow / 2 - f.X) * 3 * dt; }
            if (f.Life <= 0) flames.RemoveAt(i); else flames[i] = f;
        }
        // warmth: snow near the fire melts away
        float cx = fireX + fireW / 2, rad = 250 * S;
        if ((Frame & 1) == 0)
            foreach (var d in Order)
            {
                if (d.Mass < 1 || MathF.Abs(d.Y - (bar.Y - 60 * S)) > rad) continue;
                int c0 = Math.Max(0, (int)((cx - rad - d.X) / CW)), c1 = Math.Min(d.N - 1, (int)((cx + rad - d.X) / CW));
                for (int c = c0; c <= c1; c++)
                {
                    if (d.H[c] <= 0) continue;
                    float q = 1 - MathF.Abs(d.X + c * CW - cx) / rad;
                    d.H[c] = MathF.Max(0, d.H[c] - q * q * 16 * S * dt); d.TouchSlow();
                }
            }
    }

    bool Melts(float x, float y)
    {
        if (!fireReady) return false;
        float dx = x - (fireX + fireW / 2), dy = y - (fireY + fireH * 0.6f);
        return dx * dx + dy * dy < 200 * S * 200 * S;
    }

    double musicCheck;
    void LightsSprites()
    {
        if (Time > musicCheck) { musicCheck = Time + 1; bool want = Cfg.FairyLights && Cfg.LightsToMusic; App.OnMain(() => Audio.ListenToMusic(want)); }
        if (!Cfg.FairyLights) return;
        float t = (float)Time, beat = Cfg.LightsToMusic ? Math.Clamp(Audio.Beat, 0, 1) : 0, step = 30 * S;
        foreach (var d in Order)
        {
            if (d.IsBar) continue;
            int n = (int)(d.Width / step);
            float pad = (d.Width - (n - 1) * step) / 2;
            for (int i = 0; i < n; i++)
            {
                float lx = pad + i * step;
                if (!Visible(d, lx)) continue;
                float x = d.DrawX + lx, y = d.DrawY + 7 * S + MathF.Sin(i * 1.7f) * 1.5f * S;
                var c = lightCols[(i + (Cfg.LightsToMusic ? (int)(t * 2) : 0)) % lightCols.Length];
                float b = Cfg.LightsToMusic ? 0.25f + 0.75f * beat : 0.35f + 0.65f * MathF.Pow(0.5f + 0.5f * MathF.Sin(t * (0.9f + (i % 5) * 0.23f) + i * 2.4f), 2);
                Sprite(x, y, 15 * S, Atlas.Glow, c.r, c.g, c.b, 0.55f * b);
                Sprite(x, y, 4.2f * S, Atlas.Hard, c.r * 0.7f + 0.3f, c.g * 0.7f + 0.3f, c.b * 0.7f + 0.3f, 0.55f + 0.45f * b);
            }
        }
    }

    // =========================================================== tree on the wallpaper
    public bool Decorating; public string Holding; public RECT TreeRect, PaletteRect;
    static readonly string[] palette = { "orn_bauble_red", "orn_bauble_gold", "orn_bauble_blue", "orn_bauble_green", "orn_bauble_silver", "orn_star", "orn_candycane", "orn_bell", "orn_gingerbread", "orn_minigift" };
    readonly List<RECT> treeParts = new();

    void TreeStep()
    {
        if (!Cfg.Tree) { if (Decorating) EndDecorate(); return; }
        var m = Primary.Rc; var bar = Bar;
        float h = MathF.Min(430 * S, m.H * 0.5f), w = h * 900f / 1300f;
        int bottom = bar != null && bar.Y > m.T + m.H / 2 ? (int)bar.Y : m.B;
        TreeRect = new RECT { L = m.L + (int)(46 * S), T = bottom - (int)h, R = m.L + (int)(46 * S + w), B = bottom };
        PaletteRect = new RECT { L = TreeRect.R + (int)(14 * S), T = TreeRect.T + (int)(40 * S), R = TreeRect.R + (int)(14 * S + 128 * S), B = TreeRect.T + (int)(40 * S + 372 * S) };
        // the tree stands on the wallpaper: only the parts no window covers are drawn
        treeParts.Clear(); treeParts.Add(TreeRect);
        if (Decorating) return;
        for (int j = 0; j < Desktop.WinCount && treeParts.Count > 0; j++)
        {
            RECT c = Desktop.Wins[j].Rc;
            for (int i = treeParts.Count - 1; i >= 0; i--)
            {
                RECT r = treeParts[i];
                if (c.L >= r.R || c.R <= r.L || c.T >= r.B || c.B <= r.T) continue;
                treeParts.RemoveAt(i);
                if (c.T > r.T) treeParts.Add(new RECT { L = r.L, T = r.T, R = r.R, B = c.T });
                if (c.B < r.B) treeParts.Add(new RECT { L = r.L, T = c.B, R = r.R, B = r.B });
                int t = Math.Max(r.T, c.T), b = Math.Min(r.B, c.B);
                if (c.L > r.L) treeParts.Add(new RECT { L = r.L, T = t, R = c.L, B = b });
                if (c.R < r.R) treeParts.Add(new RECT { L = c.R, T = t, R = r.R, B = b });
            }
        }
    }

    void DrawTree(Overlay o)
    {
        if (!Cfg.Tree || o.Mon != Primary) return;
        var dc = o.DC; var tree = Gfx.Bitmap("sprites/tree.png");
        var tr = new Rect(TreeRect.L, TreeRect.T, TreeRect.W, TreeRect.H);
        foreach (var p in treeParts)
        {
            dc.PushAxisAlignedClip(new Vortice.RawRectF(p.L, p.T, p.R, p.B), AntialiasMode.Aliased);
            if (tree != null) dc.DrawBitmap(tree, tr, 1, InterpolationMode.HighQualityCubic, null, null);
            float os = 34 * S;
            lock (Cfg.Ornaments)
                foreach (var orn in Cfg.Ornaments)
                {
                    var b = Gfx.Bitmap("sprites/" + orn.Kind + ".png");
                    if (b == null) continue;
                    float k = orn.Kind == "orn_star" ? 1.5f : 1;
                    dc.DrawBitmap(b, new Rect(TreeRect.L + orn.X * TreeRect.W - os * k / 2, TreeRect.T + orn.Y * TreeRect.H - os * k * 0.56f, os * k, os * k * 1.125f), 1, InterpolationMode.HighQualityCubic, null, null);
                }
            dc.PopAxisAlignedClip();
        }
    }

    void DrawPalette(Overlay o)
    {
        if (!Decorating || o.Mon != Primary) return;
        var dc = o.DC; var pr = PaletteRect;
        o.FillPanel(new Rect(pr.L, pr.T, pr.W, pr.H));
        float cell = pr.W / 2f;
        for (int i = 0; i < palette.Length; i++)
        {
            var b = Gfx.Bitmap("sprites/" + palette[i] + ".png");
            float x = pr.L + (i % 2) * cell, y = pr.T + 8 * S + (i / 2) * cell * 0.98f, s = cell * 0.74f;
            if (b != null) dc.DrawBitmap(b, new Rect(x + (cell - s) / 2, y, s, s * 1.125f), Holding == palette[i] ? 0.45f : 1, InterpolationMode.HighQualityCubic, null, null);
        }
        o.Label("Done", new Rect(pr.L + 8 * S, pr.B - 40 * S, pr.W / 2f - 12 * S, 30 * S), true);
        o.Label("Clear", new Rect(pr.L + pr.W / 2f + 4 * S, pr.B - 40 * S, pr.W / 2f - 12 * S, 30 * S), false);
        if (Holding != null)
        {
            var b = Gfx.Bitmap("sprites/" + Holding + ".png"); float s = 36 * S;
            if (b != null) dc.DrawBitmap(b, new Rect(CursorX - s / 2, CursorY - s * 0.56f, s, s * 1.125f), 0.95f, InterpolationMode.HighQualityCubic, null, null);
        }
    }

    public void StartDecorate() { if (!Cfg.Tree) return; Decorating = true; Holding = null; TreeStep(); App.OnMain(() => HitWindow.Show(new RECT { L = TreeRect.L, T = TreeRect.T, R = PaletteRect.R, B = TreeRect.B })); }
    public void EndDecorate() { Decorating = false; Holding = null; App.OnMain(HitWindow.Hide); Cfg.Save(); }

    /// <summary>A click inside the decorating area (screen pixels). Runs on the main thread.</summary>
    public void DecorateClick(int x, int y)
    {
        var pr = PaletteRect;
        if (pr.Has(x, y))
        {
            if (y > pr.B - 44 * S) { if (x < pr.L + pr.W / 2) EndDecorate(); else { lock (Cfg.Ornaments) Cfg.Ornaments.Clear(); Audio.Play("pop", 0.5f); } return; }
            float cell = pr.W / 2f;
            int i = (int)((y - pr.T - 8 * S) / (cell * 0.98f)) * 2 + (x - pr.L > cell ? 1 : 0);
            if (i >= 0 && i < palette.Length) { Holding = palette[i]; Audio.Play("click", 0.6f); }
            return;
        }
        if (!TreeRect.Has(x, y)) return;
        float fx = (x - TreeRect.L) / (float)TreeRect.W, fy = (y - TreeRect.T) / (float)TreeRect.H;
        lock (Cfg.Ornaments)
        {
            if (Holding == null)
            {
                int hit = Cfg.Ornaments.FindLastIndex(o => MathF.Abs(o.X - fx) < 0.06f && MathF.Abs(o.Y - fy) < 0.05f);
                if (hit >= 0) { Holding = Cfg.Ornaments[hit].Kind; Cfg.Ornaments.RemoveAt(hit); Audio.Play("pop", 0.5f); }
                return;
            }
            if (Cfg.Ornaments.Count < 80) Cfg.Ornaments.Add(new Ornament { Kind = Holding, X = fx, Y = fy });
        }
        Audio.Play(Holding == "orn_star" ? "star" : "bauble", 0.7f);
        if (Holding == "orn_star") Holding = null;
    }

    // =========================================================== per frame
    void FeatureStep(float dt)
    {
        while (commands.TryDequeue(out string c))
        {
            switch (c)
            {
                case "globe": StartGlobe(); break;
                case "santa": StartSanta(); break;
                case "plough": StartPlough(1); break;
                case "open":      // test: opens the first present, as a click on it would
                    foreach (var o in Attached)
                        if (o.Kind == "present" && !o.Opening)
                        {
                            o.Opening = true; o.OpenT = 0; o.Gift = gifts[Rng.Next(gifts.Length)];
                            Sound("present_open", 0.8f, Pan(o.On.X + o.LocalX));
                            floaties.Add(new Floaty { X = o.On.X + o.LocalX, Y = ThingBaseY(o) - 22 * S, Img = o.Gift });
                            break;
                        }
                    break;
                case "bury": if (!BuryActive && Bar != null) { BuryActive = true; buryDig = false; buryStart = Time; Sound("bury", 0.7f, 0); } break;
                case "freeze": if (frostOn) Thaw(); else StartFreeze(); break;
                case "decorate": StartDecorate(); break;
                case "orn":                                              // test: hang a few ornaments
                    lock (Cfg.Ornaments)
                    {
                        Cfg.Ornaments.Add(new Ornament { Kind = "orn_star", X = 0.5f, Y = 0.07f });
                        for (int k = 0; k < 12; k++) { float fy = 0.22f + k * 0.055f; Cfg.Ornaments.Add(new Ornament { Kind = palette[k % palette.Length], X = 0.5f + (Hash(k, 5) - 0.5f) * fy * 0.75f, Y = fy }); }
                    }
                    break;
                case "roll":                                             // test: a scripted cursor rolls three balls into a snowman
                    {
                        var d = Order.Find(x => !x.IsBar && x.Vis.Count > 0);
                        if (d == null) break;
                        float y = d.Y - 5 * S, up = d.Y - 120 * S, W0 = d.Width;
                        var p = new List<(double, float, float, bool)>();
                        double t = 0;
                        foreach (var (from, to) in new[] { (0.30f, 0.52f), (0.74f, 0.52f), (0.08f, 0.52f) })
                        {
                            p.Add((t, d.X + W0 * from, up, false)); t += 0.3;
                            p.Add((t, d.X + W0 * from, y, true)); t += 1.3;
                            p.Add((t, d.X + W0 * to, y, true)); t += 0.15;
                            p.Add((t, d.X + W0 * to, y, false)); t += 0.35;
                            p.Add((t, d.X + W0 * to, up, false)); t += 0.2;
                        }
                        p.Add((t, d.X + W0 * 0.5f, up, false));
                        FakePath = p; FakeStart = Time;
                    }
                    break;
                case "scrape":                                           // test: a scripted cursor scrapes the frost
                    {
                        var m = Primary.Rc; var p = new List<(double, float, float, bool)>();
                        for (int k = 0; k <= 12; k++) p.Add((k * 0.25, m.L + m.W * (0.12f + 0.04f * k), m.T + m.H * (k % 2 == 0 ? 0.55f : 0.8f), false));
                        FakePath = p; FakeStart = Time;
                    }
                    break;
                case "snowman":                                          // test: a finished snowman and a loose ball
                    {
                        var d = Order.Find(x => !x.IsBar && x.Vis.Count > 0);
                        if (d == null) break;
                        var man = new Thing { Kind = "snowman", On = d, LocalX = d.Width * 0.3f };
                        man.Balls.Add(24 * S); man.Balls.Add(18 * S); man.Balls.Add(13 * S);
                        var ball = new Thing { Kind = "ball", On = d, LocalX = d.Width * 0.7f };
                        ball.Balls.Add(20 * S); ball.Balls.Add(15 * S);
                        Attached.Add(man); Attached.Add(ball);
                    }
                    break;
                case "tree": if (!Cfg.Tree && Decorating) EndDecorate(); break;
            }
        }
        if (GlobeSwirl > 0) GlobeSwirl = MathF.Max(0, GlobeSwirl - dt);
        WeatherStep(dt); SnowballStep(dt); SantaStep(dt); PloughStep(dt); FrostStep(dt); FireStep(dt); TreeStep();
    }

    public bool Lively => LumpCount > 24 || PuffCount > 40 || santaOn || ploughOn || falling.Count > 0 || GlobeSwirl > 0 || rolling != null || BuryActive || Decorating || (frostOn && (frostGrow < 1 || frostFade < 1));
    public void Idle() { Sound2.Loop("fire", 0); Sound2.Loop("rain", 0); Sound2.Loop("wind", 0); Sound2.Loop("santa", 0); Sound2.Loop("plough", 0); Sound2.Loop("scrape", 0); }

    void BackSprites() { }

    void FrontSprites()
    {
        LightsSprites();
        foreach (var f in flames)
        {
            float k = f.Life / f.Max;
            if (f.Ember) Sprite(f.X, f.Y, f.R, Atlas.Dot8, 1, 0.6f, 0.2f, k);
            else { Sprite(f.X, f.Y, f.R * 1.5f, Atlas.Glow, 1, 0.35f + 0.45f * k, 0.05f + 0.3f * k * k, 0.5f * k); Sprite(f.X, f.Y + f.R * 0.2f, f.R * 0.55f, Atlas.Dot32, 1, 0.85f, 0.45f, 0.5f * k); }
        }
        if (fireReady) Sprite(fireX + fireW / 2, fireY + fireH * 0.62f, 210 * S, Atlas.Glow, 1, 0.55f, 0.2f, 0.10f + 0.03f * MathF.Sin((float)Time * 9));
    }

    public void DrawUnder(Overlay o) => DrawTree(o);

    void Pic(Overlay o, string rel, float cx, float bottomY, float w, float rot = 0, float op = 1, float anchorY = 1)
    {
        var b = Gfx.Bitmap(rel);
        if (b == null) return;
        float h = w * b.PixelSize.Height / b.PixelSize.Width;
        var dc = o.DC; var keep = dc.Transform;
        if (rot != 0) dc.Transform = Matrix3x2.CreateRotation(rot, new Vector2(cx, bottomY - h * anchorY * 0.5f)) * keep;
        dc.DrawBitmap(b, new Rect(cx - w / 2, bottomY - h * anchorY, w, h), op, InterpolationMode.Linear, null, null);
        dc.Transform = keep;
    }

    public void DrawMiddle(Overlay o)
    {
        if (fireReady) Pic(o, "sprites/fireplace.png", fireX + fireW / 2, fireY + fireH, fireW);
        foreach (var t in Attached)
        {
            if (t.On.Seen != Frame || !Visible(t.On, t.LocalX)) continue;
            float x = t.On.DrawX + t.LocalX, y = ThingBaseY(t);
            if (t.Kind == "present")
            {
                float pop = t.Opening ? 1 + 0.25f * MathF.Sin(MathF.Min(1, t.OpenT * 3) * MathF.PI) : 1 + 0.03f * MathF.Sin(t.Age * 3);
                float fade = t.Opening ? Math.Clamp(2.4f - t.OpenT, 0, 1) : 1;
                Pic(o, t.Opening ? "sprites/present_open.png" : "sprites/present_" + (t.Style == 0 ? "red" : t.Style == 1 ? "green" : "gold") + ".png", x, y + 3 * S, 46 * S * pop, 0, fade);
                continue;
            }
            float by = y + 2 * S;
            for (int i = 0; i < t.Balls.Count; i++)
            {
                float r = t.Balls[i];
                Pic(o, "sprites/snowball.png", x, by, r * 2.25f, t.Rolling ? x * 0.03f : 0);
                if (t.Kind == "snowman")
                {
                    float grow = MathF.Min(1, t.Age * 3);
                    if (i == 1) { Pic(o, "sprites/snowman_arm.png", x + r * 1.5f, by - r * 0.7f, r * 1.9f * grow, -0.35f); Pic(o, "sprites/snowman_arm.png", x - r * 1.5f, by - r * 0.7f, r * 1.9f * grow, MathF.PI + 0.35f); }
                    if (i == 2)
                    {
                        Pic(o, "sprites/snowman_scarf.png", x, by + r * 0.75f, r * 2.7f * grow);
                        Pic(o, "sprites/snowman_face.png", x, by - r * 0.25f, r * 1.5f * grow);
                        Pic(o, "sprites/snowman_hat.png", x, by - r * 1.55f + (1 - grow) * -30 * S, r * 2.1f, 0.08f * MathF.Sin(t.Age * 2));
                    }
                }
                by -= r * 1.72f;
            }
        }
        var bar = Bar;
        if (ploughOn && bar != null) Pic(o, "sprites/plough.png", ploughX + 60 * S * ploughScale, bar.DrawY + 3 * S, 120 * S * ploughScale, MathF.Sin((float)Time * 30) * 0.008f);
    }

    public void DrawOver(Overlay o)
    {
        var dc = o.DC; float t = (float)Time;
        if (WeatherKind is "leaves" or "petals")
            for (int i = 0; i < FlakeCount; i++)
                Pic(o, WeatherKind == "petals" ? "sprites/petal.png" : "sprites/leaf_" + (1 + Flayer[i] % 3) + ".png", Fx[i], Fy[i], Fsize[i] * 2, Fphase[i] + MathF.Sin(t * 1.3f + Fphase[i]) * 1.1f, Falpha[i], 0.5f);
        foreach (var m in meteors) o.Streak(m.X, m.Y, m.X - m.Vx * 0.11f, m.Y - m.Vy * 0.11f, MathF.Min(1, m.Life / m.Max * 2.5f), 2.2f * S);
        foreach (var f in falling) Pic(o, "sprites/present_" + (f.Style == 0 ? "red" : f.Style == 1 ? "green" : "gold") + ".png", f.X, f.Y + 20 * S, 44 * S, f.Rot);
        foreach (var f in floaties) Pic(o, "sprites/" + f.Img + ".png", f.X, f.Y, 40 * S * MathF.Min(1, f.Age * 4), 0, Math.Clamp(2.6f - f.Age, 0, 1));
        if (santaOn) Pic(o, "sprites/santa.png", santaX, santaY + MathF.Sin(santaX * 0.004f) * 26 * S + 60 * S, 300 * S, MathF.Cos(santaX * 0.004f) * 0.06f);
        DrawFrost(o);
        if (flash > 0) o.Flash(flash * 0.22f);
        DrawPalette(o);
    }
}

/// <summary>Looping sounds by name.</summary>
public static class Sound2 { public static void Loop(string name, float vol) => Audio.Loop(name, vol); }

/// <summary>A nearly invisible window that takes clicks while the tree is being decorated.</summary>
public static class HitWindow
{
    static IntPtr hwnd; static readonly WndProc proc = Proc;
    public static void Show(RECT r)
    {
        if (hwnd == IntPtr.Zero)
        {
            var wc = new WNDCLASSEX
            {
                cbSize = System.Runtime.InteropServices.Marshal.SizeOf<WNDCLASSEX>(),
                lpfnWndProc = System.Runtime.InteropServices.Marshal.GetFunctionPointerForDelegate(proc), hInstance = App.Instance,
                lpszClassName = "SnowGlobeHit", hCursor = N.LoadCursorW(IntPtr.Zero, (IntPtr)32649),
            };
            N.RegisterClassExW(ref wc);
            hwnd = N.CreateWindowExW(N.WS_EX_LAYERED | N.WS_EX_TOOLWINDOW | N.WS_EX_TOPMOST, "SnowGlobeHit", "SnowGlobe tree", N.WS_POPUP, 0, 0, 10, 10, IntPtr.Zero, IntPtr.Zero, App.Instance, IntPtr.Zero);
            N.SetLayeredWindowAttributes(hwnd, 0, 1, 2);
        }
        N.SetWindowPos(hwnd, N.HWND_TOPMOST, r.L, r.T, r.W, r.H, N.SWP_SHOWWINDOW | N.SWP_NOACTIVATE);
    }
    public static void Hide() { if (hwnd != IntPtr.Zero) N.ShowWindow(hwnd, N.SW_HIDE); }
    static IntPtr Proc(IntPtr h, uint m, IntPtr w, IntPtr l)
    {
        if (m == N.WM_LBUTTONDOWN) { N.GetCursorPos(out POINT p); App.World.DecorateClick(p.X, p.Y); return IntPtr.Zero; }
        if (m == N.WM_RBUTTONUP || (m == N.WM_KEYDOWN && (long)w == 27)) { App.World.EndDecorate(); return IntPtr.Zero; }
        return N.DefWindowProcW(h, m, w, l);
    }
}
