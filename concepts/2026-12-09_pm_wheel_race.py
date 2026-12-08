"""2026-12-09 18:00 — NEW family "shape-erosion": "Wheel Race"
Three neon SHAPES — a pink triangle, a gold square and a cyan pentagon — race down three identical zigzag courses
side by side (gravity, real rigid-body tumbling: they pivot over their corners, so a sharp shape loses energy on
every corner and a round one rolls). Every hard crash chips off the corner that hit (glowing shard flies away): the
sharper the corner, the bigger the chip — so every shape slowly wears down into a wheel, and the rounder it gets the
faster it rolls. Spokes show the spin; a shape turns into a WHEEL (rim lights up) once every corner is blunt.
Further down, bump strips cause extra crashes and the last ramps get flatter, where only round shapes keep rolling.
First across the finish line wins; on the next bar the course floods in the winner's colour; tail loops back.
Sound: shape hitting ramps/walls = music (song.note); chip = pop; finish = chime; payoff = accent + whoosh.

usage: python3 concepts/2026-12-09_pm_wheel_race.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 10
DT = 1.0 / (FPS * SUB)
dt = DT
G = float(os.environ.get("GRAV", "1500"))
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120945, avoid=all posted recipes since 11-18 + 12-09 am ambient) -> chiptune 119 A mixolydian square
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
    ("musicbox", "B", "major", "musicbox"), ("kpop_bright", "G#", "major", "bell"), ("desert", "E", "harmonic_minor", "pluck"),
    ("jazzhop", "D", "major", "ep"), ("synthwave", "A#", "minor", "glass"), ("lofi", "C#", "dorian", "harp"),
    ("tropical", "E", "major", "steeldrum"), ("citypop", "D#", "major", "glass"), ("celtic", "B", "mixolydian", "flute"),
    ("ambient", "C", "lydian", "bell")]]
song = music.random_song(int(os.environ.get("MSEED", "2026120945")), avoid=RECENT)
assert song.genre == "chiptune" and song.bpm == 119, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

LANE_W = 360.0
NL = 3
REST = float(os.environ.get("REST", "0.12"))
MU = float(os.environ.get("MU", "0.5"))
VCHIP = float(os.environ.get("VCHIP", "180"))
CK = float(os.environ.get("CK", "0.7"))          # chip size factor
ANG_WHEEL = math.radians(float(os.environ.get("AW", "148")))
SIZE = float(os.environ.get("SIZE", "44"))        # circumradius at the start
ROLLDAMP = float(os.environ.get("RD", "0.0"))
RF = float(os.environ.get("RF", "150"))
STUCK = float(os.environ.get("STUCK", "2.0"))

COLS = [(1.0, 0.32, 0.62), (1.0, 0.80, 0.25), (0.25, 0.90, 1.0)]
NAMES = ["triangle", "square", "pentagon"]
NSIDES = [3, 4, 5]
HOT = (1.0, 0.22, 0.25)
WHITE = (1, 1, 1)

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)


# ---------------- course (lane-local x in [0, LANE_W]) ----------------
def build_course():
    """zigzag ramps; returns (segments, section bounds, finish_y). Same course for every lane."""
    segs = []
    secs = []
    y = float(os.environ.get("Y0", "580"))
    side = 1           # ramp descends to the right (+1) or left (-1)
    plan = os.environ.get("PLAN", "40:9,36:9,32b:11,29:12,26:13,23:14").split(",")
    gap = float(os.environ.get("GAP", "135"))
    for si, item in enumerate(plan):
        ang_s, n = item.split(":")
        bumps = ang_s.endswith("b")
        ang = math.radians(float(ang_s.rstrip("b")))
        y0 = y
        for k in range(int(n)):
            span = LANE_W - gap
            if side > 0:
                a = (0.0, y); b = (span, y + span * math.tan(ang))
            else:
                a = (LANE_W, y); b = (LANE_W - span, y + span * math.tan(ang))
            # fillet between the lane wall and the ramp start (no dead corner: a falling shape is turned onto the ramp)
            if RF > 0:
                d = np.array([b[0] - a[0], b[1] - a[1]]); d /= np.hypot(*d)
                phi = math.pi / 2 + ang
                Lt = RF / math.tan(phi / 2)
                T1 = np.array([a[0], a[1] - Lt]); T2 = np.array(a) + Lt * d
                cc = T1 + np.array([RF * side, 0.0])
                a1 = math.atan2(T1[1] - cc[1], T1[0] - cc[0]); a2 = math.atan2(T2[1] - cc[1], T2[0] - cc[0])
                da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
                prev = T1
                for q in range(1, 9):
                    aa = a1 + da * q / 8
                    pt = cc + RF * np.array([math.cos(aa), math.sin(aa)])
                    segs.append((tuple(prev), tuple(pt), "ramp"))
                    prev = pt
                a = tuple(T2)
            segs.append((a, b, "ramp"))
            if bumps:
                for u in (0.38, 0.68):
                    px = a[0] + (b[0] - a[0]) * u; py = a[1] + (b[1] - a[1]) * u
                    segs.append(((px - 9 * side, py - 0.5), (px, py - 13), "bump"))
                    segs.append(((px, py - 13), (px + 9 * side, py + 2), "bump"))
            y = b[1] + float(os.environ.get("DROP", "140"))
            side = -side
        secs.append((y0, y, si))
    finish = y - 40
    return segs, secs, finish


CSEGS, SECS, FINISH_Y = build_course()
RAMP_ENDS = []
for _i, (_a, _b, _k) in enumerate(CSEGS):
    if _k == "ramp" and (_i + 1 == len(CSEGS) or CSEGS[_i + 1][2] != "ramp" or abs(CSEGS[_i + 1][0][1] - _b[1]) > 1):
        if 5 < _b[0] < LANE_W - 5:
            RAMP_ENDS.append(_b)
WALLS = [((0.0, -400.0), (0.0, FINISH_Y + 400), "wall"), ((LANE_W, -400.0), (LANE_W, FINISH_Y + 400), "wall")]
FLOOR = [((0.0, FINISH_Y + 160), (LANE_W, FINISH_Y + 160), "floor")]
GATE_Y = 330.0
GATE = [((0.0, GATE_Y), (LANE_W / 2, GATE_Y), "gate"), ((LANE_W / 2, GATE_Y), (LANE_W, GATE_Y), "gate")]
ALLSEGS = CSEGS + WALLS + FLOOR + GATE
ACTIVE = np.ones(len(ALLSEGS), bool)
SEG_A = np.array([s[0] for s in ALLSEGS]); SEG_B = np.array([s[1] for s in ALLSEGS])
SEG_KIND = [s[2] for s in ALLSEGS]
RW = 3.0           # half thickness of course segments


def poly_props(V):
    """area, centroid, second moment about centroid (density 1) of a CCW polygon."""
    x, y = V[:, 0], V[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    A = cr.sum() / 2
    cx = ((x + x1) * cr).sum() / (6 * A); cy = ((y + y1) * cr).sum() / (6 * A)
    Ix = ((y * y + y * y1 + y1 * y1) * cr).sum() / 12
    Iy = ((x * x + x * x1 + x1 * x1) * cr).sum() / 12
    I = Ix + Iy - A * (cx * cx + cy * cy)
    return A, np.array([cx, cy]), I


class Body:
    def __init__(self, k, n):
        self.k = k
        self.lx = k * LANE_W
        ang0 = -math.pi / 2 + (math.pi / n if n % 2 == 0 else 0)
        a = ang0 + np.arange(n) * 2 * math.pi / n
        # cairo y is down: CCW in math coords = CW on screen; keep consistent with the area sign
        V = np.stack([SIZE * np.cos(a), SIZE * np.sin(a)], 1)
        A, c, I = poly_props(V)
        if A < 0:
            V = V[::-1]
        self.set_verts(V - c)
        self.x = np.array([LANE_W * rng.uniform(0.36, 0.56), GATE_Y - 3 - SIZE * math.cos(math.pi / n)])
        self.v = np.array([0.0, 0.0])
        self.th = 0.0
        self.om = 0.0
        self.chips = 0
        self.chip_cool = -9.0
        self.note_cool = -9.0
        self.wheel_t = None
        self.finish_t = None
        self.flash = 0.0
        self.rimflash = 0.0
        self.trail = []
        self.hit_cool = np.full(len(ALLSEGS), -9.0)
        self.still = 0.0
        self.out_t = None

    def set_verts(self, V):
        A, c, I = poly_props(V)
        self.V = V - c
        self.m = abs(A)
        self.I = abs(I)
        return c

    def world(self):
        c, s = math.cos(self.th), math.sin(self.th)
        R = np.array([[c, -s], [s, c]])
        return self.x + self.V @ R.T

    def angles(self):
        V = self.V
        a = np.roll(V, 1, 0) - V; b = np.roll(V, -1, 0) - V
        cosang = (a * b).sum(1) / (np.hypot(*a.T) * np.hypot(*b.T) + 1e-9)
        return np.arccos(np.clip(cosang, -1, 1))

    def is_wheel(self):
        return bool((self.angles() >= ANG_WHEEL).all())

    def radius(self):
        return float(np.hypot(*self.V.T).max())


BODIES = [Body(k, n) for k, n in enumerate(NSIDES)]
shards, sparks, events, build_keys = [], [], [], []
t = 0.0
winner = None
finish_t = None
payoff_pending = None
payoff_t = None


def chip(b, vi, Pw, vn):
    """knock the corner vi off: cut along a chord near it; sharper corner -> bigger chip."""
    V = b.V
    n = len(V)
    ang = b.angles()[vi]
    if ang >= ANG_WHEEL:
        return False
    P = V[vi]; A = V[(vi - 1) % n]; B = V[(vi + 1) % n]
    la, lb = np.hypot(*(A - P)), np.hypot(*(B - P))
    sharp = (math.pi - ang) / math.pi
    d = CK * sharp * min(la, lb) * min(1.0, 0.55 + vn / 1400)
    d = min(d, 0.45 * min(la, lb))
    if d < 2.5:
        return False
    P1 = P + (A - P) * d / la
    P2 = P + (B - P) * d / lb
    newV = np.vstack([V[:vi], [P1, P2], V[vi + 1:]])
    # shard (world coords) flies off with the local velocity + a kick away from the body
    c, s = math.cos(b.th), math.sin(b.th)
    R = np.array([[c, -s], [s, c]])
    tri = b.x + np.array([P, P1, P2]) @ R.T
    rel = tri.mean(0) - b.x
    vel = b.v + b.om * np.array([-rel[1], rel[0]])
    out = rel / (np.hypot(*rel) + 1e-9)
    shards.append(dict(p=tri - tri.mean(0), c=tri.mean(0), v=vel + out * fx_rng.uniform(160, 320) + np.array([0, -120]),
                       om=fx_rng.uniform(-14, 14), a=0.0, t=t, col=COLS[b.k]))
    for _ in range(9):
        sparks.append([tri.mean(0)[0] + b.lx, tri.mean(0)[1], fx_rng.uniform(6, 13), t, COLS[b.k]])
    cshift = b.set_verts(newV)
    b.x = b.x + R @ cshift
    b.chips += 1
    b.flash = 1.0
    song.sfx(t, "pop", float((b.lx + LANE_W / 2 - W / 2) / 500), min(0.6, 0.25 + vn / 2500))
    if b.wheel_t is None and b.is_wheel():
        b.wheel_t = t
        b.rimflash = 1.0
        song.sfx(t + 0.01, "chime", float((b.lx + LANE_W / 2 - W / 2) / 500), 0.35)
        events.append((t, "wheel", b.k))
    return True


def contacts(b):
    """vertex-vs-segment and segment-endpoint-vs-edge contacts. returns list of (point(world), normal, depth, seg, vi)."""
    out = []
    Pw = b.world()
    r = b.radius()
    # broad phase: segments near the body
    lo = b.x - r - 10; hi = b.x + r + 10
    smin = np.minimum(SEG_A, SEG_B); smax = np.maximum(SEG_A, SEG_B)
    near = np.where(ACTIVE & (smax[:, 0] > lo[0]) & (smin[:, 0] < hi[0]) & (smax[:, 1] > lo[1]) & (smin[:, 1] < hi[1]))[0]
    n = len(Pw)
    for si in near:
        a, bb = SEG_A[si], SEG_B[si]
        ab = bb - a; L2 = ab @ ab
        # vertices against the segment
        ap = Pw - a
        u = np.clip((ap @ ab) / L2, 0, 1)
        q = a + u[:, None] * ab
        d = Pw - q
        dist = np.hypot(d[:, 0], d[:, 1])
        for vi in np.where(dist < RW)[0]:
            nrm = d[vi] / dist[vi] if dist[vi] > 1e-6 else np.array([-ab[1], ab[0]]) / math.sqrt(L2)
            # normal must point away from the segment towards the body centre side
            if (b.x - q[vi]) @ nrm < 0:
                nrm = -nrm
            out.append((Pw[vi], nrm, RW - dist[vi], si, vi))
        # segment endpoints against the polygon edges (corner of a ramp poking into a face)
        for e in (a, bb):
            rel = e - b.x
            if rel @ rel > (r + RW) ** 2:
                continue
            best = None
            for k in range(n):
                p0, p1 = Pw[k], Pw[(k + 1) % n]
                ed = p1 - p0; el2 = ed @ ed
                uu = min(1, max(0, ((e - p0) @ ed) / el2))
                qq = p0 + uu * ed
                dd = np.hypot(*(e - qq))
                if 0.02 < uu < 0.98 and dd < RW and (best is None or dd < best[0]):
                    best = (dd, qq, ed)
            if best is not None:
                dd, qq, ed = best
                nrm = np.array([ed[1], -ed[0]]); nrm /= np.hypot(*nrm)
                if (b.x - e) @ nrm < 0:
                    nrm = -nrm
                out.append((e + nrm * 0.0, nrm, RW - dd, si, -1))
    return out


def step_body(b, dt):
    if b.finish_t is not None and t > b.finish_t + 6:
        return
    if b.out_t is not None:
        return
    b.v[1] += G * dt
    cs = contacts(b)
    if cs:
        # pre-impact normal velocities (for restitution + chipping)
        info = []
        for (P, nrm, dep, si, vi) in cs:
            r = P - b.x
            vp = b.v + b.om * np.array([-r[1], r[0]])
            vn = vp @ nrm
            info.append([P, nrm, dep, si, vi, r, vn, 0.0, 0.0])
        # chipping: hardest vertex impact above the threshold
        hard = [c for c in info if c[4] >= 0 and -c[6] > VCHIP]
        if hard and t - b.chip_cool > 0.12:
            c = min(hard, key=lambda c: c[6])
            if chip(b, c[4], c[0], -c[6]):
                b.chip_cool = t
                return step_body_after_chip(b, dt)
        # sound: impacts on the course = notes
        if t - b.note_cool > 0.18:
            vmax = max(-c[6] for c in info)
            if vmax > 120:
                b.note_cool = t
                song.note(t, float((b.lx + b.x[0] - W / 2) / 500), vel=min(1.0, 0.35 + vmax / 1200))
        for it in range(10):
            for c in info:
                P, nrm, dep, si, vi, r, vn0, jn_acc, jt_acc = c
                vp = b.v + b.om * np.array([-r[1], r[0]])
                vn = vp @ nrm
                rn = r[0] * nrm[1] - r[1] * nrm[0]
                kn = 1 / b.m + rn * rn / b.I
                target = -REST * vn0 if vn0 < -60 else 0.0
                jn = (target - vn) / kn
                new_acc = max(0.0, jn_acc + jn)
                jn = new_acc - jn_acc
                c[7] = new_acc
                imp = nrm * jn
                b.v += imp / b.m
                b.om += (r[0] * imp[1] - r[1] * imp[0]) / b.I
                # friction
                tg = np.array([-nrm[1], nrm[0]])
                vp = b.v + b.om * np.array([-r[1], r[0]])
                vt = vp @ tg
                rt = r[0] * tg[1] - r[1] * tg[0]
                kt = 1 / b.m + rt * rt / b.I
                jt = -vt / kt
                maxf = MU * c[7]
                new_t = max(-maxf, min(maxf, jt_acc + jt))
                jt = new_t - jt_acc
                c[8] = new_t
                imp = tg * jt
                b.v += imp / b.m
                b.om += (r[0] * imp[1] - r[1] * imp[0]) / b.I
        # position correction
        dmax = max(c[2] for c in info)
        nsum = sum(c[1] * c[2] for c in info)
        nl = np.hypot(*nsum)
        if nl > 1e-6:
            b.x += nsum / nl * dmax * 0.8
    b.om *= 1 - ROLLDAMP * dt
    b.x += b.v * dt
    b.th += b.om * dt


def step_body_after_chip(b, dt):
    b.x += b.v * dt
    b.th += b.om * dt


def leader():
    return max(BODIES, key=lambda b: b.x[1] if b.finish_t is None else 1e9 - b.finish_t)


cam_y = 0.0
def update_cam():
    global cam_y
    ys = [b.x[1] for b in BODIES]
    lead, last = max(ys), min(ys)
    tgt = lead - 0.62 * H if lead - last > 0.55 * H else (lead + last) / 2 - 0.45 * H
    tgt = max(0.0, min(tgt, FINISH_Y + 260 - H))
    cam_y += (tgt - cam_y) * 0.06


def progress():
    if payoff_t is not None:
        return 1.0
    lead = max(b.x[1] for b in BODIES)
    return float(np.clip(0.08 + 0.75 * lead / FINISH_Y + 0.1 * sum(b.wheel_t is not None for b in BODIES) / 3, 0, 1))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, 3 * H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(300)]
SECCOLS = [(0.55, 0.45, 1.0), (0.40, 0.65, 1.0), (0.30, 0.85, 0.95), (0.40, 1.0, 0.75), (0.78, 0.55, 1.0), (1.0, 0.45, 0.62), (1.0, 0.6, 0.5)]
PAL = {"bg": ((0.02, 0.01, 0.06), (0.0, 0.0, 0.02))}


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


def sec_col(y):
    for (y0, y1, si) in SECS:
        if y < y1:
            return SECCOLS[si % len(SECCOLS)]
    return SECCOLS[(len(SECS) - 1) % len(SECCOLS)]


def body_col(b):
    if b.out_t is None:
        return COLS[b.k]
    return neon.mix(COLS[b.k], (0.45, 0.45, 0.5), min(1.0, (t - b.out_t) / 0.6) * 0.8)


def draw_body(b, oy):
    P = b.world() + np.array([b.lx, -oy])
    c = body_col(b)
    wheel = b.wheel_t is not None
    cx, cy = b.x[0] + b.lx, b.x[1] - oy
    r = b.radius()
    glow_dot(cx, cy, r * 2.1, c, 0.22 + 0.25 * b.flash + (0.15 if wheel else 0))
    # glassy fill
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.3, 0, cx, cy, r * 1.1)
    g.add_color_stop_rgba(0, *neon.mix(c, WHITE, 0.5), 0.35); g.add_color_stop_rgba(1, *c, 0.10)
    ctx.set_source(g)
    ctx.move_to(*P[0])
    for q in P[1:]:
        ctx.line_to(*q)
    ctx.close_path(); ctx.fill(); ctx.restore()
    # spokes (show the spin)
    for k in range(3):
        a = b.th + k * 2 * math.pi / 3
        tube([(cx, cy), (cx + 0.62 * r * math.cos(a), cy + 0.62 * r * math.sin(a))], c, 0.55, 2.5)
    rc = neon.mix(c, WHITE, 0.25 + 0.5 * b.flash)
    tube([tuple(q) for q in P], rc, 1.0, 5.0 + (1.5 if wheel else 0), 1.0 + 0.8 * b.flash + 0.8 * b.rimflash, closed=True)
    glow_dot(cx, cy, 10, WHITE, 0.6)
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.arc(cx, cy, 4, 0, 2 * math.pi); ctx.fill()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    oy = cam_y
    pr = progress()
    # glow + stars (parallax)
    sc = sec_col(oy + H / 2)
    if winner is not None and payoff_t is not None:
        sc = COLS[winner]
    rg = cairo.RadialGradient(W / 2, H * 0.55, 0, W / 2, H * 0.55, 1150)
    ga = 0.05 + 0.08 * pr
    if payoff_t is not None:
        ga = 0.10 + 0.25 * math.exp(-(t - payoff_t) * 1.0)
    rg.add_color_stop_rgba(0, *sc, ga); rg.add_color_stop_rgba(1, *sc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        yy = (y - oy * 0.3) % (3 * H) - H
        if -5 < yy < H + 5:
            ctx.set_source_rgba(0.8, 0.85, 1.0, a); ctx.arc(x, yy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    flood = None
    if payoff_t is not None:
        flood = COLS[winner]
    # lanes + course
    for k in range(NL):
        lx = k * LANE_W
        for (a, bb, kind) in CSEGS:
            if max(a[1], bb[1]) < oy - 60 or min(a[1], bb[1]) > oy + H + 60:
                continue
            cc = sec_col(a[1])
            if flood is not None:
                cc = neon.mix(cc, flood, min(1.0, (t - payoff_t) * 2.5))
            if kind == "bump":
                if bb[1] < a[1] - 5:          # first half of a bump: draw the whole bump once as a glowing dome
                    bx_, by_ = bb[0] + lx, bb[1] - oy + 11
                    glow_dot(bx_, by_ - 4, 22, cc, 0.45)
                    ctx.save(); ctx.set_source_rgba(*neon.mix(cc, (1, 1, 1), 0.55), 0.95)
                    ctx.arc(bx_, by_, 11, math.pi, 2 * math.pi); ctx.close_path(); ctx.fill(); ctx.restore()
                continue
            tube([(a[0] + lx, a[1] - oy), (bb[0] + lx, bb[1] - oy)], cc, 0.9 if kind == "ramp" else 1.0, 4.5 if kind == "ramp" else 3.5)
        for (ex, ey) in RAMP_ENDS:
            if oy - 30 < ey < oy + H + 30:
                cc = sec_col(ey) if flood is None else neon.mix(sec_col(ey), flood, min(1.0, (t - payoff_t) * 2.5))
                glow_dot(ex + lx, ey - oy, 16, cc, 0.5)
                ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(ex + lx, ey - oy, 3.5, 0, 2 * math.pi); ctx.fill()
    # start gate: two flaps hinged at the lane walls, swing down when it opens
    gy = GATE_Y - oy
    if gy > -40:
        ga_ = 0.0 if t < RELEASE else min(1.0, (t - RELEASE) / 0.25) * 1.45
        gal = 1.0 if t < RELEASE else max(0.0, 1 - (t - RELEASE) / 1.2)
        for k in range(NL):
            lx = k * LANE_W
            L = LANE_W / 2 - 4
            if gal > 0:
                tube([(lx + 2, gy), (lx + 2 + L * math.cos(ga_), gy + L * math.sin(ga_))], (1.0, 1.0, 1.0), gal, 4.5)
                tube([(lx + LANE_W - 2, gy), (lx + LANE_W - 2 - L * math.cos(ga_), gy + L * math.sin(ga_))], (1.0, 1.0, 1.0), gal, 4.5)
    for k in range(NL + 1):
        x = k * LANE_W
        x = min(max(x, 4), W - 4)
        tube([(x, -10), (x, H + 10)], neon.mix((0.6, 0.6, 0.9), sec_col(oy + H / 2), 0.5), 0.45, 3.0)
    # finish line
    fy = FINISH_Y - oy
    if -20 < fy < H + 20:
        for k in range(NL):
            lx = k * LANE_W
            on = finish_t is not None and BODIES[k].finish_t is not None
            cc = COLS[k] if on else (1.0, 1.0, 1.0)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_dash([18, 12]); ctx.set_line_width(5)
            ctx.set_source_rgba(*cc, 0.7); ctx.move_to(lx + 10, fy); ctx.line_to(lx + LANE_W - 10, fy); ctx.stroke(); ctx.restore()
            glow_dot(lx + LANE_W / 2, fy, 120, cc, 0.12)
    for b in BODIES:
        draw_body(b, oy)
    # shards
    for s in shards:
        dts = t - s["t"]
        al = max(0.0, 1 - dts / 1.3)
        if al <= 0:
            continue
        c = s["c"] + s["v"] * dts + np.array([0, 0.5 * G * dts * dts])
        a = s["om"] * dts
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        q = s["p"] @ R.T + c
        lx = 0
        for b in BODIES:
            if b.col_ref is s["col"]:
                lx = b.lx
        pts = [(x + lx, y - oy) for x, y in q]
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_rgba(*s["col"], 0.35 * al)
        ctx.move_to(*pts[0]); ctx.line_to(*pts[1]); ctx.line_to(*pts[2]); ctx.close_path(); ctx.fill(); ctx.restore()
        tube(pts, s["col"], al, 3.5, closed=True)
    lv = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.5
        by.setdefault((c, round(al, 1)), []).append((x, y - oy - 30 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    # race-order dots on top band
    ctx.save(); ctx.set_source_rgba(0, 0, 0, 0.45); ctx.rectangle(0, 0, W, 92); ctx.fill(); ctx.restore()
    order = sorted(BODIES, key=lambda b: (b.finish_t if b.finish_t is not None else 1e6, -b.x[1]))
    for i, b in enumerate(order):
        x = W / 2 + (i - 1) * 120
        bc = body_col(b)
        glow_dot(x, 46, 46, bc, 0.35 if b.out_t is None else 0.12)
        n = len(b.V)
        rr = 22
        pts = [(x + rr * math.cos(b.th + j * 2 * math.pi / n - math.pi / 2), 46 + rr * math.sin(b.th + j * 2 * math.pi / n - math.pi / 2)) for j in range(n)]
        tube(pts, bc, 1.0 if b.out_t is None else 0.6, 3.0, closed=True)
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.45 - dtp * 2.8)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        if dtp < 1.2:
            a = 1 - dtp / 1.2
            wb = BODIES[winner]
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(COLS[winner], (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(wb.x[0] + wb.lx, wb.x[1] - oy, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


for b in BODIES:
    b.col_ref = COLS[b.k]

ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

RELEASE = float(os.environ.get("RELEASE", "0")) or 2 * BEAT
released = False
frame = 0
log = []
while True:
    for _ in range(SUB):
        if t >= RELEASE and not released:
            released = True
            ACTIVE[-2:] = False
            song.sfx(t, "whoosh", 0.0, 0.45)
            song.sfx(t, "zap", 0.0, 0.25)
        if True:
            for b in BODIES:
                step_body(b, dt)
                if b.finish_t is None and b.out_t is None and t > RELEASE + 1.0:
                    if math.hypot(*b.v) < 6 and abs(b.om) < 0.15:
                        b.still += dt
                        if b.still > STUCK:
                            b.out_t = t
                            song.sfx(t, "thump", float((b.lx + LANE_W / 2 - W / 2) / 500), 0.35)
                            events.append((t, "stuck", b.k))
                    else:
                        b.still = 0.0
                if b.finish_t is None and b.x[1] >= FINISH_Y:
                    b.finish_t = t
                    song.sfx(t, "chime", float((b.lx + LANE_W / 2 - W / 2) / 500), 0.5 if winner is None else 0.25)
                    events.append((t, "finish", b.k))
                    if winner is None:
                        winner = b.k
                        finish_t = t
                        payoff_pending = song.next_bar(t + 0.3)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            payoff_t = t
            song.accent(t)
            song.sfx(t, "whoosh", 0.0, 0.7)
            events.append((t, "payoff", winner))
        t += dt
    for b in BODIES:
        b.flash *= 0.85
        b.rimflash *= 0.93
    update_cam()
    if frame == 0:
        cam_y = 0.0
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), [int(b.x[1]) for b in BODIES], [len(b.V) for b in BODIES], [int(math.hypot(*b.v)) for b in BODIES], [int(b.x[0]) for b in BODIES]))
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
print("seed", SEED, "winner", winner is not None and NAMES[winner], "finish", finish_t and round(finish_t, 2),
      "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2), "finish_y", int(FINISH_Y))
print("finishes", [(round(e[0], 1), NAMES[e[2]]) for e in events if e[1] == "finish"])
print("stuck", [(round(e[0], 1), NAMES[e[2]]) for e in events if e[1] == "stuck"], "wheels", [(round(e[0], 1), NAMES[e[2]]) for e in events if e[1] == "wheel"], "chips", [b.chips for b in BODIES], "sides", [len(b.V) for b in BODIES])
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
