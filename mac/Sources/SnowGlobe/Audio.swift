import Foundation
import AVFoundation

/// The app's sounds. One-shot sounds use a small pool of players; looping sounds fade in and out.
enum Audio {
    static var enabled = true
    static var volume: Float = 0.7

    private final class LoopVoice {
        let player: AVAudioPlayer
        var target: Float = 0
        var stopAt: Double = 0
        init(player: AVAudioPlayer) { self.player = player }
    }

    private static var clips: [String: Data] = [:]
    private static var missing = Set<String>()
    private static var voices: [AVAudioPlayer] = []
    private static var loops: [String: LoopVoice] = [:]

    private static func now() -> Double { return ProcessInfo.processInfo.systemUptime }

    private static func clip(_ name: String) -> Data? {
        if let d = clips[name] { return d }
        if missing.contains(name) { return nil }
        if let url = Art.url("sounds/" + name + ".wav"), let d = try? Data(contentsOf: url) {
            clips[name] = d
            return d
        }
        missing.insert(name)
        return nil
    }

    /// Plays a sound once. Names with variations (thump, crunch, bauble) pick one at random.
    static func play(_ name: String, _ vol: Float = 1, _ pan: Float = 0) {
        if !enabled || vol <= 0 { return }
        var pick = name
        if name == "thump" || name == "bauble" {
            let k = Int.random(in: 0..<3)
            if k > 0 { pick = name + String(k + 1) }
        } else if name == "crunch" && Bool.random() {
            pick = "crunch2"
        }
        guard let data = clip(pick) ?? clip(name) else { return }
        voices.removeAll { !$0.isPlaying }
        if voices.count > 24 { return }
        guard let p = try? AVAudioPlayer(data: data) else { return }
        p.volume = max(0, min(1, vol * volume))
        p.pan = max(-1, min(1, pan)) * 0.6
        if p.play() { voices.append(p) }
    }

    /// Starts, changes or stops (vol 0) a looping sound. Safe to call every frame.
    static func loop(_ name: String, _ vol: Float) {
        let t = now()
        if !enabled || vol <= 0 {
            guard let v = loops[name] else { return }
            if v.target != 0 {
                v.target = 0
                v.player.setVolume(0, fadeDuration: 0.6)
                v.stopAt = t + 0.7
            } else if v.player.isPlaying && t > v.stopAt {
                v.player.pause()
            }
            return
        }
        let want = max(0, min(1, vol * volume))
        if let v = loops[name] {
            if !v.player.isPlaying {
                v.player.volume = 0
                v.target = 0
                _ = v.player.play()
            }
            if abs(v.target - want) > 0.01 {
                v.target = want
                v.player.setVolume(want, fadeDuration: 0.5)
            }
            return
        }
        guard let data = clip(name), let p = try? AVAudioPlayer(data: data) else { return }
        p.numberOfLoops = -1
        p.volume = 0
        let v = LoopVoice(player: p)
        loops[name] = v
        if p.play() {
            v.target = want
            p.setVolume(want, fadeDuration: 0.8)
        }
    }

    static func stopAll() {
        for p in voices { p.stop() }
        voices.removeAll()
        for (_, v) in loops {
            v.player.stop()
            v.target = 0
        }
    }
}
