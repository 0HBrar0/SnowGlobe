import AppKit

// SnowGlobe for macOS: a menu bar app with no Dock icon.
let application = NSApplication.shared
let appDelegate = AppDelegate()
application.delegate = appDelegate
application.setActivationPolicy(.accessory)
application.run()
