"""SnowGlobe sound effects, synthesized from scratch (numpy + scipy only).

Run:  sounds/.venv/Scripts/python.exe sounds/make_sounds.py
Writes 16-bit 44.1 kHz WAV files to assets/sounds/.

Everything is generated from seeded random numbers and maths, so the output is
identical on every run and contains no third-party samples.
"""
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "assets" / "sounds"
TAU = 2 * np.pi


# ----------------------------------------------------------------- helpers

def db(x):
    return 10 ** (x / 20)


def secs(d):
    return int(round(d * SR))


def tt(d):
    return np.arange(secs(d)) / SR


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, "low", fs=SR, output="sos"), x, axis=0)


def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, "high", fs=SR, output="sos"), x, axis=0)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), x, axis=0)


def svf(x, fc, q, mode="bp"):
    """Zero-delay state variable filter with a per-sample cutoff (for sweeps)."""
    fc = np.broadcast_to(np.asarray(fc, float), x.shape)
    g = np.tan(np.pi * np.clip(fc, 20, SR * 0.45) / SR)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    out = np.empty_like(x)
    ic1 = ic2 = 0.0
    want_lp = mode == "lp"
    for i in range(len(x)):
        v3 = x[i] - ic2
        v1 = a1[i] * ic1 + a2[i] * v3
        v2 = ic2 + a2[i] * ic1 + a3[i] * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        out[i] = v2 if want_lp else v1
    return out


def band(lo, hi, order=2):
    """Smooth band-pass magnitude curve for the FFT (circular) noise/filter."""
    def shape(f):
        f = np.maximum(f, 1e-9)
        m = 1 / np.sqrt(1 + (lo / f) ** (2 * order)) / np.sqrt(1 + (f / hi) ** (2 * order))
        m[0] = 0.0
        return m
    return shape


def loop_noise(n, rng, shape):
    """Noise that is exactly periodic over n samples (random-phase spectrum)."""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = shape(f) * np.exp(1j * rng.uniform(0, TAU, len(f)))
    x = np.fft.irfft(spec, n)
    return x / np.sqrt(np.mean(x ** 2))


def circ_filter(x, shape):
    """Filter a loop buffer circularly so it stays seamless."""
    f = np.fft.rfftfreq(x.shape[0], 1 / SR)
    m = shape(f)
    if x.ndim == 2:
        m = m[:, None]
    return np.fft.irfft(np.fft.rfft(x, axis=0) * m, x.shape[0], axis=0)


def slow_noise(n, rng, fc):
    """Smooth random wobble in roughly -1..1."""
    x = lp(rng.standard_normal(n + SR), fc)[SR:]
    return x / (np.max(np.abs(x)) + 1e-12)


def fade(x, fin=0.002, fout=0.008):
    x = x.copy()
    a, b = max(1, secs(fin)), max(1, secs(fout))
    wi = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    wo = 0.5 + 0.5 * np.cos(np.pi * (np.arange(b) + 1) / b)
    if x.ndim == 2:
        wi, wo = wi[:, None], wo[:, None]
    x[:a] *= wi
    x[-b:] *= wo
    return x


def pan(x, p):
    """Equal-power pan, p from -1 (left) to 1 (right); p may be an array."""
    th = (np.asarray(p) + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], axis=1)


def add(buf, sig, pos, wrap=False):
    """Mix sig into buf at sample pos; wrap=True folds the tail to the start."""
    n = buf.shape[0]
    pos = int(pos)
    if wrap:
        idx = (pos + np.arange(sig.shape[0])) % n
        np.add.at(buf, idx, sig)
    else:
        m = min(sig.shape[0], n - pos)
        if m > 0:
            buf[pos:pos + m] += sig[:m]


def ping(f, tau, rng=None, dur=None, attack=0.0004):
    """Tiny damped sine."""
    dur = dur or tau * 7
    t = tt(dur)
    ph = rng.uniform(0, TAU) if rng is not None else 0.0
    y = np.sin(TAU * f * t + ph) * np.exp(-t / tau)
    a = max(1, secs(attack))
    y[:a] *= np.linspace(0, 1, a)
    return y


def grain(rng, dur):
    """Windowed white-noise grain (filter the whole layer afterwards)."""
    n = max(8, secs(dur))
    return rng.standard_normal(n) * np.hanning(n)


# Partial tables: (frequency ratio, amplitude, decay seconds at 880 Hz)
MBOX = [(1, 1.0, .42), (2, .22, .24), (3.0, .07, .14), (6.27, .10, .035)]
BELL = [(.5, .20, .60), (1, 1.0, .50), (1.19, .50, .40), (1.5, .20, .30),
        (2, .60, .30), (2.66, .20, .15), (3.01, .25, .12), (4.1, .10, .08)]
GLASS = [(1, 1.0, .22), (2.32, .30, .11), (4.25, .12, .05), (6.63, .05, .03)]


def tone(f, dur, parts, rng, decay=1.0, detune=0.0025, attack=0.002):
    """Struck bar / bell: inharmonic partials, each a slightly detuned pair."""
    t = tt(dur)
    y = np.zeros_like(t)
    scale = decay * (880.0 / f) ** 0.5
    for r, a, tau in parts:
        fr = f * r
        if fr > SR * 0.45:
            continue
        e = np.exp(-t / (tau * scale))
        y += a * e * (np.sin(TAU * fr * t) +
                      0.5 * np.sin(TAU * fr * (1 + detune) * t + rng.uniform(0, TAU)))
    a = max(1, secs(attack))
    y[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    return y / 1.5


def reverb_ir(rng, dur=0.6, tau=0.14, bright=6000):
    t = tt(dur)
    ir = lp(rng.standard_normal(len(t)), bright) * np.exp(-t / tau)
    ir[:secs(0.006)] *= np.linspace(0, 1, secs(0.006))  # short pre-delay ramp
    return ir / np.sqrt(np.sum(ir ** 2))


def reverb(x, rng, mix=0.2, **kw):
    """A touch of room: convolution with decaying noise. Keeps the length."""
    if x.ndim == 2:
        wet = np.stack([signal.fftconvolve(x[:, c], reverb_ir(rng, **kw))[:len(x)]
                        for c in range(2)], axis=1)
        wet = 0.8 * wet + 0.2 * wet[:, ::-1]
    else:
        wet = signal.fftconvolve(x, reverb_ir(rng, **kw))[:len(x)]
    return x + mix * wet


def circ_reverb(x, rng, mix=0.2, **kw):
    """Same reverb, wrapped around the loop so the tail feeds the start."""
    n = x.shape[0]
    out = x.copy()
    for c in range(x.shape[1] if x.ndim == 2 else 1):
        ir = np.zeros(n)
        r = reverb_ir(rng, **kw)
        ir[:len(r)] = r
        ch = x[:, c] if x.ndim == 2 else x
        wet = np.fft.irfft(np.fft.rfft(ch) * np.fft.rfft(ir), n)
        if x.ndim == 2:
            out[:, c] += mix * wet
        else:
            out += mix * wet
    return out


SLEIGH = [2637.0, 3136.0, 3729.0, 4435.0, 5274.0]


def jingle(rng, amp=1.0, bells=4):
    """One shake of a strap of sleigh bells: a cluster of tiny metal strikes."""
    y = np.zeros(secs(0.4))
    for f0 in rng.choice(SLEIGH, bells, replace=False):
        f0 *= 1 + rng.uniform(-0.01, 0.01)
        for _ in range(rng.integers(2, 4)):
            off = secs(rng.uniform(0, 0.045))
            a = rng.uniform(0.4, 1.0)
            for r, pa in ((1, 1.0), (1.48, .6), (2.07, .35)):
                if f0 * r < 12000:
                    add(y, a * pa * ping(f0 * r, rng.uniform(.04, .09), rng, dur=0.33), off)
    rattle = hp(rng.standard_normal(secs(0.03)), 6000) * np.hanning(secs(0.03))
    add(y, 0.25 * rattle, 0)
    return amp * y / 4


def finish(x, peak_db, fin=0.002, fout=0.008, loop=False):
    """Remove DC, fade the ends (one-shots only) and set the peak level."""
    x = np.asarray(x, float)
    if loop:
        x = x - x.mean(axis=0)
    else:
        x = hp(x, 25)
        x = fade(x, fin, fout)
        x = x - x.mean(axis=0) * 0  # hp already removed DC
    return x * db(peak_db) / np.max(np.abs(x))


def save(name, x):
    OUT.mkdir(parents=True, exist_ok=True)
    wavfile.write(OUT / name, SR, np.round(np.clip(x, -1, 1) * 32767).astype(np.int16))


# ------------------------------------------------------------------ sounds

def thump(seed, f0=85.0, cut=650.0, dur=0.25, peak=-15.0):
    rng = np.random.default_rng(seed)
    t = tt(dur)
    n = lp(rng.standard_normal(len(t)), cut, 3)
    n *= (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.038)
    f = f0 * (1 + 0.7 * np.exp(-t / 0.02))
    pof = np.sin(TAU * np.cumsum(f) / SR) * (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.05)
    puff = bp(rng.standard_normal(len(t)), 1500, 4000) * np.exp(-t / 0.02) * 0.04
    return finish(n / np.max(np.abs(n)) * 0.8 + 0.7 * pof + puff, peak, 0.002, 0.03)


def whump():
    rng = np.random.default_rng(10)
    t = tt(0.6)
    body = svf(rng.standard_normal(len(t)), 900 * np.exp(-t / 0.12) + 180, 0.8, "lp")
    body *= (1 - np.exp(-t / 0.03)) * np.exp(-t / 0.13)
    f = 62 * (1 + 0.6 * np.exp(-t / 0.05))
    sub = np.sin(TAU * np.cumsum(f) / SR) * (1 - np.exp(-(t) / 0.02)) * np.exp(-t / 0.12)
    powder = bp(rng.standard_normal(len(t)), 2200, 7000)
    powder *= (1 - np.exp(-t / 0.08)) * np.exp(-t / 0.2) * (0.6 + 0.4 * slow_noise(len(t), rng, 40))
    x = body / np.max(np.abs(body)) + 0.6 * sub + 0.12 * powder / np.max(np.abs(powder))
    return finish(x, -9, 0.004, 0.08)


def swish():
    rng = np.random.default_rng(20)
    t = tt(0.3)
    fc = 900 * (5200 / 900) ** np.sin(np.pi * t / 0.3 * 0.8) ** 1.2
    x = svf(rng.standard_normal(len(t)), fc, 1.6)
    air = hp(rng.standard_normal(len(t)), 5000) * 0.08
    env = np.sin(np.pi * t / 0.3) ** 1.6
    return finish(lp((x + air) * env, 8000), -14, 0.004, 0.02)


def crunch(seed, pitch=1.0):
    rng = np.random.default_rng(seed)
    dur = 0.25
    t = tt(dur)
    n = len(t)
    lo, hi = np.zeros(n), np.zeros(n)
    for _ in range(34):
        pos = secs(rng.uniform(0, 0.19) ** 1.1)
        g = grain(rng, rng.uniform(0.003, 0.010)) * rng.uniform(0.3, 1.0)
        add(hi if rng.random() < 0.6 else lo, g, pos)
    grains = bp(lo, 700 * pitch, 2200 * pitch) + 0.8 * bp(hi, 2200 * pitch, 6000)
    sq_fc = (1150 + 350 * t / dur + 120 * slow_noise(n, rng, 30)) * pitch
    squeak = svf(rng.standard_normal(n), sq_fc, 9) * (0.5 + 0.5 * slow_noise(n, rng, 60)) ** 2
    env = (1 - np.exp(-t / 0.008)) * np.exp(-t / 0.085)
    x = grains / np.max(np.abs(grains)) + 0.22 * squeak / np.max(np.abs(squeak))
    return finish(lp(x, 7500) * env, -15, 0.002, 0.03)


def roll():
    rng = np.random.default_rng(30)
    n = secs(1.5)
    t = np.arange(n) / SR
    bed = loop_noise(n, rng, band(250, 1500, 2)) * (1 + 0.3 * np.sin(TAU * 3 * t / 1.5))
    g = np.zeros(n)
    for _ in range(190):
        add(g, grain(rng, rng.uniform(0.004, 0.013)) * rng.uniform(0.2, 1.0) ** 2,
            rng.integers(0, n), wrap=True)
    g = circ_filter(g, band(1100, 4200, 3))
    s = np.zeros(n)
    for _ in range(30):
        add(s, ping(rng.uniform(900, 1600), 0.004, rng) * rng.uniform(0.2, 1), rng.integers(0, n), wrap=True)
    x = 0.22 * bed + g / np.max(np.abs(g)) + 0.12 * s
    return finish(x, -14, loop=True)


def pop():
    rng = np.random.default_rng(40)
    t = tt(0.2)
    f = 290 + 260 * (1 - np.exp(-t / 0.018))
    y = np.sin(TAU * np.cumsum(f) / SR) * (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.032)
    y += 0.25 * np.sin(2 * TAU * np.cumsum(f) / SR) * np.exp(-t / 0.015)
    puff = lp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.012) * 0.12
    return finish(y + puff, -12, 0.001, 0.03)


def snowman():
    rng = np.random.default_rng(50)
    x = np.zeros(secs(1.6))
    notes = [72, 76, 79, 84, 88, 91]          # C major, rising, ends on a bright G
    times = [0.0, 0.13, 0.26, 0.39, 0.52, 0.68]
    for i, (m, tm) in enumerate(zip(notes, times)):
        last = i == len(notes) - 1
        add(x, tone(midi(m), 1.6 - tm, MBOX, rng, decay=1.5 if last else 0.9) * (1.0 if last else 0.8), secs(tm))
        add(x, 0.05 * bp(rng.standard_normal(secs(0.004)), 3000, 6000) * np.hanning(secs(0.004)), secs(tm))
    add(x, 0.35 * tone(midi(103), 0.9, GLASS, rng), secs(0.68))   # octave sparkle on the last note
    return finish(reverb(x, rng, 0.22, tau=0.18), -6, 0.001, 0.15)


def globe():
    rng = np.random.default_rng(60)
    dur = 2.2
    t = tt(dur)
    n = len(t)
    sw = np.sin(TAU * 1.45 * t)
    fc = 750 + 450 * sw + 500 * np.sin(np.pi * t / dur)
    w = svf(rng.standard_normal(n), fc, 1.1) + 0.06 * hp(rng.standard_normal(n), 4500)
    env = np.sin(np.pi * t / dur) ** 0.8 * (0.75 + 0.25 * np.sin(TAU * 2.9 * t + 1.0))
    x = pan(w * env / np.max(np.abs(w)), 0.8 * sw)
    scale = [96, 98, 101, 103, 105, 108, 110]
    for _ in range(16):
        tm = rng.uniform(0.25, 1.75)
        tw = tone(midi(rng.choice(scale)), 0.35, GLASS, rng, decay=0.5) * rng.uniform(0.08, 0.2)
        add(x, pan(tw, rng.uniform(-0.8, 0.8)), secs(tm))
    return finish(reverb(x, rng, 0.2, tau=0.2), -9, 0.02, 0.2)


def santa():
    rng = np.random.default_rng(70)
    n = secs(4.0)
    x = np.zeros((n, 2))
    hits = 12
    accent = [1.0, 0.55, 0.8, 0.55]
    for i in range(hits):
        pos = i * n / hits + rng.uniform(-0.006, 0.006) * SR
        p = 0.6 * np.sin(TAU * (pos / n))
        add(x, pan(jingle(rng, accent[i % 4]), p), pos % n, wrap=True)
    x = circ_filter(x, band(1900, 9000, 2))
    x = circ_reverb(x, rng, 0.35, tau=0.22, bright=7000)
    return finish(x, -10, loop=True)


def present_drop():
    rng = np.random.default_rng(80)
    x = thump(81, f0=95, cut=800, dur=0.35, peak=0) * 1.0
    box = ping(230, 0.02, dur=0.2) * 0.35 + ping(410, 0.012, dur=0.2) * 0.15
    add(x, box, secs(0.004))
    add(x, 0.22 * tone(3136, 0.3, GLASS, rng, decay=0.45), secs(0.03))
    return finish(reverb(x, rng, 0.1, tau=0.08), -11, 0.002, 0.04)


def present_open():
    rng = np.random.default_rng(90)
    dur = 1.4
    n = secs(dur)
    t = tt(dur)
    # paper rustle: crinkly bursts of bright noise
    imp = np.zeros(n)
    for _ in range(70):
        pos = secs(rng.uniform(0, 0.42))
        add(imp, grain(rng, rng.uniform(0.002, 0.012)) * rng.uniform(0.2, 1) ** 1.5, pos)
    rustle = bp(imp, 2500, 9000) + 0.3 * bp(imp, 900, 2500)
    rustle *= np.clip(t / 0.03, 0, 1) * np.exp(-np.clip(t - 0.3, 0, None) / 0.05)
    x = 0.28 * rustle / np.max(np.abs(rustle))
    # sparkly upward chime
    for i, m in enumerate([76, 80, 83, 88, 92, 95, 100]):
        tm = 0.34 + i * 0.055
        add(x, tone(midi(m), dur - tm, MBOX if i < 5 else GLASS, rng, decay=1.1) * (0.5 + 0.07 * i), secs(tm))
    for _ in range(9):
        tm = rng.uniform(0.6, 1.05)
        add(x, tone(midi(rng.choice([100, 104, 107, 112])), 0.3, GLASS, rng, decay=0.4) * rng.uniform(0.05, 0.14), secs(tm))
    return finish(reverb(x, rng, 0.22, tau=0.18), -7, 0.004, 0.15)


def plough():
    rng = np.random.default_rng(100)
    n = secs(2.0)
    t = np.arange(n) / SR
    eng = np.zeros(n)
    pulses = 28
    for i in range(pulses):
        a = 1.0 if i % 2 == 0 else 0.72
        f = 165 * (1 + rng.uniform(-0.02, 0.02))
        p = ping(f, 0.02, dur=0.09, attack=0.002) + 0.4 * ping(2 * f, 0.011, dur=0.09, attack=0.002) \
            + 0.15 * ping(3 * f, 0.007, dur=0.09, attack=0.002)
        add(eng, a * p, i * n / pulses, wrap=True)
    eng = circ_filter(eng, band(70, 900, 2))
    whirr = signal.sawtooth(TAU * 420 * t + 0.6 * np.sin(TAU * 14 * t), 0.5) * 0.05
    rough = np.abs(loop_noise(n, rng, band(15, 60, 2)))
    blade = loop_noise(n, rng, band(1800, 4000, 4)) * (0.45 + 0.55 * rough / rough.max())
    ring = loop_noise(n, rng, band(2900, 3100, 6)) * 0.3 * (0.5 + 0.5 * np.sin(TAU * 2 * t / 2.0))
    x = eng / np.max(np.abs(eng)) + whirr + 0.14 * (blade + ring)
    return finish(x, -14, loop=True)


def bury():
    rng = np.random.default_rng(110)
    dur = 3.0
    t = tt(dur)
    n = len(t)
    env = np.where(t < 2.4, (t / 2.4) ** 2, np.cos((t - 2.4) / 0.6 * np.pi / 2) ** 2)
    gust = 0.8 + 0.2 * slow_noise(n, rng, 4)
    rumble = lp(rng.standard_normal(n), 150, 2)
    wind = svf(rng.standard_normal(n), 200 * 5.5 ** (t / dur) * (1 + 0.15 * slow_noise(n, rng, 3)), 1.3)
    air = bp(rng.standard_normal(n), 3000, 8000)
    x = (1.0 * rumble / np.max(np.abs(rumble)) + 0.9 * wind / np.max(np.abs(wind))) * env * gust
    x += 0.10 * air / np.max(np.abs(air)) * env ** 1.6
    return finish(x, -6, 0.05, 0.1)


def freeze():
    rng = np.random.default_rng(120)
    dur = 2.5
    n = secs(dur)
    t = tt(dur)
    x = np.zeros(n)
    # crackles: dense at first, thinning out as the ice spreads
    for _ in range(120):
        tm = np.clip(rng.gamma(2.0, 0.33), 0.01, dur - 0.1)
        a = rng.uniform(0.15, 1.0) ** 3
        add(x, a * ping(rng.uniform(3000, 9500), rng.uniform(0.0012, 0.005), rng), secs(tm))
    for tm in [0.12, 0.55, 0.9, 1.5]:
        add(x, 0.5 * ping(rng.uniform(2200, 3800), 0.014, rng), secs(tm + rng.uniform(-0.03, 0.03)))
    # creaks: stick-slip pulse trains through a glassy resonance
    for tm in [0.3, 0.8, 1.35, 1.9]:
        d = rng.uniform(0.14, 0.26)
        m = secs(d)
        rate = np.linspace(rng.uniform(40, 70), rng.uniform(110, 170), m)
        ph = np.cumsum(rate) / SR
        imp = np.zeros(m)
        imp[np.flatnonzero(np.diff(np.floor(ph)) > 0)] = 1.0
        cr = signal.fftconvolve(imp, ping(rng.uniform(1900, 2900), 0.0035, rng))[:m] * np.hanning(m)
        add(x, 0.22 * cr, secs(tm))
    sh = np.zeros(n)
    for f in [5274, 6272, 7040, 8372]:
        sh += np.sin(TAU * f * t + rng.uniform(0, TAU)) * (0.5 + 0.5 * np.sin(TAU * rng.uniform(4, 9) * t))
    sh *= np.clip(t / 0.9, 0, 1) * np.clip((dur - t) / 0.8, 0, 1)
    x = x / np.max(np.abs(x)) + 0.035 * sh
    return finish(reverb(x, rng, 0.15, tau=0.12, bright=9000), -9, 0.002, 0.2)


def scrape():
    rng = np.random.default_rng(130)
    n = secs(0.5)
    t = np.arange(n) / SR
    car = loop_noise(n, rng, band(2300, 5200, 5)) + 0.5 * loop_noise(n, rng, band(3300, 3600, 5))
    rough = loop_noise(n, rng, band(40, 160, 2))
    x = car * np.clip(0.65 + 0.3 * rough, 0.1, 2) * (0.85 + 0.15 * np.sin(TAU * t / 0.5))
    return finish(x, -14, loop=True)


def drip(f0, rng):
    t = tt(0.16)
    f = f0 * (1 + 0.9 * (1 - np.exp(-t / 0.012)))
    y = np.sin(TAU * np.cumsum(f) / SR) * (1 - np.exp(-t / 0.001)) * np.exp(-t / 0.03)
    return y


def thaw():
    rng = np.random.default_rng(140)
    dur = 1.5
    t = tt(dur)
    x = np.zeros(len(t))
    for f0 in [6272, 5274, 4186, 3520, 2794]:
        f = f0 * 2 ** (-1.1 * t / dur)
        trem = 0.6 + 0.4 * np.sin(TAU * rng.uniform(5, 9) * t + rng.uniform(0, TAU))
        x += np.sin(TAU * np.cumsum(f) / SR) * trem
    x *= np.clip(t / 0.06, 0, 1) * np.exp(-t / 0.5) * 0.12
    add(x, 0.55 * drip(950, rng), secs(0.62))
    add(x, 0.25 * drip(1250, rng), secs(0.70))
    add(x, 0.5 * drip(760, rng), secs(1.05))
    return finish(reverb(x, rng, 0.25, tau=0.16), -10, 0.01, 0.2)


def fire():
    rng = np.random.default_rng(150)
    T = 8.0
    n = secs(T)
    t = np.arange(n) / SR

    def bed(shape):
        c = loop_noise(n, rng, shape)
        return np.stack([0.7 * c + 0.5 * loop_noise(n, rng, shape) for _ in range(2)], axis=1)

    mod = 1 + 0.25 * np.sin(TAU * 3 * t / T + 1) + 0.15 * np.sin(TAU * 7 * t / T + 2) \
        + 0.10 * np.sin(TAU * 13 * t / T)
    x = (1.0 * bed(band(35, 180, 2)) + 0.45 * bed(band(180, 1100, 1))
         + 0.035 * bed(band(2000, 6000, 1))) * mod[:, None] * 0.12
    cr = np.zeros((n, 2))
    for _ in range(170):                      # small crackles
        g = rng.standard_normal(secs(rng.uniform(0.0006, 0.004)))
        g *= np.exp(-np.arange(len(g)) / (len(g) / 3))
        add(cr, pan(g * rng.uniform(0.1, 1.0) ** 3, rng.uniform(-0.7, 0.7)), rng.integers(0, n), wrap=True)
    cr = circ_filter(cr, band(1200, 8000, 1))
    pops = np.zeros((n, 2))
    for _ in range(11):                       # bigger pops
        p = ping(rng.uniform(500, 1400), rng.uniform(0.006, 0.014), rng)
        p[:secs(0.002)] += 0.6 * rng.standard_normal(secs(0.002))
        add(pops, pan(p * rng.uniform(0.4, 1.0), rng.uniform(-0.5, 0.5)), rng.integers(0, n), wrap=True)
    pops = circ_filter(pops, band(300, 5000, 1))
    x += 0.5 * cr / np.max(np.abs(cr)) + 0.45 * pops / np.max(np.abs(pops))
    return finish(x, -8, loop=True)


def click():
    rng = np.random.default_rng(160)
    t = tt(0.08)
    y = ping(880, 0.009, dur=0.08) + 0.5 * ping(1420, 0.006, dur=0.08) + 0.2 * ping(2350, 0.003, dur=0.08)
    y += 0.3 * lp(rng.standard_normal(len(t)), 2500) * np.exp(-t / 0.002)
    return finish(y, -14, 0.0005, 0.02)


def toggle(up):
    rng = np.random.default_rng(170 if up else 171)
    t = tt(0.15)
    tick = ping(2600 if up else 2100, 0.0025, dur=0.15) + 0.4 * bp(rng.standard_normal(len(t)), 1500, 5000) * np.exp(-t / 0.0015)
    f0, f1 = (1760, 2349) if up else (2093, 1568)
    f = f0 + (f1 - f0) * (1 - np.exp(-t / 0.03))
    ph = TAU * np.cumsum(f) / SR
    glass = (np.sin(ph) + 0.25 * np.sin(2.32 * ph)) * (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.04)
    return finish(reverb(tick + 0.45 * glass, rng, 0.12, tau=0.06), -14, 0.0005, 0.03)


def tab():
    rng = np.random.default_rng(180)
    t = tt(0.1)
    y = ping(520, 0.011, dur=0.1, attack=0.001) + 0.35 * ping(980, 0.006, dur=0.1, attack=0.001)
    y += 0.5 * bp(rng.standard_normal(len(t)), 800, 3500) * (1 - np.exp(-t / 0.001)) * np.exp(-t / 0.007)
    return finish(y, -16, 0.001, 0.02)


def slider():
    rng = np.random.default_rng(190)
    t = tt(0.05)
    y = ping(2200, 0.0035, dur=0.05) + 0.4 * ping(3300, 0.002, dur=0.05)
    y += 0.2 * hp(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.001)
    return finish(y, -20, 0.0004, 0.01)


def bauble(seed, m):
    rng = np.random.default_rng(seed)
    x = tone(midi(m), 0.5, GLASS, rng, decay=0.9, detune=0.0012)
    x[:secs(0.003)] += 0.04 * hp(rng.standard_normal(secs(0.003)), 4000) * np.hanning(secs(0.003))
    return finish(reverb(x, rng, 0.18, tau=0.12), -10, 0.001, 0.08)


def star():
    rng = np.random.default_rng(210)
    dur = 1.2
    t = tt(dur)
    x = np.zeros(len(t))
    for i, m in enumerate([72, 76, 79, 83, 86, 91]):      # Cmaj9, strummed upward
        tm = i * 0.028
        add(x, tone(midi(m), dur - tm, MBOX, rng, decay=1.4, detune=0.004) * 0.7, secs(tm))
    x *= 0.85 + 0.15 * np.sin(TAU * 6.5 * t)               # shimmer
    for _ in range(12):
        tm = rng.uniform(0.12, 0.8)
        add(x, tone(midi(rng.choice([96, 98, 100, 103, 107, 108])), 0.3, GLASS, rng, decay=0.4) * rng.uniform(0.06, 0.16), secs(tm))
    return finish(reverb(x, rng, 0.25, tau=0.2), -6, 0.001, 0.2)


def rain():
    rng = np.random.default_rng(220)
    T = 6.0
    n = secs(T)
    t = np.arange(n) / SR
    x = np.stack([loop_noise(n, rng, band(450, 3200, 2)) for _ in range(2)], axis=1)
    x *= (1 + 0.12 * np.sin(TAU * 2 * t / T) + 0.08 * np.sin(TAU * 5 * t / T + 1))[:, None] * 0.10
    d = np.zeros((n, 2))
    for _ in range(1100):                    # patter
        p = ping(rng.uniform(1500, 4500), rng.uniform(0.0015, 0.004), rng, attack=0.0008) * rng.uniform(0.1, 1.0) ** 2.5
        add(d, pan(p, rng.uniform(-0.9, 0.9)), rng.integers(0, n), wrap=True)
    for _ in range(45):                      # a few fatter drops
        p = ping(rng.uniform(450, 950), 0.007, rng) * rng.uniform(0.2, 0.6)
        add(d, pan(p, rng.uniform(-0.7, 0.7)), rng.integers(0, n), wrap=True)
    x += 0.4 * circ_filter(d, band(300, 5000, 3)) / np.max(np.abs(d))
    return finish(x, -13, loop=True)


def thunder():
    rng = np.random.default_rng(230)
    dur = 4.0
    t = tt(dur)
    n = len(t)
    env = np.zeros(n)
    for tk, a, d in [(0.04, 1.0, 0.5), (0.5, 0.7, 0.6), (1.0, 0.8, 0.7), (1.6, 0.5, 0.8), (2.3, 0.35, 0.9)]:
        u = np.clip(t - tk, 0, None)
        env += a * (1 - np.exp(-u / 0.06)) * np.exp(-u / d) * (t >= tk)
    low = lp(rng.standard_normal(n), 90, 2)
    mid = bp(rng.standard_normal(n), 100, 380, 2)
    crack = bp(rng.standard_normal(n), 300, 900, 1) * np.exp(-np.clip(t - 0.04, 0, None) / 0.25) * (t >= 0.04)
    x = (low / np.max(np.abs(low)) + 0.5 * mid / np.max(np.abs(mid))) * env * (0.7 + 0.3 * slow_noise(n, rng, 6))
    x += 0.06 * crack / np.max(np.abs(crack))
    return finish(x, -8, 0.05, 0.6)


def wind():
    rng = np.random.default_rng(240)
    T = 6.0
    n = secs(T)
    t = np.arange(n) / SR
    x = np.zeros((n, 2))
    bands = [(260, 1, 1.0), (380, 2, 0.9), (520, 3, 0.8), (700, 2, 0.6), (950, 5, 0.4), (1300, 3, 0.25)]
    for fc, k, a in bands:
        ph = rng.uniform(0, TAU)
        for c in range(2):
            m = (0.5 + 0.5 * np.sin(TAU * k * t / T + ph + 0.3 * c)) ** 1.5
            x[:, c] += a * loop_noise(n, rng, band(fc / 1.25, fc * 1.25, 3)) * m
    for c in range(2):
        x[:, c] += 0.35 * loop_noise(n, rng, band(90, 500, 1)) + 0.03 * loop_noise(n, rng, band(2500, 6000, 1))
    return finish(x, -14, loop=True)


def hello():
    rng = np.random.default_rng(250)
    dur = 1.8
    x = np.zeros(secs(dur))
    for m, tm, a in [(76, 0.0, 0.8), (79, 0.2, 0.85), (84, 0.42, 1.0)]:   # E G C: cozy and rising
        add(x, a * tone(midi(m), dur - tm, BELL, rng, decay=0.9), secs(tm))
        add(x, 0.3 * a * tone(midi(m + 12), 0.6, MBOX, rng), secs(tm))
    for tm, a in [(0.42, 0.20), (0.60, 0.13), (0.78, 0.16), (0.96, 0.09)]:
        add(x, a * hp(jingle(rng), 2000), secs(tm))
    return finish(reverb(x, rng, 0.22, tau=0.2), -6, 0.001, 0.25)


SOUNDS = {
    "thump.wav": lambda: thump(1),
    "thump2.wav": lambda: thump(2, f0=74, cut=540),
    "thump3.wav": lambda: thump(3, f0=98, cut=780),
    "whump.wav": whump,
    "swish.wav": swish,
    "crunch.wav": lambda: crunch(21),
    "crunch2.wav": lambda: crunch(22, pitch=1.15),
    "roll.wav": roll,
    "pop.wav": pop,
    "snowman.wav": snowman,
    "globe.wav": globe,
    "santa.wav": santa,
    "present_drop.wav": present_drop,
    "present_open.wav": present_open,
    "plough.wav": plough,
    "bury.wav": bury,
    "freeze.wav": freeze,
    "scrape.wav": scrape,
    "thaw.wav": thaw,
    "fire.wav": fire,
    "click.wav": click,
    "toggle_on.wav": lambda: toggle(True),
    "toggle_off.wav": lambda: toggle(False),
    "tab.wav": tab,
    "slider.wav": slider,
    "bauble.wav": lambda: bauble(201, 91),    # G6
    "bauble2.wav": lambda: bauble(202, 95),   # B6
    "bauble3.wav": lambda: bauble(203, 98),   # D7
    "star.wav": star,
    "rain.wav": rain,
    "thunder.wav": thunder,
    "wind.wav": wind,
    "hello.wav": hello,
}


if __name__ == "__main__":
    for name, fn in SOUNDS.items():
        save(name, fn())
        print("wrote", name)
    print(len(SOUNDS), "files in", OUT)
