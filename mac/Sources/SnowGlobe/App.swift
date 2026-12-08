import AppKit
import QuartzCore
import ServiceManagement

/// Start at login, through the system's Login Items list.
enum LoginItem {
    static var isOn: Bool {
        return SMAppService.mainApp.status == .enabled
    }

    /// Returns true when the change worked.
    static func set(_ on: Bool) -> Bool {
        do {
            if on {
                try SMAppService.mainApp.register()
            } else {
                try SMAppService.mainApp.unregister()
            }
            return true
        } catch {
            NSLog("SnowGlobe: start at login failed: %@", String(describing: error))
            return false
        }
    }
}

/// Runs the simulation and puts each frame on the overlays. Everything happens on the main thread.
final class Engine: NSObject {
    let cfg: Settings
    let world: World
    private var overlays: [Overlay] = []
    private var link: AnyObject?
    private var fallback: Timer?
    private var watchdog: Timer?
    private var lastTick: Double = 0
    private var lastScan: Double = -1
    private var lastChange: Double = 0
    private var lastLinkTick: Double = 0
    private var wasIdle = false
    private var started = false

    init(cfg: Settings) {
        self.cfg = cfg
        self.world = World(cfg: cfg)
        super.init()
    }

    func start() {
        if started { return }
        started = true
        Art.build()
        Desktop.scanScreens()
        Desktop.scanWindows()
        world.sound = { name, vol, pan in Audio.play(name, vol, pan) }
        world.loopSound = { name, vol in Audio.loop(name, vol) }
        world.setup()
        buildOverlays()

        NotificationCenter.default.addObserver(self, selector: #selector(screensChanged(_:)),
                                               name: NSApplication.didChangeScreenParametersNotification, object: nil)
        let wd = Timer(timeInterval: 0.25, target: self, selector: #selector(watchdogFired(_:)), userInfo: nil, repeats: true)
        RunLoop.main.add(wd, forMode: .common)
        watchdog = wd
    }

    private func buildOverlays() {
        stopLink()
        for o in overlays { o.close() }
        overlays.removeAll()
        let all = NSScreen.screens
        for i in 0..<all.count where i < Desktop.screens.count {
            overlays.append(Overlay(screen: all[i], info: Desktop.screens[i], index: i))
        }
        startClock()
    }

    // ---- the frame clock: the display's own refresh on macOS 14 and later, a 60 Hz timer before that

    private func startClock() {
        lastLinkTick = CACurrentMediaTime()
        var linked = false
        if #available(macOS 14.0, *) {
            if let v = overlays.first?.view {
                let l = v.displayLink(target: self, selector: #selector(linkFired(_:)))
                l.add(to: .main, forMode: .common)
                link = l
                linked = true
            }
        }
        if !linked { startFallback() }
    }

    private func stopLink() {
        if #available(macOS 14.0, *) {
            if let l = link as? CADisplayLink { l.invalidate() }
        }
        link = nil
    }

    private func startFallback() {
        if fallback != nil { return }
        let t = Timer(timeInterval: 1.0 / 60.0, target: self, selector: #selector(timerFired(_:)), userInfo: nil, repeats: true)
        RunLoop.main.add(t, forMode: .common)
        fallback = t
    }

    @objc private func linkFired(_ sender: Any) {
        lastLinkTick = CACurrentMediaTime()
        tick()
    }

    @objc private func timerFired(_ sender: Any) {
        tick()
    }

    @objc private func watchdogFired(_ sender: Any) {
        // if the display link has gone quiet (for example the screen it belongs to went away), fall back to the timer
        if fallback == nil && CACurrentMediaTime() - lastLinkTick > 1.0 { startFallback() }
        tick()
    }

    @objc private func screensChanged(_ note: Notification) {
        NSObject.cancelPreviousPerformRequests(withTarget: self, selector: #selector(rebuild), object: nil)
        perform(#selector(rebuild), with: nil, afterDelay: 0.4)
    }

    @objc private func rebuild() {
        Desktop.scanScreens()
        Desktop.scanWindows()
        world.setup()
        buildOverlays()
    }

    private func tick() {
        let now = CACurrentMediaTime()

        var anyShown = false
        for o in overlays {
            let full = o.index < Desktop.screens.count && Desktop.screens[o.index].fullscreen
            let show = !cfg.paused && !(cfg.pauseFullscreen && full)
            o.setShown(show)
            if show { anyShown = true }
        }
        if !anyShown {
            // nothing to draw (paused, or an app is fullscreen): look again four times a second
            if now - lastTick < 0.25 { return }
            lastTick = now
            wasIdle = true
            Desktop.scanWindows()
            world.idle()
            return
        }

        // 60 frames a second is plenty for falling snow; go as fast as the display while something moves
        let fast = world.anyWindowMoving || world.lively
        if now - lastTick < (fast ? 0.004 : 0.0125) { return }
        let dt: Float = wasIdle ? 0.001 : clampf(Float(now - lastTick), 0.001, 0.05)
        lastTick = now
        wasIdle = false

        // the window list: every frame while a button is held or something just moved, else 7 times a second
        let mouseDown = (NSEvent.pressedMouseButtons & 1) != 0
        if mouseDown || now - lastChange < 0.6 || now - lastScan > 0.14 {
            if Desktop.scanWindows() { lastChange = now }
            lastScan = now
        }

        let p = NSEvent.mouseLocation
        world.rawCursorX = Float(p.x)
        world.rawCursorY = Float(Desktop.primaryHeight - p.y)
        world.leftDown = mouseDown

        world.step(dt)
        world.buildFrame()

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        for o in overlays where o.shown {
            o.render(world, now)
        }
        CATransaction.commit()
        for d in world.order { d.urgent = false }
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    private let cfg = Settings.load()
    private var engine: Engine?
    private var panel: PanelController?

    func applicationDidFinishLaunching(_ notification: Notification) {
        Art.registerFonts()
        Audio.enabled = cfg.sounds
        Audio.volume = cfg.volume
        cfg.startAtLogin = LoginItem.isOn

        let e = Engine(cfg: cfg)
        e.start()
        engine = e

        let p = PanelController(cfg: cfg, world: e.world)
        p.install()
        panel = p

        if !cfg.firstRunDone {
            cfg.firstRunDone = true
            cfg.save()
            Audio.play("hello", 0.6, 0)
        }
    }

    func applicationWillTerminate(_ notification: Notification) {
        cfg.save()
        Audio.stopAll()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return false
    }
}
