"""2026-12-09 08:00 — chain-reaction (variation): "Dam Cascade"
A zigzag of three terraced neon RESERVOIRS above a big LAKE, each held shut by a glass DAM on its downhill side.
The balls behave like water (frictionless, they flow and settle level). A dropper drops balls on the beat into the top
reservoir. Every dam has a visible strength: its glass thickness and a dashed LIMIT line across its reservoir (thicker
dam = higher line). As the level rises the pressure bows the dam outwards and heats it ice -> amber -> red; when the
level reaches the line the dam bursts (shards fly with the flood) and the whole reservoir floods out over the edge and
pours down into the next, bigger reservoir, where the wave crashes in; a burst dam stays open, so later balls run
straight through it as a waterfall. The lake's great dam is the strongest: when the lake is packed to its line
everywhere the dam glows red and shakes, and on the bar it bursts and the lake pours out to the right; tail loops back.
Sound: balls bouncing on walls/floors = music (song.note); dam burst = shatter + whoosh; flood landing = thump/tick;
payoff = accent.

usage: python3 concepts/2026-12-09_am_dam_cascade.py <seed> [--sim | --audio]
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
# random_song(2026120917, avoid=all posted recipes since 11-18 up to 12-08 pm celtic) -> ambient 81 C lydian bell
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
    ("musicbox", "B", "major", "musicbox"), ("kpop_bright", "G#", "major", "bell"), ("desert", "E", "harmonic_minor", "pluck"),
    ("jazzhop", "D", "major", "ep"), ("synthwave", "A#", "minor", "glass"), ("lofi", "C#", "dorian", "harp"),
    ("tropical", "E", "major", "steeldrum"), ("citypop", "D#", "major", "glass"), ("celtic", "B", "mixolydian", "flute")]]
song = music.random_song(int(os.environ.get("MSEED", "2026120917")), avoid=RECENT)
assert song.genre == "ambient" and song.bpm == 81, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

# water strata (change every 4 bars): deep blue -> azure -> cyan -> aqua -> seafoam -> ice -> periwinkle
BCOLS = [(0.28, 0.45, 1.0), (0.22, 0.70, 1.0), (0.20, 0.92, 1.0), (0.30, 1.0, 0.82), (0.55, 1.0, 0.70),
         (0.72, 0.88, 1.0), (0.55, 0.52, 1.0)]
PAL = {"bg": ((0.01, 0.02, 0.06), (0.0, 0.004, 0.02)), "ring": (1.0, 0.7, 0.4), "balls": BCOLS, "accent": (1, 1, 1)}
ROCK = (1.0, 0.66, 0.36)       # cliffs / floors: warm sandstone neon
GLASS = (0.78, 0.94, 1.0)      # dams: ice glass
AMBER = (1.0, 0.72, 0.25)
HOT = (1.0, 0.22, 0.25)

DROP_X, DROP_Y = 230.0, 92.0
TIERS = [float(x) for x in os.environ.get("TIERS", "6,16,27,38,48").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "2,3,4,5,6,7").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
LIM = [float(x) for x in os.environ.get("LIM", "0.62,0.55,0.9").split(",")]   # limit line as fraction of dam height
PRE = [int(x) for x in os.environ.get("PRE", "86,10,0,250").split(",")]
PACK = float(os.environ.get("PACK", "0.97"))
CALM = float(os.environ.get("CALM", "0"))
JIT = float(os.environ.get("JIT", "0"))


class Res:
    """a reservoir: back wall (cliff) at bx, floor sloping down towards the dam at dx (side +1 = dam on the right)."""
    def __init__(self, bx, dx, top, yb, yd, thick, lim, lake=False):
        self.bx, self.dx, self.top, self.yb, self.yd = bx, dx, top, yb, yd
        self.s = 1 if dx > bx else -1
        self.thick, self.limf, self.lake = thick, lim, lake
        self.ylim = yd - (yd - top) * lim          # limit line (at the dam)
        self.broke_t = None
        self.level = 0.0                           # 0..1 of the limit
        self.flash = 0.0
        self.n = 0
        self.frags = []

    def floor_y(self, x):
        u = (x - self.bx) / (self.dx - self.bx)
        return self.yb + (self.yd - self.yb) * u

    def segs(self):
        out = [((self.bx, self.top), (self.bx, self.yb)), ((self.bx, self.yb), (self.dx, self.yd))]
        if self.broke_t is None:
            out.append(((self.dx, self.top), (self.dx, self.yd)))
        return out

    def inside(self, pos):
        x0, x1 = min(self.bx, self.dx), max(self.bx, self.dx)
        fy = self.floor_y(pos[:, 0])
        return (pos[:, 0] > x0) & (pos[:, 0] < x1) & (pos[:, 1] < fy + 2) & (pos[:, 1] > self.top - 3 * BR)


#          back  dam   top   yb    yd   thick lim
RES = [Res(70, 520, 165, 318, 352, 9, LIM[0]),
       Res(1010, 440, 465, 668, 708, 13, LIM[1]),
       Res(70, 640, 845, 1050, 1094, 17, LIM[2]),
       Res(105, 965, 1225, 1690, 1722, 26, 0.0, lake=True)]
LAKE = RES[-1]
LAKE_FILL_Y = float(os.environ.get("LFY", "1360"))
LAKE.ylim = LAKE_FILL_Y

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)
fx_jit = np.random.default_rng(SEED + 99)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0); rad = np.zeros(0)
RADS = [BR * 0.84, BR, BR * 1.16]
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
lake_ratio = 0.0
SEGS = []


def per_beat(tt):
    b = int(tt / BAR)
    k = sum(1 for tb in TIER_BARS if b >= tb)
    return TIER_N[min(k, len(TIER_N) - 1)]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def progress():
    if payoff_t is not None:
        return 1.0
    nb = sum(1 for r in RES[:3] if r.broke_t is not None)
    return float(np.clip(0.08 + 0.10 * nb + 0.42 * min(1.0, lake_ratio / PACK) + 0.2 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool, rad
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))
    rad = np.append(rad, [RADS[int(rng.integers(3))] for _ in range(len(xy))])


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        if len(p) and (np.hypot(p[:, 0] - DROP_X, p[:, 1] - DROP_Y - 14) < 2 * BR + 2).any():
            return
        x = DROP_X + rng.uniform(-5, 5)
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-15, 15), 150.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def rebuild_segs():
    SEGS.clear()
    for r in RES:
        SEGS.extend(r.segs())


def seg_push(segs, pp, RA):
    global p
    R = float(RA.max()) if len(RA) else BR
    contact = np.zeros(len(p), bool)
    if not len(p):
        return contact
    for (a, b) in segs:
        a = np.asarray(a, float); b = np.asarray(b, float)
        ab = b - a
        L2 = ab @ ab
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
        Ri = RA[idx]
        hit = dist < Ri
        crossed = (side_prev != side_now) & (side_prev != 0) & (u > 0) & (u < 1)
        if not (hit.any() or crossed.any()):
            continue
        dirv = np.where(dist[:, None] > 1e-6, d / np.maximum(dist, 1e-6)[:, None], nrm[None, :])
        dirv[crossed] = nrm * side_prev[crossed, None]
        depth = np.where(crossed, Ri + dist, Ri - dist)
        sel = hit | crossed & (dist < 2 * Ri)
        p[idx[sel]] += dirv[sel] * depth[sel, None]
        contact[idx[sel]] = True
    return contact


def physics_step(dt):
    global p, v, col, note_cool, tick_cool, max_n, rad
    n = len(p)
    if not n:
        return
    v[:, 1] += G * dt
    v -= v * 0.05 * dt
    pp = p.copy()
    p += v * dt
    pairs = cKDTree(p).query_pairs(2 * RADS[2] + 1.0, output_type="ndarray") if n > 1 else np.zeros((0, 2), int)
    i, j = (pairs[:, 0], pairs[:, 1]) if len(pairs) else (None, None)
    contact = np.zeros(n, bool)
    if i is not None:
        rsum = rad[i] + rad[j]
    for it in range(ITERS):
        if i is not None:
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = rsum - dist
            m = over > 0
            if m.any():
                corr = (d[m] / dist[m, None]) * (over[m] * 0.5)[:, None]
                np.add.at(p, i[m], -corr); np.add.at(p, j[m], corr)
        contact |= seg_push(SEGS, pp, rad + 4.0)
    nv = (p - pp) / dt
    spv = np.hypot(v[:, 0], v[:, 1])
    hitw = np.where(contact & (spv > 380) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.75 * spv))[0]
    for ii in hitw:
        if t - note_cool[ii] > 0.4:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 500), vel=min(1.0, 0.3 + spv[ii] / 1600))
    if i is not None:
        cnt = np.bincount(np.concatenate([i, j]), minlength=n)
        calm = (cnt >= 5)
        nv[calm] *= 1 - CALM * dt
        if JIT > 0:
            busy = np.where(cnt >= 3)[0]
            nv[busy] += fx_jit.normal(0, JIT, (len(busy), 2))
        if t - tick_cool > 0.14:
            dv = v[:, 1] - nv[:, 1]
            land = np.where(dv > 650)[0]
            if len(land) > 3:
                tick_cool = t
                song.sfx(t, "tick", 0.0, min(0.3, 0.08 + len(land) / 70))
                if len(land) > 14:
                    song.sfx(t, "thump", float((p[land, 0].mean() - W / 2) / 500), min(0.5, 0.12 + len(land) / 110))
    nv[contact] *= 1 - 0.6 * dt
    nv[:, 1] = np.maximum(nv[:, 1], -300.0)
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = sp > 1300
    if fast.any():
        nv[fast] *= (1300 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 120) & (p[:, 0] > -150) & (p[:, 0] < W + 150)
    if not keep.all():
        p, v, col, note_cool, rad = p[keep], v[keep], col[keep], note_cool[keep], rad[keep]


NBIN = 6
def res_level(r):
    """level of the settled water: lowest column top across the reservoir (every column must reach the line)."""
    if not len(p):
        return 0.0
    inb = r.inside(p)
    r.n = int(inb.sum())
    slow = inb & (np.hypot(v[:, 0], v[:, 1]) < 260)
    x0, x1 = min(r.bx, r.dx) + 12, max(r.bx, r.dx) - 12
    lv = []
    for k in range(NBIN):
        a = x0 + (x1 - x0) * k / NBIN; b = x0 + (x1 - x0) * (k + 1) / NBIN
        m = slow & (p[:, 0] >= a) & (p[:, 0] < b)
        fy = r.floor_y((a + b) / 2)
        ylim = r.ylim + (fy - r.yd)
        top = p[m, 1].min() - BR if m.any() else fy
        lv.append(float(np.clip((fy - top) / (fy - ylim), 0, 1.2)))
    return min(lv) * 0.6 + 0.4 * float(np.mean(lv))


def burst(r, big=False):
    r.broke_t = t
    r.flash = 1.0
    rebuild_segs()
    k = RES.index(r)
    song.sfx(t, "shatter", float((r.dx - W / 2) / 500), 0.55 + 0.1 * k if not big else 0.9)
    song.sfx(t + 0.02, "whoosh", float((r.dx - W / 2) / 500), 0.35 + 0.1 * k if not big else 0.8)
    if big:
        song.sfx(t, "thump", 0.3, 0.9)
    nsh = 10 + 3 * k
    for q in range(nsh):
        u = (q + 0.5) / nsh
        y = r.top + (r.yd - r.top) * u
        sp_ = fx_rng.uniform(150, 420) * (0.5 + u)
        r.frags.append([r.dx, y, r.s * sp_, fx_rng.uniform(-200, 40), fx_rng.uniform(0, 3), fx_rng.uniform(-8, 8),
                        (r.yd - r.top) / nsh * fx_rng.uniform(0.7, 1.2), t])
        sparks.append([r.dx, y, fx_rng.uniform(8, 16), t, neon.mix(GLASS, HOT, 0.5)])
    # the water behind it surges out: balls near the dam get the push of the released pressure
    if len(p):
        near = r.inside(p) & (np.abs(p[:, 0] - r.dx) < 90)
        v[near, 0] += r.s * fx_rng.uniform(80, 200, near.sum())
    events.append((t, "burst", k, r.n))
    if DEBUG:
        print(f"  t={t:5.2f} burst dam {k} n={r.n}")


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    burst(LAKE, big=True)


def preload():
    global t
    for r, n_, pc in zip(RES, PRE, [5, 4, 3, 2]):
        x0, x1 = min(r.bx, r.dx) + BR + 8, max(r.bx, r.dx) - BR - 8
        ncol = int((x1 - x0) / (2 * BR + 1)) + 1
        k, row = 0, 0
        while k < n_:
            for c_ in range(ncol):
                if k >= n_:
                    break
                x = x0 + c_ * (2 * BR + 1) + (BR if row % 2 else 0)
                if x > x1:
                    continue
                y = max(r.yb, r.yd) - BR - 4 - row * (2 * BR - 2)
                add_balls(np.array([[x, y]]), np.zeros((1, 2)), [pc])
                k += 1
            row += 1
    for _ in range(int(1.5 / dt)):
        physics_step(dt)
    v[:] = 0
    t = 0.0


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPRS = [neon.BallSprites(BCOLS, rr, glow=2.6, glow_alpha=0.5) for rr in RADS]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.2)) for _ in range(200)]


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, closed=False, curve=None):
    def path():
        ctx.move_to(*pts[0])
        if curve is not None:
            ctx.curve_to(*curve[0], *curve[1], *pts[1])
        else:
            for q in pts[1:]:
                ctx.line_to(*q)
        if closed:
            ctx.close_path()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(40, 0.04), (24, 0.08), (13, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 5)
        path(); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.95 * alpha); ctx.set_line_width(width * 0.9)
    path(); ctx.stroke(); ctx.restore()


def glow_dot(x, y, r, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(0.4, *c, a * 0.35); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def dam_load(r):
    if r.lake:
        return 1.0 if full_t is not None else min(0.99, lake_ratio / PACK)
    return min(1.0, r.level)


def draw_res(r, ox, oy):
    # cliff + floor (rock)
    tube([(r.bx + ox, r.top + oy), (r.bx + ox, r.yb + oy), (r.dx + ox, r.yd + oy)], ROCK, 0.95, 5.5)
    glow_dot(r.bx + ox, r.top + oy, 14, ROCK, 0.4)
    # little rock ledge under the dam
    tube([(r.dx - r.s * 6 + ox, r.yd + oy), (r.dx + r.s * (r.thick * 0.5 + 6) + ox, r.yd + 4 + oy)], ROCK, 0.85, 4.5)
    L = dam_load(r)
    hk = max(0.0, (L - 0.5) / 0.5)
    if r.lake:
        hk = max(hk * 0.7, heat)
    c = neon.mix(GLASS, AMBER, min(1, hk * 1.4) ** 1.2 * 0.55)
    c = neon.mix(c, HOT, max(0.0, hk - 0.55) / 0.45 * 0.9)
    if r.broke_t is None:
        pulse = 1.0 + 0.6 * r.flash
        if hk > 0.75:
            pulse += 0.5 * (0.5 + 0.5 * math.sin(t * 20)) * (hk - 0.75) / 0.25
        bulge = r.s * (2 + 16 * L * L) * (1.4 if r.lake else 1.0)
        top_y, bot_y = r.top + oy, r.yd + oy
        x = r.dx + r.s * r.thick / 2 + ox
        sh = (fx_rng.uniform(-1, 1) * 2.5 * (hk - 0.85) / 0.15) if hk > 0.85 and not r.lake else 0.0
        x += sh
        # glass slab: two faces, bowed outwards by the pressure (hydrostatic: most at the bottom third)
        for face, a in ((-r.thick / 2, 0.75), (r.thick / 2, 1.0)):
            xf = x + r.s * face
            tube([(xf, top_y), (xf, bot_y)], c, a, 4.0 + 0.1 * r.thick, pulse,
                 curve=[(xf + bulge * 0.6, top_y + (bot_y - top_y) * 0.45), (xf + bulge * 1.15, top_y + (bot_y - top_y) * 0.8)])
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*c, 0.10 + 0.12 * hk)
        ctx.rectangle(min(x - r.thick / 2, x + r.thick / 2), top_y, r.thick, bot_y - top_y); ctx.fill(); ctx.restore()
        tube([(x - r.thick / 2 - 2, top_y), (x + r.thick / 2 + 2, top_y)], c, 0.9, 4.0, pulse)
        # limit line across the reservoir (parallel to the floor)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([14, 11]); ctx.set_line_width(3)
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.35), 0.35 + 0.35 * hk)
        yl_d = r.ylim + oy
        yl_b = r.ylim + (r.yb - r.yd) + oy
        ctx.move_to(r.bx + r.s * 10 + ox, yl_b); ctx.line_to(r.dx - r.s * 8 + ox, yl_d); ctx.stroke(); ctx.restore()
        glow_dot(r.dx + ox, yl_d, 14, c, 0.3 + 0.4 * hk)
    for f in r.frags:
        x, y, vx, vy, ang, om, ln, st = f
        dtf = t - st
        cx_ = x + vx * dtf; cy_ = y + vy * dtf + 0.5 * G * dtf * dtf
        a = ang + om * dtf
        al = max(0.0, 1 - dtf / 1.5)
        if al > 0:
            tube([(cx_ - ln / 2 * math.cos(a), cy_ - ln / 2 * math.sin(a)), (cx_ + ln / 2 * math.cos(a), cy_ + ln / 2 * math.sin(a))],
                 neon.mix(GLASS, HOT, 0.4), al, 4.0)


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.85, 0.92, 1.0)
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
    gc = neon.mix((0.25, 0.6, 1.0), HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, H * 0.66, 0, W / 2, H * 0.66, 1100)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.7, 0.85, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.6 and payoff_t is None:
        shake = 3.5 * (heat - 0.6) / 0.4
    if payoff_t is not None:
        shake = max(0.0, 10 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_dropper()
    for r in RES:
        draw_res(r, ox if r.lake else 0.0, oy if r.lake else 0.0)
    for k_, rr in enumerate(RADS):
        vis = (p[:, 1] < H + 40) & (np.abs(rad - rr) < 0.01)
        SPRS[k_].draw(ctx, [(x, y) for x, y in p[vis]], list(col[vis]))
    lv = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.5
        by.setdefault((c, round(al, 1)), []).append((x, y - 30 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(74)
        txt = f"{len(p)}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1880)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.85, 0.92, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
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
            ctx.set_source_rgba(*neon.mix(GLASS, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(LAKE.dx, (LAKE.top + LAKE.yd) / 2, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


rebuild_segs()
preload()
sparks.clear(); events.clear()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1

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
    for r in RES:
        r.flash *= 0.86
        if not r.lake:
            r.level = res_level(r) if r.broke_t is None else 0.0
            if r.broke_t is None and r.level >= 1.0:
                burst(r)
        else:
            lake_ratio = res_level(r)
    if payoff_t is None and full_t is None:
        heat = max(0.0, (lake_ratio / PACK - 0.75) / 0.25 * 0.55)
        if lake_ratio >= PACK:
            full_t = t
            payoff_pending = song.next_bar(t + float(os.environ.get("PGAP", "1.4")))
            song.sfx(t, "chime", 0.0, 0.5)
            events.append((t, "full", LAKE.n))
            print("FULL at", round(t, 2), "lake n", LAKE.n)
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), [r.n for r in RES], [round(r.level, 2) for r in RES[:3]], round(lake_ratio, 2)))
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
bursts = [(round(e[0], 1), e[2], e[3]) for e in events if e[1] == "burst"]
print("seed", SEED, "full", full_t and round(full_t, 2), "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2),
      "drops", drop_k, "max balls", max_n, "bursts", bursts, "lake n", LAKE.n)
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
