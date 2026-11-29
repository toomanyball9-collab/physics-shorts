"""2026-11-30 18:00 — plinko (variation): "Erosion"
A neon Galton PYRAMID: 14 rows of glowing stone pegs inside a triangular neon frame, 15 tubes below.
A dropper releases a ball on the beat (1 -> 2 -> 4 -> 8 per beat, switching on bar lines; colour changes every
4 bars so the tubes stack in colour layers). Every peg hit plays the next note.
Rule: every real hit WEARS the peg down — it visibly shrinks and warms from pale gold to orange to red;
when it is worn out it shatters. The top peg takes every ball, so it goes first; then all the traffic lands on
the next peg in the middle, which wears out faster, and so on — a zipper of breaks runs down the centre until
there is an open canyon, the bell curve turns into a spike and the middle tube shoots up.
When the middle tube is completely packed to the top, the floor (carrying all that weight in the middle)
heats red, sags and shakes, and on the next bar it gives way: everything falls out of the bottom.
Tail crossfades back to the opening frame.

usage: python3 concepts/2026-11-30_pm_erosion.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 6
CX = W / 2
G = float(os.environ.get("GG", "2300"))
DRAG = G / float(os.environ.get("VTT", "950"))
BR = 12.5
ROWS = 14
DX = 54.0
DY = float(os.environ.get("DY", "48"))
PEG_Y0 = float(os.environ.get("PEG_Y0", "360"))
PEG_R0 = float(os.environ.get("PEG_R0", "8"))
PEG_RMIN = 3.0
HP0 = int(os.environ.get("HP0", "70"))
NBIN = ROWS + 1
DROP_Y = PEG_Y0 - 92
BIN_TOP = PEG_Y0 + (ROWS - 1) * DY + 54
FLOOR = float(os.environ.get("FLOOR", "1735"))
PITCH = DX
L_WALL, R_WALL = CX - PITCH * NBIN / 2, CX + PITCH * NBIN / 2
CAP = int((FLOOR - BIN_TOP) / (2 * BR))
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = "out_noaudio.mp4"
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026113072, avoid=all posted recipes + 11-30 am tropical) -> cinematic 83 D# harmonic_minor bell
MUSIC_SEED = int(os.environ.get("MSEED", "2026113072"))
RECENT = [dict(genre="space", bpm=88, key="G", mode="dorian", lead="glass"),
          dict(genre="citypop", bpm=102, key="E", mode="major", lead="ep"),
          dict(genre="tropical", bpm=112, key="A", mode="major", lead="marimba"),
          dict(genre="musicbox", bpm=95, key="E", mode="harmonic_minor", lead="celesta"),
          dict(genre="cinematic", bpm=78, key="A#", mode="minor", lead="harp"),
          dict(genre="waltz", bpm=93, key="D", mode="major", lead="ep"),
          dict(genre="synthwave", bpm=104, key="G#", mode="dorian", lead="saw"),
          dict(genre="gamelan", bpm=94, key="D#", mode="major", lead="bell"),
          dict(genre="lofi", bpm=74, key="F#", mode="major", lead="kalimba"),
          dict(genre="celtic", bpm=116, key="A#", mode="mixolydian", lead="flute"),
          dict(genre="jazzhop", bpm=89, key="C", mode="major", lead="harp"),
          dict(genre="trance_lite", bpm=123, key="F", mode="minor", lead="pluck"),
          dict(genre="bossa", bpm=96, key="G#", mode="major", lead="ep"),
          dict(genre="space", bpm=76, key="B", mode="lydian", lead="bell"),
          dict(genre="desert", bpm=104, key="F#", mode="phrygian_dominant", lead="flute"),
          dict(genre="chiptune", bpm=124, key="F#", mode="mixolydian", lead="square"),
          dict(genre="cinematic", bpm=84, key="C#", mode="harmonic_minor", lead="harp"),
          dict(genre="citypop", bpm=105, key="G#", mode="major", lead="ep"),
          dict(genre="japanese", bpm=90, key="F", mode="phrygian", lead="koto"),
          dict(genre="synthwave", bpm=106, key="G", mode="minor", lead="glass"),
          dict(genre="kpop_bright", bpm=117, key="E", mode="major", lead="pluck"),
          dict(genre="dreamwave", bpm=88, key="D#", mode="lydian", lead="celesta"),
          dict(genre="celtic", bpm=102, key="A#", mode="dorian", lead="harp"),
          dict(genre="gamelan", bpm=93, key="C", mode="phrygian", lead="marimba"),
          dict(genre="tropical", bpm=103, key="A", mode="mixolydian", lead="pluck")]
song = music.random_song(MUSIC_SEED, avoid=RECENT)
BAR = song.chord_len
BEAT = song.beat
R2 = int(os.environ.get("R2", "3")); R3 = int(os.environ.get("R3", "11")); R4 = int(os.environ.get("R4", "17"))
RL = int(os.environ.get("RL", "6"))


def rate_at(tt):
    b = int(tt / BAR + 1e-9)
    return 1 if b < R2 else 2 if b < R3 else 4 if b < R4 else RL


COL_BARS = 4
# colour strata (cool beads against the warm stone pyramid): teal -> cyan -> blue -> violet -> magenta -> mint
COLS = [(0.25, 1.0, 0.80), (0.20, 0.85, 1.0), (0.35, 0.55, 1.0), (0.65, 0.42, 1.0), (1.0, 0.40, 0.80),
        (0.45, 1.0, 0.55), (0.95, 0.95, 1.0)]
PAL = {"bg": ((0.06, 0.025, 0.04), (0.01, 0.005, 0.015)), "ring": (1.0, 0.75, 0.40), "balls": COLS,
       "accent": (1.0, 0.92, 0.75)}
FRAME_COL = (1.0, 0.72, 0.38)
STONE = (1.0, 0.93, 0.72)
WARM = (1.0, 0.55, 0.20)
HOT = (1.0, 0.20, 0.22)

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# pegs: a triangle, row r has r+1 pegs
PEGS = []
PROW = []
for r in range(ROWS):
    for k in range(r + 1):
        PEGS.append((CX + (k - r / 2) * DX, PEG_Y0 + r * DY))
        PROW.append(r)
PEGS = np.array(PEGS)
NP = len(PEGS)
hp = np.full(NP, HP0, float)
peg_on = np.ones(NP, bool)
peg_flash = np.zeros(NP); peg_fcol = np.zeros(NP, int)
peg_break_t = np.full(NP, -1.0)
DIV_X = np.array([L_WALL + k * PITCH for k in range(NBIN + 1)])


def wall_x(y, side):
    return CX + side * (((y - PEG_Y0) / DY) / 2 + 0.62) * DX


WY0 = PEG_Y0 - 34
WALLS = [((wall_x(WY0, s), WY0), (wall_x(BIN_TOP - 6, s), BIN_TOP - 6)) for s in (-1, 1)]


def peg_r(k):
    return PEG_RMIN + (PEG_R0 - PEG_RMIN) * hp[k] / HP0


# ---------------- state ----------------
p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); colm = np.zeros(0, int) - 1
landed = []
height = np.zeros((NBIN, 2), int)
t = 0.0
next_drop = 0.12
n_drop = 0
full_t = None
burst_pending = None
burst_t = None
heat = 0.0
events = []
sparks = []
frags = []
shards = []
fall = None
build_keys = []
drop_flash = 0.0
peg_cool = {}
breaks = []


def sub_x(b, sub):
    return L_WALL + (b + 0.5) * PITCH + (sub - 0.5) * (2 * BR + 0.8)


def cur_col(tt):
    return int(tt / (BAR * COL_BARS)) % len(COLS)


def progress():
    if burst_t is not None:
        return 1.0
    mid = height[NBIN // 2].min() / CAP
    return float(np.clip(0.45 * (1 - peg_on[:ROWS * 2].mean()) + 0.25 * (1 - peg_on.mean()) * 3 + 0.4 * mid, 0, 1))


def release():
    global p, v, col, colm, n_drop, drop_flash
    x = CX + rng.uniform(-1.5, 1.5)
    p = np.vstack([p, [[x, DROP_Y]]]); v = np.vstack([v, [[rng.uniform(-10, 10), 60.0]]])
    col = np.append(col, cur_col(t)); colm = np.append(colm, -1)
    n_drop += 1
    drop_flash = 1.0
    song.sfx(t, "tick", 0.0, 0.08)


def break_peg(k):
    peg_on[k] = False
    peg_break_t[k] = t
    x, y = PEGS[k]
    breaks.append((round(t, 1), int(PROW[k]), round(float(x - CX))))
    song.sfx(t, "shatter", float((x - CX) / 480), 0.45 + 0.03 * (ROWS - PROW[k]))
    events.append((t, "break", k))
    for m in range(5):
        a = fx_rng.uniform(0, 2 * math.pi)
        shards.append([x, y, math.cos(a) * fx_rng.uniform(60, 200), math.sin(a) * fx_rng.uniform(60, 200) - 120,
                       fx_rng.uniform(0, 3), fx_rng.uniform(-10, 10), fx_rng.uniform(5, 9), t])
    for _ in range(18):
        sparks.append([x + fx_rng.normal(0, 8), y + fx_rng.normal(0, 8), fx_rng.uniform(6, 16), t, WARM])


def physics_step(dt):
    global p, v, col, colm, heat, full_t, burst_pending
    n = len(p)
    if n == 0:
        return
    v[:, 1] += G * dt
    v -= v * DRAG * dt
    p += v * dt
    inbin = colm >= 0
    fr = np.where(~inbin)[0]
    if len(fr) > 1:
        q = p[fr]
        d = q[None, :, :] - q[:, None, :]
        dd = np.hypot(d[..., 0], d[..., 1])
        ii, jj = np.where(np.triu(dd < 2 * BR, 1))
        for a, b in zip(ii, jj):
            i, j = fr[a], fr[b]
            dist = dd[a, b] + 1e-6
            nrm = (p[j] - p[i]) / dist
            over = 2 * BR - dist
            p[i] -= nrm * over / 2; p[j] += nrm * over / 2
            rel = np.dot(v[j] - v[i], nrm)
            if rel < 0:
                imp = 0.85 * rel * nrm
                v[i] += imp; v[j] -= imp
    if len(fr):
        act = np.where(peg_on)[0]
        if len(act):
            q = p[fr]
            PA = PEGS[act]
            RR = PEG_RMIN + (PEG_R0 - PEG_RMIN) * hp[act] / HP0
            d = q[:, None, :] - PA[None, :, :]
            dd = np.hypot(d[..., 0], d[..., 1])
            ai, pj = np.where(dd < BR + RR[None, :])
            for a, j in zip(ai, pj):
                k = act[j]
                if not peg_on[k]:
                    continue
                i = fr[a]
                rk = peg_r(k)
                dist = dd[a, j] + 1e-6
                nrm = (p[i] - PEGS[k]) / dist
                p[i] = PEGS[k] + nrm * (BR + rk)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.92 - 0.42 * vn * nrm
                    v[i][0] += rng.uniform(-14, 14)
                    if -vn > 70:
                        if t - peg_cool.get(k, -9) > 0.05:
                            song.note(t, float((PEGS[k][0] - CX) / 480), vel=min(1.0, 0.45 + -vn / 900))
                        peg_cool[k] = t
                        peg_flash[k] = 1.0; peg_fcol[k] = col[i]
                        hp[k] -= 1
                        if hp[k] <= 0:
                            break_peg(k)
    # triangle walls
    for (ax, ay), (bx, by) in WALLS:
        A = np.array([ax, ay]); B = np.array([bx, by]); ab = B - A
        for i in fr:
            if p[i, 1] < ay - 20 or p[i, 1] > by + 20:
                continue
            u = np.clip(np.dot(p[i] - A, ab) / np.dot(ab, ab), 0, 1)
            qq = A + ab * u
            d = p[i] - qq
            dist = math.hypot(*d)
            if 1e-6 < dist < BR + 3:
                nrm = d / dist
                if (nrm[0] > 0) != (ax < CX):       # always push back inside the pyramid
                    nrm = -nrm
                p[i] = qq + nrm * (BR + 3)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    v[i] = (v[i] - vn * nrm) * 0.95 - 0.35 * vn * nrm
    lo = p[:, 0] < L_WALL + BR; hi = p[:, 0] > R_WALL - BR
    sel = lo & (p[:, 1] > BIN_TOP - 10); p[sel, 0] = np.maximum(p[sel, 0], L_WALL + BR); v[sel, 0] = np.abs(v[sel, 0]) * 0.5
    sel = hi & (p[:, 1] > BIN_TOP - 10); p[sel, 0] = np.minimum(p[sel, 0], R_WALL - BR); v[sel, 0] = -np.abs(v[sel, 0]) * 0.5
    for i in fr:
        if p[i, 1] > BIN_TOP - BR - 2 and p[i, 1] < BIN_TOP + BR:
            k = int(round((p[i, 0] - L_WALL) / PITCH))
            if 0 <= k <= NBIN:
                cx_, cy_ = DIV_X[k], BIN_TOP
                dx_, dy_ = p[i, 0] - cx_, p[i, 1] - cy_
                dist = math.hypot(dx_, dy_)
                if dist < BR + 2.0 and dy_ < 0:
                    nrm = np.array([dx_, dy_]) / (dist + 1e-6)
                    p[i] = np.array([cx_, cy_]) + nrm * (BR + 2.0)
                    vn = np.dot(v[i], nrm)
                    if vn < 0:
                        v[i] = (v[i] - vn * nrm) * 0.9 - 0.3 * vn * nrm
                        if abs(dx_) < 1.0:
                            v[i][0] += rng.choice([-30.0, 30.0])
    for i in fr:
        if p[i, 1] >= BIN_TOP + 1:
            b = int(np.clip((p[i, 0] - L_WALL) // PITCH, 0, NBIN - 1))
            sub = 0 if p[i, 0] < L_WALL + (b + 0.5) * PITCH else 1
            colm[i] = b * 2 + sub
    inbin = colm >= 0
    landed_now = []
    for i in np.where(inbin)[0]:
        b, sub = divmod(int(colm[i]), 2)
        if height[b, 1 - sub] < height[b, sub]:
            sub = 1 - sub; colm[i] = b * 2 + sub
        xc = sub_x(b, sub)
        p[i, 0] += (xc - p[i, 0]) * min(1.0, 14 * dt)
        v[i, 0] *= 0.8
        y_stop = FLOOR - BR - 2 * BR * height[b, sub]
        if p[i, 1] >= y_stop:
            landed_now.append(i)
    if landed_now:
        for i in sorted(landed_now, key=lambda i: -p[i, 1]):
            b, sub = divmod(int(colm[i]), 2)
            if height[b, sub] >= CAP:          # tube already full: rest on top (overflow is the trigger anyway)
                continue
            y_stop = FLOOR - BR - 2 * BR * height[b, sub]
            xc = sub_x(b, sub)
            landed.append((xc, y_stop, int(col[i]), int(b)))
            height[b, sub] += 1
            sp = float(v[i, 1])
            song.sfx(t, "tick", float((xc - CX) / 480), min(0.35, 0.12 + sp / 3000))
            events.append((t, "land", (xc, y_stop, int(col[i]))))
            if height[b].min() >= CAP and full_t is None:
                full_t = t
                burst_pending = song.next_bar(t + 0.05)
                events.append((t, "full", b))
                song.sfx(t, "chime", float((xc - CX) / 480), 0.7)
        keep = np.ones(len(p), bool); keep[landed_now] = False
        p, v, col, colm = p[keep], v[keep], col[keep], colm[keep]
    inbin = np.where(colm >= 0)[0]
    if len(inbin) > 1:
        order = sorted(inbin, key=lambda i: (colm[i], -p[i, 1]))
        for a, b in zip(order, order[1:]):
            if colm[a] == colm[b] and p[b, 1] > p[a, 1] - 2 * BR:
                p[b, 1] = p[a, 1] - 2 * BR
                v[b, 1] = min(v[b, 1], v[a, 1])
    mid = NBIN // 2
    heat = float(np.clip((height[mid].min() / CAP - 0.55) / 0.45, 0, 1)) if full_t is None else 1.0


def do_burst():
    global burst_t, fall
    burst_t = t
    xs = np.array([b[0] for b in landed] + list(p[:, 0]))
    ys = np.array([b[1] for b in landed] + list(p[:, 1]))
    cs = np.array([b[2] for b in landed] + list(col), int)
    vx = (xs - CX) * 0.12 + fx_rng.normal(0, 25, len(xs))
    vy = 60 + 180 * np.exp(-((xs - CX) / 160) ** 2) + fx_rng.uniform(0, 40, len(xs))
    fall = [np.stack([xs, ys], 1), np.stack([vx, vy], 1), cs]
    nseg = 12
    for m in range(nseg):
        x0 = L_WALL + (R_WALL - L_WALL) * m / nseg
        x1 = L_WALL + (R_WALL - L_WALL) * (m + 1) / nseg
        xm = (x0 + x1) / 2
        frags.append([xm, FLOOR, (xm - CX) * 0.5 + fx_rng.normal(0, 40), 100 + 160 * math.exp(-((xm - CX) / 200) ** 2) + fx_rng.uniform(0, 80),
                      0.0, fx_rng.uniform(-3, 3), (x1 - x0) * 0.92, "floor"])
    for k, x in enumerate(DIV_X):
        frags.append([x, (BIN_TOP + FLOOR) / 2, fx_rng.normal(0, 50), fx_rng.uniform(0, 80), 0.0,
                      fx_rng.uniform(-1.2, 1.2), FLOOR - BIN_TOP, "div"])
    song.accent(t)
    song.sfx(t, "shatter", 0.0, 1.0)
    song.sfx(t + 0.03, "thump", 0.0, 1.0)
    for _ in range(70):
        x = fx_rng.uniform(L_WALL, R_WALL)
        sparks.append([x, FLOOR + fx_rng.uniform(-10, 10), fx_rng.uniform(10, 24), t, COLS[int(fx_rng.integers(len(COLS)))]])
    events.append((t, "burst", 0))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
spr = neon.SkinSprites(COLS, BR, skin="orb")
glow_layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
core_layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
gctx = cairo.Context(glow_layer); cctx = cairo.Context(core_layer)
gctx.set_operator(cairo.OPERATOR_ADD)
n_cached = 0


def tube(x0, y0, x1, y1, rgb, alpha=1.0, width=3.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, a in [(26, 0.05), (14, 0.10), (7, 0.25)]:
        ctx.set_source_rgba(*rgb, a * alpha * glowk); ctx.set_line_width(w * width / 4)
        ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.9 * alpha); ctx.set_line_width(width)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke(); ctx.restore()


def peg_colour(k):
    w = 1 - hp[k] / HP0
    if w < 0.6:
        return neon.mix(STONE, WARM, w / 0.6)
    return neon.mix(WARM, HOT, (w - 0.6) / 0.4)


def draw_pegs():
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for k in range(NP):
        if not peg_on[k]:
            continue
        x, y = PEGS[k]
        f = peg_flash[k]
        c = neon.mix(peg_colour(k), COLS[peg_fcol[k]], min(0.6, f))
        w = 1 - hp[k] / HP0
        rr = peg_r(k) + 12 + 8 * f + 6 * w
        g = cairo.RadialGradient(x, y, 0, x, y, rr)
        g.add_color_stop_rgba(0, *c, 0.35 + 0.45 * f + 0.2 * w); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.save()
    for k in range(NP):
        if not peg_on[k]:
            continue
        x, y = PEGS[k]
        f = peg_flash[k]
        r = peg_r(k)
        c = peg_colour(k)
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.25 + 0.4 * f), 0.95)
        ctx.arc(x, y, r * (1 + 0.15 * f), 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.arc(x - r * 0.3, y - r * 0.3, r * 0.3, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # empty sockets where a peg broke (a faint ring that fades)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for k in np.where(~peg_on)[0]:
        age = t - peg_break_t[k]
        x, y = PEGS[k]
        if age < 0.5:
            a = 1 - age / 0.5
            ctx.set_source_rgba(*HOT, 0.8 * a); ctx.set_line_width(3)
            ctx.new_path(); ctx.arc(x, y, 6 + 40 * age, 0, 2 * math.pi); ctx.stroke()
        ctx.set_source_rgba(*FRAME_COL, 0.10); ctx.set_line_width(1.2)
        ctx.new_path(); ctx.arc(x, y, 3, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()


def draw_dropper():
    c = COLS[cur_col(t)]
    if full_t is not None:
        c = neon.mix(c, (0.5, 0.5, 0.6), 0.6)
    k = drop_flash
    pts = [(CX - 70, DROP_Y - 70), (CX - 22, DROP_Y - 18), (CX - 22, DROP_Y - 4)]
    pts2 = [(CX + 70, DROP_Y - 70), (CX + 22, DROP_Y - 18), (CX + 22, DROP_Y - 4)]
    for pp in (pts, pts2):
        for a, b in zip(pp, pp[1:]):
            tube(a[0], a[1], b[0], b[1], c, 1.0, 3.5, 1.0 + 1.2 * k)
    g = cairo.RadialGradient(CX, DROP_Y - 30, 0, CX, DROP_Y - 30, 70)
    g.add_color_stop_rgba(0, *c, 0.25 + 0.35 * k); g.add_color_stop_rgba(1, *c, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(g); ctx.arc(CX, DROP_Y - 30, 70, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw(counter=True):
    global first, n_cached
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix(FRAME_COL, (1.0, 0.3, 0.3), heat * 0.7)
    rg = cairo.RadialGradient(CX, (PEG_Y0 + FLOOR) / 2, 0, CX, (PEG_Y0 + FLOOR) / 2, 1000)
    ga = 0.03 + 0.10 * pr + 0.02 * math.sin(t * 2.0)
    if burst_t is not None:
        ga *= math.exp(-(t - burst_t) * 1.5)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    shake = 0.0
    if burst_t is None and heat > 0.4:
        shake = 7 * ((heat - 0.4) / 0.6) ** 2
    if burst_t is not None:
        shake = 22 * math.exp(-(t - burst_t) * 6)
    for k in np.where(~peg_on)[0]:
        age = t - peg_break_t[k]
        if age < 0.2:
            shake = max(shake, 4 * (1 - age / 0.2))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    # pyramid frame
    for (ax, ay), (bx, by) in WALLS:
        tube(ax, ay, bx, by, FRAME_COL, 0.7, 3.5)
    draw_pegs()
    draw_dropper()
    # peg shards
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    keep = []
    for s in shards:
        age = t - s[7]
        if age > 1.2:
            continue
        keep.append(s)
        a = 1 - age / 1.2
        ctx.save(); ctx.translate(s[0], s[1]); ctx.rotate(s[4])
        ctx.set_source_rgba(*WARM, 0.8 * a)
        ctx.move_to(-s[6], 0); ctx.line_to(0, -s[6] * 0.6); ctx.line_to(s[6] * 0.7, s[6] * 0.3); ctx.close_path(); ctx.fill()
        ctx.restore()
    shards[:] = keep
    ctx.restore()
    if burst_t is None:
        sag = 12 * heat
        tube(L_WALL - 6, BIN_TOP - 6, L_WALL - 6, FLOOR, FRAME_COL, 0.55, 3.0)
        tube(R_WALL + 6, BIN_TOP - 6, R_WALL + 6, FLOOR, FRAME_COL, 0.55, 3.0)
        for x in DIV_X:
            tube(x, BIN_TOP, x, FLOOR + sag * math.exp(-((x - CX) / 220) ** 2), FRAME_COL, 0.45, 2.0, 0.8)
        # the middle tube glows as it rises
        mid = NBIN // 2
        fillk = height[mid].min() / CAP
        if fillk > 0.3:
            x0, x1 = DIV_X[mid], DIV_X[mid + 1]
            c = neon.mix(FRAME_COL, HOT, heat)
            for x in (x0, x1):
                tube(x, BIN_TOP, x, FLOOR + sag, c, (fillk - 0.3) * 1.4, 2.5, 1.2)
        fc = neon.mix(FRAME_COL, HOT, heat)
        pulse = 1.0 + heat * 0.6 * (0.5 + 0.5 * math.sin(t * 24))
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w, a in [(46, 0.05), (28, 0.09), (16, 0.16), (9, 0.35)]:
            ctx.set_source_rgba(*fc, a * pulse); ctx.set_line_width(w * pulse)
            ctx.move_to(L_WALL - 6, FLOOR + 3)
            for xx in np.linspace(L_WALL, R_WALL, 30):
                ctx.line_to(xx, FLOOR + 3 + sag * math.exp(-((xx - CX) / 220) ** 2))
            ctx.line_to(R_WALL + 6, FLOOR + 3); ctx.stroke()
        ctx.restore()
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*neon.mix(fc, (1, 1, 1), 0.65), 0.95); ctx.set_line_width(5)
        ctx.move_to(L_WALL - 6, FLOOR + 3)
        for xx in np.linspace(L_WALL, R_WALL, 30):
            ctx.line_to(xx, FLOOR + 3 + sag * math.exp(-((xx - CX) / 220) ** 2))
        ctx.line_to(R_WALL + 6, FLOOR + 3); ctx.stroke(); ctx.restore()
        while n_cached < len(landed):
            x, y, c, b = landed[n_cached]
            s, Gs = spr.glow[c]
            gctx.set_source_surface(s, x - Gs, y - Gs); gctx.paint()
            s2, P_ = spr.core[c]
            cctx.set_source_surface(s2, x - P_, y - P_); cctx.paint()
            n_cached += 1
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_surface(glow_layer, 0, 0); ctx.paint(); ctx.restore()
        ctx.set_source_surface(core_layer, 0, 0); ctx.paint()
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        for et, kind, data in events[-80:]:
            if kind == "land" and 0 <= t - et < 0.25:
                a = 1 - (t - et) / 0.25
                x, y, c = data
                ctx.set_source_rgba(*neon.mix(COLS[c], (1, 1, 1), 0.5), 0.6 * a); ctx.set_line_width(2.5)
                ctx.new_path(); ctx.arc(x, y, BR * (1 + 0.8 * (1 - a)), 0, 2 * math.pi); ctx.stroke()
        ctx.restore()
        if len(p):
            spr.draw(ctx, [tuple(q) for q in p], list(col))
    else:
        age = t - burst_t
        for f in frags:
            x, y, _vx, _vy, rot, _vr, ln, kind = f
            a = max(0.0, 1 - age / 2.6)
            if a <= 0:
                continue
            c = neon.mix(FRAME_COL, (1.0, 0.25, 0.25), 0.7 if kind == "floor" else 0.3)
            ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            if kind == "floor":
                for w, aa in [(18, 0.15), (7, 0.9)]:
                    ctx.set_source_rgba(*c, aa * a); ctx.set_line_width(w)
                    ctx.move_to(-ln / 2, 0); ctx.line_to(ln / 2, 0); ctx.stroke()
            else:
                ctx.set_source_rgba(*c, 0.5 * a); ctx.set_line_width(2.0)
                ctx.move_to(0, -ln / 2); ctx.line_to(0, ln / 2); ctx.stroke()
            ctx.restore(); ctx.restore()
        if fall is not None:
            pts = [(x, y) for x, y in fall[0] if -40 < y < H + 40]
            cs = [c for (x, y), c in zip(fall[0], fall[2]) if -40 < y < H + 40]
            spr.draw(ctx, pts, cs)
        if age < 0.9:
            a = 1 - age / 0.9
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*PAL["accent"], 0.7 * a); ctx.set_line_width(4 + 18 * a)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(L_WALL, FLOOR + 600 * age); ctx.line_to(R_WALL, FLOOR + 600 * age); ctx.stroke()
            ctx.restore()
    live = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = live
    by = {}
    for x, y, sz, st, c in live:
        a = 1 - (t - st) / 0.5
        by.setdefault((c, round(a, 1)), []).append((x, y, sz * (0.6 + a)))
    for (c, a), pts_ in by.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    if counter and burst_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(96)
        txt = str(len(landed))
        xb, yb, tw, th, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1860)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix(FRAME_COL, (1, 1, 1), 0.45), (1, .3, .3), heat)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if burst_t is not None:
        fa = max(0.0, 0.45 - (t - burst_t) * 2.5)
        if fa > 0:
            ctx.set_source_rgba(1, 0.95, 0.85, fa); ctx.paint()
        end = burst_t + TAIL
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
        if full_t is None and t >= next_drop:
            release()
            step = BEAT / rate_at(t)
            next_drop = (math.floor(t / step + 1e-6) + 1) * step
        physics_step(dt)
        if burst_pending is not None and burst_t is None and t >= burst_pending:
            do_burst()
        if fall is not None:
            fall[1][:, 1] += G * 1.1 * dt
            fall[0] += fall[1] * dt
        for f in frags:
            f[3] += G * dt
            f[0] += f[2] * dt; f[1] += f[3] * dt; f[4] += f[5] * dt
        for s in shards:
            s[3] += G * dt
            s[0] += s[2] * dt; s[1] += s[3] * dt; s[4] += s[5] * dt
        t += dt
    peg_flash *= 0.86
    drop_flash *= 0.8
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
    if burst_t is not None and t >= burst_t + TAIL:
        break
    if t > 80:
        break

if ff:
    ff.stdin.close(); ff.wait()
print("seed", SEED, "HP0", HP0, "cap", CAP, "full", full_t and round(full_t, 2), "burst", burst_t and round(burst_t, 2),
      "duration", round(t, 2), "landed", len(landed), "dropped", n_drop, "pegs broken", int((~peg_on).sum()))
print("breaks (t,row,x)", breaks[:30])
print("hist", [int(x) for x in height.sum(1)])
print("music", song.recipe_str(), "bar", round(BAR, 3))

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render("audio.wav", t, build=build)
