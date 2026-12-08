import Foundation

/// Weather kinds, city weather, the globe shake, Santa and presents, the plough, bury,
/// the fireplace and fairy lights, and the list of pictures for each frame.
extension World {

    /// Asks for something to happen on the next frame: "globe", "santa", "plough" or "bury".
    func run(_ cmd: String) { commands.append(cmd) }

    func loadPictures() {
        imgPresents = [Art.pic("sprites/present_red.png"), Art.pic("sprites/present_green.png"), Art.pic("sprites/present_gold.png")]
        imgPresentOpen = Art.pic("sprites/present_open.png")
        let giftNames = ["orn_bauble_red", "orn_bauble_gold", "orn_bauble_blue", "orn_candycane", "orn_bell", "orn_gingerbread", "orn_star", "orn_minigift"]
        imgGifts = []
        for name in giftNames {
            let id = Art.pic("sprites/" + name + ".png")
            if Art.has(id) { imgGifts.append(id) }
        }
        imgSanta = Art.pic("sprites/santa.png")
        imgPlough = Art.pic("sprites/plough.png")
        imgFireplace = Art.pic("sprites/fireplace.png")
        imgLeaves = [Art.pic("sprites/leaf_1.png"), Art.pic("sprites/leaf_2.png"), Art.pic("sprites/leaf_3.png")]
        imgPetal = Art.pic("sprites/petal.png")
        imgLeafDot = Art.shape("hard", 0.85, 0.45, 0.12)
        imgPetalDot = Art.shape("hard", 1.0, 0.72, 0.82)
        imgRain = Art.shape("streak", 0.75, 0.85, 1.0)
        imgFlyGlow = Art.shape("glow", 0.85, 1.0, 0.35)
        imgFlyDot = Art.shape("dot16", 1.0, 1.0, 0.75)
        imgMist = Art.shape("glow", 0.92, 0.95, 1.0)
        imgEmber = Art.shape("dot8", 1.0, 0.6, 0.2)
        imgFlameCore = Art.shape("dot32", 1.0, 0.85, 0.45)
        imgFlameGlow = []
        for q in 0..<5 {
            let k: Float = Float(q) / 4
            imgFlameGlow.append(Art.shape("glow", 1.0, 0.35 + 0.45 * k, 0.05 + 0.3 * k * k))
        }
        imgFireGlow = Art.shape("glow", 1.0, 0.55, 0.2)
        let cols: [[Float]] = [[1, 0.25, 0.15], [1, 0.75, 0.2], [0.25, 0.95, 0.4], [0.3, 0.6, 1], [1, 0.45, 0.85]]
        imgLightGlow = []
        imgLightDot = []
        for c in cols {
            imgLightGlow.append(Art.shape("glow", c[0], c[1], c[2]))
            imgLightDot.append(Art.shape("hard", c[0] * 0.7 + 0.3, c[1] * 0.7 + 0.3, c[2] * 0.7 + 0.3))
        }
    }

    // =========================================================== weather particles

    func weatherCount() -> Int {
        let area: Float = clampf(areaW * areaH / (1707 * 960), 0.5, 4)
        var n: Float = 600
        switch weatherKind {
        case .rain: n = 520
        case .storm: n = 900
        case .leaves: n = 70
        case .petals: n = 110
        case .fireflies: n = 60
        case .meteors: n = 90
        case .mist: n = 46
        case .snow: n = 600
        }
        return Int(area * n)
    }

    func initParticle(_ i: Int, _ layer: UInt8) {
        let lf = Float(layer)
        switch weatherKind {
        case .rain, .storm:
            fsize[i] = rr(9, 17) * (0.5 + lf * 0.25)
            fvy[i] = rr(900, 1350) * (0.6 + lf * 0.2)
            falpha[i] = 0.16 + lf * 0.13
            return
        case .leaves:
            fsize[i] = rr(13, 22)
            fvy[i] = rr(45, 95)
            falpha[i] = 1
            flayer[i] = UInt8(min(2, Int(r01() * 3)))
            return
        case .petals:
            fsize[i] = rr(6, 11)
            fvy[i] = rr(35, 75)
            falpha[i] = 0.95
            return
        case .fireflies:
            fsize[i] = rr(5, 10)
            fvy[i] = 0
            falpha[i] = 1
            fy[i] = rr(areaT + areaH * 0.25, areaB)
            return
        case .meteors:
            fsize[i] = rr(0.8, 1.8)
            fvy[i] = 0
            falpha[i] = rr(0.2, 0.8)
            fy[i] = rr(areaT, areaT + areaH * 0.7)
            return
        case .mist:
            fsize[i] = rr(170, 380)
            fvy[i] = 0
            falpha[i] = rr(0.03, 0.075)
            fy[i] = rr(areaT + areaH * 0.35, areaB)
            return
        case .snow:
            break
        }
        if layer == 2 {
            fsize[i] = rr(2.3, 4.3)
            fvy[i] = rr(70, 125)
            falpha[i] = 0.95
        } else if layer == 1 {
            fsize[i] = rr(1.5, 2.7)
            fvy[i] = rr(45, 78)
            falpha[i] = 0.7
        } else {
            fsize[i] = rr(1.0, 1.8)
            fvy[i] = rr(26, 46)
            falpha[i] = 0.42
        }
    }

    func particleMove(_ i: Int, _ depth: Float, _ t: Float, _ dt: Float) {
        let ph = fphase[i]
        switch weatherKind {
        case .rain, .storm:
            fx[i] += (wind * 1.4 + fex[i]) * dt
            fy[i] += fvy[i] * dt
        case .leaves, .petals:
            let sway: Float = sinf(ph + t * 1.3)
            let tumble: Float = 0.65 + 0.5 * abs(cosf(ph + t * 1.3))
            fx[i] += (wind * 1.1 + sway * 70 + fex[i]) * dt
            fy[i] += (fvy[i] * tumble + fey[i]) * dt
        case .fireflies:
            let wx: Float = sinf(ph * 3 + t * 0.7) * 28
            let wy: Float = cosf(ph * 5 + t * 0.53) * 20
            fx[i] += (wx + fex[i]) * dt
            fy[i] += (wy + fey[i]) * dt
            if fy[i] > areaB - 4 { fy[i] = areaB - 4 }
        case .meteors:
            break
        case .mist:
            let k: Float = 0.4 + Float(i & 3) * 0.3
            fx[i] += (10 + wind * 0.25) * dt * k
        case .snow:
            let rate: Float = 0.9 + Float(i & 7) * 0.12
            let flutter: Float = sinf(ph + t * rate) * 20 * depth
            let bob: Float = 1 + 0.16 * sinf(t * 1.3 + ph * 2)
            fx[i] += (wind * depth + flutter + fex[i]) * dt
            fy[i] += (fvy[i] * bob + fey[i]) * dt
        }
    }

    func put(_ list: Int, _ s: Sprite) {
        if list == 0 { back.append(s) } else if list == 1 { mid.append(s) } else { front.append(s) }
    }

    func dot(_ list: Int, _ x: Float, _ y: Float, _ half: Float, _ img: Int, _ a: Float) {
        put(list, Sprite(x: x, y: y, hw: half, hh: half, img: img, a: a, rot: 0))
    }

    /// A picture placed by its bottom centre, like the Windows app does.
    func pic(_ list: Int, _ img: Int, _ cx: Float, _ bottomY: Float, _ w: Float, rot: Float = 0, op: Float = 1, anchorY: Float = 1) {
        if img < 0 || img >= Art.sizes.count { return }
        let sz = Art.sizes[img]
        if sz.width <= 0 { return }
        let h: Float = w * Float(sz.height / sz.width)
        let cy: Float = bottomY - h * anchorY + h * 0.5
        put(list, Sprite(x: cx, y: cy, hw: w * 0.5, hh: h * 0.5, img: img, a: op, rot: rot))
    }

    func emitParticle(_ i: Int, _ list: Int) {
        let sz = fsize[i], x = fx[i], y = fy[i]
        let t = Float(time)
        switch weatherKind {
        case .rain, .storm:
            put(list, Sprite(x: x, y: y - sz * 1.1, hw: 1.1, hh: sz * 1.1, img: imgRain, a: falpha[i], rot: 0))
        case .leaves, .petals:
            let turn: Float = fphase[i] + sinf(t * 1.3 + fphase[i]) * 1.1
            var img = weatherKind == .petals ? imgPetal : imgLeaves[Int(flayer[i]) % 3]
            if Art.has(img) {
                pic(list, img, x, y, sz * 2, rot: turn, op: falpha[i], anchorY: 0.5)
            } else {
                img = weatherKind == .petals ? imgPetalDot : imgLeafDot
                put(list, Sprite(x: x, y: y, hw: sz * 0.5, hh: sz * 0.3, img: img, a: falpha[i] * 0.9, rot: turn))
            }
        case .fireflies:
            let rate: Float = 1.2 + Float(i % 5) * 0.3
            let swing: Float = sinf(t * rate + fphase[i] * 4)
            let beat: Float = 0.5 + 0.5 * swing
            let p: Float = beat * beat * beat
            dot(list, x, y, sz * 2.4, imgFlyGlow, 0.5 * p)
            dot(list, x, y, sz * 0.32, imgFlyDot, p)
        case .meteors:
            let rate: Float = 0.8 + Float(i % 7) * 0.2
            let swing: Float = sinf(t * rate + fphase[i] * 9)
            let tw: Float = 0.55 + 0.45 * swing
            dot(list, x, y, sz * 1.6, Art.star, falpha[i] * tw)
        case .mist:
            dot(list, x, y, sz, imgMist, falpha[i])
        case .snow:
            dot(list, x, y, sz * 0.8, Art.dotFor(sz * 3.2), falpha[i])
        }
    }

    func weatherStep(_ dt: Float) {
        var want: Weather = cfg.weather == "city" ? cityKind : Weather.named(cfg.weather)
        if buryActive { want = .snow }
        if want != weatherKind {
            weatherKind = want
            flakeCount = 0
            resizeFlakes()
            meteors.removeAll()
        }
        let wet = weatherKind == .rain || weatherKind == .storm
        loopSound("rain", wet ? 0.22 : 0)
        let windy = weatherKind == .snow && cfg.wind > 0.75
        loopSound("wind", windy ? (cfg.wind - 0.75) * 0.5 : 0)

        if weatherKind == .meteors {
            if time > nextMeteor {
                nextMeteor = time + Double(rr(1.5, 6))
                let a: Float = rr(0.35, 0.75)
                let sp: Float = rr(900, 1500)
                let side: Float = r01() < 0.5 ? -1 : 1
                let life: Float = rr(0.6, 1.1)
                meteors.append(Meteor(x: rr(areaL, areaR), y: areaT + rr(0, areaH * 0.35),
                                      vx: cosf(a) * sp * side, vy: sinf(a) * sp, life: life, max: life))
            }
            var i = meteors.count - 1
            while i >= 0 {
                var m = meteors[i]
                m.x += m.vx * dt
                m.y += m.vy * dt
                m.life -= dt
                if m.life <= 0 { meteors.remove(at: i) } else { meteors[i] = m }
                i -= 1
            }
        }
        if weatherKind == .storm && time > nextBolt {
            nextBolt = time + Double(rr(7, 20))
            flash = 1
            sound("thunder", 0.5, rr(-0.6, 0.6))
        }
        flash = max(0, flash - dt * 2.8)

        // snow does not last in other weather
        if weatherKind != .snow && (frame & 3) == 0 {
            let melt: Float = (wet ? 5 : 1.2) * dt * 4
            for d in order {
                if d.mass < 1 { continue }
                for c in 0..<d.n where d.h[c] > 0 {
                    d.h[c] = max(0, d.h[c] - melt)
                }
                d.touchSoft()
            }
        }
        cityStep()
    }

    // ---- weather that follows a city (open-meteo.com, no key, no account)

    func setCity(_ name: String) {
        cityNote = "Looking it up..."
        var comps = URLComponents(string: "https://geocoding-api.open-meteo.com/v1/search")
        comps?.queryItems = [URLQueryItem(name: "count", value: "1"), URLQueryItem(name: "name", value: name)]
        guard let url = comps?.url else {
            cityNote = "Could not find that city"
            return
        }
        var req = URLRequest(url: url)
        req.timeoutInterval = 10
        let world = self
        let task = URLSession.shared.dataTask(with: req) { data, _, _ in
            let parsed = World.parseCity(data)
            DispatchQueue.main.async {
                world.cityFound(parsed.name, parsed.lat, parsed.lon, parsed.online)
            }
        }
        task.resume()
    }

    static func parseCity(_ data: Data?) -> (name: String?, lat: Double, lon: Double, online: Bool) {
        guard let data = data, let obj = try? JSONSerialization.jsonObject(with: data, options: []),
              let root = obj as? [String: Any] else { return (nil, 0, 0, false) }
        guard let results = root["results"] as? [[String: Any]], let r = results.first,
              let name = r["name"] as? String,
              let lat = (r["latitude"] as? NSNumber)?.doubleValue,
              let lon = (r["longitude"] as? NSNumber)?.doubleValue else { return (nil, 0, 0, true) }
        return (name, lat, lon, true)
    }

    func cityFound(_ name: String?, _ lat: Double, _ lon: Double, _ online: Bool) {
        guard let name = name else {
            cityNote = online ? "Could not find that city" : "No internet connection"
            return
        }
        cfg.city = name
        cfg.cityLat = lat
        cfg.cityLon = lon
        cfg.weather = "city"
        cityNote = nil
        cityCheckAt = 0
        cfg.save()
    }

    func cityStep() {
        if cfg.weather != "city" || cfg.city.isEmpty || cityBusy || time < cityCheckAt { return }
        cityBusy = true
        cityCheckAt = time + 1800
        let lat = String(format: "%.4f", cfg.cityLat)
        let lon = String(format: "%.4f", cfg.cityLon)
        let text = "https://api.open-meteo.com/v1/forecast?latitude=" + lat + "&longitude=" + lon + "&current=weather_code,temperature_2m,is_day"
        guard let url = URL(string: text) else {
            cityBusy = false
            return
        }
        var req = URLRequest(url: url)
        req.timeoutInterval = 10
        let world = self
        let task = URLSession.shared.dataTask(with: req) { data, _, _ in
            let parsed = World.parseForecast(data)
            DispatchQueue.main.async {
                world.forecastFound(parsed.ok, parsed.code, parsed.temp, parsed.day)
            }
        }
        task.resume()
    }

    static func parseForecast(_ data: Data?) -> (ok: Bool, code: Int, temp: Double, day: Bool) {
        guard let data = data, let obj = try? JSONSerialization.jsonObject(with: data, options: []),
              let root = obj as? [String: Any], let cur = root["current"] as? [String: Any],
              let code = (cur["weather_code"] as? NSNumber)?.intValue,
              let temp = (cur["temperature_2m"] as? NSNumber)?.doubleValue else { return (false, 0, 0, true) }
        let day = ((cur["is_day"] as? NSNumber)?.intValue ?? 1) == 1
        return (true, code, temp, day)
    }

    /// Same mapping as the Windows app.
    static func kindFor(code: Int, temp: Double, day: Bool) -> Weather {
        if (code >= 71 && code <= 77) || code == 85 || code == 86 { return .snow }
        if code >= 95 { return .storm }
        if (code >= 51 && code <= 67) || (code >= 80 && code <= 82) { return .rain }
        if code == 45 || code == 48 { return .mist }
        if !day && code <= 1 { return temp >= 18 ? .fireflies : .meteors }
        if temp <= 2 { return .snow }
        if temp <= 14 { return .leaves }
        return .petals
    }

    func forecastFound(_ ok: Bool, _ code: Int, _ temp: Double, _ day: Bool) {
        cityBusy = false
        if !ok {
            cityCheckAt = time + 120
            cityNow = "offline"
            return
        }
        let k = World.kindFor(code: code, temp: temp, day: day)
        cityKind = k
        cityNow = k.name + ", " + String(Int(temp.rounded())) + "\u{00B0}C"
    }

    // =========================================================== snow globe shake

    func startGlobe() {
        if time < globeCooldown { return }
        globeCooldown = time + 3.5
        globeSwirl = 2.6
        sound("globe", 0.8, 0)
        let cx: Float = areaL + areaW / 2
        for d in order {
            let midX: Float = d.x + d.width / 2
            let vx: Float = (cx - midX) * 0.6 + rr(-300, 300)
            detach(d, 0, d.n, vx, -rr(700, 1500), 1.2)
        }
    }

    func globeForce(_ i: Int, _ dt: Float) {
        let cx: Float = areaL + areaW / 2
        let cy: Float = areaT + areaH / 2
        let dx: Float = fx[i] - cx
        let dy: Float = fy[i] - cy
        let len: Float = sqrtf(dx * dx + dy * dy) + 1
        let a: Float = 1500 * min(1, globeSwirl)
        let k: Float = dt * 3.2
        fex[i] += (-dy / len * a - dx / len * a * 0.15) * k
        fey[i] += (dx / len * a * 0.55 - a * 0.75) * k
    }

    func detectShake(_ vx: Float) {
        if leftDown {                       // dragging something: not a globe shake
            reversals = 0
            return
        }
        let dir: Float = abs(vx) > 1400 ? sgn(vx) : 0
        if dir != 0 && dir != lastDir {
            if time > reversalWindow {
                reversals = 0
                reversalWindow = time + 0.9
            }
            lastDir = dir
            reversals += 1
            if reversals >= 6 {
                reversals = 0
                startGlobe()
            }
        }
    }

    // =========================================================== Santa and presents

    func thingBaseY(_ o: Thing) -> Float {
        let d = o.on
        if d.n < 1 { return d.drawY }
        let c = min(d.n - 1, max(0, Int(o.localX / cwf)))
        return d.drawY - d.h[c] * 0.45
    }

    func presentImage(_ style: Int) -> Int {
        if style >= 0 && style < imgPresents.count && Art.has(imgPresents[style]) { return imgPresents[style] }
        return imgPresents.isEmpty ? -1 : imgPresents[0]
    }

    func startSanta() {
        if santaOn { return }
        santaOn = true
        santaDropped = false
        santaX = areaL - 320
        var top: Float = areaT
        var height: Float = areaH
        if let p = Desktop.screens.first {
            top = p.t
            height = p.h
        }
        santaY = top + height * 0.16
        var targets: [Drift] = []
        for d in order where !d.vis.isEmpty && d.width > 200 { targets.append(d) }
        if targets.isEmpty {
            santaDropX = areaL + areaW * 0.5
        } else {
            let d = targets[min(targets.count - 1, Int(r01() * Float(targets.count)))]
            let v = d.vis[min(d.vis.count - 1, Int(r01() * Float(d.vis.count)))]
            santaDropX = d.x + rr(v.a + 20, max(v.a + 21, v.b - 20))
        }
        loopSound("santa", 0.5)
    }

    func santaStep(_ dt: Float) {
        if cfg.santaVisits && time > nextSanta {
            nextSanta = time + Double(rr(900, 1800))
            startSanta()
        }
        if santaOn {
            santaX += 430 * dt
            if !santaDropped && santaX + 60 >= santaDropX {
                santaDropped = true
                let y: Float = santaY + 50 + sinf(santaX * 0.004) * 26
                falling.append(Falling(x: santaDropX, y: y, vx: 60, vy: 0, rot: 0, style: min(2, Int(r01() * 3))))
            }
            if santaX > areaR + 340 {
                santaOn = false
                loopSound("santa", 0)
            }
        }

        var i = falling.count - 1
        while i >= 0 {
            var f = falling[i]
            let py = f.y
            f.vy += g * 0.45 * dt
            f.vx *= expf(-1.2 * dt)
            f.x += f.vx * dt
            f.y += f.vy * dt
            f.rot = sinf(Float(time) * 6) * 0.2
            if let hit = surfaceAt(f.x, py - 4, f.y + 14) {
                attached.append(Thing(on: hit.d, localX: f.x - hit.d.x, style: f.style))
                sound("present_drop", 0.7, pan(f.x))
                for _ in 0..<6 {
                    addPuff(f.x + rr(-12, 12), hit.sy, rr(-90, 90), -rr(20, 110), rr(3, 6), rr(0.4, 0.8))
                }
                falling.remove(at: i)
            } else if f.y > areaB + 60 {
                falling.remove(at: i)
            } else {
                falling[i] = f
            }
            i -= 1
        }

        // click a present to open it (the click still reaches whatever is under it)
        let down = leftDown
        if down && !wasDown {
            for o in attached {
                if o.opening { continue }
                let x: Float = o.on.x + o.localX
                let y: Float = thingBaseY(o)
                let half: Float = 22
                if abs(cursorX - x) < half && cursorY > y - half * 2.1 && cursorY < y + 4 {
                    o.opening = true
                    o.openT = 0
                    if !imgGifts.isEmpty {
                        o.gift = imgGifts[min(imgGifts.count - 1, Int(r01() * Float(imgGifts.count)))]
                        floaties.append(Floaty(x: x, y: y - half, age: 0, img: o.gift))
                    }
                    sound("present_open", 0.8, pan(x))
                    cfg.presentsOpened += 1
                    break
                }
            }
        }
        wasDown = down

        var k = attached.count - 1
        while k >= 0 {
            let o = attached[k]
            o.age += dt
            if o.opening {
                o.openT += dt
                if o.openT < 0.6 && (frame & 1) == 0 {
                    let px: Float = o.on.x + o.localX + rr(-14, 14)
                    let py: Float = thingBaseY(o) - rr(10, 40)
                    addPuff(px, py, rr(-120, 120), -rr(60, 260), rr(2, 4), rr(0.4, 0.9))
                }
                if o.openT > 2.4 { attached.remove(at: k) }
            }
            k -= 1
        }

        var j = floaties.count - 1
        while j >= 0 {
            var f = floaties[j]
            f.age += dt
            f.y -= 46 * dt * max(0, 1 - f.age * 0.45)
            if f.age > 2.6 { floaties.remove(at: j) } else { floaties[j] = f }
            j -= 1
        }
    }

    // =========================================================== plough, bury

    func startPlough(_ scale: Float) {
        guard let b = bar, !ploughOn else { return }
        ploughOn = true
        ploughScale = scale
        ploughX = b.x - 130 * scale
        loopSound("plough", 0.4)
    }

    func ploughStep(_ dt: Float) {
        let b = bar
        if ploughOn, let b = b {
            let big = ploughScale > 1
            ploughX += (big ? 520 : 250) * dt
            let blade: Float = ploughX + 112 * ploughScale - b.x
            let c1 = min(b.n, max(0, Int(blade / cwf)))
            let c0 = max(0, c1 - max(3, Int(40 / cwf)))
            var m: Float = 0
            if c1 > c0 {
                for c in c0..<c1 {
                    m += b.h[c] * cwf
                    b.h[c] = 0
                }
            }
            if m > 0 {
                b.touch()
                let n = min(big ? 14 : 5, max(1, Int(m / 120)))
                for _ in 0..<n {
                    let lx: Float = b.x + blade + rr(0, 14)
                    let ly: Float = b.y - rr(4, 40) * ploughScale
                    let lvy: Float = -rr(300, 900) * (big ? 1.4 : 1)
                    addLump(lx, ly, rr(250, 700), lvy, min(m / Float(n), 420), r01() < 0.3)
                }
            }
            if ploughX > b.x + b.width + 40 {
                ploughOn = false
                loopSound("plough", 0)
                if buryDig {
                    buryDig = false
                    buryActive = false
                    depositScale = 1
                    for c in 0..<b.n { b.h[c] = min(b.h[c], 3) }
                    b.touch()
                }
            }
        } else if ploughOn {
            ploughOn = false
            loopSound("plough", 0)
        }

        if buryActive && !buryDig, let b = b {
            var lowest = Float.greatestFiniteMagnitude
            var c = 0
            while c < b.n {
                lowest = min(lowest, b.h[c])
                c += 8
            }
            let full: Float = b.y - b.screenTop + 30
            // snowfall alone would take minutes: the pile also rises on its own, unevenly, like a filling globe
            let rise: Float = full / 13 * dt
            let t = Float(time)
            for c in 0..<b.n {
                let swing: Float = sinf(Float(c) * 0.021 + t * 0.7)
                let wave: Float = 0.8 + 0.4 * swing
                b.h[c] = min(full, b.h[c] + rise * wave)
            }
            b.touch()
            if lowest >= full - 2 || time - buryStart > 22 {
                buryDig = true
                startPlough(4.2)
            }
        } else if buryActive && b == nil {
            buryActive = false
            buryDig = false
        }
    }

    // =========================================================== fireplace

    func loadFireBox() {
        var box: [Float] = [0.3, 0.42, 0.4, 0.4]
        if Art.has(imgFireplace), let u = Art.url("sprites/fireplace_meta.txt"), let text = try? String(contentsOf: u, encoding: .utf8) {
            var nums: [Float] = []
            var cur = ""
            for ch in text {
                if ch.isNumber || ch == "." {
                    cur.append(ch)
                } else if !cur.isEmpty {
                    if let v = Float(cur) { nums.append(v) }
                    cur = ""
                }
            }
            if !cur.isEmpty, let v = Float(cur) { nums.append(v) }
            let sz = Art.sizes[imgFireplace]
            if nums.count >= 4 && sz.width > 0 && sz.height > 0 {
                let pw = Float(sz.width), ph = Float(sz.height)
                box = [nums[0] / pw, nums[1] / ph, nums[2] / pw, nums[3] / ph]
            }
        }
        fireBox = box
    }

    func fireStep(_ dt: Float) {
        let b = bar
        fireReady = cfg.fireplace && b != nil && !buryActive
        loopSound("fire", fireReady ? 0.32 : 0)
        guard fireReady, let b = b else {
            flames.removeAll(keepingCapacity: true)
            return
        }
        if fireBox == nil { loadFireBox() }
        let box: [Float] = fireBox ?? [0.3, 0.42, 0.4, 0.4]
        fireH = 190
        var aspect: Float = 600.0 / 520.0
        if Art.has(imgFireplace) {
            let sz = Art.sizes[imgFireplace]
            if sz.height > 0 { aspect = Float(sz.width / sz.height) }
        }
        fireW = fireH * aspect
        fireX = b.x + b.width * 0.7 - fireW / 2
        fireY = b.y - fireH + 2
        let ox: Float = fireX + box[0] * fireW
        let oy: Float = fireY + box[1] * fireH
        let ow: Float = box[2] * fireW
        let oh: Float = box[3] * fireH

        flameAcc += dt * 180
        var made = 0
        while flameAcc >= 1 && made < 12 {
            flameAcc -= 1
            made += 1
            let life: Float = rr(0.35, 0.75)
            flames.append(Flame(x: ox + ow * rr(0.18, 0.82), y: oy + oh * rr(0.78, 0.95), vx: rr(-10, 10), vy: -rr(60, 150),
                                life: life, max: life, r: rr(9, 17), ember: false))
        }
        if flameAcc > 12 { flameAcc = 0 }
        if r01() < dt * 5 {
            let life: Float = rr(0.8, 1.6)
            flames.append(Flame(x: ox + ow * rr(0.2, 0.8), y: oy + oh * 0.5, vx: rr(-40, 40), vy: -rr(120, 260),
                                life: life, max: life, r: rr(1.2, 2.2), ember: true))
        }
        let shrink: Float = expf(-1.4 * dt)
        var i = flames.count - 1
        while i >= 0 {
            var f = flames[i]
            f.life -= dt
            f.x += (f.vx + (f.ember ? wind * 0.3 : 0)) * dt
            f.y += f.vy * dt
            if !f.ember {
                f.r *= shrink
                f.vx += (ox + ow / 2 - f.x) * 3 * dt
            }
            if f.life <= 0 {
                flames[i] = flames[flames.count - 1]
                flames.removeLast()
            } else {
                flames[i] = f
            }
            i -= 1
        }

        // warmth: snow near the fire melts away
        let cx: Float = fireX + fireW / 2
        let rad: Float = 250
        if (frame & 1) == 0 {
            for d in order {
                if d.mass < 1 || abs(d.y - (b.y - 60)) > rad { continue }
                let c0 = max(0, Int((cx - rad - d.x) / cwf))
                let c1 = min(d.n - 1, Int((cx + rad - d.x) / cwf))
                if c1 < c0 { continue }
                var any = false
                for c in c0...c1 where d.h[c] > 0 {
                    let q: Float = 1 - abs(d.x + Float(c) * cwf - cx) / rad
                    if q <= 0 { continue }
                    d.h[c] = max(0, d.h[c] - q * q * 16 * dt)
                    any = true
                }
                if any { d.touchSoft() }
            }
        }
    }

    func melts(_ x: Float, _ y: Float) -> Bool {
        if !fireReady { return false }
        let dx: Float = x - (fireX + fireW / 2)
        let dy: Float = y - (fireY + fireH * 0.6)
        return dx * dx + dy * dy < 200 * 200
    }

    // =========================================================== per frame

    func featureStep(_ dt: Float) {
        let todo = commands
        commands.removeAll()
        for c in todo {
            switch c {
            case "globe": startGlobe()
            case "santa": startSanta()
            case "plough": startPlough(1)
            case "bury":
                if !buryActive && bar != nil {
                    buryActive = true
                    buryDig = false
                    buryStart = time
                    sound("bury", 0.7, 0)
                }
            default: break
            }
        }
        if globeSwirl > 0 { globeSwirl = max(0, globeSwirl - dt) }
        weatherStep(dt)
        santaStep(dt)
        ploughStep(dt)
        fireStep(dt)
    }

    var lively: Bool {
        return !lumps.isEmpty || !puffs.isEmpty || santaOn || ploughOn || !falling.isEmpty || globeSwirl > 0 || buryActive
    }

    /// Called while nothing is drawn (paused, or an app is fullscreen): quiet the loops.
    func idle() {
        for name in ["fire", "rain", "wind", "santa", "plough"] { loopSound(name, 0) }
    }

    // =========================================================== pictures for this frame

    /// Used by the overlay when it paints a drift: the crest is a little uneven, like real powder.
    func smooth(_ d: Drift, _ c: Int) -> Float {
        let h = d.h[c]
        let l = c > 0 ? d.h[c - 1] : h
        let r = c < d.n - 1 ? d.h[c + 1] : h
        let s: Float = (l + 2 * h + r) * 0.25
        return s + (hash01(c, 3) - 0.5) * 1.7 * min(1, s / 3)
    }

    func buildFrame() {
        back.removeAll(keepingCapacity: true)
        mid.removeAll(keepingCapacity: true)
        front.removeAll(keepingCapacity: true)
        let t = Float(time)
        let pictures = weatherKind == .leaves || weatherKind == .petals

        // far and middle flakes fall behind the drifts
        if !pictures {
            for i in 0..<flakeCount where flayer[i] < 2 { emitParticle(i, 0) }
        }

        // between the drifts and the near snow: fireplace, presents, plough
        if fireReady { pic(1, imgFireplace, fireX + fireW / 2, fireY + fireH, fireW) }
        for o in attached {
            if o.on.seen != frame || !visible(o.on, o.localX) { continue }
            let x: Float = o.on.drawX + o.localX
            let y: Float = thingBaseY(o)
            if o.opening {
                let pop: Float = 1 + 0.25 * sinf(min(1, o.openT * 3) * Float.pi)
                let fade: Float = clampf(2.4 - o.openT, 0, 1)
                let img = Art.has(imgPresentOpen) ? imgPresentOpen : presentImage(o.style)
                pic(1, img, x, y + 3, 46 * pop, rot: 0, op: fade)
            } else {
                let pop: Float = 1 + 0.03 * sinf(o.age * 3)
                pic(1, presentImage(o.style), x, y + 3, 46 * pop)
            }
        }
        if ploughOn, let b = bar {
            pic(1, imgPlough, ploughX + 60 * ploughScale, b.drawY + 3, 120 * ploughScale, rot: sinf(t * 30) * 0.008)
        }

        // near flakes first, so each keeps the same slot from frame to frame
        if !pictures {
            for i in 0..<flakeCount where flayer[i] == 2 { emitParticle(i, 2) }
        }
        for l in lumps {
            let a: Float = l.powder ? 0.55 : 0.96
            dot(2, l.x, l.y, l.r * 1.25, Art.dotFor(l.r * 5), a)
            if !l.powder { dot(2, l.x - l.vx * 0.012, l.y - l.vy * 0.012, l.r * 0.9, Art.dot16, 0.5) }
        }
        for p in puffs {
            dot(2, p.x, p.y, p.r, Art.dot32, 0.42 * (p.life / p.max))
        }

        // sparkles on the snow
        for d in order {
            if d.mass < 2 { continue }
            for v in d.vis {
                let c0 = max(0, Int(ceilf(v.a / cwf)))
                let c1 = min(d.n - 1, Int(v.b / cwf) - 1)
                if c1 < c0 { continue }
                for c in c0...c1 {
                    if hash01(c, 7) <= 0.93 { continue }
                    let h = d.h[c]
                    if h <= 3 { continue }
                    let hx = hash01(c, 11)
                    let tw: Float = sinf(t * (1.4 + hx) + hx * 50)
                    if tw <= 0.72 { continue }
                    let x: Float = d.drawX + (Float(c) + 0.5) * cwf + (hx - 0.5) * cwf
                    let y: Float = d.drawY - h * (0.25 + 0.6 * hash01(c, 9))
                    dot(2, x, y, 3.2, Art.star, (tw - 0.72) * 3.2)
                }
            }
        }

        // fairy lights along window tops
        if cfg.fairyLights && imgLightGlow.count == 5 {
            let step: Float = 30
            for d in order where !d.isBar {
                let n = Int(d.width / step)
                if n < 1 { continue }
                let pad: Float = (d.width - Float(n - 1) * step) / 2
                for i in 0..<n {
                    let lx: Float = pad + Float(i) * step
                    if !visible(d, lx) { continue }
                    let x: Float = d.drawX + lx
                    let y: Float = d.drawY + 7 + sinf(Float(i) * 1.7) * 1.5
                    let rate: Float = 0.9 + Float(i % 5) * 0.23
                    let swing: Float = sinf(t * rate + Float(i) * 2.4)
                    let wave: Float = 0.5 + 0.5 * swing
                    let bright: Float = 0.35 + 0.65 * wave * wave
                    dot(2, x, y, 11, imgLightGlow[i % 5], 0.55 * bright)
                    dot(2, x, y, 3.1, imgLightDot[i % 5], 0.55 + 0.45 * bright)
                }
            }
        }

        // fire
        for f in flames {
            let k: Float = f.life / f.max
            if f.ember {
                dot(2, f.x, f.y, f.r, imgEmber, k)
            } else {
                let q = min(4, max(0, Int(k * 4 + 0.5)))
                if q < imgFlameGlow.count { dot(2, f.x, f.y, f.r * 1.5, imgFlameGlow[q], 0.5 * k) }
                dot(2, f.x, f.y + f.r * 0.2, f.r * 0.55, imgFlameCore, 0.5 * k)
            }
        }
        if fireReady {
            dot(2, fireX + fireW / 2, fireY + fireH * 0.62, 210, imgFireGlow, 0.10 + 0.03 * sinf(t * 9))
        }

        // on top of everything: leaves and petals, shooting stars, falling presents, gifts, Santa
        if pictures {
            for i in 0..<flakeCount { emitParticle(i, 2) }
        }
        for m in meteors {
            let speed: Float = sqrtf(m.vx * m.vx + m.vy * m.vy)
            if speed < 1 { continue }
            let len: Float = speed * 0.11
            let cx: Float = m.x - m.vx * 0.055
            let cy: Float = m.y - m.vy * 0.055
            let a: Float = min(1, m.life / m.max * 2.5)
            put(2, Sprite(x: cx, y: cy, hw: 1.6, hh: len * 0.5, img: Art.streak, a: a, rot: atan2f(-m.vx, m.vy)))
        }
        for f in falling {
            pic(2, presentImage(f.style), f.x, f.y + 20, 44, rot: f.rot)
        }
        for f in floaties {
            pic(2, f.img, f.x, f.y, 40 * min(1, f.age * 4), rot: 0, op: clampf(2.6 - f.age, 0, 1))
        }
        if santaOn {
            let bob: Float = sinf(santaX * 0.004) * 26
            pic(2, imgSanta, santaX, santaY + bob + 60, 300, rot: cosf(santaX * 0.004) * 0.06)
        }
    }
}
