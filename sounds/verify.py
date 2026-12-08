"""Check every SnowGlobe sound by analysis and draw spectrogram contact sheets.

Run:  sounds/.venv/Scripts/python.exe sounds/verify.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
SND = HERE.parent / "assets" / "sounds"

# name: (seconds, channels, loop, max peak dBFS)
SPEC = {
    "thump.wav": (0.25, 1, False, -12), "thump2.wav": (0.25, 1, False, -12), "thump3.wav": (0.25, 1, False, -12),
    "whump.wav": (0.6, 1, False, -6), "swish.wav": (0.3, 1, False, -6),
    "crunch.wav": (0.25, 1, False, -12), "crunch2.wav": (0.25, 1, False, -12),
    "roll.wav": (1.5, 1, True, -6), "pop.wav": (0.2, 1, False, -6),
    "snowman.wav": (1.6, 1, False, -5.9), "globe.wav": (2.2, 2, False, -6), "santa.wav": (4.0, 2, True, -6),
    "present_drop.wav": (0.35, 1, False, -6), "present_open.wav": (1.4, 1, False, -6),
    "plough.wav": (2.0, 1, True, -6), "bury.wav": (3.0, 1, False, -5.9), "freeze.wav": (2.5, 1, False, -6),
    "scrape.wav": (0.5, 1, True, -6), "thaw.wav": (1.5, 1, False, -6), "fire.wav": (8.0, 2, True, -6),
    "click.wav": (0.08, 1, False, -12), "toggle_on.wav": (0.15, 1, False, -12), "toggle_off.wav": (0.15, 1, False, -12),
    "tab.wav": (0.1, 1, False, -12), "slider.wav": (0.05, 1, False, -18),
    "bauble.wav": (0.5, 1, False, -6), "bauble2.wav": (0.5, 1, False, -6), "bauble3.wav": (0.5, 1, False, -6),
    "star.wav": (1.2, 1, False, -5.9), "rain.wav": (6.0, 2, True, -6), "thunder.wav": (4.0, 1, False, -6),
    "wind.wav": (6.0, 2, True, -6), "hello.wav": (1.8, 1, False, -5.9),
}


def dbfs(v):
    return 20 * np.log10(max(v, 1e-9))


def main():
    problems = []
    rows = []
    data = {}
    extra = sorted(p.name for p in SND.glob("*.wav") if p.name not in SPEC)
    if extra:
        problems.append(f"unexpected files: {extra}")
    for name, (dur, ch, loop, maxpk) in SPEC.items():
        p = SND / name
        if not p.exists():
            problems.append(f"{name}: MISSING")
            continue
        sr, raw = wavfile.read(p)
        x = raw.astype(float) / 32768
        x2 = x if x.ndim == 2 else x[:, None]
        data[name] = (sr, x2)
        d = len(x2) / sr
        peak = dbfs(np.max(np.abs(x2)))
        rms = dbfs(np.sqrt(np.mean(x2 ** 2)))
        dc = float(np.max(np.abs(x2.mean(axis=0))))
        mono = x2.mean(axis=1)
        sp = np.abs(np.fft.rfft(mono * np.hanning(len(mono)))) ** 2
        fr = np.fft.rfftfreq(len(mono), 1 / sr)
        cen = float(np.sum(fr * sp) / np.sum(sp))
        edge = max(abs(x2[0]).max(), abs(x2[-1]).max())
        # loop seam: jump from the last sample back to the first, against the
        # typical sample-to-sample step inside the file
        seam = float(np.max(np.abs(x2[0] - x2[-1])))
        step = float(np.sqrt(np.mean(np.diff(x2, axis=0) ** 2)))
        step_max = float(np.max(np.abs(np.diff(x2, axis=0))))
        if loop:
            # loudness evenness: RMS of 8 equal slices, max/min in dB
            sl = np.array_split(mono, 8)
            r = [np.sqrt(np.mean(s ** 2)) for s in sl]
            even = dbfs(max(r) / min(r))
            loopcol = f"{seam:.4f} ({seam / step:.1f}x step, max step {step_max:.4f}) even {even:.1f}dB"
            if seam > step_max:
                problems.append(f"{name}: loop seam {seam:.4f} larger than any step inside the file")
        else:
            loopcol = f"edges {dbfs(edge):.0f} dB"
            if edge > 10 ** (-60 / 20):
                problems.append(f"{name}: start/end sample not near zero ({edge:.5f})")
        if sr != 44100 or raw.dtype != np.int16:
            problems.append(f"{name}: format {sr} {raw.dtype}")
        if x2.shape[1] != ch:
            problems.append(f"{name}: channels {x2.shape[1]} != {ch}")
        if abs(d - dur) > 0.002:
            problems.append(f"{name}: duration {d:.3f} != {dur}")
        if np.max(np.abs(raw)) >= 32767:
            problems.append(f"{name}: clips")
        if peak > maxpk + 0.05:
            problems.append(f"{name}: peak {peak:.1f} above {maxpk}")
        if rms < -50:
            problems.append(f"{name}: nearly silent ({rms:.1f} dB RMS)")
        if dc > 0.002:
            problems.append(f"{name}: DC offset {dc:.4f}")
        rows.append((name, d, x2.shape[1], peak, rms, cen, dc, loopcol))

    print(f"{'file':18} {'dur s':>6} {'ch':>2} {'peak dB':>8} {'RMS dB':>7} {'centroid Hz':>11} {'DC':>7}  loop seam / edges")
    for name, d, ch, peak, rms, cen, dc, loopcol in rows:
        print(f"{name:18} {d:6.3f} {ch:2d} {peak:8.1f} {rms:7.1f} {cen:11.0f} {dc:7.4f}  {loopcol}")
    print()
    print("PROBLEMS:" if problems else "ALL CHECKS PASSED")
    for p in problems:
        print("  -", p)

    if "--no-plots" not in sys.argv:
        sheets(data)
    return 1 if problems else 0


def sheets(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(data)
    per = 12
    for si in range(0, len(names), per):
        chunk = names[si:si + per]
        fig, axes = plt.subplots(3, 4, figsize=(16, 10), dpi=100)
        for ax in axes.flat:
            ax.axis("off")
        for ax, name in zip(axes.flat, chunk):
            sr, x2 = data[name]
            mono = x2.mean(axis=1)
            nper = 512 if len(mono) < sr else 1024
            nper = min(nper, max(64, len(mono) // 8))
            f, t, S = signal.spectrogram(mono, sr, nperseg=nper, noverlap=nper * 3 // 4)
            S = 10 * np.log10(S + 1e-14)
            ax.axis("on")
            ax.pcolormesh(t, f / 1000, S, vmin=S.max() - 70, vmax=S.max(), cmap="magma", shading="auto")
            ax.set_ylim(0, 12)
            ax.set_title(name, fontsize=10)
            ax.tick_params(labelsize=7)
            ax2 = ax.twinx()
            ax2.plot(np.arange(len(mono)) / sr, mono, color="cyan", lw=0.3, alpha=0.6)
            ax2.set_ylim(-1, 3)
            ax2.axis("off")
        fig.tight_layout()
        out = HERE / f"spectrograms_{si // per + 1}.png"
        fig.savefig(out)
        plt.close(fig)
        print("wrote", out)


if __name__ == "__main__":
    sys.exit(main())
