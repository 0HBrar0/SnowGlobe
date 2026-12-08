using System.Numerics;

namespace SnowGlobe;

/// <summary>Things that sit on a drift and ride with it (snowballs, snowmen, presents).</summary>
public sealed class Thing
{
    public string Kind; public Drift On; public float LocalX; public float R; public float Age; public int Stack; public int Style;
    public float Vy, Lift; public bool Opening; public float OpenT;
}

public sealed partial class World
{
    public readonly List<Thing> Attached = new();
    public string WeatherKind = "snow";
    public bool BuryActive;
    public bool Lands = true;
    public float DepositScale = 1;
    public float GlobeWind, GlobeSwirl;

    int WeatherCount() => 600;

    void InitParticle(int i, byte layer)
    {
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
        float flutter = MathF.Sin(ph + t * (0.9f + (i & 7) * 0.12f)) * 20 * S * depth;
        Fx[i] += (Wind * depth + flutter + Fex[i]) * dt;
        Fy[i] += (Fvy[i] * (1 + 0.16f * MathF.Sin(t * 1.3f + ph * 2)) + Fey[i]) * dt;
    }

    void GlobeForce(int i, float dt) { }
    bool Melts(float x, float y) => false;
    bool SnowballTick(Drift d, float x, float y, float vx, float vy) => false;
    void DetectShake(float vx, float dt) { }
    void FeatureStep(float dt) { }
    public bool Lively => LumpCount > 0 || PuffCount > 0;
    public void Idle() { }

    void DrawParticle(int i)
    {
        float sz = Fsize[i];
        Sprite(Fx[i], Fy[i], sz * 0.8f, Atlas.DotFor(sz * 1.6f), 1, 1, 1, Falpha[i]);
    }
    void BackSprites() { }
    void FrontSprites() { }
    public void DrawUnder(Overlay o) { }
    public void DrawMiddle(Overlay o) { }
    public void DrawOver(Overlay o) { }
}

/// <summary>Tray icon, menu and sounds: filled in by Shell.cs.</summary>
public static class Shell
{
    public static void Start() { }
    public static void Stop() { }
    public static bool Handle(IntPtr h, uint m, IntPtr w, IntPtr l, out IntPtr r) { r = IntPtr.Zero; return false; }
}
