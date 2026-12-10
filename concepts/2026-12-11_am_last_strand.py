"""2026-12-11 08:00 — chain-reaction (variation): "Last Strand"   (render: seed 4)
A neon tower of three hanging GLASS BASKETS and a big BASIN, stacked straight above each other. Every basket hangs
from two ropes that run up to bolts on the frame; every rope is a bundle of thin glowing STRANDS (4 / 6 / 8 / 12 per
rope). A dropper drops balls on the beat into the top basket. The weight pulls on the ropes; each strand has its own
(random) strength and glows ice -> amber -> red as its share of the load nears its limit. When the load on a strand
is too much it SNAPS (twang + sparks) and the strands that are left have to carry its share -- so the ropes fray
slowly, then suddenly (fibre-bundle avalanche). Balls landing from a height jolt the ropes (impact load).
When a rope is gone the basket swings down on the other rope (damped pendulum around that corner) and pours its load
into the next, bigger basket; if the overloaded second rope snaps too, the whole basket falls into the next basket and
shatters there. Every dump jolts the next ropes. The basin hangs on the thickest ropes: when it is
completely packed its last strands glow red and shake, and on the bar they give way and the whole basin drops out of
the bottom of the screen. Tail crossfades back to the start.
Sound: balls bouncing on glass = lead notes; strand snap = "snap"; basket shatter = shatter + thump; payoff = accent.

usage: python3 concepts/2026-12-11_am_last_strand.py <seed> [--sim | --audio]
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
BR = float(os.environ.get("BR", "12.5"))
G = 1500.0
TAIL = 3.0
DT = 1.0 / (FPS * SUB)
dt = DT
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
QUIET = "QUIET" in os.environ
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]

# music: random_song(2026121198, avoid=recipes since 11-11) -> cinematic 86 G minor celesta (halftime, strings)
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ("lofi", "C#", "dorian", "harp"), ("tropical", "E", "major", "steeldrum"), ("citypop", "D#", "major", "glass"),
    ("celtic", "B", "mixolydian", "flute"), ("ambient", "C", "lydian", "bell"), ("chiptune", "A", "mixolydian", "square"),
    ("dreamwave", "B", "lydian", "glass"), ("waltz", "A#", "harmonic_minor", "musicbox")]]
song = music.random_song(int(os.environ.get("MSEED", "2026121198")), avoid=RECENT)
BEAT = song.beat
BAR = song.chord_len

# ball strata (every 4 bars): rose -> coral -> amber -> gold -> lime -> mint -> aqua
BCOLS = [(1.0, 0.38, 0.62), (1.0, 0.50, 0.40), (1.0, 0.68, 0.25), (1.0, 0.86, 0.30), (0.72, 1.0, 0.35),
         (0.35, 1.0, 0.72), (0.30, 0.88, 1.0), (0.62, 0.62, 1.0)]
PAL = {"bg": ((0.04, 0.015, 0.05), (0.0, 0.0, 0.02))}
GLASS = (0.72, 0.90, 1.0)
FRAME = (0.62, 0.55, 1.0)
ROPE = (0.96, 0.93, 0.85)
AMBER = (1.0, 0.70, 0.25)
HOT = (1.0, 0.22, 0.25)

DROP_X, DROP_Y = 540.0, 88.0
TIERS = [float(x) for x in os.environ.get("TIERS", "10,25,40").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "1,2,3,4").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
DYN_TAU = float(os.environ.get("DTAU", "0.35"))
DYNK = float(os.environ.get("DYNK", "0.4"))
SPREAD = float(os.environ.get("SPREAD", "0.7"))      # strand strengths uniform in mean*(1 +- SPREAD)
STR = [float(x) for x in os.environ.get("STR", "19.2,31.7,39.8,34.5").split(",")]   # mean strand strength per stage
PRE = [int(x) for x in os.environ.get("PRE", "10,25,35,56").split(",")]
NSTR = [4, 6, 8, 12]
DEAD = [4.0, 8.0, 14.0, 24.0]  # glass weight of each basket (in balls)
PACK = float(os.environ.get("PACK", "0.93"))


class Basket:
    def __init__(self, k, x0, x1, top, bot, anchor_y):
        self.k = k
        self.x0, self.x1, self.top, self.bot = x0, x1, top, bot
        self.anchors = [(52.0, anchor_y), (W - 52.0, anchor_y)]
        self.corners = [(x0, top), (x1, top)]
        self.state = "hang"      # hang -> tip -> fall -> gone
        self.dy, self.vy, self.ang, self.piv = 0.0, 0.0, 0.0, None
        self.n, self.load, self.dyn = 0, 0.0, 0.0
        self.inside_prev = set()
        self.frozen = None       # (indices, local coords) while falling
        self.frags = []
        self.flash = 0.0
        self.fail_t = None
        self.ropes = []
        for side in range(2):
            ax, ay = self.anchors[side]; cx_, cy_ = self.corners[side]
            sin_t = (cy_ - ay) / math.hypot(cx_ - ax, cy_ - ay)
            s = STR[k] * (1 + srng.uniform(-SPREAD, SPREAD, NSTR[k]))
            self.ropes.append(dict(sin=sin_t, s=s, alive=np.ones(NSTR[k], bool), snap_t=np.full(NSTR[k], -9.0),
                                   stress=np.zeros(NSTR[k]), gone_t=None))

    def segs(self):
        if self.state in ("fall", "gone"):
            return []
        pts = self.world([(self.x0, self.top), (self.x0, self.bot), (self.x1, self.bot), (self.x1, self.top)])
        return [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[3])]

    def world(self, pts):
        if self.piv is None or self.ang == 0.0:
            return [(x, y + self.dy) for x, y in pts]
        px, py = self.piv
        ca, sa = math.cos(self.ang), math.sin(self.ang)
        return [(px + (x - px) * ca - (y - py) * sa, py + (x - px) * sa + (y - py) * ca + self.dy) for x, y in pts]

    def inside(self, pos):
        return (pos[:, 0] > self.x0) & (pos[:, 0] < self.x1) & (pos[:, 1] < self.bot) & (pos[:, 1] > self.top - 3 * BR)


srng = np.random.default_rng(SEED + 31)
B = [Basket(0, 430, 650, 330, 470, 175),
     Basket(1, 375, 705, 700, 885, 545),
     Basket(2, 300, 780, 1075, 1300, 925),
     Basket(3, 150, 930, 1455, 1745, 1290)]
BASIN = B[-1]
FULL_Y = BASIN.top + 18      # packed line

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0); rad = np.zeros(0)
frz = np.zeros(0, bool)
RADS = [BR * 0.88, BR, BR * 1.12]
t = 0.0
heat = 0.0
full_t = None
payoff_pending = None
payoff_t = None
sparks, events, build_keys, snaps = [], [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
max_n = 0
SEGS = []
basin_ratio = 0.0


def per_beat(tt):
    b = int(tt / BAR)
    k = sum(1 for tb in TIER_BARS if b >= tb)
    return TIER_N[min(k, len(TIER_N) - 1)]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def add_balls(xy, vv, c):
    global p, v, col, note_cool, rad, frz
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))
    rad = np.append(rad, [RADS[int(rng.integers(3))] for _ in range(len(xy))])
    frz = np.append(frz, np.zeros(len(xy), bool))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        if len(p) and (np.hypot(p[:, 0] - DROP_X, p[:, 1] - DROP_Y - 14) < 2 * BR + 2).any():
            return
        x = DROP_X + rng.uniform(-6, 6)
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-20, 20), 150.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def rebuild_segs():
    SEGS.clear()
    for b in B:
        SEGS.extend(b.segs())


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
        m = (p[:, 0] > lo[0]) & (p[:, 0] < hi[0]) & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1]) & ~frz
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
    global p, v, col, note_cool, tick_cool, max_n, rad, frz
    n = len(p)
    if not n:
        return
    act = ~frz
    v[act, 1] += G * dt
    v[act] -= v[act] * 0.05 * dt
    pp = p.copy()
    p[act] += v[act] * dt
    ia = np.where(act)[0]
    if len(ia) > 1:
        pr = cKDTree(p[ia]).query_pairs(2 * RADS[2] + 1.0, output_type="ndarray")
        i, j = (ia[pr[:, 0]], ia[pr[:, 1]]) if len(pr) else (None, None)
    else:
        i, j = None, None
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
        contact |= seg_push(SEGS, pp, rad + 3.0)
    nv = (p - pp) / dt
    nv[frz] = v[frz]
    spv = np.hypot(v[:, 0], v[:, 1])
    hitw = np.where(contact & (spv > 380) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.75 * spv))[0]
    for ii in hitw:
        if t - note_cool[ii] > 0.4:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 500), vel=min(1.0, 0.3 + spv[ii] / 1600))
    if i is not None and t - tick_cool > 0.14:
        dv = v[:, 1] - nv[:, 1]
        land = np.where((dv > 650) & act)[0]
        if len(land) > 3:
            tick_cool = t
            song.sfx(t, "tick", 0.0, min(0.3, 0.08 + len(land) / 70))
    nv[contact] *= 1 - 0.6 * dt
    nv[act, 1] = np.maximum(nv[act, 1], -300.0)
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = (sp > 1400) & act
    if fast.any():
        nv[fast] *= (1400 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 150) & (p[:, 0] > -150) & (p[:, 0] < W + 150)
    if not keep.all():
        remap = np.cumsum(keep) - 1
        for b in B:
            if b.frozen is not None:
                idx, loc = b.frozen
                ok = keep[idx]
                b.frozen = (remap[idx[ok]], loc[ok])
        p, v, col, note_cool, rad, frz = p[keep], v[keep], col[keep], note_cool[keep], rad[keep], frz[keep]


# ---------------- loads & strands ----------------
def update_loads(fdt):
    """static load = balls inside + glass; dynamic load = impulse of balls arriving from above (decays over DYN_TAU)."""
    global basin_ratio
    if not len(p):
        return
    for b in B:
        if b.state != "hang":
            continue
        ins = b.inside(p) & ~frz
        idx = set(np.where(ins)[0].tolist())
        new = [q for q in idx if q not in b.inside_prev]
        b.inside_prev = idx
        b.n = len(idx)
        for q in new:
            b.dyn += max(0.0, v[q, 1]) / G / DYN_TAU
        b.dyn *= math.exp(-fdt / DYN_TAU)
        b.load = DEAD[b.k] + b.n + DYNK * b.dyn
    # basin fill (lowest column top vs the packed line)
    ins = BASIN.inside(p) & ~frz & (np.hypot(v[:, 0], v[:, 1]) < 250)
    x0, x1 = BASIN.x0 + 14, BASIN.x1 - 14
    lv = []
    for k in range(8):
        a = x0 + (x1 - x0) * k / 8; b_ = x0 + (x1 - x0) * (k + 1) / 8
        m = ins & (p[:, 0] >= a) & (p[:, 0] < b_)
        top = p[m, 1].min() - BR if m.any() else BASIN.bot
        lv.append(float(np.clip((BASIN.bot - top) / (BASIN.bot - FULL_Y), 0, 1.2)))
    basin_ratio = min(lv) * 0.6 + 0.4 * float(np.mean(lv))


def snap_strands(b, hold=False):
    """fibre bundle with equal load sharing inside each rope; returns True if a rope is gone."""
    any_gone = False
    for side, r in enumerate(b.ropes):
        if r["gone_t"] is not None:
            continue
        other = b.ropes[1 - side]
        share = 1.0 if other["gone_t"] is not None else 0.5
        T = b.load * share / max(r["sin"], 0.2)
        while True:
            na = int(r["alive"].sum())
            if na == 0:
                break
            per = T / na
            r["stress"] = np.where(r["alive"], per / r["s"], 0.0)
            weak = np.where(r["alive"] & (r["s"] < per))[0]
            if not len(weak):
                break
            q = weak[np.argmin(r["s"][weak])]
            if hold and na <= 2:
                break
            r["alive"][q] = False; r["snap_t"][q] = t
            snaps.append((t, b.k, side, q))
            ax, ay = b.anchors[side]; cx_, cy_ = b.world([b.corners[side]])[0]
            mx, my = ax + (cx_ - ax) * 0.5, ay + (cy_ - ay) * 0.5
            song.sfx(t, "snap", float((mx - W / 2) / 540), 0.45 + 0.08 * b.k)
            for _ in range(5):
                sparks.append([mx + fx_rng.uniform(-14, 14), my + fx_rng.uniform(-14, 14), fx_rng.uniform(7, 13), t, AMBER])
        if r["alive"].sum() == 0:
            r["gone_t"] = t
            any_gone = True
    return any_gone


def start_tip(b):
    """one rope gone: the basket swings on the other corner, overloading the other rope"""
    gone = [s for s in range(2) if b.ropes[s]["gone_t"] is not None]
    if len(gone) == 2:
        start_fall(b)
        return
    b.state = "tip"
    keep = 1 - gone[0]
    b.piv = b.corners[keep]
    b.tip_dir = 1 if keep == 0 else -1     # pivot at left corner -> right side drops (positive angle)
    b.fail_t = t
    events.append((round(t, 2), "rope", b.k, gone[0]))


def start_fall(b):
    global frz
    b.state = "fall"
    if b.fail_t is None:
        b.fail_t = t
    b.vy = 0.0
    ins = b.inside(p) & ~frz if len(p) else np.zeros(0, bool)
    idx = np.where(ins)[0]
    loc = p[idx].copy()
    b.frozen = (idx, loc)
    frz[idx] = True
    b.base_dy, b.base_ang = b.dy, b.ang
    b.om = 0.9 * getattr(b, "tip_dir", 0)
    rebuild_segs()
    song.sfx(t, "whoosh", 0.0, 0.5 + 0.1 * b.k)
    events.append((round(t, 2), "fall", b.k, len(idx)))


def frozen_world(b, loc):
    """rigid transform of ball positions captured at the fall start (same pivot/rotation/drop as the glass)"""
    if b.piv is None:
        return loc + np.array([0.0, b.dy - b.base_dy])
    px, py = b.piv
    da = b.ang - b.base_ang
    ca, sa = math.cos(da), math.sin(da)
    # loc is in world coords at fall start (with base_ang/base_dy applied); rotate around the moved pivot
    pvx, pvy = px, py + b.base_dy
    x = pvx + (loc[:, 0] - pvx) * ca - (loc[:, 1] - pvy) * sa
    y = pvy + (loc[:, 0] - pvx) * sa + (loc[:, 1] - pvy) * ca + (b.dy - b.base_dy)
    return np.stack([x, y], 1)


def update_baskets(fdt):
    global frz
    for b in B:
        b.flash *= 0.9
        if b.state == "tip":
            el = t - b.fail_t
            # swings down around the corner that still hangs: a damped pendulum that overshoots past its rest angle
            # (centre of mass under the pivot) and pours out its load, then settles hanging from one rope
            th = math.atan2(b.x1 - b.x0, b.bot - b.top)
            b.ang = b.tip_dir * th * (1 - math.cos(3.6 * el) * math.exp(-el / 1.6))
            rebuild_segs()
            if len(p):
                ca, sa = math.cos(-b.ang), math.sin(-b.ang)
                px, py = b.piv
                lx = px + (p[:, 0] - px) * ca - (p[:, 1] - py) * sa
                ly = py + (p[:, 0] - px) * sa + (p[:, 1] - py) * ca
                ins = (lx > b.x0) & (lx < b.x1) & (ly < b.bot) & (ly > b.top - 3 * BR) & ~frz
                b.n = int(ins.sum())
            b.load = DEAD[b.k] + b.n
            # the remaining rope now carries everything
            if snap_strands(b):
                start_fall(b)
        elif b.state == "fall":
            b.vy += G * fdt
            b.dy += b.vy * fdt
            b.ang += b.om * fdt
            idx, loc = b.frozen
            if len(idx):
                p[idx] = frozen_world(b, loc)
                v[idx] = [0.0, b.vy]
            # impact with the next basket's pile or floor
            if b is not BASIN:
                lower = B[b.k + 1]
                bot = max(y for _, y in b.world([(b.x0, b.bot), (b.x1, b.bot)]))
                hit = bot >= lower.bot - 4
                if not hit and len(p):
                    m = (~frz) & lower.inside(p) & (p[:, 0] > b.x0) & (p[:, 0] < b.x1)
                    if m.any() and bot >= p[m, 1].min() - BR:
                        hit = True
                if hit:
                    shatter(b)
            elif b.dy > 900:
                b.state = "gone"
                if len(idx):
                    frz[idx] = False
                b.frozen = None


def shatter(b):
    global frz
    idx, loc = b.frozen
    if len(idx):
        frz[idx] = False
        v[idx, 1] = b.vy * 0.55
        v[idx, 0] = fx_rng.uniform(-60, 60, len(idx))
        for q in idx:
            pass
    pts = b.world([(b.x0, b.top), (b.x0, b.bot), (b.x1, b.bot), (b.x1, b.top)])
    for (a, c) in zip(pts[:-1], pts[1:]):
        for u in np.linspace(0.1, 0.9, 5):
            x = a[0] + (c[0] - a[0]) * u; y = a[1] + (c[1] - a[1]) * u
            ln = math.hypot(c[0] - a[0], c[1] - a[1]) / 6
            b.frags.append([x, y, fx_rng.uniform(-380, 380), fx_rng.uniform(-420, -60), fx_rng.uniform(0, 3), fx_rng.uniform(-9, 9), ln, t])
            sparks.append([x, y, fx_rng.uniform(8, 15), t, GLASS])
    b.state = "gone"; b.frozen = None
    b.flash = 1.0
    song.sfx(t, "shatter", 0.0, 0.7 + 0.1 * b.k)
    song.sfx(t, "thump", 0.0, 0.5 + 0.1 * b.k)
    events.append((round(t, 2), "shatter", b.k, len(idx)))


def progress():
    if payoff_t is not None:
        return 1.0
    nb = sum(1 for b in B[:3] if b.state != "hang")
    return float(np.clip(0.10 + 0.12 * nb + 0.4 * min(1.0, basin_ratio / PACK) + 0.15 * min(1, t / 58), 0, 1))


def preload():
    global t
    for b, n_, pc in zip(B, PRE, [6, 5, 4, 3]):
        x0, x1 = b.x0 + BR + 6, b.x1 - BR - 6
        ncol = int((x1 - x0) / (2 * BR + 1)) + 1
        k, row = 0, 0
        while k < n_:
            for c_ in range(ncol):
                if k >= n_:
                    break
                x = x0 + c_ * (2 * BR + 1) + (BR if row % 2 else 0)
                if x > x1:
                    continue
                y = b.bot - BR - 4 - row * (2 * BR - 2)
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
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.2)) for _ in range(180)]


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, closed=False):
    def path():
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(36, 0.04), (22, 0.08), (12, 0.15), (7, 0.30)]:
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


def stress_col(s):
    s = float(np.clip(s, 0, 1.1))
    c = neon.mix(ROPE, AMBER, min(1.0, max(0.0, (s - 0.35) / 0.4)))
    return neon.mix(c, HOT, min(1.0, max(0.0, (s - 0.75) / 0.25)))


def draw_rope(b, side, ox, oy):
    r = b.ropes[side]
    ax, ay = b.anchors[side]
    if b.state in ("hang", "tip"):
        cx_, cy_ = b.world([b.corners[side]])[0]
    else:
        cx_, cy_ = b.world([b.corners[side]])[0]
    cx_ += ox; cy_ += oy
    dx, dy = cx_ - ax, cy_ - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    n = len(r["s"])
    sp = 5.0
    for q in range(n):
        off = (q - (n - 1) / 2) * sp
        # strands converge at both ends (bundle)
        a0 = (ax + nx * off * 0.25, ay + ny * off * 0.25)
        m1 = (ax + dx * 0.15 + nx * off, ay + dy * 0.15 + ny * off)
        m2 = (ax + dx * 0.85 + nx * off, ay + dy * 0.85 + ny * off)
        a1 = (cx_ + nx * off * 0.25, cy_ + ny * off * 0.25)
        if r["alive"][q] and b.state in ("hang", "tip"):
            s = r["stress"][q]
            c = stress_col(s)
            pulse = 1.0
            if s > 0.85:
                pulse += 0.6 * (0.5 + 0.5 * math.sin(t * 24 + q))
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for w, a in ((10, 0.07), (5.5, 0.16)):
                ctx.set_source_rgba(*c, a * pulse); ctx.set_line_width(w)
                ctx.move_to(*a0); ctx.line_to(*m1); ctx.line_to(*m2); ctx.line_to(*a1); ctx.stroke()
            ctx.restore()
            ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.45), 0.9); ctx.set_line_width(2.2)
            ctx.move_to(*a0); ctx.line_to(*m1); ctx.line_to(*m2); ctx.line_to(*a1); ctx.stroke()
        else:
            # snapped: two frayed ends that recoil toward their attachments and hang
            st = r["snap_t"][q] if r["snap_t"][q] > 0 else (b.fail_t or t)
            el = t - st
            k_ = min(1.0, el / 0.25)
            fade = 0.55 if b.state in ("hang", "tip") else max(0.0, 0.55 - (t - (b.fail_t or t)) * 0.6)
            if fade <= 0:
                continue
            ln = 0.42 * L * (1 - 0.55 * k_)
            droop = 0.6 * k_
            for (ex, ey, sgn) in ((ax, ay, 1), (cx_, cy_, -1)):
                dirx, diry = ux * sgn, uy * sgn
                dirx2 = dirx * (1 - droop); diry2 = diry * (1 - droop) + droop
                nn = math.hypot(dirx2, diry2)
                tx, ty = ex + dirx2 / nn * ln, ey + diry2 / nn * ln
                ctx.set_source_rgba(*neon.mix(ROPE, (0.5, 0.5, 0.6), 0.5), fade * (1.0 if el > 0.25 else 1.0))
                ctx.set_line_width(1.4)
                ctx.move_to(ex + nx * off * 0.25, ey + ny * off * 0.25)
                ctx.curve_to(ex + dirx * ln * 0.5 + nx * off, ey + diry * ln * 0.5 + ny * off,
                             tx + nx * off * 1.5, ty + ny * off * 1.5, tx + nx * off * 2, ty + ny * off * 2)
                ctx.stroke()
            if el < 0.15:
                glow_dot(ax + dx * 0.5, ay + dy * 0.5, 40, AMBER, 0.6 * (1 - el / 0.15))
    glow_dot(ax, ay, 18, FRAME, 0.6)
    ctx.set_source_rgba(*neon.mix(FRAME, (1, 1, 1), 0.6), 1.0); ctx.arc(ax, ay, 6, 0, 2 * math.pi); ctx.fill()


def basket_heat(b):
    if b.state not in ("hang", "tip"):
        return 1.0
    mx = 0.0
    for r in b.ropes:
        if r["gone_t"] is None and r["alive"].any():
            mx = max(mx, float(r["stress"][r["alive"]].max()))
    return mx


def draw_basket(b, ox, oy):
    if b.state == "gone" and not b.frags:
        return
    if b.state != "gone":
        hk = basket_heat(b)
        if b is BASIN:
            hk = max(hk * 0.8, heat)
        c = neon.mix(GLASS, AMBER, min(1, max(0.0, hk - 0.5) / 0.3) * 0.5)
        c = neon.mix(c, HOT, max(0.0, hk - 0.8) / 0.2 * 0.85)
        pts = b.world([(b.x0, b.top), (b.x0, b.bot), (b.x1, b.bot), (b.x1, b.top)])
        pts = [(x + ox, y + oy) for x, y in pts]
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*c, 0.05 + 0.05 * hk)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.close_path(); ctx.fill(); ctx.restore()
        tube(pts, c, 0.95, 5.0 + 0.6 * b.k, 1.0 + 0.5 * b.flash)
        for q in (0, 3):
            glow_dot(*pts[q], 12, c, 0.5)
        if b is BASIN and b.state == "hang":
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([14, 11]); ctx.set_line_width(3)
            ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.35), 0.35 + 0.3 * min(1, basin_ratio))
            ctx.move_to(b.x0 + 12 + ox, FULL_Y + oy); ctx.line_to(b.x1 - 12 + ox, FULL_Y + oy); ctx.stroke(); ctx.restore()
    keep = []
    for f in b.frags:
        x, y, vx, vy, ang, om, ln, st = f
        dtf = t - st
        al = max(0.0, 1 - dtf / 1.4)
        if al <= 0:
            continue
        keep.append(f)
        cx_ = x + vx * dtf; cy_ = y + vy * dtf + 0.5 * G * dtf * dtf
        a = ang + om * dtf
        tube([(cx_ - ln / 2 * math.cos(a), cy_ - ln / 2 * math.sin(a)), (cx_ + ln / 2 * math.cos(a), cy_ + ln / 2 * math.sin(a))],
             neon.mix(GLASS, (1, 1, 1), 0.2), al, 3.5)
    b.frags[:] = keep


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.95, 0.85, 1.0)
    last = next_drop - BEAT / per_beat(max(0.0, next_drop - 1e-3))
    pulse = max(0.0, 1 - (t - last) / 0.15) if drop_k else 0.0
    glow_dot(x, y, 80, c, 0.22 + 0.3 * pulse)
    ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.95); ctx.set_line_width(5); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x - 34, y - 30); ctx.line_to(x - 12, y); ctx.line_to(x + 12, y); ctx.line_to(x + 34, y - 30); ctx.stroke()
    glow_dot(x, y - 44, 22, BCOLS[colour_at(t)], 0.6)


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix((0.75, 0.35, 1.0), HOT, max(0.0, heat - 0.4) / 0.6 * 0.7)
    rg = cairo.RadialGradient(W / 2, H * 0.62, 0, W / 2, H * 0.62, 1100)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.85, 0.8, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # frame posts
    for x in (52, W - 52):
        tube([(x, 140), (x, 1790)], FRAME, 0.55, 4.5)
    tube([(52, 140), (W - 52, 140)], FRAME, 0.4, 4.0)
    shake = 0.0
    if heat > 0.5 and payoff_t is None:
        shake = 3.5 * (heat - 0.5) / 0.5
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) * 0.5 if shake > 0 else 0.0
    draw_dropper()
    for b in B:
        if b.state in ("hang", "tip") or (b.fail_t is not None and t - b.fail_t < 1.2):
            for side in range(2):
                draw_rope(b, side, ox if b is BASIN else 0.0, oy if b is BASIN else 0.0)
    for b in B:
        draw_basket(b, ox if b is BASIN else 0.0, oy if b is BASIN else 0.0)
    for k_, rr in enumerate(RADS):
        vis = (p[:, 1] < H + 40) & (np.abs(rad - rr) < 0.01)
        sh = np.zeros_like(p)
        if shake > 0:
            inb = BASIN.inside(p) & vis
            sh[inb] = [ox, oy]
        q = p + sh
        SPRS[k_].draw(ctx, [(x, y) for x, y in q[vis]], list(col[vis]))
    lv = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = lv
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.5
        neon.sparkles(ctx, [(x, y - 30 * (t - st), sz * (0.5 + al))], neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(74)
        txt = f"{len(p)}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1880)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.95, 0.9, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.45 - dtp * 2.8)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    # the last strands give way on the bar, both ropes at once
    for side, r in enumerate(BASIN.ropes):
        for q in np.where(r["alive"])[0]:
            r["alive"][q] = False; r["snap_t"][q] = t + 0.0
            song.sfx(t + 0.01 * q, "snap", -0.6 if side == 0 else 0.6, 0.8)
        r["gone_t"] = t
        ax, ay = BASIN.anchors[side]
        for _ in range(12):
            sparks.append([ax + fx_rng.uniform(-30, 30), ay + fx_rng.uniform(-30, 30), fx_rng.uniform(9, 16), t, AMBER])
    BASIN.fail_t = t
    start_fall(BASIN)
    song.sfx(t, "thump", 0.0, 0.9)


rebuild_segs()
preload()
sparks.clear(); events.clear(); snaps.clear()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
for b in B:
    b.inside_prev = set(np.where(b.inside(p))[0].tolist())

ff = None
if not SIM_ONLY:
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                           "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)

frame = 0
log = []
FDT = 1.0 / FPS
while True:
    for _ in range(SUB):
        release()
        physics_step(dt)
        if full_t is not None and payoff_t is None:
            heat = min(1.0, heat + dt / max(0.3, payoff_pending - full_t))
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    update_loads(FDT)
    for b in B:
        if b.state == "hang":
            hold = b is BASIN
            gone = snap_strands(b, hold=hold)
            if gone:
                start_tip(b)
    if payoff_t is None and full_t is None:
        bh = basket_heat(BASIN)
        heat = max(0.0, (basin_ratio / PACK - 0.7) / 0.3 * 0.5)
        # basin: packed (every column at the dashed line) or its ropes are down to the last strands
        last = any(r["alive"].sum() <= 2 for r in BASIN.ropes)
        if last or (basin_ratio >= PACK and os.environ.get("PACKTRIG")):
            full_t = t
            payoff_pending = song.next_bar(t + float(os.environ.get("PGAP", "1.2")))
            events.append((round(t, 2), "full", BASIN.n, round(basin_ratio, 2), [int(r["alive"].sum()) for r in BASIN.ropes]))
    update_baskets(FDT)
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), [b.n for b in B], [round(b.load, 1) for b in B],
                    [[int(r["alive"].sum()) for r in b.ropes] for b in B], round(basin_ratio, 2)))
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
sn = [round(s[0], 1) for s in snaps]
print("seed", SEED, "full", full_t and round(full_t, 2), "payoff", payoff_t and round(payoff_t, 2), "dur", round(t, 2),
      "drops", drop_k, "max", max_n, "falls", [(e[0], e[2], e[3]) for e in events if e[1] == "fall"],
      "first snaps", sn[:6], "nsnaps", len(sn))
if not QUIET:
    for e in events:
        print(" ", e)
    for row in log[::4]:
        print(" ", row)
print("music", song.recipe_str())
if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
