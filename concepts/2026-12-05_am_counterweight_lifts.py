"""2026-12-05 08:00 — chain-reaction (variation of Spring Scales / Tipping Cups): "Counterweight Lifts"
A neon tower of three LIFT CAGES and a big basin, each hanging from two ropes that run over glowing pulleys to two
COUNTERWEIGHTS (an Atwood machine). A cage stays up against its top stop as long as its counterweights are heavier;
each counterweight is a glass block that fills with light as the load in the cage approaches its weight (live gauge).
The moment the balls outweigh the counterweights the cage plunges down its shaft (counterweights fly up, pulleys
spin), hits the buffers at the bottom, the bump trips its two trapdoors and the load falls into the next (bigger)
cage; the empty cage is lighter again, so the counterweights haul it back up and its doors close.
A dump landing in a cage that is already nearly full makes it outweigh its counterweights at once -> chain plunges.
A dropper drops a ball on the beat into the top cage (rate rises in steps on bar lines; colour changes every 4 bars
-> strata). The basin hangs on the heaviest counterweights; when it is completely packed (every column up to the
dashed line) its gauges are full, the glass heats red and shakes, and on the bar it outweighs them: the basin drops
onto the floor buffers, the impact smashes its floor and everything falls out of the bottom; tail loops.
Sound: balls bouncing on cage walls = music (song.note); cage hitting the buffers = thump; doors opening = chime +
whoosh; pile landing = tick; payoff = accent + shatter.

usage: python3 concepts/2026-12-05_am_counterweight_lifts.py <seed> [--sim | --audio]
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
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 2
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120512, avoid=posted recipes up to 12-04 pm musicbox) -> kpop_bright 116 G# major bell lead
song = music.random_song(int(os.environ.get("MSEED", "2026120512")), avoid=[
    dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
        ("cinematic", "D#", "harmonic_minor", "bell"), ("gamelan", "C", "phrygian", "marimba"),
        ("tropical", "A", "mixolydian", "pluck"), ("waltz", "F#", "major", "harp"),
        ("jazzhop", "G#", "major", "ep"), ("synthwave", "C#", "dorian", "saw"), ("trance_lite", "C", "minor", "pluck"),
        ("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
        ("musicbox", "B", "major", "musicbox")]])
assert song.genre == "kpop_bright", song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

# strata colours (change every 4 bars): cool aqua -> violet -> pink
BCOLS = [(0.35, 0.95, 1.0), (0.40, 0.70, 1.0), (0.55, 0.52, 1.0), (0.78, 0.48, 1.0), (1.0, 0.45, 0.85),
         (1.0, 0.55, 0.62), (0.55, 1.0, 0.80)]
PAL = {"bg": ((0.030, 0.018, 0.050), (0.0, 0.0, 0.02)), "ring": (1.0, 0.8, 0.5), "balls": BCOLS, "accent": (1, 1, 1)}
MACH = (1.0, 0.76, 0.42)      # cages: warm amber neon
ROPE = (0.80, 0.90, 1.0)
CWC = (1.0, 0.62, 0.25)       # counterweight light
HOT = (1.0, 0.22, 0.25)
PINC = (1.0, 0.90, 0.55)

DROP_X, DROP_Y = 540.0, 105.0
TIERS = [float(x) for x in os.environ.get("TIERS", "8,19,31,43").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "1,2,2,3,3").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
FULLN = float(os.environ.get("FULLN", "290"))     # basin counterweights = packed basin load
PACK = float(os.environ.get("PACK", "0.97"))
PRE = [int(x) for x in os.environ.get("PRE", "11,22,50,60").split(",")]
BRAKE = float(os.environ.get("BRAKE", "0.6"))     # rope brake (viscous)
FS = float(os.environ.get("FS", "0.16"))          # static bearing friction (fraction of cap)
FK = float(os.environ.get("FK", "0.25"))          # kinetic / static
IMP = float(os.environ.get("IMP", "0.5"))
RP = 22.0                                          # pulley radius


class Pan:
    """a lift cage on an Atwood machine: two ropes over two pulleys to two counterweights (total weight = cap)."""
    def __init__(self, cx, top, wt, wb, d, cap, D, PH, mc):
        self.cx, self.top, self.wt, self.wb, self.d = cx, top, wt, wb, d
        self.cap, self.D, self.PH, self.mc = cap, D, PH, mc
        self.y, self.vy = 0.0, 0.0
        self.door, self.open = 0.0, False
        self.n = 0
        self.flash = 0.0
        self.bump = 0.0
        self.trips = 0
        self.basin = False
        self.hold = False
        self.down = False
        self.cwh = 26 + 9.0 * math.sqrt(cap)       # counterweight block height ~ its weight

    def corners(self):
        y = self.top + self.y
        return ((self.cx - self.wt / 2, y), (self.cx - self.wb / 2, y + self.d),
                (self.cx + self.wb / 2, y + self.d), (self.cx + self.wt / 2, y))

    def segs(self):
        tl, bl, br_, tr = self.corners()
        L = self.wb / 2 - 0.5
        a = self.door
        dl = (bl, (bl[0] + L * math.cos(a), bl[1] + L * math.sin(a)))
        dr = (br_, (br_[0] - L * math.cos(a), br_[1] + L * math.sin(a)))
        return [(tl, bl), (br_, tr), dl, dr]

    def pulley(self, side):
        return self.cx + side * (self.wt / 2 + RP), self.top - self.PH

    def cw_top(self):
        return self.top - self.PH + RP + 14 + self.D + 8 - self.y

    def inside(self, pos):
        y0 = self.top + self.y
        yy = pos[:, 1]
        u = np.clip((yy - y0) / self.d, 0, 1)
        half = self.wt / 2 * (1 - u) + self.wb / 2 * u
        return (yy > y0 - 1.6 * BR) & (yy < y0 + self.d + 4) & (np.abs(pos[:, 0] - self.cx) < half + 4)

    def gauge(self):
        if self.basin:
            return 1.0 if full_t is not None else min(0.985, self.n / self.cap)
        return float(np.clip(self.n / self.cap, 0, 1))


PANS = [Pan(540, 255, 230, 120, 110, 12, 165, 105, 3),
        Pan(540, 610, 370, 190, 150, 32, 185, 110, 6),
        Pan(540, 1010, 530, 250, 175, 76, 165, 110, 10),
        Pan(540, 1415, 800, 640, 290, FULLN, 80, 105, 30)]
BASIN = PANS[-1]
BASIN.basin = True
FILL_DY = 22.0      # dashed line below the basin rim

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
    """Atwood machine per cage: (n + mc + Mcw) a = (n + mc - Mcw) g - brake; top stop + bottom buffers."""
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
                P.vy += (0.55 * G - BRAKE * P.vy) * dt
                P.y += P.vy * dt
                if P.y >= P.D:
                    P.y, P.vy = P.D, 0.0
                    basin_break()
            else:
                P.y = P.D
                P.door = min(1.55, P.door + (3.0 + 16.0 * (t - broke_t)) * dt)
            continue
        # counterweights + bearing friction: static friction S holds the cage until the load passes `cap`
        S = FS * P.cap
        Mcw = P.cap + P.mc - S
        tot = P.n + P.mc + Mcw
        F = (P.n + P.mc - Mcw)                      # >0 pulls the cage down
        moving = abs(P.vy) > 1.0 or (0 < P.y < P.D)
        if not moving and abs(F) <= S + 1e-9:
            F = 0.0
        else:
            F -= math.copysign(FK * S, P.vy if abs(P.vy) > 1.0 else F)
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
                song.sfx(t, "thump", 0.0, min(0.6, 0.15 + P.vy / 1500 + 0.05 * k))
                if not P.basin and not P.open:
                    P.open = True
                    P.trips += 1
                    P.flash = 1.0
                    song.sfx(t + 0.01, "chime", float(-0.3 + 0.2 * k), 0.30 + 0.06 * k)
                    song.sfx(t + 0.03, "whoosh", 0.0, 0.30 + 0.08 * k)
                    tl, bl, br_, tr = P.corners()
                    for q in (bl, br_):
                        for _ in range(9):
                            a_ = fx_rng.uniform(0, 2 * math.pi)
                            sparks.append([q[0] + 8 * math.cos(a_), q[1] + 8 * math.sin(a_), fx_rng.uniform(6, 13), t, PINC])
                    events.append((t, "trip", k, P.n))
                    if DEBUG:
                        print(f"  t={t:5.2f} plunge cage{k} n={P.n}")
            P.y, P.vy = P.D, min(0.0, -0.18 * P.vy)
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
                add_balls(np.array([[P.cx - half + c_ * (2 * BR + 1) + (BR if row % 2 else 0) + 1, y0 - row * (2 * BR - 2)]]),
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


def pulley(x, y, ang, c, alpha=1.0):
    glow_dot(x, y, RP * 2.4, c, 0.18 * alpha)
    tube([(x + RP * math.cos(k * math.pi / 24), y + RP * math.sin(k * math.pi / 24)) for k in range(49)], c, alpha, 3.5)
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.75 * alpha); ctx.set_line_width(2.2)
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        ctx.move_to(x, y); ctx.line_to(x + (RP - 3) * math.cos(a), y + (RP - 3) * math.sin(a))
    ctx.stroke(); ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.9 * alpha); ctx.arc(x, y, 3.5, 0, 2 * math.pi); ctx.fill()


def rope(pts, alpha=0.85):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(9, 0.06), (4, 0.18)]:
        ctx.set_source_rgba(*ROPE, a * alpha); ctx.set_line_width(w)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(ROPE, (1, 1, 1), 0.4), 0.7 * alpha); ctx.set_line_width(1.8)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def draw_pan(P, ox, oy):
    g = P.gauge()
    hk = max(0.0, (g - 0.65) / 0.35)
    if P.basin:
        hk = max(hk * 0.6, heat)
    c = neon.mix(MACH, HOT, 0.85 * min(1, hk) ** 1.6)
    pulse = 1.0 + 0.8 * P.flash + 0.5 * P.bump
    if P.basin and heat > 0.8 and payoff_t is None:
        pulse += 0.6 * (0.5 + 0.5 * math.sin(t * 22)) * (heat - 0.8) / 0.2
    tl, bl, br_, tr = P.corners()
    tl = (tl[0] + ox, tl[1] + oy); bl = (bl[0] + ox, bl[1] + oy); br_ = (br_[0] + ox, br_[1] + oy); tr = (tr[0] + ox, tr[1] + oy)
    # shaft guides (faint dotted rails the cage rides on) + bottom buffers
    yb = P.top + P.D + P.d
    for sd in (-1, 1):
        x = P.cx + sd * (P.wb / 2 + 16)
        if not P.basin:
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([3, 9]); ctx.set_line_width(2)
            ctx.set_source_rgba(*MACH, 0.16)
            ctx.move_to(P.cx + sd * P.wt / 2, P.top); ctx.line_to(x + sd * 4, yb); ctx.stroke(); ctx.restore()
        bc = neon.mix(MACH, (1, 1, 1), 0.3 + 0.5 * P.bump)
        tube([(x - 13, yb + 6), (x + 13, yb + 6)], bc, 0.75 + 0.25 * P.bump, 5.0, 1.0 + P.bump)
        tube([(x, yb + 6), (x, yb + 24)], (0.6, 0.55, 0.5), 0.45, 3.0)
    # ropes, pulleys and counterweights (gauge = how close the load is to their weight)
    cwy = P.cw_top()
    wcw = 34 + 3.2 * math.sqrt(P.cap)
    for sd, q in ((-1, tl), (1, tr)):
        px_, py_ = P.pulley(sd)
        ang = -sd * (P.y / RP)
        rope([q, (q[0], py_)])
        rope([(px_ + sd * RP, py_), (px_ + sd * RP, cwy)])
        arc = [(px_ + RP * math.cos(math.pi + k * math.pi / 16), py_ + RP * math.sin(math.pi + k * math.pi / 16)) for k in range(17)]
        rope(arc)
        pulley(px_, py_, ang, neon.mix(ROPE, (1, 1, 1), 0.1))
        xcw = px_ + sd * RP
        x0, x1, y0, y1 = xcw - wcw / 2, xcw + wcw / 2, cwy, cwy + P.cwh
        # glass block filling with light
        fy = y1 - (y1 - y0 - 6) * g
        lc = neon.mix(CWC, HOT, min(1, hk) ** 1.5 * 0.8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        gr = cairo.LinearGradient(0, fy, 0, y1)
        gr.add_color_stop_rgba(0, *lc, 0.55 + 0.3 * P.flash); gr.add_color_stop_rgba(1, *lc, 0.25)
        ctx.set_source(gr); ctx.rectangle(x0 + 4, fy, wcw - 8, y1 - 3 - fy); ctx.fill()
        ctx.restore()
        if g > 0.02:
            tube([(x0 + 5, fy), (x1 - 5, fy)], neon.mix(lc, (1, 1, 1), 0.3), 0.8, 2.5)
        tube([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], neon.mix((0.75, 0.75, 0.9), lc, 0.4 * g), 0.9, 3.5, 1.0, closed=True)
        glow_dot(xcw, y0 - 2, 10, ROPE, 0.4)
    # walls
    tube([tl, bl], c, 1.0, 6.0, pulse)
    tube([br_, tr], c, 1.0, 6.0, pulse)
    # trapdoors
    L = P.wb / 2 - 0.5
    a = P.door
    dc = neon.mix(MACH, PINC, 0.55) if not P.basin else c
    if not (P.basin and broke_t is not None):
        tube([bl, (bl[0] + L * math.cos(a), bl[1] + L * math.sin(a))], dc, 1.0, 5.0, pulse)
        tube([br_, (br_[0] - L * math.cos(a), br_[1] + L * math.sin(a))], dc, 1.0, 5.0, pulse)
    for q in (bl, br_):
        glow_dot(q[0], q[1], 16, c, 0.45)
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(q[0], q[1], 4, 0, 2 * math.pi); ctx.fill()
    for q in (tl, tr):
        glow_dot(q[0], q[1], 14, ROPE, 0.4)
    # dashed fill line in the basin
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
    gc = neon.mix((0.55, 0.45, 1.0), HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, H * 0.62, 0, W / 2, H * 0.62, 1100)
    ga = 0.04 + 0.10 * pr
    if broke_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - broke_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.75, 0.8, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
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
            ctx.new_path(); ctx.arc(BASIN.cx, bl[1], 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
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
        ok = np.zeros(len(p), bool)
        for P in PANS:
            ok |= (np.abs(p[:, 0] - P.cx) < P.wt / 2 + 6) & (p[:, 1] > P.top - P.PH - 60) & (p[:, 1] < P.top + P.y + P.d + 400)
        ok |= (np.abs(p[:, 0] - DROP_X) < 40) & (p[:, 1] < 300)
        bad = np.where(~ok)[0]
        if len(bad) and len(strays) < 25:
            for ii in bad[:2]:
                strays.append((round(t, 2), p[ii].round().tolist(), v[ii].round().tolist(), int(where[ii]), [round(P.y) for P in PANS], [round(P.door, 2) for P in PANS]))
    if payoff_t is None and full_t is None:
        heat = max(0.0, (basin_ratio / PACK - 0.75) / 0.25 * 0.55)
        if basin_ratio >= PACK:
            full_t = t
            payoff_pending = song.next_bar(t + 2.6)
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
