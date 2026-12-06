"""2026-12-07 08:00 — chain-reaction (variation of Spring Scales / Counterweight Lifts): "Steelyard Cascade"
A zigzag tower of three STEELYARDS (unequal-arm balances) and a big glass basin. Each steelyard is a neon beam on a
fulcrum: the long arm carries a glass bucket, the short arm a heavy glowing glass WEIGHT (short arm + big weight =
long arm + small load: torque). A dropper drops balls on the beat into the top bucket; as the load's torque nears the
weight's, the beam tips and the bucket sinks towards a glowing PIN (the beam angle and the dotted gap are the gauge;
the weight block fills with light as the load approaches it). Bucket touches the pin -> the latch releases its two
trapdoors, the load drops into the next, bigger bucket, the empty bucket swings back up and its doors close.
A dump landing in a bucket that is already well loaded makes it overshoot onto its pin at once -> chain trips.
The basin rests on the ends of two steelyards (one each side). When it is completely packed (every column up to the
dashed line) both weights are beaten, the glass heats red and shakes, and on the bar it tips both beams, drops onto
the floor buffers, the impact smashes its floor and everything falls out of the bottom; tail loops to the start.
Sound: balls bouncing on bucket walls = music (song.note); bucket hitting its pin = chime + thump; doors = whoosh;
pile landing = tick; payoff = accent + whoosh, impact = shatter + thump.

usage: python3 concepts/2026-12-07_am_steelyard_cascade.py <seed> [--sim | --audio]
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
BR = float(os.environ.get("BR", "13"))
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
# random_song(2026120708, avoid=posted recipes up to 12-06 pm synthwave) -> lofi 81 C# dorian harp
RECENT = [("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
          ("musicbox", "B", "major", "musicbox"), ("kpop_bright", "G#", "major", "bell"),
          ("desert", "E", "harmonic_minor", "pluck"), ("jazzhop", "D", "major", "ep"), ("synthwave", "A#", "minor", "glass")]
song = music.random_song(int(os.environ.get("MSEED", "2026120708")),
                         avoid=[dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in RECENT])
assert song.genre == "lofi", song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

# strata colours (change every 4 bars): aurora lime -> mint -> aqua -> sky -> periwinkle -> lilac -> rose
BCOLS = [(0.60, 1.0, 0.45), (0.30, 1.0, 0.70), (0.25, 0.92, 1.0), (0.38, 0.72, 1.0), (0.58, 0.60, 1.0),
         (0.82, 0.55, 1.0), (1.0, 0.58, 0.82)]
PAL = {"bg": ((0.012, 0.035, 0.045), (0.0, 0.005, 0.02)), "ring": (1.0, 0.7, 0.6), "balls": BCOLS, "accent": (1, 1, 1)}
MACH = (1.0, 0.60, 0.55)      # buckets: rose-gold neon
BEAM = (1.0, 0.88, 0.70)      # beams + fulcrums: champagne
WTC = (1.0, 0.76, 0.30)       # weight light: gold
HOT = (1.0, 0.22, 0.25)
PINC = (1.0, 0.92, 0.60)

DROP_X, DROP_Y = 540.0, 105.0
TIERS = [float(x) for x in os.environ.get("TIERS", "8,19,31,43").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "1,2,3,4,4").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
FULLN = float(os.environ.get("FULLN", "290"))
PACK = float(os.environ.get("PACK", "0.97"))
PRE = [int(x) for x in os.environ.get("PRE", "10,26,44,60").split(",")]
CAPS = [float(x) for x in os.environ.get("CAPS", "12,32,58").split(",")]
N0K = float(os.environ.get("N0K", "0.55"))        # bucket leaves its top stop at N0K * cap
BRAKE = float(os.environ.get("BRAKE", "2.2"))     # fulcrum damping
IMP = float(os.environ.get("IMP", "0.5"))


class Pan:
    """a bucket riding on the long arm of a steelyard (side = +1: fulcrum on the left)."""
    def __init__(self, cx, top0, wt, wb, d, cap, D, mc, side, La, Lw, basin=False):
        self.cx0, self.top0, self.wt, self.wb, self.d = cx, top0, wt, wb, d
        self.cap, self.D, self.mc, self.s, self.La, self.Lw = cap, D, mc, side, La, Lw
        self.basin = basin
        self.y, self.vy = 0.0, 0.0
        self.door, self.open = 0.0, False
        self.n = 0
        self.flash = 0.0
        self.bump = 0.0
        self.trips = 0
        self.hold = False
        self.down = False
        self.E0y = top0 + d                         # bucket bottom at rest (top stop)
        self.py = self.E0y + D / 2                  # fulcrum height (beam level at mid travel)
        self.s0 = -(D / 2) / La
        if not basin:
            self.px = cx - side * wb / 2 - side * La
        self.wmass = cap * La / Lw                  # the weight that balances `cap` balls

    def theta(self):
        return math.asin(max(-0.99, min(0.99, self.s0 + self.y / self.La)))

    def ends(self):
        """[(fulcrum, beam end at the bucket, weight end)] — one beam, or two for the basin."""
        th = self.theta()
        c, s_ = math.cos(th), math.sin(th)
        out = []
        if self.basin:
            for sd in (-1, 1):
                ex = self.cx0 + sd * self.wb / 2
                px = ex + sd * self.La
                out.append(((px, self.py), (px - sd * self.La * c, self.py + self.La * s_),
                            (px + sd * self.Lw * c, self.py - self.Lw * s_), sd))
        else:
            px = self.px
            out.append(((px, self.py), (px + self.s * self.La * c, self.py + self.La * s_),
                        (px - self.s * self.Lw * c, self.py - self.Lw * s_), -self.s))
        return out

    def corners(self):
        if self.basin:
            y = self.top0 + self.d + self.y
            bl, br_ = (self.cx0 - self.wb / 2, y), (self.cx0 + self.wb / 2, y)
        else:
            E = self.ends()[0][1]
            if self.s > 0:
                bl, br_ = E, (E[0] + self.wb, E[1])
            else:
                bl, br_ = (E[0] - self.wb, E[1]), E
        dw = (self.wt - self.wb) / 2
        return ((bl[0] - dw, bl[1] - self.d), bl, br_, (br_[0] + dw, br_[1] - self.d))

    def segs(self):
        tl, bl, br_, tr = self.corners()
        L = self.wb / 2 - 0.5
        a = self.door
        dl = (bl, (bl[0] + L * math.cos(a), bl[1] + L * math.sin(a)))
        dr = (br_, (br_[0] - L * math.cos(a), br_[1] + L * math.sin(a)))
        return [(tl, bl), (br_, tr), dl, dr]

    def inside(self, pos):
        tl, bl, br_, tr = self.corners()
        y0 = tl[1]
        cx = (bl[0] + br_[0]) / 2
        yy = pos[:, 1]
        u = np.clip((yy - y0) / self.d, 0, 1)
        half = self.wt / 2 * (1 - u) + self.wb / 2 * u
        return (yy > y0 - 1.6 * BR) & (yy < y0 + self.d + 4) & (np.abs(pos[:, 0] - cx) < half + 4)

    def gauge(self):
        if self.basin:
            return 1.0 if full_t is not None else min(0.985, self.n / self.cap)
        return float(np.clip(self.n / self.cap, 0, 1))


#            cx   top0  wt   wb   d    cap       D    mc  side La   Lw
PANS = [Pan(540, 205, 220, 110, 100, CAPS[0], 110, 3, +1, 240, 120),
        Pan(540, 485, 330, 170, 140, CAPS[1], 130, 6, -1, 255, 105),
        Pan(540, 855, 460, 230, 170, CAPS[2], 140, 10, +1, 230, 100),
        Pan(540, 1300, 800, 640, 290, FULLN, 70, 30, 0, 95, 80, basin=True)]
BASIN = PANS[-1]
FILL_DY = 22.0

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0); where = np.zeros(0, int)
t = 0.0
heat = 0.0
full_t = None
payoff_pending = None
payoff_t = None
broke_t = None
sparks, events, build_keys = [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
max_n = 0
basin_ratio = 0.0
frags = []
strays = []


def per_beat(tt):
    b = int(tt / BAR)
    k = 0
    for tb in TIER_BARS:
        if b >= tb:
            k += 1
    return TIER_N[min(k, len(TIER_N) - 1)]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def progress():
    if payoff_t is not None:
        return 1.0
    return float(np.clip(0.08 + 0.62 * min(1.0, basin_ratio / PACK) + 0.30 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool, where
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))
    where = np.append(where, np.full(len(xy), -1))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        if len(p) and (np.hypot(p[:, 0] - DROP_X, p[:, 1] - DROP_Y - 14) < 2 * BR + 2).any():
            return                                   # spawn guard: wait until the mouth is clear
        x = DROP_X + rng.uniform(-5, 5)
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-12, 12), 120.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def seg_push(segs, pp, Rr):
    """capsule segments (two-sided): push balls out, keeping each ball on the side it was on before the step."""
    global p
    R = Rr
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
        crossed = (side_prev != side_now) & (side_prev != 0) & (u > 0) & (u < 1)
        if not (hit.any() or crossed.any()):
            continue
        dirv = np.where(dist[:, None] > 1e-6, d / np.maximum(dist, 1e-6)[:, None], nrm[None, :])
        dirv[crossed] = nrm * side_prev[crossed, None]
        depth = np.where(crossed, R + dist, R - dist)
        sel = hit | crossed & (dist < 2 * R)
        p[idx[sel]] += dirv[sel] * depth[sel, None]
        contact[idx[sel]] = True
    return contact


def pan_step(dt):
    """steelyard per bucket: load torque vs weight torque (+ the beam's own restoring torque, CoM below the fulcrum)
    -> the bucket leaves its top stop at N0K*cap and reaches the pin exactly at `cap` (linear, like a spring scale)."""
    global where
    for k, P in enumerate(PANS):
        ins = P.inside(p) if len(p) else np.zeros(0, bool)
        if len(p):
            new = ins & (where != k)
            if new.any():
                dv = np.clip(v[new, 1] - P.vy, 0, 1400)
                P.vy += IMP * float(dv.sum()) / (P.mc + P.cap + P.n + new.sum())
            where[ins] = k
            where[(where == k) & ~ins] = -1
        P.n = int(ins.sum())
        if P.hold or (P.basin and payoff_t is None):
            P.vy = 0.0
            continue
        if P.basin:
            if broke_t is None:
                P.vy += (0.55 * G - 0.6 * P.vy) * dt
                P.y += P.vy * dt
                if P.y >= P.D:
                    P.y, P.vy = P.D, 0.0
                    basin_break()
            else:
                P.y = P.D
                P.door = min(1.55, P.door + (3.0 + 16.0 * (t - broke_t)) * dt)
            continue
        n0 = N0K * P.cap
        F = P.n - n0 - (P.cap - n0) * (P.y / P.D)
        tot = P.n + P.mc + P.cap
        a = F * G / tot - BRAKE * P.vy
        P.vy += a * dt
        P.y += P.vy * dt
        if P.y <= 0 and P.vy < 0:
            if P.vy < -150:
                P.bump = max(P.bump, min(1.0, -P.vy / 500))
            P.y, P.vy = 0.0, 0.0
        if P.y >= P.D:
            if not P.down:
                P.down = True
                P.bump = min(1.0, 0.3 + P.vy / 400)
                song.sfx(t, "thump", 0.0, min(0.55, 0.12 + P.vy / 1500 + 0.05 * k))
                if not P.open:
                    P.open = True
                    P.trips += 1
                    P.flash = 1.0
                    song.sfx(t + 0.005, "chime", float(-0.3 + 0.2 * k), 0.30 + 0.06 * k)
                    song.sfx(t + 0.03, "whoosh", 0.0, 0.28 + 0.08 * k)
                    pe = P.ends()[0][1]
                    for _ in range(12):
                        a_ = fx_rng.uniform(0, 2 * math.pi)
                        sparks.append([pe[0] + 8 * math.cos(a_), pe[1] + 14 + 8 * math.sin(a_), fx_rng.uniform(6, 13), t, PINC])
                    events.append((t, "trip", k, P.n))
                    if DEBUG:
                        print(f"  t={t:5.2f} trip bucket{k} n={P.n}")
            P.y, P.vy = P.D, min(0.0, -0.15 * P.vy)
        if P.y < P.D - 20:
            P.down = False
        if P.open:
            P.door = min(1.45, P.door + 9.0 * dt)
            if P.n <= 1 and P.door >= 1.45 and P.y < P.D - 15:
                P.open = False
        elif P.door > 0:
            P.door = max(0.0, P.door - 3.2 * dt)


def physics_step(dt):
    global p, v, col, note_cool, where, tick_cool, max_n
    pan_step(dt)
    n = len(p)
    if not n:
        return
    v[:, 1] += G * dt
    v -= v * 0.06 * dt
    pp = p.copy()
    p += v * dt
    segs = []
    for P in PANS:
        segs += P.segs()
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
        contact |= seg_push(segs, pp, BR + 4.0)
    nv = (p - pp) / dt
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
                if len(land) > 14:
                    song.sfx(t, "thump", float((p[land, 0].mean() - W / 2) / 500), min(0.45, 0.12 + len(land) / 120))
    nv[contact] *= 1 - 2.5 * dt
    nv[:, 1] = np.maximum(nv[:, 1], -260.0)
    nv[:, 0] = np.clip(nv[:, 0], -230.0, 230.0)
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = sp > 1300
    if fast.any():
        nv[fast] *= (1300 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 120) & (p[:, 0] > -150) & (p[:, 0] < W + 150)
    if not keep.all():
        p, v, col, note_cool, where = p[keep], v[keep], col[keep], note_cool[keep], where[keep]


NBIN = 8
def basin_state():
    global basin_ratio
    if not len(p):
        basin_ratio = 0.0
        return
    tl, bl, br_, tr = BASIN.corners()
    ytop, ybot = tl[1], bl[1]
    fill_y = ytop + FILL_DY
    inb = BASIN.inside(p)
    slow = inb & (np.hypot(v[:, 0], v[:, 1]) < 250)
    lv = []
    x0s, x1s = bl[0] + 10, br_[0] - 10
    for k in range(NBIN):
        x0 = x0s + (x1s - x0s) * k / NBIN; x1 = x0s + (x1s - x0s) * (k + 1) / NBIN
        m = slow & (p[:, 0] >= x0) & (p[:, 0] < x1)
        top = p[m, 1].min() - BR if m.any() else ybot
        lv.append(float(np.clip((ybot - top) / (ybot - fill_y), 0, 1)))
    basin_ratio = min(lv) * 0.6 + 0.4 * float(np.mean(lv))


def do_payoff():
    """on the bar: the packed basin outweighs its counterweights and drops."""
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "whoosh", 0.0, 0.7)
    BASIN.flash = 1.0
    events.append((t, "payoff", 0))


def basin_break():
    """the basin hits the floor buffers: the impact smashes its floor, everything falls out."""
    global broke_t
    broke_t = t
    song.sfx(t, "shatter", 0.0, 0.85)
    song.sfx(t, "thump", 0.0, 0.95)
    BASIN.flash = 1.0
    BASIN.bump = 1.0
    tl, bl, br_, tr = BASIN.corners()
    for _ in range(70):
        u = fx_rng.uniform()
        x = bl[0] * (1 - u) + br_[0] * u
        sparks.append([x, bl[1], fx_rng.uniform(8, 18), t, neon.mix(MACH, HOT, 0.7)])
    for k in range(14):
        u = (k + 0.5) / 14
        x = bl[0] * (1 - u) + br_[0] * u
        frags.append([x, bl[1], fx_rng.uniform(-160, 160), fx_rng.uniform(-120, 60), fx_rng.uniform(-0.3, 0.3),
                      fx_rng.uniform(-6, 6), (br_[0] - bl[0]) / 15, t])
    events.append((t, "break", 0))


def preload():
    global t
    for P, n_, pc in zip(PANS, PRE, [0, 0, 6, 5]):
        tl, bl, br_, tr = P.corners()
        y0 = bl[1] - BR - 6
        row, k = 0, 0
        while k < n_:
            u = min(1.0, (row * 2 * BR) / P.d)
            half = (P.wb / 2) * (1 - u) + (P.wt / 2) * u - BR - 10
            ncol = max(1, int(2 * half / (2 * BR + 1)))
            for c_ in range(ncol):
                if k >= n_:
                    break
                add_balls(np.array([[(bl[0] + br_[0]) / 2 - half + c_ * (2 * BR + 1) + (BR if row % 2 else 0) + 1, y0 - row * (2 * BR - 2)]]),
                          np.zeros((1, 2)), [pc])
                k += 1
            row += 1
    for P in PANS:
        P.hold = True
    for _ in range(int(1.2 / dt)):
        physics_step(dt)
    for P in PANS:
        P.hold = False
        P.vy = 0.0
    v[:] = 0
    t = 0.0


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


def draw_pan(P, ox, oy):
    g = P.gauge()
    hk = max(0.0, (g - 0.6) / 0.4)
    if P.basin:
        hk = max(hk * 0.6, heat)
    c = neon.mix(MACH, HOT, 0.85 * min(1, hk) ** 1.6)
    pulse = 1.0 + 0.8 * P.flash + 0.5 * P.bump
    if P.basin and heat > 0.8 and payoff_t is None:
        pulse += 0.6 * (0.5 + 0.5 * math.sin(t * 22)) * (heat - 0.8) / 0.2
    bc = neon.mix(BEAM, HOT, 0.6 * min(1, hk) ** 2)
    th = P.theta()
    th0 = math.asin(P.s0)
    th1 = math.asin(min(0.99, P.s0 + P.D / P.La))
    wm = P.wmass / (2 if P.basin else 1)
    ww, wh = 30 + 3.0 * math.sqrt(wm), 24 + 7.0 * math.sqrt(wm)
    for (F, E, Wp, wside) in P.ends():
        F = (F[0] + ox, F[1] + oy); E = (E[0] + ox, E[1] + oy); Wp = (Wp[0] + ox, Wp[1] + oy)
        # fulcrum stand
        tube([(F[0] - 24, F[1] + 66), (F[0], F[1] + 4), (F[0] + 24, F[1] + 66)], neon.mix(BEAM, (0.5, 0.45, 0.4), 0.45), 0.55, 3.5)
        tube([(F[0] - 34, F[1] + 66), (F[0] + 34, F[1] + 66)], neon.mix(BEAM, (0.5, 0.45, 0.4), 0.45), 0.5, 3.0)
        # beam (long arm to the bucket, short arm to the weight)
        tube([E, Wp], bc, 1.0, 5.5, pulse * 0.9)
        glow_dot(F[0], F[1], 22, BEAM, 0.5)
        ctx.set_source_rgba(1, 1, 1, 0.95); ctx.arc(F[0], F[1], 5, 0, 2 * math.pi); ctx.fill()
        # weight: rod + glass block filling with light as the load's torque approaches it
        x0, x1 = Wp[0] - ww / 2, Wp[0] + ww / 2
        y0 = Wp[1] + 22; y1 = y0 + wh
        tube([Wp, (Wp[0], y0)], BEAM, 0.7, 2.5)
        glow_dot(Wp[0], Wp[1], 12, BEAM, 0.5)
        fy = y1 - (y1 - y0 - 6) * g
        lc = neon.mix(WTC, HOT, min(1, hk) ** 1.5 * 0.8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        gr = cairo.LinearGradient(0, fy, 0, y1)
        gr.add_color_stop_rgba(0, *lc, 0.55 + 0.3 * P.flash); gr.add_color_stop_rgba(1, *lc, 0.22)
        ctx.set_source(gr); ctx.rectangle(x0 + 4, fy, ww - 8, y1 - 3 - fy); ctx.fill()
        ctx.restore()
        if g > 0.02:
            tube([(x0 + 5, fy), (x1 - 5, fy)], neon.mix(lc, (1, 1, 1), 0.3), 0.8, 2.5)
        tube([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], neon.mix((0.85, 0.8, 0.7), lc, 0.4 * g), 0.9, 3.5, 1.0, closed=True)
        # pin under the beam end + dotted gap (live gauge)
        if not P.basin:
            pin_y = P.py + P.La * math.sin(th1) + 8 + oy
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([3, 6]); ctx.set_line_width(2)
            ctx.set_source_rgba(*PINC, 0.25 + 0.4 * min(1, hk))
            ctx.move_to(E[0], E[1] + 8); ctx.line_to(E[0], pin_y - 6); ctx.stroke(); ctx.restore()
            pc = neon.mix(PINC, HOT, 0.5 * min(1, hk))
            tube([(E[0] - 16, pin_y), (E[0] + 16, pin_y)], pc, 0.9, 4.5, 1.0 + P.flash)
            glow_dot(E[0], pin_y, 18 + 10 * P.flash, pc, 0.4 + 0.4 * P.flash)
    tl, bl, br_, tr = P.corners()
    tl = (tl[0] + ox, tl[1] + oy); bl = (bl[0] + ox, bl[1] + oy); br_ = (br_[0] + ox, br_[1] + oy); tr = (tr[0] + ox, tr[1] + oy)
    if P.basin:
        yb = P.top0 + P.d + P.D
        for x in (P.cx0 - P.wb / 2 + 60, P.cx0 + P.wb / 2 - 60):
            bcc = neon.mix(MACH, (1, 1, 1), 0.3 + 0.5 * P.bump)
            tube([(x - 15, yb + 6), (x + 15, yb + 6)], bcc, 0.75 + 0.25 * P.bump, 5.0, 1.0 + P.bump)
            tube([(x, yb + 6), (x, yb + 26)], (0.6, 0.55, 0.5), 0.45, 3.0)
    tube([tl, bl], c, 1.0, 6.0, pulse)
    tube([br_, tr], c, 1.0, 6.0, pulse)
    L = P.wb / 2 - 0.5
    a = P.door
    dc = neon.mix(MACH, PINC, 0.5) if not P.basin else c
    if not (P.basin and broke_t is not None):
        tube([bl, (bl[0] + L * math.cos(a), bl[1] + L * math.sin(a))], dc, 1.0, 5.0, pulse)
        tube([br_, (br_[0] - L * math.cos(a), br_[1] + L * math.sin(a))], dc, 1.0, 5.0, pulse)
    for q in (bl, br_):
        glow_dot(q[0], q[1], 16, c, 0.45)
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(q[0], q[1], 4, 0, 2 * math.pi); ctx.fill()
    for q in (tl, tr):
        glow_dot(q[0], q[1], 12, c, 0.35)
    if P.basin and payoff_t is None:
        fy = tl[1] + FILL_DY
        u = FILL_DY / P.d
        xl = tl[0] * (1 - u) + bl[0] * u + 12; xr = tr[0] * (1 - u) + br_[0] * u - 12
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_dash([16, 12]); ctx.set_line_width(3)
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.4), 0.45 + 0.3 * heat)
        ctx.move_to(xl, fy); ctx.line_to(xr, fy); ctx.stroke(); ctx.restore()


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.85, 0.9, 1.0)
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
    gc = neon.mix((0.30, 0.85, 0.75), HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, H * 0.62, 0, W / 2, H * 0.62, 1100)
    ga = 0.04 + 0.10 * pr
    if broke_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - broke_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.75, 1.0, 0.92, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.6 and payoff_t is None:
        shake = 3.5 * (heat - 0.6) / 0.4
    if broke_t is not None:
        shake = max(0.0, 10 * math.exp(-(t - broke_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_dropper()
    for P in PANS:
        draw_pan(P, ox if P.basin else 0.0, oy if P.basin else 0.0)
    vis = (p[:, 1] < H + 40)
    SPR.draw(ctx, [(x, y) for x, y in p[vis]], list(col[vis]))
    # basin floor fragments after the payoff
    for f in frags:
        x, y, vx, vy, ang, om, ln, st = f
        dtf = t - st
        cx_ = x + vx * dtf; cy_ = y + vy * dtf + 0.5 * G * dtf * dtf
        a = ang + om * dtf
        al = max(0.0, 1 - dtf / 1.6)
        if al > 0:
            tube([(cx_ - ln / 2 * math.cos(a), cy_ - ln / 2 * math.sin(a)), (cx_ + ln / 2 * math.cos(a), cy_ + ln / 2 * math.sin(a))],
                 neon.mix(MACH, HOT, 0.6), al, 4.5)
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
        ctx.move_to(W / 2 - tw / 2 - xb, 1895)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.85, 0.9, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if broke_t is not None:
        dtp = t - broke_t
        fa = max(0.0, 0.45 - dtp * 2.8)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        if dtp < 1.2:
            a = 1 - dtp / 1.2
            tl, bl, br_, tr = BASIN.corners()
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(MACH, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(BASIN.cx0, bl[1], 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = broke_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
sparks.clear(); events.clear()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
for P in PANS:
    P.trips = 0; P.flash = 0.0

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
    for P in PANS:
        P.flash *= 0.86
        P.bump *= 0.88
    basin_state()
    if DEBUG and len(p):
        # a ball is "astray" when it is outside every pan's column
        ok = np.abs(p[:, 0] - 540) < 410
        bad = np.where(~ok)[0]
        if len(bad) and len(strays) < 25:
            for ii in bad[:2]:
                strays.append((round(t, 2), p[ii].round().tolist(), v[ii].round().tolist(), int(where[ii]), [round(P.y) for P in PANS], [round(P.door, 2) for P in PANS]))
    if payoff_t is None and full_t is None:
        heat = max(0.0, (basin_ratio / PACK - 0.75) / 0.25 * 0.55)
        if basin_ratio >= PACK:
            full_t = t
            payoff_pending = song.next_bar(t + float(os.environ.get("PGAP", "1.4")))
            song.sfx(t, "chime", 0.0, 0.5)
            events.append((t, "full", BASIN.n))
            print("FULL at", round(t, 2), "basin n", BASIN.n)
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), [P.n for P in PANS], [round(P.y) for P in PANS], round(basin_ratio, 2)))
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
    if broke_t is not None and t >= broke_t + TAIL:
        break
    if t > float(os.environ.get("TSTOP", "80")):
        break

if ff:
    ff.stdin.close(); ff.wait()
trips = [(round(e[0], 1), e[2], e[3]) for e in events if e[1] == "trip"]
print("seed", SEED, "full", full_t and round(full_t, 2), "payoff", payoff_t and round(payoff_t, 2), "break", broke_t and round(broke_t, 2), "duration", round(t, 2),
      "drops", drop_k, "max balls", max_n, "trips", [P.trips for P in PANS], "basin n", BASIN.n)
print("pan2/3 trips:", [x for x in trips if x[1] >= 1])
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())
if DEBUG:
    for x in strays: print("stray", x)

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
