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
- Wallpapers: `SG_WALL_RES=3840x2160 build.py render wall_cabin_night wall_snowy_forest wall_fireside 160` (native 4K, about 3 min each).
- `art/raw/` holds the full-size renders and review sheets (`_*.png`); it is safe to delete.

State (2026-12-07): everything in the brief is rendered at final quality, packed and size-checked.

Done
- A icons: icon_1024, icon_small_256, SnowGlobe.ico, SnowGlobe.icns, tray_16..64.png, tray.ico, menubar_template(.png, @2x)
- B sprites: santa, present_red/green/gold/open, snowman_hat/scarf/face/arm, snowball, plough, fireplace (+ fireplace_meta.txt),
  tree, orn_* x10, leaf_1..3, petal, frost
- C folders: snowy, gift, gingerbread, frosted, sweater, cabin (PNG + ICO)
- D wallpapers: cabin_night, snowy_forest, fireside (native 3840x2160 JPG + 480x270 thumbs)

Left
- Nothing required. Possible polish if wanted: a shaded (not flat) moon rim, a less cloud-like frost pattern on the frosted
  folder, real fur on the reindeer, a more varied maple leaf.
