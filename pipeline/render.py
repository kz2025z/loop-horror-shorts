"""Render one episode JSON into a finished vertical video: narration, shots, captions, sound, end card.

Usage: python pipeline/render.py EPISODE.json OUT.mp4 [stills t1 t2 ...]
Needs the Kokoro model files in $KOKORO_DIR and the Special Elite font installed.
"""
import datetime as dt, json, math, os, re, subprocess, sys

import cairocffi as cairo, cv2, numpy as np, soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx as X  # noqa: E402
import slots as S  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
PALE, BLOOD = (0.9, 0.9, 0.85), (0.82, 0.08, 0.06)
NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
       "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]

# ---------------------------------------------------------------- narration
def narrate(lines):
    from kokoro_onnx import Kokoro
    kd = os.environ.get("KOKORO_DIR", "models")
    k = Kokoro(os.path.join(kd, "kokoro-v1.0.onnx"), os.path.join(kd, "voices-v1.0.bin"))
    SR = 24000
    if not getattr(k, "has_timings", False):
        print("::warning::This voice model gives no word timings, so on-screen text is timed by estimate. Use model-files-v1.1.")

    def reverb(x, secs, wet):
        n = int(secs * SR); ir = np.random.default_rng(1).normal(0, 1, n) * np.exp(-np.linspace(0, 7, n)); ir[0] = 0
        y = fftconvolve(x, ir); y = np.pad(y, (0, max(0, len(x) + n - len(y))))[:len(x) + n]
        xx = np.concatenate([x, np.zeros(n)])
        return (1 - wet) * xx / np.abs(xx).max() + wet * y / np.abs(y).max()

    def delivery(ln):
        """How a line is read: its pace and the pauses inside it, so the voice tells it rather than recites it."""
        text = ln["say"].strip()
        sents = [x for x in re.split(r"(?<=[.!?…])\s+", text) if x]
        n = len(text.split())
        speed = 0.95
        if n <= 4:
            speed = 0.89                                   # a short line is a beat: let it land
        if ln.get("move") == "scare":
            speed = 0.85
        if len(sents) > 1 and n / len(sents) <= 3.5:
            sentence = 0.55                                # "The chain. The exit sign. My door." one at a time
        else:
            sentence = 0.4
        return speed, sentence, 0.16

    def timed(text, speed, sentence, clause):
        """Audio for a whole line read in one go, plus when each word is spoken (seconds into that audio)."""
        words = text.split()
        if hasattr(k, "create_timed") and getattr(k, "has_timings", False):
            a, _, tm = k.create_timed(text, voice="af_nicole", speed=speed, lang="en-us",
                                      sentence_pause=sentence, clause_pause=clause)
            spans, cur = [], []
            for p in tm:                                   # phonemes come grouped into words by spaces
                if p.phoneme == " ":
                    if cur: spans.append(cur); cur = []
                elif p.phoneme.strip(".,!?…;:—-\"'“”") and p.end > p.start:
                    cur.append(p)
            if cur: spans.append(cur)
            if len(spans) == len(words):
                return a, [(w, sp[0].start, sp[-1].end) for w, sp in zip(words, spans)]
            ends = [(sp[0].start, sp[-1].end) for sp in spans]
            lo, hi = (ends[0][0], ends[-1][1]) if ends else (0.0, len(a) / SR)
        else:
            a, _ = k.create(text, voice="af_nicole", speed=speed, lang="en-us",
                            sentence_pause=sentence, clause_pause=clause)
            nz = np.where(np.abs(a) > 0.01)[0]; lo, hi = nz[0] / SR, nz[-1] / SR
        # No usable timings: share the line out by how many sounds each word has
        n = [max(1, len(k.tokenizer.phonemize(w.strip(".,!?…"), "en-us").replace(" ", ""))) for w in words]
        c = np.concatenate([[0], np.cumsum(n)]) / sum(n) * (hi - lo) + lo
        return a, [(w, c[i], c[i + 1]) for i, w in enumerate(words)]

    def say(ln):
        # The whole line in one go keeps the voice's rise and fall across its clauses. Reading each
        # clause on its own made every clause end like a full stop, which is what sounded robotic.
        a, ws = timed(ln["say"].strip(), *delivery(ln))
        nz = np.where(np.abs(a) > 0.01)[0]; cut = max(0, nz[0] - 100); x = a[cut:nz[-1] + 300]
        ws = [(w, s0 - cut / SR, s1 - cut / SR) for w, s0, s1 in ws]
        x = sosfilt(butter(2, 90, "hp", fs=SR, output="sos"), x)
        return reverb(x, 0.9, 0.16), ws

    clips, t, cues = [], 0.25, []
    for ln in lines:
        if ln["say"].strip():
            a, ws = say(ln); dur = len(a) / SR - 0.6
            clips.append((t, a)); ln["t0"], ln["t1"] = t, t + dur
            cues.append(dict(start=t, end=t + dur, cap=cap_style(ln.get("cap", "")),
                             words=[(w, t + max(0.0, s0), t + s1) for w, s0, s1 in ws]))
        else:
            dur = 0.0; ln["t0"] = ln["t1"] = t
        breath = 0.45 if ln["say"].rstrip().endswith(("?", "…", "...")) else 0.28   # a breath between lines
        t = ln["t1"] + breath + ln.get("pause_after", 0)
    total = t + 0.8
    track = np.zeros(int((total + 2) * SR))
    for st, a in clips:
        i = int(st * SR); track[i:i + len(a)] += a[:len(track) - i]
    track *= 0.9 / np.abs(track).max()
    return track[:int(total * SR)], SR, cues, total


# ---------------------------------------------------------------- pictures
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1 - 1.15 * (((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / (H * 0.8)) ** 2), 0.06, 1)[..., None]
_rng = np.random.default_rng(1)
NOISE = [cv2.resize(_rng.normal(0, 11, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None] for _ in range(10)]
_r = np.sqrt((xx - W / 2) ** 2 + (yy - H * 0.45) ** 2) / (W * 0.48)
_k = 1 + 0.55 * _r ** 2
FISH_X = (W / 2 + (xx - W / 2) / _k).astype(np.float32)
FISH_Y = (H * 0.45 + (yy - H * 0.45) / _k).astype(np.float32)
PEEP = np.clip((1.0 - _r) * 6, 0, 1)[..., None]
LIB = json.load(open(os.path.join(ROOT, "assets", "lib", "library.json")))
_img = {}


def img(name):
    if name not in _img:
        _img[name] = cv2.resize(cv2.imread(os.path.join(ROOT, LIB[name]["file"])), (W, H), interpolation=cv2.INTER_LINEAR)
    return _img[name]


def ramp(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)


def flick(t, rate=17):
    return int(math.sin(t * rate) + math.sin(t * rate * 2.3 + 1) > -0.2)


def shake(t, a):
    return (math.sin(t * 53) * a, math.cos(t * 41) * a)


def view(name, zoom, k=0.0, sh=(0, 0), deg=0.0):
    fx, fy = LIB[name].get("focus", (0.5, 0.5))
    cx, cy = W / 2 + (fx * W - W / 2) * k, H / 2 + (fy * H - H / 2) * k
    M = np.float32([[zoom, 0, W / 2 - zoom * cx + sh[0]], [0, zoom, H / 2 - zoom * cy + sh[1]]])
    im = cv2.warpAffine(img(name), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if deg:
        R = cv2.getRotationMatrix2D((W / 2, H * 0.35), deg, 1.0 + abs(deg) * 0.006)
        im = cv2.warpAffine(im, R, (W, H), borderMode=cv2.BORDER_REFLECT)
    return im


def grade(im, bright, fi):
    f = im.astype(np.float32)
    f = f * 0.58 + f.mean(axis=2, keepdims=True) * 0.42
    f = (f / 255) ** 1.3 * 255 * bright * VIG
    f[..., 2] *= 0.92
    f += NOISE[fi % 10]
    return np.clip(f, 0, 255).astype(np.uint8)


def glitch(im, amt, fi):
    if amt <= 0:
        return im
    r = np.random.default_rng(fi); out = im.copy()
    for _ in range(int(3 + 12 * amt)):
        y = int(r.integers(0, H - 80)); h = int(r.integers(6, 80))
        out[y:y + h] = np.roll(out[y:y + h], int(r.integers(-160, 160) * amt), axis=1)
    if amt > 0.6:
        st = cv2.resize(r.integers(0, 255, (H // 6, W // 6), dtype=np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
        out = cv2.addWeighted(out, 1.6 - amt, cv2.merge([st] * 3), amt - 0.6, 0)
    return out


def light_level(kind, t, lt, d):
    if kind == "flicker":
        return 0.8 * (0.4 + 0.6 * flick(t, 19))
    if kind == "dying":
        b = 0.85
        for at, v in ((0.35, 0.55), (0.6, 0.3), (0.82, 0.08)):
            if lt > at * d:
                b = v
        return b
    if kind == "dark":
        return 0.22 + 0.25 * flick(t, 7) * (math.sin(t * 2.1) > 0.3)
    return 0.8


class Shot:
    def __init__(self, a, b, ln, scare_img, knocks):
        self.a, self.b, self.ln, self.knocks = a, b, ln, knocks
        self.name = scare_img if ln["move"] == "scare" else ln["img"]

    def draw(self, t, fi):
        ln, lt, d = self.ln, t - self.a, max(0.3, self.b - self.a)
        p = lt / d; mv = ln["move"]; sh = (0, 0); deg = 0.0; k = 0.5
        if mv == "push": z = 1.02 + 0.1 * p
        elif mv == "pull": z = 1.14 - 0.11 * p
        elif mv == "drift": z, sh = 1.1, (60 - 120 * p, 0)
        elif mv == "shake": z, sh = 1.08 + 0.1 * p, shake(t, 14)
        elif mv == "tilt": z, deg = 1.04 + 0.04 * p, -9 * ramp(p, 0.15, 0.8)
        elif mv == "peephole": z = 1.0 + 0.03 * math.sin(lt * 1.3) + 0.04 * p
        elif mv == "reveal": z, k = 1.0 + 0.4 * ramp(p, 0.3, 1.0) ** 2, 1.0
        else: z, sh = 1.04 + 0.1 * p, shake(t, 8)  # scare
        if any(0 < t - kt < 0.18 for kt in self.knocks):
            sh = shake(t, 16)
        bright = light_level(ln["light"], t, lt, d)
        if getattr(self, "hook", False):
            bright = max(bright, 1.05)                    # the opening frame has to read at a glance
        if mv == "scare":
            bright = 1.6 if lt < 0.1 else 0.9
        im = grade(view(self.name, z, k, sh, deg), bright, fi)
        if mv == "peephole":
            im = (cv2.remap(im, FISH_X, FISH_Y, cv2.INTER_LINEAR).astype(np.float32) * PEEP).astype(np.uint8)
        gin = 0.25 if ln["overlay"] == "cctv" or mv == "scare" else 0.0
        gout = 0.5 if mv == "scare" else 0.0
        g = 1 - lt / gin if gin and lt < gin else 0.0
        if gout and lt > d - gout:
            g = max(g, (lt - (d - gout)) / gout)
        return glitch(im, g, fi)


# ---------------------------------------------------------------- overlays
def rounded(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def hud(c, fi, clock, date, label="CAM 04 · FLOOR 4"):
    c.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(42)
    c.set_source_rgba(0.95, 0.95, 0.9, 0.85)
    c.move_to(60, 115); c.show_text(label)
    c.move_to(60, H - 80); c.show_text(f"{date}  {clock}")
    if (fi // 15) % 2 == 0:
        c.arc(W - 190, 101, 15, 0, 2 * math.pi); c.set_source_rgb(0.9, 0.1, 0.1); c.fill()
        c.set_source_rgba(0.95, 0.95, 0.9, 0.85); c.move_to(W - 162, 115); c.show_text("REC")


def notif(c, body, a, y=230):
    y = y - 60 * (1 - a); x0, w, h = 90, W - 180, 190
    rounded(c, x0, y, w, h, 36); c.set_source_rgba(0.1, 0.1, 0.12, 0.88 * a); c.fill()
    c.arc(x0 + 70, y + 70, 34, 0, 2 * math.pi); c.set_source_rgba(0.7, 0.06, 0.05, a); c.fill()
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(30)
    c.set_source_rgba(1, 1, 1, a); c.move_to(x0 + 57, y + 81); c.show_text("?")
    c.set_font_size(36); c.move_to(x0 + 130, y + 62); c.show_text("Room 444")
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(30)
    c.set_source_rgba(0.75, 0.75, 0.78, a); c.move_to(W - x0 - 130, y + 62); c.show_text("now")
    c.set_source_rgba(0.95, 0.95, 0.95, a); c.set_font_size(38); c.move_to(x0 + 130, y + 128); c.show_text(body[:30])


ONES = {w: i for i, w in enumerate(NUM[:10])}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}


def num(word):
    """'five' -> 5, 'fifty-five' -> 55, 'forty' -> 40; None if the word isn't a number."""
    w = word.lower().strip(".,!?…;:'\"")
    if w in NUM:
        return NUM.index(w)
    if w in TENS:
        return TENS[w]
    a, _, b = w.partition("-")
    if a in TENS and b in ONES and ONES[b]:
        return TENS[a] + ONES[b]
    return None


def cap_style(cap):
    """Make sure every caption has the series look even when the writer forgot it: spoken times and room
    numbers in digits ('five fifty-six' -> 5:56, 'four four four' -> 444) and one key word in CAPS."""
    ws, out, i = cap.split(), [], 0
    while i < len(ws):
        n = [num(x) for x in ws[i:i + 3]]
        tail = ws[min(i + 2, len(ws) - 1)][len(ws[min(i + 2, len(ws) - 1)].rstrip(".,!?…;:")):]
        if len(n) == 3 and all(x is not None and x < 10 for x in n):            # four four four -> 444
            out.append(f"{n[0]}{n[1]}{n[2]}" + tail); i += 3; continue
        tail = ws[min(i + 1, len(ws) - 1)][len(ws[min(i + 1, len(ws) - 1)].rstrip(".,!?…;:")):]
        if len(n) >= 2 and n[0] is not None and n[1] is not None and 0 < n[0] < 13 and 10 <= n[1] < 60:
            out.append(f"{n[0]}:{n[1]:02d}" + tail); i += 2; continue      # five fifty-six -> 5:56
        out.append(ws[i]); i += 1
    cap = " ".join(out)
    bare = [w.strip(".,!?…;:'\"") for w in cap.split()]
    if cap and not re.search(r"\d", cap) and not any(w.isupper() and len(w) > 1 for w in bare):
        j = max(range(len(bare)), key=lambda k: (len(bare[k]), k))
        if len(bare[j]) > 3:
            parts = cap.split(); parts[j] = parts[j].upper(); cap = " ".join(parts)
    return cap


def display(words, cap):
    """The spoken words as they appear on screen, each with the time it is said.

    The screen shows exactly what the voice says. From the caption it takes only the style: numbers it
    writes in digits (5:55, 444) and the key words it puts in CAPS."""
    digits = set(re.findall(r"\d+(?::\d+)?", cap))
    caps = {w.strip(".,!?…'\"").lower() for w in cap.split()
            if w.strip(".,!?…'\"").isupper() and len(w.strip(".,!?…'\"")) > 1}
    out, i = [], 0
    while i < len(words):
        w, s0, s1 = words[i]
        tail = w[len(w.rstrip(".,!?…;:")):]
        n = [num(x[0]) for x in words[i:i + 6]]
        took = None
        # a clock time said as "five fifty-five" -> 5:55
        if len(n) > 1 and n[0] is not None and 1 <= n[0] <= 12 and n[1] is not None and n[1] >= 10 \
                and not words[i][0][-1] in ",.!?" and f"{n[0]}:{n[1]:02d}" in digits:
            took = (f"{n[0]}:{n[1]:02d}", 2)
        else:                                      # digits said one by one, "four four four" -> 444
            j = 0
            while j < len(n) and n[j] is not None and n[j] < 10 and (j == 0 or words[i + j - 1][0][-1] not in ",.!?"):
                j += 1
            if j >= 2 and "".join(map(str, n[:j])) in digits:
                took = ("".join(map(str, n[:j])), j)
            elif n[0] is not None and str(n[0]) in digits:
                took = (str(n[0]), 1)
        if took:
            last = words[i + took[1] - 1]
            out.append((took[0] + last[0][len(last[0].rstrip(".,!?…;:")):], s0, last[2])); i += took[1]
            continue
        bare = w.strip(".,!?…;:'\"")
        out.append((w.replace(bare, bare.upper()) if bare.lower() in caps else w, s0, s1)); i += 1
    return out


SMALL = {"a", "an", "the", "i", "my", "me", "it", "is", "it's", "of", "on", "in", "at", "to", "and", "but", "so", "was", "were", "her", "she", "he", "his", "you", "your"}


def _key(w):
    w = w.lower().strip(".,!?…;:'\"“”‘’")
    return w[:-2] if w.endswith("'s") else w


def chunks(cue):
    """The caption as short story beats, not a transcript. Each beat comes up the moment the voice says it.

    A beat is up to 3 words of the caption, broken at its punctuation. Its words are found in what the voice
    says (numbers matched as digits, 5:55 = "five fifty-five"), and the beat shows from the first of them."""
    spoken = display(cue["words"], cue["cap"])            # digits joined the same way the caption writes them
    keys = [_key(w) for w, _, _ in spoken]
    groups, cur = [], []
    for w in cue["cap"].split():                          # break at the caption's punctuation...
        cur.append(w)
        if w[-1] in ".,?!…":
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    even = []
    for g in groups:                                      # ...and split a long phrase evenly: 4 -> 2+2, 5 -> 3+2
        while len(g) > 3:
            h = (len(g) + 1) // 2 if len(g) <= 6 else 3
            even.append(g[:h]); g = g[h:]
        even.append(g)
    at, beats = 0, []
    for g in even:
        ks = [_key(w) for w in g]
        # find the beat by its first real word ("checked", not "I"), then pull in the small words before it
        lead = next((i for i, k_ in enumerate(ks) if k_ and k_ not in SMALL), 0)
        j = next((j for j in range(at, len(keys)) if keys[j] == ks[lead]), None) if ks[lead] else None
        hit = None
        if j is not None:
            first, last = j, j
            for i in range(lead - 1, -1, -1):             # small words just before it in the voice
                b = next((b for b in range(first - 1, max(at, first - 3) - 1, -1) if keys[b] == ks[i]), None)
                if b is not None:
                    first = b
            for k_ in ks[lead + 1:]:                       # and the words after it
                b = next((b for b in range(last + 1, min(len(keys), last + 4)) if keys[b] == k_), None)
                if b is not None:
                    last = b
            hit, at = (spoken[first][1], spoken[last][2]), last + 1
        beats.append([g, hit])
    # a beat with none of its words spoken goes halfway between its neighbours
    for i, bt in enumerate(beats):
        if bt[1] is None:
            prev = next((beats[j][1][1] for j in range(i - 1, -1, -1) if beats[j][1]), cue["start"])
            nxt = next((beats[j][1][0] for j in range(i + 1, len(beats)) if beats[j][1]), cue["end"])
            m = (prev + nxt) / 2 if nxt > prev else prev
            bt[1] = (m, m + 0.4)
    out = []
    for i, (g, (s0, s1)) in enumerate(beats):
        st = s0 - 0.04                                            # a hair early reads as in time
        en = beats[i + 1][1][0] - 0.04 if i + 1 < len(beats) else max(s1 + 0.3, cue["end"])
        en = min(en, s1 + 0.9)                                    # don't hang on long after the words
        out.append((st, max(en, st + 0.35), g))
    return out


# ---------------------------------------------------------------- the episode
class Episode:
    def __init__(self, ep):
        self.ep = ep
        part, slot = ep["part"], ep["slot"]
        _, spoken, self.next_card = S.next_text(ep)
        q = ep["question"]
        # Only the question is spoken. The next part's time is on the card, which then holds ~2 s on the
        # scariest frame (the growth plan: short end, one binary question, then loop).
        self.end_lines = [{"say": q["say"], "cap": "", "pause_after": 1.3}]
        self.hook = ep.get("hook")                              # the rule, big, from the very first frame
        self.lines = ep["lines"] + self.end_lines
        self.nar, self.nsr, cues, self.T = narrate(self.lines)
        self.END = self.end_lines[0]["t0"] - 0.3
        if self.hook and cues:                                  # line 1 is shown as the rule card, not as beats
            self.hook_end = max(2.2, ep["lines"][0]["t1"] + 0.35)
            cues = [cu for cu in cues if cu["start"] > ep["lines"][0]["t0"] + 0.01]
        else:
            self.hook_end = 0.0
        self.ch = [c for cue in cues for c in chunks(cue) if cue["start"] < self.END]
        self.LOOP = self.T - 0.2                               # the last moment cuts back to the opening frame
        for i in range(len(self.ch) - 1):                     # one group at a time, never two
            self.ch[i] = (self.ch[i][0], min(self.ch[i][1], self.ch[i + 1][0]), self.ch[i][2])
        self.clock = ep.get("clock", "04:44")
        self.date = dt.date.today().isoformat()
        self.shots = []
        story = ep["lines"]
        for i, ln in enumerate(story):
            a = 0.0 if i == 0 else story[i]["t0"] - 0.05
            b = story[i + 1]["t0"] - 0.05 if i + 1 < len(story) else self.END
            if ln["move"] == "scare":
                b = max(b, a + 1.6)
            knocks = []
            if "knock3" in ln["sfx"]:
                knocks = [ln["t1"] + 0.2 + 0.7 * j for j in range(3)]
            elif "knock1" in ln["sfx"]:
                knocks = [ln["t1"] + 0.3]
            ln["_knocks"] = knocks
            self.shots.append(Shot(a, b, ln, ep["scare_img"], knocks))
        if self.hook and self.shots:
            self.shots[0].hook = True

    def overlay(self, im, t, fi, shot):
        a = np.ascontiguousarray(cv2.cvtColor(im, cv2.COLOR_BGR2BGRA))
        s = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(s)
        if shot is not None:
            ln, lt = shot.ln, t - shot.a
            if ln["overlay"] == "cctv":
                hud(c, fi, f"{ln.get('clock', self.clock)}:{int(lt) + 12 + int(shot.a) % 40:02d}", self.date,
                    ln.get("cam", "CAM 04 · FLOOR 4"))
            if ln["overlay"] == "phone" and ln.get("phone"):
                msgs = [m.strip() for m in ln["phone"].split("|") if m.strip()][:2]
                for j, m in enumerate(msgs):
                    at = 0.5 + j * max(1.2, (shot.b - shot.a - 1.0) / 2)
                    if lt > at:
                        notif(c, m, min(1, (lt - at) / 0.35), y=230 + 220 * j)
        c.select_font_face("Special Elite", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        if self.hook and t < self.hook_end:
            self.rule_card(c, t, 1.0 - ramp(t, self.hook_end - 0.25, self.hook_end))
        if t < self.END:
            for st, en, g in self.ch:
                if st <= t < en:
                    c.set_font_size(86); line = " ".join(g)
                    x = W / 2 - c.text_extents(line)[4] / 2
                    al = 0.9 + 0.1 * math.sin(t * 31)
                    for wd in g:
                        bare = wd.strip(".,?!…'\"")
                        hi = any(ch.isdigit() for ch in wd) or (bare.isupper() and len(bare) > 1)
                        for dx, dy, aa in ((0, 0, 0.55), (3, 4, 0.8)):
                            c.move_to(x + dx, 1430 + dy); c.text_path(wd)
                            c.set_source_rgba(0, 0, 0, aa); c.set_line_width(10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
                        c.move_to(x, 1430); c.text_path(wd)
                        c.set_source_rgba(*(BLOOD if hi else PALE), al); c.fill()
                        x += c.text_extents(wd + " ")[4]
                    break
        else:
            lt = t - self.END
            q = self.ep["question"]

            def centre(txt, y, size, rgb, al):
                c.set_font_size(size); te = c.text_extents(txt)
                if te[2] > W - 100:
                    size *= (W - 100) / te[2]; c.set_font_size(size); te = c.text_extents(txt)
                for dx, dy, aa in ((0, 0, 0.6), (3, 4, 0.85)):
                    c.move_to(W / 2 - te[2] / 2 - te[0] + dx, y + dy); c.text_path(txt)
                    c.set_source_rgba(0, 0, 0, aa * al); c.set_line_width(10); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
                c.move_to(W / 2 - te[2] / 2 - te[0], y); c.set_source_rgba(*rgb, al); c.show_text(txt)
            al = ramp(lt, 0.0, 0.25)
            centre(q.get("cap1", "").upper(), 720, 104, PALE, al)
            centre(q.get("cap2", "").upper(), 840, 104, BLOOD, al)
            al2 = ramp(lt, 0.4, 0.7)
            centre(self.next_card, 1180, 66, PALE, al2)
            centre("follow @keptawaketales", 1290, 46, PALE, al2 * 0.75)
        s.flush()
        return cv2.cvtColor(a, cv2.COLOR_BGRA2BGR)

    def rule_card(self, c, t, al):
        """The opening: series and part number small at the top, the rule big in the middle, on screen from frame one."""
        c.select_font_face("Special Elite", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        tag = f"4:44 · PART {self.ep['part']}"
        c.set_font_size(58); te = c.text_extents(tag)
        rounded(c, W / 2 - te[2] / 2 - 34, 228, te[2] + 68, 96, 18); c.set_source_rgba(0.62, 0.05, 0.04, 0.92 * al); c.fill()
        c.move_to(W / 2 - te[2] / 2 - te[0], 295); c.set_source_rgba(1, 1, 1, al); c.show_text(tag)
        words = self.hook["rule"].upper().split()
        size, rows = 118, []
        while True:                                            # wrap the rule into lines that fit, largest size first
            c.set_font_size(size); rows, cur = [], []
            for w in words:
                if cur and c.text_extents(" ".join(cur + [w]))[4] > W - 120:
                    rows.append(cur); cur = []
                cur.append(w)
            rows.append(cur)
            if len(rows) <= 4 or size < 70:
                break
            size -= 8
        lh = size * 1.12
        y0 = 760 - lh * (len(rows) - 1) / 2
        c.select_font_face("Special Elite", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
        jit = 0.92 + 0.08 * math.sin(t * 31)
        for r, row in enumerate(rows):
            line = " ".join(row); x = W / 2 - c.text_extents(line)[4] / 2; y = y0 + r * lh
            for wd in row:
                hi = any(ch.isdigit() for ch in wd) or wd.strip(".,?!") in ("NEVER", "DON'T", "ONLY")
                for dx, dy, aa in ((0, 0, 0.65), (4, 5, 0.9)):
                    c.move_to(x + dx, y + dy); c.text_path(wd)
                    c.set_source_rgba(0, 0, 0, aa * al); c.set_line_width(14); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
                c.move_to(x, y); c.text_path(wd); c.set_source_rgba(*(BLOOD if hi else PALE), al * jit); c.fill()
                x += c.text_extents(wd + " ")[4]


    def frame(self, fi):
        t = fi / FPS
        if t >= self.LOOP:                                    # cut back to the opening so the Reel loops cleanly
            return self.frame(0)
        for sh in self.shots:
            if sh.a <= t < sh.b:
                return self.overlay(sh.draw(t, fi), t, fi, sh)
        if t >= self.END:                                     # hold on the scariest frame under the question
            lt = t - self.END
            im = grade(view(self.ep["scare_img"], 1.12 + 0.03 * lt, 0.5, shake(t, 2)), 0.42 + 0.06 * flick(t, 5), fi)
            return self.overlay(glitch(im, max(0.0, 0.5 - lt * 2), fi), t, fi, None)
        return self.overlay(np.zeros((H, W, 3), np.uint8), t, fi, None)

    # ------------------------------------------------------------ sound
    def sound(self, path):
        m = X.Mix(self.T); t = m.t
        m.a += X.lpf(X.R.standard_normal(m.N), 180) * 0.5
        scare_t = next((sh.a for sh in self.shots if sh.ln["move"] == "scare"), self.END - 2)
        lvl = np.interp(t, [0, scare_t * 0.5, scare_t, scare_t + 2, self.END + 0.6, self.T], [0.06, 0.08, 0.15, 0.1, 0.02, 0.03])
        m.a += lvl * (np.sin(2 * np.pi * 44 * t) + np.sin(2 * np.pi * 46.5 * t) + 0.3 * np.sin(2 * np.pi * 88.7 * t))
        hb = None
        for i, sh in enumerate(self.shots):
            ln, a, b = sh.ln, sh.a, sh.b
            if i and (ln["overlay"] == "cctv" or ln["move"] == "scare" or self.shots[i - 1].ln["move"] == "scare"):
                m.add(X.static(0.25), a - 0.1, 0.35)
            if ln["overlay"] == "cctv":
                s = m.span(a, b); m.a[s] += 0.03 * np.sin(2 * np.pi * 60 * t[s])
            if ln["overlay"] == "phone" and ln.get("phone"):
                msgs = [x for x in ln["phone"].split("|") if x.strip()][:2]
                for j in range(len(msgs)):
                    at = a + 0.5 + j * max(1.2, (b - a - 1.0) / 2)
                    n = int(0.6 * X.SR); x = np.arange(n) / X.SR
                    m.add((np.sin(2 * np.pi * 1318 * x) + 0.6 * np.sin(2 * np.pi * 1760 * x)) * X.env(n, 0.003, 0.15) * 0.35, at)
            if ln["light"] == "dying":
                for f in (0.35, 0.6, 0.82):
                    m.add(X.clunk(90) * 0.5, a + f * (b - a))
            if ln["light"] == "flicker":
                for k in range(int((b - a) * 3)):
                    m.add(X.bp(X.R.standard_normal(int(0.05 * X.SR)), 2000, 6000) * 0.08, a + k / 3 + 0.1)
            if ln["move"] == "scare":
                m.add(X.boom(2.4, 42), a, 1.0); m.add(X.screech(1.0), a, 0.6)
            if ln["move"] == "tilt":
                n = int(2.4 * X.SR); m.add(X.bp(X.R.standard_normal(n), 900, 1600) * 0.25 * np.sin(np.pi * np.arange(n) / n), a + 0.3)
            if ln["move"] == "reveal":
                m.add(X.whoosh(1.2, rev=True), b - 1.3, 0.8)
            at = a + 0.15
            for s in ln["sfx"]:
                if s in ("knock3", "knock1"):
                    for kt in ln["_knocks"]:
                        m.add(X.knock(), kt, 1.3)
                elif s == "door_creak": m.add(X.creak(2.6, 50, 80), at, 0.6)
                elif s == "floor_creak": m.add(X.creak(1.4, 60, 70), at, 0.45)
                elif s == "footsteps":
                    for k in range(6): m.add(X.step(0.8), at + k * 0.55, 0.6)
                elif s == "running":
                    for k in range(10): m.add(X.step(1.0), at + k * 0.28, 0.7)
                elif s == "phone_buzz":
                    for k in range(2):
                        n = int(0.35 * X.SR); x = np.arange(n) / X.SR
                        m.add(np.sign(np.sin(2 * np.pi * 150 * x)) * X.env(n, 0.005, 0.2) * 0.3, at + k * 0.2)
                elif s == "whisper": m.add(X.whisper(1.4), at + 0.4, 0.3)
                elif s == "breath": m.add(X.breath(True, 0.6), at, 0.5); m.add(X.breath(False, 0.6), at + 0.8, 0.4)
                elif s == "static": m.add(X.static(0.5), at, 0.35)
                elif s == "whoosh": m.add(X.whoosh(0.9), at, 0.5)
                elif s == "clunk": m.add(X.clunk(110) * 0.6, at)
                elif s == "scratch": m.add(X.scratch(1.8), at, 0.5)
                elif s == "elevator_ding": m.add(X.ding(), at, 0.5)
                elif s == "door_slam": m.add(X.clunk(70), at, 1.0); m.add(X.boom(1.2, 60), at, 0.4)
                elif s == "drip":
                    for k in range(5):
                        n = int(0.12 * X.SR); x = np.arange(n) / X.SR
                        m.add(np.sin(2 * np.pi * (1400 - 4000 * x) * x) * X.env(n, 0.002, 0.03) * 0.3, at + k * 0.9)
                elif s == "giggle": m.add(X.whisper(0.9), at + 0.3, 0.35)
                elif s == "heartbeat_start": hb = at
        if hb is not None and hb < scare_t:
            X.heartbeat(hb, scare_t, 70, 130, m, 0.5)
        for k in range(int(self.T - self.END - 1)):
            m.add(X.knock() * 0.25, self.END + 0.7 + k, 0.5)
        # ---- score: a pad that tightens toward the scare, stings on the story's key beats, a riser and a drop
        ten = lambda x: np.interp(x, [0, scare_t * 0.4, scare_t - 0.4, scare_t + 0.2, scare_t + 3, self.END, self.T],
                                  [0.12, 0.3, 1.0, 0.6, 0.25, 0.3, 0.5])
        music = X.score_bed(self.T, ten) * 0.2 + X.wind(self.T) * 0.05
        last = -9.0
        for st, en, g in self.ch:                          # a sting under a beat with a red word, not too often
            red = any(any(c.isdigit() for c in w) or (w.strip(".,?!…'\"").isupper() and len(w.strip(".,?!…'\"")) > 1) for w in g)
            if red and st - last > 4.0 and abs(st - scare_t) > 2.5 and st < self.END:
                m.add(X.swell(0.6), st - 0.6, 0.6); m.add(X.hit(), st, 0.55); last = st
        m.add(X.riser(2.6), scare_t - 2.95, 0.7)          # ends just as the drop begins
        m.add(X.hit(2.4), scare_t, 0.9)
        nar = np.interp(t, np.arange(len(self.nar)) / self.nsr, self.nar)
        e = np.clip(np.convolve(np.abs(nar), np.ones(7200) / 7200, mode="same") / 0.03, 0, 1)
        bed = np.tanh(m.a * 1.1) * 0.75 * (1 - 0.6 * e) + music * (1 - 0.75 * e)
        # the drop: almost silence for a moment just before the scare, so the hit lands
        bed *= np.interp(t, [scare_t - 0.4, scare_t - 0.34, scare_t - 0.04, scare_t], [1, 0.08, 0.08, 1])
        out = bed + 0.95 * nar
        out *= 0.88 / np.abs(out).max()
        sf.write(path, out.astype(np.float32), X.SR)


def _measure(wav):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", wav, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr.split("Summary:")[-1]
    i, p = re.findall(r"I:\s+(-?[\d.]+) LUFS", r), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return (float(i[0]) if i else None), (float(p[0]) if p else None)


def loud(wav, target=-14.5, ceiling=-2.0):
    """Bring the mix up to the loudness of other Shorts and Reels (about -14 LUFS) without squashing it:
    one gain for the whole video, and a smooth look-ahead limiter that only turns down the loudest peaks
    (the scare), so it adds no distortion and leaves room for the AAC encode."""
    from scipy.signal import resample_poly
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    lufs, _ = _measure(wav)
    if lufs is None:
        return
    x0, sr = sf.read(wav)
    env = np.abs(resample_poly(x0, 4, 1))[: len(x0) * 4].reshape(-1, 4).max(1)   # peaks between samples too
    c = 10 ** (ceiling / 20); w = int(sr * 0.006)
    gain = target - lufs
    for _ in range(4):
        k = 10 ** (gain / 20)
        g = np.minimum(1.0, c / np.maximum(env * k, 1e-9))
        g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), 2 * w + 1)            # starts turning down before the peak
        g = np.minimum(g, uniform_filter1d(minimum_filter1d(g, sr // 10), sr // 20))  # gentle release
        sf.write(wav, (x0 * k * g).astype(np.float32), sr, subtype="FLOAT")
        got, _ = _measure(wav)
        if got is None or abs(got - target) < 0.3:
            break
        gain += target - got


def cover(ep, out):
    """A poster for the Reel: series name, part number, one object, and the part's 3-5 word title."""
    cv_ = ep.get("cover", {})
    name = cv_.get("img") or (ep.get("hook") or {}).get("img") or ep["lines"][0]["img"]
    im = grade(view(name, 1.12, 0.6), 1.15, 3)
    a = np.ascontiguousarray(cv2.cvtColor(im, cv2.COLOR_BGR2BGRA))
    sfc = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(sfc)
    g = cairo.LinearGradient(0, 0, 0, H)
    for at, al in ((0, 0.75), (0.28, 0.0), (0.62, 0.0), (1, 0.85)):
        g.add_color_stop_rgba(at, 0, 0, 0, al)
    c.set_source(g); c.paint()
    c.select_font_face("Special Elite", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)

    def centre(txt, y, size, rgb, maxw=W - 110):
        c.set_font_size(size); te = c.text_extents(txt)
        if te[2] > maxw:
            c.set_font_size(size * maxw / te[2]); te = c.text_extents(txt)
        for dx, dy, aa in ((0, 0, 0.6), (4, 5, 0.9)):
            c.move_to(W / 2 - te[2] / 2 - te[0] + dx, y + dy); c.text_path(txt)
            c.set_source_rgba(0, 0, 0, aa); c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
        c.move_to(W / 2 - te[2] / 2 - te[0], y); c.set_source_rgb(*rgb); c.show_text(txt)
    centre("KEPT AWAKE TALES", 150, 50, PALE)
    centre("4:44", 400, 260, BLOOD)
    centre(f"PART {ep['part']}", 520, 92, PALE)
    words = (cv_.get("title") or ep["episode_title"]).upper().split()
    rows = [words] if len(words) <= 2 else [words[:(len(words) + 1) // 2], words[(len(words) + 1) // 2:]]
    for i, r in enumerate(rows):
        centre(" ".join(r), 1500 + i * 135, 122, PALE if i == 0 else BLOOD)
    sfc.flush()
    cv2.imwrite(out, cv2.cvtColor(a, cv2.COLOR_BGRA2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("cover", out)


def main():
    ep = json.load(open(sys.argv[1])); out = sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] == "cover":
        return cover(ep, out)
    E = Episode(ep)
    print(f"Part {ep['part']}: {E.T:.1f} s, end card at {E.END:.1f} s")
    if len(sys.argv) > 3 and sys.argv[3] == "stills":
        ts = [float(x) for x in sys.argv[4:]] or [1, E.T * 0.3, E.T * 0.6, E.END - 1, E.END + 4]
        cv2.imwrite(out, np.hstack([cv2.resize(E.frame(round(x * FPS)), (270, 480), interpolation=cv2.INTER_AREA) for x in ts]))
        return
    wav = out + ".wav"
    E.sound(wav)
    loud(wav)
    tmp = out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "25", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for fi in range(int(E.T * FPS)):
        p.stdin.write(E.frame(fi).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg failed")
    os.replace(tmp, out); os.remove(wav)
    json.dump({"duration": E.T}, open(out + ".json", "w"))
    print("rendered", out)


if __name__ == "__main__":
    main()
