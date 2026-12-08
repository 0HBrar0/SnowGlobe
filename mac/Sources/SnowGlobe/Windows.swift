import AppKit
import CoreGraphics

/// One window on screen. All numbers are points in the global top-left coordinate
/// space that CGWindowList uses: (0,0) is the top-left corner of the main display, y grows downward.
struct WinInfo: Equatable {
    var id: Int
    var l: Float
    var t: Float
    var w: Float
    var h: Float
    var r: Float { return l + w }
    var b: Float { return t + h }
}

struct ScreenInfo {
    var l: Float = 0
    var t: Float = 0
    var w: Float = 0
    var h: Float = 0
    var visTop: Float = 0        // bottom of the menu bar
    var barY: Float = 0          // top of the Dock, or the bottom of the screen
    var fullscreen = false
    var scale: CGFloat = 2
    var r: Float { return l + w }
    var b: Float { return t + h }
}

/// What is on the desktop right now: screens, and windows in z-order (front first).
/// Only window bounds are read, so no Screen Recording permission is needed.
enum Desktop {
    static var wins: [WinInfo] = []
    static var screens: [ScreenInfo] = []
    static var primaryHeight: CGFloat = 900
    static var areaL: Float = 0, areaT: Float = 0, areaR: Float = 1440, areaB: Float = 900
    static let ownPid = Int(ProcessInfo.processInfo.processIdentifier)
    private static var sawMenuBar = false

    /// Reads the screen layout. AppKit measures from the bottom-left of the main display,
    /// so every rectangle is flipped here once.
    static func scanScreens() {
        let all = NSScreen.screens
        var out: [ScreenInfo] = []
        guard let first = all.first else { screens = out; return }
        primaryHeight = first.frame.height
        var l = Float.greatestFiniteMagnitude, t = Float.greatestFiniteMagnitude
        var r = -Float.greatestFiniteMagnitude, b = -Float.greatestFiniteMagnitude
        for s in all {
            let f = s.frame, v = s.visibleFrame
            var info = ScreenInfo()
            info.l = Float(f.minX)
            info.t = Float(primaryHeight - f.maxY)
            info.w = Float(f.width)
            info.h = Float(f.height)
            info.visTop = Float(primaryHeight - v.maxY)
            info.barY = Float(primaryHeight - v.minY)
            info.scale = s.backingScaleFactor
            out.append(info)
            l = min(l, info.l); t = min(t, info.t); r = max(r, info.r); b = max(b, info.b)
        }
        screens = out
        areaL = l; areaT = t; areaR = r; areaB = b
    }

    static func screenIndex(atX x: Float, y: Float) -> Int? {
        for i in 0..<screens.count {
            let s = screens[i]
            if x >= s.l && x < s.r && y >= s.t && y < s.b { return i }
        }
        return nil
    }

    /// Reads the window list. Returns true when anything moved, appeared or went away.
    @discardableResult
    static func scanWindows() -> Bool {
        var found: [WinInfo] = []
        let n = screens.count
        var exact = [Bool](repeating: false, count: n)
        var near = [Bool](repeating: false, count: n)
        var menuBar = [Bool](repeating: false, count: n)

        let opts: CGWindowListOption = [.optionOnScreenOnly, .excludeDesktopElements]
        if let list = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {
            for w in list {
                guard let layer = w[kCGWindowLayer as String] as? Int else { continue }
                if layer != 0 && layer != 24 { continue }
                if let pid = w[kCGWindowOwnerPID as String] as? Int, pid == ownPid { continue }
                guard let bd = w[kCGWindowBounds as String] as? [String: Any],
                      let rc = CGRect(dictionaryRepresentation: bd as CFDictionary) else { continue }
                let wl = Float(rc.minX), wt = Float(rc.minY), ww = Float(rc.width), wh = Float(rc.height)

                if layer == 24 {
                    // the menu bar: when it is gone from a screen, an app is fullscreen there
                    for i in 0..<n {
                        let s = screens[i]
                        let atTop: Bool = abs(wt - s.t) < 2 && wh < 80
                        let wide: Bool = ww >= s.w * 0.9
                        let onThis: Bool = wl < s.r && wl + ww > s.l
                        if atTop && wide && onThis {
                            menuBar[i] = true
                            sawMenuBar = true
                        }
                    }
                    continue
                }

                if let alpha = w[kCGWindowAlpha as String] as? Double, alpha < 0.05 { continue }
                for i in 0..<n {
                    let s = screens[i]
                    let spansX: Bool = wl <= s.l + 1 && wl + ww >= s.r - 1
                    let sides: Bool = spansX && wt + wh >= s.b - 1
                    if sides && wt <= s.t + 1 { exact[i] = true }
                    if sides && wt <= s.t + 50 { near[i] = true }
                }
                if ww < 40 || wh < 40 { continue }
                let id = (w[kCGWindowNumber as String] as? Int) ?? 0
                found.append(WinInfo(id: id, l: wl, t: wt, w: ww, h: wh))
            }
        }

        var changed = found != wins
        for i in 0..<n {
            let full = exact[i] || (near[i] && sawMenuBar && !menuBar[i])
            if screens[i].fullscreen != full {
                screens[i].fullscreen = full
                changed = true
            }
        }
        wins = found
        return changed
    }
}
