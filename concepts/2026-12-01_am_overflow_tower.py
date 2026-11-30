"""2026-12-01 08:00 — chain-reaction (variation): "Overflow Tower"
A neon pyramid of 10 glasses (rows of 1-2-3-4). Every glass has two spouts, one on each side of the rim.
A dropper pours a ball into the top glass on the beat (1 -> 2 -> 4 -> 8 per beat, switching on bar lines;
colour changes every 4 bars so the glasses fill in colour layers). When a glass is full, every extra ball
rolls over the rim and down one of the two spouts into the glass below-left or below-right (champagne-tower
logic): the middle glasses get more, the edge glasses of the bottom row fill last. Each full glass lights up.
The bottom row pours into a wide glass trough; when the trough is completely packed its glass floor heats red,
sags and shakes, and on the bar it gives way under the weight: the trough empties out of the bottom.
Sound: wall/rim/glass bounces = music (song.note); glass becomes full + overflows = chime;
pile landings = tick; floor breaking = shatter + thump.

usage: python3 concepts/2026-12-01_am_overflow_tower.py <seed> [--sim | --audio]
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
BR = float(os.environ.get("BR", "14"))
TUBE = 4.0
G = 1500.0
TAIL = 3.0
DT = 1.0 / (FPS * SUB)
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = "out_noaudio.mp4"
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
MUSIC_SEED = int(os.environ.get("MSEED", "2026120108"))
RECENT = [dict(genre="japanese", bpm=90, key="F", mode="phrygian", lead="koto"),
          dict(genre="synthwave", bpm=106, key="G", mode="minor", lead="glass"),
          dict(genre="kpop_bright", bpm=117, key="E", mode="major", lead="pluck"),
          dict(genre="dreamwave", bpm=88, key="D#", mode="lydian", lead="celesta"),
          dict(genre="celtic", bpm=102, key="A#", mode="dorian", lead="harp"),
          dict(genre="gamelan", bpm=93, key="C", mode="phrygian", lead="marimba"),
          dict(genre="tropical", bpm=103, key="A", mode="mixolydian", lead="pluck"),
          dict(genre="cinematic", bpm=83, key="D#", mode="harmonic_minor", lead="bell")]
song = music.random_song(MUSIC_SEED, avoid=RECENT)
BEAT = song.beat
BAR = song.chord_len

# ---- colours: champagne / rose / peach / lilac / mint / ice strata
BCOLS = [(1.0, 0.84, 0.42), (1.0, 0.55, 0.68), (1.0, 0.66, 0.40), (0.78, 0.58, 1.0), (0.48, 1.0, 0.78), (0.50, 0.84, 1.0)]
GLASS = (0.82, 0.92, 1.0)
GOLD = (1.0, 0.86, 0.50)
HOT = (1.0, 0.22, 0.25)
PAL = {"bg": ((0.04, 0.02, 0.07), (0.00, 0.00, 0.03)), "ring": GLASS, "balls": BCOLS, "accent": GOLD}

# ---- layout
A = float(os.environ.get("GA", "84"))       # rim half-width
B = float(os.environ.get("GB", "58"))       # bottom half-width
HG = float(os.environ.get("GH", "165"))     # glass height
PX = 240.0                                  # glass pitch in a row
RY0 = 470.0                                 # rim of the top glass
PY = 245.0                                  # row pitch
SPX, SPY = float(os.environ.get("SPX", "94")), float(os.environ.get("SPY", "34"))                      # spout end (relative to the glass centre / rim)
DROP_X, DROP_Y = 540.0, 315.0
TL, TR = 30.0, 1050.0                       # trough walls
TTOP = float(os.environ.get("TTOP", "1470"))
TCORN = float(os.environ.get("TCORN", "1482"))   # trough corners (top of the V floor)
VHW = float(os.environ.get("VHW", "150"))         # half-width of the flat bottom of the V
STOP_DX = SPX + 48.0                        # edge spouts end in a little stop tab
TFLOOR = float(os.environ.get("TFLOOR", "1645"))
TTH = 22.0
TIERS = [float(x) for x in os.environ.get("TIERS", "4,13,25").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
SPF = float(os.environ.get("SPF", "10"))
PRE = [int(x) for x in os.environ.get("PRE", "24,7").split(",")]

GLASSES = []          # dicts: x, rim, bot, row
for k in range(4):
    for i in range(k + 1):
        GLASSES.append(dict(x=540 + (i - k / 2) * PX, rim=RY0 + k * PY, bot=RY0 + k * PY + HG, row=k, i=i))
NGL = len(GLASSES)

SEGS = []             # (a, b, kind, owner)
for gi, g in enumerate(GLASSES):
    x, rim, bot = g["x"], g["rim"], g["bot"]
    cr = 16.0
    pts = [(x - A, rim), (x - B, bot - cr), (x - B + cr * 0.75, bot - cr * 0.25), (x - B + cr, bot),
           (x + B - cr, bot), (x + B - cr * 0.75, bot - cr * 0.25), (x + B, bot - cr), (x + A, rim)]
    for a_, b_ in zip(pts[:-1], pts[1:]):
        SEGS.append((a_, b_, "glass", gi))
    SEGS.append(((x - A, rim), (x - SPX, rim + SPY), "spout", gi))
    SEGS.append(((x + A, rim), (x + SPX, rim + SPY), "spout", gi))
    if g["row"] < 3:
        if g["i"] == 0:
            SEGS.append(((x - STOP_DX, rim - 18), (x - STOP_DX, rim + SPY + 22), "stop", gi))
        if g["i"] == g["row"]:
            SEGS.append(((x + STOP_DX, rim - 18), (x + STOP_DX, rim + SPY + 22), "stop", gi))
TWTOP = RY0 + 3 * PY - 20                   # trough walls reach up to the bottom row (stop for its edge spouts)
SEGS.append(((TL, TWTOP), (TL, TCORN), "trough", -1))
SEGS.append(((TR, TWTOP), (TR, TCORN), "trough", -1))
FLOOR_PTS = [(TL, TCORN), (W / 2 - VHW, TFLOOR), (W / 2 + VHW, TFLOOR), (TR, TCORN)]
FLOOR_SEGS = []
for a_, b_ in zip(FLOOR_PTS[:-1], FLOOR_PTS[1:]):
    FLOOR_SEGS.append(len(SEGS)); SEGS.append((a_, b_, "floor", -1))
FPX = np.array([q[0] for q in FLOOR_PTS]); FPY = np.array([q[1] for q in FLOOR_PTS])


def floor_y(x):
    return np.interp(x, FPX, FPY)
SA = np.array([s[0] for s in SEGS], float)
SB = np.array([s[1] for s in SEGS], float)
SAB = SB - SA
SL2 = (SAB ** 2).sum(1)
SN = np.stack([-SAB[:, 1], SAB[:, 0]], 1) / np.sqrt(SL2)[:, None]
# sample points along segments for neighbour search
_sp, _sid = [], []
for k in range(len(SEGS)):
    L = math.sqrt(SL2[k])
    m = max(2, int(L / 10) + 1)
    for u in np.linspace(0, 1, m):
        _sp.append(SA[k] + u * SAB[k]); _sid.append(k)
SAMP = np.array(_sp); SAMP_ID = np.array(_sid)
SAMP_TREE = cKDTree(SAMP)
SEG_ON = np.ones(len(SEGS), bool)
IS_SPOUT = np.array([sg[2] == "spout" for sg in SEGS])
SPOUT_HIT = np.zeros(0, bool)

if "--layout" in sys.argv:
    for g in GLASSES:
        print(g)
    sys.exit()

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)
wall_rng = np.random.default_rng(SEED + 31)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0)
t = 0.0
full_t = [None] * NGL
gflash = [0.0] * NGL
gcount = [0] * NGL
gfill = [0.0] * NGL
trough_fill = 0.0
heat = 0.0
tfull_t = None
payoff_pending = None
payoff_t = None
shards, sparks, events, build_keys = [], [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
max_n = 0


def per_beat(tt):
    b = int(tt / BAR)
    n = 1
    for tb in TIER_BARS:
        if b >= tb:
            n *= 2
    return n


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def progress():
    if payoff_t is not None:
        return 1.0
    nf = sum(1 for f in full_t if f is not None)
    return float(np.clip(0.08 + 0.42 * nf / NGL + 0.35 * trough_fill + 0.15 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and tfull_t is None and t < 75:
        x = DROP_X + rng.uniform(-3, 3)
        if len(p) and (np.hypot(p[:, 0] - x, p[:, 1] - (DROP_Y + 14)) < 2 * BR + 4).any():
            next_drop += 0.02                  # outlet busy: wait a moment (no balls spawned into others)
            continue
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-12, 12), 520.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def seg_pairs():
    """candidate (ball, segment) pairs for this substep."""
    if not len(p):
        return np.zeros(0, int), np.zeros(0, int)
    tb = cKDTree(p)
    sm = tb.sparse_distance_matrix(SAMP_TREE, BR + TUBE + 12, output_type="ndarray")
    if not len(sm):
        return np.zeros(0, int), np.zeros(0, int)
    bi = sm["i"]; si = SAMP_ID[sm["j"]]
    key = np.unique(bi.astype(np.int64) * 1000 + si)
    bi, si = (key // 1000).astype(int), (key % 1000).astype(int)
    on = SEG_ON[si]
    return bi[on], si[on]


def seg_solve(bi, si, side):
    """thick neon tubes: push balls back to the side of the wall they came from."""
    global p
    if not len(bi):
        return np.zeros(len(p), bool)
    R = BR + TUBE
    a = SA[si]; ab = SAB[si]; n = SN[si]
    ap = p[bi] - a
    u = (ap * ab).sum(1) / SL2[si]
    push = np.zeros((len(bi), 2))
    mid = (u >= 0) & (u <= 1)
    sd = (ap * n).sum(1) * side
    m1 = mid & (sd < R)
    push[m1] = n[m1] * (side[m1] * (R - sd[m1]))[:, None]
    cap = ~mid
    if cap.any():
        cp = np.where(u[cap, None] < 0, a[cap], a[cap] + ab[cap])
        d = p[bi[cap]] - cp
        dist = np.hypot(d[:, 0], d[:, 1])
        m3 = (dist < R) & (dist > 1e-6)
        pc = np.zeros((cap.sum(), 2))
        pc[m3] = d[m3] / dist[m3, None] * (R - dist[m3])[:, None]
        push[cap] = pc
    np.add.at(p, bi, push)
    hit = np.zeros(len(p), bool)
    hm = np.hypot(push[:, 0], push[:, 1]) > 0
    hit[bi[hm]] = True
    SPOUT_HIT[bi[hm & IS_SPOUT[si]]] = True
    return hit


def physics_step(dt):
    global p, v, col, note_cool, tick_cool, max_n
    n = len(p)
    if not n:
        return
    v[:, 1] += G * dt
    v -= v * 0.10 * dt
    pp = p.copy()
    p += v * dt
    bi, si = seg_pairs()
    side = np.sign(((pp[bi] - SA[si]) * SN[si]).sum(1)) if len(bi) else np.zeros(0)
    side[side == 0] = 1.0
    pairs = cKDTree(p).query_pairs(2 * BR + 1.0, output_type="ndarray") if n > 1 else np.zeros((0, 2), int)
    i, j = (pairs[:, 0], pairs[:, 1]) if len(pairs) else (None, None)
    contact = np.zeros(n, bool)
    global SPOUT_HIT
    SPOUT_HIT = np.zeros(n, bool)
    WJ = wall_rng.uniform(0.0, 1.5, n)
    for it in range(ITERS):
        if i is not None:
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = 2 * BR - dist
            m = over > 0
            if m.any():
                corr = (d[m] / dist[m, None]) * (over[m] * 0.5)[:, None]
                np.add.at(p, i[m], -corr); np.add.at(p, j[m], corr)
        contact |= seg_solve(bi, si, side)
        # tiny roughness on the trough walls (no impossible vertical columns)
        wl = (p[:, 0] < TL + BR + TUBE) & (p[:, 1] > TTOP - 60)
        if wl.any():
            p[wl, 0] = TL + BR + TUBE + WJ[wl]
        wr = (p[:, 0] > TR - BR - TUBE) & (p[:, 1] > TTOP - 60)
        if wr.any():
            p[wr, 0] = TR - BR - TUBE - WJ[wr]
    nv = (p - pp) / dt
    spd0 = np.hypot(v[:, 0], v[:, 1])
    hitw = np.where(contact & (spd0 > 430) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.75 * spd0))[0]
    for ii in hitw:
        if t - note_cool[ii] > 0.35:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 500), vel=min(1.0, 0.3 + spd0[ii] / 1600))
    if i is not None:
        cnt = np.bincount(np.concatenate([i, j]), minlength=n)
        calm = cnt >= 3
        nv[calm] *= 1 - 5.0 * dt
        if t - tick_cool > 0.14:
            dv = v[:, 1] - nv[:, 1]
            land = np.where(dv > 650)[0]
            if len(land) > 2:
                tick_cool = t
                song.sfx(t, "tick", 0.0, min(0.3, 0.08 + len(land) / 60))
    nv[contact] *= 1 - 3.0 * dt
    nv[SPOUT_HIT] *= 1 - SPF * dt                 # spouts are a little rough: balls pour, they don't fly
    sp = np.hypot(nv[:, 0], nv[:, 1])
    fast = sp > 1400
    if fast.any():
        nv[fast] *= (1400 / sp[fast])[:, None]
    v = nv
    max_n = max(max_n, n)
    keep = (p[:, 1] < H + 120) & (p[:, 0] > -120) & (p[:, 0] < W + 120)
    if not keep.all():
        p, v, col, note_cool = p[keep], v[keep], col[keep], note_cool[keep]


def glass_state():
    """counts, fill level, overflow detection (a ball on a spout = the glass is full and pouring)."""
    global trough_fill, tfull_t, payoff_pending
    for gi, g in enumerate(GLASSES):
        x, rim, bot = g["x"], g["rim"], g["bot"]
        ins = (p[:, 0] > x - A) & (p[:, 0] < x + A) & (p[:, 1] > rim - BR * 0.5) & (p[:, 1] < bot)
        gcount[gi] = int(ins.sum())
        # fill level from the settled pile height
        if gcount[gi]:
            ys = np.sort(p[ins, 1])
            top = ys[min(2, len(ys) - 1)]
            gfill[gi] = float(np.clip((bot - top + BR) / HG, 0, 1))
        else:
            gfill[gi] = 0.0
        if full_t[gi] is None and payoff_t is None:
            dx = np.abs(p[:, 0] - x)
            on = (dx > A + 2) & (dx < SPX + 8) & (p[:, 1] > rim - 2 * BR) & (p[:, 1] < rim + SPY + 4) & (v[:, 1] > -50)
            if on.any() and gfill[gi] > 0.8:
                full_t[gi] = t
                gflash[gi] = 1.0
                song.sfx(t, "chime", float((x - W / 2) / 500), 0.55 + 0.05 * g["row"])
                for _ in range(26):
                    a = fx_rng.uniform(0, 2 * math.pi)
                    sparks.append([x + math.cos(a) * fx_rng.uniform(0, A), rim + fx_rng.uniform(-10, HG * 0.6),
                                   fx_rng.uniform(7, 16), t, GOLD])
                events.append((t, "full", gi))
                if DEBUG:
                    print(f"  t={t:5.2f} glass {gi} (row {g['row']}) full, count {gcount[gi]}")
    # trough: completely packed when the settled pile reaches the top line
    ins = (p[:, 1] > TTOP - 60) & (p[:, 1] < TFLOOR) & (p[:, 0] > TL) & (p[:, 0] < TR)
    sl = ins & (np.hypot(v[:, 0], v[:, 1]) < 80)
    nsl = int(sl.sum())
    if nsl > 20:
        # average pile surface across the width (columns), so one heap doesn't count as full
        xs = np.linspace(TL + 40, TR - 40, 12)
        tops = []
        for xc in xs:
            m = sl & (np.abs(p[:, 0] - xc) < 45)
            tops.append(p[m, 1].min() if m.any() else floor_y(xc))
        tops = np.array(tops)
        fy = floor_y(xs)
        hgt = np.clip((fy - tops + BR) / (fy - TTOP), 0, 1.05)
        trough_fill = float(np.clip(0.5 * hgt.mean() + 0.5 * np.mean(tops - BR <= TTOP + 8), 0, 1))
    if tfull_t is None and trough_fill >= 0.97 and payoff_t is None:
        tfull_t = t
        payoff_pending = song.next_bar(t + 0.4)
        song.sfx(t, "chime", 0.0, 0.7)
        events.append((t, "trough_full", nsl))


def shatter_floor():
    global payoff_t
    payoff_t = t
    SEG_ON[FLOOR_SEGS] = False
    song.accent(t)
    song.sfx(t, "shatter", 0.0, 1.0)
    song.sfx(t, "thump", 0.0, 0.9)
    xs = np.linspace(TL, TR, 24)
    c = neon.mix(GLASS, HOT, 0.9)
    for a, b in zip(xs[:-1], xs[1:]):
        xm = (a + b) / 2
        u = (xm - W / 2) / ((TR - TL) / 2)
        shards.append(dict(x=xm, y=floor_y(xm) + sag(xm), vx=fx_rng.uniform(-140, 140) + u * 100, vy=fx_rng.uniform(-200, 60),
                           a=0.0, va=fx_rng.uniform(-7, 7), L=(b - a) * 0.9, th=TTH, c=c, t0=t))
    for _ in range(70):
        xx = fx_rng.uniform(TL, TR)
        sparks.append([xx, floor_y(xx) + fx_rng.normal(0, 8), fx_rng.uniform(8, 20), t, c])
    events.append((t, "payoff", 0))


def sag(x):
    u = (x - W / 2) / ((TR - TL) / 2)
    return 14.0 * max(0.0, (heat - 0.5) / 0.5) ** 1.5 * (1 - u * u)


def preload():
    global t
    for gi, n_ in zip((0, 1, 2), (PRE[0], PRE[1], PRE[1])):
        g = GLASSES[gi]
        k = 0; row = 0
        while k < n_:
            xs0 = g["x"] - B + BR + 4
            ncol = int((2 * B - 2 * BR - 8) / (2 * BR + 1)) + 1
            for c_ in range(ncol):
                if k >= n_:
                    break
                add_balls(np.array([[xs0 + c_ * (2 * BR + 1) + (BR if row % 2 else 0) + rng.uniform(-1, 1), g["bot"] - BR - 6 - row * (2 * BR - 2)]]),
                          np.zeros((1, 2)), [len(BCOLS) - 1 - (row // 2) % 2])
                k += 1
            row += 1
    for _ in range(int(1.6 / DT)):
        physics_step(DT)
    v[:] = 0
    t = 0.0


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(BCOLS, BR, glow=2.5, glow_alpha=0.5)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(180)]


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, core=True):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(40, 0.04), (24, 0.08), (13, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 5)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    if core:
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


def glass_pts(g):
    x, rim, bot = g["x"], g["rim"], g["bot"]
    cr = 16.0
    return [(x - A, rim), (x - B, bot - cr), (x - B + cr * 0.75, bot - cr * 0.25), (x - B + cr, bot),
            (x + B - cr, bot), (x + B - cr * 0.75, bot - cr * 0.25), (x + B, bot - cr), (x + A, rim)]


def draw_glass(gi):
    g = GLASSES[gi]
    x, rim, bot = g["x"], g["rim"], g["bot"]
    full = full_t[gi] is not None
    fl = gflash[gi]
    c = neon.mix(GLASS, GOLD, 0.65 if full else 0.25 * gfill[gi])
    pts = glass_pts(g)
    # glass body (translucent) behind the balls
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.close_path()
    ctx.set_source_rgba(*c, 0.05 + 0.05 * gfill[gi] + 0.10 * fl); ctx.fill()
    if fl > 0.01:
        glow_dot(x, (rim + bot) / 2, 190, GOLD, 0.30 * fl)


def draw_glass_front(gi):
    g = GLASSES[gi]
    x, rim, bot = g["x"], g["rim"], g["bot"]
    full = full_t[gi] is not None
    fl = gflash[gi]
    c = neon.mix(GLASS, GOLD, 0.65 if full else 0.25 * gfill[gi])
    pts = glass_pts(g)
    tube(pts, c, 1.0, 5.0, 1.0 + 1.2 * fl + (0.25 if full else 0))
    sc = neon.mix((0.70, 0.80, 1.0), GOLD, 0.5 if full else 0.0)
    tube([(x - A, rim), (x - SPX, rim + SPY)], sc, 0.9, 4.0, 1.0 + fl)
    tube([(x + A, rim), (x + SPX, rim + SPY)], sc, 0.9, 4.0, 1.0 + fl)
    if g["row"] < 3:
        for sgn, ok in ((-1, g["i"] == 0), (1, g["i"] == g["row"])):
            if ok:
                tube([(x + sgn * STOP_DX, rim - 18), (x + sgn * STOP_DX, rim + SPY + 22)], sc, 0.8, 4.0, 1.0 + fl)
    # glints on the glass
    ctx.set_source_rgba(1, 1, 1, 0.30 + 0.3 * fl); ctx.set_line_width(3); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x - A + 16, rim + 18); ctx.line_to(x - B + 12, bot - 30); ctx.stroke()


def draw_trough(ox, oy):
    hk = heat
    c = neon.mix(GLASS, HOT, 0.85 * max(0.0, (hk - 0.35) / 0.65) ** 1.3)
    pulse = 1.0 + (0.6 * (0.5 + 0.5 * math.sin(t * 22)) * (hk - 0.8) / 0.2 if hk > 0.8 and payoff_t is None else 0)
    wc = neon.mix(GLASS, BCOLS[colour_at(t)], 0.3)
    tube([(TL + ox, TWTOP + oy), (TL + ox, TCORN + oy)], wc, 1.0, 5.0)
    tube([(TR + ox, TWTOP + oy), (TR + ox, TCORN + oy)], wc, 1.0, 5.0)
    # dashed fill line at the top of the trough
    ctx.save(); ctx.set_dash([14, 12]); ctx.set_line_width(2.5)
    ctx.set_source_rgba(*neon.mix(GLASS, (1, 1, 1), 0.3), 0.35 + 0.4 * max(0, trough_fill - 0.6) / 0.4)
    ctx.move_to(TL + 10 + ox, TTOP + oy); ctx.line_to(TR - 10 + ox, TTOP + oy); ctx.stroke(); ctx.restore()
    if payoff_t is None:
        xs = np.unique(np.concatenate([np.linspace(TL, TR, 40), FPX]))
        top = [(x + ox, floor_y(x) + sag(x) - TTH / 2 + oy) for x in xs]
        bot = [(x + ox, floor_y(x) + sag(x) + TTH / 2 + oy) for x in xs[::-1]]
        mid = [(x + ox, floor_y(x) + sag(x) + oy) for x in xs]
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w_, a_ in ((TTH + 40, 0.05), (TTH + 22, 0.09), (TTH + 10, 0.16)):
            ctx.set_source_rgba(*c, a_ * pulse * (1.4 + 0.6 * hk)); ctx.set_line_width(w_)
            ctx.move_to(*mid[0])
            for q in mid[1:]: ctx.line_to(*q)
            ctx.stroke()
        ctx.restore()
        ctx.move_to(*top[0])
        for q in top[1:] + bot: ctx.line_to(*q)
        ctx.close_path()
        ctx.set_source_rgba(*c, 0.30 + 0.25 * hk); ctx.fill()
        ctx.set_line_width(2.5); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.65), 0.95)
        ctx.move_to(*top[0])
        for q in top[1:]: ctx.line_to(*q)
        ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, 0.35)
        for gx in (0.15, 0.45, 0.8):
            x = TL + gx * (TR - TL)
            ctx.move_to(x - 26 + ox, floor_y(x - 26) + sag(x) + 2 + oy); ctx.line_to(x + 10 + ox, floor_y(x + 10) + sag(x) + 2 + oy)
            ctx.set_line_width(4); ctx.stroke()


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.95, 0.9, 0.85)
    last = next_drop - BEAT / per_beat(max(0.0, next_drop - 1e-3))
    pulse = max(0.0, 1 - (t - last) / 0.15) if drop_k and payoff_t is None else 0.0
    glow_dot(x, y, 90, c, 0.22 + 0.3 * pulse)
    ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.5), 0.95); ctx.set_line_width(5); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x - 36, y - 34); ctx.line_to(x - 14, y); ctx.line_to(x + 14, y); ctx.line_to(x + 36, y - 34); ctx.stroke()
    glow_dot(x, y - 50, 24, BCOLS[colour_at(t)], 0.65)


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix(GOLD, HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, H * 0.48, 0, W / 2, H * 0.48, 1150)
    ga = 0.035 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint()
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(1.0, 0.92, 0.8, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.8 and payoff_t is None:
        shake = 3.5 * (heat - 0.8) / 0.2
    if payoff_t is not None:
        shake = max(shake, 14 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_dropper()
    for gi in range(NGL):
        draw_glass(gi)
    vis = p[:, 1] < H + 40
    SPR.draw(ctx, [(x, y) for x, y in p[vis]], list(col[vis]))
    for gi in range(NGL):
        draw_glass_front(gi)
    draw_trough(ox, oy)
    # shards
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    live = []
    for s in shards:
        age = t - s["t0"]
        if age > 2.5 or s["y"] > H + 100:
            continue
        live.append(s)
        a = max(0.0, 1 - age / 2.5)
        dx, dy = math.cos(s["a"]) * s["L"] / 2, math.sin(s["a"]) * s["L"] / 2
        for w_, al in ((s["th"] + 16, 0.12), (s["th"] + 4, 0.35), (max(2.0, s["th"] * 0.5), 0.9)):
            ctx.set_source_rgba(*neon.mix(s["c"], (1, 1, 1), 0.3 if al > 0.5 else 0), al * a); ctx.set_line_width(w_)
            ctx.move_to(s["x"] - dx, s["y"] - dy); ctx.line_to(s["x"] + dx, s["y"] + dy); ctx.stroke()
    shards[:] = live
    ctx.restore()
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.6
        by.setdefault((c, round(al, 1)), []).append((x, y - 50 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(80)
        txt = f"{drop_k + sum(PRE[:1]) + 2 * PRE[1]}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1830)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix(GOLD, HOT, heat * 0.6), (1, 1, 1), 0.3)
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
            ctx.set_source_rgba(*neon.mix(GOLD, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(W / 2, TFLOOR - 60, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1

ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

frame = 0
while True:
    for _ in range(SUB):
        release()
        physics_step(DT)
        if tfull_t is not None and payoff_t is None:
            heat = min(1.0, heat + DT / max(0.3, payoff_pending - tfull_t) * 0.3)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            shatter_floor()
        t += DT
    if frame % 3 == 0 or payoff_t is None:
        glass_state()
    if payoff_t is None and tfull_t is None:
        heat = max(heat, float(np.clip((trough_fill - 0.3) / 0.65, 0, 0.75)))
    elif tfull_t is not None and payoff_t is None:
        heat = max(heat, 0.75)
    for gi in range(NGL):
        gflash[gi] *= 0.93
    for s in shards:
        s["vy"] += G * 0.8 / FPS
        s["x"] += s["vx"] / FPS; s["y"] += s["vy"] / FPS; s["a"] += s["va"] / FPS
    if frame % 15 == 0:
        build_keys.append((t, progress()))
        if DEBUG and frame % 120 == 0:
            print(f"t={t:5.1f} n={len(p)} counts={gcount} trough={trough_fill:.2f}")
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
print("seed", SEED, "full", [f and round(f, 1) for f in full_t], "trough full", tfull_t and round(tfull_t, 2),
      "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2), "drops", drop_k, "max balls", max_n)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render("audio.wav", t, build=build)
