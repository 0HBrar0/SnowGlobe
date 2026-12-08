import Foundation

// The simulation works in points, in the same top-left coordinate space as the window list:
// x grows to the right, y grows downward, gravity is positive. The overlay flips y when it draws.

enum Weather: Int {
    case snow, rain, storm, leaves, petals, fireflies, meteors, mist

    static func named(_ s: String) -> Weather {
        switch s {
        case "rain": return .rain
        case "storm": return .storm
        case "leaves": return .leaves
        case "petals": return .petals
        case "fireflies": return .fireflies
        case "meteors": return .meteors
        case "mist": return .mist
        default: return .snow
        }
    }

    var name: String {
        switch self {
        case .snow: return "snow"
        case .rain: return "rain"
        case .storm: return "storm"
        case .leaves: return "leaves"
        case .petals: return "petals"
        case .fireflies: return "fireflies"
        case .meteors: return "meteors"
        case .mist: return "mist"
        }
    }
}

/// A visible part of a ledge, in points from its left end.
struct Seg {
    var a: Float
    var b: Float
}

/// Snow resting on one surface: the top edge of a window, or the line above the Dock.
final class Drift {
    let key: Int
    let isBar: Bool
    var h: [Float] = []           // column heights, points
    var n: Int = 0
    var x: Float = 0              // exact top-left of the edge this frame
    var y: Float = 0
    var drawX: Float = 0
    var drawY: Float = 0
    var vx: Float = 0             // smoothed window motion
    var vy: Float = 0
    var ax: Float = 0
    var ay: Float = 0
    var u: Float = 0              // snow slide speed along the ledge
    var lastX: Float = 0
    var lastY: Float = 0
    var pvx: Float = 0
    var pvy: Float = 0
    var hasLast = false
    var width: Float = 0
    var vis: [Seg] = []
    var seen: Int = 0
    var mass: Float = 0
    var maxH: Float = 24
    var version: Int = 1
    var urgent = false            // changed in a way that should show this very frame
    var visHash: Int = 0
    var moving = false
    var screenTop: Float = 0

    init(key: Int, isBar: Bool) {
        self.key = key
        self.isBar = isBar
    }

    func touch() { version &+= 1; urgent = true }
    func touchSoft() { version &+= 1 }
}

struct Lump {
    var x: Float
    var y: Float
    var vx: Float
    var vy: Float
    var m: Float
    var r: Float
    var powder: Bool
    var life: Float
}

struct Puff {
    var x: Float
    var y: Float
    var vx: Float
    var vy: Float
    var r: Float
    var life: Float
    var max: Float
}

/// One picture to draw this frame. x, y is the centre; hw, hh are half sizes; rot is clockwise, in radians.
struct Sprite {
    var x: Float
    var y: Float
    var hw: Float
    var hh: Float
    var img: Int
    var a: Float
    var rot: Float
}

struct Meteor {
    var x: Float
    var y: Float
    var vx: Float
    var vy: Float
    var life: Float
    var max: Float
}

struct Falling {
    var x: Float
    var y: Float
    var vx: Float
    var vy: Float
    var rot: Float
    var style: Int
}

struct Floaty {
    var x: Float
    var y: Float
    var age: Float
    var img: Int
}

struct Flame {
    var x: Float
    var y: Float
    var vx: Float
    var vy: Float
    var life: Float
    var max: Float
    var r: Float
    var ember: Bool
}

/// A present standing on a drift. It rides with the window.
final class Thing {
    let on: Drift
    var localX: Float
    var age: Float = 0
    var style: Int = 0
    var opening = false
    var openT: Float = 0
    var gift: Int = -1

    init(on: Drift, localX: Float, style: Int) {
        self.on = on
        self.localX = localX
        self.style = style
    }
}

final class World {
    // ---- constants, in points
    let cw: Int = 3               // column width
    let cwf: Float = 3
    let g: Float = 1900           // gravity, points per second squared

    var cfg: Settings
    var areaL: Float = 0
    var areaT: Float = 0
    var areaR: Float = 1440
    var areaB: Float = 900
    var areaW: Float { return areaR - areaL }
    var areaH: Float { return areaB - areaT }

    var drifts: [Int: Drift] = [:]
    var order: [Drift] = []       // drifts in z-order, front first, bars last
    var lumps: [Lump] = []
    var puffs: [Puff] = []
    var time: Double = 0
    var frame: Int = 0
    var rng = Rng()
    var anyWindowMoving = false
    var wind: Float = 0           // current wind, points per second
    var predictFrames: Float = 0  // draw a moving ledge this many frames ahead (0 = exact)

    // input, set by the engine before each step
    var rawCursorX: Float = 0
    var rawCursorY: Float = 0
    var leftDown = false

    var cursorX: Float = 0
    var cursorY: Float = 0
    var cursorVx: Float = 0
    var cursorVy: Float = 0
    var hasCursor = false
    var lastCx: Float = 0
    var lastCy: Float = 0

    var sound: (String, Float, Float) -> Void = { _, _, _ in }   // name, volume, pan
    var loopSound: (String, Float) -> Void = { _, _ in }         // name, volume (0 stops it)

    // ---- flakes and other weather particles
    var flakeCount: Int = 0
    var fx: [Float] = []
    var fy: [Float] = []
    var fvy: [Float] = []
    var fex: [Float] = []
    var fey: [Float] = []
    var fsize: [Float] = []
    var fphase: [Float] = []
    var falpha: [Float] = []
    var flayer: [UInt8] = []

    // ---- wind
    var gustUntil: Double = 0
    var nextGust: Double = 6
    var gust: Float = 0
    var gustDir: Float = 1

    var slideTmp: [Float] = []
    var dust: Float = 0
    var lastThump: Double = 0

    // ---- features (see Features.swift)
    var weatherKind: Weather = .snow
    var buryActive = false
    var depositScale: Float = 1
    var globeWind: Float = 0
    var globeSwirl: Float = 0
    var cityNow: String = ""
    var cityNote: String? = nil
    var commands: [String] = []
    var meteors: [Meteor] = []
    var nextMeteor: Double = 2
    var nextBolt: Double = 6
    var flash: Float = 0
    var cityKind: Weather = .snow
    var cityCheckAt: Double = 0
    var cityBusy = false
    var globeCooldown: Double = 0
    var reversals: Int = 0
    var reversalWindow: Double = 0
    var lastDir: Float = 0
    var attached: [Thing] = []
    var santaOn = false
    var santaX: Float = 0
    var santaY: Float = 0
    var santaDropX: Float = 0
    var santaDropped = false
    var nextSanta: Double = 400
    var falling: [Falling] = []
    var floaties: [Floaty] = []
    var wasDown = false
    var ploughOn = false
    var ploughX: Float = 0
    var ploughScale: Float = 1
    var buryStart: Double = 0
    var buryDig = false
    var flames: [Flame] = []
    var flameAcc: Float = 0
    var fireX: Float = 0
    var fireY: Float = 0
    var fireW: Float = 0
    var fireH: Float = 0
    var fireReady = false
    var fireBox: [Float]? = nil

    // ---- this frame's pictures: behind the drifts, between, in front
    var back: [Sprite] = []
    var mid: [Sprite] = []
    var front: [Sprite] = []

    // ---- picture numbers (see Art)
    var imgPresents: [Int] = []
    var imgPresentOpen: Int = -1
    var imgGifts: [Int] = []
    var imgSanta: Int = -1
    var imgPlough: Int = -1
    var imgFireplace: Int = -1
    var imgLeaves: [Int] = []
    var imgPetal: Int = -1
    var imgLeafDot: Int = -1
    var imgPetalDot: Int = -1
    var imgRain: Int = -1
    var imgFlyGlow: Int = -1
    var imgFlyDot: Int = -1
    var imgMist: Int = -1
    var imgEmber: Int = -1
    var imgFlameCore: Int = -1
    var imgFlameGlow: [Int] = []
    var imgFireGlow: Int = -1
    var imgLightGlow: [Int] = []
    var imgLightDot: [Int] = []

    init(cfg: Settings) {
        self.cfg = cfg
    }

    @inline(__always) func r01() -> Float { return rng.next() }
    @inline(__always) func rr(_ a: Float, _ b: Float) -> Float { return a + (b - a) * rng.next() }

    /// Call at start and whenever the screens change.
    func setup() {
        areaL = Desktop.areaL
        areaT = Desktop.areaT
        areaR = Desktop.areaR
        areaB = Desktop.areaB
        if imgPresents.isEmpty { loadPictures() }
        resizeFlakes()
    }

    func targetFlakes() -> Int {
        if weatherKind != .snow { return weatherCount() }
        let area: Float = areaW * areaH / (1707 * 960)
        var n: Float = cfg.snowfall == 0 ? 260 : (cfg.snowfall == 1 ? 620 : 1300)
        if buryActive { n = 2600 }
        return Int(n * clampf(area, 0.5, 4))
    }

    func resizeFlakes() {
        let n = targetFlakes()
        if fx.count < n {
            let add = n + 256 - fx.count
            fx.append(contentsOf: [Float](repeating: 0, count: add))
            fy.append(contentsOf: [Float](repeating: 0, count: add))
            fvy.append(contentsOf: [Float](repeating: 0, count: add))
            fex.append(contentsOf: [Float](repeating: 0, count: add))
            fey.append(contentsOf: [Float](repeating: 0, count: add))
            fsize.append(contentsOf: [Float](repeating: 0, count: add))
            fphase.append(contentsOf: [Float](repeating: 0, count: add))
            falpha.append(contentsOf: [Float](repeating: 0, count: add))
            flayer.append(contentsOf: [UInt8](repeating: 0, count: add))
        }
        if n > flakeCount {
            for i in flakeCount..<n { spawnFlake(i, true) }
        }
        flakeCount = n
    }

    func spawnFlake(_ i: Int, _ anywhere: Bool) {
        let r = r01()
        let layer: UInt8 = r < 0.42 ? 0 : (r < 0.76 ? 1 : 2)
        flayer[i] = layer
        fx[i] = rr(areaL - 60, areaR + 60)
        fy[i] = anywhere ? rr(areaT, areaB) : areaT - rr(4, 60)
        fex[i] = 0
        fey[i] = 0
        fphase[i] = rr(0, 6.28)
        initParticle(i, layer)
    }

    // ------------------------------------------------------------------ drifts

    var bar: Drift? {
        for d in order where d.isBar { return d }
        return nil
    }

    func getDrift(_ key: Int, _ isBar: Bool) -> Drift {
        if let d = drifts[key] { return d }
        let d = Drift(key: key, isBar: isBar)
        drifts[key] = d
        return d
    }

    func syncDrifts(_ dt: Float) {
        order.removeAll(keepingCapacity: true)
        anyWindowMoving = false
        for w in Desktop.wins {
            guard let mi = Desktop.screenIndex(atX: w.l + w.w / 2, y: w.t + 8) else { continue }
            let mon = Desktop.screens[mi]
            if mon.fullscreen { continue }
            if w.t <= mon.visTop + 2 || w.w < 120 { continue }      // under the menu bar, or tiny
            if drifts[w.id] != nil && drifts[w.id]?.seen == frame { continue }   // same number twice
            let d = getDrift(w.id, false)
            d.screenTop = mon.t
            place(d, w.l, w.t, w.w, dt, 24)
            order.append(d)
        }
        for i in 0..<Desktop.screens.count {
            let s = Desktop.screens[i]
            if s.fullscreen { continue }
            let d = getDrift(-(i + 1), true)
            d.screenTop = s.t
            place(d, s.l, s.barY, s.w, dt, (buryActive && i == 0) ? 4000 : 34)
            order.append(d)
        }
        // windows that went away: their snow drops
        if drifts.count != order.count {
            var dead: [Int] = []
            for (k, d) in drifts where d.seen != frame { dead.append(k) }
            for k in dead {
                if let d = drifts[k] {
                    detach(d, 0, d.n, 0, 0, 0.4)
                    attached.removeAll { $0.on === d }
                }
                drifts.removeValue(forKey: k)
            }
        }
    }

    func place(_ d: Drift, _ x: Float, _ y: Float, _ width: Float, _ dt: Float, _ maxH: Float) {
        d.seen = frame
        d.maxH = maxH
        let n = max(1, Int(width) / cw)
        if n != d.n {
            var h = [Float](repeating: 0, count: n)
            let keep = min(n, d.n)
            if keep > 0 {
                for i in 0..<keep { h[i] = d.h[i] }
            }
            if n < d.n { detach(d, n, d.n, 0, 0, 0.3) }
            d.h = h
            d.n = n
            d.touch()
        }
        d.width = width
        if !d.hasLast {
            d.lastX = x
            d.lastY = y
            d.hasLast = true
        }
        var rvx: Float = (x - d.lastX) / dt
        var rvy: Float = (y - d.lastY) / dt
        let teleport = abs(x - d.lastX) > 500 || abs(y - d.lastY) > 500
        if teleport {
            rvx = 0; rvy = 0
            d.vx = 0; d.vy = 0; d.ax = 0; d.ay = 0; d.u = 0
        }
        d.pvx = d.vx
        d.pvy = d.vy
        let kv: Float = 1 - expf(-dt / 0.035)
        let ka: Float = 1 - expf(-dt / 0.045)
        let nvx: Float = d.vx + (rvx - d.vx) * kv
        let nvy: Float = d.vy + (rvy - d.vy) * kv
        d.ax += ((nvx - d.vx) / dt - d.ax) * ka
        d.ay += ((nvy - d.vy) / dt - d.ay) * ka
        d.vx = nvx
        d.vy = nvy
        d.moving = x != d.lastX || y != d.lastY || (abs(d.vx) + abs(d.vy)) > 2
        if d.moving { anyWindowMoving = true }
        d.lastX = x
        d.lastY = y
        d.x = x
        d.y = y
        let p: Float = d.moving ? predictFrames * dt : 0
        d.drawX = x + rvx * p
        d.drawY = y + rvy * p
    }

    func computeVisibility() {
        // a part of an edge is hidden when a window in front of it covers the strip just over the edge
        for d in order {
            d.vis.removeAll(keepingCapacity: true)
            d.vis.append(Seg(a: 0, b: d.width))
            let ey: Float = d.y - 2
            for w in Desktop.wins {
                if w.id == d.key {
                    if !d.isBar { break } else { continue }
                }
                if ey < w.t || ey >= w.b { continue }
                World.cut(&d.vis, w.l - d.x, w.r - d.x)
            }
            var hash = d.vis.count
            for v in d.vis {
                hash = hash &* 31 &+ Int(v.a) &* 7 &+ Int(v.b)
            }
            if hash != d.visHash {
                d.visHash = hash
                d.touch()
            }
        }
    }

    static func cut(_ list: inout [Seg], _ a: Float, _ b: Float) {
        var i = list.count - 1
        while i >= 0 {
            let x0 = list[i].a, x1 = list[i].b
            if !(b <= x0 || a >= x1) {
                list.remove(at: i)
                if a > x0 + 6 { list.insert(Seg(a: x0, b: a), at: i) }
                if b < x1 - 6 { list.insert(Seg(a: b, b: x1), at: i) }
            }
            i -= 1
        }
    }

    func visible(_ d: Drift, _ localX: Float) -> Bool {
        for v in d.vis where localX >= v.a && localX < v.b { return true }
        return false
    }

    /// Finds the snow surface under world point x. Returns the drift, the surface y and the column.
    func surfaceAt(_ x: Float, _ yPrev: Float, _ yNow: Float) -> (d: Drift, sy: Float, col: Int)? {
        for d in order {
            let lx = x - d.x
            if lx < 0 || lx >= Float(d.n * cw) { continue }
            if yNow < d.y - d.maxH - 4 || yPrev > d.y + 14 { continue }
            let c = Int(lx / cwf)
            if c < 0 || c >= d.n { continue }
            let sy = d.y - d.h[c]
            if yNow >= sy && yPrev <= sy + 10 && visible(d, lx) { return (d, sy, c) }
        }
        return nil
    }

    /// Adds snow (area in square points) spread over a few columns.
    func deposit(_ d: Drift, _ col: Int, _ area: Float, _ spread: Int = 1, soft: Bool = false) {
        var total: Float = 0
        for k in -spread...spread { total += Float(spread + 1 - abs(k)) }
        for k in -spread...spread {
            let c = col + k
            if c < 0 || c >= d.n { continue }
            let room: Float = 1 - d.h[c] / d.maxH
            if room <= 0 { continue }
            let share: Float = Float(spread + 1 - abs(k)) / total
            d.h[c] += area * share / cwf * min(1, room * 3)
        }
        if soft { d.touchSoft() } else { d.touch() }
    }

    /// Turns columns [a,b) of a drift into loose lumps that keep the given velocity.
    func detach(_ d: Drift, _ a0: Int, _ b0: Int, _ vx: Float, _ vy: Float, _ scatter: Float, keep: Float = 0) {
        let a = max(0, a0), b = min(d.n, b0)
        let step = max(2, Int(9 / cwf))
        var i = a
        while i < b {
            let e = min(b, i + step)
            var m: Float = 0
            var top: Float = 0
            for j in i..<e {
                let take = d.h[j] * (1 - keep)
                m += take * cwf
                top = max(top, d.h[j])
                d.h[j] -= take
            }
            if m >= 3 {
                let lx: Float = (Float(i) + Float(e - i) * 0.5) * cwf
                if visible(d, lx) {
                    let parts = m > 260 ? 3 : (m > 90 ? 2 : 1)
                    for _ in 0..<parts {
                        let px: Float = d.x + lx + rr(-3, 3)
                        let py: Float = d.y - top * rr(0.3, 0.9)
                        let pvx: Float = vx + rr(-1, 1) * scatter * 160
                        let pvy: Float = vy - rr(0, 1) * scatter * 220
                        addLump(px, py, pvx, pvy, m / Float(parts))
                    }
                }
            }
            i += step
        }
        d.touch()
    }

    func addLump(_ x: Float, _ y: Float, _ vx: Float, _ vy: Float, _ m: Float, _ powder: Bool = false) {
        if lumps.count >= 6000 { return }
        let r = clampf(sqrtf(m / 3.14) * 0.9, 1.6, 9)
        lumps.append(Lump(x: x, y: y, vx: vx, vy: vy, m: m, r: r, powder: powder, life: 0))
    }

    func addPuff(_ x: Float, _ y: Float, _ vx: Float, _ vy: Float, _ r: Float, _ life: Float) {
        if puffs.count >= 4000 { return }
        puffs.append(Puff(x: x, y: y, vx: vx, vy: vy, r: r, life: life, max: life))
    }

    func driftPhysics(_ dt: Float) {
        let mu: Float = 0.42
        for d in order {
            var mass: Float = 0
            for i in 0..<d.n { mass += d.h[i] }
            d.mass = mass * cwf
            if d.mass < 1 {
                d.u = 0
                continue
            }
            if !d.isBar {
                // yanked down faster than gravity: the snow leaves the window
                if d.ay > 1.15 * g {
                    detach(d, 0, d.n, d.pvx, d.pvy, 0.25)
                    sound("whump", 0.5, pan(d.x + d.width / 2))
                    continue
                }
                // a violent shake breaks the whole drift loose
                if abs(d.ax) > 9 * g {
                    detach(d, 0, d.n, d.pvx * 0.9, d.pvy - 60, 0.9)
                    sound("whump", 0.7, pan(d.x + d.width / 2))
                    d.u = 0
                    continue
                }
                // inertia: the snow lags behind a window that accelerates sideways
                let push: Float = -d.ax
                if d.u == 0 && abs(push) <= mu * g {
                    // friction holds it
                } else {
                    d.u += push * dt
                    let fr: Float = mu * g * dt
                    if abs(d.u) <= fr && abs(push) <= mu * g {
                        d.u = 0
                    } else {
                        d.u -= sgn(d.u) * fr
                    }
                    d.u = clampf(d.u, -2600, 2600)
                }
                if d.u != 0 { slide(d, d.u * dt) }
            }
            relax(d, dt)
        }
    }

    func slide(_ d: Drift, _ shift: Float) {
        let n = d.n
        if slideTmp.count < n { slideTmp = [Float](repeating: 0, count: n + 64) }
        for i in 0..<n { slideTmp[i] = 0 }
        let s: Float = shift / cwf
        var left: Float = 0
        var right: Float = 0
        let whole = Int(floorf(s))
        let frac: Float = s - Float(whole)
        for i in 0..<n {
            let h = d.h[i]
            if h <= 0 { continue }
            var j = i + whole
            if j < 0 { left += h * (1 - frac) } else if j >= n { right += h * (1 - frac) } else { slideTmp[j] += h * (1 - frac) }
            j += 1
            if j < 0 { left += h * frac } else if j >= n { right += h * frac } else { slideTmp[j] += h * frac }
        }
        for i in 0..<n { d.h[i] = slideTmp[i] }
        let vx: Float = d.vx + d.u * 0.75
        if left > 0.5 && visible(d, 1) { spill(d.x - 2, d.y, vx, d.vy, left * cwf) }
        if right > 0.5 && visible(d, d.width - 2) { spill(d.x + d.width + 2, d.y, vx, d.vy, right * cwf) }
        d.touch()
    }

    func spill(_ x: Float, _ y: Float, _ vx: Float, _ vy: Float, _ mass: Float) {
        var m = mass
        var guardCount = 0
        while m > 0 && guardCount < 400 {
            let part: Float = min(m, rr(20, 110))
            addLump(x + rr(-2, 2), y - rr(0, 8), vx + rr(-40, 40), vy - rr(0, 50), part, part < 30)
            m -= part
            guardCount += 1
        }
    }

    func relax(_ d: Drift, _ dt: Float) {
        // powder cannot hold a steep face: it avalanches to its neighbour, and off the ends of the ledge
        let maxStep: Float = 1.25 * cwf
        let rate: Float = min(0.5, dt * 14)
        var changed = false
        let n = d.n
        if n < 1 { return }
        for pass in 0..<2 {
            if n < 2 { break }
            for k in 0..<(n - 1) {
                let i = pass == 0 ? k : n - 2 - k
                let diff: Float = d.h[i] - d.h[i + 1]
                if diff > maxStep {
                    let m: Float = (diff - maxStep) * rate
                    d.h[i] -= m
                    d.h[i + 1] += m
                    changed = true
                } else if diff < -maxStep {
                    let m: Float = (-diff - maxStep) * rate
                    d.h[i] += m
                    d.h[i + 1] -= m
                    changed = true
                }
            }
        }
        if !d.isBar {
            let edge: Float = 0.8 * cwf
            if d.h[0] > edge {
                let m: Float = (d.h[0] - edge) * rate
                d.h[0] -= m
                edgeDust(d, d.x - 1, m)
                changed = true
            }
            if d.h[n - 1] > edge {
                let m: Float = (d.h[n - 1] - edge) * rate
                d.h[n - 1] -= m
                edgeDust(d, d.x + d.width + 1, m)
                changed = true
            }
        }
        if changed { d.touch() }
    }

    func edgeDust(_ d: Drift, _ x: Float, _ colHeight: Float) {
        dust += colHeight * cwf
        if dust > 10 {
            if visible(d, x < d.x ? 1 : d.width - 2) {
                addLump(x, d.y - 2, d.vx + rr(-12, 12), d.vy, dust, true)
            }
            dust = 0
        }
    }

    func pan(_ x: Float) -> Float {
        return clampf((x - areaL) / max(1, areaW) * 2 - 1, -1, 1)
    }

    // ------------------------------------------------------------------ loose snow

    func lumpPhysics(_ dt: Float) {
        var i = lumps.count - 1
        while i >= 0 {
            var l = lumps[i]
            let py = l.y
            let drag: Float = l.powder ? 2.2 : 0.35
            let windPart: Float = wind * (l.powder ? 0.8 : 0.15)
            l.vx += (windPart - l.vx) * min(1, drag * dt)
            l.vy += g * (l.powder ? 0.35 : 1) * dt
            if l.powder && l.vy > 240 { l.vy = 240 }
            l.x += l.vx * dt
            l.y += l.vy * dt
            l.life += dt
            var gone = l.y > areaB + 40 || l.x < areaL - 200 || l.x > areaR + 200
            if !gone && l.vy > 0 {
                if let hit = surfaceAt(l.x, py - 2, l.y + l.r * 0.5) {
                    let d = hit.d
                    deposit(d, hit.col, l.m, max(1, Int(l.r / cwf)))
                    if !l.powder {
                        let n = min(7, max(2, Int(l.m / 26) + 2))
                        let sp: Float = min(260, l.vy * 0.28)
                        for _ in 0..<n {
                            let px: Float = l.x + rr(-1, 1) * l.r
                            let py2: Float = hit.sy - rr(0, 3)
                            let pvx: Float = rr(-1, 1) * sp + d.vx
                            let pvy: Float = -rr(0.15, 0.8) * sp + d.vy
                            addPuff(px, py2, pvx, pvy, rr(2.5, 5.5), rr(0.35, 0.75))
                        }
                        if l.m > 60 && time - lastThump > 0.07 {
                            lastThump = time
                            sound("thump", clampf(l.m / 500, 0.12, 0.6), pan(l.x))
                        }
                    }
                    gone = true
                }
            }
            if gone {
                lumps[i] = lumps[lumps.count - 1]
                lumps.removeLast()
            } else {
                lumps[i] = l
            }
            i -= 1
        }

        let damp: Float = expf(-3.5 * dt)
        var j = puffs.count - 1
        while j >= 0 {
            var p = puffs[j]
            p.life -= dt
            if p.life <= 0 {
                puffs[j] = puffs[puffs.count - 1]
                puffs.removeLast()
            } else {
                p.vx *= damp
                p.vy = p.vy * damp + 120 * dt
                p.x += (p.vx + wind * 0.3) * dt
                p.y += p.vy * dt
                p.r += 9 * dt
                puffs[j] = p
            }
            j -= 1
        }
    }

    // ------------------------------------------------------------------ flakes

    func updateWind(_ dt: Float) {
        let w: Float = cfg.wind
        if time > nextGust {
            gustUntil = time + Double(rr(1.5, 4))
            nextGust = gustUntil + Double(rr(5, 16) / (0.4 + w))
            gustDir = r01() < 0.75 ? 1 : -1
        }
        let target: Float = time < gustUntil ? 1 : 0
        gust += (target - gust) * min(1, dt * 1.6)
        let t = Float(time)
        let slowA: Float = sinf(t * 0.21) * 0.5
        let slowB: Float = sinf(t * 0.063 + 1.7) * 0.5
        let slow: Float = slowA + slowB
        let steady: Float = w * (55 + 45 * slow)
        let gusty: Float = gust * gustDir * (40 + 260 * w)
        wind = steady + gusty + globeWind
    }

    func flakePhysics(_ dt: Float) {
        let t = Float(time)
        let cr: Float = 120
        let cr2: Float = cr * cr
        let stir = hasCursor && (abs(cursorVx) + abs(cursorVy)) > 60
        let decay: Float = expf(-1.6 * dt)
        let left: Float = areaL - 70
        let right: Float = areaR + 70
        let span: Float = right - left
        let depA: Float = 7.5 * depositScale
        let lands = weatherKind == .snow
        let swirl = globeSwirl > 0
        let turn: Float = sgn(cursorVx + 0.01)
        var minTop = Float.greatestFiniteMagnitude
        for d in order { minTop = min(minTop, d.y - d.maxH - 4) }

        for i in 0..<flakeCount {
            let layer = flayer[i]
            let depth: Float = layer == 2 ? 1 : (layer == 1 ? 0.7 : 0.45)
            let py = fy[i]
            particleMove(i, depth, t, dt)
            if stir && layer > 0 {
                let dx = fx[i] - cursorX, dy = fy[i] - cursorY
                let q = dx * dx + dy * dy
                if q < cr2 {
                    var f: Float = 1 - q / cr2
                    f *= f * depth
                    let k: Float = f * dt * 7
                    fex[i] += (cursorVx * 0.9 - dy * 2.2 * turn) * k
                    fey[i] += (cursorVy * 0.9 + dx * 2.2 * turn) * k
                }
            }
            if swirl { globeForce(i, dt) }
            fex[i] *= decay
            fey[i] *= decay
            if fx[i] < left { fx[i] += span } else if fx[i] > right { fx[i] -= span }
            if fy[i] > areaB + 10 {
                respawnTop(i)
                continue
            }
            if fy[i] < areaT - 200 { fy[i] = areaT - 200 }
            if layer == 2 && lands && fy[i] > py && fy[i] >= minTop {
                if let hit = surfaceAt(fx[i], py, fy[i]) {
                    if !melts(fx[i], fy[i]) {
                        deposit(hit.d, hit.col, depA * fsize[i] / 3, 1, soft: true)
                    }
                    respawnTop(i)
                }
            }
        }
    }

    func respawnTop(_ i: Int) {
        fy[i] = areaT - rr(4, 70)
        fx[i] = rr(areaL - 60, areaR + 60)
        fex[i] = 0
        fey[i] = 0
    }

    // ------------------------------------------------------------------ cursor play

    func updateCursor(_ dt: Float) {
        let px = rawCursorX, py = rawCursorY
        if !hasCursor {
            lastCx = px
            lastCy = py
            hasCursor = true
        }
        let vx: Float = (px - lastCx) / dt
        let vy: Float = (py - lastCy) / dt
        cursorVx += (vx - cursorVx) * 0.5
        cursorVy += (vy - cursorVy) * 0.5
        let ox = lastCx, oy = lastCy
        lastCx = px
        lastCy = py
        cursorX = px
        cursorY = py
        if px != ox || py != oy { plough(px, py, vx, vy) }
        detectShake(vx)
    }

    /// The cursor is a small ball that snow cannot occupy: moving it through a drift pushes, scoops or flicks the snow.
    func plough(_ x1: Float, _ y1: Float, _ vx: Float, _ vy: Float) {
        let rad: Float = 12
        let speed: Float = sqrtf(vx * vx + vy * vy)
        for d in order {
            if d.mass < 2 { continue }
            if y1 + rad < d.y - d.maxH - 2 || y1 - rad > d.y + 4 { continue }
            let lx: Float = x1 - d.x
            if lx < -rad || lx > d.width + rad { continue }
            let c0 = max(0, Int((lx - rad) / cwf))
            let c1 = min(d.n - 1, Int((lx + rad) / cwf))
            if c1 < c0 { continue }
            var moved: Float = 0
            for c in c0...c1 {
                let dx: Float = (Float(c) + 0.5) * cwf - lx
                let half: Float = sqrtf(max(0, rad * rad - dx * dx))
                let ballBottom = y1 + half, ballTop = y1 - half
                let top = d.y - d.h[c]
                if ballBottom <= top || ballTop >= d.y { continue }      // ball not in the snow here
                let allowed: Float = max(0, d.y - ballBottom)             // snow may remain under the ball
                let take: Float = d.h[c] - allowed
                if take <= 0.2 { continue }
                d.h[c] = allowed
                moved += take * cwf
            }
            if moved <= 0 { continue }
            d.touch()
            let dir = vx > 0 ? 1 : -1
            if speed > 850 || vy < -420 {
                // flick or scoop: the snow flies with the cursor
                var m = moved
                var guardCount = 0
                while m > 0 && guardCount < 200 {
                    let part: Float = min(m, rr(14, 60))
                    let lx2: Float = x1 + rr(-0.5, 0.5) * rad
                    let ly2: Float = min(y1, d.y - 2)
                    let lvx: Float = vx * rr(0.45, 0.8)
                    let lvy: Float = vy * rr(0.4, 0.75) - rr(40, 200)
                    addLump(lx2, ly2, lvx, lvy, part, part < 22)
                    m -= part
                    guardCount += 1
                }
                if time - lastThump > 0.12 {
                    lastThump = time
                    sound("swish", clampf(moved / 900, 0.08, 0.35), pan(x1))
                }
            } else if abs(vx) > abs(vy) * 0.5 {
                // plough: pile it up just ahead of the cursor
                let ahead: Float = lx + Float(dir) * (rad + cwf * 1.5)
                let tc = Int(floorf(ahead / cwf))
                if tc < 0 || tc >= d.n {
                    spill(tc < 0 ? d.x - 2 : d.x + d.width + 2, d.y, vx * 0.5, 0, moved)
                } else {
                    d.h[tc] += moved * 0.6 / cwf
                    let t2 = min(d.n - 1, max(0, tc + dir))
                    d.h[t2] += moved * 0.4 / cwf
                }
                if time - lastThump > 0.25 && moved > 30 {
                    lastThump = time
                    sound("crunch", 0.16, pan(x1))
                }
            } else {
                // pressed straight down: squeezed out to both sides
                let a = Int(floorf((lx - rad - cwf) / cwf))
                let b = Int(floorf((lx + rad + cwf) / cwf))
                if a >= 0 && a < d.n { d.h[a] += moved * 0.5 / cwf }
                if b >= 0 && b < d.n { d.h[b] += moved * 0.5 / cwf }
            }
        }
    }

    // ------------------------------------------------------------------ frame

    func step(_ dt: Float) {
        frame += 1
        time += Double(dt)
        let target = targetFlakes()
        if target != flakeCount {
            if target < flakeCount { flakeCount = target } else { resizeFlakes() }
        }
        updateWind(dt)
        syncDrifts(dt)
        computeVisibility()
        updateCursor(dt)
        driftPhysics(dt)
        flakePhysics(dt)
        lumpPhysics(dt)
        featureStep(dt)
    }
}
