"""2026-12-02 18:00 — marble-race (variation): "Collapse Bridges"
8 neon marbles race down a tall neon course; the camera follows the pack downward.
Rule: every section ends with a long glass BRIDGE made of tiles over a wide pit. The moment the LEADER rolls off
the far end of a bridge, the bridge collapses from the back: tile after tile drops (a red collapse front runs
after the pack). Any marble still behind the front falls into the pit: OUT (grey, stays in the pit).
So you have to stay close to the leader. The last bridge ends at the finish line: when the leader crosses it,
the whole last bridge comes down behind it. On the next bar the course floods in the winner's colour; the tail
crossfades back to the opening.
Course (new arena): violet -> magenta -> coral -> amber tubes; peg grid, big spinning bar, bumper funnel,
staircase, twin spinners, peg funnel. Race-order dots at the top (eliminated colours grey), counter = marbles left.
Sound: ramp/step/bumper/spinner bounces = music (song.note); collapse start = shatter, each falling tile = light
tick; marble landing in a pit = thump; start = whoosh; marble-marble = light tick; winner crossing = chime.

usage: python3 concepts/2026-12-02_pm_collapse_bridges.py <seed> [--sim | --audio]   (posted: seed 1)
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
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120283, avoid=all posted recipes up to 12-01 pm jazzhop + 12-02 am synthwave)
#   -> trance_lite 125 C minor pluck (inner seed 2026120283000)
song = music.Song.from_genre("trance_lite", seed=int(os.environ.get("MSEED", "2026120283000")))
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.035, 0.012, 0.06), (0.008, 0.0, 0.02)), "ring": (1.0, 0.6, 0.9), "balls": COLS,
       "accent": (1.0, 0.95, 0.85)}
# course tubes: violet -> magenta -> coral -> amber (sunset; different from Glass Bridges blue and Don't Be First aurora)
SEC_COLS = [(0.62, 0.48, 1.0), (0.82, 0.42, 1.0), (1.0, 0.40, 0.85), (1.0, 0.42, 0.62), (1.0, 0.52, 0.45),
            (1.0, 0.66, 0.35), (1.0, 0.82, 0.38), (0.95, 0.95, 1.0)]
GLASS = (0.82, 0.95, 1.0)
HOT = (1.0, 0.22, 0.25)
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.4", SPW2="1.8", DROP="140", VC="600", BF="0.22",
                                                     ).items()}
NR = [int(x) for x in os.environ.get("NR", "3,3,3,3,2,3,2").split(",")]
BLS = [float(x) for x in os.environ.get("BL", "430,400,380,360,340,330,520").split(",")]
DROP = P["DROP"]
VC = P["VC"]                 # collapse front speed (px/s along the bridge)
# a tile glows red for BURN s after the collapse front reaches it, then drops; thicker glass = longer BURN
BURNS = [float(x) for x in os.environ.get("BURNS", "1.6,1.3,1.1,0.9,0.75,0.6,0.15").split(",")]
TILE = 2 * MR + 6
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
BRIDGES = []
sec = 0


def seg(x0, y0, x1, y1, s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def ramp(y, left_to_right, drop, gap=95, bridge=False):
    if left_to_right:
        xa, xb = XL, XR - gap
    else:
        xa, xb = XR, XL + gap
    ya, yb = y, y + drop
    if not bridge:
        seg(xa, ya, xb, yb)
        return yb
    d = 1 if left_to_right else -1
    BL = BLS[len(BRIDGES)]
    c0 = xa + (xb - xa) * P["BF"]
    c1 = c0 + d * BL
    nt = max(3, int(round(BL / TILE)))
    xs = np.linspace(c0, c1, nt + 1)
    seg(xa, ya, c0, ramp_y(xa, ya, xb, yb, c0))
    tiles = [seg(xs[k], ramp_y(xa, ya, xb, yb, xs[k]), xs[k + 1], ramp_y(xa, ya, xb, yb, xs[k + 1])) for k in range(nt)]
    seg(c1, ramp_y(xa, ya, xb, yb, c1), xb, yb)
    lo, hi = min(c0, c1), max(c0, c1)
    ybin = max(ramp_y(xa, ya, xb, yb, lo), ramp_y(xa, ya, xb, yb, hi)) + 2.4 * MR + 30
    b0 = seg(lo - 4, ramp_y(xa, ya, xb, yb, lo) + 8, lo - 4, ybin)
    b1 = seg(hi + 4, ramp_y(xa, ya, xb, yb, hi) + 8, hi + 4, ybin)
    b2 = seg(lo - 4, ybin, hi + 4, ybin)
    BRIDGES.append(dict(tiles=tiles, xs=xs, bins=(b0, b1, b2), c0=c0, c1=c1, lo=lo, hi=hi, ybin=ybin, d=d,
                        ax=xa, ay=ya, bx=xb, by=yb, sec=sec, state=0, t_arm=None, t_col=None, who=None,
                        dropped=np.zeros(nt, bool), victims=[]))
    return yb


def zig(y, n, start_ltr, drop=None, bridge_last=True, pitch_extra=100):
    drop = DROP if drop is None else drop
    ltr = start_ltr
    for k in range(n):
        last = k == n - 1
        yb = ramp(y, ltr, drop, bridge=(bridge_last and last))
        if not last:
            y = yb + pitch_extra
        ltr = not ltr
    return yb


START_Y = 220.0
START_SEG = seg(250, START_Y, 830, START_Y, 0)          # start shelf (opens at t = 0.35)
seg(250, 60, 250, START_Y, 0); seg(830, 60, 830, START_Y, 0)
# A: two steep ramps -> bridge 1
seg(XL, 330, 430, 430); seg(XR, 330, 650, 430)
y = zig(560, NR[0], True, drop=170)
# B: peg grid -> bridge 2
sec = 1
y0 = y + 230
for row in range(5):
    xs_ = np.arange(170 if row % 2 == 0 else 245, 950, 150)
    for x in xs_:
        PEGS.append((float(x), y0 + row * 100, 12, sec))
y = zig(y0 + 4 * 100 + 150, NR[1], False)
# C: one long spinning bar -> bridge 3
sec = 2
cy = y + 330
SPIN.append((540, cy, 300, P["SPW"], 0.4, sec))
seg(XL, y + 120, 260, y + 210); seg(XR, y + 120, 820, y + 210)
y = zig(cy + 330, NR[2], True)
# D: bumper funnel -> bridge 4
sec = 3
y0 = y + 190
for r_, row in enumerate([[220, 540, 860], [380, 700], [540], [300, 780]]):
    for x in row:
        BUMP.append((x, y0 + r_ * 130, 34, sec))
y = zig(y0 + 3 * 130 + 150, NR[3], False)
# E: staircase -> bridge 5
sec = 4
ys = y + 200
xs_ = np.linspace(XR - 30, XL + 120, 7)
for k in range(6):
    x0, x1 = xs_[k], xs_[k + 1]
    seg(x0, ys + k * 78, x1 + 10, ys + k * 78 + 14)
y = zig(ys + 6 * 78 + 110, NR[4], True)
# F: twin spinners -> bridge 6
sec = 5
cy = y + 320
SPIN.append((310, cy, 200, P["SPW2"], 0.0, sec))
SPIN.append((770, cy, 200, -P["SPW2"], 1.3, sec))
y = zig(cy + 300, NR[5], False)
# G: peg funnel -> bridge 7 (ends at the finish line)
sec = 6
y0 = y + 200
seg(XL, y + 60, 330, y + 150); seg(XR, y + 60, 750, y + 150)
for row in range(5):
    n = 6 - row
    for kx in range(n):
        x = 540 + (kx - (n - 1) / 2) * 120
        PEGS.append((float(x), y0 + row * 95, 13, sec))
y = zig(y0 + 4 * 95 + 160, NR[6], True)
# H: podium
sec = 7
_LB = BRIDGES[-1]
FINISH_X = _LB["c1"] + _LB["d"] * 8
FINISH_Y = ramp_y(_LB["ax"], _LB["ay"], _LB["bx"], _LB["by"], FINISH_X)
sec = 8
PODIUM_Y = y + 230
seg(XL, PODIUM_Y - 120, 420, PODIUM_Y); seg(420, PODIUM_Y, 660, PODIUM_Y); seg(660, PODIUM_Y, XR, PODIUM_Y - 120)
COURSE_END = PODIUM_Y + 200
NBR = len(BRIDGES)
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
TILE_SEGS = {s: (k, j) for k, b in enumerate(BRIDGES) for j, s in enumerate(b["tiles"])}
BIN_SEGS = set(s for b in BRIDGES for s in b["bins"])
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
out_br = np.full(NM, -1)
landed = np.zeros(NM, bool)
hit_cool = np.zeros(NM) - 9
trail = [[] for _ in range(NM)]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
t = 0.0
events, sparks, shards, build_keys = [], [], [], []
winner = None
finish_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 650.0, 0.8
started = False
jumped = []


def passed(i):
    """bridges already behind marble i."""
    return sum(1 for b in BRIDGES if p[i, 1] > b["ybin"] + 40)


def leader():
    live = [i for i in range(NM) if alive[i]]
    if not live:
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
            key.append((2, -out_t[i], 0, i))
    return [k[-1] for k in sorted(key)]


def progress():
    if payoff_t is not None:
        return 1.0
    n_out = NM - int(alive.sum())
    lead = max((p[i, 1] for i in range(NM) if alive[i]), default=COURSE_END)
    pos = np.clip((lead - 300) / (FINISH_Y - 300), 0, 1)
    return float(np.clip(0.55 * pos + 0.4 * n_out / (NM - 1) + 0.05 * min(1, t / 5), 0, 1))


def along(b, x):
    """distance along the bridge from its entry end."""
    return (x - b["c0"]) * b["d"]


def bridge_step():
    """arm when the leader rolls onto a bridge, collapse from the back when it rolls off the far end."""
    global finish_t, winner
    for k, b in enumerate(BRIDGES):
        if b["state"] == 2:
            # tiles drop one by one behind the collapse front
            front = (t - b["t_col"]) * VC
            for j in range(len(b["tiles"])):
                if not b["dropped"][j] and (t - BURNS[k] - b["t_col"]) * VC >= along(b, b["xs"][j]) - 1:
                    b["dropped"][j] = True
                    sid = b["tiles"][j]
                    seg_on[sid] = False
                    x0, y0, x1, y1, _ = SEG[sid]
                    shards.append(dict(x=(x0 + x1) / 2, y=(y0 + y1) / 2, vx=fx_rng.uniform(-60, 60), vy=fx_rng.uniform(-60, 40),
                                       a=math.atan2(y1 - y0, x1 - x0), va=fx_rng.uniform(-5, 5), L=math.hypot(x1 - x0, y1 - y0) * 0.92,
                                       th=10, c=neon.mix(GLASS, HOT, 0.7), t0=t))
                    song.sfx(t, "tick", float(((x0 + x1) / 2 - 540) / 470), 0.22)
            continue
        live = [i for i in range(NM) if alive[i]]
        on = [i for i in live if b["lo"] - MR < p[i, 0] < b["hi"] + MR and abs(p[i, 1] - ramp_y(b["ax"], b["ay"], b["bx"], b["by"], p[i, 0])) < 2.2 * MR]
        if b["state"] == 0 and on:
            b["state"] = 1
            b["t_arm"] = t
        if b["state"] >= 0:
            off = [i for i in live if along(b, p[i, 0]) > along(b, b["c1"]) + (0 if k < NBR - 1 else 8)
                   and abs(p[i, 1] - ramp_y(b["ax"], b["ay"], b["bx"], b["by"], p[i, 0])) < 3 * MR]
            if off and b["state"] < 2:
                b["state"] = 2
                b["t_col"] = t
                b["who"] = off[0]
                song.sfx(t, "shatter", float((b["c0"] - 540) / 470), 0.55)
                events.append((t, "collapse", k))
                if k == NBR - 1 and finish_t is None:
                    finish_t = t
                    song.sfx(t, "chime", 0.0, 1.0)
                    events.append((t, "finish", (off[0],)))
                    for _ in range(50):
                        sparks.append([FINISH_X + fx_rng.normal(0, 30), FINISH_Y - fx_rng.uniform(0, 150), fx_rng.uniform(8, 18), t, COLS[colour[off[0]]]])


def check_out():
    global winner
    for k, b in enumerate(BRIDGES):
        if b["state"] != 2:
            continue
        for i in range(NM):
            if not alive[i]:
                continue
            ry = ramp_y(b["ax"], b["ay"], b["bx"], b["by"], p[i, 0])
            if b["lo"] - 2 < p[i, 0] < b["hi"] + 2 and p[i, 1] > ry + MR + 14 and p[i, 1] < b["ybin"] + 5:
                alive[i] = False
                out_t[i] = t
                out_br[i] = k
                b["victims"].append(i)
                events.append((t, "out", (i, k)))
                for _ in range(16):
                    sparks.append([p[i, 0] + fx_rng.normal(0, 14), p[i, 1] + fx_rng.normal(0, 14), fx_rng.uniform(6, 14), t, COLS[colour[i]]])
    live = [j for j in range(NM) if alive[j]]
    if len(live) == 1 and winner is None:
        winner = live[0]


def physics_step(dt):
    global started, payoff_pending
    if not started and t >= 0.35:
        started = True
        seg_on[START_SEG] = False
        song.sfx(t, "whoosh", 0.0, 0.6)
        events.append((t, "start", 0))
    allm = list(range(NM))
    v[:, 1] += G * dt
    spd = np.hypot(v[:, 0], v[:, 1])
    v[:] -= v * (DRAG * spd * dt)[:, None]
    p[:] += v * dt
    bridge_step()
    # marble-marble
    for a in range(NM):
        for b_ in range(a + 1, NM):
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
                    if -rel > 160 and alive[i] and alive[j]:
                        song.sfx(t, "tick", float((p[i, 0] - 540) / 470), min(0.3, 0.12 + -rel / 2200))
    for i in allm:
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
                    if k in BIN_SEGS and not alive[i]:
                        if not landed[i] and -vn > 120:
                            landed[i] = True
                            song.sfx(t, "thump", float((p[i, 0] - 540) / 470), 0.8)
                            events.append((t, "land", (i,)))
                        continue
                    if alive[i] and -vn > 170 and t - hit_cool[i] > 0.09:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
        if not alive[i]:
            continue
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
        # did a racer cross a collapsed gap without falling? (seed filter)
        for k, b in enumerate(BRIDGES):
            if b["state"] == 2 and b["dropped"][0] and i != b["who"] and i not in b.get("safe", set()):
                pass
    check_out()
    if finish_t is not None and payoff_pending is None and winner is not None:
        payoff_pending = song.next_bar(t + 0.3)
    if finish_t is not None and payoff_pending is None and winner is None and int(alive.sum()) >= 2:
        pass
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


def draw_bridge(k):
    b = BRIDGES[k]
    if not (view_y(b["ybin"]) or view_y(b["ay"])):
        return
    sc = sec_col(b["sec"])
    b0, b1, b2 = b["bins"]
    pts = [S(SEG[b0][0], SEG[b0][1]), S(SEG[b0][2], SEG[b0][3]), S(SEG[b1][2], SEG[b1][3]), S(SEG[b1][0], SEG[b1][1])]
    tube(pts, neon.mix(sc, (0.6, 0.6, 0.7), 0.35), 0.6, 3.0)
    # glass tiles: calm ice-blue; armed (leader on it) -> warm; collapse front = red
    armed = b["state"] >= 1
    front = (t - b["t_col"]) * VC if b["state"] == 2 else -1
    for j, sid in enumerate(b["tiles"]):
        if b["dropped"][j]:
            continue
        x0, y0, x1, y1, _ = SEG[sid]
        mid = along(b, (x0 + x1) / 2)
        heat = 0.0
        if armed:
            heat = 0.25 + 0.15 * math.sin(t * 10 + j)
        if front >= 0:
            st = along(b, x0 if b["d"] > 0 else x0)
            ta = along(b, b["xs"][j]) / VC
            heat = max(heat, float(np.clip((t - b["t_col"] - ta) / BURNS[k], 0, 1)) ** 0.7)
        col = neon.mix(GLASS, HOT, heat)
        a0, a1 = S(x0 + (x1 - x0) * 0.04, y0 + (y1 - y0) * 0.04), S(x1 - (x1 - x0) * 0.04, y1 - (y1 - y0) * 0.04)
        th = 4.0 + 7.0 * BURNS[k]          # glass thickness shows how long it holds once the collapse starts
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        for w_, al in ((th + 40, 0.05), (th + 22, 0.10), (th + 10, 0.22)):
            ctx.set_source_rgba(*col, al * (1.6 + 1.6 * heat)); ctx.set_line_width(w_ * zoom)
            ctx.move_to(*a0); ctx.line_to(*a1); ctx.stroke()
        ctx.restore()
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.set_source_rgba(*col, 0.6); ctx.set_line_width(th * zoom)
        ctx.move_to(*a0); ctx.line_to(*a1); ctx.stroke()
        ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
        nx, ny = math.sin(ang), -math.cos(ang)
        off = th * zoom / 2
        ctx.set_source_rgba(*neon.mix(col, (1, 1, 1), 0.7), 0.95); ctx.set_line_width(max(1.2, 2.0 * zoom))
        ctx.move_to(a0[0] + nx * off, a0[1] + ny * off); ctx.line_to(a1[0] + nx * off, a1[1] + ny * off); ctx.stroke()
        ctx.restore()
    # collapse front glow (where the bridge is breaking right now)
    if front >= 0 and front <= along(b, b["c1"]) + 40:
        xf = b["c0"] + b["d"] * min(front, along(b, b["c1"]))
        yf = ramp_y(b["ax"], b["ay"], b["bx"], b["by"], xf)
        sx, sy = S(xf, yf)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, 70 * zoom)
        g.add_color_stop_rgba(0, *HOT, 0.7); g.add_color_stop_rgba(1, *HOT, 0)
        ctx.set_source(g); ctx.arc(sx, sy, 70 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()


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
        ctx.set_source_rgba(1.0, 0.8, 0.95, a); ctx.arc(x, sy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    for b in BRIDGES:
        if b["t_col"] is not None and t - b["t_col"] < 0.35:
            shake = max(shake, 6 * (1 - (t - b["t_col"]) / 0.35))
    if payoff_t is not None:
        shake = max(shake, 14 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(60, ytop)), S(x, min(COURSE_END, ybot))], (0.8, 0.55, 0.95), 0.45, 3.0)
    for k, (x0, y0, x1, y1, s_) in enumerate(SEG):
        if not seg_on[k] or k in TILE_SEGS or k in BIN_SEGS or not (view_y(y0) or view_y(y1)):
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 5.5)
    for k in range(NBR):
        draw_bridge(k)
    # finish ribbon
    if view_y(FINISH_Y):
        fc = COLS[colour[winner]] if (finish_t is not None and winner is not None) else (1.0, 1.0, 1.0)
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
        ci = (len(COLS) if t - out_t[i] > 0.6 else colour[i]) if not alive[i] else colour[i]
        sx, sy = S(*p[i])
        if -60 < sy < H + 60:
            pts.append((sx, sy)); cis.append(ci)
    spr.draw(ctx, pts, cis)
    for i in range(NM):
        if not alive[i] and t - out_t[i] > 0.6:
            sx, sy = S(*p[i])
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*COLS[colour[i]], 0.45); ctx.set_line_width(max(1.5, 2.5 * zoom))
            ctx.new_path(); ctx.arc(sx, sy, MR * zoom * 1.08, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    # the leader wears a golden halo (it decides when each bridge falls)
    if lead_i is not None and finish_t is None and int(alive.sum()) > 1:
        sx, sy = S(*p[lead_i])
        k = 0.5 + 0.5 * math.sin(t * 9)
        gold = (1.0, 0.85, 0.35)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*gold, 0.10 + 0.10 * k); ctx.set_line_width(12)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.15 * k), 0, 2 * math.pi); ctx.stroke()
        ctx.set_source_rgba(*gold, 0.45 + 0.3 * k); ctx.set_line_width(3)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.15 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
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
        if age > 1.6:
            continue
        keep.append(s)
        a = max(0.0, 1 - age / 1.6)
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
    ctx.set_source_rgba(0.03, 0.005, 0.04, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(1.0, 0.6, 0.9, 0.25); ctx.set_line_width(2); ctx.stroke()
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
        if i == lead_i and finish_t is None and int(alive.sum()) > 1:
            ctx.save(); ctx.set_source_rgba(1.0, 0.85, 0.35, 0.5 + 0.4 * math.sin(t * 9)); ctx.set_line_width(3)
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
    # camera: frame every marble still racing (plus a marble falling into a pit for a moment), then the winner
    ids = [i for i in range(NM) if alive[i] or (t - out_t[i] < 0.8)]
    if finish_t is not None and winner is not None:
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
    if finish_t is not None and winner is None and t > finish_t + 3:
        break
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [(round(e[0], 1), e[2][1]) for e in events if e[1] == "out"]
cols_ = [(round(e[0], 1), e[2]) for e in events if e[1] == "collapse"]
print("seed", SEED, "outs (t, bridge)", outs)
print("collapses", cols_)
print("finish", finish_t and round(finish_t, 2), "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2),
      "winner colour", winner is not None and int(colour[winner]), "alive", int(alive.sum()))
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
