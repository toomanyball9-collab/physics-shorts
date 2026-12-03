"""2026-12-04 08:00 — marble-race (variation): "Boulder Run"
8 neon marbles race down a tall neon course; a giant molten BOULDER is released one bar later from above the start
and rolls down the same course. Rule: if the boulder catches you, you're crushed (OUT).
Why it catches up (all visible physics): it is heavy, so it SMASHES straight through the pegs, bumpers and spinning
bars that the small marbles have to bounce around (every smash costs it a little speed), and it rolls a bit faster
on the open ramps. Stragglers get picked off one by one; the finish is a one-marble SAFE POCKET in the last ramp:
the first marble to drop into it sits below the road, the boulder is too big to reach into the hole and rolls
over it, smashes into the end wall and shatters. On the next bar the course floods in the winner's colour; the
tail crossfades back to the opening.
Course (new arena): ice-blue -> periwinkle -> lilac -> teal tubes; bumper field, peg forest, long spinner,
staircase, bumper diamond, twin spinners, peg funnel, final ramp with the pocket.
Sound: marble bounces on ramps / pegs / bumpers / spinners = music (song.note); boulder landing = thump; boulder
smashing an obstacle = shatter (light); marble crushed = pop; start / release = whoosh; marble-marble = light tick;
winner dropping into the pocket = chime; boulder hitting the end wall = shatter + thump.

usage: python3 concepts/2026-12-04_am_boulder_run.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
G = float(os.environ.get("GRAV", "1800"))
VT = float(os.environ.get("VT", "900"))
DRAG = G / VT ** 2
MR = 24.0
BRAD = float(os.environ.get("BRAD", "58"))
XL, XR = 70.0, 1010.0
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120505, avoid=all posted recipes up to 12-03 pm space) -> chiptune 115 D minor square
song = music.random_song(int(os.environ.get("MBASE", "2026120505")), avoid=[
    dict(genre="tropical", key="A", mode="mixolydian", lead="pluck"),
    dict(genre="cinematic", key="D#", mode="harmonic_minor", lead="bell"),
    dict(genre="waltz", key="F#", mode="major", lead="harp"),
    dict(genre="jazzhop", key="G#", mode="major", lead="ep"),
    dict(genre="synthwave", key="C#", mode="dorian", lead="saw"),
    dict(genre="trance_lite", key="C", mode="minor", lead="pluck"),
    dict(genre="bossa", key="F", mode="dorian", lead="harp"),
    dict(genre="space", key="C", mode="minor", lead="glass")])
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.010, 0.025, 0.060), (0.0, 0.004, 0.018)), "ring": (0.6, 0.85, 1.0), "balls": COLS,
       "accent": (0.9, 0.97, 1.0)}
# course tubes: ice-blue -> periwinkle -> lilac -> teal (cool, so the molten boulder pops)
SEC_COLS = [(0.45, 0.85, 1.0), (0.50, 0.70, 1.0), (0.62, 0.62, 1.0), (0.76, 0.58, 1.0), (0.62, 0.70, 1.0),
            (0.40, 0.85, 0.95), (0.35, 0.95, 0.85), (0.55, 1.0, 0.85), (0.92, 0.97, 1.0)]
LAVA = [(1.0, 0.95, 0.75), (1.0, 0.62, 0.18), (1.0, 0.30, 0.10), (0.55, 0.08, 0.04)]
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.3", SPW2="1.7", DROP="140", BK="1.0", REL="1",
                                                     PITCH="150", GAP="190", BSMASH="0.93", BFR="0.99975").items()}
NR = [int(x) for x in os.environ.get("NR", "2,2,2,3,2,2,2,2").split(",")]
DROP = P["DROP"]
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
sec = 0


def seg(x0, y0, x1, y1, s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def ramp(y, left_to_right, drop):
    gap = P["GAP"]
    xa, xb = (XL, XR - gap) if left_to_right else (XR, XL + gap)
    seg(xa, y, xb, y + drop)
    return y + drop


def zig(y, n, start_ltr, drop=None):
    drop = DROP if drop is None else drop
    ltr = start_ltr
    yb = y
    for k in range(n):
        yb = ramp(y, ltr, drop)
        y = yb + P["PITCH"]
        ltr = not ltr
    return yb, ltr


START_Y = 230.0
START_SEG = seg(250, START_Y, 830, START_Y, 0)          # marbles' start shelf (opens at t = 0.35)
seg(250, 40, 250, START_Y, 0); seg(830, 40, 830, START_Y, 0)
BOULDER_Y = START_Y - 150
B_SHELF = seg(450, BOULDER_Y, 630, BOULDER_Y, 0)          # boulder cradle above the start (opens one bar later)
seg(450, -120, 450, BOULDER_Y, 0); seg(630, -120, 630, BOULDER_Y, 0)
# A: steep funnel -> ramps
seg(XL, 340, 420, 450); seg(XR, 340, 660, 450)
y, ltr = zig(590, NR[0], True, drop=170)
# B: bumper field
sec = 1
y0 = y + 250
for r_, row in enumerate([[230, 540, 850], [385, 695], [230, 540, 850]]):
    for x in row:
        BUMP.append((float(x), y0 + r_ * 135, 34, sec))
y, ltr = zig(y0 + 2 * 135 + 170, NR[1], ltr)
# C: peg forest
sec = 2
y0 = y + 240
for row in range(6):
    for x in np.arange(160 if row % 2 == 0 else 225, 960, 130):
        PEGS.append((float(x), y0 + row * 92, 11, sec))
y, ltr = zig(y0 + 5 * 92 + 160, NR[2], ltr)
# D: one long spinning bar
sec = 3
cy = y + 340
SPIN.append((540, cy, 290, P["SPW"], 0.3, sec))
seg(XL, y + 130, 250, y + 210); seg(XR, y + 130, 830, y + 210)
y, ltr = zig(cy + 340, NR[3], ltr)
# E: staircase
sec = 4
ys = y + 210
if ltr:
    xs_ = np.linspace(XL + 30, XR - 120, 7)
else:
    xs_ = np.linspace(XR - 30, XL + 120, 7)
for k in range(6):
    x0, x1 = xs_[k], xs_[k + 1]
    seg(x0, ys + k * 80, x1 + (10 if not ltr else -10), ys + k * 80 + 14)
y, ltr = zig(ys + 6 * 80 + 120, NR[4], not ltr)
# F: bumper diamond + pegs
sec = 5
y0 = y + 230
for r_, row in enumerate([[540], [370, 710], [200, 540, 880], [370, 710], [540]]):
    for x in row:
        BUMP.append((float(x), y0 + r_ * 115, 30, sec))
for x in (200, 880):
    PEGS.append((float(x), y0 + 2 * 115 - 160, 11, sec)); PEGS.append((float(x), y0 + 2 * 115 + 160, 11, sec))
y, ltr = zig(y0 + 4 * 115 + 170, NR[5], ltr)
# G: twin spinners
sec = 6
cy = y + 330
SPIN.append((310, cy, 195, P["SPW2"], 0.0, sec))
SPIN.append((770, cy, 195, -P["SPW2"], 1.3, sec))
y, ltr = zig(cy + 310, NR[6], ltr)
# H: peg funnel -> final ramp with the safe pocket and the end wall
sec = 7
y0 = y + 210
seg(XL, y + 70, 330, y + 160); seg(XR, y + 70, 750, y + 160)
for row in range(5):
    n = 6 - row
    for kx in range(n):
        x = 540 + (kx - (n - 1) / 2) * 120
        PEGS.append((float(x), y0 + row * 95, 12, sec))
if NR[7] > 1:
    y, ltr = zig(y0 + 4 * 95 + 170, NR[7] - 1, True)
    fy_a, FLTR = y + P["PITCH"], ltr
else:
    fy_a, FLTR = y0 + 4 * 95 + 170, True
# final ramp: full width, ending at the end wall
sec = 8
if FLTR:
    fxa, fxb = XL, XR
else:
    fxa, fxb = XR, XL
fya, fyb = fy_a, fy_a + 120
HOLE = 2 * MR + 8
POCKET_X = (XR - 150 - HOLE / 2) if FLTR else (XL + 150 + HOLE / 2)
h0, h1 = POCKET_X - HOLE / 2, POCKET_X + HOLE / 2
POCKET_DEPTH = 2 * MR + 14
if FLTR:
    seg(fxa, fya, h0, ramp_y(fxa, fya, fxb, fyb, h0))
    seg(h1, ramp_y(fxa, fya, fxb, fyb, h1), fxb, fyb)
else:
    seg(fxa, fya, h1, ramp_y(fxa, fya, fxb, fyb, h1))
    seg(h0, ramp_y(fxa, fya, fxb, fyb, h0), fxb, fyb)
ylo = max(ramp_y(fxa, fya, fxb, fyb, h0), ramp_y(fxa, fya, fxb, fyb, h1))
POCKET_FLOOR = ylo + POCKET_DEPTH - 6
PK = [seg(h0, ramp_y(fxa, fya, fxb, fyb, h0), h0, POCKET_FLOOR), seg(h1, ramp_y(fxa, fya, fxb, fyb, h1), h1, POCKET_FLOOR),
      seg(h0, POCKET_FLOOR, h1, POCKET_FLOOR)]
HATCH = seg(h0, ramp_y(fxa, fya, fxb, fyb, h0), h1, ramp_y(fxa, fya, fxb, fyb, h1))
END_X = fxb
END_WALL = seg(END_X, fyb - 260, END_X, fyb + 4)
FINISH_Y = ramp_y(fxa, fya, fxb, fyb, POCKET_X)
COURSE_END = fyb + 260
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
seg_on = np.ones(len(SEG), bool)
seg_on[HATCH] = False
hatch_t = None
BUMPA = np.array([[b[0], b[1]] for b in BUMP]); BUMPR = np.array([b[2] for b in BUMP])
PEGA = np.array([[q[0], q[1]] for q in PEGS]); PEGR = np.array([q[2] for q in PEGS])
bump_on = np.ones(len(BUMP), bool); peg_on = np.ones(len(PEGS), bool); spin_on = np.ones(len(SPIN), bool)
spin_broke_t = np.zeros(len(SPIN))
bump_flash = np.zeros(len(BUMP))
peg_flash = np.zeros(len(PEGS))

# ---------------- marbles + boulder ----------------
NM = 8
order0 = rng.permutation(NM)
p = np.array([[290 + i * 71.4 + rng.uniform(-4, 4), START_Y - MR - 0.5] for i in range(NM)])
v = np.array([[rng.uniform(-15, 15), 0.0] for _ in range(NM)])
colour = order0.copy()
alive = np.ones(NM, bool)
safe = np.zeros(NM, bool)
out_t = np.full(NM, -1.0)
hit_cool = np.zeros(NM) - 9
trail = [[] for _ in range(NM)]
bp = np.array([540.0, BOULDER_Y - BRAD - 0.5])
bv = np.array([0.0, 0.0])
b_ang = 0.0
b_cool = -9.0
b_alive = True
b_trail = []
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
t = 0.0
events, sparks, shards, build_keys = [], [], [], []
winner = None
finish_t = None
impact_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 560.0, 0.8
started = False
released = False
REL_T = song.chord_len * P["REL"]


def race_order():
    key = []
    for i in range(NM):
        if i == winner:
            key.append((0, 0, i))
        elif alive[i]:
            key.append((1, -p[i, 1] - (5000 if safe[i] else 0), i))
        else:
            key.append((2, -out_t[i], i))
    return [k[-1] for k in sorted(key)]


def leader():
    live = [i for i in range(NM) if alive[i]]
    return max(live, key=lambda i: p[i, 1]) if live else None


def progress():
    if payoff_t is not None:
        return 1.0
    n_out = NM - int(alive.sum())
    pos = np.clip((bp[1] - 300) / (FINISH_Y - 300), 0, 1)
    live = [i for i in range(NM) if alive[i] and not safe[i]]
    gap = min((p[i, 1] - bp[1] for i in live), default=1500)
    close = float(np.clip(1 - gap / 1200, 0, 1))
    return float(np.clip(0.45 * pos + 0.35 * n_out / (NM - 1) + 0.15 * close + 0.05 * min(1, t / 5), 0, 1))


def smash(x, y, c, n=10, big=False):
    for _ in range(n):
        a = fx_rng.uniform(0, 2 * math.pi)
        sp = fx_rng.uniform(80, 360) * (1.6 if big else 1)
        shards.append(dict(x=x, y=y, vx=sp * math.cos(a) + bv[0] * 0.4, vy=sp * math.sin(a) - 120 + bv[1] * 0.3,
                           a=fx_rng.uniform(0, 6.28), va=fx_rng.uniform(-9, 9), L=fx_rng.uniform(8, 20) * (2 if big else 1),
                           th=5 if not big else 9, c=c, t0=t))


def crush(i):
    alive[i] = False
    out_t[i] = t
    song.sfx(t, "pop", float((p[i, 0] - 540) / 470), 1.0)
    events.append((t, "out", (i,)))
    c = COLS[colour[i]]
    smash(p[i, 0], p[i, 1], c, 14)
    for _ in range(22):
        sparks.append([p[i, 0] + fx_rng.normal(0, 18), p[i, 1] + fx_rng.normal(0, 18), fx_rng.uniform(6, 16), t, c])


def boulder_step(dt):
    global b_ang, b_cool, impact_t
    if not b_alive:
        return
    if not released:
        return
    bv[1] += G * dt
    sp = math.hypot(*bv)
    dragb = G / (VT * P["BK"]) ** 2
    bv[:] -= bv * dragb * sp * dt
    bp[:] += bv * dt
    near = seg_on & (np.minimum(SEGA[:, 1], SEGB[:, 1]) < bp[1] + BRAD + 40) & (np.maximum(SEGA[:, 1], SEGB[:, 1]) > bp[1] - BRAD - 40)
    for k in np.where(near)[0]:
        if k in PK:
            continue          # the pocket walls sit below the road: the boulder can't reach into the hole
        a, b = SEGA[k], SEGB[k]
        ab = b - a
        L2 = np.dot(ab, ab)
        u = np.clip(np.dot(bp - a, ab) / L2, 0, 1)
        q = a + ab * u
        d = bp - q
        dist = math.hypot(*d)
        if 1e-6 < dist < BRAD:
            nrm = d / dist
            bp[:] = q + nrm * BRAD
            vn = np.dot(bv, nrm)
            if vn < 0:
                vt = bv - vn * nrm
                bv[:] = vt * P["BFR"] - 0.18 * vn * nrm
                if k == END_WALL and impact_t is None:
                    impact_t = t
                    return
                if -vn > 260 and t - b_cool > 0.18:
                    b_cool = t
                    song.sfx(t, "thump", float((bp[0] - 540) / 470), min(1.0, 0.45 + -vn / 1600))
                    events.append((t, "bland", (float(q[0]), float(q[1]))))
    # smash obstacles
    if len(PEGS):
        d = PEGA - bp
        for k in np.where(peg_on & (np.hypot(d[:, 0], d[:, 1]) < PEGR + BRAD))[0]:
            peg_on[k] = False
            bv[:] *= P["BSMASH"] ** 0.5
            smash(PEGA[k, 0], PEGA[k, 1], SEC_COLS[PEGS[k][3]], 6)
            song.sfx(t, "shatter", float((PEGA[k, 0] - 540) / 470), 0.22)
    if len(BUMP):
        d = BUMPA - bp
        for k in np.where(bump_on & (np.hypot(d[:, 0], d[:, 1]) < BUMPR + BRAD))[0]:
            bump_on[k] = False
            bv[:] *= P["BSMASH"]
            smash(BUMPA[k, 0], BUMPA[k, 1], SEC_COLS[BUMP[k][3]], 14)
            song.sfx(t, "shatter", float((BUMPA[k, 0] - 540) / 470), 0.4)
    for k in range(len(SPIN)):
        if not spin_on[k]:
            continue
        cx, cy, half, om, ph, s_ = SPIN[k]
        aa = ph + om * t
        A = np.array([cx - half * math.cos(aa), cy - half * math.sin(aa)])
        Bp = np.array([cx + half * math.cos(aa), cy + half * math.sin(aa)])
        ab = Bp - A
        u = np.clip(np.dot(bp - A, ab) / np.dot(ab, ab), 0, 1)
        if math.hypot(*(bp - (A + ab * u))) < BRAD + 6:
            spin_on[k] = False
            spin_broke_t[k] = t
            bv[:] *= P["BSMASH"] ** 1.5
            for f in np.linspace(0.05, 0.95, 7):
                q = A + ab * f
                shards.append(dict(x=q[0], y=q[1], vx=fx_rng.uniform(-260, 260) + bv[0] * 0.3, vy=fx_rng.uniform(-300, 60),
                                   a=aa, va=fx_rng.uniform(-8, 8), L=half * 2 / 7 * 0.9, th=7, c=SEC_COLS[s_], t0=t))
            song.sfx(t, "shatter", float((cx - 540) / 470), 0.6)
    if bp[0] < XL + BRAD:
        bp[0] = XL + BRAD; bv[0] = abs(bv[0]) * 0.3
    if bp[0] > XR - BRAD:
        bp[0] = XR - BRAD; bv[0] = -abs(bv[0]) * 0.3
    b_ang += (bv[0] / BRAD) * dt
    # crush
    for i in range(NM):
        if alive[i] and not safe[i] and math.hypot(*(p[i] - bp)) < BRAD + MR - 3:
            crush(i)


def physics_step(dt):
    global started, released, payoff_pending, winner, finish_t, hatch_t
    if not started and t >= 0.35:
        started = True
        seg_on[START_SEG] = False
        song.sfx(t, "whoosh", 0.0, 0.6)
        events.append((t, "start", 0))
    if not released and t >= REL_T:
        released = True
        seg_on[B_SHELF] = False
        song.sfx(t, "whoosh", 0.0, 0.9)
        events.append((t, "release", 0))
    v[:, 1] += G * dt
    spd = np.hypot(v[:, 0], v[:, 1])
    v[:] -= v * (DRAG * spd * dt)[:, None]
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
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.99985 - 0.32 * vn * nrm
                    if k in PK:
                        if not safe[i] and k == PK[2]:
                            safe[i] = True
                            if winner is None:
                                hatch_t = t
                                seg_on[HATCH] = True        # landing on the floor springs the glass hatch shut
                                winner = i
                                finish_t = t
                                song.sfx(t, "chime", 0.0, 1.0)
                                events.append((t, "finish", (i,)))
                                for _ in range(50):
                                    sparks.append([POCKET_X + fx_rng.normal(0, 30), FINISH_Y - fx_rng.uniform(0, 150), fx_rng.uniform(8, 18), t, COLS[colour[i]]])
                        continue
                    if -vn > 170 and t - hit_cool[i] > 0.09:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
        if len(BUMP):
            d = p[i] - BUMPA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(bump_on & (dist < BUMPR + MR))[0]:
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
            for k in np.where(peg_on & (dist < PEGR + MR))[0]:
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
            if not spin_on[k]:
                continue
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
    boulder_step(dt)
    live = [j for j in range(NM) if alive[j]]
    if winner is None and len(live) == 1 and finish_t is None:
        pass        # the last one still has to reach the pocket
    for s in shards:
        s["vy"] += G * 0.8 * dt
        s["x"] += s["vx"] * dt; s["y"] += s["vy"] * dt; s["a"] += s["va"] * dt


def do_impact():
    global b_alive, payoff_pending
    b_alive = False
    song.sfx(t, "shatter", float((bp[0] - 540) / 470), 1.0)
    song.sfx(t, "thump", float((bp[0] - 540) / 470), 1.0)
    for k in range(4):
        smash(bp[0] - 20, bp[1], LAVA[k], 12, big=True)
    for _ in range(60):
        a = fx_rng.uniform(0, 2 * math.pi)
        rr = fx_rng.uniform(0, 120)
        sparks.append([bp[0] + rr * math.cos(a), bp[1] + rr * math.sin(a), fx_rng.uniform(8, 20), t, LAVA[int(fx_rng.integers(3))]])
    events.append((t, "impact", 0))
    if winner is not None:
        payoff_pending = song.next_bar(t + 0.25)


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
    q = max(5, int(round(rpx)))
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


def view_y(y):
    return abs(y - cam_y) * zoom < H * 0.62


def draw_boulder():
    if not b_alive and impact_t is not None:
        return
    sx, sy = S(*bp)
    R = BRAD * zoom
    heat = progress()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(sx, sy, R * 0.6, sx, sy, R * 2.6)
    g.add_color_stop_rgba(0, *LAVA[1], 0.35 + 0.15 * heat); g.add_color_stop_rgba(0.5, *LAVA[2], 0.12); g.add_color_stop_rgba(1, *LAVA[2], 0)
    ctx.set_source(g); ctx.arc(sx, sy, R * 2.6, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # glowing motion streak
    if len(b_trail) > 3:
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        pts = [S(x, y) for x, y in b_trail]
        n = len(pts)
        for k in range(1, n):
            a = (k / n) ** 1.8
            ctx.set_source_rgba(*LAVA[2], 0.22 * a); ctx.set_line_width(R * 1.6 * a)
            ctx.move_to(*pts[k - 1]); ctx.line_to(*pts[k]); ctx.stroke()
        ctx.restore()
    # body: dark molten rock with hot rim
    g = cairo.RadialGradient(sx - R * 0.3, sy - R * 0.35, R * 0.05, sx, sy, R)
    g.add_color_stop_rgb(0, 0.95, 0.45, 0.18); g.add_color_stop_rgb(0.45, 0.55, 0.12, 0.05); g.add_color_stop_rgb(1, 0.22, 0.03, 0.02)
    ctx.save(); ctx.set_source(g); ctx.arc(sx, sy, R, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # rotating glowing lava spots show it rolling
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for k, (rr, a0, sz) in enumerate(((0.55, 0.0, 0.20), (0.5, 2.2, 0.15), (0.62, 4.1, 0.17), (0.2, 1.1, 0.12))):
        a = b_ang + a0
        x, y = sx + R * rr * math.cos(a), sy + R * rr * math.sin(a)
        g = cairo.RadialGradient(x, y, 0, x, y, R * sz * 1.8)
        g.add_color_stop_rgba(0, *LAVA[0], 0.95); g.add_color_stop_rgba(0.4, *LAVA[1], 0.6); g.add_color_stop_rgba(1, *LAVA[2], 0)
        ctx.set_source(g); ctx.arc(x, y, R * sz * 1.8, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for w, a in [(16, 0.12), (7, 0.3)]:
        ctx.set_source_rgba(*LAVA[1], a); ctx.set_line_width(w * zoom); ctx.new_path(); ctx.arc(sx, sy, R, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_source_rgba(1.0, 0.75, 0.45, 0.9); ctx.set_line_width(max(1.5, 2.5 * zoom))
    ctx.new_path(); ctx.arc(sx, sy, R - 1, 0, 2 * math.pi); ctx.stroke()
    ctx.set_source_rgba(1, 0.95, 0.85, 0.55); ctx.arc(sx - R * 0.38, sy - R * 0.42, R * 0.13, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = COLS[colour[winner]] if payoff_t is not None else neon.mix(SEC_COLS[int(np.clip(pr * 7.99, 0, 7))], LAVA[2], 0.35 * pr)
    rg = cairo.RadialGradient(540, H * 0.5, 0, 540, H * 0.5, 1100)
    ga = 0.04 + 0.10 * pr + 0.02 * math.sin(t * 2.0)
    if payoff_t is not None:
        ga = 0.18 * math.exp(-(t - payoff_t) * 0.8) + 0.06
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        sy = H * 0.47 + (y - cam_y * 0.45) * 0.6
        sy = sy % (H + 200) - 100
        ctx.set_source_rgba(0.8, 0.9, 1.0, a); ctx.arc(x, sy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    for et, kind, data in events[-40:]:
        if kind == "bland" and t - et < 0.25:
            shake = max(shake, 5 * (1 - (t - et) / 0.25))
        if kind == "release" and t - et < 0.3:
            shake = max(shake, 4 * (1 - (t - et) / 0.3))
    if impact_t is not None:
        shake = max(shake, 18 * math.exp(-(t - impact_t) * 4))
    if payoff_t is not None:
        shake = max(shake, 10 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(-120, ytop)), S(x, min(COURSE_END, ybot))], (0.55, 0.75, 1.0), 0.45, 3.0)
    for k, (x0, y0, x1, y1, s_) in enumerate(SEG):
        if not seg_on[k] or not (view_y(y0) or view_y(y1)):
            continue
        if k == END_WALL:
            hot = 0.0 if impact_t is None else max(0.0, 1 - (t - impact_t) / 0.8)
            tube([S(x0, y0), S(x1, y1)], neon.mix(sec_col(s_), LAVA[1], hot), 1.0, 7.0, 1.0 + 2 * hot)
            continue
        if k in PK:
            tube([S(x0, y0), S(x1, y1)], neon.mix(sec_col(s_), (1.0, 0.95, 0.6), 0.5), 0.9, 4.0)
            continue
        if k == HATCH:
            fl = max(0.0, 1 - (t - hatch_t) / 0.6)
            tube([S(x0, y0), S(x1, y1)], neon.mix((0.85, 0.97, 1.0), (1, 1, 1), fl), 1.0, 6.0, 1.0 + 2 * fl)
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 5.5)
    # safe pocket marker: a soft golden glow + small flag posts
    if view_y(FINISH_Y):
        fc = COLS[colour[winner]] if winner is not None else (1.0, 0.92, 0.55)
        fl = 0.6 + 0.4 * math.sin(t * 6)
        sx, sy = S(POCKET_X, POCKET_FLOOR - MR)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, 90 * zoom)
        g.add_color_stop_rgba(0, *fc, 0.30 * fl + 0.1); g.add_color_stop_rgba(1, *fc, 0)
        ctx.set_source(g); ctx.arc(sx, sy, 90 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        for xx in (h0 - 4, h1 + 4):
            top = ramp_y(fxa, fya, fxb, fyb, xx)
            for ky in range(4):
                y0_ = top - 160 + ky * 34
                tube([S(xx, y0_ + 6), S(xx, y0_ + 22)], fc, 0.55 * fl + 0.25, 3.0)
    for k, (x, y, r_, s_) in enumerate(PEGS):
        if not peg_on[k] or not view_y(y):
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
        if not bump_on[k] or not view_y(y):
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
        if spin_on[k]:
            aa = ph + om * t
            tube([S(cx - half * math.cos(aa), cy - half * math.sin(aa)), S(cx + half * math.cos(aa), cy + half * math.sin(aa))], sec_col(s_), 1.0, 7.0, 1.3)
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9 if spin_on[k] else 0.35); ctx.arc(sx, sy, 7 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for et, kind, data in events[-60:]:
        if kind in ("hit", "spin") and 0 <= t - et < 0.3:
            a = 1 - (t - et) / 0.3
            x, y, c, _ = data
            sx, sy = S(x, y)
            g = cairo.RadialGradient(sx, sy, 0, sx, sy, 40 * zoom)
            g.add_color_stop_rgba(0, *COLS[c], 0.5 * a); g.add_color_stop_rgba(1, *COLS[c], 0)
            ctx.set_source(g); ctx.arc(sx, sy, 40 * zoom, 0, 2 * math.pi); ctx.fill()
        if kind == "bland" and 0 <= t - et < 0.4:
            a = 1 - (t - et) / 0.4
            x, y = data
            sx, sy = S(x, y)
            g = cairo.RadialGradient(sx, sy, 0, sx, sy, 110 * zoom)
            g.add_color_stop_rgba(0, *LAVA[1], 0.45 * a); g.add_color_stop_rgba(1, *LAVA[2], 0)
            ctx.set_source(g); ctx.arc(sx, sy, 110 * zoom, 0, 2 * math.pi); ctx.fill()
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
    spr = sprites(MR * zoom)
    pts, cis = [], []
    for i in range(NM):
        if not alive[i]:
            continue
        sx, sy = S(*p[i])
        if -60 < sy < H + 60:
            pts.append((sx, sy)); cis.append(colour[i])
    spr.draw(ctx, pts, cis)
    draw_boulder()
    # danger ring on the marble the boulder is closest to
    live = [i for i in range(NM) if alive[i] and not safe[i]]
    if live and b_alive and released:
        i = min(live, key=lambda j: math.hypot(*(p[j] - bp)))
        dd = math.hypot(*(p[i] - bp)) - BRAD - MR
        if dd < 260:
            k = 1 - dd / 260
            sx, sy = S(*p[i])
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(1.0, 0.35, 0.2, 0.25 + 0.55 * k * (0.6 + 0.4 * math.sin(t * 18))); ctx.set_line_width(3)
            ctx.new_path(); ctx.arc(sx, sy, MR * zoom * 1.55, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    if winner is not None:
        sx, sy = S(*p[winner])
        k = 0.5 + 0.5 * math.sin(t * 8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*COLS[colour[winner]], 0.35 + 0.25 * k); ctx.set_line_width(4)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.3 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    keep = []
    for s in shards:
        age = t - s["t0"]
        if age > 1.4:
            continue
        keep.append(s)
        a = max(0.0, 1 - age / 1.4)
        x, y = S(s["x"], s["y"])
        dx, dy = math.cos(s["a"]) * s["L"] / 2 * zoom, math.sin(s["a"]) * s["L"] / 2 * zoom
        for w_, al in ((s["th"] + 12, 0.12), (s["th"] + 3, 0.35), (3, 0.9)):
            ctx.set_source_rgba(*neon.mix(s["c"], (1, 1, 1), 0.3 if al > 0.5 else 0), al * a)
            ctx.set_line_width(w_ * zoom)
            ctx.move_to(x - dx, y - dy); ctx.line_to(x + dx, y + dy); ctx.stroke()
    shards[:] = keep
    ctx.restore()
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
    ctx.set_source_rgba(0.005, 0.015, 0.04, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(0.6, 0.85, 1.0, 0.25); ctx.set_line_width(2); ctx.stroke()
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
    if impact_t is not None and t - impact_t < 0.25:
        ctx.set_source_rgba(1.0, 0.8, 0.6, 0.35 * (1 - (t - impact_t) / 0.25)); ctx.paint()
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
while True:
    for _ in range(SUB):
        physics_step(dt)
        if impact_t is not None and b_alive:
            do_impact()
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    bump_flash *= 0.85
    peg_flash *= 0.85
    for i in range(NM):
        trail[i].append((float(p[i, 0]), float(p[i, 1])))
        if len(trail[i]) > 14:
            trail[i].pop(0)
    if b_alive and released:
        b_trail.append((float(bp[0]), float(bp[1])))
        if len(b_trail) > 10:
            b_trail.pop(0)
    # camera: frame the boulder and every marble still racing; after the finish: winner + boulder, then the winner
    ids = [i for i in range(NM) if alive[i]]
    ys = list(p[ids, 1])
    if b_alive:
        ys.append(bp[1] if released else START_Y)
    if impact_t is not None and winner is not None:
        ys = [p[winner, 1]]
    if not ys:
        ys = [bp[1]]
    lo, hi = min(ys), max(ys)
    zt = float(np.clip(1500 / (hi - lo + 800), 0.6, 0.95))
    if impact_t is not None:
        zt = 0.82
    ct = (lo + hi) / 2 + 40 / zt
    if t < 1.0:
        ct = min(ct, 560)
    cam_y += (ct - cam_y) * 0.08
    zoom += (zt - zoom) * 0.04
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if os.environ.get("DEBUG") and frame % 120 == 0:
        print(round(t), "boulder", (int(bp[0]), int(bp[1])), [(int(x), int(y)) for x, y in p], list(alive.astype(int)))
    if not SIM_ONLY:
        draw(); surf.flush()
        if first is None:
            first = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(first); c2.set_source_surface(surf, 0, 0); c2.paint()
        ff.stdin.write(bytes(surf.get_data()))
    frame += 1
    if payoff_t is not None and t >= payoff_t + TAIL:
        break
    if impact_t is not None and winner is None and t > impact_t + 2:
        break
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [round(e[0], 1) for e in events if e[1] == "out"]
print("seed", SEED, "outs", outs)
print("finish", finish_t and round(finish_t, 2), "impact", impact_t and round(impact_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "winner colour", winner is not None and int(colour[winner]), "alive", int(alive.sum()),
      "safe", int(safe.sum()), "smashed pegs", int((~peg_on).sum()), "bumpers", int((~bump_on).sum()), "spinners", int((~spin_on).sum()))
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
