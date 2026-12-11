"""2026-12-12 18:00 — NEW family "ball-sort": "Colour Sort" (every tube is a little cannon)
Nine neon glass test tubes stand on a shelf; seven hold five mixed neon balls each, two are empty.
Rule: on the beat a tube TILTS like a cannon towards another tube and FIRES its top ball; the ball flies on a real
ballistic arc (gravity) and drops into the other tube, bouncing on the ball below. A ball may only land on a ball of
its own colour or in an empty tube (the classic ball-sort rule), so the shots follow a solver's plan (weighted A*).
A tube holding five balls of one colour is SORTED: it lights up in its colour, a cap ring glows at its mouth, and
its lamp at the top lights. Shots get faster with the music (several balls in the air at once near the end).
When the last tube is sorted, on the next bar every tube fires its balls straight up in a fountain (flash, shockwave)
and they fall back into their own tubes; tail crossfades to the scrambled start.
Sound: every bounce of a ball in a tube (on the ball below / the glass) = music (song.note); a tube firing = whoosh;
a tube sorted = chime; payoff = accent + fountain whooshes.

usage: python3 concepts/2026-12-12_pm_colour_sort.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os, heapq, random
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 4
G = 2100.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
TAIL = 3.2
# random_song(2026121242, avoid=every recipe in concepts.md up to 12-12 am lofi 81 E dorian ep)
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ('space', 'G', 'dorian', 'glass'), ('citypop', 'E', 'major', 'ep'), ('musicbox', 'E', 'harmonic_minor', 'celesta'),
    ('tropical', 'A', 'major', 'marimba'), ('cinematic', 'A#', 'minor', 'harp'), ('waltz', 'D', 'major', 'ep'),
    ('synthwave', 'G#', 'dorian', 'saw'), ('gamelan', 'D#', 'major', 'bell'), ('lofi', 'F#', 'major', 'kalimba'),
    ('celtic', 'A#', 'mixolydian', 'flute'), ('jazzhop', 'C', 'major', 'harp'), ('trance_lite', 'F', 'minor', 'pluck'),
    ('bossa', 'G#', 'major', 'ep'), ('space', 'B', 'lydian', 'bell'), ('desert', 'F#', 'phrygian_dominant', 'flute'),
    ('chiptune', 'F#', 'mixolydian', 'square'), ('cinematic', 'C#', 'harmonic_minor', 'harp'),
    ('citypop', 'G#', 'major', 'ep'), ('japanese', 'F', 'phrygian', 'koto'), ('synthwave', 'G', 'minor', 'glass'),
    ('kpop_bright', 'E', 'major', 'pluck'), ('dreamwave', 'D#', 'lydian', 'celesta'),
    ('celtic', 'A#', 'dorian', 'harp'), ('gamelan', 'C', 'phrygian', 'marimba'),
    ('tropical', 'A', 'mixolydian', 'pluck'), ('cinematic', 'D#', 'harmonic_minor', 'bell'),
    ('waltz', 'F#', 'major', 'harp'), ('jazzhop', 'G#', 'major', 'ep'), ('synthwave', 'C#', 'dorian', 'saw'),
    ('trance_lite', 'C', 'minor', 'pluck'), ('bossa', 'F', 'dorian', 'harp'), ('space', 'C', 'minor', 'glass'),
    ('chiptune', 'D', 'minor', 'square'), ('musicbox', 'B', 'major', 'musicbox'),
    ('kpop_bright', 'G#', 'major', 'bell'), ('desert', 'E', 'harmonic_minor', 'pluck'),
    ('jazzhop', 'D', 'major', 'ep'), ('synthwave', 'A#', 'minor', 'glass'), ('lofi', 'C#', 'dorian', 'harp'),
    ('tropical', 'E', 'major', 'steeldrum'), ('citypop', 'D#', 'major', 'glass'),
    ('celtic', 'B', 'mixolydian', 'flute'), ('ambient', 'C', 'lydian', 'bell'),
    ('chiptune', 'A', 'mixolydian', 'square'), ('dreamwave', 'B', 'lydian', 'glass'),
    ('waltz', 'A#', 'harmonic_minor', 'musicbox'), ('cinematic', 'G', 'minor', 'celesta'),
    ('kpop_bright', 'B', 'major', 'pluck'), ('lofi', 'E', 'dorian', 'ep')]]
song = music.random_song(int(os.environ.get("MBASE", "2026121242")), avoid=RECENT)
assert song.genre == "citypop" and song.bpm == 108, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

NT, CAP, NC = 9, 5, 7
R = 33.0                       # ball radius
HW = R + 5.0                   # tube inner half width
PITCH = 112.0
TX = [540 + (k - (NT - 1) / 2) * PITCH for k in range(NT)]
FLOOR = 1330.0                 # lowest inner point of every tube
STEP = 2 * R + 1.0
SLOT0 = FLOOR - R - 1
MOUTH = SLOT0 - (CAP - 1) * STEP - R - 16
PIV = FLOOR + 14               # tubes tilt about a pivot under their base
COLS = [(1.0, 0.27, 0.35), (1.0, 0.58, 0.18), (1.0, 0.90, 0.25), (0.40, 1.0, 0.45),
        (0.20, 0.88, 1.0), (0.38, 0.45, 1.0), (0.78, 0.40, 1.0)]
GLASS = (0.62, 0.78, 1.0)
PAL = {"bg": ((0.016, 0.012, 0.04), (0.0, 0.002, 0.012)), "ring": GLASS, "balls": COLS, "accent": (1, 1, 1)}
fx_rng = np.random.default_rng(SEED + 999)


# ---------------- the puzzle + a solver (weighted A*) ----------------
def make(seed):
    r_ = random.Random(seed)
    balls = [c for c in range(NC) for _ in range(CAP)]
    while True:
        r_.shuffle(balls)
        full = [balls[i * CAP:(i + 1) * CAP] for i in range(NC)]
        if all(len(set(tb)) > 2 for tb in full):
            break
    empties = sorted(r_.sample(range(NT), 2))
    tubes, it = [], iter(full)
    for k in range(NT):
        tubes.append([] if k in empties else list(next(it)))
    return tubes


def hcost(st):
    s = 0
    for tb in st:
        k = 1
        while k < len(tb) and tb[k] == tb[0]:
            k += 1
        s += max(0, len(tb) - k)
    return s


def solve(start, w=2.0, limit=300000):
    start = tuple(tuple(tb) for tb in start)
    done = lambda st: all(len(tb) == 0 or (len(tb) == CAP and len(set(tb)) == 1) for tb in st)
    openq = [(w * hcost(start), 0, start)]
    came, gs, n = {start: None}, {start: 0}, 0
    while openq:
        f, gc, st = heapq.heappop(openq)
        n += 1
        if n > limit:
            return None
        if done(st):
            moves = []
            while came[st] is not None:
                prev, mv = came[st]
                moves.append(mv); st = prev
            return moves[::-1]
        for a in range(NT):
            if not st[a] or (len(st[a]) == CAP and len(set(st[a])) == 1):
                continue
            ca = st[a][-1]
            for b in range(NT):
                if a == b or len(st[b]) >= CAP or (st[b] and st[b][-1] != ca):
                    continue
                if not st[b] and len(set(st[a])) == 1:
                    continue
                ns = list(st); ns[a] = st[a][:-1]; ns[b] = st[b] + (ca,); ns = tuple(ns)
                if ns in gs and gs[ns] <= gc + 1:
                    continue
                gs[ns] = gc + 1; came[ns] = (st, (a, b))
                heapq.heappush(openq, (gc + 1 + w * hcost(ns), gc + 1, ns))
    return None


TUBES0 = make(SEED)
MOVES = solve(TUBES0)
assert MOVES, "no solution"
NM_ = len(MOVES)
# check + when does each colour get sorted (move index)
_st = [list(tb) for tb in TUBES0]
SORT_AT = {}
for mi, (a, b) in enumerate(MOVES):
    assert _st[a] and len(_st[b]) < CAP and (not _st[b] or _st[b][-1] == _st[a][-1])
    _st[b].append(_st[a].pop())
    if len(_st[b]) == CAP and len(set(_st[b])) == 1 and _st[b][0] not in SORT_AT:
        SORT_AT[_st[b][0]] = mi

# ---------------- state ----------------
# balls: id -> colour; tubes hold ball ids (bottom first)
bcol = []
tubes = []
for tb in TUBES0:
    ids = []
    for c in tb:
        bcol.append(c); ids.append(len(bcol) - 1)
    tubes.append(ids)
NB = len(bcol)
bpos = np.zeros((NB, 2))
bvel = np.zeros((NB, 2))
bstate = ["rest"] * NB        # rest | fly | drop | fountain
btgt = [-1] * NB              # tube a flying ball goes to
bslot = [0] * NB
btrail = [[] for _ in range(NB)]
tilt = np.zeros(NT)           # current tilt angle (rad), + = towards the right
tilt_goal = np.zeros(NT)
kick = np.zeros(NT)           # launch kick (visual)
sorted_t = [None] * NT
tube_glow = np.zeros(NT)
busy_until = np.zeros(NT)     # a tube is busy while a ball is flying to / from it
incoming = [0] * NT
events, sparks, build_keys = [], [], []
t = 0.0
mi = 0                        # next move
aim = None                    # (move index, fire time)
last_fire = -9.0
moves_done = 0
all_sorted_t = None
payoff_pending = None
payoff_t = None
landed_moves = 0


def slot_y(j):
    return SLOT0 - j * STEP


def tube_xy(k, x, y):
    """rotate a point of tube k (upright coordinates) by its tilt about the pivot"""
    a = tilt[k]
    dx, dy = x - TX[k], y - PIV
    return TX[k] + dx * math.cos(a) - dy * math.sin(a), PIV + dx * math.sin(a) + dy * math.cos(a)


def rest_positions():
    for k in range(NT):
        for j, b in enumerate(tubes[k]):
            if bstate[b] == "rest":
                bpos[b] = tube_xy(k, TX[k], slot_y(j) - kick[k] * (6 + 3 * j))


def interval(m):
    """time between shots for move m (beats), speeding up with the music"""
    sch = [float(x) for x in os.environ.get("SCH", "4,4,4,2,2,2,2,2,2,2,2,2,1").split(",")]
    return (sch[m] if m < len(sch) else float(os.environ.get("TAILI", "1"))) * BEAT


def aim_angle(a, b):
    """tilt so the arc peaks at a height that grows with the distance (apex = dx / (4 tan th) for level shots)"""
    dx = TX[b] - TX[a]
    apex = float(os.environ.get("AP0", "300")) + float(os.environ.get("AP1", "0.45")) * abs(dx)
    return math.atan(dx / (4 * apex))


def launch(a, b):
    """fire the top ball of tube a at tube b: velocity along the tilted tube axis, solved for the arc"""
    global last_fire
    bid = tubes[a].pop()
    th = tilt[a]
    x0, y0 = bpos[bid]
    xt, yt = TX[b], MOUTH - 4
    dx, dy = xt - x0, yt - y0
    s, c = math.sin(th), math.cos(th)
    den = 2 * s * s * (dy + dx * c / s)
    v = math.sqrt(G * dx * dx / den)
    bvel[bid] = (v * s, -v * c)
    bstate[bid] = "fly"
    btgt[bid] = b
    bslot[bid] = len(tubes[b]) + incoming[b]
    incoming[b] += 1
    kick[a] = 1.0
    last_fire = t
    song.sfx(t, "whoosh", float((TX[a] - 540) / 470), 0.32)
    events.append((t, "fire", (a, b, bid)))


def settle(bid, b):
    global landed_moves
    bstate[bid] = "rest"
    bvel[bid] = 0
    tubes[b].append(bid)
    incoming[b] -= 1
    landed_moves += 1
    tb = [bcol[x] for x in tubes[b]]
    if len(tb) == CAP and len(set(tb)) == 1 and sorted_t[b] is None:
        sorted_t[b] = t
        song.sfx(t, "chime", float((TX[b] - 540) / 470), 0.9)
        events.append((t, "sorted", b))
        for _ in range(40):
            a_ = fx_rng.uniform(0, 6.28); rr = fx_rng.uniform(20, 140)
            sparks.append([TX[b] + rr * math.cos(a_) * 0.6, MOUTH + 40 + rr * math.sin(a_), fx_rng.uniform(7, 16), t, COLS[tb[0]]])


def progress():
    if payoff_t is not None:
        return 1.0
    ns = sum(1 for k in range(NT) if sorted_t[k] is not None)
    return float(np.clip(0.55 * landed_moves / NM_ + 0.35 * ns / NC + 0.1 * min(1, t / 4), 0, 1))


def physics_step(dt):
    global mi, aim, all_sorted_t, payoff_pending
    # schedule: aim a little before the beat, fire on the beat (half-beat grid)
    if aim is None and mi < NM_:
        a, b = MOVES[mi]
        free = busy_until[a] <= t and busy_until[b] <= t and incoming[a] == 0
        tnext = max(last_fire + interval(mi), 0.45)
        if free:
            g = BEAT / 2
            tf = math.ceil(max(tnext, t + 0.2) / g - 1e-9) * g
            aim = (mi, tf)
            tilt_goal[a] = aim_angle(a, b)
    if aim is not None:
        m_, tf = aim
        a, b = MOVES[m_]
        if t >= tf:
            launch(a, b)
            aim = None
            mi += 1
            busy_until[a] = t + 0.3; busy_until[b] = 1e9
    # tilts ease toward their goal; a tube returns upright after firing
    for k in range(NT):
        if kick[k] > 0 and t - last_fire > 0.12 and (aim is None or MOVES[aim[0]][0] != k):
            tilt_goal[k] = 0.0
    tilt[:] += (tilt_goal - tilt) * min(1.0, dt / 0.06)
    kick[:] *= math.exp(-dt / 0.12)
    rest_positions()
    for bid in range(NB):
        st = bstate[bid]
        if st == "fly" or st == "fountain":
            bvel[bid, 1] += G * dt
            bpos[bid] += bvel[bid] * dt
            b = btgt[bid]
            if bvel[bid, 1] > 0 and bpos[bid, 1] > MOUTH - R and abs(bpos[bid, 0] - TX[b]) < HW + R * 0.6:
                bstate[bid] = "drop" if st == "fly" else "fdrop"
        if bstate[bid] in ("drop", "fdrop"):
            b = btgt[bid]
            if bstate[bid] == "drop":
                bvel[bid, 1] += G * dt
                bpos[bid] += bvel[bid] * dt
            else:
                bvel[bid, 1] += G * dt
                bpos[bid] += bvel[bid] * dt
            lo, hi = TX[b] - (HW - R), TX[b] + (HW - R)
            if bpos[bid, 0] < lo:
                bpos[bid, 0] = lo
                if bvel[bid, 0] < -60:
                    song.note(t, float((TX[b] - 540) / 470), vel=0.35)
                bvel[bid, 0] = abs(bvel[bid, 0]) * 0.35
            if bpos[bid, 0] > hi:
                bpos[bid, 0] = hi
                if bvel[bid, 0] > 60:
                    song.note(t, float((TX[b] - 540) / 470), vel=0.35)
                bvel[bid, 0] = -abs(bvel[bid, 0]) * 0.35
            ys = slot_y(bslot[bid])
            if bpos[bid, 1] >= ys and bvel[bid, 1] > 0:
                bpos[bid, 1] = ys
                vn = bvel[bid, 1]
                if vn > 140:
                    song.note(t, float((TX[b] - 540) / 470), vel=min(1.0, 0.35 + vn / 1600))
                    events.append((t, "land", (b, bid, vn)))
                bvel[bid, 1] = -vn * float(os.environ.get("REST", "0.30"))
                bvel[bid, 0] *= 0.6
                if vn < 240:
                    if bstate[bid] == "drop":
                        settle(bid, b)
                        busy_until[b] = t + 0.05
                    else:
                        bstate[bid] = "rest"; bvel[bid] = 0
                        tubes[b].append(bid)
    if all_sorted_t is None and mi >= NM_ and all(bstate[x] == "rest" for x in range(NB)) and sum(1 for k in range(NT) if sorted_t[k] is not None) == NC:
        all_sorted_t = t
        payoff_pending = song.next_bar(t + 0.15)


FOUNT = []


def do_payoff():
    """every tube fires its balls straight up, one after another (a fountain), and they fall back in"""
    global payoff_t
    payoff_t = t
    song.accent(t)
    for k in range(NT):
        tilt_goal[k] = 0.0
        ids = list(reversed(tubes[k]))
        for n, bid in enumerate(ids):
            FOUNT.append((t + n * 0.07 + abs(k - 4) * 0.02, k, bid))
    for _ in range(160):
        a = fx_rng.uniform(0, 2 * math.pi); rr = fx_rng.uniform(60, 700)
        sparks.append([540 + rr * math.cos(a), MOUTH - 200 + rr * math.sin(a) * 0.8, fx_rng.uniform(8, 22), t, COLS[int(fx_rng.integers(NC))]])
    events.append((t, "payoff", 0))


def fountain_step():
    for item in list(FOUNT):
        tf, k, bid = item
        if t >= tf:
            FOUNT.remove(item)
            tubes[k].remove(bid)
            n_in = sum(1 for x in range(NB) if btgt[x] == k and bstate[x] in ("fountain", "fdrop"))
            bstate[bid] = "fountain"
            btgt[bid] = k
            bslot[bid] = n_in
            hgt = 560 + 30 * (n_in)
            bvel[bid] = (0.0, -math.sqrt(2 * G * hgt))
            bpos[bid, 0] = TX[k]
            kick[k] = 1.0
            if n_in == 0:
                song.sfx(t, "whoosh", float((TX[k] - 540) / 470), 0.45)


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
refl = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, 420)
rctx = cairo.Context(refl)
first = None
spr = neon.SkinSprites(COLS, int(R), skin="orb")
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.06, 0.25)) for _ in range(260)]


def tube_path(k, inset=0.0):
    """open-top test tube outline (in tilted coordinates)"""
    hw = HW + 4 - inset
    pts = [(TX[k] - hw, MOUTH - 6)]
    pts.append((TX[k] - hw, FLOOR - hw))
    for m in range(1, 16):
        a = math.pi - m * math.pi / 16
        pts.append((TX[k] + hw * math.cos(a), FLOOR - hw + hw * math.sin(a)))
    pts.append((TX[k] + hw, FLOOR - hw))
    pts.append((TX[k] + hw, MOUTH - 6))
    return [tube_xy(k, x, y) for x, y in pts]


def stroke_glow(pts, rgb, alpha=1.0, width=4.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(30, 0.05), (16, 0.10), (8, 0.24)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 4)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.92 * alpha); ctx.set_line_width(width)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def tube_colour(k):
    if sorted_t[k] is None:
        return GLASS, 0.0
    c = COLS[bcol[tubes[k][0]]] if tubes[k] else COLS[sorted_colour[k]]
    u = min(1.0, (t - sorted_t[k]) / 0.35)
    return neon.mix(GLASS, c, 0.85 * u), u


sorted_colour = [0] * NT


def draw():
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    ns = sum(1 for k in range(NT) if sorted_t[k] is not None)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.85, 0.85, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    # warm glow rising behind the shelf with the progress
    gc = neon.mix((0.35, 0.45, 1.0), (1.0, 0.55, 0.85), pr)
    rg = cairo.RadialGradient(540, MOUTH + 120, 0, 540, MOUTH + 120, 1050)
    ga = 0.05 + 0.12 * pr + 0.02 * math.sin(t * 2)
    if payoff_t is not None:
        ga = 0.22 * math.exp(-(t - payoff_t) * 0.8) + 0.08
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.set_source(rg); ctx.paint()
    ctx.restore()
    shake = 0.0
    if payoff_t is not None:
        shake = 9 * math.exp(-(t - payoff_t) * 5)
    ctx.save()
    if shake > 0.3:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    # shelf
    sy = PIV + 8
    stroke_glow([(TX[0] - 80, sy), (TX[-1] + 80, sy)], neon.mix(GLASS, gc, 0.4), 0.9, 5.0)
    # arcs: trails of flying balls
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for bid in range(NB):
        tr = btrail[bid]
        if len(tr) < 3:
            continue
        n = len(tr)
        for k in range(1, n):
            a = (k / n) ** 1.5
            ctx.set_source_rgba(*COLS[bcol[bid]], 0.35 * a); ctx.set_line_width(R * 1.25 * a)
            ctx.move_to(*tr[k - 1]); ctx.line_to(*tr[k]); ctx.stroke()
    ctx.restore()
    # tubes: glass body, balls inside, then the glass rim on top
    for k in range(NT):
        col, u = tube_colour(k)
        body = tube_path(k, 4)
        ctx.save()
        ctx.move_to(*body[0])
        for q in body[1:]:
            ctx.line_to(*q)
        ctx.close_path()
        g = cairo.LinearGradient(*tube_xy(k, TX[k] - HW, 0), *tube_xy(k, TX[k] + HW, 0))
        g.add_color_stop_rgba(0, *col, 0.10 + 0.10 * u); g.add_color_stop_rgba(0.5, *col, 0.03 + 0.05 * u); g.add_color_stop_rgba(1, *col, 0.08 + 0.08 * u)
        ctx.set_source(g); ctx.fill(); ctx.restore()
        # base piston glow (fires the ball)
        if kick[k] > 0.02:
            bx, by = tube_xy(k, TX[k], FLOOR - 6)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            gg = cairo.RadialGradient(bx, by, 0, bx, by, 70)
            gg.add_color_stop_rgba(0, 1, 1, 1, 0.5 * kick[k]); gg.add_color_stop_rgba(1, *col, 0)
            ctx.set_source(gg); ctx.arc(bx, by, 70, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    pts, cis = [], []
    for k in range(NT):
        for bid in tubes[k]:
            pts.append(tuple(bpos[bid])); cis.append(bcol[bid])
    for bid in range(NB):
        if bstate[bid] != "rest":
            pts.append(tuple(bpos[bid])); cis.append(bcol[bid])
    spr.draw(ctx, pts, cis)
    for k in range(NT):
        col, u = tube_colour(k)
        stroke_glow(tube_path(k), col, 0.85 + 0.15 * u, 4.0, 1.0 + 1.2 * u)
        if sorted_t[k] is not None:
            # cap ring at the mouth + pulse when it just got sorted
            age = t - sorted_t[k]
            a = tube_xy(k, TX[k] - HW - 8, MOUTH - 8); b = tube_xy(k, TX[k] + HW + 8, MOUTH - 8)
            stroke_glow([a, b], neon.mix(col, (1, 1, 1), 0.3), min(1.0, age / 0.25), 6.0, 1.6)
            if age < 0.7:
                # the sorted tube flashes from the inside
                body = tube_path(k, 4)
                ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
                ctx.move_to(*body[0])
                for q in body[1:]:
                    ctx.line_to(*q)
                ctx.close_path()
                ctx.set_source_rgba(*neon.mix(col, (1, 1, 1), 0.5), 0.45 * (1 - age / 0.7) ** 2); ctx.fill(); ctx.restore()
    # sparkles
    lv = [s for s in sparks if t - s[3] < 0.7]
    sparks[:] = lv
    by = {}
    for x, y, sz, st_, c in lv:
        a = 1 - (t - st_) / 0.7
        by.setdefault((c, round(a, 1)), []).append((x, y, sz * (0.6 + a)))
    for (c, a), pts_ in by.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    # reflection of the tubes on the glossy floor under the shelf
    top = int(MOUTH - 40)
    hgt = int(PIV + 4 - top)
    rctx.set_operator(cairo.OPERATOR_SOURCE); rctx.set_source_rgba(0, 0, 0, 0); rctx.paint()
    rctx.set_operator(cairo.OPERATOR_OVER)
    rctx.save(); rctx.translate(0, hgt); rctx.scale(1, -1); rctx.translate(0, -top)
    rctx.set_source_surface(surf, 0, 0); rctx.rectangle(0, top, W, hgt); rctx.fill(); rctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(0, PIV + 18)
    mask = cairo.LinearGradient(0, 0, 0, 300)
    mask.add_color_stop_rgba(0, 0, 0, 0, 0.30); mask.add_color_stop_rgba(1, 0, 0, 0, 0.0)
    ctx.set_source_surface(refl, 0, 0); ctx.mask(mask)
    ctx.restore()
    # lamps on top: one per colour, lit when its tube is sorted
    ctx.save()
    x0b, x1b, y0b, y1b, rb = 170, 910, 76, 160, 42
    ctx.new_path()
    ctx.arc(x0b + rb, y0b + rb, rb, math.pi / 2, 3 * math.pi / 2); ctx.arc(x1b - rb, y0b + rb, rb, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(0.01, 0.008, 0.03, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(*GLASS, 0.25); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
    lit = {}
    for k in range(NT):
        if sorted_t[k] is not None and tubes[k] or (sorted_t[k] is not None):
            lit[sorted_colour[k]] = sorted_t[k]
    for c in range(NC):
        x = 540 + (c - 3) * 100
        y = 118.0
        on = c in lit
        u = min(1.0, (t - lit[c]) / 0.3) if on else 0.0
        cc = COLS[c]
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(x, y, 0, x, y, 44)
        g.add_color_stop_rgba(0, *cc, 0.08 + 0.45 * u); g.add_color_stop_rgba(1, *cc, 0)
        ctx.set_source(g); ctx.arc(x, y, 44, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save()
        ctx.set_source_rgba(*cc, 0.22 + 0.78 * u); ctx.arc(x, y, 17, 0, 2 * math.pi); ctx.fill()
        if not on:
            ctx.set_source_rgba(0.02, 0.02, 0.05, 0.55); ctx.arc(x, y, 13, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.15 + 0.55 * u); ctx.arc(x - 5, y - 6, 5, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # live counter: shots fired
    if payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(100)
        txt = str(moves_done)
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1810)
        ctx.text_path(txt)
        cc = neon.mix(gc, (1, 1, 1), 0.5)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        age = t - payoff_t
        fa = max(0.0, 0.45 - age * 2.5)
        if fa > 0:
            ctx.set_source_rgba(1, 0.97, 1.0, fa); ctx.paint()
        if age < 1.4:
            a = 1 - age / 1.4
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(1.0, 0.85, 0.95, 0.75 * a); ctx.set_line_width(4 + 18 * a)
            ctx.new_path(); ctx.arc(540, MOUTH + 100, 60 + 1700 * age, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.3)) / 1.3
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
rest_positions()
while True:
    for _ in range(SUB):
        physics_step(dt)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        if payoff_t is not None:
            fountain_step()
        t += dt
    moves_done = sum(1 for e in events if e[1] == "fire")
    for k in range(NT):
        if sorted_t[k] is not None and tubes[k]:
            sorted_colour[k] = bcol[tubes[k][0]]
    for bid in range(NB):
        if bstate[bid] != "rest":
            btrail[bid].append(tuple(bpos[bid]))
            if len(btrail[bid]) > 14:
                btrail[bid].pop(0)
        elif btrail[bid]:
            btrail[bid].pop(0)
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
    if t > 80:
        break

if ff:
    ff.stdin.close(); ff.wait()
st_times = sorted(round(x, 1) for x in sorted_t if x is not None)
print("seed", SEED, "moves", NM_, "sorted at", st_times, "all sorted", all_sorted_t and round(all_sorted_t, 2),
      "payoff", payoff_t and round(payoff_t, 2), "duration", round(t, 2), "shots", moves_done)
print("music", song.recipe_str())
if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
