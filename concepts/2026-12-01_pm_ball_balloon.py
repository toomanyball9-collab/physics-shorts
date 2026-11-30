"""2026-12-01 18:00 — soft-body (new family): "Ball Balloon"
A neon rubber balloon is tied to a tap. The tap drops a ball into it on the beat (1 -> 2 -> 4 -> 6 per beat,
switching on bar lines; colour changes every 4 bars so the balloon fills in colour layers). The balloon is a real
elastic membrane: the weight of the balls stretches it, it sags into a teardrop, wobbles on every landing and gets
thinner as it stretches (thickness = how much stretch it has left; it warms from rose to red). When the most
stretched spot reaches its limit it shakes, and on the bar the rubber rips there: the tear runs around the
balloon, the two halves snap back up to the tap and every ball falls out. Tail crossfades to the opening.
Sound: balls bouncing off the rubber = music (song.note); ball landings on the pile = tick;
rip = pop + shatter-free snap (whoosh) + thump of the falling load.

usage: python3 concepts/2026-12-01_pm_ball_balloon.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 6
ITERS = int(os.environ.get("ITERS", "8"))
BR = float(os.environ.get("BR", "15"))
G = 1500.0
TAIL = 3.0
DT = 1.0 / (FPS * SUB)
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = "out_noaudio.mp4"
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
MUSIC_SEED = int(os.environ.get("MSEED", "2026120121"))
RECENT = [dict(genre="synthwave", bpm=106, key="G", mode="minor", lead="glass"),
          dict(genre="kpop_bright", bpm=117, key="E", mode="major", lead="pluck"),
          dict(genre="dreamwave", bpm=88, key="D#", mode="lydian", lead="celesta"),
          dict(genre="celtic", bpm=102, key="A#", mode="dorian", lead="harp"),
          dict(genre="gamelan", bpm=93, key="C", mode="phrygian", lead="marimba"),
          dict(genre="tropical", bpm=103, key="A", mode="mixolydian", lead="pluck"),
          dict(genre="cinematic", bpm=83, key="D#", mode="harmonic_minor", lead="bell"),
          dict(genre="waltz", bpm=100, key="F#", mode="major", lead="harp")]
song = music.random_song(MUSIC_SEED, avoid=RECENT)
BEAT = song.beat
BAR = song.chord_len

BCOLS = [(0.45, 0.85, 1.0), (0.55, 1.0, 0.78), (1.0, 0.86, 0.40), (1.0, 0.60, 0.42), (0.80, 0.55, 1.0), (0.40, 0.65, 1.0)]
RUBBER = (1.0, 0.38, 0.72)
HOT = (1.0, 0.18, 0.22)
TAPC = (0.70, 0.85, 1.0)
PAL = {"bg": ((0.02, 0.02, 0.07), (0.00, 0.00, 0.03)), "ring": RUBBER, "balls": BCOLS, "accent": (1, 1, 1)}

CX = W / 2
NW = float(os.environ.get("NW", "30"))         # neck half-width
NECK_Y = float(os.environ.get("NECKY", "470"))
NOZ_Y = NECK_Y - 80.0
NECKN = 8                                      # the neck rubber is thicker (never tears)
R0 = float(os.environ.get("R0", "128"))        # rest radius of the empty balloon
NSEG = int(os.environ.get("NSEG", "100"))
MT = 3.0                                       # membrane half-thickness (collision)
KS = float(os.environ.get("KS", "2500"))      # rubber stiffness per link (force per px of stretch)
CD = float(os.environ.get("CD", "100"))         # damping along the links
MN = float(os.environ.get("MN", "5"))          # node inertia (ball = 1)
SMK = float(os.environ.get("SMK", "0.012"))
NGW = float(os.environ.get("NGW", "0.25"))     # node weight (in balls)
S_TEAR = float(os.environ.get("STEAR", "1.75")) # strain at which the rubber rips
TIERS = [float(x) for x in os.environ.get("TIERS", "8,22,38").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
RATES = [1, 2, 4, 6]
PRE = int(os.environ.get("PRE", "40"))
PUSH = float(os.environ.get("PUSH", "8"))      # tap pressure (in g) on balls in the nozzle
PZ = float(os.environ.get("PZ", "40"))
JIT = float(os.environ.get("JIT", "110"))      # sideways speed of drops (so they bounce off the rubber)

# ---- membrane rest shape: arc of a circle through both neck points
_ch = math.asin(NW / R0)
_cy = NECK_Y + math.sqrt(R0 ** 2 - NW ** 2)
_arc = R0 * (2 * math.pi - 2 * _ch)
L0 = _arc / NSEG
_ang = np.linspace(math.pi + (math.pi / 2 - _ch), math.pi + (math.pi / 2 - _ch) - (2 * math.pi - 2 * _ch), NSEG + 1)
# start at the left neck point (angle measured with y down): x = cx + R cos, y = cy + R sin
a0 = math.atan2(NECK_Y - _cy, -NW)
_ang = a0 - np.linspace(0, 2 * math.pi - 2 * _ch, NSEG + 1)
X = np.stack([CX + R0 * np.cos(_ang), _cy + R0 * np.sin(_ang)], 1)
X[0] = [CX - NW, NECK_Y]; X[-1] = [CX + NW, NECK_Y]
XV = np.zeros_like(X)
WN = np.full(NSEG + 1, 1.0 / MN); WN[0] = 0.0; WN[-1] = 0.0
LINK = np.ones(NSEG, bool)                     # segment intact
# static walls: the nozzle (balls fall through it into the neck)
STAT = [((CX - NW - 8, NOZ_Y - 60), (CX - NW - 2, NECK_Y - 6)), ((CX + NW + 8, NOZ_Y - 60), (CX + NW + 2, NECK_Y - 6))]

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0)
t = 0.0
strain = np.zeros(NSEG)
smax = 0.0
heat = 0.0
limit_t = None
rip_pending = None
payoff_t = None
rip_front = []           # [index, direction]
sparks, events, build_keys = [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
max_n = 0
inside_n = 0
wob = 0.0


def per_beat(tt):
    b = int(tt / BAR)
    k = sum(1 for tb in TIER_BARS if b >= tb)
    return RATES[k]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def progress():
    if payoff_t is not None:
        return 1.0
    return float(np.clip(0.08 + 0.72 * smax / S_TEAR + 0.2 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        x = CX + rng.uniform(-NW + BR + 2, NW - BR - 2)
        if len(p) and (np.hypot(p[:, 0] - x, p[:, 1] - (NOZ_Y - 20)) < 2 * BR + 2).any():
            next_drop += 0.02                  # nozzle busy: wait a moment
            continue
        add_balls(np.array([[x, NOZ_Y - 20]]), np.array([[rng.uniform(-JIT, JIT), 420.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def smooth_membrane():
    """light bending stiffness: smooths slack wrinkles."""
    sm = np.zeros(NSEG + 1, bool)
    sm[1:-1] = LINK[:-1] & LINK[1:]
    mid = 0.5 * (X[:-2] + X[2:])
    X[1:-1][sm[1:-1]] += SMK * (mid[sm[1:-1]] - X[1:-1][sm[1:-1]])


def membrane_constraints(lam, at):
    """XPBD distance constraints (tension only: rubber can go slack, it can't push)."""
    global X
    d = X[1:] - X[:-1]
    L = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    C = L - L0
    act = LINK & (C > 0)
    n = d / L[:, None]
    w1, w2 = WN[:-1], WN[1:]
    dl = np.zeros(NSEG)
    dl[act] = (-C[act] - at * lam[act]) / (w1[act] + w2[act] + at)
    lam += dl
    corr = n * dl[:, None] * 0.55
    dX = np.zeros_like(X)
    np.add.at(dX, np.arange(NSEG), -w1[:, None] * corr)
    np.add.at(dX, np.arange(1, NSEG + 1), w2[:, None] * corr)
    X += dX
    # light bending: smooth slack wrinkles (only where both neighbours are linked)
    sm = np.zeros(NSEG + 1, bool)
    sm[1:-1] = LINK[:-1] & LINK[1:]
    mid = 0.5 * (X[:-2] + X[2:])
    X[1:-1][sm[1:-1]] += 0.04 * (mid[sm[1:-1]] - X[1:-1][sm[1:-1]])


def contact_pairs():
    if not len(p):
        return np.zeros(0, int), np.zeros(0, int)
    segmid = 0.5 * (X[1:] + X[:-1])
    seglen = np.hypot(*(X[1:] - X[:-1]).T)
    rr = BR + MT + seglen.max() / 2 + 10
    tb = cKDTree(p); ts = cKDTree(segmid)
    sm = tb.sparse_distance_matrix(ts, rr, output_type="ndarray")
    if not len(sm):
        return np.zeros(0, int), np.zeros(0, int)
    bi, si = sm["i"].astype(int), sm["j"].astype(int)
    ok = LINK[si]
    return bi[ok], si[ok]


def membrane_contacts(bi, si):
    """balls stay inside the rubber: positional push split by mass between ball and the two nodes."""
    global p, X
    if not len(bi):
        return np.zeros(len(p), bool)
    R = BR + MT
    a = X[si]; b = X[si + 1]
    ab = b - a
    L2 = (ab ** 2).sum(1) + 1e-9
    ap = p[bi] - a
    u = np.clip((ap * ab).sum(1) / L2, 0, 1)
    c = a + ab * u[:, None]
    nin = np.stack([ab[:, 1], -ab[:, 0]], 1) / np.sqrt(L2)[:, None]       # interior normal
    sd = ((p[bi] - c) * nin).sum(1)
    m = (sd < R) & (sd > -2.2 * R)
    if not m.any():
        return np.zeros(len(p), bool)
    bi, si, u, nin, sd = bi[m], si[m], u[m], nin[m], sd[m]
    depth = R - sd
    w1, w2 = WN[si], WN[si + 1]
    ws = (1 - u) ** 2 * w1 + u ** 2 * w2
    wb = 1.0
    tot = wb + ws
    # several segments can push the same ball: average per ball
    cnt = np.bincount(bi, minlength=len(p)).astype(float)
    k = 1.0 / np.maximum(1.0, cnt[bi])
    np.add.at(p, bi, nin * (depth * wb / tot * k)[:, None])
    sg = depth / tot
    dXn = np.zeros_like(X); cn = np.zeros(len(X))
    np.add.at(dXn, si, -nin * (sg * (1 - u) * w1)[:, None])
    np.add.at(dXn, si + 1, -nin * (sg * u * w2)[:, None])
    np.add.at(cn, si, (1 - u)); np.add.at(cn, si + 1, u)
    X += dXn / np.maximum(1.0, cn)[:, None]
    hit = np.zeros(len(p), bool)
    hit[bi] = True
    return hit


def static_walls():
    global p
    R = BR + 4
    for a, b in STAT:
        a = np.array(a); b = np.array(b)
        ab = b - a; L2 = ab @ ab
        u = np.clip(((p - a) @ ab) / L2, 0, 1)
        c = a + u[:, None] * ab
        d = p - c
        dist = np.hypot(d[:, 0], d[:, 1]) + 1e-9
        m = dist < R
        if m.any():
            p[m] += d[m] / dist[m, None] * (R - dist[m])[:, None]


def physics_step(dt):
    global p, v, col, note_cool, tick_cool, max_n, X, XV
    n = len(p)
    # membrane: explicit rubber springs (tension only) + gravity, then positional contacts
    dX = X[1:] - X[:-1]
    Ls = np.hypot(dX[:, 0], dX[:, 1]) + 1e-9
    nn = dX / Ls[:, None]
    ten = np.where(LINK, KS * np.maximum(0.0, Ls - L0), 0.0)
    rv = ((XV[1:] - XV[:-1]) * nn).sum(1)
    ten += np.where(LINK & (Ls > L0), CD * rv, 0.0)
    Fm = np.zeros_like(X)
    Fm[:-1] += nn * ten[:, None]
    Fm[1:] -= nn * ten[:, None]
    XV += Fm * WN[:, None] * dt
    XV[:, 1] += G * NGW / MN * dt              # rubber is light (weight NGW of a ball per node) but inertially heavy
    XV *= 1 - 1.5 * dt
    Xp = X.copy()
    X += XV * dt
    X[0] = [CX - NW, NECK_Y]; X[-1] = [CX + NW, NECK_Y]
    if n:
        v[:, 1] += G * dt
        v -= v * 0.08 * dt
        # the tap pushes: balls in the nozzle / neck are driven down into the balloon (like water pressure)
        inz = (np.abs(p[:, 0] - CX) < NW + 12) & (p[:, 1] < NECK_Y + PZ) & (p[:, 1] > NOZ_Y - 80)
        if inz.any() and payoff_t is None:
            v[inz, 1] += PUSH * G * dt
    pp = p.copy()
    if n:
        p += v * dt
    bi, si = contact_pairs()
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
        if n:
            contact |= membrane_contacts(bi, si)
            static_walls()
        smooth_membrane()
        X[0] = [CX - NW, NECK_Y]; X[-1] = [CX + NW, NECK_Y]
    XV = (X - Xp) / dt
    sxv = np.hypot(XV[:, 0], XV[:, 1])
    f = sxv > 2500
    if f.any():
        XV[f] *= (2500 / sxv[f])[:, None]
    if not n:
        return
    nv = (p - pp) / dt
    spd0 = np.hypot(v[:, 0], v[:, 1])
    hitw = np.where(contact & (spd0 > 380) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.8 * spd0))[0]
    for ii in hitw:
        if t - note_cool[ii] > 0.35 and payoff_t is None:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 450), vel=min(1.0, 0.3 + spd0[ii] / 1500))
    if i is not None:
        cnt = np.bincount(np.concatenate([i, j]), minlength=n)
        calm = cnt >= 3
        nv[calm] *= 1 - 4.0 * dt
        if t - tick_cool > 0.13 and payoff_t is None:
            dv = v[:, 1] - nv[:, 1]
            land = np.where(dv > 600)[0]
            if len(land) > 0:
                tick_cool = t
                song.sfx(t, "tick", float((p[land[0], 0] - W / 2) / 500), min(0.3, 0.07 + len(land) / 50))
    nv[contact] *= 1 - 1.5 * dt
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = sp > 1500
    if fast.any():
        nv[fast] *= (1500 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 120)
    if not keep.all():
        p, v, col, note_cool = p[keep], v[keep], col[keep], note_cool[keep]


def membrane_state():
    global strain, smax, limit_t, rip_pending, inside_n
    d = X[1:] - X[:-1]
    L = np.hypot(d[:, 0], d[:, 1])
    s = np.maximum(0.0, L / L0 - 1)
    # smooth over neighbours (a spot, not one link)
    ker = np.array([0.25, 0.5, 0.25])
    s2 = np.convolve(s, ker, mode="same")
    strain = 0.8 * strain + 0.2 * s2 if t > 0 else s2
    cand = LINK.copy(); cand[:NECKN] = False; cand[-NECKN:] = False
    smax = float(strain[cand].max()) if cand.any() else 0.0
    if payoff_t is None:
        below = p[:, 1] > NECK_Y
        inside_n = int(below.sum())
    if limit_t is None and smax >= S_TEAR and payoff_t is None:
        limit_t = t
        rip_pending = song.next_bar(t + 0.3)
        events.append((t, "limit", tear_index()))


def tear_index():
    cand = LINK.copy(); cand[:NECKN] = False; cand[-NECKN:] = False
    return int(np.argmax(np.where(cand, strain, -1)))


def do_rip():
    global payoff_t
    payoff_t = t
    k = tear_index()
    LINK[k] = False
    rip_front.append([k - 1, -1]); rip_front.append([k + 1, 1])
    song.accent(t)
    song.sfx(t, "pop", 0.0, 1.0)
    song.sfx(t, "whoosh", 0.0, 0.8)
    song.sfx(t + 0.35, "thump", 0.0, 0.8)
    c = neon.mix(RUBBER, HOT, 0.8)
    mx, my = 0.5 * (X[k] + X[k + 1])
    for _ in range(80):
        a = fx_rng.uniform(0, 2 * math.pi); r = fx_rng.uniform(0, 60)
        sparks.append([mx + math.cos(a) * r, my + math.sin(a) * r, fx_rng.uniform(8, 22), t, c])
    events.append((t, "rip", k))


def advance_rip():
    """the tear runs along the stretched rubber in both directions (a few links per frame)."""
    for fr in rip_front:
        for _ in range(4):
            k = fr[0]
            if NECKN <= k < NSEG - NECKN and LINK[k]:
                LINK[k] = False
                mx, my = 0.5 * (X[k] + X[k + 1])
                if fx_rng.random() < 0.5:
                    sparks.append([mx, my, fx_rng.uniform(6, 14), t, neon.mix(RUBBER, (1, 1, 1), 0.3)])
                fr[0] += fr[1]


def preload():
    global t
    xs = np.arange(-6, 7) * (2 * BR + 1)
    k = 0; row = 0
    ybot = _cy + R0 - BR - 8
    while k < PRE:
        for x in xs:
            if k >= PRE:
                break
            yy = ybot - row * (2 * BR - 2)
            xx = CX + x + (BR if row % 2 else 0)
            if (xx - CX) ** 2 + (yy - _cy) ** 2 < (R0 - BR - 6) ** 2:
                add_balls(np.array([[xx + rng.uniform(-1, 1), yy]]), np.zeros((1, 2)), [len(BCOLS) - 1 - (row // 2) % 2])
                k += 1
        row += 1
        if row > 40:
            break
    for _ in range(int(2.5 / DT)):
        physics_step(DT)
    v[:] = 0
    XV[:] = 0
    t = 0.0


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(BCOLS, BR, glow=2.5, glow_alpha=0.5)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(200)]


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(40, 0.04), (24, 0.08), (13, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 5)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.95 * alpha); ctx.set_line_width(width * 0.9)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def glow_dot(x, y, r, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(0.4, *c, a * 0.35); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def seg_colour(s):
    k = float(np.clip(s / S_TEAR, 0, 1))
    c = neon.mix(RUBBER, (1.0, 0.55, 0.45), min(1, k / 0.6))
    return neon.mix(c, HOT, max(0.0, (k - 0.6) / 0.4))


def draw_tap():
    # pipe from the upper left into a downward nozzle
    ty = NOZ_Y - 250
    pipe = [(-20, ty + 150), (CX - 110, ty + 150), (CX - 60, ty + 160), (CX - NW - 14, ty + 200), (CX - NW - 8, NOZ_Y - 60)]
    pipe2 = [(-20, ty + 110), (CX - 100, ty + 110), (CX + 20, ty + 125), (CX + NW + 14, ty + 190), (CX + NW + 8, NOZ_Y - 60)]
    tube(pipe, TAPC, 0.8, 5.0)
    tube(pipe2, TAPC, 0.8, 5.0)
    tube([(CX - NW - 8, NOZ_Y - 60), (CX - NW - 2, NECK_Y - 6)], TAPC, 1.0, 5.0)
    tube([(CX + NW + 8, NOZ_Y - 60), (CX + NW + 2, NECK_Y - 6)], TAPC, 1.0, 5.0)
    last = next_drop - BEAT / per_beat(max(0.0, next_drop - 1e-3))
    pulse = max(0.0, 1 - (t - last) / 0.15) if drop_k and payoff_t is None else 0.0
    glow_dot(CX, NOZ_Y - 40, 70, TAPC, 0.15 + 0.3 * pulse)
    # valve wheel on the pipe + next colour
    glow_dot(CX - 220, ty + 130, 30, BCOLS[colour_at(t)], 0.55)
    ctx.set_source_rgba(*neon.mix(TAPC, (1, 1, 1), 0.5), 0.9); ctx.set_line_width(4)
    ctx.arc(CX - 220, ty + 130, 16, 0, 2 * math.pi); ctx.stroke()


def draw_membrane(ox, oy, front):
    pts = X + [ox, oy]
    if not front:
        # translucent rubber skin behind the balls (only while intact)
        if payoff_t is None:
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.close_path()
            k = smax / S_TEAR
            c = neon.mix(RUBBER, HOT, max(0, k - 0.6) / 0.4 * 0.7)
            ctx.set_source_rgba(*c, 0.11 + 0.06 * k); ctx.fill()
        return
    # neon rubber: each link drawn with its own thickness (thinner = more stretched) and colour
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    pulse = 1.0
    if limit_t is not None and payoff_t is None:
        pulse = 1.0 + 0.8 * (0.5 + 0.5 * math.sin(t * 26))
    for w, a in [(34, 0.05), (20, 0.10), (11, 0.18)]:
        for k in range(NSEG):
            if not LINK[k]:
                continue
            s = strain[k]
            th = 1.0 / (1.0 + 0.55 * s)
            if k < NECKN or k >= NSEG - NECKN:
                s, th = 0.0, 1.3
            c = seg_colour(s)
            ctx.set_source_rgba(*c, min(1.0, 1.5 * a * pulse * (1.0 + 0.6 * min(1, s / S_TEAR))))
            ctx.set_line_width(w * (0.55 + 0.45 * th))
            ctx.move_to(*pts[k]); ctx.line_to(*pts[k + 1]); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(NSEG):
        if not LINK[k]:
            continue
        s = strain[k]
        th = 1.0 / (1.0 + 0.55 * s)
        if k < NECKN or k >= NSEG - NECKN:
            s, th = 0.0, 1.3
        c = seg_colour(s)
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.95)
        ctx.set_line_width(2.4 + 8.0 * th)
        ctx.move_to(*pts[k]); ctx.line_to(*pts[k + 1]); ctx.stroke()
    ctx.restore()
    # glossy highlight on the balloon (upper left), fades as it stretches thin
    if payoff_t is None:
        n = NSEG
        seg = pts[int(n * 0.12):int(n * 0.3)]
        cen = pts.mean(0)
        hl = [tuple(cen + (q - cen) * 0.86) for q in seg]
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(1, 1, 1, 0.25)
        ctx.set_line_width(6)
        ctx.move_to(*hl[0])
        for q in hl[1:]:
            ctx.line_to(*q)
        ctx.stroke(); ctx.restore()
    # knot / tie ring at the neck
    glow_dot(CX, NECK_Y, 40, RUBBER, 0.4)
    ctx.set_source_rgba(*neon.mix(RUBBER, (1, 1, 1), 0.5), 0.95); ctx.set_line_width(5)
    ctx.move_to(CX - NW - 12, NECK_Y + 2); ctx.line_to(CX + NW + 12, NECK_Y + 2); ctx.stroke()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    k = smax / S_TEAR
    gc = neon.mix(RUBBER, HOT, max(0.0, k - 0.6) / 0.4 * 0.6)
    cen = X.mean(0)
    rg = cairo.RadialGradient(cen[0], cen[1], 0, cen[0], cen[1], 1100)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint()
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.8, 0.8, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if limit_t is not None and payoff_t is None:
        shake = 4.0
    elif k > 0.85 and payoff_t is None:
        shake = 2.5 * (k - 0.85) / 0.15
    if payoff_t is not None:
        shake = max(shake, 12 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) * 0.5 if shake > 0 else 0.0
    draw_tap()
    draw_membrane(ox, oy, False)
    vis = p[:, 1] < H + 40
    SPR.draw(ctx, [(x + ox * 0.6, y) for x, y in p[vis]], list(col[vis]))
    draw_membrane(ox, oy, True)
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.6
        by.setdefault((c, round(al, 1)), []).append((x, y + 80 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(80)
        txt = f"{inside_n}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1830)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix(RUBBER, HOT, max(0, k - 0.6) / 0.4 * 0.6), (1, 1, 1), 0.35)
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
            ctx.set_source_rgba(*neon.mix(RUBBER, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(RIP_XY[0], RIP_XY[1], 50 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
RIP_XY = (CX, 900.0)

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
        physics_step(DT)
        if rip_pending is not None and payoff_t is None and t >= rip_pending:
            kk = tear_index()
            RIP_XY = tuple(0.5 * (X[kk] + X[kk + 1]))
            do_rip()
        t += DT
    if payoff_t is not None:
        advance_rip()
    membrane_state()
    if frame % 15 == 0:
        build_keys.append((t, progress()))
        if frame % 60 == 0:
            ks = int(np.argmax(strain))
            log.append((round(t, 1), inside_n, round(smax, 2), ks))
            if DEBUG:
                print(f"t={t:5.1f} n={len(p)} inside={inside_n} smax={smax:.2f} at={ks} low={X[:, 1].max():.0f} wide={X[:, 0].max() - X[:, 0].min():.0f}")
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
print("seed", SEED, "limit", limit_t and round(limit_t, 2), "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2),
      "drops", drop_k, "max balls", max_n, "smax", round(smax, 2))
print("strain log", [x for x in log if x[0] % 5 < 1.01])
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render("audio.wav", t, build=build)
