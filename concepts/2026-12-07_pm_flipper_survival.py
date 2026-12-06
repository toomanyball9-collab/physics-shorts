"""2026-12-07 18:00 — NEW family "pinball": "Flipper Survival"
A neon pinball table with 8 balls in play at once (spectrum colours, short light trails). Nobody plays: the two
flippers flip by themselves on EVERY BEAT of the music (the song plays the game). Three pop bumpers kick whatever
touches them, two slingshots above the flippers kick balls back into the table, a few posts scatter them. A ball that
falls through the gap between the flippers is OUT: it drops into the trough at the bottom and turns grey. Colour dots
on top = who is still in, counter = balls left. When only one ball is left, on the next bar the ball-saver bar slides
across the drain, the table floods in the winner's colour, shockwave; tail crossfades to the start.
Sound: balls bouncing off walls / bumpers / slingshots / posts = music (song.note); flipper strikes = tick;
drain = whoosh + thump in the trough; ball-saver = chime; payoff = accent.

usage: python3 concepts/2026-12-07_pm_flipper_survival.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
DT = 1.0 / (FPS * SUB)
dt = DT
BR = 19.0
G = float(os.environ.get("GRAV", "1100"))
TAIL = 3.2
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
QUIET = "--quiet" in sys.argv
# random_song(2026120718, avoid=posted recipes up to 12-06 pm + 12-07 am lofi) -> tropical 104 E major steeldrum
RECENT = [("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"), ("musicbox", "B", "major", "musicbox"),
          ("kpop_bright", "G#", "major", "bell"), ("desert", "E", "harmonic_minor", "pluck"),
          ("jazzhop", "D", "major", "ep"), ("synthwave", "A#", "minor", "glass"), ("lofi", "C#", "dorian", "harp")]
song = music.random_song(int(os.environ.get("MSEED", "2026120718")),
                         avoid=[dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in RECENT])
assert song.genre == "tropical", song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

BCOLS = [(1.0, 0.30, 0.38), (1.0, 0.58, 0.20), (1.0, 0.88, 0.25), (0.55, 1.0, 0.35),
         (0.20, 0.95, 0.85), (0.30, 0.65, 1.0), (0.62, 0.42, 1.0), (1.0, 0.45, 0.85)]
GREY = (0.42, 0.42, 0.48)
NAMES = ["red", "orange", "yellow", "lime", "teal", "blue", "violet", "pink"]
PAL = {"bg": ((0.035, 0.012, 0.050), (0.004, 0.0, 0.018)), "ring": (0.3, 0.95, 0.9), "balls": BCOLS, "accent": (1, 1, 1)}
WALL = (0.30, 0.92, 1.0)
BUMP = (1.0, 0.80, 0.30)
SLING = (1.0, 0.36, 0.72)
FLIP = (1.0, 0.92, 0.85)

# ---------------- table ----------------
ARC_C, ARC_R = (540.0, 600.0), 450.0
XL, XR = ARC_C[0] - ARC_R, ARC_C[0] + ARC_R
Y_GUIDE = 1330.0
PIV_L, PIV_R = (338.0, 1545.0), (742.0, 1545.0)
FL_LEN = float(os.environ.get("FLEN", "210"))
FL_MIN = float(os.environ.get("FMIN", "110"))
WEAR = float(os.environ.get("WEAR", "0.19"))
FL_REST, FL_UP = math.radians(float(os.environ.get("REST", "25"))), math.radians(-24)   # angle below horizontal (left flipper; mirrored right)
FL_W = 12.0
T_UP, T_HOLD, T_DN = 0.045, 0.16, 0.11
DRAIN_Y = 1700.0
TROUGH_Y = 1772.0
segs = []        # (ax, ay, bx, by, w, e, kick, kind)


def seg(a, b, w=6.0, e=0.55, kick=0.0, kind="wall"):
    segs.append((a[0], a[1], b[0], b[1], w, e, kick, kind))


arc_pts = [(ARC_C[0] + ARC_R * math.cos(math.pi + math.pi * k / 40), ARC_C[1] + ARC_R * math.sin(math.pi + math.pi * k / 40))
           for k in range(41)]
for a, b in zip(arc_pts[:-1], arc_pts[1:]):
    seg(a, b)
seg((XL, ARC_C[1]), (XL, Y_GUIDE)); seg((XR, ARC_C[1]), (XR, Y_GUIDE))
seg((XL, Y_GUIDE), (PIV_L[0] - 8, PIV_L[1] - 8)); seg((XR, Y_GUIDE), (PIV_R[0] + 8, PIV_R[1] - 8))
APRON = [(PIV_L, (PIV_L[0] + 92, PIV_L[1] + 100)), (PIV_R, (PIV_R[0] - 92, PIV_R[1] + 100))]
for a, b in APRON:
    seg(a, b, 5, 0.3, 0.0, "apron")
SL = [((205, 1150), (205, 1340), (300, 1398)), ((875, 1150), (875, 1340), (780, 1398))]
for A, B, C in SL:
    seg(A, B, 5, 0.5); seg(B, C, 5, 0.5)
    seg(A, C, 6, 0.4, float(os.environ.get("SKICK", "650")), "sling")
BUMPERS = [(400.0, 600.0, 46.0), (680.0, 600.0, 46.0), (540.0, 790.0, 46.0)]
POSTS = [(260.0, 960.0, 15.0), (820.0, 960.0, 15.0), (540.0, 1085.0, 17.0), (400.0, 380.0, 13.0), (680.0, 380.0, 13.0)]
SEGS = np.array([s[:7] for s in segs], float)
SKIND = [s[7] for s in segs]
CIRC = np.array([(x, y, r, 0.6, float(os.environ.get("BKICK", "820"))) for x, y, r in BUMPERS] +
                [(x, y, r, 0.6, 0.0) for x, y, r in POSTS], float)
NB_BUMP = len(BUMPERS)


class Flipper:
    def __init__(self, piv, side):
        self.p, self.s = piv, side           # side +1 = left flipper (tip points right)
        self.a, self.w = FL_REST, 0.0
        self.flash = 0.0
        self.len = FL_LEN
        self.hits = 0

    def angle_at(self, tt):
        if payoff_t is not None and tt > payoff_t:
            return FL_UP
        ph = tt % BEAT
        if ph < T_UP:
            return FL_REST + (FL_UP - FL_REST) * (ph / T_UP)
        if ph < T_UP + T_HOLD:
            return FL_UP
        if ph < T_UP + T_HOLD + T_DN:
            return FL_UP + (FL_REST - FL_UP) * ((ph - T_UP - T_HOLD) / T_DN)
        return FL_REST

    def tip(self):
        return (self.p[0] + self.s * self.len * math.cos(self.a), self.p[1] + self.len * math.sin(self.a))

    def wear(self):
        return (FL_LEN - self.len) / (FL_LEN - FL_MIN)


FLIPS = [Flipper(PIV_L, +1), Flipper(PIV_R, -1)]

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)
NBALL = 8
p = np.zeros((NBALL, 2)); v = np.zeros((NBALL, 2))
alive = np.ones(NBALL, bool)
out_t = [None] * NBALL
out_order = []
drop_anim = {}
trail = [[] for _ in range(NBALL)]
note_cool = np.full(NBALL, -9.0)
bump_flash = np.zeros(len(CIRC)); bump_col = [0] * len(CIRC)
sling_flash = [0.0, 0.0]
t = 0.0
payoff_t = None
payoff_pending = None
winner = None
sparks, build_keys, events = [], [], []
tick_cool = -9.0
saver = 0.0
drain_x = []


def progress():
    if payoff_t is not None:
        return 1.0
    outs = NBALL - int(alive.sum())
    return float(np.clip(0.12 + 0.50 * outs / (NBALL - 1) + 0.38 * min(1.0, t / 58), 0, 1))


def collide_segments(i, pp, quiet=False):
    """ball i vs static capsules + kickers."""
    global tick_cool
    x, y = p[i]
    ax, ay, bx, by, w, e, kick = SEGS.T
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby
    u = np.clip(((x - ax) * abx + (y - ay) * aby) / L2, 0, 1)
    qx, qy = ax + u * abx, ay + u * aby
    dx, dy = x - qx, y - qy
    d = np.hypot(dx, dy)
    hit = np.where(d < BR + w)[0]
    for k in hit:
        dk = max(d[k], 1e-6)
        nx, ny = dx[k] / dk, dy[k] / dk
        # keep the ball on the side it came from (no tunnelling through thin walls)
        cr = (pp[0] - ax[k]) * (-aby[k]) + (pp[1] - ay[k]) * abx[k]
        cn = (x - ax[k]) * (-aby[k]) + (y - ay[k]) * abx[k]
        if cr * cn < 0 and 0 < u[k] < 1:
            ln = math.sqrt(L2[k]); nx, ny = -aby[k] / ln * np.sign(cr), abx[k] / ln * np.sign(cr)
            dk = -dk
        p[i, 0] += nx * (BR + w[k] - dk); p[i, 1] += ny * (BR + w[k] - dk)
        vn = v[i, 0] * nx + v[i, 1] * ny
        if vn < 0:
            v[i, 0] -= (1 + e[k]) * vn * nx; v[i, 1] -= (1 + e[k]) * vn * ny
            if kick[k] > 0 and -vn > 40 and not quiet:
                v[i, 0] += kick[k] * nx; v[i, 1] += kick[k] * ny
                sling_flash[0 if ax[k] < W / 2 else 1] = 1.0
            if -vn > 170 and t - note_cool[i] > 0.12 and not quiet:
                note_cool[i] = t
                song.note(t, float((x - W / 2) / 500), vel=min(1.0, 0.35 + -vn / 1800))


def collide_circles(i, quiet=False):
    x, y = p[i]
    dx, dy = x - CIRC[:, 0], y - CIRC[:, 1]
    d = np.hypot(dx, dy)
    hit = np.where(d < BR + CIRC[:, 2])[0]
    for k in hit:
        dk = max(d[k], 1e-6)
        nx, ny = dx[k] / dk, dy[k] / dk
        p[i, 0] = CIRC[k, 0] + nx * (BR + CIRC[k, 2]); p[i, 1] = CIRC[k, 1] + ny * (BR + CIRC[k, 2])
        vn = v[i, 0] * nx + v[i, 1] * ny
        if vn < 0:
            e, kick = CIRC[k, 3], CIRC[k, 4]
            v[i, 0] -= (1 + e) * vn * nx; v[i, 1] -= (1 + e) * vn * ny
            if kick > 0 and not quiet:
                v[i, 0] += kick * nx; v[i, 1] += kick * ny
                bump_flash[k] = 1.0; bump_col[k] = i
                for _ in range(5):
                    a_ = fx_rng.uniform(0, 2 * math.pi)
                    sparks.append([CIRC[k, 0] + CIRC[k, 2] * math.cos(a_), CIRC[k, 1] + CIRC[k, 2] * math.sin(a_),
                                   fx_rng.uniform(5, 11), t, BCOLS[i]])
            if (-vn > 120 or kick > 0) and t - note_cool[i] > 0.1 and not quiet:
                note_cool[i] = t
                song.note(t, float((x - W / 2) / 500), vel=min(1.0, 0.45 + -vn / 1800))


def collide_flipper(i, F):
    global tick_cool
    x, y = p[i]
    tx, ty = F.tip()
    ax, ay = F.p
    abx, aby = tx - ax, ty - ay
    L2 = abx * abx + aby * aby
    u = min(1.0, max(0.0, ((x - ax) * abx + (y - ay) * aby) / L2))
    w = FL_W + 4.0 * (1 - u)
    qx, qy = ax + u * abx, ay + u * aby
    dx, dy = x - qx, y - qy
    d = math.hypot(dx, dy)
    if d >= BR + w:
        return
    if d < 1e-6:
        nx, ny = 0.0, -1.0
    else:
        nx, ny = dx / d, dy / d
    # ball must stay on top of the flipper while it sweeps up through it
    if ny > 0.2 and F.w * F.s < 0 and 0.05 < u < 0.98:
        nx, ny = -nx, -ny
        d = -d
    p[i, 0] += nx * (BR + w - d); p[i, 1] += ny * (BR + w - d)
    rx, ry = qx - ax, qy - ay
    wv = F.w * F.s
    vqx, vqy = -wv * ry, wv * rx
    vrx, vry = v[i, 0] - vqx, v[i, 1] - vqy
    vn = vrx * nx + vry * ny
    if vn < 0:
        e = 0.35
        v[i, 0] -= (1 + e) * vn * nx; v[i, 1] -= (1 + e) * vn * ny
        if -vn > 300 and abs(F.w) > 1.0 and payoff_t is None:
            F.len = max(FL_MIN, F.len - WEAR * min(2.0, -vn / 900))
            F.hits += 1
            for _ in range(2):
                sparks.append([qx + fx_rng.uniform(-6, 6), qy + fx_rng.uniform(-6, 6), fx_rng.uniform(4, 8), t, (1.0, 0.7, 0.4)])
        if -vn > 500 and t - tick_cool > 0.06:
            tick_cool = t
            song.sfx(t, "tick", float((x - W / 2) / 500), min(0.45, 0.12 + -vn / 5000))
            F.flash = 1.0


GL = [((XL, Y_GUIDE), (PIV_L[0] - 8, PIV_L[1] - 8)), ((XR, Y_GUIDE), (PIV_R[0] + 8, PIV_R[1] - 8))]


def contain(i):
    """safety net: a ball can never leave the table except through the flipper gap."""
    x, y = p[i]
    m = BR + 6.5
    if y < ARC_C[1]:
        dx, dy = x - ARC_C[0], y - ARC_C[1]
        d = math.hypot(dx, dy)
        if d > ARC_R - m:
            nx, ny = dx / d, dy / d
            p[i] = (ARC_C[0] + nx * (ARC_R - m), ARC_C[1] + ny * (ARC_R - m))
            vn = v[i, 0] * nx + v[i, 1] * ny
            if vn > 0:
                v[i] -= 1.5 * vn * np.array([nx, ny])
        return
    if y < Y_GUIDE:
        if x < XL + m:
            p[i, 0] = XL + m; v[i, 0] = abs(v[i, 0]) * 0.5
        if x > XR - m:
            p[i, 0] = XR - m; v[i, 0] = -abs(v[i, 0]) * 0.5
        return
    for k, (a, b) in enumerate(GL):
        ax, ay = a; bx, by = b
        if not (min(ax, bx) - 5 <= x <= max(ax, bx) + 5):
            continue
        tx, ty = bx - ax, by - ay
        ln = math.hypot(tx, ty)
        nx, ny = (ty / ln, -tx / ln) if k == 0 else (-ty / ln, tx / ln)     # inward normal (up/inside)
        if ny > 0:
            nx, ny = -nx, -ny
        sd = (x - ax) * nx + (y - ay) * ny
        if sd < m:
            p[i, 0] += nx * (m - sd); p[i, 1] += ny * (m - sd)
            vn = v[i, 0] * nx + v[i, 1] * ny
            if vn < 0:
                v[i, 0] -= 1.5 * vn * nx; v[i, 1] -= 1.5 * vn * ny
    if x < XL + m and y < Y_GUIDE + 40:
        p[i, 0] = XL + m
    if x > XR - m and y < Y_GUIDE + 40:
        p[i, 0] = XR - m


def physics_step():
    global tick_cool
    for F in FLIPS:
        a_new = F.angle_at(t + dt)
        F.w = (a_new - F.a) / dt
        F.a = a_new
    idx = np.where(alive)[0]
    v[idx, 1] += G * dt
    v[idx] *= (1 - 0.03 * dt)
    pp = p.copy()
    p[idx] += v[idx] * dt
    for i in idx:
        collide_segments(i, pp[i])
        collide_circles(i)
        for F in FLIPS:
            collide_flipper(i, F)
    # ball-ball
    for a_ in range(len(idx)):
        for b_ in range(a_ + 1, len(idx)):
            i, j = idx[a_], idx[b_]
            dx, dy = p[j, 0] - p[i, 0], p[j, 1] - p[i, 1]
            d = math.hypot(dx, dy)
            if d < 2 * BR and d > 1e-6:
                nx, ny = dx / d, dy / d
                o = (2 * BR - d) / 2
                p[i, 0] -= nx * o; p[i, 1] -= ny * o; p[j, 0] += nx * o; p[j, 1] += ny * o
                vn = (v[j, 0] - v[i, 0]) * nx + (v[j, 1] - v[i, 1]) * ny
                if vn < 0:
                    jimp = -(1 + 0.85) * vn / 2
                    v[i, 0] -= jimp * nx; v[i, 1] -= jimp * ny; v[j, 0] += jimp * nx; v[j, 1] += jimp * ny
                    if -vn > 300 and t - tick_cool > 0.08:
                        tick_cool = t
                        song.sfx(t, "tick", float((p[i, 0] - W / 2) / 500), min(0.3, 0.08 + -vn / 6000))
    for i in idx:
        collide_segments(i, pp[i], quiet=True)
        collide_circles(i, quiet=True)
        contain(i)
    sp = np.hypot(v[:, 0], v[:, 1])
    fast = sp > 2300
    if fast.any():
        v[fast] *= (2300 / sp[fast])[:, None]
    # ball saver after the payoff
    if winner is not None:
        for i in idx:
            if p[i, 1] > 1690 - BR and v[i, 1] > 0:
                p[i, 1] = 1690 - BR; v[i, 1] = -0.6 * v[i, 1]
    # drain
    for i in idx:
        if p[i, 1] > DRAIN_Y and alive[i]:
            alive[i] = False
            out_t[i] = t
            out_order.append(i)
            drop_anim[i] = (t, p[i].copy(), v[i].copy())
            song.sfx(t, "whoosh", float((p[i, 0] - W / 2) / 500), 0.45)
            song.sfx(t + 0.25, "thump", 0.0, 0.4)
            events.append((round(t, 1), "out", NAMES[i]))
            drain_x.append(int(p[i, 0]))


def trough_slot(k):
    return 540 + (k - 3) * 2.25 * BR - 1.1 * BR, TROUGH_Y


def preload():
    global t
    xs = np.linspace(330, 750, NBALL)
    order = rng.permutation(NBALL)
    for k, i in enumerate(order):
        p[i] = (xs[k] + rng.uniform(-8, 8), 230 + rng.uniform(-40, 40) + 30 * (k % 2))
        v[i] = (rng.uniform(-250, 250), rng.uniform(-100, 100))
    t = -float(os.environ.get("PREROLL", "1.6"))
    while t < 0:
        physics_step(); t += dt
    t = 0.0


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(BCOLS + [GREY], BR, glow=2.8, glow_alpha=0.55)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.2)) for _ in range(160)]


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


def circle_tube(x, y, r, c, alpha=1.0, width=4.0, glowk=1.0):
    tube([(x + r * math.cos(k * math.pi / 24), y + r * math.sin(k * math.pi / 24)) for k in range(49)], c, alpha, width, glowk)


def table_tint():
    if payoff_t is None or winner is None:
        return 0.0
    return min(1.0, (t - payoff_t) / 0.5)


def draw():
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    k = table_tint()
    wc = neon.mix(WALL, BCOLS[winner], k) if winner is not None else WALL
    gc = neon.mix((0.6, 0.3, 1.0), BCOLS[winner], k) if winner is not None else (0.6, 0.3, 1.0)
    rg = cairo.RadialGradient(W / 2, 900, 0, W / 2, 900, 1100)
    rg.add_color_stop_rgba(0, *gc, 0.05 + 0.08 * pr + 0.15 * k); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint()
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.8, 0.8, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # flood: winner colour fills the table from the winner outward
    if payoff_t is not None and winner is not None:
        dtp = t - payoff_t
        rr = 80 + 1900 * min(1.0, dtp / 0.9)
        wx, wy = p[winner]
        fl = cairo.RadialGradient(wx, wy, 0, wx, wy, rr)
        fl.add_color_stop_rgba(0, *BCOLS[winner], 0.30); fl.add_color_stop_rgba(0.8, *BCOLS[winner], 0.12)
        fl.add_color_stop_rgba(1, *BCOLS[winner], 0)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(fl); ctx.paint(); ctx.restore()
    # table outline
    tube([(PIV_L[0] - 8, PIV_L[1] - 8), (XL, Y_GUIDE)] + arc_pts + [(XR, Y_GUIDE), (PIV_R[0] + 8, PIV_R[1] - 8)], wc, 1.0, 5.5)
    # top lanes decoration (dashed arcs)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([10, 14]); ctx.set_line_width(2.5)
    ctx.set_source_rgba(*wc, 0.18); ctx.new_path(); ctx.arc(ARC_C[0], ARC_C[1], ARC_R - 70, math.pi * 1.08, math.pi * 1.92); ctx.stroke()
    ctx.restore()
    # slingshots
    for si, (A, B, C) in enumerate(SL):
        fl = sling_flash[si]
        sc = neon.mix(SLING, (1, 1, 1), 0.5 * fl)
        tube([A, B, C], neon.mix(sc, wc, 0.3), 0.7, 4.0)
        tube([A, C], sc, 1.0, 6.0, 1.0 + 1.5 * fl)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*SLING, 0.06 + 0.25 * fl)
        ctx.move_to(*A); ctx.line_to(*B); ctx.line_to(*C); ctx.close_path(); ctx.fill(); ctx.restore()
    # bumpers + posts
    for kk in range(len(CIRC)):
        x, y, r = CIRC[kk, :3]
        if kk < NB_BUMP:
            fl = bump_flash[kk]
            bc = neon.mix(BUMP, BCOLS[bump_col[kk]], 0.75 * fl)
            glow_dot(x, y, r * 2.2, bc, 0.18 + 0.45 * fl)
            circle_tube(x, y, r, bc, 1.0, 5.0, 1.0 + 1.6 * fl)
            circle_tube(x, y, r * 0.55, neon.mix(bc, (1, 1, 1), 0.3), 0.7 + 0.3 * fl, 3.0)
            ctx.set_source_rgba(1, 1, 1, 0.85); ctx.arc(x, y, 5 + 3 * fl, 0, 2 * math.pi); ctx.fill()
        else:
            glow_dot(x, y, r * 2.4, wc, 0.25)
            circle_tube(x, y, r, neon.mix(wc, (1, 1, 1), 0.2), 0.9, 3.5)
    # flippers
    for F in FLIPS:
        tx, ty = F.tip()
        wr = F.wear()
        fc = neon.mix(neon.mix(FLIP, (1.0, 0.55, 0.25), min(1, wr * 1.4)), (1.0, 0.2, 0.25), max(0.0, wr - 0.6) / 0.4)
        fc = neon.mix(fc, (1, 1, 1), 0.3 * F.flash)
        up = (F.a < (FL_REST + FL_UP) / 2)
        tube([F.p, (tx, ty)], fc, 1.0, 13.0 if up else 11.0, 1.0 + 0.8 * F.flash + (0.4 if up else 0.0))
        glow_dot(F.p[0], F.p[1], 26, fc, 0.5)
        ctx.set_source_rgba(1, 1, 1, 0.95); ctx.arc(F.p[0], F.p[1], 6, 0, 2 * math.pi); ctx.fill()
    # drain gap glow (the threat) + ball saver bar
    gap = FLIPS[1].tip()[0] - FLIPS[0].tip()[0]
    dg = (0.10 + 0.25 * min(1.0, max(0.0, gap - 60) / 160)) * (0.75 + 0.25 * math.sin(t * 2 * math.pi / BEAT)) * (1 - saver)
    glow_dot(540, 1690, 70 + 0.6 * gap, (1.0, 0.25, 0.3), dg)
    if saver > 0:
        x0 = 540 - 130 * saver
        tube([(x0, 1690), (x0 + 260 * saver, 1690)], neon.mix(BCOLS[winner], (1, 1, 1), 0.3), 1.0, 7.0, 1.6)
    for a, b in APRON:
        tube([a, b], neon.mix(wc, (0.5, 0.5, 0.6), 0.5), 0.45, 3.0)
    # trough
    tube([(300, TROUGH_Y + BR + 6), (780, TROUGH_Y + BR + 6)], neon.mix(wc, (0.5, 0.5, 0.6), 0.5), 0.7, 3.5)
    # trails + balls
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(NBALL):
        tr = trail[i]
        if alive[i] and len(tr) > 2:
            for k2 in range(1, len(tr)):
                a = k2 / len(tr)
                ctx.set_source_rgba(*BCOLS[i], 0.35 * a); ctx.set_line_width(BR * 1.3 * a)
                ctx.move_to(*tr[k2 - 1]); ctx.line_to(*tr[k2]); ctx.stroke()
    ctx.restore()
    pos, cols = [], []
    for i in range(NBALL):
        if alive[i]:
            pos.append(tuple(p[i])); cols.append(i)
        elif i in drop_anim:
            t0, p0, v0 = drop_anim[i]
            k2 = out_order.index(i)
            sx, sy = trough_slot(k2)
            u = min(1.0, (t - t0) / 0.45)
            uu = u * u * (3 - 2 * u)
            x = p0[0] + (sx - p0[0]) * uu; y = p0[1] + (sy - p0[1]) * uu
            pos.append((x, y)); cols.append(i if u < 0.6 else len(BCOLS))
    SPR.draw(ctx, pos, cols)
    # sparks
    lv = [s for s in sparks if t - s[3] < 0.4]
    sparks[:] = lv
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.4
        neon.sparkles(ctx, [(x, y, sz * (0.5 + al))], neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    # colour dots on top (who is still in)
    for i in range(NBALL):
        x = 540 + (i - 3.5) * 62
        c = BCOLS[i] if alive[i] else GREY
        if alive[i]:
            glow_dot(x, 72, 26, c, 0.45)
        ctx.set_source_rgba(*c, 0.95 if alive[i] else 0.45); ctx.arc(x, 72, 13, 0, 2 * math.pi); ctx.fill()
    # counter
    if payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(70)
        txt = f"{int(alive.sum())}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1905)
        ctx.text_path(txt)
        cc = (0.9, 0.92, 1.0)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.40 - dtp * 2.6)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        if dtp < 1.2:
            a = 1 - dtp / 1.2
            wx, wy = p[winner]
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(BCOLS[winner], (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(wx, wy, 50 + 1400 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
events.clear(); sparks.clear()

ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

frame = 0
TMAX = float(os.environ.get("TSTOP", "75"))
while True:
    for _ in range(SUB):
        physics_step()
        t += dt
        if payoff_pending is None and alive.sum() == 1:
            winner = int(np.where(alive)[0][0])
            payoff_pending = song.next_bar(t + 0.25)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            payoff_t = t
            song.accent(t)
            song.sfx(t, "chime", 0.0, 0.6)
            events.append((round(t, 1), "payoff", NAMES[winner]))
        if winner is not None:
            saver = min(1.0, saver + dt / 0.25)
        if alive.sum() == 0:
            break
    for i in range(NBALL):
        if alive[i]:
            trail[i].append(tuple(p[i]))
            if len(trail[i]) > 9:
                trail[i].pop(0)
    bump_flash *= 0.85
    sling_flash[0] *= 0.85; sling_flash[1] *= 0.85
    for F in FLIPS:
        F.flash *= 0.85
    if frame % 15 == 0:
        build_keys.append((t, progress()))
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
    if t > TMAX or alive.sum() == 0:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [round(out_t[i], 1) for i in out_order]
print("seed", SEED, "outs", outs, "winner", NAMES[winner] if winner is not None else None,
      "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2), "dx", drain_x)
if not QUIET:
    print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
