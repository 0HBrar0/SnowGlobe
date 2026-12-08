# SnowGlobe artwork progress

How it works
- `render_art.py` holds the old modes and loads every `modes_*.py` next to it (new modes register in `MODES`).
  - `modes_00_common.py` helpers, `10_icons`, `20_sprites`, `30_santa`, `40_ornaments`, `50_hearth` (fireplace + tree),
    `60_folders`, `65_weather`, `70_wallpapers`.
- `build.py` (run with `.venv/Scripts/python`) renders an asset to `art/raw/` at 2-3x size, then fits it into its final canvas in `assets/`.
  - `build.py render <name> [samples]`, `build.py finish <name>`, `build.py sheet out.png <names> [cell]`, `build.py icons`
  - Asset names, sizes and margins are in the table at the top of `build.py`.
- `pack_icons.py` makes the .ico / .icns / tray / menu-bar files (`build.py icons`), `pack_folders.py` the folder .ico files.
- `make_frost.py <out.png>` generates the frost texture (numpy + Pillow, not Blender).
- Wallpapers: `SG_WALL_RES=3840x2160 build.py render wall_cabin_night wall_snowy_forest wall_fireside 160` (native 4K).

State (2026-12-07)
- All modes are written and have had at least one reviewed draft render.
- Final pass running: every sprite at full samples, then the three wallpapers at native 4K. Log: `art/raw/_final.log`.

Done and reviewed
- A icons: icon_1024 copy, icon_small_256, SnowGlobe.ico, SnowGlobe.icns, tray_*.png, tray.ico, menubar_template(.png, @2x)
  (re-run `build.py icons` after the final icon_small render)
- B drafts approved: presents x4, snowball, snowman hat/scarf/face/arm, plough, santa, fireplace (+meta), tree, ornaments x10
- C drafts approved: six folders (PNG); .ico packing left
- 15: leaves x3, petal, frost.png
- D drafts approved: cabin_night, snowy_forest, fireside

Left
- Check the final renders, pack folder .ico files, re-pack icons, final size check of every file.
