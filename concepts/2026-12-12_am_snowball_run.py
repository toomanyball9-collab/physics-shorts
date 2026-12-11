"""2026-12-12 08:00 — marble-race (variation): "Snowball Run" (too heavy for the scale = OUT)
8 small neon glass marbles race down a tall scrolling neon course. Every ramp is covered in a glowing layer of SNOW.
Rule 1: a marble rolling over snow picks some of it up (a fixed share of what is still lying there) and grows into a
snowball (its area grows by the snow it took) - so the marble in front, rolling over fresh snow, grows fastest and the
ones behind roll in its cleared track.
Rule 2: hard knocks (pegs, bumpers, spinning bars, hard landings) knock chunks of snow off again.
Rule 3: the last ramp of every section has a WEIGHING TRAPDOOR: a glass plate on a spring scale (plate thickness =
its limit, the plate sinks and warms ice -> amber -> red with the weight on it, a hook closes on a glowing pin). When
the weight on the plate reaches its limit the trapdoor opens and whatever is on it drops into the red bin = OUT
(weight = snowball area). Limits rise further down (everyone keeps growing). A red ring warns a snowball that is
already too heavy for the next scale.
Last snowball standing rolls through the finish ribbon; on the next bar the course floods in its colour.
Sound: bounces on ramps / pegs / bumpers / spinners / plates = music (song.note); a chunk of snow knocked off =
pop (big) / tick (small); rolling into the bin = thump + whoosh; start = whoosh; marble-marble = light tick;
finish = chime; payoff = accent.

usage: python3 concepts/2026-12-12_am_snowball_run.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
G = float(os.environ.get("GRAV", "2100"))
VT = float(os.environ.get("VT", "820"))
DRAG = G / VT ** 2
MR0 = 15.0                      # glass core radius (no snow)
XL, XR = 70.0, 1010.0
TAIL = 3.4
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
STOPG = int(os.environ.get("STOPG", "99"))       # sim: stop once every live marble is past scale STOPG (tuning)
# random_song(2026121230, avoid=every recipe in concepts.md up to 12-11 pm kpop_bright 118 B major pluck)
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ('space', 'G', 'dorian', 'glass'), ('citypop', 'E', 'major', 'ep'), ('musicbox', 'E', 'harmonic_minor', 'celesta'),
    ('tropical', 'A', 'major', 'marimba'), ('cinematic', 'A#', 'minor', 'harp'), ('waltz', 'D', 'major', 'ep'),
    ('synthwave', 'G#', 'dorian', 'saw'), ('gamelan', 'D#', 'major', 'bell'), ('lofi', 'F#', 'major', 'kalimba'),
    ('celtic', 'A#', 'mixolydian', 'flute'), ('jazzhop', 'C', 'major', 'harp'), ('trance_lite', 'F', 'minor', 'pluck'),
    ('bossa', 'G#', 'major', 'ep'), ('space', 'B', 'lydian', 'bell'), ('desert', 'F#', 'phrygian_dominant', 'flute'),
    ('chiptune', 'F#', 'mixolydian', 'square'), ('cinematic', 'C#', 'harmonic_minor', 'harp'),
    ('citypop', 'G#', 'major', 'ep'), ('japanese', 'F', 'phrygian', 'koto'), ('synthwave', 'G', 'minor', 'glass'),
    ('kpop_bright', 'E', 'major', 'pluck'), ('dreamwave', 'D#', 'lydian', 'celesta'),
    ('celtic', 'A#', 'dorian', 'harp'), ('gamelan', 'C', 'phrygian', 'marimba'),
    ('tropical', 'A', 'mixolydian', 'pluck'), ('cinematic', 'D#', 'harmonic_minor', 'bell'),
    ('waltz', 'F#', 'major', 'harp'), ('jazzhop', 'G#', 'major', 'ep'), ('synthwave', 'C#', 'dorian', 'saw'),
    ('trance_lite', 'C', 'minor', 'pluck'), ('bossa', 'F', 'dorian', 'harp'), ('space', 'C', 'minor', 'glass'),
    ('chiptune', 'D', 'minor', 'square'), ('musicbox', 'B', 'major', 'musicbox'),
    ('kpop_bright', 'G#', 'major', 'bell'), ('desert', 'E', 'harmonic_minor', 'pluck'),
    ('jazzhop', 'D', 'major', 'ep'), ('synthwave', 'A#', 'minor', 'glass'), ('lofi', 'C#', 'dorian', 'harp'),
    ('tropical', 'E', 'major', 'steeldrum'), ('citypop', 'D#', 'major', 'glass'),
    ('celtic', 'B', 'mixolydian', 'flute'), ('ambient', 'C', 'lydian', 'bell'),
    ('chiptune', 'A', 'mixolydian', 'square'), ('dreamwave', 'B', 'lydian', 'glass'),
    ('waltz', 'A#', 'harmonic_minor', 'musicbox'), ('cinematic', 'G', 'minor', 'celesta'),
    ('kpop_bright', 'B', 'major', 'pluck')]]
song = music.random_song(int(os.environ.get("MBASE", "2026121230")), avoid=RECENT)
assert song.genre == "lofi" and song.bpm == 81, song.recipe_str()
BEAT = song.beat
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.012, 0.016, 0.045), (0.0, 0.003, 0.014)), "ring": (0.5, 0.7, 1.0), "balls": COLS,
       "accent": (0.9, 0.95, 1.0)}
# course tubes: midnight blue -> indigo -> violet -> orchid -> rose -> peach (cold snow pops against it)
SEC_COLS = [(0.30, 0.45, 1.0), (0.40, 0.42, 1.0), (0.52, 0.40, 1.0), (0.64, 0.40, 1.0), (0.78, 0.42, 1.0),
            (0.92, 0.45, 0.92), (1.0, 0.50, 0.75), (1.0, 0.62, 0.62), (1.0, 0.80, 0.65)]
SNOW = (0.86, 0.94, 1.0)
ICE = (0.55, 0.95, 1.0)
AMBER = (1.0, 0.72, 0.25)
DANGER = (1.0, 0.30, 0.25)
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.3", SPW2="1.7", DROP="140", PITCH="165", GAP="190",
                                                     PLW="84", TAU="0.02", OPEN="0.12", FR="2", SD="7.0", FPICK="0.30", SNOWK="0.55", CHV="330", CHK="0.30").items()}
DROP = P["DROP"]
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section, kind ('ramp' = snowy, 'wall', 'plate', 'bin', 'start')
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
sec = 0


def seg(x0, y0, x1, y1, kind="wall", s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s, kind))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


LIMITS = [float(x) for x in os.environ.get("LIMITS", "2.3,2.6,2.9,3.0,3.1,3.2,2.2").split(",")]   # scales B..G + final
BINH = 120.0
SCALES = []     # dict(limit, plate, x0, y0, x1, y1, bin, sink, open_t, load, sec, flash, outs)


def ramp(y, left_to_right, drop, limit=None, full=False, xc=None):
    gap = 0 if full else P["GAP"]
    xa, xb = (XL, XR - gap) if left_to_right else (XR, XL + gap)
    if limit is None:
        k = seg(xa, y, xb, y + drop, "ramp")
        return y + drop, k
    # the ramp carries a WEIGHING TRAPDOOR (glass plate on a spring scale) with the OUT bin under it
    PLW = P["PLW"]
    if xc is None:
        xc = 450.0 if left_to_right else 630.0
    xp0, xp1 = (xc - PLW / 2, xc + PLW / 2) if left_to_right else (xc + PLW / 2, xc - PLW / 2)
    ya, yb = y, y + drop
    yp0, yp1 = ramp_y(xa, ya, xb, yb, xp0), ramp_y(xa, ya, xb, yb, xp1)
    seg(xa, ya, xp0, yp0, "ramp")
    k = seg(xp0, yp0, xp1, yp1, "plate")
    seg(xp1, yp1, xb, yb, "ramp")
    yf = max(yp0, yp1) + BINH
    seg(xp0, yp0 + 6, xp0, yf, "bin"); seg(xp1, yp1 + 6, xp1, yf, "bin"); seg(xp0, yf, xp1, yf, "bin")
    SCALES.append(dict(limit=limit, plate=k, x0=xp0, y0=yp0, x1=xp1, y1=yp1, bin=(min(xp0, xp1), max(xp0, xp1), yf),
                       sink=0.0, open_t=-9.0, is_open=False, locked=False, lock_t=-9.0, load=0.0, sec=sec, flash=0.0, outs=0, trips=0))
    return yb, k


def zig(y, n, start_ltr, drop=None, limit=None):
    drop = DROP if drop is None else drop
    ltr = start_ltr
    yb = y
    for k in range(n):
        yb, kk = ramp(y, ltr, drop, limit if k == n - 1 else None)
        y = yb + P["PITCH"]
        ltr = not ltr
    return yb, ltr


def deflector(y, last_ltr):
    """under the gap of the last ramp: a short ramp that throws the pack into the middle of the field"""
    if last_ltr:
        seg(XR, y + 70, XR - 330, y + 160)
        return y + 160, XR - 330, -1
    seg(XL, y + 70, XL + 330, y + 160)
    return y + 160, XL + 330, 1


START_Y = 230.0
START_SEG = seg(250, START_Y, 830, START_Y, "start", 0)          # marbles' start shelf (opens at t = 0.35)
seg(250, 40, 250, START_Y, "wall", 0); seg(830, 40, 830, START_Y, "wall", 0)
# A: snowy funnel -> 3 snowy ramps, the last one with the first scale
seg(XL, 340, 420, 450, "ramp"); seg(XR, 340, 660, 450, "ramp")
gi = 0
y, ltr = zig(560, 3, True, drop=150)


def field(obst, depth, n_ramps):
    """deflector -> obstacles (scatter the pack, knock snow off) -> snowy ramps, the last one with a scale"""
    global y, ltr, gi
    y, xe, dr = deflector(y, not ltr)
    obst(y)
    y, ltr = zig(y + depth, n_ramps, dr > 0, limit=LIMITS[gi] if gi < len(LIMITS) else None)
    gi += 1


sec = 1   # B: bumper field
field(lambda y0: [BUMP.append((float(x), y0 + yy, 32, sec)) for x, yy in [(250, 250), (830, 250), (400, 380), (680, 380)]], 560, 2)
sec = 2   # C: peg forest
field(lambda y0: [PEGS.append((float(x), y0 + 200 + row * 92, 11, sec)) for row in range(2)
                  for x in np.arange(160 if row % 2 == 0 else 225, 960, 130)], 520, 2)
sec = 3   # D: long spinning bar
field(lambda y0: SPIN.append((540, y0 + 270, 250, P["SPW"], 0.3, sec)), 560, 2)
sec = 4   # E: peg triangle
field(lambda y0: [PEGS.append((540 + (kx - (4 + row) / 2) * 118, y0 + 180 + row * 92, 11, sec)) for row in range(3) for kx in range(5 + row)], 540, 2)
sec = 5   # F: bumper diamond
field(lambda y0: [BUMP.append((float(x), y0 + yy, 30, sec)) for x, yy in [(540, 200), (370, 290), (710, 290)]], 500, int(P["FR"]))
sec = 6   # G: twin spinners
field(lambda y0: (SPIN.append((310, y0 + 250, 170, P["SPW2"], 0.0, sec)), SPIN.append((770, y0 + 250, 170, -P["SPW2"], 1.3, sec))), 520, 2)
sec = 7   # H: final long snowy ramp with the finish ribbon
y, xe, dr = deflector(y, not ltr)
FLTR = dr > 0
fxa, fxb = (XL, XR) if FLTR else (XR, XL)
fya, fyb = y + 300, y + 450
# the final long ramp carries the LAST scale before the finish ribbon
_, FINAL = ramp(fya, FLTR, fyb - fya, LIMITS[gi], full=True, xc=fxa + (fxb - fxa) * float(os.environ.get("FPL", "0.70")))
FINISH_X = fxa + (fxb - fxa) * float(os.environ.get("FIN", "0.90"))
FINISH_Y = ramp_y(fxa, fya, fxb, fyb, FINISH_X)
END_X = fxb
END_WALL = seg(END_X, fyb - 260, END_X, fyb + 4, "wall")
COURSE_END = fyb + 260
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
SEGK = [s[5] for s in SEG]
seg_on = np.ones(len(SEG), bool)
BUMPA = np.array([[b[0], b[1]] for b in BUMP]); BUMPR = np.array([b[2] for b in BUMP])
PEGA = np.array([[q[0], q[1]] for q in PEGS]); PEGR = np.array([q[2] for q in PEGS])
bump_flash = np.zeros(len(BUMP))
peg_flash = np.zeros(len(PEGS))
CELL = 6.0
VIS = 3.4             # snow is drawn 3.4x as thick as its physical depth (readability)
SNOWD = {}
FLUFF = {}
for k, s in enumerate(SEG):
    if s[5] == "ramp":
        L = math.hypot(s[2] - s[0], s[3] - s[1])
        SNOWD[k] = np.full(int(L / CELL) + 1, P["SD"])
        SNOWD[k][:3] *= np.array([0.4, 0.7, 0.9]); SNOWD[k][-3:] *= np.array([0.9, 0.7, 0.4])
        _n = np.arange(len(SNOWD[k]))
        FLUFF[k] = 1.0 + 0.10 * np.sin(_n * 1.7 + k) + 0.07 * np.sin(_n * 0.53 + 2 * k) + 0.05 * np.sin(_n * 3.1)
SCALE_Y = np.array([max(sc["y0"], sc["y1"]) for sc in SCALES])
PLATE_OF = {sc["plate"]: n for n, sc in enumerate(SCALES)}

# ---------------- marbles ----------------
NM = 8
order0 = rng.permutation(NM)
p = np.array([[290 + i * 71.4 + rng.uniform(-4, 4), START_Y - MR0 - 0.5] for i in range(NM)])
v = np.array([[rng.uniform(-15, 15), 0.0] for _ in range(NM)])
r = np.full(NM, MR0)
colour = order0.copy()
alive = np.ones(NM, bool)
out_t = np.full(NM, -1.0)
out_g = np.full(NM, -1)
landed = np.zeros(NM, bool)
hit_cool = np.zeros(NM) - 9
chip_cool = np.zeros(NM) - 9
last_cell = [(-1, -1)] * NM
snow_got = np.zeros(NM)
trail = [[] for _ in range(NM)]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
FLAKES = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(1.0, 2.6), fx_rng.uniform(18, 55), fx_rng.uniform(0, 6.28)) for _ in range(120)]
t = 0.0
events, sparks, build_keys = [], [], []
winner = None
finish_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 560.0, 0.8
started = False
stuck_flag = []
scale_log = []        # (scale, t, marble, weight, passed)
seen_scale = [set() for _ in range(len(SCALES))]
on_plate = [set() for _ in range(len(SCALES))]
plate_seen = {}


def wt(i):
    return (r[i] / MR0) ** 2


def next_scale(i):
    k = int(np.searchsorted(SCALE_Y, p[i, 1] - 10))
    return k if k < len(SCALES) else None


def race_order():
    key = []
    for i in range(NM):
        if i == winner:
            key.append((0, 0, i))
        elif alive[i]:
            key.append((1, -p[i, 1], i))
        else:
            key.append((2, -out_t[i], i))
    return [k[-1] for k in sorted(key)]


def progress():
    if payoff_t is not None:
        return 1.0
    n_out = NM - int(alive.sum())
    live = [i for i in range(NM) if alive[i]]
    lead = max((p[i, 1] for i in live), default=FINISH_Y)
    pos = np.clip((lead - 300) / (FINISH_Y - 300), 0, 1)
    return float(np.clip(0.5 * pos + 0.4 * n_out / (NM - 1) + 0.1 * min(1, t / 5), 0, 1))


def chip(i, vn, x, y):
    """a hard knock breaks a chunk of snow off"""
    if not alive[i] or r[i] <= MR0 + 0.5 or vn < P["CHV"]:
        return
    f = min(0.45, P["CHK"] * (vn - P["CHV"]) / 1000.0)
    extra = r[i] ** 2 - MR0 ** 2
    lost = extra * f
    if lost < 12:
        return
    r[i] = math.sqrt(MR0 ** 2 + extra - lost)
    if t - chip_cool[i] > 0.06:
        chip_cool[i] = t
        song.sfx(t, "pop" if lost > 140 else "tick", float((x - 540) / 470), min(0.6, 0.15 + lost / 700))
    n = int(min(26, 4 + lost / 18))
    for _ in range(n):
        a_ = fx_rng.uniform(0, 6.28)
        rr = fx_rng.uniform(0.6, 1.4) * r[i]
        sparks.append([x + rr * math.cos(a_), y + rr * math.sin(a_), fx_rng.uniform(5, 12), t, SNOW])
    events.append((t, "chip", (float(x), float(y), lost)))


def pick_snow(i, k, u, L):
    """rolling over snow: take a share FPICK of the snow lying in every cell the marble rolls across"""
    arr = SNOWD[k]
    c = int(np.clip(u * L / CELL, 0, len(arr) - 1))
    lk, lc = last_cell[i]
    if lk == k and lc >= 0:
        a, b = (lc + 1, c) if c > lc else (c, lc - 1)
        if c == lc:
            return
    else:
        a, b = c, c
    a, b = max(0, a), min(len(arr) - 1, b)
    if b - a > 12:
        a = b - 12 if c > lc else a
    taken = arr[a:b + 1] * P["FPICK"]
    arr[a:b + 1] -= taken
    area = float(taken.sum()) * CELL * P["SNOWK"]
    r[i] = math.sqrt(r[i] ** 2 + area / math.pi)
    snow_got[i] += area
    last_cell[i] = (k, c)


def physics_step(dt):
    global started, payoff_pending, winner, finish_t
    if not started and t >= 0.35:
        started = True
        seg_on[START_SEG] = False
        song.sfx(t, "whoosh", 0.0, 0.6)
        events.append((t, "start", 0))
    v[:, 1] += G * dt
    spd = np.hypot(v[:, 0], v[:, 1])
    v[:] -= v * (DRAG * spd * dt)[:, None]
    p[:] += v * dt
    m = r ** 3
    for a in range(NM):
        for b_ in range(a + 1, NM):
            i, j = a, b_
            d = p[j] - p[i]
            rs = r[i] + r[j]
            if abs(d[0]) > rs or abs(d[1]) > rs:
                continue
            dist = math.hypot(*d)
            if 1e-6 < dist < rs:
                nrm = d / dist
                over = rs - dist
                wi, wj = m[j] / (m[i] + m[j]), m[i] / (m[i] + m[j])
                p[i] -= nrm * over * wi; p[j] += nrm * over * wj
                rel = np.dot(v[j] - v[i], nrm)
                if rel < 0:
                    jimp = 1.85 * rel / (1 / m[i] + 1 / m[j])
                    v[i] += jimp / m[i] * nrm; v[j] -= jimp / m[j] * nrm
                    if -rel > 160 and alive[i] and alive[j]:
                        song.sfx(t, "tick", float((p[i, 0] - 540) / 470), min(0.3, 0.12 + -rel / 2200))
    for i in range(NM):
        ri = r[i]
        near = seg_on & (np.minimum(SEGA[:, 1], SEGB[:, 1]) < p[i, 1] + ri + 50) & (np.maximum(SEGA[:, 1], SEGB[:, 1]) > p[i, 1] - ri - 50)
        for k in np.where(near)[0]:
            a, b = SEGA[k], SEGB[k]
            ab = b - a
            L2 = np.dot(ab, ab)
            if L2 < 1e-6:
                continue
            u = np.clip(np.dot(p[i] - a, ab) / L2, 0, 1)
            q = a + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if SEGK[k] == "plate" and 1e-6 < dist < ri + 1.5 and d[1] < 0:
                on_plate[PLATE_OF[k]].add(i)
            if 1e-6 < dist < ri:
                nrm = d / dist
                p[i] = q + nrm * ri
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.99985 - 0.30 * vn * nrm
                    if -vn > 170 and t - hit_cool[i] > 0.09 and alive[i]:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
                    chip(i, -vn, q[0], q[1])
                if alive[i] and SEGK[k] == "ramp" and nrm[1] < -0.3:
                    pick_snow(i, k, u, math.sqrt(L2))
                if SEGK[k] == "plate" and nrm[1] < -0.3:
                    on_plate[PLATE_OF[k]].add(i)
                    if (PLATE_OF[k], i) not in plate_seen and alive[i]:
                        plate_seen[(PLATE_OF[k], i)] = (round(t, 2), round(wt(i), 2))
        if alive[i] and len(BUMP):
            d = p[i] - BUMPA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < BUMPR + ri)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = BUMPA[k] + nrm * (BUMPR[k] + ri)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    v[i] = v[i] - 1.9 * vn * nrm
                    sp = math.hypot(*v[i])
                    if sp < 460:
                        v[i] *= 460 / (sp + 1e-6)
                    bump_flash[k] = 1.0
                    if t - hit_cool[i] > 0.06:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=0.9)
                    chip(i, -vn * 1.4, *(BUMPA[k] + nrm * BUMPR[k]))
        if alive[i] and len(PEGS):
            d = p[i] - PEGA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < PEGR + ri)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = PEGA[k] + nrm * (PEGR[k] + ri)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.98 - 0.55 * vn * nrm
                    peg_flash[k] = 1.0
                    if -vn > 120 and t - hit_cool[i] > 0.07:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.4 + -vn / 1200))
                    chip(i, -vn * 1.25, *(PEGA[k] + nrm * PEGR[k]))
        for k in range(len(SPIN)):
            if not alive[i]:
                break
            cx, cy, half, om, ph, s_ = SPIN[k]
            if abs(p[i, 1] - cy) > half + ri + 5:
                continue
            aa = ph + om * t
            A = np.array([cx - half * math.cos(aa), cy - half * math.sin(aa)])
            Bp = np.array([cx + half * math.cos(aa), cy + half * math.sin(aa)])
            ab = Bp - A
            u = np.clip(np.dot(p[i] - A, ab) / np.dot(ab, ab), 0, 1)
            q = A + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if 1e-6 < dist < ri + 3:
                nrm = d / dist
                p[i] = q + nrm * (ri + 3)
                vw = om * np.array([-(q[1] - cy), q[0] - cx])
                vr = v[i] - vw
                vn = np.dot(vr, nrm)
                if vn < 0:
                    vt = vr - vn * nrm
                    v[i] = vw + vt * 0.999 - 0.55 * vn * nrm
                    if -vn > 150 and t - hit_cool[i] > 0.08:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.5 + -vn / 1400))
                        events.append((t, "spin", (float(q[0]), float(q[1]), int(colour[i]), k)))
                    chip(i, -vn * 1.3, q[0], q[1])
        if p[i, 0] < XL + ri:
            p[i, 0] = XL + ri; v[i, 0] = abs(v[i, 0]) * 0.4
        if p[i, 0] > XR - ri:
            p[i, 0] = XR - ri; v[i, 0] = -abs(v[i, 0]) * 0.4
        # bins under the scales: OUT; log who made it past each scale
        if alive[i]:
            for n, sc in enumerate(SCALES):
                bx0, bx1, byf = sc["bin"]
                ypl = ramp_y(sc["x0"], sc["y0"], sc["x1"], sc["y1"], float(np.clip(p[i, 0], bx0, bx1)))
                if bx0 < p[i, 0] < bx1 and ypl + 0.4 * ri < p[i, 1] < byf + 5:
                    alive[i] = False
                    out_t[i] = t
                    out_g[i] = n
                    sc["outs"] += 1
                    sc["flash"] = 1.0
                    scale_log.append((n, round(t, 2), i, round(wt(i), 2), False))
                    song.sfx(t, "whoosh", float((p[i, 0] - 540) / 470), 0.5)
                    events.append((t, "out", (i, n)))
                    break
                if i not in seen_scale[n] and p[i, 1] > byf + 40:
                    seen_scale[n].add(i)
                    scale_log.append((n, round(t, 2), i, round(wt(i), 2), True))
        elif out_g[i] >= 0 and not landed[i] and v[i, 1] < 40 and p[i, 1] > SCALES[out_g[i]]["bin"][2] - ri - 6:
            landed[i] = True
            song.sfx(t, "thump", float((p[i, 0] - 540) / 470), 0.8)
    # weighing trapdoors: spring scale -> sink -> trip -> open -> close again
    for n, sc in enumerate(SCALES):
        load = sum(wt(j) for j in on_plate[n])
        on_plate[n].clear()
        sc["load"] = load
        sc["sink"] += (load / sc["limit"] - sc["sink"]) * min(1.0, dt / P["TAU"])
        if not sc["is_open"] and not sc["locked"] and sc["sink"] >= 1.0:
            sc["is_open"] = True
            sc["open_t"] = t
            sc["trips"] += 1
            sc["flash"] = 1.0
            seg_on[sc["plate"]] = False
            song.sfx(t, "zap", float(((sc["x0"] + sc["x1"]) / 2 - 540) / 470), 0.6)
            events.append((t, "trip", n))
            if os.environ.get("TRIPDBG"): print("trip", n, round(t, 2), "load", round(load, 2), [(j, round(wt(j), 2)) for j in range(NM) if alive[j] and abs(p[j, 0] - (sc["x0"] + sc["x1"]) / 2) < 90 and abs(p[j, 1] - sc["y0"]) < 90])
        if sc["is_open"] and t - sc["open_t"] > P["OPEN"]:
            # close only when nothing is in the doorway
            a, b = SEGA[sc["plate"]], SEGB[sc["plate"]]
            ab = b - a
            clear = True
            for j in range(NM):
                u = np.clip(np.dot(p[j] - a, ab) / np.dot(ab, ab), 0, 1)
                if math.hypot(*(p[j] - (a + ab * u))) < r[j] + 2:
                    clear = False
            if clear:
                # one snowball per trapdoor: it snaps shut and LOCKS (bolt glows, the scale is spent)
                sc["is_open"] = False
                sc["locked"] = True
                sc["lock_t"] = t
                seg_on[sc["plate"]] = True
                sc["sink"] = 0.0
                song.sfx(t, "tick", float(((sc["x0"] + sc["x1"]) / 2 - 540) / 470), 0.5)
    # finish ribbon: the last marble standing crosses it
    live = [j for j in range(NM) if alive[j]]
    if winner is None and len(live) == 1:
        i = live[0]
        crossed = (p[i, 0] >= FINISH_X) if FLTR else (p[i, 0] <= FINISH_X)
        if crossed and p[i, 1] > FINISH_Y - 200:
            winner = i
            finish_t = t
            song.sfx(t, "chime", float((p[i, 0] - 540) / 470), 1.0)
            events.append((t, "finish", (i,)))
            for _ in range(50):
                sparks.append([FINISH_X + fx_rng.normal(0, 20), FINISH_Y - fx_rng.uniform(0, 170), fx_rng.uniform(8, 18), t, COLS[colour[i]]])
            payoff_pending = song.next_bar(t + float(os.environ.get("PMARG", "0.1")))


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "chime", 0.0, 0.8)
    x, y = p[winner]
    for _ in range(140):
        a = fx_rng.uniform(0, 2 * math.pi)
        rr = fx_rng.uniform(40, 560)
        sparks.append([x + rr * math.cos(a), y + rr * math.sin(a), fx_rng.uniform(10, 28), t, COLS[colour[winner]]])
    for _ in range(90):
        a = fx_rng.uniform(0, 2 * math.pi)
        rr = fx_rng.uniform(20, 300)
        sparks.append([x + rr * math.cos(a), y + rr * math.sin(a), fx_rng.uniform(6, 16), t, SNOW])
    events.append((t, "payoff", 0))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
sprite_cache = {}


def sprites(rpx):
    q = max(3, int(round(rpx)))
    if q not in sprite_cache:
        sprite_cache[q] = neon.SkinSprites(COLS + [GREY], q, skin="orb")
    return sprite_cache[q]


def S(x, y):
    return 540 + (x - 540) * zoom, H * 0.47 + (y - cam_y) * zoom


def tube(pts, rgb, alpha=1.0, width=4.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(34, 0.05), (18, 0.10), (9, 0.25)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * zoom * width / 4)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.92 * alpha); ctx.set_line_width(max(1.5, width * zoom))
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def sec_col(s):
    c = SEC_COLS[s % len(SEC_COLS)]
    if payoff_t is not None:
        k = min(1.0, (t - payoff_t) / 0.5)
        c = neon.mix(c, COLS[colour[winner]], 0.85 * k)
    return c


def view_y(y, m=0.62):
    return abs(y - cam_y) * zoom < H * m


def draw_snow(k):
    x0, y0, x1, y1, s_, _ = SEG[k]
    if not (view_y(y0) or view_y(y1)):
        return
    arr = SNOWD[k]
    L = math.hypot(x1 - x0, y1 - y0)
    tx, ty = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = ty, -tx
    if ny > 0:
        nx, ny = -nx, -ny
    n = len(arr)
    us = np.minimum(np.arange(n) * CELL, L)
    base = [(x0 + tx * u + nx * 3.0, y0 + ty * u + ny * 3.0) for u in us]
    top = [(bx + nx * d * VIS * fz, by + ny * d * VIS * fz) for (bx, by), d, fz in zip(base, arr, FLUFF[k])]
    ctx.save()
    ctx.new_path()
    ctx.move_to(*S(*base[0]))
    for q in base[1:]:
        ctx.line_to(*S(*q))
    for q in reversed(top):
        ctx.line_to(*S(*q))
    ctx.close_path()
    gsn = cairo.LinearGradient(*S(x0 + nx * 3, y0 + ny * 3), *S(x0 + nx * (3 + P["SD"] * VIS), y0 + ny * (3 + P["SD"] * VIS)))
    gsn.add_color_stop_rgba(0, 0.62, 0.74, 1.0, 0.95); gsn.add_color_stop_rgba(1, 0.97, 0.99, 1.0, 0.98)
    ctx.set_source(gsn); ctx.fill()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # glowing crust on top of the snow (only where there is snow)
    for w, a in [(22, 0.06), (10, 0.14), (3, 0.5)]:
        ctx.set_source_rgba(0.75, 0.88, 1.0, a); ctx.set_line_width(w * zoom)
        ctx.new_path()
        on = False
        for q, d in zip(top, arr):
            if d > 0.8:
                if on:
                    ctx.line_to(*S(*q))
                else:
                    ctx.move_to(*S(*q)); on = True
            else:
                on = False
        ctx.stroke()
    ctx.restore()


def draw_scale(n):
    sc = SCALES[n]
    if not view_y(sc["y0"], 0.75):
        return
    c = sec_col(sc["sec"])
    k = float(np.clip(sc["sink"], 0, 1)) if not sc["is_open"] else 1.0
    pc = neon.mix(ICE, AMBER, min(1.0, k / 0.7)) if k < 0.7 else neon.mix(AMBER, DANGER, (k - 0.7) / 0.3)
    fl = sc["flash"]
    pc = neon.mix(pc, (1, 1, 1), 0.4 * fl)
    x0, y0, x1, y1 = sc["x0"], sc["y0"], sc["x1"], sc["y1"]
    thick = 3.5 + 1.1 * sc["limit"]
    sinkpx = 9.0 * k
    bx0, bx1, byf = sc["bin"]
    # OUT bin (red glass) under the plate
    bc = neon.mix((1.0, 0.32, 0.30), (1, 1, 1), 0.3 * fl)
    tube([S(x0, y0 + 8), S(x0, byf), S(x1, byf), S(x1, y1 + 8)], bc, 0.9, 4.5)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    gr = cairo.LinearGradient(0, S(0, byf)[1], 0, S(0, min(y0, y1))[1])
    gr.add_color_stop_rgba(0, *bc, 0.16 + 0.3 * fl); gr.add_color_stop_rgba(1, *bc, 0.0)
    ctx.set_source(gr)
    xa_, ya_ = S(bx0, min(y0, y1)); xb_, yb_ = S(bx1, byf)
    ctx.rectangle(xa_, ya_, xb_ - xa_, yb_ - ya_); ctx.fill(); ctx.restore()
    # spring gauge: hook under the plate's middle closing on a glowing pin
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    pin_y = my + 30
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(*S(mx, pin_y), 0, *S(mx, pin_y), 22 * zoom)
    g.add_color_stop_rgba(0, *pc, 0.5 + 0.4 * k); g.add_color_stop_rgba(1, *pc, 0)
    ctx.set_source(g); ctx.arc(*S(mx, pin_y), 22 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.set_source_rgba(*neon.mix(pc, (1, 1, 1), 0.6), 0.95); ctx.arc(*S(mx, pin_y), 5 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    if not sc["is_open"]:
        hook_end = my + sinkpx + 8 + 13 * k
        tube([S(mx, my + sinkpx + 3), S(mx, hook_end)], pc, 0.9, 3.0)
        # dotted gap between hook and pin = live gauge
        gap = pin_y - 6 - hook_end
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_rgba(*pc, 0.6)
        nd = int(max(0, gap) // 5)
        for m in range(nd):
            ctx.arc(*S(mx, hook_end + 3 + m * 5), 1.6 * zoom, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        tube([S(x0, y0 + sinkpx), S(x1, y1 + sinkpx)], pc, 1.0, thick, 1.0 + 0.8 * k)
    else:
        # the two doors swing down on their hinges, then swing back up
        age = t - sc["open_t"]
        u = min(1.0, age / 0.12)
        ang = 1.25 * u
        L = math.hypot(x1 - x0, y1 - y0) / 2
        base = math.atan2(y1 - y0, x1 - x0)
        for (hx, hy, a0, sg) in [(x0, y0, base, 1), (x1, y1, base + math.pi, -1)]:
            a_ = a0 + sg * ang
            tube([S(hx, hy), S(hx + L * math.cos(a_), hy + L * math.sin(a_))], pc, 1.0, thick, 1.5)
    # hinge pins
    for hx, hy in [(x0, y0), (x1, y1)]:
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.85); ctx.arc(*S(hx, hy), 4.5 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw_ribbon():
    if not view_y(FINISH_Y, 0.7):
        return
    top = FINISH_Y - 210
    fc = COLS[colour[winner]] if winner is not None else (1.0, 0.95, 0.75)
    fl = 0.6 + 0.4 * math.sin(t * 6)
    tube([S(FINISH_X, top), S(FINISH_X, FINISH_Y)], fc, 0.6 + 0.3 * fl, 3.0)
    for ky in range(6):
        y0_ = top + ky * 34
        if ky % 2 == 0:
            tube([S(FINISH_X - 10, y0_ + 8), S(FINISH_X + 10, y0_ + 8)], fc, 0.7, 3.0)
    if finish_t is None:
        return
    age = t - finish_t
    for sgn in (-1, 1):
        x0 = FINISH_X + sgn * (6 + 60 * min(1, age))
        pts = []
        for u in np.linspace(0, 1, 6):
            pts.append(S(x0 + sgn * 22 * u, top + 20 + 140 * u + 30 * math.sin(age * 8 + u * 3) * min(1, age)))
        if age < 2.5:
            tube(pts, fc, max(0.0, 1 - age / 2.5), 3.0)


def draw_snowball(i, sx, sy, grey=False):
    R = r[i] * zoom
    c = GREY if grey else COLS[colour[i]]
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(sx, sy, R * 0.7, sx, sy, R * 2.3)
    g.add_color_stop_rgba(0, *c, 0.10 if grey else 0.32); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(sx, sy, R * 2.3, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    snowy = r[i] > MR0 + 0.8
    if snowy:
        sc = neon.mix(SNOW, c, 0.10 if not grey else 0.45)
        al = 1.0 if not grey else 0.45
        ctx.save()
        g = cairo.RadialGradient(sx - R * 0.35, sy - R * 0.4, R * 0.05, sx, sy, R)
        g.add_color_stop_rgba(0, 1, 1, 1, al)
        g.add_color_stop_rgba(0.55, *sc, 0.97 * al)
        g.add_color_stop_rgba(1, *neon.mix(sc, (0.45, 0.55, 0.95), 0.45), 0.95 * al)
        ctx.set_source(g); ctx.arc(sx, sy, R, 0, 2 * math.pi); ctx.fill()
        # packed-snow speckles (rotate with the roll)
        rot = (p[i, 0] / max(r[i], 1)) % (2 * math.pi)
        ctx.set_source_rgba(0.55, 0.65, 0.95, 0.35 * al)
        for m in range(5):
            a_ = rot + m * 1.2566
            rr_ = R * (0.45 + 0.12 * (m % 3))
            ctx.new_path(); ctx.arc(sx + rr_ * math.cos(a_), sy + rr_ * math.sin(a_), max(1.0, R * 0.07), 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.55), 0.55 if not grey else 0.2); ctx.set_line_width(max(1.0, 1.6 * zoom))
        ctx.new_path(); ctx.arc(sx, sy, R, 0, 2 * math.pi); ctx.stroke()
        ctx.restore()
    sp = sprites(MR0 * zoom * (0.62 if snowy else 1.0))
    sp.draw(ctx, [(sx, sy)], [len(COLS) if grey else colour[i]])


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = COLS[colour[winner]] if payoff_t is not None else neon.mix(SEC_COLS[int(np.clip(pr * 7.99, 0, 7))], SNOW, 0.2)
    rg = cairo.RadialGradient(540, H * 0.5, 0, 540, H * 0.5, 1100)
    ga = 0.04 + 0.09 * pr + 0.02 * math.sin(t * 2.0)
    if payoff_t is not None:
        ga = 0.18 * math.exp(-(t - payoff_t) * 0.8) + 0.06
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        sy = H * 0.47 + (y - cam_y * 0.45) * 0.6
        sy = sy % (H + 200) - 100
        ctx.set_source_rgba(0.85, 0.9, 1.0, a); ctx.arc(x, sy, rr, 0, 2 * math.pi); ctx.fill()
    # slow drifting snowflakes in the background (parallax)
    for x, y, rr, sp_, ph in FLAKES:
        yy = (y + t * sp_ - cam_y * 0.25) % (H + 40) - 20
        xx = x + 18 * math.sin(t * 0.7 + ph)
        ctx.set_source_rgba(0.85, 0.92, 1.0, 0.22); ctx.arc(xx, yy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    for et, kind, data in events[-40:]:
        if kind == "out" and 0.0 < t - et < 0.3:
            shake = max(shake, 6 * (1 - (t - et) / 0.3))
    if payoff_t is not None:
        shake = max(shake, 10 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(-120, ytop)), S(x, min(COURSE_END + 900, ybot))], (0.5, 0.6, 1.0), 0.45, 3.0)
    for k, (x0, y0, x1, y1, s_, kind) in enumerate(SEG):
        if kind in ("plate", "bin") or not seg_on[k] or not (view_y(y0) or view_y(y1)):
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 7.0 if k == END_WALL else 5.5)
    for k in SNOWD:
        draw_snow(k)
    for n in range(len(SCALES)):
        draw_scale(n)
    draw_ribbon()
    for k, (x, y, r_, s_) in enumerate(PEGS):
        if not view_y(y):
            continue
        sx, sy = S(x, y)
        f = peg_flash[k]
        c = neon.mix(sec_col(s_), (1, 1, 1), 0.5 * f)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, (r_ + 22) * zoom)
        g.add_color_stop_rgba(0, *c, 0.45 + 0.4 * f); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(sx, sy, (r_ + 22) * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.6), 0.95); ctx.arc(sx, sy, r_ * zoom * 0.8, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    for k, (x, y, R, s_) in enumerate(BUMP):
        if not view_y(y):
            continue
        sx, sy = S(x, y)
        f = bump_flash[k]
        c = neon.mix(sec_col(s_), (1, 1, 1), 0.5 * f)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        for w, a in [(30, 0.06), (16, 0.12), (8, 0.3)]:
            ctx.set_source_rgba(*c, a * (1 + 1.5 * f)); ctx.set_line_width(w * zoom)
            ctx.new_path(); ctx.arc(sx, sy, R * zoom, 0, 2 * math.pi); ctx.stroke()
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, R * zoom)
        g.add_color_stop_rgba(0, *c, 0.10 + 0.35 * f); g.add_color_stop_rgba(1, *c, 0.02)
        ctx.set_source(g); ctx.arc(sx, sy, R * zoom, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.65), 0.9); ctx.set_line_width(max(1.5, 3.5 * zoom))
        ctx.new_path(); ctx.arc(sx, sy, R * zoom * (1 + 0.12 * f), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    for k in range(len(SPIN)):
        cx, cy, half, om, ph, s_ = SPIN[k]
        if not view_y(cy):
            continue
        sx, sy = S(cx, cy)
        aa = ph + om * t
        tube([S(cx - half * math.cos(aa), cy - half * math.sin(aa)), S(cx + half * math.cos(aa), cy + half * math.sin(aa))], sec_col(s_), 1.0, 7.0, 1.3)
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(sx, sy, 7 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for et, kind, data in events[-60:]:
        if kind in ("hit", "spin") and 0 <= t - et < 0.3:
            a = 1 - (t - et) / 0.3
            x, y, c, _ = data
            sx, sy = S(x, y)
            g = cairo.RadialGradient(sx, sy, 0, sx, sy, 40 * zoom)
            g.add_color_stop_rgba(0, *COLS[c], 0.5 * a); g.add_color_stop_rgba(1, *COLS[c], 0)
            ctx.set_source(g); ctx.arc(sx, sy, 40 * zoom, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(NM):
        if not alive[i] or len(trail[i]) < 3:
            continue
        pts = [S(x, y) for x, y in trail[i]]
        n = len(pts)
        for k in range(1, n):
            a = (k / n) ** 1.6
            ctx.set_source_rgba(*COLS[colour[i]], 0.30 * a); ctx.set_line_width(r[i] * zoom * 1.2 * a)
            ctx.move_to(*pts[k - 1]); ctx.line_to(*pts[k]); ctx.stroke()
    ctx.restore()
    # out snowballs in the bins (grey), then the live ones
    for i in range(NM):
        if alive[i] or i == winner:
            continue
        sx, sy = S(*p[i])
        if -80 < sy < H + 80:
            draw_snowball(i, sx, sy, grey=(t - out_t[i] > 0.6))
    for i in range(NM):
        if not alive[i]:
            continue
        sx, sy = S(*p[i])
        if not (-80 < sy < H + 80):
            continue
        # danger ring: already too heavy for the next scale on its own
        gk = next_scale(i)
        if winner is None and gk is not None and wt(i) >= SCALES[gk]["limit"]:
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            for w, a in [(12, 0.12), (5, 0.35), (2, 0.9)]:
                ctx.set_source_rgba(*DANGER, a); ctx.set_line_width(w * zoom)
                ctx.new_path(); ctx.arc(sx, sy, r[i] * zoom * 1.28 + 4 * zoom + 2 * math.sin(t * 18), 0, 2 * math.pi); ctx.stroke()
            ctx.restore()
        draw_snowball(i, sx, sy)
    if winner is not None:
        sx, sy = S(*p[winner])
        k = 0.5 + 0.5 * math.sin(t * 8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*COLS[colour[winner]], 0.35 + 0.25 * k); ctx.set_line_width(4)
        ctx.new_path(); ctx.arc(sx, sy, r[winner] * zoom * (1.5 + 0.3 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st_, c in lv:
        a = 1 - (t - st_) / 0.6
        sx, sy = S(x, y)
        by.setdefault((c, round(a, 1)), []).append((sx, sy, sz * (0.6 + a) * max(0.6, zoom)))
    for (c, a), pts_ in by.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    # race order dots (top) on a dark glass band; dot size = snowball size
    ctx.save()
    ctx.new_path()
    x0b, x1b, y0b, y1b, rb = 150, 930, 76, 160, 42
    ctx.arc(x0b + rb, y0b + rb, rb, math.pi / 2, 3 * math.pi / 2); ctx.arc(x1b - rb, y0b + rb, rb, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(0.005, 0.012, 0.035, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(0.55, 0.7, 1.0, 0.25); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
    order = race_order()
    for slot, i in enumerate(order):
        x = 540 + (slot - 3.5) * 92
        y = 118.0
        grey = not alive[i] and i != winner
        c = (0.42, 0.42, 0.5) if grey else COLS[colour[i]]
        big = 1.35 if i == winner else 1.0
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(x, y, 0, x, y, 40 * big)
        g.add_color_stop_rgba(0, *c, 0.12 if grey else 0.45); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(x, y, 40 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*c, 0.35 if grey else 1.0); ctx.arc(x, y, 17 * big, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.25 if grey else 0.7); ctx.arc(x - 5, y - 6, 5 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    if counter and payoff_t is None:
        n = int(alive.sum())
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(110)
        txt = str(n)
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1820)
        ctx.text_path(txt)
        cc = neon.mix(gc, (1, 1, 1), 0.45)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        fa = max(0.0, 0.45 - (t - payoff_t) * 2.5)
        if fa > 0:
            ctx.set_source_rgba(*neon.mix(COLS[colour[winner]], (1, 1, 1), 0.7), fa); ctx.paint()
        age = t - payoff_t
        if age < 1.3:
            sx, sy = S(*p[winner])
            a = 1 - age / 1.3
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*COLS[colour[winner]], 0.8 * a); ctx.set_line_width(4 + 18 * a)
            ctx.new_path(); ctx.arc(sx, sy, 40 + 1800 * age, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

dt = 1.0 / (FPS * SUB)
frame = 0
slow_t = np.zeros(NM)
while True:
    for _ in range(SUB):
        physics_step(dt)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    bump_flash *= 0.85
    peg_flash *= 0.85
    for sc in SCALES:
        sc["flash"] *= 0.93
    for i in range(NM):
        trail[i].append((float(p[i, 0]), float(p[i, 1])))
        if len(trail[i]) > 12:
            trail[i].pop(0)
        if alive[i] and math.hypot(*v[i]) < 30 and t > 2:
            slow_t[i] += 1 / FPS
            if slow_t[i] > 2.5 and i not in stuck_flag:
                stuck_flag.append(i)
        else:
            slow_t[i] = 0
    ids = [i for i in range(NM) if alive[i]]
    ys = list(p[ids, 1]) if ids else [FINISH_Y]
    if winner is not None:
        ys = [p[winner, 1]]
    lo, hi = min(ys), max(ys)
    zt = float(np.clip(1500 / (hi - lo + 800), 0.6, 0.95))
    if winner is not None:
        zt = 0.82
    ct = (lo + hi) / 2 + 60 / zt
    if winner is not None or (len(ids) <= 2 and hi > FINISH_Y - 900):
        ct = min(ct, FINISH_Y - 380 / zt)
    if t < 1.0:
        ct = min(ct, 560)
    cam_y += (ct - cam_y) * 0.08
    zoom += (zt - zoom) * 0.04
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if os.environ.get("DEBUG") and frame % 120 == 0:
        print(round(t), [(int(x), int(y), round(2 * rr)) for (x, y), rr in zip(p, r)], list(alive.astype(int)))
    if not SIM_ONLY:
        draw(); surf.flush()
        if first is None:
            first = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(first); c2.set_source_surface(surf, 0, 0); c2.paint()
        ff.stdin.write(bytes(surf.get_data()))
    frame += 1
    if payoff_t is not None and t >= payoff_t + TAIL:
        break
    if not alive.any() and t > 3:
        break
    if SIM_ONLY and STOPG < len(SCALES) and alive.any() and all(i in seen_scale[STOPG] for i in range(NM) if alive[i]):
        break
    if winner is None and alive.sum() >= 2 and all(((p[i, 0] >= FINISH_X) if FLTR else (p[i, 0] <= FINISH_X)) and p[i, 1] > FINISH_Y - 200 for i in range(NM) if alive[i]):
        print("arrive", round(t, 2))
        break
    if SIM_ONLY and stuck_flag and "ALLOWSTUCK" not in os.environ:
        print("stuck", stuck_flag, round(t, 1), [(int(p[i, 0]), int(p[i, 1]), round(2 * r[i])) for i in stuck_flag])
        break
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [(round(e[0], 1), e[2][1]) for e in events if e[1] == "out"]
print("seed", SEED, "outs", outs)
for n in range(len(SCALES)):
    rows = [(tt, i, w_, ok) for g_, tt, i, w_, ok in scale_log if g_ == n]
    print(" scale", n, "limit", SCALES[n]["limit"], "trips", SCALES[n]["trips"], [(tt, w_, "ok" if ok else "OUT") for tt, i, w_, ok in rows])
for n in range(len(SCALES)):
    print(" plate", n, sorted([(w_, tt, i) for (n_, i), (tt, w_) in plate_seen.items() if n_ == n], reverse=True))
print("finish", finish_t and round(finish_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "winner colour", winner is not None and int(colour[winner]), "alive", int(alive.sum()),
      "course end", int(COURSE_END), "stuck", stuck_flag)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
