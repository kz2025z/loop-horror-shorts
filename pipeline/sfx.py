"""Synthesised sound design for the 4:44 pilot (no downloaded samples)."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
R = np.random.default_rng(11)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lpf(x, f):
    return sosfilt(butter(2, f, 'lowpass', fs=SR, output='sos'), x)


def hpf(x, f):
    return sosfilt(butter(2, f, 'highpass', fs=SR, output='sos'), x)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def space(x, secs=0.8, wet=0.25):
    n = int(secs * SR); ir = R.normal(0, 1, n) * np.exp(-np.linspace(0, 6, n)); ir[0] = 0
    y = fftconvolve(x, ir)[:len(x)]
    return x * (1 - wet) + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()


class Mix:
    def __init__(self, T):
        self.N = int(T * SR); self.a = np.zeros(self.N); self.t = np.arange(self.N) / SR

    def add(self, sig, at, g=1.0):
        i = int(at * SR)
        if i >= self.N: return
        n = min(len(sig), self.N - i); self.a[i:i + n] += sig[:n] * g

    def span(self, a, b):
        return slice(int(a * SR), int(b * SR))


# ---------- sound recipes ----------
def step(soft=1.0):
    n = int(0.12 * SR)
    s = lpf(R.standard_normal(n), 900) * env(n, 0.002, 0.025) * 3 + np.sin(2 * np.pi * 70 * np.arange(n) / SR) * env(n, 0.001, 0.03)
    return s * soft


def ding(f=1046, detune=1.0):
    n = int(1.6 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * detune * t) for m, a in ((1, 1), (2.01, 0.4), (3.02, 0.2))) * env(n, 0.003, 0.45)
    return s * 0.5


def slide(dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bp(R.standard_normal(n), 120, 900) * np.sin(np.pi * t / dur) ** 0.7
    s += 0.3 * np.sin(2 * np.pi * 55 * t) * np.sin(np.pi * t / dur)
    return s * 0.5


def clunk(f=80):
    n = int(0.5 * SR)
    return (np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 0.001, 0.08) + lpf(R.standard_normal(n), 1500) * env(n, 0.001, 0.03) * 2) * 0.7


def creak(dur=1.8, f0=70, f1=120):
    """Door hinge: rough pulse train with wobbling pitch through resonances."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) + 12 * np.sin(2 * np.pi * 3.1 * t) + 6 * R.standard_normal(n).cumsum() / np.sqrt(n) * 3
    ph = np.cumsum(f / SR)
    pulses = (np.mod(ph, 1.0) < 0.05).astype(float) * (0.6 + 0.4 * R.random(n))
    s = bp(pulses, 400, 2400) + 0.5 * bp(pulses, 1800, 4200)
    return s * np.sin(np.pi * t / dur) ** 0.5 * 1.2


def scratch(dur=1.8):
    n = int(dur * SR); t = np.arange(n) / SR
    gate = (np.sin(2 * np.pi * 2.3 * t) > 0.1) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t))
    return hpf(bp(R.standard_normal(n), 1800, 6000), 1500) * gate * 0.5


def knock():
    n = int(0.4 * SR)
    return (lpf(R.standard_normal(n), 400) * env(n, 0.001, 0.05) * 3 + np.sin(2 * np.pi * 95 * np.arange(n) / SR) * env(n, 0.001, 0.07)) * 0.6


def heartbeat(start, end, bpm0, bpm1, mix, g=0.6):
    t = start
    while t < end:
        bpm = bpm0 + (bpm1 - bpm0) * (t - start) / (end - start)
        for off, a in ((0, 1.0), (0.18, 0.7)):
            n = int(0.18 * SR); x = np.arange(n) / SR
            mix.add(np.sin(2 * np.pi * 52 * x) * env(n, 0.004, 0.05) * a, t + off, g)
        t += 60 / bpm


def breath(inhale=True, dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    shape = np.sin(np.pi * t / dur) ** (1.5 if inhale else 0.8)
    return bp(R.standard_normal(n), 500, 2600) * shape * 0.35


def whoosh(dur=0.9, rev=False):
    n = int(dur * SR); t = np.arange(n) / SR
    sweep = np.sin(np.pi * t / dur) ** 2
    s = lpf(R.standard_normal(n), 2200) * sweep
    return s[::-1] if rev else s


def static(dur):
    n = int(dur * SR)
    return hpf(R.standard_normal(n), 800) * (0.5 + 0.5 * (R.random(n // 300 + 1).repeat(300)[:n] > 0.3))


def boom(dur=2.4, f0=45):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f0 * np.exp(-t * 1.2)) * t) * env(n, 0.002, dur * 0.35) + lpf(R.standard_normal(n), 300) * env(n, 0.001, 0.25)


def screech(dur=0.9):
    """Horror stinger: detuned rising strings + grit."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = 700 * (1 + 0.9 * t / dur)
    s = sum(np.sign(np.sin(2 * np.pi * np.cumsum(f * d) / SR)) for d in (1.0, 1.013, 0.987, 1.5))
    s = bp(s, 600, 5000) * env(n, 0.01, dur * 0.5)
    return s * 0.25 + hpf(R.standard_normal(n), 3000) * env(n, 0.001, 0.2) * 0.3


def whisper(dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    syll = (np.sin(2 * np.pi * 3.3 * t) > 0) * np.sin(np.pi * t / dur)
    return space(bp(R.standard_normal(n), 1500, 6500) * syll * 0.4, 1.0, 0.5)


def build(T, lights_fn):
    m = Mix(T); t = m.t
    # bed: room tone + low drone that tightens through the episode
    m.a += lpf(R.standard_normal(m.N), 180) * 0.5
    lvl = np.interp(t, [0, 22, 38.5, 50, 57.5, 61.5, 63.9, 64.5, T], [0.05, 0.06, 0.07, 0.11, 0.14, 0.16, 0.1, 0.02, 0.03])
    m.a += lvl * (np.sin(2 * np.pi * 44 * t) + np.sin(2 * np.pi * 46.5 * t) + 0.3 * np.sin(2 * np.pi * 88.7 * t))
    # fluorescent buzz that follows the lights (lights_fn gives 0..1 per second-fraction)
    on = np.interp(t, np.arange(0, T, 1 / 60), [lights_fn(x) for x in np.arange(0, T, 1 / 60)])
    m.a += 0.035 * (np.sign(np.sin(2 * np.pi * 100 * t)) * 0.3 + np.sin(2 * np.pi * 200 * t)) * on
    # 0-6.6 hook: flicker clicks
    for x in (5.3, 5.55, 5.8, 6.0, 6.2):
        m.add(clunk(140) * 0.3, x)
    m.add(whoosh(0.8, rev=True), 5.8, 0.5)
    # 6.6 elevator: ding + doors, then her steps out
    m.add(ding(), 6.7, 0.7); m.add(slide(1.4), 6.95, 0.8)
    for k in range(7): m.add(step(), 8.3 + k * 0.52, 0.7)
    for k in range(10): m.add(step(0.9), 11.9 + k * 0.52, 0.65)          # hallway walk
    m.add(clunk(70), 18.55, 1.0); m.add(creak(0.9, 60, 90), 18.6, 0.5)  # exit push-bar + door
    m.add(whoosh(1.0), 18.6, 0.8)
    m.add(ding(1046, 0.94), 19.3, 0.7); m.add(slide(1.4), 19.55, 0.8)   # same ding... slightly wrong
    for k in range(5): m.add(step(), 20.6 + k * 0.52, 0.6)
    m.add(creak(2.4, 55, 95), 23.2, 0.9)                                 # 444 door swings open by itself
    m.add(whisper(1.6), 27.9, 0.35)
    m.add(whoosh(0.7, rev=True), 29.0, 0.7)
    m.add(scratch(2.2), 29.7, 0.8)                                      # nails on the door
    for x in (31.0, 31.08): m.add(knock() * 0.5, x)                     # knuckles crack
    for k in range(6): m.add(step(1.1), 32.0 + k * 0.3, 0.7)            # she backs away, fast
    for x in (36.0, 36.8, 37.6): m.add(knock(), x, 0.9)                 # something knocks in the dark
    for k in range(6): m.add(step(0.9), 38.7 + k * 0.52, 0.6)
    heartbeat(42.5, 57.5, 62, 128, m, 0.55)
    m.add(boom(2.0, 55), 42.6, 0.6); m.add(screech(0.7), 42.6, 0.35)    # the figure under the exit sign
    for x in (46.5, 47.4, 48.3):                                        # lights dying
        m.add(clunk(90), x, 0.9); m.add(static(0.12), x, 0.15)
    m.add(boom(1.2, 60), 49.1, 0.6)
    for k in range(int(7.3 / 0.27)): m.add(step(1.2), 50.2 + k * 0.27, 0.55 * R.uniform(0.7, 1.0))
    for k in range(int(7.0 / 0.62)): m.add(breath(k % 2 == 0, 0.4), 50.4 + k * 0.31, 0.35)
    # CCTV: hum + servo zoom
    s = m.span(57.5, 61.5); m.a[s] += 0.03 * np.sin(2 * np.pi * 60 * t[s]) + 0.004 * np.sin(2 * np.pi * 9000 * t[s])
    n = int(3.2 * SR); m.add(bp(R.standard_normal(n), 900, 1600) * 0.15 * np.sin(np.pi * np.arange(n) / n), 58.0)
    m.add(whoosh(1.2, rev=True), 60.3, 0.9)
    m.add(boom(2.4, 42), 61.5, 1.0); m.add(screech(1.0), 61.5, 0.6)     # face
    for at, d in ((6.25, 0.35), (19.2, 0.4), (37.9, 0.6), (61.1, 0.4), (63.4, 0.5)):
        m.add(static(d), at, 0.35)
    for k in range(12):                                                 # end card: clock ticks
        m.add(knock() * 0.25, 64.6 + k, 0.5); m.add(hpf(R.standard_normal(600), 2000) * env(600, 0.0005, 0.004), 64.6 + k, 0.5)
    m.add(whoosh(0.8), 71.4, 0.4)
    return m.a


# ---------- score: music and stings that move with the story ----------
def _osc(f, t, kind="saw"):
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    return np.sin(ph) if kind == "sin" else (2 / np.pi) * np.arcsin(np.sin(ph)) if kind == "tri" else \
        sum(np.sin(k * ph) / k for k in range(1, 9)) * 0.6


def score_bed(T, tension, seed=4):
    """A dark minor pad under the whole story, with a slow low piano note every few seconds.

    tension(t) goes 0..1; it opens the filter and brings the pad and the notes up toward the scare."""
    n = int(T * SR); t = np.arange(n) / SR; ten = tension(t)
    rng = np.random.default_rng(seed)
    # D minor with an added flat 2 (E flat): an uneasy chord that never resolves
    chord = [73.42, 87.31, 110.0, 155.56, 220.0]
    pad = np.zeros(n)
    for i, f in enumerate(chord):
        drift = 1 + 0.004 * np.sin(2 * np.pi * (0.05 + 0.013 * i) * t + i)
        pad += (_osc(f * drift, t) + _osc(f * drift * 1.006, t)) * (0.9 if i < 2 else 0.55)
    # the filter opens with tension: blend a dark, a mid and a bright version of the pad
    dark, mid, bright = lpf(pad, 320), lpf(pad, 900), lpf(pad, 2000)
    w = np.clip(ten * 2, 0, 1); w2 = np.clip(ten * 2 - 1, 0, 1)
    out = dark * (1 - w) + mid * w * (1 - w2) + bright * w2
    out *= (0.35 + 0.65 * ten) * np.minimum(1, t / 2.5)            # fade in, swell with tension
    # sparse low piano: one note about every 3-4 s, a minor-second rub now and then
    notes = [146.83, 138.59, 146.83, 155.56, 110.0, 116.54]
    at = 1.5
    while at < T - 1:
        f = notes[rng.integers(len(notes))]; m = int(min(4.0, T - at) * SR); x = np.arange(m) / SR
        tone = sum(np.sin(2 * np.pi * f * k * x) * (0.5 ** k) for k in range(1, 5)) * np.exp(-x / 1.6) * np.minimum(1, x / 0.004)
        i = int(at * SR); out[i:i + m] += tone[:n - i] * 0.6
        at += 3.0 + rng.random() * 1.2
    return space(out / (np.abs(out).max() + 1e-9), 2.5, 0.45)


def riser(dur=2.6):
    """Noise and a bending tone that climb into the scare."""
    n = int(dur * SR); t = np.arange(n) / SR; r = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(180 + 900 * r ** 2) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(184 + 930 * r ** 2) / SR)
    noise = hpf(R.standard_normal(n), 1500) * r ** 2
    return (tone * 0.35 + noise * 0.5) * r ** 1.5


def hit(dur=1.8):
    """A short story-beat sting: a reversed swell into a low thud and a metallic ring."""
    n = int(dur * SR); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (55 * np.exp(-t * 3)) * t) * env(n, 0.002, 0.35)
    ring = sum(np.sin(2 * np.pi * f * t) for f in (523, 739, 1108)) * env(n, 0.002, 0.6) * 0.12
    return thud + ring


def swell(dur=0.7):
    """Reversed air that leads into a hit."""
    s = space(lpf(R.standard_normal(int(dur * SR)), 3000) * env(int(dur * SR), 0.001, dur * 0.4), 1.0, 0.6)
    return s[::-1] * 0.5


def wind(T):
    """Hallway air: slow gusts of filtered noise."""
    n = int(T * SR); t = np.arange(n) / SR
    g = 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t) * np.sin(2 * np.pi * 0.031 * t + 1)
    return bp(R.standard_normal(n), 250, 900) * g
