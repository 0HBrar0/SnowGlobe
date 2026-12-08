using System.Text.Json;
using System.Text.Json.Serialization;

namespace SnowGlobe;

public sealed class Ornament { public string Kind { get; set; } public float X { get; set; } public float Y { get; set; } }
public sealed class FolderChange { public string Path { get; set; } public string OldIni { get; set; } public bool HadIni { get; set; } public int OldAttr { get; set; } }

public sealed class Settings
{
    public int Snowfall { get; set; } = 1;            // 0 light, 1 medium, 2 heavy
    public float Wind { get; set; } = 0.35f;
    public bool Paused { get; set; }
    public bool PauseFullscreen { get; set; } = true;
    public bool StartWithWindows { get; set; }
    public bool Sounds { get; set; } = true;
    public float Volume { get; set; } = 0.7f;
    public bool SantaVisits { get; set; } = true;
    public bool Fireplace { get; set; }
    public bool FairyLights { get; set; }
    public bool LightsToMusic { get; set; }
    public bool Tree { get; set; }
    public List<Ornament> Ornaments { get; set; } = new();
    public string Weather { get; set; } = "snow";     // snow, rain, storm, leaves, petals, fireflies, meteors, mist, city
    public string City { get; set; } = "";
    public double CityLat { get; set; }
    public double CityLon { get; set; }
    public string SnowballKey { get; set; } = "Shift";
    public int FolderStyle { get; set; } = -1;
    public List<FolderChange> Folders { get; set; } = new();
    public string OldWallpaper { get; set; }
    public int Wallpaper { get; set; } = -1;
    public int PresentsOpened { get; set; }
    public bool FirstRunDone { get; set; }

    [JsonIgnore] public static string Dir;
    [JsonIgnore] static string FilePath => Path.Combine(Dir, "settings.json");
    static readonly JsonSerializerOptions opts = new() { WriteIndented = true, TypeInfoResolver = SettingsJson.Default };

    public static Settings Load()
    {
        // portable build: a "data" folder next to the exe wins
        string portable = Path.Combine(AppContext.BaseDirectory, "data");
        Dir = Directory.Exists(portable) ? portable
            : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SnowGlobe");
        Directory.CreateDirectory(Dir);
        Log.File = Path.Combine(Dir, "snowglobe.log");
        try { if (new FileInfo(Log.File).Length > 400_000) File.Delete(Log.File); } catch { }
        try
        {
            if (File.Exists(FilePath)) return JsonSerializer.Deserialize(File.ReadAllText(FilePath), SettingsJson.Default.Settings) ?? new Settings();
        }
        catch (Exception e) { Log.Write("settings load: " + e.Message); }
        return new Settings();
    }

    public static bool NoSave;
    public void Save()
    { if (NoSave) return;
        try
        {
            string tmp = FilePath + ".tmp";
            File.WriteAllText(tmp, JsonSerializer.Serialize(this, SettingsJson.Default.Settings));
            File.Move(tmp, FilePath, true);
        }
        catch (Exception e) { Log.Write("settings save: " + e.Message); }
    }
}

[JsonSourceGenerationOptions(WriteIndented = true)]
[JsonSerializable(typeof(Settings))]
internal partial class SettingsJson : JsonSerializerContext { }
