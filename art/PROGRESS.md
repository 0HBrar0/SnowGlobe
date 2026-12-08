# SnowGlobe artwork progress

How it works
- `render_art.py` holds the old modes and loads every `modes_*.py` next to it (new modes register in `MODES`).
- `build.py` (run with `.venv/Scripts/python`) renders an asset to `art/raw/`, then fits it into its final canvas in `assets/`.
  - `build.py render <name> [samples]`, `build.py finish <name>`, `build.py sheet out.png <names>`, `build.py icons`
- Asset names and sizes are in the table at the top of `build.py`.

Done
- (nothing yet)

Left
- A icons, B sprites, C folders, D wallpapers (see build.py table)
