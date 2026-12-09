"""2026-12-10 08:00 — marble-race (variation): "Black Hole Run" (each hole eats ONE marble, then collapses)
8 neon marbles race down a tall scrolling neon course. Small BLACK HOLES hover over the ramps. Each one pulls with
real 1/r^2 gravity: marbles curve towards it, speed up as they roll in under it and slow down after it.
Rule: every black hole is hungry for ONE marble: touch its horizon and you're swallowed (OUT); the meal makes its
disk flare (a blast wave pushes everyone nearby away) and then the hole collapses with a flash. So the marbles in
front take the risk and the ones behind pass through cleared space. Further down the holes are bigger (pull and
horizon both scale with the mass) and come in pairs/threes; a giant one waits above the last ramp.
Last marble standing rolls on through the finish ribbon; on the next bar the course floods in its colour.
Course: deep teal -> aqua -> sky -> periwinkle -> lavender -> ice tubes; bumper field, peg forest, long spinner,
peg triangle, bumper diamond, twin spinners between the black-hole ramps.
Sound: marble bounces on ramps / pegs / bumpers / spinners = music (song.note); captured = whoosh;
vanishes into the horizon + hole collapses = pop + thump; start = whoosh; marble-marble = light tick; finish = chime;
payoff = accent.

usage: python3 concepts/2026-12-10_am_black_hole_run.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
# tuned hole layout (random search over positions/strengths + seed, picked seed 187)
TUNED = {'HA': '340,830,0.38', 'HB': '615,550,0.47', 'HC': '340,540,0.53;730,540,0.61', 'HD': '245,580,0.65;817,580,0.56', 'HE': '592,590,0.64', 'HF_': '328,560,0.68;774,560,0.61;540,620,0.55', 'HG': '353,560,0.67;698,560,0.76', 'HH': '608,430,0.98', 'RHK': '60'}
for _k, _v in TUNED.items():
    os.environ.setdefault(_k, _v)
SUB = 8
G = float(os.environ.get("GRAV", "2100"))
VT = float(os.environ.get("VT", "860"))
DRAG = G / VT ** 2
MR = 22.0
XL, XR = 70.0, 1010.0
TAIL = 3.4
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
NOKILL = "NOKILL" in os.environ
# random_song(2026121017, avoid=all posted recipes since 11-18, last = 12-09 pm chiptune 119 A mixolydian square)
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ('space', 'G', 'dorian', 'glass'), ('citypop', 'E', 'major', 'ep'), ('tropical', 'A', 'major', 'marimba'),
    ('musicbox', 'E', 'harmonic_minor', 'celesta'), ('cinematic', 'A#', 'minor', 'harp'), ('waltz', 'D', 'major', 'ep'),
    ('synthwave', 'G#', 'dorian', 'saw'), ('gamelan', 'D#', 'major', 'bell'), ('lofi', 'F#', 'major', 'kalimba'),
    ('celtic', 'A#', 'mixolydian', 'flute'), ('jazzhop', 'C', 'major', 'harp'), ('trance_lite', 'F', 'minor', 'pluck'),
    ('bossa', 'G#', 'major', 'ep'), ('space', 'B', 'lydian', 'bell'), ('desert', 'F#', 'phrygian_dominant', 'flute'),
    ('chiptune', 'F#', 'mixolydian', 'square'), ('cinematic', 'C#', 'harmonic_minor', 'harp'), ('citypop', 'G#', 'major', 'ep'),
    ('japanese', 'F', 'phrygian', 'koto'), ('synthwave', 'G', 'minor', 'glass'), ('kpop_bright', 'E', 'major', 'pluck'),
    ('dreamwave', 'D#', 'lydian', 'celesta'), ('celtic', 'A#', 'dorian', 'harp'), ('gamelan', 'C', 'phrygian', 'marimba'),
    ('tropical', 'A', 'mixolydian', 'pluck'), ('cinematic', 'D#', 'harmonic_minor', 'bell'), ('waltz', 'F#', 'major', 'harp'),
    ('jazzhop', 'G#', 'major', 'ep'), ('synthwave', 'C#', 'dorian', 'saw'), ('trance_lite', 'C', 'minor', 'pluck'),
    ('bossa', 'F', 'dorian', 'harp'), ('space', 'C', 'minor', 'glass'), ('chiptune', 'D', 'minor', 'square'),
    ('musicbox', 'B', 'major', 'musicbox'), ('kpop_bright', 'G#', 'major', 'bell'), ('desert', 'E', 'harmonic_minor', 'pluck'),
    ('jazzhop', 'D', 'major', 'ep'), ('synthwave', 'A#', 'minor', 'glass'), ('lofi', 'C#', 'dorian', 'harp'),
    ('tropical', 'E', 'major', 'steeldrum'), ('citypop', 'D#', 'major', 'glass'), ('celtic', 'B', 'mixolydian', 'flute'),
    ('ambient', 'C', 'lydian', 'bell'), ('chiptune', 'A', 'mixolydian', 'square')]]
song = music.random_song(int(os.environ.get("MBASE", "2026121017")), avoid=RECENT)
assert song.genre == "dreamwave" and song.bpm == 86, song.recipe_str()
BEAT = song.beat
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.006, 0.02, 0.04), (0.0, 0.004, 0.012)), "ring": (0.4, 0.8, 1.0), "balls": COLS,
       "accent": (0.9, 0.95, 1.0)}
# course tubes: deep teal -> aqua -> sky -> periwinkle -> lavender -> ice (the gold accretion disks pop against it)
SEC_COLS = [(0.15, 0.85, 0.75), (0.20, 0.90, 0.90), (0.25, 0.80, 1.0), (0.35, 0.68, 1.0), (0.48, 0.58, 1.0),
            (0.62, 0.55, 1.0), (0.75, 0.62, 1.0), (0.80, 0.85, 1.0), (0.9, 0.95, 1.0)]
DISK = (1.0, 0.70, 0.30)
DISK_HOT = (1.0, 0.95, 0.85)
DANGER = (1.0, 0.30, 0.25)
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.3", SPW2="1.7", DROP="140", PITCH="160", GAP="190",
                                                     DM="0.08", RK="1.0", QS="1.0", HS="1.0").items()}
DROP = P["DROP"]
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
HOLES = []      # dict(x, y, gm, sec, flash, eaten, hh)
sec = 0


def seg(x0, y0, x1, y1, s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def ry(k, x):
    x0, y0, x1, y1, _ = SEG[k]
    return ramp_y(x0, y0, x1, y1, x)


def ramp(y, left_to_right, drop):
    gap = P["GAP"]
    xa, xb = (XL, XR - gap) if left_to_right else (XR, XL + gap)
    k = seg(xa, y, xb, y + drop)
    return y + drop, k


HREF = 130.0          # reference height: q = pull at HREF as a fraction of g
GM_PER_Q = G * HREF ** 2
FR0 = float(os.environ.get("FR0", "170"))
FR1 = float(os.environ.get("FR1", "270"))
BLR = float(os.environ.get("BLR", "320"))
BLK = float(os.environ.get("BLK", "900"))
RH_K = float(os.environ.get("RHK", "40"))           # horizon radius [px] at q = 1  (r ~ M)


def add_hole(x, y, q):
    """black hole hovering in open space at (x, y); q = its pull at 130 px as a fraction of g"""
    HOLES.append(dict(x=x, y=y, q=q * P["QS"], sec=sec, flash=0.0, eaten=[], fcol=DISK, ph=fx_rng.uniform(0, 6.28), blast=-9.0, fed=False, fed_t=-9.0))


def zig(y, n, start_ltr, drop=None):
    drop = DROP if drop is None else drop
    ltr = start_ltr
    yb = y
    for k in range(n):
        yb, kk = ramp(y, ltr, drop)
        y = yb + P["PITCH"]
        ltr = not ltr
    return yb, ltr


def deflector(y, last_ltr):
    """under the gap of the last ramp: a short ramp that throws the pack into the middle of the field.
    -> (y at its end, x at its end, direction it throws: +1 = to the right)"""
    if last_ltr:      # last ramp ran left -> right, gap on the right
        seg(XR, y + 70, XR - 330, y + 160)
        return y + 160, XR - 330, -1
    seg(XL, y + 70, XL + 330, y + 160)
    return y + 160, XL + 330, 1


def holes_at(y, xe, dr, spec):
    """spec: (u, dy, q): u = px past the deflector end in the throw direction (negative = back under it)"""
    for u, dy, q in spec:
        add_hole(float(np.clip(xe + dr * u, XL + 90, XR - 90)), y + dy, q * HF)


def hspec(name, default):
    """override a field's holes from the environment, e.g. HB="-40,330,0.56;300,330,0.5" """
    e = os.environ.get(name)
    if not e:
        return default
    return [tuple(float(z) for z in part.split(",")) for part in e.split(";")]


HF = float(os.environ.get("HF", "1.0"))
START_Y = 230.0
START_SEG = seg(250, START_Y, 830, START_Y, 0)          # marbles' start shelf (opens at t = 0.35)
seg(250, 40, 250, START_Y, 0); seg(830, 40, 830, START_Y, 0)
# A: funnel -> two bumpers split the pack -> the first small hole -> 2 ramps
seg(XL, 340, 420, 450); seg(XR, 340, 660, 450)
for x, yy in [(470, 600), (610, 600)]:
    BUMP.append((float(x), yy, 30, sec))
for x_, y_, q_ in hspec("HA", [(300, 830, 0.50)]):
    add_hole(x_, y_, q_ * HF)
y, ltr = zig(1110, 2, True, drop=150)


def field(name, obst, holes, depth, n_ramps):
    """deflector -> obstacles (scatter the pack) -> black holes -> n ramps"""
    global y, ltr
    y, xe, dr = deflector(y, not ltr)
    obst(y)
    for x_, dy, q_ in hspec(name, holes):
        add_hole(x_, y + dy, q_ * HF)
    y, ltr = zig(y + depth, n_ramps, dr > 0)
    return dr


sec = 1   # B: bumper field + one hole
field("HB", lambda y0: [BUMP.append((float(x), y0 + yy, 32, sec)) for x, yy in [(250, 250), (830, 250), (400, 380), (680, 380)]],
      [(540, 560, 0.56)], 840, 2)
sec = 2   # C: peg forest + two holes
field("HC", lambda y0: [PEGS.append((float(x), y0 + 200 + row * 92, 11, sec)) for row in range(2)
                        for x in np.arange(160 if row % 2 == 0 else 225, 960, 130)],
      [(330, 540, 0.58), (750, 540, 0.58)], 840, 2)
sec = 3   # D: long spinning bar + two holes
field("HD", lambda y0: SPIN.append((540, y0 + 270, 250, P["SPW"], 0.3, sec)),
      [(220, 580, 0.62), (860, 580, 0.62)], 860, 2)
sec = 4   # E: peg triangle + one heavier hole
field("HE", lambda y0: [PEGS.append((540 + (kx - (4 + row) / 2) * 118, y0 + 180 + row * 92, 11, sec)) for row in range(3) for kx in range(5 + row)],
      [(540, 590, 0.70)], 860, 2)
sec = 5   # F: bumper diamond + three holes
field("HF_", lambda y0: [BUMP.append((float(x), y0 + yy, 30, sec)) for x, yy in [(540, 200), (370, 290), (710, 290)]],
      [(290, 560, 0.70), (790, 560, 0.70), (540, 620, 0.55)], 900, 3)
sec = 6   # G: twin spinners + two heavy holes
field("HG", lambda y0: (SPIN.append((310, y0 + 250, 170, P["SPW2"], 0.0, sec)), SPIN.append((770, y0 + 250, 170, -P["SPW2"], 1.3, sec))),
      [(380, 560, 0.76), (700, 560, 0.76)], 840, 2)
sec = 7   # H: the GIANT hole, then the final long ramp with the finish ribbon
y, xe, dr = deflector(y, not ltr)
for x_, dy, q_ in hspec("HH", [(540, 430, 1.0)]):
    add_hole(x_, y + dy, q_)
FLTR = dr > 0
fxa, fxb = (XL, XR) if FLTR else (XR, XL)
fya, fyb = y + 760, y + 910
FINAL = seg(fxa, fya, fxb, fyb)
FINISH_X = fxa + (fxb - fxa) * float(os.environ.get("FIN", "0.66"))
FINISH_Y = ramp_y(fxa, fya, fxb, fyb, FINISH_X)
END_X = fxb
END_WALL = seg(END_X, fyb - 260, END_X, fyb + 4)
COURSE_END = fyb + 260
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
seg_on = np.ones(len(SEG), bool)
BUMPA = np.array([[b[0], b[1]] for b in BUMP]); BUMPR = np.array([b[2] for b in BUMP])
PEGA = np.array([[q[0], q[1]] for q in PEGS]); PEGR = np.array([q[2] for q in PEGS])
bump_flash = np.zeros(len(BUMP))
peg_flash = np.zeros(len(PEGS))
NH = len(HOLES)
MIND = np.full((len(HOLES), 8), 9999.0)
HX = np.array([h["x"] for h in HOLES]); HY = np.array([h["y"] for h in HOLES])


def horizon(h):
    return RH_K * h["q"] * P["RK"]


# ---------------- marbles ----------------
NM = 8
order0 = rng.permutation(NM)
p = np.array([[290 + i * 71.4 + rng.uniform(-4, 4), START_Y - MR - 0.5] for i in range(NM)])
v = np.array([[rng.uniform(-15, 15), 0.0] for _ in range(NM)])
colour = order0.copy()
alive = np.ones(NM, bool)
out_t = np.full(NM, -1.0)
hit_cool = np.zeros(NM) - 9
lift_cool = np.zeros(NM) - 9
pull_now = np.zeros(NM)
last_ground = np.zeros(NM)
trail = [[] for _ in range(NM)]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
t = 0.0
events, sparks, shards, build_keys = [], [], [], []
falling_in = []   # dict(i, h, t0, r0, a0, c)
winner = None
finish_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 560.0, 0.8
started = False
eaten_by = []
stuck_flag = []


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


def swallow(i, k):
    h = HOLES[k]
    h["fed"] = True
    h["fed_t"] = t
    alive[i] = False
    out_t[i] = t
    eaten_by.append(k)
    d = p[i] - (h["x"], h["y"])
    falling_in.append(dict(i=i, h=k, t0=t, r0=float(math.hypot(*d)), a0=float(math.atan2(d[1], d[0])), c=COLS[colour[i]],
                           done=False))
    song.sfx(t, "whoosh", float((p[i, 0] - 540) / 470), 0.7)
    events.append((t, "out", (i, k)))
    # the meal makes the disk flare: a blast wave pushes every marble nearby away from the hole
    h["blast"] = t
    for j in range(NM):
        if not alive[j]:
            continue
        dd = p[j] - (h["x"], h["y"])
        r = math.hypot(*dd)
        if r < BLR:
            v[j] += dd / (r + 1e-6) * BLK * (1 - r / BLR)


def hole_step():
    """1/r^2 pull of every hole on every live marble; horizon contact = swallowed"""
    pull_now[:] = 0
    for k, h in enumerate(HOLES):
        if h["fed"]:
            continue
        gm = h["q"] * GM_PER_Q
        rh = horizon(h)
        for i in range(NM):
            if not alive[i]:
                continue
            dx, dy = h["x"] - p[i, 0], h["y"] - p[i, 1]
            r2 = dx * dx + dy * dy
            if r2 > FR1 * FR1:
                continue
            r = math.sqrt(r2)
            MIND[k][i] = min(MIND[k][i], r)
            fade = 1.0 if r < FR0 else max(0.0, 1 - (r - FR0) / (FR1 - FR0))
            a = gm / max(r2, (rh + 6) ** 2) * fade
            v[i, 0] += a * dx / r * dt
            v[i, 1] += a * dy / r * dt
            pull_now[i] = max(pull_now[i], a / G)
            if r < rh + MR * 0.55 and not NOKILL:
                swallow(i, k)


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
    hole_step()
    p[:] += v * dt
    for a in range(NM):
        if not alive[a]:
            continue
        for b_ in range(a + 1, NM):
            if not alive[b_]:
                continue
            i, j = a, b_
            d = p[j] - p[i]
            dist = math.hypot(*d)
            if 1e-6 < dist < 2 * MR:
                nrm = d / dist
                over = 2 * MR - dist
                p[i] -= nrm * over / 2; p[j] += nrm * over / 2
                rel = np.dot(v[j] - v[i], nrm)
                if rel < 0:
                    imp = 0.9 * rel * nrm
                    v[i] += imp; v[j] -= imp
                    if -rel > 160:
                        song.sfx(t, "tick", float((p[i, 0] - 540) / 470), min(0.3, 0.12 + -rel / 2200))
    for i in range(NM):
        if not alive[i]:
            p[i] = (-999, -999); v[i] = 0
            continue
        near = seg_on & (np.minimum(SEGA[:, 1], SEGB[:, 1]) < p[i, 1] + 60) & (np.maximum(SEGA[:, 1], SEGB[:, 1]) > p[i, 1] - 60)
        grounded = False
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
            if 1e-6 < dist < MR:
                nrm = d / dist
                p[i] = q + nrm * MR
                vn = np.dot(v[i], nrm)
                if nrm[1] < -0.5:
                    grounded = True
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.99985 - 0.32 * vn * nrm
                    if -vn > 170 and t - hit_cool[i] > 0.09:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
        if grounded:
            last_ground[i] = t
        elif pull_now[i] > 0.75 and t - last_ground[i] < 0.05 and t - lift_cool[i] > 1.0 and v[i, 1] < -40:
            # lifted off the ramp by the hole: the danger is visible (red ring) and audible
            lift_cool[i] = t
            song.sfx(t, "whoosh", float((p[i, 0] - 540) / 470), 0.35)
        if len(BUMP):
            d = p[i] - BUMPA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < BUMPR + MR)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = BUMPA[k] + nrm * (BUMPR[k] + MR)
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
        if len(PEGS):
            d = p[i] - PEGA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < PEGR + MR)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = PEGA[k] + nrm * (PEGR[k] + MR)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.98 - 0.55 * vn * nrm
                    peg_flash[k] = 1.0
                    if -vn > 120 and t - hit_cool[i] > 0.07:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.4 + -vn / 1200))
        for k in range(len(SPIN)):
            cx, cy, half, om, ph, s_ = SPIN[k]
            if abs(p[i, 1] - cy) > half + MR + 5:
                continue
            aa = ph + om * t
            A = np.array([cx - half * math.cos(aa), cy - half * math.sin(aa)])
            Bp = np.array([cx + half * math.cos(aa), cy + half * math.sin(aa)])
            ab = Bp - A
            u = np.clip(np.dot(p[i] - A, ab) / np.dot(ab, ab), 0, 1)
            q = A + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if 1e-6 < dist < MR + 3:
                nrm = d / dist
                p[i] = q + nrm * (MR + 3)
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
        if p[i, 0] < XL + MR:
            p[i, 0] = XL + MR; v[i, 0] = abs(v[i, 0]) * 0.4
        if p[i, 0] > XR - MR:
            p[i, 0] = XR - MR; v[i, 0] = -abs(v[i, 0]) * 0.4
    # marbles falling into a horizon: spiral in, then the hole grows (r ~ M)
    for f in falling_in:
        if f["done"]:
            continue
        if t - f["t0"] >= 0.55:
            f["done"] = True
            h = HOLES[f["h"]]
            h["flash"] = 1.0
            h["fcol"] = f["c"]
            h["eaten"].append(f["c"])
            song.sfx(t, "pop", float((h["x"] - 540) / 470), 0.8)
            song.sfx(t, "thump", float((h["x"] - 540) / 470), 0.35)
            for _ in range(30):
                a_ = fx_rng.uniform(0, 6.28)
                rr = fx_rng.uniform(10, 70)
                sparks.append([h["x"] + rr * math.cos(a_), h["y"] + rr * 0.4 * math.sin(a_), fx_rng.uniform(6, 15), t, f["c"]])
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
    for s in shards:
        s["vy"] += G * 0.8 * dt
        s["x"] += s["vx"] * dt; s["y"] += s["vy"] * dt; s["a"] += s["va"] * dt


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


def disk_arc(sx, sy, R, k, a0, a1, rgb, alpha, ph):
    """part of a tilted accretion disk (ellipse, flattening k) from angle a0 to a1"""
    ctx.save(); ctx.translate(sx, sy); ctx.rotate(-0.18); ctx.scale(1.0, k)
    ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, a in [(R * 0.9, 0.06), (R * 0.45, 0.16), (R * 0.16, 0.5)]:
        ctx.set_source_rgba(*rgb, a * alpha); ctx.set_line_width(w)
        ctx.new_path(); ctx.arc(0, 0, R, a0, a1); ctx.stroke()
    # bright clumps orbiting in the disk
    for m in range(9):
        a = ph + m * 0.698
        aa = a % (2 * math.pi)
        if a0 <= aa <= a1 or a0 <= aa + 2 * math.pi <= a1:
            ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.55 * alpha)
            ctx.new_path(); ctx.arc(R * math.cos(a), R * math.sin(a), R * 0.07 + 1.5, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def draw_hole(k):
    h = HOLES[k]
    if not view_y(h["y"], 0.75):
        return
    sx, sy = S(h["x"], h["y"])
    rh = horizon(h) * zoom
    fl = h["flash"]
    # flare blast wave right after the capture
    ba = t - h["blast"]
    if 0 <= ba < 0.45:
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*neon.mix(h["fcol"], (1, 1, 1), 0.4), 0.6 * (1 - ba / 0.45)); ctx.set_line_width((3 + 10 * (1 - ba / 0.45)) * zoom)
        ctx.new_path(); ctx.arc(sx, sy, (rh / zoom + BLR * ba / 0.45) * zoom, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    if h["fed"]:
        age = t - h["fed_t"]
        if age > 0.55:
            # one meal and it is done: the hole collapses with a flash and leaves a faint ember ring
            u = min(1.0, (age - 0.55) / 0.7)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            if u < 1.0:
                g = cairo.RadialGradient(sx, sy, 0, sx, sy, rh * (2.5 + 5 * u))
                g.add_color_stop_rgba(0, 1, 1, 1, 0.8 * (1 - u)); g.add_color_stop_rgba(0.4, *h["fcol"], 0.35 * (1 - u)); g.add_color_stop_rgba(1, *h["fcol"], 0)
                ctx.set_source(g); ctx.arc(sx, sy, rh * (2.5 + 5 * u), 0, 2 * math.pi); ctx.fill()
                ctx.set_source_rgba(*neon.mix(h["fcol"], (1, 1, 1), 0.5), 0.7 * (1 - u)); ctx.set_line_width((2 + 6 * (1 - u)) * zoom)
                ctx.new_path(); ctx.arc(sx, sy, rh * (1 + 6 * u), 0, 2 * math.pi); ctx.stroke()
            ctx.set_source_rgba(*h["fcol"], 0.22); ctx.set_line_width(2 * zoom)
            ctx.new_path(); ctx.arc(sx, sy, rh * 0.5, 0, 2 * math.pi); ctx.stroke()
            ctx.restore()
            if u >= 1.0:
                return
            rh *= (1 - u) ** 2
            if rh < 0.5:
                return
    heat = min(1.0, (h["q"] - 0.6) / 0.9)
    col = neon.mix(neon.mix(DISK, DISK_HOT, 0.35 * heat), h["fcol"], 0.7 * fl)
    ph = h["ph"] + t * (2.6 + 1.5 * heat)
    # gravity well: faint rings sliding inwards (shows the pull)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for m in range(3):
        u = ((t * 0.55 + m / 3.0) % 1.0)
        R = rh * (2.2 + 7.0 * (1 - u))
        ctx.set_source_rgba(*neon.mix(col, (0.6, 0.7, 1.0), 0.5), 0.10 * u * (1 - u) * 4 * (0.6 + 0.4 * heat))
        ctx.set_line_width(2.0 * zoom); ctx.new_path(); ctx.arc(sx, sy, R, 0, 2 * math.pi); ctx.stroke()
    # halo
    g = cairo.RadialGradient(sx, sy, rh * 0.8, sx, sy, rh * 6.5)
    g.add_color_stop_rgba(0, *col, 0.22 + 0.25 * fl); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(sx, sy, rh * 6.5, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    Rd = rh * 2.3
    disk_arc(sx, sy, Rd, 0.32, math.pi, 2 * math.pi, col, 1.0 + fl, ph)        # back half (above)
    # the horizon: pure black, rimmed by a thin photon ring
    ctx.save(); ctx.set_source_rgba(0, 0, 0, 1); ctx.arc(sx, sy, rh, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for w, a in [(10, 0.12), (5, 0.3), (2, 0.9)]:
        ctx.set_source_rgba(*neon.mix(col, (1, 1, 1), 0.55), a * (1 + fl)); ctx.set_line_width(w * zoom)
        ctx.new_path(); ctx.arc(sx, sy, rh * 1.08, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()
    disk_arc(sx, sy, Rd, 0.32, 0, math.pi, col, 1.0 + fl, ph)                  # front half (below, over the horizon)


def draw_falling():
    for f in falling_in:
        age = t - f["t0"]
        if age > 0.55:
            continue
        h = HOLES[f["h"]]
        u = age / 0.55
        r = f["r0"] * (1 - u) ** 1.5
        a = f["a0"] + 9.0 * u * u
        x, y = h["x"] + r * math.cos(a), h["y"] + r * math.sin(a)
        # spaghettified streak along the spiral
        pts = []
        for m in range(8):
            uu = max(0.0, u - m * 0.025)
            rr = f["r0"] * (1 - uu) ** 1.5
            aa = f["a0"] + 9.0 * uu * uu
            pts.append(S(h["x"] + rr * math.cos(aa), h["y"] + rr * math.sin(aa)))
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w, al in [(MR * 1.6, 0.15), (MR * 0.8, 0.35), (MR * 0.3, 0.8)]:
            ctx.set_source_rgba(*f["c"], al * (1 - u * 0.5)); ctx.set_line_width(w * zoom * (1 - 0.7 * u))
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.stroke()
        ctx.restore()
        sp = sprites(MR * zoom * (1 - 0.8 * u))
        sp.draw(ctx, [S(x, y)], [list(COLS).index(f["c"])])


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


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = COLS[colour[winner]] if payoff_t is not None else neon.mix(SEC_COLS[int(np.clip(pr * 7.99, 0, 7))], DISK, 0.2 * pr)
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
    ctx.restore()
    shake = 0.0
    for et, kind, data in events[-40:]:
        if kind == "out" and 0.5 < t - et < 0.8:
            shake = max(shake, 6 * (1 - (t - et - 0.5) / 0.3))
    if payoff_t is not None:
        shake = max(shake, 10 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(-120, ytop)), S(x, min(COURSE_END, ybot))], (0.4, 0.7, 1.0), 0.45, 3.0)
    for k in range(NH):
        draw_hole(k)
    for k, (x0, y0, x1, y1, s_) in enumerate(SEG):
        if not seg_on[k] or not (view_y(y0) or view_y(y1)):
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 7.0 if k == END_WALL else 5.5)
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
            ctx.set_source_rgba(*COLS[colour[i]], 0.38 * a); ctx.set_line_width(MR * zoom * 1.3 * a)
            ctx.move_to(*pts[k - 1]); ctx.line_to(*pts[k]); ctx.stroke()
    ctx.restore()
    # danger ring on marbles inside a strong pull (pull > half of g)
    for i in range(NM):
        if not alive[i] or winner is not None:
            continue
        dz = float(np.clip((pull_now_draw[i] - 0.45) / 0.45, 0, 1))
        if dz > 0.02:
            sx, sy = S(*p[i])
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            for w, a in [(12, 0.12), (5, 0.35), (2, 0.9)]:
                ctx.set_source_rgba(*DANGER, a * dz); ctx.set_line_width(w * zoom)
                ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.55 + 0.15 * math.sin(t * 22)), 0, 2 * math.pi); ctx.stroke()
            ctx.restore()
    spr = sprites(MR * zoom)
    pts, cis = [], []
    for i in range(NM):
        if not alive[i]:
            continue
        sx, sy = S(*p[i])
        if -60 < sy < H + 60:
            pts.append((sx, sy)); cis.append(colour[i])
    spr.draw(ctx, pts, cis)
    draw_falling()
    if winner is not None:
        sx, sy = S(*p[winner])
        k = 0.5 + 0.5 * math.sin(t * 8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*COLS[colour[winner]], 0.35 + 0.25 * k); ctx.set_line_width(4)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.3 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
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
    # race order dots (top) on a dark glass band
    ctx.save()
    ctx.new_path()
    x0b, x1b, y0b, y1b, rb = 150, 930, 76, 160, 42
    ctx.arc(x0b + rb, y0b + rb, rb, math.pi / 2, 3 * math.pi / 2); ctx.arc(x1b - rb, y0b + rb, rb, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(0.005, 0.015, 0.03, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(0.45, 0.75, 1.0, 0.25); ctx.set_line_width(2); ctx.stroke()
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
pull_now_draw = np.zeros(NM)
slow_t = np.zeros(NM)
while True:
    pmax = np.zeros(NM)
    for _ in range(SUB):
        physics_step(dt)
        pmax = np.maximum(pmax, pull_now)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    pull_now_draw = pull_now_draw * 0.8 + pmax * 0.2
    bump_flash *= 0.85
    peg_flash *= 0.85
    for h in HOLES:
        h["flash"] *= 0.93
    for i in range(NM):
        trail[i].append((float(p[i, 0]), float(p[i, 1])))
        if len(trail[i]) > 14:
            trail[i].pop(0)
        # stall detector (a marble parked in a hole's well would freeze the race)
        if alive[i] and math.hypot(*v[i]) < 40:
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
    if t < 1.0:
        ct = min(ct, 560)
    cam_y += (ct - cam_y) * 0.08
    zoom += (zt - zoom) * 0.04
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if os.environ.get("DEBUG") and frame % 120 == 0:
        print(round(t), [(int(x), int(y)) for x, y in p], list(alive.astype(int)))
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
    if winner is None and alive.sum() >= 2 and all(((p[i, 0] >= FINISH_X) if FLTR else (p[i, 0] <= FINISH_X)) and p[i, 1] > FINISH_Y - 200 for i in range(NM) if alive[i]):
        print("arrive", round(t, 2))
        break
    if SIM_ONLY and stuck_flag and "ALLOWSTUCK" not in os.environ:
        print("stuck", stuck_flag, round(t, 1))
        break
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [round(e[0], 1) for e in events if e[1] == "out"]
print("seed", SEED, "outs", outs, "by", eaten_by)
print("finish", finish_t and round(finish_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "winner colour", winner is not None and int(colour[winner]), "alive", int(alive.sum()),
      "holes", NH, "course end", int(COURSE_END), "stuck", stuck_flag)
print("music", song.recipe_str())
if "DIAG" in os.environ:
    for k in range(NH):
        print(k, HOLES[k]["sec"], round(HOLES[k]["q"], 2), "rc", int(130 * math.sqrt(HOLES[k]["q"])), sorted(MIND[k].astype(int)))

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
