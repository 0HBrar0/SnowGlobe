# SnowGlobe for macOS

Snow for your Mac desktop. It falls, piles up on the tops of your windows and above the Dock, and behaves like powder: it slides when you drag a window, spills off the ends, lifts off when you yank a window down, and bursts into puffs when it lands.

**Not tested on a Mac yet.** This port was written on Windows from the Windows app and has only been built by GitHub Actions. Expect rough edges, and please open an issue when you find one.

Needs macOS 13 or later. Apple silicon and Intel.

## What works

- Snow in three depth layers with flutter and wind gusts. Light, medium or heavy.
- Drifts on window tops and above the Dock (or the bottom of the screen when the Dock is hidden or on a side).
- Snow follows its window, slides and spills with inertia, lifts off, breaks loose when shaken, falls as lumps onto whatever is below.
- The cursor stirs the flakes and ploughs, scoops or flicks the snow.
- Shake the snow globe (button, or shake the mouse).
- Weather: snow, rain, storm, leaves, petals, fireflies, meteors, mist, or follow a city (open-meteo.com, no account).
- Santa flies across and drops a present on a window. Click it to open it. The click still reaches the window under it.
- Snow plough, bury my desktop, fireplace that melts nearby snow, fairy lights (twinkle).
- Sounds, Christmas countdown, pause, pause while an app is fullscreen, start at login.
- One menu bar icon. No Dock icon. No Screen Recording or Accessibility permission: only window positions are read.

## Windows only for now

- Folder icons
- Wallpapers
- Freeze the screen
- Christmas tree and decorating
- Snowballs and the snowman
- Fairy lights that follow music

## Build

On a Mac with Xcode or the Xcode command line tools:

```
cd mac
bash build.sh
```

This builds a universal binary with Swift Package Manager, puts it in `dist/SnowGlobe.app` together with `../assets`, signs it ad hoc, and zips it to `dist/SnowGlobe-mac.zip`.

To try it without making the app bundle, run `swift run` from `mac/`. It finds `../assets` on its own.

GitHub Actions does the same on every push that touches `mac/` or `assets/` (`.github/workflows/mac.yml`) and attaches the zip to the release when a `v*` tag is pushed.

## First run

The app is signed ad hoc, not notarized. The first time, right-click `SnowGlobe.app` and choose Open, or allow it in System Settings, Privacy & Security.

Settings are kept in `~/Library/Application Support/SnowGlobe/settings.json`.

## Code

| File | What it holds |
| --- | --- |
| `App.swift`, `main.swift` | start-up, the frame clock, start at login |
| `Windows.swift` | screens and the window list, fullscreen check |
| `World.swift` | snow physics: flakes, drifts, lumps, puffs, cursor |
| `Features.swift` | weather, city, globe, Santa, plough, bury, fireplace, lights |
| `Overlay.swift` | the click-through window per screen and how drifts are painted |
| `Panel.swift` | the menu bar icon and the panel |
| `Audio.swift`, `Settings.swift`, `Art.swift` | sounds, saved settings, pictures and fonts |
