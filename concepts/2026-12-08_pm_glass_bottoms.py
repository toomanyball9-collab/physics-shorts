"""2026-12-08 18:00 — plinko (rotation): "Glass Bottoms"
A neon Galton board: 12 rows of glowing lilac pegs, 13 tubes below. Every tube has its own GLASS FLOOR, and the
glass thickness is its strength (the middle tubes get the thickest glass, the edges thinner and thinner).
Below the tubes hangs one big glass basin.
A dropper releases a ball on the beat (rate steps up on bar lines; colour changes every 4 bars -> strata).
Rule: when a tube's stack gets heavier than its glass can hold, the floor glows ice -> amber -> red, shakes and
SHATTERS, and the whole stack drops into the basin; from then on that tube is open and its balls rain straight
through. The middle gets the most balls but also the thickest glass, so the breaks spread outward — guess which
tube breaks last. Balls landing on the basin pile roll down its slope, so the pile spreads to the walls.
When the basin is completely packed (every column at the dashed line) its floor heats red, sags and gives way on
the next bar: everything falls out of the bottom. Tail crossfades back to the opening frame.
Sound: peg hits = music (song.note); balls landing on a stack = light tick; glass floor breaking = shatter;
the dropped stack hitting the basin = thump; basin full = chime; payoff = accent + shatter + thump.

usage: python3 concepts/2026-12-08_pm_glass_bottoms.py <seed> [--sim | --audio]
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
ROWS = 12
DX = 60.0
DY = float(os.environ.get("DY", "50"))
PEG_Y0 = float(os.environ.get("PEG_Y0", "330"))
PEG_R = 8.0
NBIN = ROWS + 1
DROP_Y = PEG_Y0 - 92
BIN_TOP = PEG_Y0 + (ROWS - 1) * DY + 56
TFLOOR = float(os.environ.get("TFLOOR", "1235"))          # tube floors
PITCH = DX
L_WALL, R_WALL = CX - PITCH * NBIN / 2, CX + PITCH * NBIN / 2
CAP = int((TFLOOR - BIN_TOP) / (2 * BR))                    # balls per tube sub-column
BASIN_TOP = TFLOOR + 32
MAXR = int(os.environ.get("MAXR", "17"))                    # basin rows to the dashed line
BFLOOR = BASIN_TOP + 2 * BR * MAXR
NCOL = int((R_WALL - L_WALL) // (2 * BR))
COL_X0 = L_WALL + ((R_WALL - L_WALL) - NCOL * 2 * BR) / 2 + BR
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120852, avoid=all posted recipes since 11-18 + 12-08 am citypop) -> celtic 113 B mixolydian flute
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ('space', 'G', 'dorian', 'glass'), ('citypop', 'E', 'major', 'ep'), ('tropical', 'A', 'major', 'marimba'),
    ('musicbox', 'E', 'harmonic_minor', 'celesta'), ('cinematic', 'A#', 'minor', 'harp'), ('waltz', 'D', 'major', 'ep'),
    ('synthwave', 'G#', 'dorian', 'saw'), ('gamelan', 'D#', 'major', 'bell'), ('lofi', 'F#', 'major', 'kalimba'),
    ('celtic', 'A#', 'mixolydian', 'flute'), ('jazzhop', 'C', 'major', 'harp'), ('trance_lite', 'F', 'minor', 'pluck'),
    ('bossa', 'G#', 'major', 'ep'), ('space', 'B', 'lydian', 'bell'), ('desert', 'F#', 'phrygian_dominant', 'flute'),
    ('chiptune', 'F#', 'mixolydian', 'square'), ('cinematic', 'C#', 'harmonic_minor', 'harp'), ('citypop', 'G#', 'major', 'ep'),
    ('japanese', 'F', 'phrygian', 'koto'), ('synthwave', 'G', 'minor', 'glass'), ('kpop_bright', 'E', 'major', 'pluck'),
    ('dreamwave', 'D#', 'lydian', 'celesta'), ('celtic', 'A#', 'dorian', 'harp'), ('gamelan', 'C', 'phrygian', 'marimba'),
    ('tropical', 'A', 'mixolydian', 'pluck'), ('cinematic', 'D#', 'harmonic_minor', 'bell'), ('waltz', 'F#', 'major', 'harp'),
    ('jazzhop', 'G#', 'major', 'ep'), ('synthwave', 'C#', 'dorian', 'saw'), ('trance_lite', 'C', 'minor', 'pluck'),
    ('bossa', 'F', 'dorian', 'harp'), ('space', 'C', 'minor', 'glass'), ('chiptune', 'D', 'minor', 'square'),
    ('musicbox', 'B', 'major', 'musicbox'), ('kpop_bright', 'G#', 'major', 'bell'), ('desert', 'E', 'harmonic_minor', 'pluck'),
    ('jazzhop', 'D', 'major', 'ep'), ('synthwave', 'A#', 'minor', 'glass'), ('lofi', 'C#', 'dorian', 'harp'),
    ('tropical', 'E', 'major', 'steeldrum'), ('citypop', 'D#', 'major', 'glass')]]
song = music.random_song(int(os.environ.get("MSEED", "2026120852")), avoid=RECENT)
assert song.genre == "celtic" and song.bpm == 113, song.recipe_str()
BAR = song.chord_len
BEAT = song.beat
RATES = [int(x) for x in os.environ.get("RATES", "2,2,2,3,3,3,3,3,4,4,4,4,4,4,5,5,5,5,5,6,6,6,6,6,6,7,7,7,7,7,8,8,8,8,8,8,8,8,8,8,8,8,8").split(",")]


def rate_at(tt):
    b = int(tt / BAR + 1e-9)
    return RATES[min(b, len(RATES) - 1)]


COL_BARS = 4
# sunrise strata against the cool lilac board: rose -> coral -> amber -> gold -> lime -> mint -> aqua
COLS = [(1.0, 0.38, 0.62), (1.0, 0.50, 0.42), (1.0, 0.68, 0.28), (1.0, 0.88, 0.35), (0.70, 1.0, 0.38),
        (0.35, 1.0, 0.68), (0.30, 0.90, 1.0)]
PAL = {"bg": ((0.035, 0.02, 0.07), (0.006, 0.003, 0.02)), "ring": (0.75, 0.6, 1.0), "balls": COLS,
       "accent": (0.95, 0.92, 1.0)}
FRAME_COL = (0.70, 0.58, 1.0)
PEG_COL = (0.85, 0.75, 1.0)
ICE = (0.70, 0.92, 1.0)
WARM = (1.0, 0.62, 0.22)
HOT = (1.0, 0.22, 0.22)
# glass strength (balls a floor can carry) per tube, middle = thickest
STR = [int(x) for x in os.environ.get("STR", "5,17,13,8,10,4,14,6,12,20,15,20,5").split(",")]
PRE = [int(x) for x in os.environ.get("PRE", "0,0,0,0,0,0,14,0,0,0,0,0,0").split(",")]
PRE_COL = 6
assert len(STR) == NBIN

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)      # drawing / visual-only effects
prng = np.random.default_rng(SEED + 7)          # physics-side randomness after the board (keeps the board identical)

PEGS = []
for r in range(ROWS):
    for k in range(r + 1):
        PEGS.append((CX + (k - r / 2) * DX, PEG_Y0 + r * DY))
PEGS = np.array(PEGS)
NP = len(PEGS)
peg_flash = np.zeros(NP); peg_fcol = np.zeros(NP, int)
DIV_X = np.array([L_WALL + k * PITCH for k in range(NBIN + 1)])


def wall_x(y, side):
    return CX + side * (((y - PEG_Y0) / DY) / 2 + 0.62) * DX


WY0 = PEG_Y0 - 34
WALLS = [((wall_x(WY0, s), WY0), (wall_x(BIN_TOP - 6, s), BIN_TOP - 6)) for s in (-1, 1)]

# ---------------- state ----------------
p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int)
zone = np.zeros(0, int)        # -1 = board, 0..2*NBIN-1 = tube sub-column, -2 = falling in the basin, -3 = rolling
roll_to = np.zeros(0, int)
brk_id = np.zeros(0, int) - 1
tube_stack = [[[], []] for _ in range(NBIN)]   # per tube, per sub-column: list of colours
for _b in range(NBIN):
    for _k in range(PRE[_b]):
        tube_stack[_b][_k % 2].append(PRE_COL)
broken = np.zeros(NBIN, bool)
break_t = np.full(NBIN, -1.0)
breaks = []
hb = np.zeros(NCOL, int)
basin = []                     # (x, y, colour)
t = 0.0
next_drop = 0.1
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
brk_landed = set()
tubes_dirty = True
entered = np.zeros(NBIN, int)
entered_t = [[] for _ in range(NBIN)]


def sub_x(b, sub):
    return L_WALL + (b + 0.5) * PITCH + (sub - 0.5) * (2 * BR + 0.8)


def col_x(c):
    return COL_X0 + c * 2 * BR


def cur_col(tt):
    return int(tt / (BAR * COL_BARS)) % len(COLS)


def tube_load(b):
    return len(tube_stack[b][0]) + len(tube_stack[b][1])


def basin_fill():
    return float(np.minimum(hb, MAXR).sum()) / (NCOL * MAXR)


def progress():
    if burst_t is not None:
        return 1.0
    return float(np.clip(0.45 * broken.sum() / 9 + 0.55 * basin_fill() ** 0.8, 0, 1))


def release():
    global p, v, col, zone, roll_to, brk_id, n_drop, drop_flash
    x = CX + rng.uniform(-1.5, 1.5)
    p = np.vstack([p, [[x, DROP_Y]]]); v = np.vstack([v, [[rng.uniform(-10, 10), 60.0]]])
    col = np.append(col, cur_col(t)); zone = np.append(zone, -1); roll_to = np.append(roll_to, -1)
    brk_id = np.append(brk_id, -1)
    n_drop += 1
    drop_flash = 1.0
    song.sfx(t, "tick", 0.0, 0.07)


def break_floor(b):
    """glass gives way: the stack becomes free balls falling into the basin"""
    global p, v, col, zone, roll_to, brk_id, tubes_dirty
    broken[b] = True
    break_t[b] = t
    x0, x1 = DIV_X[b], DIV_X[b + 1]
    xm = (x0 + x1) / 2
    breaks.append((round(t, 1), b - NBIN // 2, tube_load(b)))
    song.sfx(t, "shatter", float((xm - CX) / 480), 0.75)
    events.append((t, "break", b))
    newp, newc = [], []
    for sub in (0, 1):
        for h, c in enumerate(tube_stack[b][sub]):
            newp.append((sub_x(b, sub), TFLOOR - BR - 2 * BR * h))
            newc.append(c)
        tube_stack[b][sub] = []
    if newp:
        n = len(newp)
        p = np.vstack([p, np.array(newp)]); v = np.vstack([v, np.column_stack([prng.normal(0, 20, n), 40 + prng.uniform(0, 30, n)])])
        col = np.append(col, newc); zone = np.append(zone, np.full(n, -2)); roll_to = np.append(roll_to, np.full(n, -1))
        brk_id = np.append(brk_id, np.full(n, b))
    for m in range(6):
        xa = x0 + (x1 - x0) * m / 6
        frags.append([xa + (x1 - x0) / 12, TFLOOR + 3, fx_rng.normal(0, 70), fx_rng.uniform(-60, 40), 0.0,
                      fx_rng.uniform(-8, 8), (x1 - x0) / 6 * 0.9, 3 + 0.5 * STR[b], t])
    for _ in range(26):
        sparks.append([xm + fx_rng.uniform(-30, 30), TFLOOR + fx_rng.normal(0, 4), fx_rng.uniform(6, 15), t, ICE])
    tubes_dirty = True


def basin_target(c):
    """where a ball that reaches the pile at column c comes to rest (rolls down the slope / along a full top)"""
    for _ in range(200):
        if hb[c] >= MAXR:
            free = np.where(hb < MAXR)[0]
            if len(free) == 0:
                return c
            d = np.abs(free - c)
            best = free[d == d.min()]
            c2 = int(best[0] if len(best) == 1 else best[int(prng.integers(len(best)))])
            step = 1 if c2 > c else -1
            c = c + step
            continue
        h = hb[c]
        nb = [k for k in (c - 1, c + 1) if 0 <= k < NCOL and hb[k] <= h - 2]
        if not nb:
            return c
        lo = min(hb[k] for k in nb)
        nb = [k for k in nb if hb[k] == lo]
        c = nb[0] if len(nb) == 1 else nb[int(prng.integers(len(nb)))]
    return c


def surface_y(c):
    return BFLOOR - BR - 2 * BR * min(hb[c], MAXR)


def land_basin(i, c):
    global full_t, burst_pending
    y = surface_y(c)
    basin.append((col_x(c), y, int(col[i])))
    hb[c] += 1
    sp = abs(float(v[i, 1]))
    song.sfx(t, "tick", float((col_x(c) - CX) / 480), min(0.3, 0.08 + sp / 4000))
    events.append((t, "land", (col_x(c), y, int(col[i]))))
    b = int(brk_id[i])
    if b >= 0 and b not in brk_landed:
        brk_landed.add(b)
        song.sfx(t, "thump", float((col_x(c) - CX) / 480), 0.55)
    if full_t is None and hb.min() >= MAXR:
        full_t = t
        burst_pending = song.next_bar(t + 0.05)
        events.append((t, "full", 0))
        song.sfx(t, "chime", 0.0, 0.8)


def physics_step(dt):
    global p, v, col, zone, roll_to, brk_id, heat
    n = len(p)
    if n == 0:
        return
    fr = np.where((zone == -1) | (zone == -2))[0]
    v[fr, 1] += G * dt
    v[fr] -= v[fr] * DRAG * dt
    p[fr] += v[fr] * dt
    board = np.where(zone == -1)[0]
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
    if len(board):
        q = p[board]
        d = q[:, None, :] - PEGS[None, :, :]
        dd = np.hypot(d[..., 0], d[..., 1])
        ai, pj = np.where(dd < BR + PEG_R)
        for a, k in zip(ai, pj):
            i = board[a]
            dist = dd[a, k] + 1e-6
            nrm = (p[i] - PEGS[k]) / dist
            p[i] = PEGS[k] + nrm * (BR + PEG_R)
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
        for (ax, ay), (bx, by) in WALLS:
            A = np.array([ax, ay]); B = np.array([bx, by]); ab = B - A
            for i in board:
                if p[i, 1] < ay - 20 or p[i, 1] > by + 20:
                    continue
                u = np.clip(np.dot(p[i] - A, ab) / np.dot(ab, ab), 0, 1)
                qq = A + ab * u
                dv = p[i] - qq
                dist = math.hypot(*dv)
                if 1e-6 < dist < BR + 3:
                    nrm = dv / dist
                    if (nrm[0] > 0) != (ax < CX):
                        nrm = -nrm
                    p[i] = qq + nrm * (BR + 3)
                    vn = np.dot(v[i], nrm)
                    if vn < 0:
                        v[i] = (v[i] - vn * nrm) * 0.95 - 0.35 * vn * nrm
        # divider tops
        for i in board:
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
        for i in board:
            if p[i, 1] >= BIN_TOP + 1:
                b = int(np.clip((p[i, 0] - L_WALL) // PITCH, 0, NBIN - 1))
                sub = 0 if p[i, 0] < L_WALL + (b + 0.5) * PITCH else 1
                zone[i] = b * 2 + sub
                entered[b] += 1; entered_t[b].append(t)
    # balls inside tubes: guided down their sub-column, land on the stack (or fall through an open floor)
    landed_now = []
    for i in np.where(zone >= 0)[0]:
        b, sub = divmod(int(zone[i]), 2)
        if broken[b]:
            v[i, 1] += G * dt
            v[i] -= v[i] * DRAG * dt
            p[i] += v[i] * dt
            p[i, 0] += (sub_x(b, sub) - p[i, 0]) * min(1.0, 10 * dt)
            if p[i, 1] > TFLOOR + BR:
                zone[i] = -2
            continue
        if len(tube_stack[b][1 - sub]) < len(tube_stack[b][sub]):
            sub = 1 - sub; zone[i] = b * 2 + sub
        v[i, 1] += G * dt
        v[i] -= v[i] * DRAG * dt
        p[i] += v[i] * dt
        xc = sub_x(b, sub)
        p[i, 0] += (xc - p[i, 0]) * min(1.0, 14 * dt)
        v[i, 0] *= 0.8
        y_stop = TFLOOR - BR - 2 * BR * len(tube_stack[b][sub])
        if p[i, 1] >= y_stop:
            landed_now.append(i)
    remove = []
    for i in sorted(landed_now, key=lambda i: -p[i, 1]):
        b, sub = divmod(int(zone[i]), 2)
        if broken[b]:
            continue
        if len(tube_stack[b][sub]) >= CAP:
            continue
        tube_stack[b][sub].append(int(col[i]))
        y_stop = TFLOOR - BR - 2 * BR * (len(tube_stack[b][sub]) - 1)
        song.sfx(t, "tick", float((sub_x(b, sub) - CX) / 480), min(0.3, 0.1 + float(v[i, 1]) / 3500))
        events.append((t, "land", (sub_x(b, sub), y_stop, int(col[i]))))
        remove.append(i)
        global tubes_dirty
        tubes_dirty = True
        if tube_load(b) > STR[b]:
            break_floor(b)
    # basin: walls, landing on the pile, rolling
    for i in np.where(zone == -2)[0]:
        if p[i, 1] < TFLOOR + BR or burst_t is not None:
            continue
        if p[i, 0] < L_WALL + BR:
            p[i, 0] = L_WALL + BR; v[i, 0] = abs(v[i, 0]) * 0.4
        if p[i, 0] > R_WALL - BR:
            p[i, 0] = R_WALL - BR; v[i, 0] = -abs(v[i, 0]) * 0.4
        c = int(np.clip(round((p[i, 0] - COL_X0) / (2 * BR)), 0, NCOL - 1))
        if p[i, 1] >= surface_y(c):
            c2 = basin_target(c)
            if c2 == c and hb[c] < MAXR:
                land_basin(i, c)
                remove.append(i)
            else:
                zone[i] = -3; roll_to[i] = c2
                p[i, 1] = surface_y(c)
    for i in np.where(zone == -3)[0]:
        c2 = int(roll_to[i])
        xt = col_x(c2)
        dx = xt - p[i, 0]
        step = math.copysign(min(abs(dx), 420 * dt), dx)
        p[i, 0] += step
        c = int(np.clip(round((p[i, 0] - COL_X0) / (2 * BR)), 0, NCOL - 1))
        p[i, 1] += (surface_y(c) - p[i, 1]) * min(1.0, 20 * dt)
        if abs(dx) < 1.0:
            c3 = basin_target(c2)
            if c3 == c2 and hb[c2] < MAXR:
                land_basin(i, c2)
                remove.append(i)
            else:
                roll_to[i] = c3
    if remove:
        keep = np.ones(len(p), bool); keep[remove] = False
        p, v, col, zone, roll_to, brk_id = p[keep], v[keep], col[keep], zone[keep], roll_to[keep], brk_id[keep]
    heat = float(np.clip((basin_fill() - 0.72) / 0.28, 0, 1)) if full_t is None else 1.0


def do_burst():
    global burst_t, fall
    burst_t = t
    global p, v, col, zone, roll_to, brk_id
    m = zone == -3
    xs = [b[0] for b in basin] + list(p[m, 0])
    ys = [b[1] for b in basin] + list(p[m, 1])
    cs = [b[2] for b in basin] + list(col[m])
    k = ~m
    p, v, col, zone, roll_to, brk_id = p[k], v[k], col[k], zone[k], roll_to[k], brk_id[k]
    xs, ys, cs = np.array(xs), np.array(ys), np.array(cs, int)
    vx = (xs - CX) * 0.1 + fx_rng.normal(0, 25, len(xs))
    vy = 80 + 160 * np.exp(-((xs - CX) / 220) ** 2) + fx_rng.uniform(0, 40, len(xs))
    fall = [np.stack([xs, ys], 1), np.stack([vx, vy], 1), cs]
    nseg = 12
    for m in range(nseg):
        x0 = L_WALL + (R_WALL - L_WALL) * m / nseg
        x1 = L_WALL + (R_WALL - L_WALL) * (m + 1) / nseg
        xm = (x0 + x1) / 2
        frags.append([xm, BFLOOR, (xm - CX) * 0.5 + fx_rng.normal(0, 40), 100 + 160 * math.exp(-((xm - CX) / 200) ** 2) + fx_rng.uniform(0, 80),
                      0.0, fx_rng.uniform(-3, 3), (x1 - x0) * 0.92, 7.0, t])
    song.accent(t)
    song.sfx(t, "shatter", 0.0, 1.0)
    song.sfx(t + 0.03, "thump", 0.0, 1.0)
    for _ in range(80):
        x = fx_rng.uniform(L_WALL, R_WALL)
        sparks.append([x, BFLOOR + fx_rng.uniform(-10, 10), fx_rng.uniform(10, 24), t, COLS[int(fx_rng.integers(len(COLS)))]])
    events.append((t, "burst", 0))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
spr = neon.SkinSprites(COLS, BR, skin="orb")
layers = {}
for nm in ("bg", "bc", "tg", "tc"):
    layers[nm] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
n_basin_cached = 0


def stamp(nm_g, nm_c, x, y, c):
    s, Gs = spr.glow[c]
    cg = cairo.Context(layers[nm_g]); cg.set_operator(cairo.OPERATOR_ADD)
    cg.set_source_surface(s, x - Gs, y - Gs); cg.paint()
    s2, P_ = spr.core[c]
    cc = cairo.Context(layers[nm_c]); cc.set_source_surface(s2, x - P_, y - P_); cc.paint()


def rebuild_tubes():
    for nm in ("tg", "tc"):
        c = cairo.Context(layers[nm]); c.set_operator(cairo.OPERATOR_CLEAR); c.paint()
    cg = cairo.Context(layers["tg"]); cg.set_operator(cairo.OPERATOR_ADD)
    cc = cairo.Context(layers["tc"])
    for b in range(NBIN):
        for sub in (0, 1):
            for h, c in enumerate(tube_stack[b][sub]):
                x, y = sub_x(b, sub), TFLOOR - BR - 2 * BR * h
                s, Gs = spr.glow[c]; cg.set_source_surface(s, x - Gs, y - Gs); cg.paint()
                s2, P_ = spr.core[c]; cc.set_source_surface(s2, x - P_, y - P_); cc.paint()


def tube(x0, y0, x1, y1, rgb, alpha=1.0, width=3.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, a in [(26, 0.05), (14, 0.10), (7, 0.25)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 4)
        ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.9 * alpha); ctx.set_line_width(width)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke(); ctx.restore()


def glass_col(k):
    if k < 0.6:
        return neon.mix(ICE, WARM, k / 0.6)
    return neon.mix(WARM, HOT, (k - 0.6) / 0.4)


def draw_floors():
    for b in range(NBIN):
        if broken[b]:
            continue
        x0, x1 = DIV_X[b] + 3, DIV_X[b + 1] - 3
        k = min(1.0, tube_load(b) / (STR[b] + 1))
        th = 5.0 + 1.0 * STR[b]
        c = glass_col(k)
        pulse = 1.0 + (0.5 * (0.5 + 0.5 * math.sin(t * 26)) if k > 0.8 else 0.0)
        sag = 5.0 * k * k
        jx = fx_rng.uniform(-1.5, 1.5) * (k > 0.85)
        yc = TFLOOR + th / 2
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w, a in [(th + 26, 0.05), (th + 12, 0.12), (th + 4, 0.28)]:
            ctx.set_source_rgba(*c, a * pulse); ctx.set_line_width(w)
            ctx.move_to(x0 + jx, yc); ctx.curve_to(x0 + jx + 15, yc + sag, x1 + jx - 15, yc + sag, x1 + jx, yc); ctx.stroke()
        ctx.restore()
        # the glass pane itself (thickness = strength): translucent block, bright top edge, thin bottom edge
        ctx.save()
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.2), 0.42)
        ctx.set_line_width(th); ctx.move_to(x0 + jx, yc); ctx.curve_to(x0 + jx + 15, yc + sag, x1 + jx - 15, yc + sag, x1 + jx, yc); ctx.stroke()
        for off, a_, w_ in ((-th / 2 + 1.2, 0.85, 2.2), (th / 2 - 1.0, 0.45, 1.4)):
            ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.7), a_); ctx.set_line_width(w_)
            ctx.move_to(x0 + jx + 1, yc + off); ctx.curve_to(x0 + jx + 15, yc + off + sag, x1 + jx - 15, yc + off + sag, x1 + jx - 1, yc + off)
            ctx.stroke()
        ctx.restore()


def draw_pegs():
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for k in range(NP):
        x, y = PEGS[k]
        f = peg_flash[k]
        c = neon.mix(PEG_COL, COLS[peg_fcol[k]], min(0.7, f))
        rr = PEG_R + 12 + 8 * f
        g = cairo.RadialGradient(x, y, 0, x, y, rr)
        g.add_color_stop_rgba(0, *c, 0.32 + 0.45 * f); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.save()
    for k in range(NP):
        x, y = PEGS[k]
        f = peg_flash[k]
        c = neon.mix(PEG_COL, COLS[peg_fcol[k]], min(0.6, f))
        ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.35 + 0.4 * f), 0.95)
        ctx.arc(x, y, PEG_R * 0.8 * (1 + 0.15 * f), 0, 2 * math.pi); ctx.fill()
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
    global first, n_basin_cached, tubes_dirty
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix(FRAME_COL, (1.0, 0.3, 0.3), heat * 0.7)
    rg = cairo.RadialGradient(CX, (PEG_Y0 + BFLOOR) / 2, 0, CX, (PEG_Y0 + BFLOOR) / 2, 1050)
    ga = 0.03 + 0.10 * pr + 0.02 * math.sin(t * 2.0)
    if burst_t is not None:
        ga *= math.exp(-(t - burst_t) * 1.5)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    shake = 0.0
    if burst_t is None and heat > 0.5:
        shake = 6 * ((heat - 0.5) / 0.5) ** 2
    if burst_t is not None:
        shake = 22 * math.exp(-(t - burst_t) * 6)
    for b in range(NBIN):
        if broken[b] and t - break_t[b] < 0.22:
            shake = max(shake, 6 * (1 - (t - break_t[b]) / 0.22))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    for (ax, ay), (bx, by) in WALLS:
        tube(ax, ay, bx, by, FRAME_COL, 0.7, 3.5)
    draw_pegs()
    draw_dropper()
    # tube walls (dividers)
    tube(L_WALL - 4, BIN_TOP - 6, L_WALL - 4, BFLOOR if burst_t is None else TFLOOR + 20, FRAME_COL, 0.6, 3.0)
    tube(R_WALL + 4, BIN_TOP - 6, R_WALL + 4, BFLOOR if burst_t is None else TFLOOR + 20, FRAME_COL, 0.6, 3.0)
    for x in DIV_X[1:-1]:
        tube(x, BIN_TOP, x, TFLOOR + 8, FRAME_COL, 0.45, 2.0, 0.8)
    if tubes_dirty:
        rebuild_tubes(); tubes_dirty = False
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_surface(layers["tg"], 0, 0); ctx.paint(); ctx.restore()
    ctx.set_source_surface(layers["tc"], 0, 0); ctx.paint()
    draw_floors()
    # floor shards
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    keep = []
    for f in frags:
        x, y, _vx, _vy, rot, _vr, ln, th, t0 = f
        age = t - t0
        a = max(0.0, 1 - age / 2.0)
        if a <= 0 or y > H + 100:
            continue
        keep.append(f)
        is_basin = th >= 7.0
        c = neon.mix(HOT, WARM, 0.3) if is_basin else neon.mix(ICE, WARM, 0.5)
        ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
        for w, aa in [(th + 12, 0.15), (th, 0.85)]:
            ctx.set_source_rgba(*c, aa * a); ctx.set_line_width(w)
            ctx.move_to(-ln / 2, 0); ctx.line_to(ln / 2, 0); ctx.stroke()
        ctx.restore()
    frags[:] = keep
    ctx.restore()
    if burst_t is None:
        # basin glass: walls + floor heating up as it fills, dashed fill line
        sag = 10 * heat
        fc = neon.mix(FRAME_COL, HOT, heat)
        pulse = 1.0 + heat * 0.6 * (0.5 + 0.5 * math.sin(t * 24))
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w, a in [(46, 0.05), (28, 0.09), (16, 0.16), (9, 0.35)]:
            ctx.set_source_rgba(*fc, a * pulse); ctx.set_line_width(w * pulse)
            ctx.move_to(L_WALL - 4, BFLOOR + 3)
            for xx in np.linspace(L_WALL, R_WALL, 30):
                ctx.line_to(xx, BFLOOR + 3 + sag * math.exp(-((xx - CX) / 260) ** 2))
            ctx.line_to(R_WALL + 4, BFLOOR + 3); ctx.stroke()
        ctx.restore()
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*neon.mix(fc, (1, 1, 1), 0.65), 0.95); ctx.set_line_width(5)
        ctx.move_to(L_WALL - 4, BFLOOR + 3)
        for xx in np.linspace(L_WALL, R_WALL, 30):
            ctx.line_to(xx, BFLOOR + 3 + sag * math.exp(-((xx - CX) / 260) ** 2))
        ctx.line_to(R_WALL + 4, BFLOOR + 3); ctx.stroke(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(FRAME_COL, (1, 1, 1), 0.4), 0.35 + 0.3 * heat); ctx.set_line_width(2)
        ctx.set_dash([10, 10]); ctx.move_to(L_WALL + 4, BASIN_TOP); ctx.line_to(R_WALL - 4, BASIN_TOP); ctx.stroke(); ctx.restore()
        while n_basin_cached < len(basin):
            x, y, c = basin[n_basin_cached]
            stamp("bg", "bc", x, y, c)
            n_basin_cached += 1
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_surface(layers["bg"], 0, 0); ctx.paint(); ctx.restore()
        ctx.set_source_surface(layers["bc"], 0, 0); ctx.paint()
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
        if len(p):
            spr.draw(ctx, [tuple(q) for q in p], list(col))
        if fall is not None:
            pts = [(x, y) for x, y in fall[0] if -40 < y < H + 40]
            cs = [c for (x, y), c in zip(fall[0], fall[2]) if -40 < y < H + 40]
            spr.draw(ctx, pts, cs)
        if age < 0.9:
            a = 1 - age / 0.9
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*PAL["accent"], 0.7 * a); ctx.set_line_width(4 + 18 * a)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(L_WALL, BFLOOR + 600 * age); ctx.line_to(R_WALL, BFLOOR + 600 * age); ctx.stroke()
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
        ctx.set_font_size(92)
        txt = str(n_drop)
        xb, yb, tw, th, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1862)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix(FRAME_COL, (1, 1, 1), 0.45), (1, .3, .3), heat)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if burst_t is not None:
        fa = max(0.0, 0.45 - (t - burst_t) * 2.5)
        if fa > 0:
            ctx.set_source_rgba(1, 0.95, 0.9, fa); ctx.paint()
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
print("seed", SEED, "cap", CAP, "ncol", NCOL, "maxr", MAXR, "full", full_t and round(full_t, 2), "burst", burst_t and round(burst_t, 2),
      "duration", round(t, 2), "dropped", n_drop, "basin", len(basin), "fill", round(basin_fill(), 3))
print("breaks (t, tube, load)", breaks)
print("entered", list(entered))
if "ENTT" in os.environ:
    import json; json.dump(entered_t, open(os.environ["ENTT"], "w"))
print("loads", [tube_load(b) for b in range(NBIN)], "STR", STR)
print("music", song.recipe_str(), "bar", round(BAR, 3))

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
