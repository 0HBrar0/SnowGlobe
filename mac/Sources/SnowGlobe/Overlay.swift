import AppKit
import QuartzCore

/// A set of reusable layers that show one list of sprites. A layer only gets the
/// properties that changed since the last frame, so steady flakes cost one position each.
final class SpritePool {
    let root = CALayer()
    private var layers: [CALayer] = []
    private var cImg: [Int] = []
    private var cW: [Float] = []
    private var cH: [Float] = []
    private var cA: [Float] = []
    private var cRot: [Float] = []
    private var cHidden: [Bool] = []
    private var used = 0

    static let noActions: [String: CAAction] = [
        "position": NSNull(), "bounds": NSNull(), "contents": NSNull(), "opacity": NSNull(),
        "hidden": NSNull(), "transform": NSNull(), "sublayers": NSNull(), "onOrderIn": NSNull(), "onOrderOut": NSNull(),
    ]

    init() {
        root.actions = SpritePool.noActions
        root.anchorPoint = CGPoint(x: 0, y: 0)
    }

    private func make() {
        let l = CALayer()
        l.actions = SpritePool.noActions
        l.contentsGravity = .resize
        l.minificationFilter = .linear
        l.magnificationFilter = .linear
        root.addSublayer(l)
        layers.append(l)
        cImg.append(-1)
        cW.append(-1)
        cH.append(-1)
        cA.append(1)
        cRot.append(0)
        cHidden.append(false)
    }

    /// ox, oy: the top-left of this screen in world points. w, h: its size.
    func update(_ list: [Sprite], ox: Float, oy: Float, w: Float, h: Float) {
        let n = list.count
        while layers.count < n { make() }
        let imageCount = Art.images.count
        for i in 0..<n {
            let s = list[i]
            let lx = s.x - ox
            let ly = s.y - oy
            let ext = max(s.hw, s.hh) * 1.5
            var img: CGImage? = nil
            if s.img >= 0 && s.img < imageCount { img = Art.images[s.img] }
            let outX: Bool = lx + ext < 0 || lx - ext > w
            let outY: Bool = ly + ext < 0 || ly - ext > h
            let off: Bool = img == nil || s.a <= 0.004 || outX || outY
            if off {
                if !cHidden[i] {
                    layers[i].isHidden = true
                    cHidden[i] = true
                }
                continue
            }
            let l = layers[i]
            if cHidden[i] {
                l.isHidden = false
                cHidden[i] = false
            }
            if cImg[i] != s.img {
                l.contents = img
                cImg[i] = s.img
            }
            if cW[i] != s.hw || cH[i] != s.hh {
                l.bounds = CGRect(x: 0, y: 0, width: CGFloat(s.hw * 2), height: CGFloat(s.hh * 2))
                cW[i] = s.hw
                cH[i] = s.hh
            }
            if cA[i] != s.a {
                l.opacity = min(1, s.a)
                cA[i] = s.a
            }
            if cRot[i] != s.rot {
                // the world turns clockwise with y down; layers have y up
                l.setAffineTransform(CGAffineTransform(rotationAngle: CGFloat(-s.rot)))
                cRot[i] = s.rot
            }
            l.position = CGPoint(x: CGFloat(lx), y: CGFloat(h - ly))
        }
        if used > n {
            for i in n..<used where !cHidden[i] {
                layers[i].isHidden = true
                cHidden[i] = true
            }
        }
        used = n
    }
}

/// The picture of one drift. It is painted again only when the snow on it changes;
/// following its window is just a move.
final class DriftLayer {
    let layer = CALayer()
    var version = -1
    var lastDraw: Double = 0
    var lastHeight: Float = 0
    var hidden = false

    init() {
        layer.actions = SpritePool.noActions
        layer.anchorPoint = CGPoint(x: 0, y: 0)
        layer.contentsGravity = .resize
    }
}

/// One click-through window per screen that the snow is drawn into.
final class Overlay {
    let window: NSWindow
    let index: Int
    private let root = CALayer()
    private let back = SpritePool()
    private let mid = SpritePool()
    private let front = SpritePool()
    private let driftRoot = CALayer()
    private let flash = CALayer()
    private var driftLayers: [Int: DriftLayer] = [:]
    private(set) var shown = true
    private var flashOn = false
    let view: NSView

    // this screen in world points (top-left origin, y down)
    private var ox: Float = 0
    private var oy: Float = 0
    private var w: Float = 0
    private var h: Float = 0
    private var scale: CGFloat = 2

    private static let rgb = CGColorSpaceCreateDeviceRGB()
    private static let below: Float = 5        // room under the ledge for the soft shadow
    private static let bodyGradient: CGGradient? = {
        let comps: [CGFloat] = [0.80, 0.87, 0.97, 1,   0.93, 0.96, 1, 1,   1, 1, 1, 1]
        let locs: [CGFloat] = [0, 0.45, 1]
        return CGGradient(colorSpace: CGColorSpaceCreateDeviceRGB(), colorComponents: comps, locations: locs, count: 3)
    }()

    init(screen: NSScreen, info: ScreenInfo, index: Int) {
        let frame = screen.frame
        let size = CGSize(width: frame.width, height: frame.height)
        let win = NSWindow(contentRect: frame, styleMask: [.borderless], backing: .buffered, defer: false)
        let v = NSView(frame: NSRect(origin: .zero, size: size))
        self.index = index
        self.window = win
        self.view = v
        ox = info.l
        oy = info.t
        w = info.w
        h = info.h
        scale = info.scale

        win.isOpaque = false
        win.backgroundColor = NSColor.clear
        win.hasShadow = false
        win.ignoresMouseEvents = true
        win.level = .statusBar
        win.collectionBehavior = [.canJoinAllSpaces, .stationary, .fullScreenAuxiliary, .ignoresCycle]
        win.isReleasedWhenClosed = false
        win.animationBehavior = .none
        win.isExcludedFromWindowsMenu = true

        root.actions = SpritePool.noActions
        v.layer = root
        v.wantsLayer = true
        win.contentView = v
        win.setFrame(frame, display: false)

        let full = CGRect(origin: .zero, size: size)
        root.frame = full
        driftRoot.actions = SpritePool.noActions
        driftRoot.anchorPoint = CGPoint(x: 0, y: 0)
        flash.actions = SpritePool.noActions
        flash.backgroundColor = CGColor(red: 0.9, green: 0.93, blue: 1, alpha: 1)
        flash.opacity = 0
        flash.isHidden = true
        for l in [back.root, driftRoot, mid.root, front.root, flash] {
            l.frame = full
            root.addSublayer(l)
        }
        win.orderFrontRegardless()
    }

    func close() {
        window.orderOut(nil)
        window.close()
    }

    /// Hides the snow without taking the window away, so the frame clock keeps running.
    func setShown(_ on: Bool) {
        if on == shown { return }
        shown = on
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        root.isHidden = !on
        CATransaction.commit()
    }

    func keepOnTop() {
        if shown { window.orderFrontRegardless() }
    }

    /// Puts this frame on screen. Call inside a CATransaction with actions turned off.
    func render(_ world: World, _ now: Double) {
        back.update(world.back, ox: ox, oy: oy, w: w, h: h)
        mid.update(world.mid, ox: ox, oy: oy, w: w, h: h)
        front.update(world.front, ox: ox, oy: oy, w: w, h: h)

        for d in world.order {
            let inX: Bool = d.x < ox + w && d.x + d.width > ox
            let inY: Bool = d.y > oy - 4 && d.y - d.maxH < oy + h + 40
            let onScreen: Bool = d.mass >= 2 && inX && inY
            var dl = driftLayers[d.key]
            if !onScreen {
                if let dl = dl, !dl.hidden {
                    dl.layer.isHidden = true
                    dl.hidden = true
                }
                continue
            }
            if dl == nil {
                let made = DriftLayer()
                driftRoot.addSublayer(made.layer)
                driftLayers[d.key] = made
                dl = made
            }
            guard let layer = dl else { continue }
            if layer.hidden {
                layer.layer.isHidden = false
                layer.hidden = false
            }
            if layer.version != d.version {
                let tall = layer.lastHeight > 200
                let gap = now - layer.lastDraw
                if (d.urgent && (!tall || gap > 0.03)) || gap > 0.066 {
                    paint(d, layer, world)
                    layer.version = d.version
                    layer.lastDraw = now
                }
            }
            let px = CGFloat(d.drawX - ox)
            let py = CGFloat(h - (d.drawY + Overlay.below - oy))
            layer.layer.position = CGPoint(x: px, y: py)
        }
        if driftLayers.count > world.drifts.count {
            var dead: [Int] = []
            for (k, _) in driftLayers where world.drifts[k] == nil { dead.append(k) }
            for k in dead {
                driftLayers[k]?.layer.removeFromSuperlayer()
                driftLayers.removeValue(forKey: k)
            }
        }

        let f = world.flash
        if f > 0.004 {
            if !flashOn {
                flash.isHidden = false
                flashOn = true
            }
            flash.opacity = f * 0.22
        } else if flashOn {
            flash.isHidden = true
            flashOn = false
        }
    }

    /// Paints a drift the way the Windows app does: soft shadow, bluish-to-white body,
    /// a thin cool outline, and fluffy dots along the uneven crest.
    private func paint(_ d: Drift, _ dl: DriftLayer, _ world: World) {
        var peak: Float = 0
        for i in 0..<d.n where d.h[i] > peak { peak = d.h[i] }
        let top: Float = ceilf((peak + 8) / 16) * 16
        let below = Overlay.below
        let wPt: Float = d.width
        let hPt: Float = top + below
        dl.lastHeight = hPt
        let sc: CGFloat = hPt > 200 ? 1 : min(max(scale, 1), 2)
        let pw = Int(CGFloat(wPt) * sc)
        let ph = Int(CGFloat(hPt) * sc)
        if pw < 1 || ph < 1 || pw > 16000 || ph > 16000 { return }
        guard let ctx = CGContext(data: nil, width: pw, height: ph, bitsPerComponent: 8, bytesPerRow: 0,
                                  space: Overlay.rgb, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return }
        ctx.scaleBy(x: sc, y: sc)
        ctx.interpolationQuality = .low
        let base = CGFloat(below)
        let cwf = world.cwf

        let path = CGMutablePath()
        var any = false
        for v in d.vis {
            let c0 = max(0, Int(v.a / cwf))
            let c1 = min(d.n - 1, Int(ceilf(v.b / cwf)) - 1)
            if c1 <= c0 { continue }
            var segPeak: Float = 0
            var pts: [CGPoint] = []
            pts.reserveCapacity(c1 - c0 + 4)
            pts.append(CGPoint(x: CGFloat(v.a), y: base + CGFloat(world.smooth(d, c0))))
            for c in c0...c1 {
                let x: Float = (Float(c) + 0.5) * cwf
                if x <= v.a || x >= v.b { continue }
                let sh = world.smooth(d, c)
                if sh > segPeak { segPeak = sh }
                pts.append(CGPoint(x: CGFloat(x), y: base + CGFloat(sh)))
            }
            pts.append(CGPoint(x: CGFloat(v.b), y: base + CGFloat(world.smooth(d, c1))))
            if segPeak < 0.8 { continue }
            path.move(to: CGPoint(x: CGFloat(v.a), y: base - 1))
            for p in pts { path.addLine(to: p) }
            path.addLine(to: CGPoint(x: CGFloat(v.b), y: base - 1))
            path.closeSubpath()
            any = true
        }

        if any {
            // shadow, twice, a little lower each time
            ctx.setFillColor(red: 0.02, green: 0.05, blue: 0.12, alpha: 0.13)
            ctx.saveGState()
            ctx.translateBy(x: 0, y: -2.6)
            ctx.addPath(path)
            ctx.fillPath()
            ctx.restoreGState()
            ctx.saveGState()
            ctx.translateBy(x: 0, y: -1.2)
            ctx.addPath(path)
            ctx.fillPath()
            ctx.restoreGState()

            // body: bluish at the ledge, white 20 points up
            ctx.saveGState()
            ctx.addPath(path)
            ctx.clip()
            if let grad = Overlay.bodyGradient {
                ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: base - 1), end: CGPoint(x: 0, y: base + 20),
                                       options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
            } else {
                ctx.setFillColor(red: 0.95, green: 0.97, blue: 1, alpha: 1)
                ctx.fill(CGRect(x: 0, y: 0, width: CGFloat(wPt), height: CGFloat(hPt)))
            }
            ctx.restoreGState()

            ctx.addPath(path)
            ctx.setStrokeColor(red: 0.42, green: 0.55, blue: 0.76, alpha: 0.42)
            ctx.setLineWidth(1)
            ctx.strokePath()

            // fluffy crest (skipped for the huge pile while the desktop is buried)
            if hPt <= 200, Art.dot16 < Art.images.count, let dotImg = Art.images[Art.dot16] {
                ctx.setAlpha(0.5)
                for v in d.vis {
                    let c0 = max(0, Int(ceilf(v.a / cwf)))
                    let c1 = min(d.n - 1, Int(v.b / cwf) - 1)
                    if c1 < c0 { continue }
                    for c in c0...c1 {
                        let hc = d.h[c]
                        if hc < 1.3 { continue }
                        let hx = hash01(c, 11)
                        let x: Float = (Float(c) + 0.5) * cwf + (hx - 0.5) * cwf
                        let r: Float = (1.9 + 1.5 * hash01(c, 5)) * min(1, hc / 3)
                        let y: Float = world.smooth(d, c) - r * 0.25
                        let rect = CGRect(x: CGFloat(x - r), y: base + CGFloat(y - r), width: CGFloat(r * 2), height: CGFloat(r * 2))
                        ctx.draw(dotImg, in: rect)
                    }
                }
                ctx.setAlpha(1)
            }
        }

        dl.layer.contents = ctx.makeImage()
        dl.layer.bounds = CGRect(x: 0, y: 0, width: CGFloat(wPt), height: CGFloat(hPt))
    }
}
