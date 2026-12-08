import AppKit
import QuartzCore

/// A borderless window that can still take the keyboard (for typing a city).
final class KeyPanel: NSPanel {
    override var canBecomeKey: Bool { return true }
    override var canBecomeMain: Bool { return false }
}

/// The menu bar icon and the panel that opens from it.
final class PanelController: NSObject {
    private let cfg: Settings
    private let world: World
    private var item: NSStatusItem?
    private var panel: KeyPanel?
    private var view: PanelView?
    private var timer: Timer?
    private var monitor: Any?
    private var hiddenAt: Double = 0
    private var shownAt: Double = 0
    private var visible = false

    init(cfg: Settings, world: World) {
        self.cfg = cfg
        self.world = world
        super.init()
    }

    func install() {
        let it = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        if let button = it.button {
            let img = NSImage(size: NSSize(width: 18, height: 18))
            var reps = 0
            for name in ["icon/menubar_template.png", "icon/menubar_template@2x.png"] {
                if let u = Art.url(name), let data = try? Data(contentsOf: u), let rep = NSBitmapImageRep(data: data) {
                    rep.size = NSSize(width: 18, height: 18)
                    img.addRepresentation(rep)
                    reps += 1
                }
            }
            if reps > 0 {
                img.isTemplate = true
                button.image = img
            } else {
                button.title = "Snow"
            }
            button.toolTip = "SnowGlobe"
            button.target = self
            button.action = #selector(toggle(_:))
        }
        item = it

        let v = PanelView(cfg: cfg, world: world)
        v.onHide = { [weak self] in self?.hide() }
        let p = KeyPanel(contentRect: NSRect(x: 0, y: 0, width: 404, height: 752), styleMask: [.borderless],
                         backing: .buffered, defer: true)
        p.isOpaque = false
        p.backgroundColor = NSColor.clear
        p.hasShadow = true
        p.level = .popUpMenu
        p.collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
        p.isReleasedWhenClosed = false
        p.hidesOnDeactivate = false
        p.isFloatingPanel = true
        p.acceptsMouseMovedEvents = true
        p.contentView = v
        panel = p
        view = v

        NotificationCenter.default.addObserver(self, selector: #selector(resigned(_:)), name: NSWindow.didResignKeyNotification, object: p)
        NotificationCenter.default.addObserver(self, selector: #selector(resigned(_:)), name: NSApplication.didResignActiveNotification, object: nil)
    }

    @objc private func toggle(_ sender: Any?) {
        let now = CACurrentMediaTime()
        if visible {
            if now - shownAt > 0.25 { hide() }
        } else if now - hiddenAt > 0.3 {
            show()
        }
    }

    @objc private func resigned(_ note: Notification) {
        if visible && CACurrentMediaTime() - shownAt > 0.2 { hide() }
    }

    @objc private func refresh(_ sender: Any) {
        view?.needsDisplay = true
    }

    private func show() {
        guard let p = panel, let v = view else { return }
        let anchor = item?.button?.window
        guard let screen = anchor?.screen ?? NSScreen.main ?? NSScreen.screens.first else { return }
        let vis = screen.visibleFrame
        let fullW = PanelView.PW + PanelView.PADX * 2
        let fullH = PanelView.PH + PanelView.PADT + PanelView.PADB
        let u = max(0.4, min(1, (vis.height - 16) / fullH))
        let w = (fullW * u).rounded()
        let h = (fullH * u).rounded()
        var x = vis.midX - w / 2
        if let a = anchor { x = a.frame.midX - w / 2 }
        x = max(vis.minX + 4, min(x, vis.maxX - w - 4))
        let y = vis.maxY - h - 2
        v.u = u
        v.editCity = nil
        p.setFrame(NSRect(x: x, y: y, width: w, height: h), display: true)

        NSApp.activate(ignoringOtherApps: true)
        p.makeKeyAndOrderFront(nil)
        _ = p.makeFirstResponder(v)
        visible = true
        shownAt = CACurrentMediaTime()

        if timer == nil {
            let t = Timer(timeInterval: 1.0 / 30.0, target: self, selector: #selector(refresh(_:)), userInfo: nil, repeats: true)
            RunLoop.main.add(t, forMode: .common)
            timer = t
        }
        if monitor == nil {
            monitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [weak self] _ in
                self?.hide()
            }
        }
        v.needsDisplay = true
    }

    func hide() {
        if !visible { return }
        visible = false
        hiddenAt = CACurrentMediaTime()
        timer?.invalidate()
        timer = nil
        if let m = monitor {
            NSEvent.removeMonitor(m)
            monitor = nil
        }
        panel?.orderOut(nil)
        cfg.save()
    }
}

/// The panel itself, drawn from the rendered Christmas art. Laid out in the same units as the Windows menu.
final class PanelView: NSView {
    static let PW: CGFloat = 372
    static let PH: CGFloat = 712
    static let PADX: CGFloat = 16
    static let PADT: CGFloat = 30
    static let PADB: CGFloat = 10

    var u: CGFloat = 1                       // points per panel unit
    var onHide: () -> Void = {}
    var editCity: String? = nil

    private let cfg: Settings
    private let world: World
    private var tab = 0
    private var hover = -1
    private var pressed = -1
    private var mx: CGFloat = -100
    private var my: CGFloat = -100

    private struct Hit {
        let rect: CGRect
        let action: () -> Void
        let snd: String?
    }
    private var hits: [Hit] = []
    private var dragWind = false
    private var windRect = CGRect.zero
    private var pics: [String: NSImage] = [:]
    private var missingPics = Set<String>()
    private var flakeX: [CGFloat] = []
    private var flakeY: [CGFloat] = []
    private var flakeS: [CGFloat] = []
    private let t0 = CACurrentMediaTime()
    private var area: NSTrackingArea?

    private let cream = NSColor(srgbRed: 1.0, green: 0.953, blue: 0.875, alpha: 1)
    private let dim = NSColor(srgbRed: 0.90, green: 0.79, blue: 0.64, alpha: 1)
    private let ink = NSColor(srgbRed: 0.17, green: 0.08, blue: 0.03, alpha: 1)
    private let shade = NSColor(srgbRed: 0.08, green: 0.03, blue: 0.01, alpha: 0.75)
    private let line = NSColor(srgbRed: 0.08, green: 0.03, blue: 0.01, alpha: 0.6)
    private let white = NSColor.white

    private let weatherNames = ["snow", "rain", "storm", "leaves", "petals", "fireflies", "meteors", "mist", "city"]
    private let weatherLabels = ["Always snow", "Rain", "Storm", "Leaves", "Petals", "Fireflies", "Meteors", "Mist", "Follow my city"]

    init(cfg: Settings, world: World) {
        self.cfg = cfg
        self.world = world
        super.init(frame: NSRect(x: 0, y: 0, width: 404, height: 752))
        var rng = Rng()
        for _ in 0..<40 {
            flakeX.append(CGFloat(rng.next()) * PanelView.PW)
            flakeY.append(CGFloat(rng.next()) * PanelView.PH)
            flakeS.append(0.8 + CGFloat(rng.next()) * 1.5)
        }
    }

    required init?(coder: NSCoder) {
        return nil
    }

    override var isFlipped: Bool { return true }
    override var acceptsFirstResponder: Bool { return true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { return true }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        if let a = area { removeTrackingArea(a) }
        let a = NSTrackingArea(rect: bounds, options: [.mouseMoved, .mouseEnteredAndExited, .activeAlways, .inVisibleRect], owner: self, userInfo: nil)
        addTrackingArea(a)
        area = a
    }

    // ------------------------------------------------------------ drawing helpers

    private var now: CGFloat { return CGFloat(CACurrentMediaTime() - t0) }

    private func font(_ family: String, _ size: CGFloat, _ weight: Int) -> NSFont {
        return Art.font(family, size, weight)
    }

    private func image(_ rel: String) -> NSImage? {
        if let i = pics[rel] { return i }
        if missingPics.contains(rel) { return nil }
        guard let u = Art.url(rel), let img = NSImage(contentsOf: u) else {
            missingPics.insert(rel)
            return nil
        }
        // work in pixels, so slices can be cut by pixel
        if let rep = img.representations.first, rep.pixelsWide > 0, rep.pixelsHigh > 0 {
            img.size = NSSize(width: rep.pixelsWide, height: rep.pixelsHigh)
        }
        pics[rel] = img
        return img
    }

    private func img(_ rel: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ op: CGFloat = 1) {
        guard let i = image(rel) else { return }
        i.draw(in: NSRect(x: x, y: y, width: w, height: h), from: NSRect.zero, operation: .sourceOver, fraction: op,
               respectFlipped: true, hints: nil)
    }

    /// Stretches only the middle of a picture so end caps (rounded corners, ribbons) keep their shape.
    private func slice(_ rel: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ capL: CGFloat, _ capR: CGFloat) {
        guard let i = image(rel) else {
            // no art: a plain rounded bar still shows where the control is
            ink.withAlphaComponent(0.55).setFill()
            NSBezierPath(roundedRect: NSRect(x: x, y: y, width: w, height: h), xRadius: 8, yRadius: 8).fill()
            return
        }
        let sw = i.size.width, sh = i.size.height
        if sw <= 0 || sh <= 0 { return }
        let k = h / sh
        let sl = min(capL * sh, sw * 0.45)
        let sr = min(capR * sh, sw * 0.45)
        var dl = sl * k
        var dr = sr * k
        if dl + dr > w {
            let q = w / (dl + dr)
            dl *= q
            dr *= q
        }
        i.draw(in: NSRect(x: x, y: y, width: dl, height: h), from: NSRect(x: 0, y: 0, width: sl, height: sh),
               operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
        i.draw(in: NSRect(x: x + dl, y: y, width: w - dl - dr, height: h), from: NSRect(x: sl, y: 0, width: sw - sl - sr, height: sh),
               operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
        i.draw(in: NSRect(x: x + w - dr, y: y, width: dr, height: h), from: NSRect(x: sw - sr, y: 0, width: sr, height: sh),
               operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
    }

    private func attributed(_ s: String, _ f: NSFont, _ color: NSColor, _ align: NSTextAlignment) -> NSAttributedString {
        let para = NSMutableParagraphStyle()
        para.alignment = align
        para.lineBreakMode = .byWordWrapping
        let attrs: [NSAttributedString.Key: Any] = [.font: f, .foregroundColor: color, .paragraphStyle: para]
        return NSAttributedString(string: s, attributes: attrs)
    }

    private func textWidth(_ s: String, _ f: NSFont) -> CGFloat {
        return ceil(attributed(s, f, white, .left).size().width)
    }

    /// Text centred vertically in the box (or from its top), with a soft dark shadow under it.
    private func txt(_ s: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ f: NSFont, _ color: NSColor,
                     align: NSTextAlignment = .left, shadow: Bool = true, top: Bool = false) {
        if s.isEmpty || w <= 0 { return }
        let str = attributed(s, f, color, align)
        let box = str.boundingRect(with: NSSize(width: w, height: 2000), options: [.usesLineFragmentOrigin], context: nil)
        let th = ceil(box.height)
        let ty = top ? y : y + (h - th) / 2
        if shadow {
            attributed(s, f, shade, align).draw(with: NSRect(x: x, y: ty + 1, width: w, height: th + 2), options: [.usesLineFragmentOrigin], context: nil)
        }
        str.draw(with: NSRect(x: x, y: ty, width: w, height: th + 2), options: [.usesLineFragmentOrigin], context: nil)
    }

    private func glow(_ cx: CGFloat, _ cy: CGFloat, _ half: CGFloat, _ alpha: CGFloat, _ id: Int) {
        guard let ctx = NSGraphicsContext.current?.cgContext, id >= 0, id < Art.images.count, let g = Art.images[id] else { return }
        ctx.saveGState()
        ctx.setAlpha(max(0, min(1, alpha)))
        ctx.draw(g, in: CGRect(x: cx - half, y: cy - half, width: half * 2, height: half * 2))
        ctx.restoreGState()
    }

    private func fillRect(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ c: NSColor) {
        c.setFill()
        NSBezierPath(rect: NSRect(x: x, y: y, width: w, height: h)).fill()
    }

    // ------------------------------------------------------------ controls

    @discardableResult
    private func hit(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, snd: String? = "click", _ action: @escaping () -> Void) -> Bool {
        hits.append(Hit(rect: CGRect(x: x, y: y, width: w, height: h), action: action, snd: snd))
        return hover == hits.count - 1
    }

    private func tag(_ text: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ kind: String,
                     size: CGFloat = 13, snd: String? = "click", _ action: @escaping () -> Void) {
        let hot = hit(x, y, w, h, snd: snd, action)
        let down = hot && pressed == hits.count - 1
        let o: CGFloat = down ? 1 : (hot ? -1 : 0)
        slice("ui/tag_" + kind + ".png", x, y + o, w, h, 0.42, 0.42)
        let snow = kind == "snow"
        txt(text, x, y + o - 1, w, h, font("Fredoka", size, 600), snow ? ink : cream, align: .center, shadow: !snow)
    }

    private func tagWidth(_ text: String, _ size: CGFloat = 13) -> CGFloat {
        return textWidth(text, font("Fredoka", size, 600)) + 28
    }

    private func gift(_ text: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ pic: String, _ capR: CGFloat,
                      _ size: CGFloat, _ action: @escaping () -> Void) {
        let hot = hit(x, y, w, h, action)
        let down = hot && pressed == hits.count - 1
        let o: CGFloat = down ? 1.5 : (hot ? -1 : 0)
        slice("ui/" + pic + ".png", x, y + o, w, h, 0.35, capR)
        txt(text, x + 15, y + o - 1, w - 20, h - 2, font("Fredoka", size, 600), white)
    }

    private func bulb(_ on: Bool, _ x: CGFloat, _ y: CGFloat, _ action: @escaping () -> Void) {
        hit(x - 8, y - 4, 43, 42, snd: on ? "toggle_off" : "toggle_on", action)
        if on {
            let pulse = 0.75 + 0.25 * sin(now * 2.2 + x)
            glow(x + 13.5, y + 19.5, 25.5, 0.55 * pulse, Art.glow)
        }
        if image(on ? "ui/bulb_on.png" : "ui/bulb_off.png") != nil {
            img(on ? "ui/bulb_on.png" : "ui/bulb_off.png", x, y, 27, 34)
        } else {
            (on ? cream : line).setFill()
            NSBezierPath(ovalIn: NSRect(x: x + 3, y: y + 6, width: 22, height: 22)).fill()
        }
    }

    private func row(_ title: String, _ sub: String?, _ y: CGFloat, _ h: CGFloat = 52) {
        let ty = sub == nil ? y : y - 9
        txt(title, 17, ty, 295, h, font("Fredoka", 15, 500), cream)
        if let s = sub { txt(s, 17, y + 10, 295, h, font("Nunito", 12, 600), dim) }
        fillRect(14, y + h - 1, PanelView.PW - 28, 1, line)
    }

    private func daysToChristmas() -> Int {
        let cal = Calendar.current
        let today = cal.startOfDay(for: Date())
        let year = cal.component(.year, from: today)
        var comps = DateComponents()
        comps.year = year
        comps.month = 12
        comps.day = 25
        guard var target = cal.date(from: comps) else { return 0 }
        if today > target {
            comps.year = year + 1
            if let next = cal.date(from: comps) { target = next }
        }
        return max(0, cal.dateComponents([.day], from: today, to: target).day ?? 0)
    }

    // ------------------------------------------------------------ the panel

    override func draw(_ dirtyRect: NSRect) {
        guard let ctx = NSGraphicsContext.current?.cgContext else { return }
        NSGraphicsContext.current?.imageInterpolation = .high
        let PW = PanelView.PW, PH = PanelView.PH
        let cfg = self.cfg
        hits.removeAll(keepingCapacity: true)
        let t = now

        ctx.saveGState()
        ctx.translateBy(x: PanelView.PADX * u, y: PanelView.PADT * u)
        ctx.scaleBy(x: u, y: u)

        // wooden wall
        let wall = NSBezierPath(roundedRect: NSRect(x: 0, y: 0, width: PW, height: PH), xRadius: 16, yRadius: 16)
        ctx.saveGState()
        wall.addClip()
        if let wood = image("ui/wood.png"), wood.size.width > 0 {
            let k = PW / wood.size.width
            let wh = wood.size.height * k
            wood.draw(in: NSRect(x: 0, y: 0, width: PW, height: wh), from: NSRect.zero, operation: .sourceOver, fraction: 1,
                      respectFlipped: true, hints: nil)
            if wh < PH {
                // the rest of the wall is the same boards, mirrored, so there is no seam
                wood.draw(in: NSRect(x: 0, y: wh, width: PW, height: wh), from: NSRect.zero, operation: .sourceOver, fraction: 1,
                          respectFlipped: false, hints: nil)
            }
        } else {
            NSColor(srgbRed: 0.33, green: 0.19, blue: 0.10, alpha: 1).setFill()
            wall.fill()
        }
        ctx.restoreGState()
        ink.setStroke()
        wall.lineWidth = 1.5
        wall.stroke()

        // title row
        img("ui/icon.png", 12, 10, 36, 36)
        txt("SnowGlobe", 54, 10, 200, 36, font("Fredoka", 19, 600), cream)
        tag(cfg.paused ? "Resume" : "Pause", PW - 14 - 74, 13, 74, 30, "wood") {
            cfg.paused = !cfg.paused
        }

        // cabin picture with the countdown
        let heroRect = NSRect(x: 10, y: 54, width: PW - 20, height: 150)
        let hero = NSBezierPath(roundedRect: heroRect, xRadius: 12, yRadius: 12)
        if let pic = image("ui/header.png"), pic.size.width > 0 {
            ctx.saveGState()
            hero.addClip()
            let k = (PW - 20) / pic.size.width
            let ph = pic.size.height * k
            pic.draw(in: NSRect(x: 10, y: 54 - (ph - 150) * 0.62, width: PW - 20, height: ph), from: NSRect.zero,
                     operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
            ctx.restoreGState()
        } else {
            NSColor(srgbRed: 0.10, green: 0.16, blue: 0.30, alpha: 1).setFill()
            hero.fill()
        }
        ink.setStroke()
        hero.lineWidth = 3
        hero.stroke()
        let days = daysToChristmas()
        if days == 0 {
            txt("Merry Christmas", 22, 150, 300, 50, font("Fredoka", 30, 700), white)
        } else {
            let ds = String(days)
            let big = font("Fredoka", 46, 700)
            txt(ds, 22, 146, 160, 56, big, white)
            txt(days == 1 ? "day to Christmas" : "days to Christmas", 22 + textWidth(ds, big) + 8, 160, 220, 40, font("Fredoka", 16, 500), white)
        }

        // garland with twinkling lights
        let gw = PW * 1.04
        let gh = gw * 320 / 1560
        let gx = -PW * 0.02
        let gy: CGFloat = 186
        img("ui/garland.png", gx, gy, gw, gh)
        for i in 0..<13 {
            let wx: CGFloat = -3.0 + CGFloat(i) * 0.5
            let along: CGFloat = (wx + 3.2) / 6.4
            let f: CGFloat = (along * 3).truncatingRemainder(dividingBy: 1)
            let sag: CGFloat = 1 - (2 * f - 1) * (2 * f - 1)
            let wz: CGFloat = 0.2 - 0.3 * sag - 0.06
            let px: CGFloat = gx + along * gw
            let py: CGFloat = gy + gh / 2 - (wz - 0.02) / 6.4 * gw
            let rate: CGFloat = 1.1 + CGFloat(i % 4) * 0.35
            let wave: CGFloat = 0.5 + 0.5 * sin(t * rate + CGFloat(i) * 1.9)
            let tw: CGFloat = 0.35 + 0.65 * wave * wave
            glow(px, py, 13, 0.6 * tw, Art.glow)
        }

        // tabs
        let tabs = ["Snow", "Decorations", "Settings"]
        let tw3 = (PW - 24 - 16) / 3
        for i in 0..<3 {
            tag(tabs[i], 12 + CGFloat(i) * (tw3 + 8), 262, tw3, 34, i == tab ? "red" : "wood", size: 14, snd: "tab") { [weak self] in
                self?.tab = i
                self?.editCity = nil
            }
        }

        if tab == 0 {
            snowTab()
        } else if tab == 1 {
            decorTab()
        } else {
            settingsTab()
        }

        // snow lying on the floor of the panel and on its roof, and a little snowfall inside
        if image("ui/snow_strip.png") != nil {
            ctx.saveGState()
            ctx.translateBy(x: PW, y: PH + 6)
            ctx.scaleBy(x: -1, y: -1)
            img("ui/snow_strip.png", 0, 0, PW, 30)
            ctx.restoreGState()
            img("ui/snow_strip.png", -PW * 0.03, -27, PW * 1.06, 54)
        }
        for i in 0..<flakeX.count {
            flakeY[i] += flakeS[i] * 0.9
            flakeX[i] += sin(t * 0.8 + CGFloat(i)) * 0.36
            if flakeY[i] > PH - 8 {
                flakeY[i] = 8
                flakeX[i] = (CGFloat(i) * 97.3 + t * 31).truncatingRemainder(dividingBy: PW)
            }
            glow(flakeX[i], flakeY[i], flakeS[i] * 1.5, 0.55, Art.dot16)
        }
        ctx.restoreGState()
    }

    private func snowTab() {
        let PW = PanelView.PW
        let cfg = self.cfg
        let world = self.world
        txt("Snowfall", 17, 304, 200, 24, font("Fredoka", 14, 500), dim)
        let names = ["Light", "Medium", "Heavy"]
        let sw = (PW - 28 - 14) / 3
        for i in 0..<3 {
            tag(names[i], 14 + CGFloat(i) * (sw + 7), 330, sw, 36, cfg.snowfall == i ? "snow" : "wood", size: 14) {
                cfg.snowfall = i
            }
        }
        txt("Wind", 17, 374, 200, 24, font("Fredoka", 14, 500), dim)
        txt("Calm", 14, 398, 40, 30, font("Nunito", 13, 600), dim)
        txt("Gusty", PW - 14 - 46, 398, 46, 30, font("Nunito", 13, 600), dim, align: .right)
        windRect = CGRect(x: 58, y: 398, width: PW - 58 - 66, height: 30)
        if image("ui/candy.png") != nil {
            img("ui/candy.png", windRect.minX, 406, windRect.width, 14)
        } else {
            fillRect(windRect.minX, 410, windRect.width, 6, cream)
        }
        let bx = windRect.minX + 8 + CGFloat(cfg.wind) * (windRect.width - 16)
        if image("ui/bauble_gold.png") != nil {
            img("ui/bauble_gold.png", bx - 17, 391, 34, 38)
        } else {
            NSColor(srgbRed: 0.95, green: 0.75, blue: 0.2, alpha: 1).setFill()
            NSBezierPath(ovalIn: NSRect(x: bx - 10, y: 403, width: 20, height: 20)).fill()
        }
        hit(windRect.minX - 6, 390, windRect.width + 12, 42, snd: nil) {}

        gift("Shake the snow globe", 10, 440, PW - 20, 58, "gift_wide", 1.35, 17) { world.run("globe") }
        img("ui/snow_strip.png", 14, 431, PW - 28, 24)
        let gw = (PW - 20 - 6) / 2
        gift("Bury my desktop", 10, 502, gw, 50, "gift_green", 0.9, 13.5) { world.run("bury") }
        gift("Call Santa", 10 + gw + 6, 502, gw, 50, "gift_red", 0.9, 13.5) { world.run("santa") }
        gift("Send the plough", 10, 554, gw, 50, "gift_red", 0.9, 13.5) { world.run("plough") }
        gift("Change the weather", 10 + gw + 6, 554, gw, 50, "gift_green", 0.9, 13.5) { [weak self] in self?.nextWeather() }
        txt("Shake the mouse to shake the globe too. Push the snow above the Dock with the cursor, or flick it into the air. " +
            "Click a present to open it.", 17, 612, PW - 34, 80, font("Nunito", 12.5, 600), dim, top: true)
    }

    private func nextWeather() {
        let wi = max(0, weatherNames.firstIndex(of: cfg.weather) ?? 0)
        cfg.weather = weatherNames[(wi + 1) % weatherNames.count]
    }

    private func decorTab() {
        let PW = PanelView.PW
        let cfg = self.cfg
        let world = self.world
        var y: CGFloat = 300
        row("Fireplace", "Melts the snow near it", y)
        bulb(cfg.fireplace, PW - 48, y + 9) { cfg.fireplace = !cfg.fireplace }
        y += 52
        row("Fairy lights", "Twinkle. To music is Windows only for now", y)
        bulb(cfg.fairyLights, PW - 48, y + 9) { cfg.fairyLights = !cfg.fairyLights }
        y += 52
        let wi = max(0, weatherNames.firstIndex(of: cfg.weather) ?? 0)
        var sub = "Tap to change"
        if wi == 8 {
            sub = cfg.city.isEmpty ? "Set a city in Settings" : cfg.city + ": " + world.cityNow
        }
        row("Weather", sub, y)
        let ww = tagWidth(weatherLabels[wi])
        tag(weatherLabels[wi], PW - 14 - ww, y + 11, ww, 30, "wood") { [weak self] in self?.nextWeather() }
        y += 52
        row("Santa drops by now and then", "He leaves a present on a window", y)
        bulb(cfg.santaVisits, PW - 48, y + 9) { cfg.santaVisits = !cfg.santaVisits }
        y += 52
        txt("Windows only for now", 17, y + 6, 300, 24, font("Fredoka", 14, 500), dim)
        txt("Folder icons, wallpapers, freeze the screen, the Christmas tree, snowballs and snowmen, and fairy lights that follow music.",
            17, y + 32, PW - 34, 80, font("Nunito", 12.5, 600), dim, top: true)
    }

    private func settingsTab() {
        let PW = PanelView.PW
        let cfg = self.cfg
        let world = self.world
        var y: CGFloat = 300
        row("Pause in fullscreen apps and video", nil, y)
        bulb(cfg.pauseFullscreen, PW - 48, y + 9) { cfg.pauseFullscreen = !cfg.pauseFullscreen }
        y += 52
        row("Start at login", nil, y)
        bulb(cfg.startAtLogin, PW - 48, y + 9) {
            let want = !cfg.startAtLogin
            cfg.startAtLogin = LoginItem.set(want) ? want : LoginItem.isOn
        }
        y += 52
        row("Sounds", "Chimes, crackle, soft snow thumps", y)
        bulb(cfg.sounds, PW - 48, y + 9) {
            cfg.sounds = !cfg.sounds
            Audio.enabled = cfg.sounds
            if !cfg.sounds { Audio.stopAll() }
        }
        y += 52
        var note: String? = world.cityNote
        if editCity != nil { note = "Type a city, then press Return" }
        row("Weather city", note, y)
        var ct = cfg.city.isEmpty ? "Not set" : cfg.city
        if let e = editCity {
            let blink = (Int(now * 2) & 1) == 0
            ct = e + (blink ? "|" : " ")
        }
        let cw = max(80, tagWidth(ct))
        tag(ct, PW - 14 - cw, y + 11, cw, 30, editCity != nil ? "snow" : "wood") { [weak self] in
            guard let s = self else { return }
            s.editCity = s.editCity == nil ? "" : nil
        }
        y += 52
        txt("Presents opened: " + String(cfg.presentsOpened), 17, y, 250, 40, font("Nunito", 12.5, 600), dim)
        y += 40
        txt("Free and open source. Version 1.0", 17, y, 200, 34, font("Nunito", 12, 600), dim)
        tag("Quit", PW - 14 - 62, y + 2, 62, 30, "red") {
            NSApp.terminate(nil)
        }
        tag("GitHub", PW - 14 - 62 - 78, y + 2, 72, 30, "wood", size: 12.5) {
            if let url = URL(string: "https://github.com/0HBrar0/SnowGlobe") { NSWorkspace.shared.open(url) }
        }
        y += 44
        txt("Not tested on many Macs yet. If something looks wrong, please open an issue on GitHub.", 17, y, PW - 34, 60,
            font("Nunito", 12, 600), dim, top: true)
    }

    // ------------------------------------------------------------ mouse and keyboard

    private func track(_ event: NSEvent) {
        let p = convert(event.locationInWindow, from: nil)
        mx = p.x / u - PanelView.PADX
        my = p.y / u - PanelView.PADT
    }

    private func hitAt(_ x: CGFloat, _ y: CGFloat) -> Int {
        var i = hits.count - 1
        while i >= 0 {
            if hits[i].rect.contains(CGPoint(x: x, y: y)) { return i }
            i -= 1
        }
        return -1
    }

    private func setWind(_ x: CGFloat) {
        let span = max(1, windRect.width - 16)
        let before = Int(cfg.wind * 20)
        cfg.wind = Float(max(0, min(1, (x - windRect.minX - 8) / span)))
        if Int(cfg.wind * 20) != before { Audio.play("slider", 0.5) }
    }

    private func overWind() -> Bool {
        return tab == 0 && mx >= windRect.minX - 6 && mx <= windRect.maxX + 6 && my >= 390 && my <= 432
    }

    override func mouseMoved(with event: NSEvent) {
        track(event)
        hover = hitAt(mx, my)
    }

    override func mouseExited(with event: NSEvent) {
        hover = -1
    }

    override func mouseDown(with event: NSEvent) {
        track(event)
        pressed = hitAt(mx, my)
        hover = pressed
        if overWind() {
            dragWind = true
            setWind(mx)
        }
        needsDisplay = true
    }

    override func mouseDragged(with event: NSEvent) {
        track(event)
        if dragWind { setWind(mx) }
        hover = hitAt(mx, my)
        needsDisplay = true
    }

    override func mouseUp(with event: NSEvent) {
        track(event)
        if dragWind {
            dragWind = false
            pressed = -1
            return
        }
        let i = hitAt(mx, my)
        if i >= 0 && i == pressed && i < hits.count {
            let h = hits[i]
            if let s = h.snd { Audio.play(s, 0.7) }
            h.action()
        }
        pressed = -1
        needsDisplay = true
    }

    override func keyDown(with event: NSEvent) {
        let code = event.keyCode
        guard var text = editCity else {
            if code == 53 { onHide() }      // Escape closes the panel
            return
        }
        if code == 36 || code == 76 {       // Return, Enter
            let city = text.trimmingCharacters(in: .whitespacesAndNewlines)
            editCity = nil
            if city.isEmpty {
                cfg.city = ""
                if cfg.weather == "city" { cfg.weather = "snow" }
            } else {
                world.setCity(city)
            }
        } else if code == 53 {              // Escape
            editCity = nil
        } else if code == 51 {              // Delete
            if !text.isEmpty { text.removeLast() }
            editCity = text
        } else if let chars = event.characters {
            for ch in chars {
                guard let sc = ch.unicodeScalars.first else { continue }
                let v = sc.value
                if v < 32 || v == 127 || (v >= 0xF700 && v <= 0xF8FF) { continue }
                if text.count < 28 { text.append(ch) }
            }
            editCity = text
        }
        needsDisplay = true
    }
}
