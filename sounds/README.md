# SnowGlobe sounds

All 33 sound effects are synthesized from scratch (maths and seeded random
numbers, no samples), so they can ship freely with the app.

- `make_sounds.py` writes the WAV files (16-bit, 44.1 kHz) to `../assets/sounds/`.
- `verify.py` prints a table (duration, peak, RMS, spectral centroid, DC, loop
  seam) and draws `spectrograms_1..3.png` here. It exits non-zero if a file is
  missing, clips, is silent, has DC offset, the wrong length, or a loop seam.

## Run

From `E:\void\snowglobe`:

```
E:\void\.tools\uv\uv.exe venv sounds\.venv
E:\void\.tools\uv\uv.exe pip install --python sounds\.venv\Scripts\python.exe numpy scipy matplotlib
sounds\.venv\Scripts\python.exe sounds\make_sounds.py
sounds\.venv\Scripts\python.exe sounds\verify.py
```

Output is the same on every run (fixed seeds).

## Notes

- Loops (`roll`, `santa`, `plough`, `scrape`, `fire`, `rain`, `wind`) are built
  circularly: noise is made periodic in the FFT domain and events, filters and
  reverb wrap around the end, so they loop with no click and need no crossfade.
- Stereo files: `globe`, `santa`, `fire`, `rain`, `wind`. The rest are mono.
- Levels: jingles peak at -6 dBFS; frequent sounds are quieter (thump/crunch
  -15, click -14, tab -16, slider -20). Change the peak in each `finish(...)` call.
- To add a variation, add a line to `SOUNDS` with a new seed.
