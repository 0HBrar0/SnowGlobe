using NAudio.CoreAudioApi;
using NAudio.Wave;

namespace SnowGlobe;

/// <summary>Small mixer for the app's sounds. Opens the audio device only while something is playing.</summary>
public static class Audio
{
    sealed class Clip { public float[] Data; public int Channels; }
    sealed class Voice { public Clip C; public int Pos; public float L, R; public bool Loop; public float Fade = 1, FadeTo = 1; public string Name; }

    static readonly Dictionary<string, Clip> clips = new();
    static readonly List<Voice> voices = new();
    static readonly object gate = new();
    static WasapiOut output; static Mixer mixer; static DateTime lastSound; static Timer idle;
    public static float Volume = 0.7f; public static bool Enabled = true;
    const int Rate = 44100;
    static readonly Random rng = new();

    sealed class Mixer : IWaveProvider
    {
        public WaveFormat WaveFormat { get; } = WaveFormat.CreateIeeeFloatWaveFormat(Rate, 2);
        public unsafe int Read(byte[] buffer, int offset, int count)
        {
            int frames = count / 8;
            fixed (byte* b = &buffer[offset])
            {
                float* o = (float*)b;
                new Span<float>(o, frames * 2).Clear();
                lock (gate)
                {
                    for (int v = voices.Count - 1; v >= 0; v--)
                    {
                        var vo = voices[v]; var c = vo.C; int ch = c.Channels, n = c.Data.Length / ch;
                        for (int i = 0; i < frames; i++)
                        {
                            if (vo.Pos >= n) { if (vo.Loop) vo.Pos = 0; else break; }
                            vo.Fade += (vo.FadeTo - vo.Fade) * 0.0006f;
                            float l = c.Data[vo.Pos * ch], r = ch == 2 ? c.Data[vo.Pos * ch + 1] : l;
                            o[i * 2] += l * vo.L * vo.Fade; o[i * 2 + 1] += r * vo.R * vo.Fade;
                            vo.Pos++;
                        }
                        if ((vo.Pos >= n && !vo.Loop) || (vo.FadeTo == 0 && vo.Fade < 0.003f)) voices.RemoveAt(v);
                    }
                }
                for (int i = 0; i < frames * 2; i++) { float x = o[i] * Volume; o[i] = x > 1 ? 1 : x < -1 ? -1 : x; }
            }
            return count;
        }
    }

    static Clip Load(string name)
    {
        if (clips.TryGetValue(name, out var c)) return c;
        string path = Path.Combine(Gfx.AssetDir, "sounds", name + ".wav");
        if (File.Exists(path))
        {
            try
            {
                using var r = new WaveFileReader(path);
                var sp = r.ToSampleProvider();
                var list = new List<float>((int)(r.Length / 2));
                var buf = new float[8192]; int got;
                while ((got = sp.Read(buf, 0, buf.Length)) > 0) for (int i = 0; i < got; i++) list.Add(buf[i]);
                c = new Clip { Data = list.ToArray(), Channels = r.WaveFormat.Channels };
            }
            catch (Exception e) { Log.Write("sound " + name + ": " + e.Message); }
        }
        clips[name] = c;
        return c;
    }

    static void EnsureOutput()
    {
        lastSound = DateTime.UtcNow;
        if (output != null) return;
        try
        {
            mixer = new Mixer();
            output = new WasapiOut(AudioClientShareMode.Shared, true, 60);
            output.Init(mixer);
            output.Play();
            idle ??= new Timer(_ =>
            {
                lock (gate)
                {
                    if (output != null && voices.Count == 0 && (DateTime.UtcNow - lastSound).TotalSeconds > 20)
                    {
                        try { output.Stop(); output.Dispose(); } catch { }
                        output = null;
                    }
                }
            }, null, 10000, 10000);
        }
        catch (Exception e) { Log.Write("audio: " + e.Message); output = null; }
    }

    /// <summary>Plays a sound once. Names with variations (thump, crunch, bauble) pick one at random.</summary>
    public static void Play(string name, float vol = 1, float pan = 0)
    {
        if (!Enabled || vol <= 0) return;
        if (name is "thump" or "bauble") { int k = rng.Next(3); if (k > 0) name += (k + 1); }
        else if (name == "crunch" && rng.Next(2) == 1) name = "crunch2";
        lock (gate)
        {
            var c = Load(name) ?? Load(name.TrimEnd('2', '3'));
            if (c == null || voices.Count > 24) return;
            EnsureOutput();
            if (output == null) return;
            pan = Math.Clamp(pan, -1, 1) * 0.6f;
            voices.Add(new Voice { C = c, L = vol * (1 - Math.Max(0, pan)), R = vol * (1 + Math.Min(0, pan)), Name = name });
        }
    }

    /// <summary>Starts, changes or stops (vol 0) a looping sound.</summary>
    public static void Loop(string name, float vol)
    {
        lock (gate)
        {
            Voice v = voices.Find(x => x.Loop && x.Name == name);
            if (!Enabled || vol <= 0) { if (v != null) v.FadeTo = 0; return; }
            if (v != null) { v.L = v.R = vol; v.FadeTo = 1; lastSound = DateTime.UtcNow; return; }
            var c = Load(name);
            if (c == null) return;
            EnsureOutput();
            if (output == null) return;
            voices.Add(new Voice { C = c, L = vol, R = vol, Loop = true, Name = name, Fade = 0, FadeTo = 1 });
        }
    }

    public static void StopAll()
    {
        lock (gate) { voices.Clear(); try { output?.Stop(); output?.Dispose(); } catch { } output = null; }
    }

    // ---- music level for the fairy lights (what the PC is playing)
    static WasapiLoopbackCapture capture; public static volatile float Beat; static float avg;
    public static void ListenToMusic(bool on)
    {
        try
        {
            if (on && capture == null)
            {
                capture = new WasapiLoopbackCapture();
                int ch = capture.WaveFormat.Channels;
                capture.DataAvailable += (s, e) =>
                {
                    if (e.BytesRecorded < 8) return;
                    float sum = 0; int n = e.BytesRecorded / 4;
                    var f = System.Runtime.InteropServices.MemoryMarshal.Cast<byte, float>(e.Buffer.AsSpan(0, e.BytesRecorded));
                    for (int i = 0; i < n; i += ch) sum += f[i] * f[i];
                    float rms = MathF.Sqrt(sum / Math.Max(1, n / ch));
                    avg += (rms - avg) * 0.04f;
                    float hit = avg > 0.0008f ? Math.Clamp((rms - avg * 1.25f) / (avg + 1e-5f), 0, 1.5f) : 0;
                    Beat = MathF.Max(Beat * 0.82f, hit);
                };
                capture.StartRecording();
            }
            else if (!on && capture != null) { capture.StopRecording(); capture.Dispose(); capture = null; Beat = 0; }
        }
        catch (Exception e) { Log.Write("loopback: " + e.Message); capture = null; }
    }
}
