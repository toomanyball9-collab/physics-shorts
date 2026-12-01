"""2026-12-02 08:00 — wheel (new family): "Ball Mill"
Two neon OVERSHOT WATER WHEELS, but the water is balls. A dropper drops a ball on the beat (1 -> 2 -> 4 -> 6 per
beat, switching on bar lines; colour changes every 4 bars -> strata) into the buckets of the top wheel.
Real torque: the balls in the buckets on one side out-weigh the empty side, so the wheel turns (heavier = faster,
friction slows it); the leaning buckets hold their load on the way down and tip it out near the bottom.
The top wheel's spill falls into the buckets of the lower wheel, which starts turning the other way the moment
the first balls land in it; its spill fills a glass basin with two trapdoors as its floor.
When the basin is completely packed the doors heat red, sag and shake, and on the bar they give way under the
weight: the whole load falls out of the bottom; the wheels keep turning; tail crossfades to the opening.
Sound: balls bouncing on buckets/rims/basin walls = music (song.note); balls landing on a pile = tick; the lower
wheel starting = whoosh; doors giving way = thump + whoosh + accent.

usage: python3 concepts/2026-12-02_am_ball_mill.py <seed> [--sim | --audio]   (posted: seed 1)
"""
import math, sys, subprocess, os
import numpy as np
import cairo
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 6
ITERS = int(os.environ.get("ITERS", "6"))
BR = float(os.environ.get("BR", "12"))
G = 1500.0
TAIL = 3.0
DT = 1.0 / (FPS * SUB)
dt = DT
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120213, avoid=all posted recipes up to 12-01 pm jazzhop) -> synthwave 104 C# dorian saw
song = music.Song.from_genre("synthwave", seed=int(os.environ.get("MSEED", "2026120213000")))
BEAT = song.beat
BAR = song.chord_len

# strata colours (change every 4 bars): synthwave palette
BCOLS = [(0.30, 0.85, 1.0), (0.55, 0.55, 1.0), (0.85, 0.45, 1.0), (1.0, 0.42, 0.78), (1.0, 0.55, 0.45),
         (1.0, 0.78, 0.35), (0.45, 1.0, 0.85)]
PAL = {"bg": ((0.03, 0.01, 0.07), (0.0, 0.0, 0.025)), "ring": (0.9, 0.6, 1.0), "balls": BCOLS, "accent": (1, 1, 1)}
WCOL = [(0.45, 0.85, 1.0), (1.0, 0.45, 0.85)]       # wheel 1 cyan, wheel 2 magenta
HOT = (1.0, 0.22, 0.25)
GLASSC = (0.75, 0.85, 1.0)

DROP_X, DROP_Y = float(os.environ.get("DROPX", "500")), 175.0
TIERS = [float(x) for x in os.environ.get("TIERS", "10,24,38").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "2,3,6,8").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
KT = float(os.environ.get("KT", "1.0"))          # torque gain
DAMP = float(os.environ.get("DAMP", "0.9"))      # viscous friction on the axle
OMAX = float(os.environ.get("OMAX", "1.6"))
PACK = float(os.environ.get("PACK", "0.97"))
LEAN = float(os.environ.get("LEAN", "0.35"))
LIP = float(os.environ.get("LIP", "0.30"))
PRE = int(os.environ.get("PRE", "14"))


class Wheel:
    def __init__(self, cx, cy, R, D, K, s, col, I0):
        self.cx, self.cy, self.R, self.D, self.K, self.s = cx, cy, R, D, K, s
        self.col = col
        self.th, self.om = 0.0, 0.0
        self.I0 = I0
        self.load = 0
        self.started = False
        self.turns = 0.0
        Ro = R + D
        segs = []
        for k in range(K):
            ph = 2 * math.pi * k / K
            po = ph - s * LEAN
            a = (R * math.cos(ph), R * math.sin(ph))
            b = (Ro * math.cos(po), Ro * math.sin(po))
            pl = po - s * LIP
            c = ((Ro + 3) * math.cos(pl), (Ro + 3) * math.sin(pl))
            segs.append((a, b)); segs.append((b, c))
        self.local = np.array(segs)          # (2K, 2, 2)

    def world(self):
        c, sn = math.cos(self.th), math.sin(self.th)
        x, y = self.local[..., 0], self.local[..., 1]
        return np.stack([x * c - y * sn + self.cx, x * sn + y * c + self.cy], -1)


WHEELS = [Wheel(400, 560, 150, 70, 10, +1, WCOL[0], 2.0e6),
          Wheel(float(os.environ.get("W2X", "650")), 1085, 170, 75, 12, -1, WCOL[1], 2.4e6)]
for w_ in WHEELS:
    w_.th = 0.5 * math.pi / w_.K

# basin: glass walls + two trapdoors (hinged at the outer ends) as its floor
BX0, BX1, BTOP, BBOT = 140.0, 880.0, 1470.0, 1780.0
BASIN_WALLS = [((BX0 - 30, BTOP), (BX0, BBOT)), ((BX1 + 30, BTOP), (BX1, BBOT))]
# the mill's frame: two side rails that guide stray balls into the basin
FRAME = [((38, 300), (38, 1250)), ((38, 1250), (BX0 - 30, BTOP)), ((1042, 300), (1042, 1250)), ((1042, 1250), (BX1 + 30, BTOP))]
BMID = (BX0 + BX1) / 2
door_a = 0.0           # door angle (0 = closed, + = swung down)
door_om = 0.0
BASIN_AREA = (BX1 - BX0 + 30) * (BBOT - BTOP)
FILL_Y = BTOP + 18

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0)
t = 0.0
heat = 0.0
full_t = None
payoff_pending = None
payoff_t = None
sparks, events, build_keys = [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
max_n = 0
basin_ratio = 0.0
basin_n = 0


def per_beat(tt):
    b = int(tt / BAR)
    n = TIER_N[0]
    for k, tb in enumerate(TIER_BARS):
        if b >= tb:
            n = TIER_N[k + 1]
    return n


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def progress():
    if payoff_t is not None:
        return 1.0
    return float(np.clip(0.1 + 0.6 * min(1.0, basin_ratio / PACK) + 0.3 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        x = DROP_X + rng.uniform(-3, 3)
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-8, 8), 520.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def door_segs():
    """two trapdoors hinged at the basin's lower corners."""
    L = (BX1 - BX0) / 2
    a = door_a
    left = ((BX0, BBOT), (BX0 + L * math.cos(a), BBOT + L * math.sin(a)))
    right = ((BX1, BBOT), (BX1 - L * math.cos(a), BBOT + L * math.sin(a)))
    return [left, right]


def static_segs():
    return BASIN_WALLS + FRAME + door_segs()


def seg_push(segs, pp, moving_v=None, Rr=None):
    """capsule segments (two-sided): push balls out, keeping each ball on the side it was on before the step."""
    global p
    R = (BR + 4.0) if Rr is None else Rr
    contact = np.zeros(len(p), bool)
    if not len(p):
        return contact
    for (a, b) in segs:
        a = np.asarray(a, float); b = np.asarray(b, float)
        ab = b - a
        L2 = ab @ ab
        if L2 < 1e-9:
            continue
        lo = np.minimum(a, b) - R - 2; hi = np.maximum(a, b) + R + 2
        m = (p[:, 0] > lo[0]) & (p[:, 0] < hi[0]) & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1])
        if not m.any():
            continue
        idx = np.where(m)[0]
        ap = p[idx] - a
        u = np.clip((ap @ ab) / L2, 0, 1)
        q = a + u[:, None] * ab
        d = p[idx] - q
        dist = np.hypot(d[:, 0], d[:, 1])
        nrm = np.array([-ab[1], ab[0]]) / math.sqrt(L2)
        side_prev = np.sign((pp[idx] - a) @ nrm)
        side_now = np.sign(ap @ nrm)
        hit = dist < R
        if not hit.any():
            continue
        dirv = np.where(dist[:, None] > 1e-6, d / np.maximum(dist, 1e-6)[:, None], nrm[None, :])
        # crossed through (tunnelled): push back to the previous side
        crossed = (side_prev != side_now) & (side_prev != 0) & (u > 0) & (u < 1)
        dirv[crossed] = nrm * side_prev[crossed, None]
        depth = np.where(crossed, R + dist, R - dist)
        sel = hit | crossed & (dist < 2 * R)
        p[idx[sel]] += dirv[sel] * depth[sel, None]
        contact[idx[sel]] = True
    return contact


def rim_push(Wl):
    global p
    d = p - [Wl.cx, Wl.cy]
    r = np.hypot(d[:, 0], d[:, 1])
    m = r < Wl.R + BR + 3
    if m.any():
        p[m] = np.array([Wl.cx, Wl.cy]) + d[m] / np.maximum(r[m], 1e-6)[:, None] * (Wl.R + BR + 3)
    return m


def wheel_step(dt):
    for k, Wl in enumerate(WHEELS):
        if not len(p):
            continue
        d = p - [Wl.cx, Wl.cy]
        r = np.hypot(d[:, 0], d[:, 1])
        sp = np.hypot(v[:, 0], v[:, 1])
        ins = (r < Wl.R + Wl.D + BR + 4) & (sp < 900)
        Wl.load = int(ins.sum())
        rx = d[ins, 0]
        tau = float(rx.sum())
        I = Wl.I0 + float((r[ins] ** 2).sum()) * 1.0
        alpha = KT * G * tau / I - DAMP * Wl.om
        Wl.om += alpha * dt
        Wl.om = float(np.clip(Wl.om, -OMAX, OMAX))
        Wl.th += Wl.om * dt
        Wl.turns += abs(Wl.om) * dt / (2 * math.pi)
        if not Wl.started and abs(Wl.om) > 0.12:
            Wl.started = True
            if t > 0.05:
                song.sfx(t, "whoosh", float((Wl.cx - W / 2) / 500), 0.5)
            events.append((t, "start", k))


def physics_step(dt):
    global p, v, col, note_cool, tick_cool, max_n, door_a, door_om
    wheel_step(dt)
    if payoff_t is not None:
        door_om += 9.0 * dt
        door_a = min(1.75, door_a + door_om * dt)
    n = len(p)
    if not n:
        return
    v[:, 1] += G * dt
    v -= v * 0.08 * dt
    pp = p.copy()
    p += v * dt
    wsegs = []
    for Wl in WHEELS:
        q = Wl.world()
        wsegs += [(q[k, 0], q[k, 1]) for k in range(len(q))]
    ssegs = static_segs()
    pairs = cKDTree(p).query_pairs(2 * BR + 1.0, output_type="ndarray") if n > 1 else np.zeros((0, 2), int)
    i, j = (pairs[:, 0], pairs[:, 1]) if len(pairs) else (None, None)
    contact = np.zeros(n, bool)
    for it in range(ITERS):
        if i is not None:
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = 2 * BR - dist
            m = over > 0
            if m.any():
                corr = (d[m] / dist[m, None]) * (over[m] * 0.5)[:, None]
                np.add.at(p, i[m], -corr); np.add.at(p, j[m], corr)
        contact |= seg_push(wsegs, pp)
        for Wl in WHEELS:
            contact |= rim_push(Wl)
        contact |= seg_push(ssegs, pp, Rr=BR + 5.0)
    nv = (p - pp) / dt
    # bounces -> notes (a ball hitting a bucket / rim / basin wall fast)
    spv = np.hypot(v[:, 0], v[:, 1])
    hitw = np.where(contact & (spv > 380) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.75 * spv))[0]
    for ii in hitw:
        if t - note_cool[ii] > 0.4:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 500), vel=min(1.0, 0.3 + spv[ii] / 1600))
    if i is not None:
        cnt = np.bincount(np.concatenate([i, j]), minlength=n)
        calm = (cnt >= 3)
        nv[calm] *= 1 - 5.0 * dt
        if len(i) and t - tick_cool > 0.14:
            dv = v[:, 1] - nv[:, 1]
            land = np.where(dv > 650)[0]
            if len(land) > 3:
                tick_cool = t
                song.sfx(t, "tick", 0.0, min(0.3, 0.08 + len(land) / 70))
    nv[contact] *= 1 - 2.5 * dt
    # nothing in this machine moves faster than the bucket tips (~300 px/s), so no ball is thrown up or sideways hard:
    # clamp solver kicks (position-based contacts can inject energy when a falling ball lands on a crowded bucket)
    nv[:, 1] = np.maximum(nv[:, 1], -320.0)
    nv[:, 0] = np.clip(nv[:, 0], -420.0, 420.0)
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = sp > 1200
    if fast.any():
        nv[fast] *= (1200 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 150) & (p[:, 0] > -150) & (p[:, 0] < W + 150)
    if not keep.all():
        p, v, col, note_cool = p[keep], v[keep], col[keep], note_cool[keep]


NBIN = 8
def basin_state():
    """fill level = how high the pile stands in each of 8 columns; packed = every column reaches the dashed line."""
    global basin_ratio, basin_n
    if not len(p):
        basin_ratio, basin_n = 0.0, 0
        return
    inb = (p[:, 1] > BTOP - 2 * BR) & (p[:, 1] < BBOT + 5) & (p[:, 0] > BX0 - 35) & (p[:, 0] < BX1 + 35)
    basin_n = int(inb.sum())
    slow = inb & (np.hypot(v[:, 0], v[:, 1]) < 250)
    lv = []
    for k in range(NBIN):
        x0 = BX0 + (BX1 - BX0) * k / NBIN; x1 = BX0 + (BX1 - BX0) * (k + 1) / NBIN
        m = slow & (p[:, 0] >= x0) & (p[:, 0] < x1)
        top = p[m, 1].min() - BR if m.any() else BBOT
        lv.append(float(np.clip((BBOT - top) / (BBOT - FILL_Y), 0, 1)))
    basin_ratio = min(lv) * 0.6 + 0.4 * float(np.mean(lv))


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "whoosh", -0.3, 1.0)
    song.sfx(t, "thump", 0.0, 0.9)
    for _ in range(70):
        x = fx_rng.uniform(BX0, BX1)
        sparks.append([x, BBOT + fx_rng.normal(0, 6), fx_rng.uniform(8, 18), t, neon.mix(GLASSC, HOT, 0.7)])
    events.append((t, "payoff", 0))


def preload():
    """a handful of balls already in the top wheel's right-hand buckets, so it's turning in the first frame."""
    global t
    Wl = WHEELS[0]
    k = 0
    for ang in np.linspace(-1.2, 0.3, 4):
        for m in range(PRE // 4):
            rr = Wl.R + BR + 6 + (m % 2) * 2 * BR
            a = ang + (m // 2) * 0.12
            add_balls(np.array([[Wl.cx + rr * math.cos(a), Wl.cy + rr * math.sin(a)]]), np.zeros((1, 2)), [0])
            k += 1


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(BCOLS, BR, glow=2.6, glow_alpha=0.5)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(200)]


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, closed=False):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(40, 0.04), (24, 0.08), (13, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 5)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.95 * alpha); ctx.set_line_width(width * 0.9)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    if closed:
        ctx.close_path()
    ctx.stroke(); ctx.restore()


def glow_dot(x, y, r, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(0.4, *c, a * 0.35); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw_wheel(Wl):
    spd = min(1.0, abs(Wl.om) / OMAX)
    c = neon.mix(Wl.col, (1, 1, 1), 0.25 * spd)
    gk = 0.8 + 0.7 * spd
    cx, cy = Wl.cx, Wl.cy
    # spokes
    for k in range(Wl.K // 2):
        a = Wl.th + 2 * math.pi * k / (Wl.K // 2) + math.pi / Wl.K
        tube([(cx + 22 * math.cos(a), cy + 22 * math.sin(a)), (cx + (Wl.R - 6) * math.cos(a), cy + (Wl.R - 6) * math.sin(a))],
             neon.mix(c, (0.3, 0.3, 0.5), 0.35), 0.55, 3.0, gk)
    # inner hub ring + rim
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for w, a in [(40, 0.04), (22, 0.09), (11, 0.2)]:
        ctx.set_source_rgba(*c, a * gk); ctx.set_line_width(w); ctx.new_path(); ctx.arc(cx, cy, Wl.R, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.6), 0.95); ctx.set_line_width(5.5)
    ctx.new_path(); ctx.arc(cx, cy, Wl.R, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    # faint disc fill
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, Wl.R)
    g.add_color_stop_rgba(0, *c, 0.02); g.add_color_stop_rgba(1, *c, 0.07 + 0.05 * spd)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(g); ctx.arc(cx, cy, Wl.R, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # buckets
    q = Wl.world()
    for k in range(Wl.K):
        a, b = q[2 * k]
        _, cc = q[2 * k + 1]
        tube([tuple(a), tuple(b), tuple(cc)], c, 1.0, 5.0, gk)
    # hub
    glow_dot(cx, cy, 36, c, 0.5)
    ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.9); ctx.set_line_width(3)
    ctx.new_path(); ctx.arc(cx, cy, 20, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.arc(cx, cy, 7, 0, 2 * math.pi); ctx.fill()


def draw_basin(ox, oy):
    hk = heat if payoff_t is None else max(0.0, 1 - (t - payoff_t) * 1.5)
    cwall = neon.mix(GLASSC, HOT, 0.85 * hk ** 1.3)
    for (a, b) in BASIN_WALLS:
        tube([(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy)], cwall, 0.9, 5.0)
    cdoor = neon.mix(GLASSC, HOT, 0.9 * hk ** 1.3)
    pulse = 1.0
    if heat > 0.6 and payoff_t is None:
        pulse += 0.7 * (0.5 + 0.5 * math.sin(t * 22)) * (heat - 0.6) / 0.4
    sag = 7.0 * hk if payoff_t is None else 0.0
    for (a, b) in door_segs():
        mid = ((a[0] + b[0]) / 2 + ox, (a[1] + b[1]) / 2 + oy + sag)
        tube([(a[0] + ox, a[1] + oy), mid, (b[0] + ox, b[1] + oy + sag * 0.6)], cdoor, 1.0, 6.0, pulse)
        glow_dot(a[0] + ox, a[1] + oy, 22, cdoor, 0.4)
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(a[0] + ox, a[1] + oy, 5, 0, 2 * math.pi); ctx.fill()
    # dashed fill line (completely packed = pile up to here)
    if payoff_t is None:
        ctx.save(); ctx.set_dash([14, 14]); ctx.set_line_width(2.5)
        ctx.set_source_rgba(*neon.mix(GLASSC, HOT, hk), 0.35 + 0.3 * hk)
        ctx.move_to(BX0 - 26 + ox, FILL_Y + oy); ctx.line_to(BX1 + 26 + ox, FILL_Y + oy); ctx.stroke(); ctx.restore()


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.9, 0.85, 1.0)
    last = next_drop - BEAT / per_beat(max(0.0, next_drop - 1e-3))
    pulse = max(0.0, 1 - (t - last) / 0.15) if drop_k else 0.0
    glow_dot(x, y, 80, c, 0.25 + 0.3 * pulse)
    ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.95); ctx.set_line_width(5); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x - 34, y - 30); ctx.line_to(x - 12, y); ctx.line_to(x + 12, y); ctx.line_to(x + 34, y - 30); ctx.stroke()
    glow_dot(x, y - 44, 22, BCOLS[colour_at(t)], 0.6)


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix((0.6, 0.35, 1.0), HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, H * 0.6, 0, W / 2, H * 0.6, 1100)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.85, 0.75, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.6 and payoff_t is None:
        shake = 3.0 * (heat - 0.6) / 0.4
    if payoff_t is not None:
        shake = max(shake, 12 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_dropper()
    for (a, b) in FRAME:
        tube([a, b], (0.55, 0.45, 0.85), 0.45, 3.0)
    for Wl in WHEELS:
        draw_wheel(Wl)
    vis = (p[:, 1] < H + 40)
    SPR.draw(ctx, [(x, y) for x, y in p[vis]], list(col[vis]))
    draw_basin(ox, oy)          # glass drawn over the pile so its heat glow stays visible
    lv = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.5
        by.setdefault((c, round(al, 1)), []).append((x, y + 60 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(78)
        txt = f"{len(p)}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1890)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.9, 0.8, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.45 - dtp * 2.8)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        if dtp < 1.2:
            a = 1 - dtp / 1.2
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(GLASSC, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(BMID, BBOT, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
# settle the preload for a moment with the wheel held
_th = [w_.th for w_ in WHEELS]
for _ in range(int(1.0 / dt)):
    physics_step(dt)
    for w_, th0 in zip(WHEELS, _th):
        w_.th, w_.om = th0, 0.0
v[:] = 0
_d0 = np.hypot(p[:, 0] - WHEELS[0].cx, p[:, 1] - WHEELS[0].cy)
_k = _d0 < WHEELS[0].R + WHEELS[0].D + 20
p, v, col, note_cool = p[_k], v[_k], col[_k], note_cool[_k]
t = 0.0
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
events.clear()
for w_ in WHEELS:
    w_.started = False; w_.turns = 0.0

ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

frame = 0
log = []
while True:
    for _ in range(SUB):
        release()
        physics_step(dt)
        if full_t is not None and payoff_t is None:
            heat = min(1.0, heat + dt / max(0.3, payoff_pending - full_t))
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    basin_state()
    if payoff_t is None and full_t is None:
        heat = max(0.0, (basin_ratio / PACK - 0.75) / 0.25 * 0.6)
        if basin_ratio >= PACK:
            full_t = t
            payoff_pending = song.next_bar(t + 2.5)        # the doors creak (heat red, sag, shake) for ~2 bars, give way on the bar
            song.sfx(t, "chime", 0.0, 0.5)
            events.append((t, "full", basin_n))
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), [w_.load for w_ in WHEELS], [round(w_.om, 2) for w_ in WHEELS], basin_n, round(basin_ratio, 2)))
        if DEBUG:
            print(log[-1])
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if not SIM_ONLY:
        draw(); surf.flush()
        if first is None:
            first = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(first); c2.set_source_surface(surf, 0, 0); c2.paint()
        ff.stdin.write(bytes(surf.get_data()))
    frame += 1
    if payoff_t is not None and t >= payoff_t + TAIL:
        break
    if t > float(os.environ.get("TSTOP", "80")):
        break

if ff:
    ff.stdin.close(); ff.wait()
st = [(round(e[0], 1), e[2]) for e in events if e[1] == "start"]
print("seed", SEED, "starts", st, "full", full_t and round(full_t, 2), "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2),
      "drops", drop_k, "max balls", max_n, "turns", [round(w_.turns, 1) for w_ in WHEELS])
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
