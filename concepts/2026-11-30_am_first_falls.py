"""2026-11-30 08:00 — marble-race (variation): "Don't Be First"
8 neon marbles race down a tall neon course; the camera follows the pack downward.
Rule (inverted race): every section ends with a THIN GLASS HATCH on the ramp, sitting over a marble-sized pocket.
The FIRST marble to roll onto a hatch breaks it and drops into the pocket: OUT (it turns grey) — and because the
pocket is exactly one marble deep, it plugs the hole flush, so every marble behind rolls straight over it.
Being in front is the danger: the current leader wears a pulsing red ring. 8 -> 7 -> ... -> 1, seven hatches.
At the last hatch the leader of the final two falls in and the other rolls over it to the finish ribbon;
on the next bar the whole course floods in the winner's colour; tail crossfades back to the opening.
Course (new arena vs Glass Bridges): funnel + neck, staircase, spinning cross, rolling hills, bumper chevrons,
peg triangle, twin three-arm stars. Race-order dots at the top (eliminated colours grey), counter = marbles left.
Sound: ramp/step/bumper/spinner bounces = music (song.note); hatch break = shatter; marble landing in its
pocket = thump; start = whoosh; marble-marble = light tick; winner crossing the ribbon = chime.

usage: python3 concepts/2026-11-30_am_first_falls.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
G = float(os.environ.get("GRAV", "1800"))
DRAG = G / float(os.environ.get("VT", "900")) ** 2
MR = 24.0
XL, XR = 70.0, 1010.0
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = "out_noaudio.mp4"
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026113004, avoid=all posted recipes up to 11-29 pm gamelan) -> tropical 103 A mixolydian pluck
MUSIC_SEED = int(os.environ.get("MSEED", "2026113004"))
RECENT = [dict(genre="space", bpm=88, key="G", mode="dorian", lead="glass"),
          dict(genre="citypop", bpm=102, key="E", mode="major", lead="ep"),
          dict(genre="tropical", bpm=112, key="A", mode="major", lead="marimba"),
          dict(genre="musicbox", bpm=95, key="E", mode="harmonic_minor", lead="celesta"),
          dict(genre="cinematic", bpm=78, key="A#", mode="minor", lead="harp"),
          dict(genre="waltz", bpm=93, key="D", mode="major", lead="ep"),
          dict(genre="synthwave", bpm=104, key="G#", mode="dorian", lead="saw"),
          dict(genre="gamelan", bpm=94, key="D#", mode="major", lead="bell"),
          dict(genre="lofi", bpm=74, key="F#", mode="major", lead="kalimba"),
          dict(genre="celtic", bpm=116, key="A#", mode="mixolydian", lead="flute"),
          dict(genre="jazzhop", bpm=89, key="C", mode="major", lead="harp"),
          dict(genre="trance_lite", bpm=123, key="F", mode="minor", lead="pluck"),
          dict(genre="bossa", bpm=96, key="G#", mode="major", lead="ep"),
          dict(genre="space", bpm=76, key="B", mode="lydian", lead="bell"),
          dict(genre="desert", bpm=104, key="F#", mode="phrygian_dominant", lead="flute"),
          dict(genre="chiptune", bpm=124, key="F#", mode="mixolydian", lead="square"),
          dict(genre="cinematic", bpm=84, key="C#", mode="harmonic_minor", lead="harp"),
          dict(genre="citypop", bpm=105, key="G#", mode="major", lead="ep"),
          dict(genre="japanese", bpm=90, key="F", mode="phrygian", lead="koto"),
          dict(genre="synthwave", bpm=106, key="G", mode="minor", lead="glass"),
          dict(genre="kpop_bright", bpm=117, key="E", mode="major", lead="pluck"),
          dict(genre="dreamwave", bpm=88, key="D#", mode="lydian", lead="celesta"),
          dict(genre="celtic", bpm=102, key="A#", mode="dorian", lead="harp"),
          dict(genre="gamelan", bpm=93, key="C", mode="phrygian", lead="marimba")]
song = music.random_song(MUSIC_SEED, avoid=RECENT)
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.01, 0.035, 0.05), (0.00, 0.01, 0.02)), "ring": (0.6, 1.0, 0.9), "balls": COLS,
       "accent": (1.0, 0.95, 0.85)}
# course tubes: aurora -> gold -> rose (warm/green, clearly different from Glass Bridges' blue/violet course)
SEC_COLS = [(0.30, 1.0, 0.72), (0.25, 0.88, 0.95), (0.85, 0.95, 0.40), (1.0, 0.78, 0.35), (1.0, 0.55, 0.42),
            (1.0, 0.45, 0.68), (0.75, 0.55, 1.0), (0.95, 0.95, 1.0)]
GLASS = (0.85, 1.0, 0.95)
HOT = (1.0, 0.22, 0.25)
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.5", SPW2="1.7", DROP="145", PF="0.36").items()}
DROP = P["DROP"]
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
POCKETS = []
sec = 0


def seg(x0, y0, x1, y1, s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def ramp(y, left_to_right, drop, gap=95, pocket=False):
    if left_to_right:
        xa, xb = XL, XR - gap
    else:
        xa, xb = XR, XL + gap
    ya, yb = y, y + drop
    if not pocket:
        seg(xa, ya, xb, yb)
        return yb
    hw = MR + 5.0
    xc = xa + (xb - xa) * P["PF"]
    h0, h1 = xc - hw, xc + hw
    y0, y1 = ramp_y(xa, ya, xb, yb, h0), ramp_y(xa, ya, xb, yb, h1)
    yc = ramp_y(xa, ya, xb, yb, xc)
    lo, hi = min(h0, h1), max(h0, h1)
    first_end = h0 if left_to_right else h1
    second_start = h1 if left_to_right else h0
    seg(xa, ya, first_end, ramp_y(xa, ya, xb, yb, first_end))
    pane = seg(first_end, ramp_y(xa, ya, xb, yb, first_end), second_start, ramp_y(xa, ya, xb, yb, second_start))
    seg(second_start, ramp_y(xa, ya, xb, yb, second_start), xb, yb)
    ybot = yc + 2 * MR - 2          # plug top sits 2-3 px above the road line: a tiny hump, never a dip
    w0 = seg(lo, ramp_y(xa, ya, xb, yb, lo), lo, ybot)
    w1 = seg(hi, ramp_y(xa, ya, xb, yb, hi), hi, ybot)
    w2 = seg(lo, ybot, hi, ybot)
    POCKETS.append(dict(pane=pane, walls=(w0, w1, w2), xc=xc, yc=yc, lo=lo, hi=hi, ybot=ybot,
                        plug=(xc, yc + MR - 3), ax=xa, ay=ya, bx=xb, by=yb, sec=sec, state=0,
                        t_break=None, who=None, dirx=1 if left_to_right else -1))
    return yb


def zig(y, n, start_ltr, drop=None, pocket_last=True, pitch_extra=100):
    drop = DROP if drop is None else drop
    ltr = start_ltr
    for k in range(n):
        last = k == n - 1
        yb = ramp(y, ltr, drop, pocket=(pocket_last and last))
        if not last:
            y = yb + pitch_extra
        ltr = not ltr
    return yb


START_Y = 220.0
START_SEG = seg(250, START_Y, 830, START_Y, 0)          # start shelf (opens at t = 0.35)
seg(250, 60, 250, START_Y, 0); seg(830, 60, 830, START_Y, 0)
# A: funnel into a neck, then ramps -> hatch 1
NECK = 2 * MR + 10
seg(XL, 330, 540 - NECK, 560); seg(XR, 330, 540 + NECK, 560)
seg(540 - NECK, 560, 540 - NECK, 610); seg(540 + NECK, 560, 540 + NECK, 610)
y = zig(720, 2, True)
# B: staircase (marbles hop down 6 steps) -> hatch 2
sec = 1
ys = y + 200
xs = np.linspace(XL + 30, XR - 120, 7)
for k in range(6):
    x0, x1 = xs[k], xs[k + 1]
    seg(x0, ys + k * 78, x1 - 10, ys + k * 78 + 14)
y = zig(ys + 6 * 78 + 110, 2, False)
# C: spinning cross -> hatch 3
sec = 2
cy = y + 330
SPIN.append((540, cy, 215, P["SPW"], 0.2, sec)); SPIN.append((540, cy, 215, P["SPW"], 0.2 + math.pi / 2, sec))
seg(XL, y + 120, 300, y + 230); seg(XR, y + 120, 780, y + 230)
y = zig(cy + 330, 2, False)
# D: rolling hills -> hatch 4
sec = 3
yh = y + 170
N_H = 48
xs = np.linspace(XR, XL + 95, N_H + 1)
hy = [yh + 150 * k / N_H - 34 * math.cos(k / N_H * 3 * math.pi) ** 2 for k in range(N_H + 1)]
for k in range(N_H):
    seg(xs[k], hy[k], xs[k + 1], hy[k + 1])
y = zig(hy[-1] + 120, 2, True)
# E: bumper chevrons -> hatch 5
sec = 4
y0 = y + 170
for r_, row in enumerate([[260, 540, 820], [400, 680], [180, 540, 900], [330, 750]]):
    for x in row:
        BUMP.append((x, y0 + r_ * 135, 36, sec))
y = zig(y0 + 3 * 135 + 150, 2, True)
# F: peg triangle -> hatch 6
sec = 5
y0 = y + 200
seg(XL, y + 60, 400, y + 140)
for row in range(6):
    n = row + 3
    for kx in range(n):
        x = 540 + (kx - (n - 1) / 2) * 118
        if XL + 60 < x < XR - 60:
            PEGS.append((float(x), y0 + row * 100, 14, sec))
y = zig(y0 + 5 * 100 + 140, 2, False)
# G: twin three-arm stars -> hatch 7
sec = 6
cy = y + 320
for k in range(3):
    SPIN.append((300, cy, 175, P["SPW2"], k * math.pi / 3, sec))
    SPIN.append((780, cy, 175, -P["SPW2"], 0.5 + k * math.pi / 3, sec))
y = zig(cy + 310, 2, True)
# H: run-out to the finish ribbon + podium
sec = 7
sec = 8
PODIUM_Y = y + 230
seg(XL, PODIUM_Y - 120, 420, PODIUM_Y); seg(420, PODIUM_Y, 660, PODIUM_Y); seg(660, PODIUM_Y, XR, PODIUM_Y - 120)
# finish line: right behind the last hatch (rolling over the last plug = winning)
_LP = POCKETS[-1]
FINISH_X = _LP["xc"] + _LP["dirx"] * (MR + 5 + 2 * MR + 20)
FINISH_Y = ramp_y(_LP["ax"], _LP["ay"], _LP["bx"], _LP["by"], FINISH_X)
COURSE_END = PODIUM_Y + 200
NPK = len(POCKETS)
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
PANE_SEGS = {pk["pane"]: k for k, pk in enumerate(POCKETS)}
WALL_SEGS = set(s for pk in POCKETS for s in pk["walls"])
seg_on = np.ones(len(SEG), bool)
BUMPA = np.array([[b[0], b[1]] for b in BUMP]); BUMPR = np.array([b[2] for b in BUMP])
PEGA = np.array([[q[0], q[1]] for q in PEGS]); PEGR = np.array([q[2] for q in PEGS])
bump_flash = np.zeros(len(BUMP))
peg_flash = np.zeros(len(PEGS))

# ---------------- marbles ----------------
NM = 8
order0 = rng.permutation(NM)
p = np.array([[290 + i * 71.4 + rng.uniform(-4, 4), START_Y - MR - 0.5] for i in range(NM)])
v = np.array([[rng.uniform(-15, 15), 0.0] for _ in range(NM)])
colour = order0.copy()
alive = np.ones(NM, bool)
out_t = np.full(NM, -1.0)
in_pk = np.full(NM, -1)
drop_from = np.zeros((NM, 2))
landed = np.zeros(NM, bool)
hit_cool = np.zeros(NM) - 9
trail = [[] for _ in range(NM)]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
t = 0.0
events, sparks, shards, build_keys = [], [], [], []
winner = None
last_out_t = None
finish_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 650.0, 0.8
started = False
DROP_T = 0.17


def passed(i):
    """hatches already behind marble i (it is below their level)."""
    return sum(1 for pk in POCKETS if p[i, 1] > pk["ybot"] + 30)


def leader():
    live = [i for i in range(NM) if alive[i]]
    if len(live) <= 1 or finish_t is not None:
        return None
    return max(live, key=lambda i: (passed(i), p[i, 1]))


def race_order():
    key = []
    for i in range(NM):
        if i == winner:
            key.append((0, 0, 0, i))
        elif alive[i]:
            key.append((1, -passed(i), -p[i, 1], i))
        else:
            key.append((2, out_t[i], 0, i))       # first out = furthest right
    return [k[-1] for k in sorted(key)]


def progress():
    if payoff_t is not None:
        return 1.0
    n_out = NM - int(alive.sum())
    lead = max((p[i, 1] for i in range(NM) if alive[i]), default=COURSE_END)
    pos = np.clip((lead - 300) / (FINISH_Y - 300), 0, 1)
    return float(np.clip(0.55 * pos + 0.4 * n_out / (NM - 1) + 0.05 * min(1, t / 5), 0, 1))


def break_hatch(i, k):
    global winner, last_out_t
    pk = POCKETS[k]
    pk["state"] = 1
    pk["t_break"] = t
    pk["who"] = i
    seg_on[pk["pane"]] = False
    alive[i] = False
    out_t[i] = t
    in_pk[i] = k
    drop_from[i] = p[i]
    v[i] = 0
    last_out_t = t
    pan = float((p[i, 0] - 540) / 470)
    song.sfx(t, "shatter", pan, 0.9)
    events.append((t, "out", (i, k)))
    ang = math.atan2(pk["by"] - pk["ay"], pk["bx"] - pk["ax"])
    xs = np.linspace(pk["lo"], pk["hi"], 5)
    for a, c in zip(xs[:-1], xs[1:]):
        xm = (a + c) / 2
        ym = ramp_y(pk["ax"], pk["ay"], pk["bx"], pk["by"], xm)
        shards.append(dict(x=xm, y=ym, vx=fx_rng.uniform(-160, 160), vy=fx_rng.uniform(-300, -40), a=ang,
                           va=fx_rng.uniform(-9, 9), L=abs(c - a) * 0.9, th=9, c=GLASS, t0=t))
    for _ in range(26):
        sparks.append([fx_rng.uniform(pk["lo"], pk["hi"]), pk["yc"] + fx_rng.normal(0, 8), fx_rng.uniform(8, 20), t, GLASS])
    live = [j for j in range(NM) if alive[j]]
    if len(live) == 1:
        winner = live[0]


def physics_step(dt):
    global started, payoff_pending, finish_t
    if not started and t >= 0.35:
        started = True
        seg_on[START_SEG] = False
        song.sfx(t, "whoosh", 0.0, 0.6)
        events.append((t, "start", 0))
    live = [i for i in range(NM) if alive[i]]
    v[live, 1] += G * dt
    spd = np.hypot(v[live, 0], v[live, 1])
    v[live] -= v[live] * (DRAG * spd * dt)[:, None]
    p[live] += v[live] * dt
    # marbles dropping into their pocket (kinematic, 0.17 s) -> plug
    for i in range(NM):
        if alive[i] or in_pk[i] < 0:
            continue
        pk = POCKETS[in_pk[i]]
        s = min(1.0, (t - out_t[i]) / DROP_T)
        tx, ty = pk["plug"]
        p[i, 0] = drop_from[i, 0] + (tx - drop_from[i, 0]) * (1 - (1 - s) ** 2)
        p[i, 1] = drop_from[i, 1] + (ty - drop_from[i, 1]) * s * s
        if s >= 1 and not landed[i]:
            landed[i] = True
            song.sfx(t, "thump", float((tx - 540) / 470), 0.85)
            events.append((t, "land", (i,)))
            for _ in range(12):
                sparks.append([tx + fx_rng.normal(0, 18), ty + fx_rng.normal(0, 10), fx_rng.uniform(6, 14), t, COLS[colour[i]]])
    # marble-marble (racers)
    for a in range(len(live)):
        for b in range(a + 1, len(live)):
            i, j = live[a], live[b]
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
    plugs = [(k, pk["plug"]) for k, pk in enumerate(POCKETS) if pk["state"] == 1]
    for i in live:
        if not alive[i]:
            continue
        near = seg_on & (np.minimum(SEGA[:, 1], SEGB[:, 1]) < p[i, 1] + 60) & (np.maximum(SEGA[:, 1], SEGB[:, 1]) > p[i, 1] - 60)
        for k in np.where(near)[0]:
            a, b = SEGA[k], SEGB[k]
            ab = b - a
            u = np.clip(np.dot(p[i] - a, ab) / np.dot(ab, ab), 0, 1)
            q = a + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if 1e-6 < dist < MR:
                if k in PANE_SEGS and POCKETS[PANE_SEGS[k]]["state"] == 0 and d[1] < 0:
                    break_hatch(i, PANE_SEGS[k])
                    break
                nrm = d / dist
                p[i] = q + nrm * MR
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.99985 - 0.32 * vn * nrm
                    if -vn > 170 and t - hit_cool[i] > 0.09:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
        if not alive[i]:
            continue
        # plugs: the marble in a pocket is part of the road now
        for k, (px_, py_) in plugs:
            d = p[i] - np.array([px_, py_])
            dist = math.hypot(*d)
            if 1e-6 < dist < 2 * MR:
                nrm = d / dist
                p[i] = np.array([px_, py_]) + nrm * 2 * MR
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.9995 - 0.3 * vn * nrm
        # bumpers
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
        # pegs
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
        # spinners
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
    if winner is not None and finish_t is None and (p[winner, 0] - FINISH_X) * _LP["dirx"] > 0 and abs(p[winner, 1] - FINISH_Y) < 160:
        finish_t = t
        song.sfx(t, "chime", 0.0, 1.0)
        events.append((t, "finish", (winner,)))
        for _ in range(50):
            sparks.append([fx_rng.uniform(380, 700), FINISH_Y + fx_rng.normal(0, 6), fx_rng.uniform(8, 18), t, COLS[colour[winner]]])
    if finish_t is not None and payoff_pending is None:
        payoff_pending = song.next_bar(t + 0.3)
    for s in shards:
        s["vy"] += G * 0.8 * dt
        s["x"] += s["vx"] * dt; s["y"] += s["vy"] * dt; s["a"] += s["va"] * dt


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "shatter", 0.0, 0.5)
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
        ctx.set_source_rgba(*rgb, a * alpha * glowk); ctx.set_line_width(w * zoom * width / 4)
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


def draw_pocket(k, lead_i):
    pk = POCKETS[k]
    if not view_y(pk["yc"]):
        return
    sc = sec_col(pk["sec"])
    w0, w1, w2 = pk["walls"]
    pts = [S(SEG[w0][0], SEG[w0][1]), S(SEG[w0][2], SEG[w0][3]), S(SEG[w1][2], SEG[w1][3]), S(SEG[w1][0], SEG[w1][1])]
    tube(pts, neon.mix(sc, (0.6, 0.6, 0.7), 0.35), 0.6, 3.0)
    if pk["state"] == 1:
        return
    # thin glass hatch: glows and quivers more the closer the leader gets
    near = 0.0
    if lead_i is not None:
        dx = abs(p[lead_i, 0] - pk["xc"]); dy = abs(p[lead_i, 1] - pk["yc"])
        if dy < 260:
            near = float(np.clip(1 - (dx + 1.5 * dy) / 700, 0, 1))
    col = neon.mix(GLASS, HOT, 0.55 * near)
    pulse = 1.0 + near * (0.5 + 0.5 * math.sin(t * 18))
    a0 = S(SEGA[pk["pane"]][0], SEGA[pk["pane"]][1]); a1 = S(SEGB[pk["pane"]][0], SEGB[pk["pane"]][1])
    th = 12.0
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    for w_, al in ((th + 46, 0.05), (th + 26, 0.10), (th + 12, 0.22)):
        ctx.set_source_rgba(*col, al * pulse * 2.2); ctx.set_line_width(w_ * zoom)
        ctx.move_to(*a0); ctx.line_to(*a1); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.set_source_rgba(*col, 0.62); ctx.set_line_width(th * zoom)
    ctx.move_to(*a0); ctx.line_to(*a1); ctx.stroke()
    ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
    nx, ny = math.sin(ang), -math.cos(ang)
    off = th * zoom / 2
    ctx.set_source_rgba(*neon.mix(col, (1, 1, 1), 0.7), 0.95); ctx.set_line_width(max(1.5, 2.2 * zoom))
    ctx.move_to(a0[0] + nx * off, a0[1] + ny * off); ctx.line_to(a1[0] + nx * off, a1[1] + ny * off); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.85)
    for q in (a0, a1):
        ctx.arc(q[0], q[1], 4.0 * zoom, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    lead_i = leader()
    gc = COLS[colour[winner]] if payoff_t is not None else sec_col(int(np.clip(pr * 6.99, 0, 6)))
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
        ctx.set_source_rgba(0.75, 1.0, 0.9, a); ctx.arc(x, sy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    for pk in POCKETS:
        if pk["t_break"] is not None and t - pk["t_break"] < 0.35:
            shake = max(shake, 8 * (1 - (t - pk["t_break"]) / 0.35))
    if payoff_t is not None:
        shake = max(shake, 14 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(60, ytop)), S(x, min(COURSE_END, ybot))], (0.45, 0.8, 0.85), 0.45, 3.0)
    for k, (x0, y0, x1, y1, s_) in enumerate(SEG):
        if not seg_on[k] or k in PANE_SEGS or k in WALL_SEGS or not (view_y(y0) or view_y(y1)):
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 5.5)
    for k in range(NPK):
        draw_pocket(k, lead_i)
    # finish ribbon
    if view_y(FINISH_Y):
        fc = COLS[colour[winner]] if finish_t is not None else (1.0, 1.0, 1.0)
        fl = 0.6 + 0.4 * math.sin(t * 6)
        top = FINISH_Y - 150
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9)
        q = S(FINISH_X, top); ctx.arc(q[0], q[1], 5 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        if finish_t is None:
            for ky in range(5):
                y0_ = top + ky * 28
                tube([S(FINISH_X, y0_ + 5), S(FINISH_X, y0_ + 19)], fc, 0.55 * fl + 0.2, 3.0)
        else:
            tube([S(FINISH_X, top), S(FINISH_X, FINISH_Y - 12)], fc, max(0.25, 1 - (t - finish_t)), 3.0)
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
        aa = ph + om * t
        tube([S(cx - half * math.cos(aa), cy - half * math.sin(aa)), S(cx + half * math.cos(aa), cy + half * math.sin(aa))], sec_col(s_), 1.0, 7.0, 1.3)
        sx, sy = S(cx, cy)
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
    spr = sprites(MR * zoom)
    pts, cis = [], []
    for i in range(NM):
        if not alive[i]:
            ci = len(COLS) if t - out_t[i] > 0.6 else colour[i]
        else:
            ci = colour[i]
        sx, sy = S(*p[i])
        if -60 < sy < H + 60:
            pts.append((sx, sy)); cis.append(ci)
    spr.draw(ctx, pts, cis)
    # plugged marbles keep a faint ring of their colour (who became the bridge)
    for i in range(NM):
        if not alive[i] and in_pk[i] >= 0 and t - out_t[i] > 0.6:
            sx, sy = S(*p[i])
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*COLS[colour[i]], 0.45); ctx.set_line_width(max(1.5, 2.5 * zoom))
            ctx.new_path(); ctx.arc(sx, sy, MR * zoom * 1.08, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    # danger: the current leader wears a pulsing red ring
    if lead_i is not None:
        sx, sy = S(*p[lead_i])
        k = 0.5 + 0.5 * math.sin(t * 12)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*HOT, 0.12 + 0.12 * k); ctx.set_line_width(12)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.2 * k), 0, 2 * math.pi); ctx.stroke()
        ctx.set_source_rgba(*HOT, 0.45 + 0.35 * k); ctx.set_line_width(3)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.2 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    if winner is not None and (finish_t is not None or int(alive.sum()) == 1):
        sx, sy = S(*p[winner])
        k = 0.5 + 0.5 * math.sin(t * 8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*COLS[colour[winner]], 0.35 + 0.25 * k); ctx.set_line_width(4)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.3 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    keep = []
    for s in shards:
        age = t - s["t0"]
        if age > 2.0:
            continue
        keep.append(s)
        a = max(0.0, 1 - age / 2.0)
        x, y = S(s["x"], s["y"])
        dx, dy = math.cos(s["a"]) * s["L"] / 2 * zoom, math.sin(s["a"]) * s["L"] / 2 * zoom
        for w_, al in ((s["th"] + 14, 0.12), (s["th"] + 3, 0.35), (4, 0.9)):
            ctx.set_source_rgba(*neon.mix(s["c"], (1, 1, 1), 0.3 if al > 0.5 else 0), al * a)
            ctx.set_line_width(w_ * zoom)
            ctx.move_to(x - dx, y - dy); ctx.line_to(x + dx, y + dy); ctx.stroke()
    shards[:] = keep
    ctx.restore()
    live = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = live
    by = {}
    for x, y, sz, st_, c in live:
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
    ctx.set_source_rgba(0.005, 0.02, 0.03, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(0.55, 1.0, 0.9, 0.25); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
    order = race_order()
    for slot, i in enumerate(order):
        x = 540 + (slot - 3.5) * 92
        y = 118.0
        grey = not alive[i] and i != winner
        c = (0.42, 0.42, 0.5) if grey else COLS[colour[i]]
        big = 1.35 if i == winner and finish_t is not None else 1.0
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(x, y, 0, x, y, 40 * big)
        g.add_color_stop_rgba(0, *c, 0.12 if grey else 0.45); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(x, y, 40 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*c, 0.35 if grey else 1.0); ctx.arc(x, y, 17 * big, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.25 if grey else 0.7); ctx.arc(x - 5, y - 6, 5 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        if i == lead_i:
            ctx.save(); ctx.set_source_rgba(*HOT, 0.5 + 0.4 * math.sin(t * 12)); ctx.set_line_width(3)
            ctx.arc(x, y, 25, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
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
stuck = 0
while True:
    for _ in range(SUB):
        physics_step(dt)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    bump_flash *= 0.85
    peg_flash *= 0.85
    for i in range(NM):
        trail[i].append((float(p[i, 0]), float(p[i, 1])))
        if len(trail[i]) > 14:
            trail[i].pop(0)
    # camera: frame every marble still racing (plus a marble dropping into its pocket for a moment), then the winner
    ids = [i for i in range(NM) if alive[i] or (in_pk[i] >= 0 and t - out_t[i] < 0.8)]
    if finish_t is not None:
        ids = [winner]
    ys = p[ids, 1]
    lo, hi = ys.min(), ys.max()
    zt = float(np.clip(1500 / (hi - lo + 800), 0.6, 0.95))
    if finish_t is not None:
        zt = 0.82
    ct = (lo + hi) / 2 + 110 / zt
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
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [(round(e[0], 1), e[2][1]) for e in events if e[1] == "out"]
print("seed", SEED, "outs (t, hatch)", outs)
print("finish", finish_t and round(finish_t, 2), "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2),
      "winner colour", winner is not None and int(colour[winner]), "hatch y", [round(pk["yc"]) for pk in POCKETS], "end", round(COURSE_END))
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render("audio.wav", t, build=build)
