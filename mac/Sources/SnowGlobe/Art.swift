import AppKit
import CoreText
import ImageIO

// ---------------------------------------------------------------- small maths helpers

@inline(__always) func clampf(_ x: Float, _ lo: Float, _ hi: Float) -> Float {
    return x < lo ? lo : (x > hi ? hi : x)
}

@inline(__always) func sgn(_ x: Float) -> Float {
    return x > 0 ? 1 : (x < 0 ? -1 : 0)
}

/// Same hash as the Windows app, so drifts get the same uneven crest.
func hash01(_ i: Int, _ k: Int) -> Float {
    var h = UInt32(truncatingIfNeeded: i) &* 374761393 &+ UInt32(truncatingIfNeeded: k) &* 668265263
    h = (h ^ (h >> 13)) &* 1274126177
    return Float((h ^ (h >> 16)) & 0xFFFFFF) / 16777216.0
}

/// Small fast random number generator (xorshift).
struct Rng {
    var s: UInt64 = 0x9E3779B97F4A7C15
    mutating func next() -> Float {
        s ^= s << 13
        s ^= s >> 7
        s ^= s << 17
        return Float(s >> 40) / 16777216.0
    }
}

// ---------------------------------------------------------------- pictures and fonts

/// Every picture the overlay draws, by number. Soft dots and glows are made in code;
/// sprites come from assets/sprites and are skipped quietly when a file is missing.
enum Art {
    static var images: [CGImage?] = []
    static var sizes: [CGSize] = []
    private static var byName: [String: Int] = [:]
    private static var fonts: [String: NSFont] = [:]

    static var dot64 = 0, dot32 = 0, dot16 = 0, dot8 = 0, star = 0, streak = 0, glow = 0, hard = 0

    static let assetDir: URL? = {
        let fm = FileManager.default
        var candidates: [URL] = []
        if let res = Bundle.main.resourceURL { candidates.append(res.appendingPathComponent("assets", isDirectory: true)) }
        let cwd = URL(fileURLWithPath: fm.currentDirectoryPath, isDirectory: true)
        candidates.append(cwd.appendingPathComponent("assets", isDirectory: true))
        candidates.append(cwd.deletingLastPathComponent().appendingPathComponent("assets", isDirectory: true))
        for c in candidates {
            var isDir: ObjCBool = false
            if fm.fileExists(atPath: c.appendingPathComponent("sounds").path, isDirectory: &isDir), isDir.boolValue { return c }
        }
        return nil
    }()

    /// The file inside assets/, or nil when it is not there.
    static func url(_ rel: String) -> URL? {
        guard let dir = assetDir else { return nil }
        let u = dir.appendingPathComponent(rel)
        return FileManager.default.fileExists(atPath: u.path) ? u : nil
    }

    private static func add(_ img: CGImage?, _ key: String) -> Int {
        images.append(img)
        if let i = img { sizes.append(CGSize(width: CGFloat(i.width), height: CGFloat(i.height))) } else { sizes.append(CGSize.zero) }
        let id = images.count - 1
        byName[key] = id
        return id
    }

    static func has(_ id: Int) -> Bool {
        return id >= 0 && id < images.count && images[id] != nil
    }

    static func build() {
        dot64 = shape("dot64", 1, 1, 1)
        dot32 = shape("dot32", 1, 1, 1)
        dot16 = shape("dot16", 1, 1, 1)
        dot8 = shape("dot8", 1, 1, 1)
        star = shape("star", 1, 1, 1)
        streak = shape("streak", 1, 1, 1)
        glow = shape("glow", 1, 1, 1)
        hard = shape("hard", 1, 1, 1)
    }

    static func dotFor(_ sizePx: Float) -> Int {
        return sizePx < 7 ? dot8 : (sizePx < 14 ? dot16 : (sizePx < 28 ? dot32 : dot64))
    }

    /// A soft shape in a colour. Made once, then reused.
    static func shape(_ kind: String, _ r: Float, _ g: Float, _ b: Float) -> Int {
        let key = kind + "/" + String(Int(clampf(r, 0, 1) * 255)) + "," + String(Int(clampf(g, 0, 1) * 255)) + "," + String(Int(clampf(b, 0, 1) * 255))
        if let id = byName[key] { return id }
        return add(render(kind, clampf(r, 0, 1), clampf(g, 0, 1), clampf(b, 0, 1)), key)
    }

    /// A sprite from assets, for example "sprites/santa.png". The number is valid even when the file is missing.
    static func pic(_ rel: String) -> Int {
        if let id = byName[rel] { return id }
        var img: CGImage? = nil
        if let u = url(rel), let src = CGImageSourceCreateWithURL(u as CFURL, nil) {
            img = CGImageSourceCreateImageAtIndex(src, 0, nil)
        }
        return add(img, rel)
    }

    private static func dotAlpha(_ x: Int, _ y: Int, _ n: Int, _ core: Float, _ pw: Float) -> Float {
        let c = Float(n - 1) / 2
        let dx = Float(x) - c, dy = Float(y) - c
        let d = sqrtf(dx * dx + dy * dy) / (Float(n) / 2)
        if d <= core { return 1 }
        return powf(clampf(1 - (d - core) / (1 - core), 0, 1), pw)
    }

    private static func render(_ kind: String, _ r: Float, _ g: Float, _ b: Float) -> CGImage? {
        var w = 64, h = 64
        switch kind {
        case "dot32": w = 32; h = 32
        case "dot16": w = 16; h = 16
        case "dot8": w = 8; h = 8
        case "star": w = 32; h = 32
        case "streak": w = 8; h = 32
        default: break
        }
        var px = [UInt8](repeating: 0, count: w * h * 4)
        for y in 0..<h {
            for x in 0..<w {
                var a: Float = 0
                switch kind {
                case "dot64": a = dotAlpha(x, y, 64, 0.3, 1.6)
                case "dot32": a = dotAlpha(x, y, 32, 0.3, 1.6)
                case "dot16": a = dotAlpha(x, y, 16, 0.3, 1.5)
                case "dot8": a = dotAlpha(x, y, 8, 0.35, 1.3)
                case "glow": a = dotAlpha(x, y, 64, 0.0, 2.4)
                case "hard": a = dotAlpha(x, y, 64, 0.82, 1.0)
                case "star":
                    // four-point glint
                    let dx: Float = abs(Float(x) - 15.5) / 16
                    let dy: Float = abs(Float(y) - 15.5) / 16
                    let armX: Float = clampf(1 - dx * 1.05, 0, 1) * expf(-dy * 16)
                    let armY: Float = clampf(1 - dy * 1.05, 0, 1) * expf(-dx * 16)
                    let core: Float = expf(-(dx * dx + dy * dy) * 60)
                    a = armX + armY + core
                case "streak":
                    // rain streak: brightest at the bottom
                    let dx: Float = abs(Float(x) - 3.5) / 4
                    let k: Float = Float(y) / 31
                    a = clampf(1 - dx * 1.6, 0, 1) * k * k
                default: a = 0
                }
                a = clampf(a, 0, 1)
                let o = (y * w + x) * 4
                px[o] = UInt8(r * a * 255 + 0.5)
                px[o + 1] = UInt8(g * a * 255 + 0.5)
                px[o + 2] = UInt8(b * a * 255 + 0.5)
                px[o + 3] = UInt8(a * 255 + 0.5)
            }
        }
        guard let provider = CGDataProvider(data: Data(px) as CFData) else { return nil }
        return CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4,
                       space: CGColorSpaceCreateDeviceRGB(),
                       bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
                       provider: provider, decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    }

    // ---- fonts

    static func registerFonts() {
        for name in ["fonts/Fredoka.ttf", "fonts/Nunito.ttf"] {
            if let u = url(name) {
                _ = CTFontManagerRegisterFontsForURL(u as CFURL, .process, nil)
            }
        }
    }

    /// Fredoka or Nunito at a weight (400 to 700). Falls back to the system font.
    static func font(_ family: String, _ size: CGFloat, _ weight: Int) -> NSFont {
        let key = family + "/" + String(Double(size)) + "/" + String(weight)
        if let f = fonts[key] { return f }
        let w: NSFont.Weight = weight >= 700 ? .bold : (weight >= 600 ? .semibold : (weight >= 500 ? .medium : .regular))
        let traits: [NSFontDescriptor.TraitKey: Any] = [.weight: w.rawValue]
        let desc = NSFontDescriptor(fontAttributes: [.family: family, .traits: traits])
        var found: NSFont? = NSFont(descriptor: desc, size: size)
        if let got = found, got.familyName != family { found = nil }
        if found == nil, let plain = NSFont(name: family, size: size) { found = plain }
        let out = found ?? NSFont.systemFont(ofSize: size, weight: w)
        fonts[key] = out
        return out
    }
}
