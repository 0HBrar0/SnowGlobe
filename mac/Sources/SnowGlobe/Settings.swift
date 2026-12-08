import Foundation

/// User settings, saved as JSON in ~/Library/Application Support/SnowGlobe/settings.json.
final class Settings: Codable {
    var snowfall: Int = 1               // 0 light, 1 medium, 2 heavy
    var wind: Float = 0.35
    var paused: Bool = false
    var pauseFullscreen: Bool = true
    var startAtLogin: Bool = false
    var sounds: Bool = true
    var volume: Float = 0.7
    var santaVisits: Bool = true
    var fireplace: Bool = false
    var fairyLights: Bool = false
    var weather: String = "snow"        // snow, rain, storm, leaves, petals, fireflies, meteors, mist, city
    var city: String = ""
    var cityLat: Double = 0
    var cityLon: Double = 0
    var presentsOpened: Int = 0
    var firstRunDone: Bool = false

    enum CodingKeys: String, CodingKey {
        case snowfall, wind, paused, pauseFullscreen, startAtLogin, sounds, volume, santaVisits
        case fireplace, fairyLights, weather, city, cityLat, cityLon, presentsOpened, firstRunDone
    }

    init() {}

    required init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        if let v = try? c.decodeIfPresent(Int.self, forKey: .snowfall) { snowfall = min(2, max(0, v)) }
        if let v = try? c.decodeIfPresent(Float.self, forKey: .wind) { wind = min(1, max(0, v)) }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .paused) { paused = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .pauseFullscreen) { pauseFullscreen = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .startAtLogin) { startAtLogin = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .sounds) { sounds = v }
        if let v = try? c.decodeIfPresent(Float.self, forKey: .volume) { volume = min(1, max(0, v)) }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .santaVisits) { santaVisits = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .fireplace) { fireplace = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .fairyLights) { fairyLights = v }
        if let v = try? c.decodeIfPresent(String.self, forKey: .weather) { weather = v }
        if let v = try? c.decodeIfPresent(String.self, forKey: .city) { city = v }
        if let v = try? c.decodeIfPresent(Double.self, forKey: .cityLat) { cityLat = v }
        if let v = try? c.decodeIfPresent(Double.self, forKey: .cityLon) { cityLon = v }
        if let v = try? c.decodeIfPresent(Int.self, forKey: .presentsOpened) { presentsOpened = v }
        if let v = try? c.decodeIfPresent(Bool.self, forKey: .firstRunDone) { firstRunDone = v }
    }

    static var directory: URL {
        let fm = FileManager.default
        let base = fm.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? fm.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support")
        return base.appendingPathComponent("SnowGlobe", isDirectory: true)
    }

    static var fileURL: URL { return directory.appendingPathComponent("settings.json") }

    static func load() -> Settings {
        do {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            if FileManager.default.fileExists(atPath: fileURL.path) {
                let data = try Data(contentsOf: fileURL)
                return try JSONDecoder().decode(Settings.self, from: data)
            }
        } catch {
            NSLog("SnowGlobe: settings load failed: %@", String(describing: error))
        }
        return Settings()
    }

    func save() {
        do {
            let enc = JSONEncoder()
            enc.outputFormatting = [.prettyPrinted, .sortedKeys]
            let data = try enc.encode(self)
            try FileManager.default.createDirectory(at: Settings.directory, withIntermediateDirectories: true)
            try data.write(to: Settings.fileURL, options: .atomic)
        } catch {
            NSLog("SnowGlobe: settings save failed: %@", String(describing: error))
        }
    }
}
