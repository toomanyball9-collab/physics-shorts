"""2026-12-10 18:00 — balance-tower (NEW family): "Sticky Tower"
A narrow glass pedestal with a glowing glue pad on top. A nozzle on a rail drops a neon ball on every beat
(1 -> 2 -> 3 -> 4 per beat, switching on bar lines; sunset colour strata every 4 bars). Rule: every ball STICKS
where it first touches the tower (glue bonds drawn between touching balls), so the tower grows into a lopsided
coral of branches and overhangs. The nozzle swings over the tower and swings wider as the tower gets wider.
Gauge: the tower's centre of mass (glowing crosshair + plumb line) and its shadow marker on a neon bar across the
pad; the pad edges redden as the marker nears them. Physics: a rigid body tips over once its centre of mass leaves
its base. When the marker passes an edge the nozzle shuts, the glue at the far edge strains (red, shaking) and on the
bar the glue tears: the tower pivots over that edge (real rigid-body rotation, I*alpha = M*g*d), falls like a tree,
and the impact on the plinth breaks every bond — the balls scatter over the plinth and off its edges.
Sound: ball sticking to the tower / landing on the plinth = music (song.note); misses rolling off = nothing;
glue tearing = shatter + accent (on the bar); impact = thump + shatter; scattered balls = light ticks.

usage: python3 concepts/2026-12-10_pm_sticky_tower.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 4
G = 1900.0
R = float(os.environ.get('BR', '11'))
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
TAIL = 3.6
P = {k: float(os.environ.get(k, v)) for k, v in dict(PW="72", AMP0="90", AMPK="1.0", JIT="5", T1="3.7", T2="1.9",
                                                     KICK="0.08", NSP="320", TRACK="1", AMPMAX="190").items()}
# random_song(2026121086, avoid=all posted recipes + tomorrow 08:00 dreamwave 86 B lydian glass)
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
    ('tropical', 'E', 'major', 'steeldrum'), ('citypop', 'D#', 'major', 'glass'), ('celtic', 'B', 'mixolydian', 'flute'),
    ('ambient', 'C', 'lydian', 'bell'), ('chiptune', 'A', 'mixolydian', 'square'), ('dreamwave', 'B', 'lydian', 'glass')]]
song = music.random_song(int(os.environ.get("MBASE", "2026121086")), avoid=RECENT)
assert song.genre == "waltz" and song.bpm == 105, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len
# sunset strata (4 bars each): magenta -> rose -> coral -> orange -> amber -> gold -> pale gold, then back to rose
COLS = [(0.95, 0.30, 0.85), (1.0, 0.35, 0.60), (1.0, 0.45, 0.42), (1.0, 0.58, 0.28), (1.0, 0.72, 0.25),
        (1.0, 0.86, 0.32), (1.0, 0.95, 0.60)]
PAL = {"bg": ((0.035, 0.012, 0.06), (0.008, 0.002, 0.02)), "ring": (0.5, 0.75, 1.0), "balls": COLS, "accent": (1, 0.9, 0.7)}
GLASS = (0.55, 0.80, 1.0)
GLUE = (0.65, 1.0, 0.85)
DANGER = (1.0, 0.25, 0.22)
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- scene ----------------
PADY = float(os.environ.get('PADY', '1400'))
PADX0, PADX1 = 540 - P["PW"], 540 + P["PW"]
PED_BOT = 1735.0                     # plinth surface under the pedestal
PL0, PL1 = 60.0, 1020.0              # floor between the two glass side walls (slopes slightly down to the walls)
WALL_TOP = 330.0
NOZ_Y = 150.0


def plinth_y(x):
    return PED_BOT + 0.045 * abs(x - 540)


# ---------------- state ----------------
stuck = []          # [x, y, colour]
bonds = []          # (i, j)
grid = {}


def cell(x, y):
    return (int(x // (2 * R)), int(y // (2 * R)))


def add_stuck(x, y, c):
    i = len(stuck)
    stuck.append([x, y, c])
    cx, cy = cell(x, y)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid.get((cx + dx, cy + dy), []):
                if math.hypot(stuck[j][0] - x, stuck[j][1] - y) < 2 * R + 1.5:
                    bonds.append((j, i))
    grid.setdefault((cx, cy), []).append(i)
    return i


# pre-glued seed: a small pyramid on the pad (so frame 1 shows the tower)
for row, n in enumerate([4, 3, 2]):
    for k in range(n):
        add_stuck(540 + (k - (n - 1) / 2) * 2 * R, PADY - R - row * math.sqrt(3) * R, 0)
N_SEED = len(stuck)

falling = []        # dict(x, y, vx, vy, c)
loose = []          # missed balls rolling on the plinth / falling into the void
t = 0.0
events, sparks, build_keys = [], [], []
next_drop = 0.25
drops = 0
cross_t = None
tip_t = None        # glue tears (on the bar)
side = 0
theta, omega = 0.0, 0.0
pivot = None
base_pos = None
broken_t = None
free_p = free_v = free_c = None
payoff_t = None
noz_x, noz_v = 540.0, 0.0
nozzle_open = True
com_hist = []
impact_done = False


RB1, RB2 = float(os.environ.get('RB1', '8')), float(os.environ.get('RB2', '18'))


def rate(tt):
    b = tt / BAR
    return 1 if b < RB1 else 2 if b < RB2 else 3


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(COLS)


def tower_halfwidth():
    if len(stuck) < 2:
        return P["PW"]
    xs = np.array([s[0] for s in stuck])
    return float(np.percentile(np.abs(xs - 540), 92)) + R


def com():
    a = np.array([[s[0], s[1]] for s in stuck])
    return a.mean(axis=0)


def peak_x():
    """x of the highest glued ball (the nozzle hunts the peak of the tower)"""
    k = min(range(len(stuck)), key=lambda i: stuck[i][1])
    return stuck[k][0]


def nozzle_target(tt):
    A = min(P["AMPMAX"], P["AMP0"] + P["AMPK"] * tower_halfwidth())
    c0 = peak_x() if P['TRACK'] > 0 else 540.0
    return c0 + A * (0.62 * math.sin(2 * math.pi * tt / P["T1"]) + 0.38 * math.sin(2 * math.pi * tt / P["T2"] + 1.3))


def try_stick(b):
    """falling ball b touches the tower or the pad -> glue it there"""
    x, y = b["x"], b["y"]
    cx, cy = cell(x, y)
    best = None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for j in grid.get((cx + dx, cy + dy), []):
                d = math.hypot(x - stuck[j][0], y - stuck[j][1])
                if d < 2 * R and (best is None or d < best[0]):
                    best = (d, j)
    if best is not None:
        d, j = best
        nx, ny = (x - stuck[j][0]) / (d + 1e-9), (y - stuck[j][1]) / (d + 1e-9)
        return stuck[j][0] + nx * 2 * R, stuck[j][1] + ny * 2 * R
    if PADX0 - R * 0.3 <= x <= PADX1 + R * 0.3 and y + R >= PADY and y < PADY + 4:
        return x, PADY - R
    return None


def step_build(dt):
    global next_drop, drops, cross_t, nozzle_open, tip_t
    if nozzle_open and t >= next_drop:
        drops += 1
        falling.append(dict(x=noz_x + rng.normal(0, P["JIT"]), y=NOZ_Y + 30, vx=noz_v * 0.15, vy=60.0, c=colour_at(t)))
        next_drop += BEAT / rate(next_drop)
    keep = []
    for b in falling:
        b["vy"] += G * dt
        b["x"] += b["vx"] * dt; b["y"] += b["vy"] * dt
        pos = try_stick(b)
        if pos is not None:
            i = add_stuck(pos[0], pos[1], b["c"])
            song.note(t, float((pos[0] - 540) / 470), vel=0.75)
            events.append((t, "stick", i))
            for _ in range(5):
                sparks.append([pos[0] + fx_rng.normal(0, 8), pos[1] + fx_rng.normal(0, 8), fx_rng.uniform(4, 9), t, GLUE])
            continue
        # glass pedestal sides are slippery: bounce off
        if PADY < b["y"] < PED_BOT and PADX0 - R < b["x"] < PADX1 + R:
            if b["x"] < 540:
                b["x"] = PADX0 - R; b["vx"] = -abs(b["vx"]) * 0.5 - 30
            else:
                b["x"] = PADX1 + R; b["vx"] = abs(b["vx"]) * 0.5 + 30
        if b["y"] > PADY + 10:
            loose.append(b)
            continue
        keep.append(b)
    falling[:] = keep
    step_loose(dt)
    # centre of mass vs the edges of the pad
    if cross_t is None:
        cx, cy = com()
        if cx < PADX0 or cx > PADX1:
            cross_t = t
            nozzle_open = False
            tip_t = song.next_bar(t + 0.4)
            events.append((t, "cross", 0))


def step_loose(dt):
    keep = []
    for b in loose:
        b["vy"] += G * dt
        b["x"] += b["vx"] * dt; b["y"] += b["vy"] * dt
        if PADY < b["y"] < PED_BOT and PADX0 - R < b["x"] < PADX1 + R:
            if b["x"] < 540:
                b["x"] = PADX0 - R; b["vx"] = -abs(b["vx"]) * 0.5 - 30
            else:
                b["x"] = PADX1 + R; b["vx"] = abs(b["vx"]) * 0.5 + 30
        if PL0 < b["x"] < PL1:
            py = plinth_y(b["x"])
            if b["y"] + R > py and b["y"] < py + 20:
                b["y"] = py - R
                if b["vy"] > 0:
                    if b["vy"] > 380 and not b.get("landed"):
                        b["landed"] = True
                        song.note(t, float((b["x"] - 540) / 470), vel=0.5)
                    b["vy"] = -b["vy"] * 0.3
                b["vx"] += (40 if b["x"] > 540 else -40) * dt * 20
                b["vx"] *= 0.995
        if b["x"] < PL0 + R:
            b["x"] = PL0 + R; b["vx"] = abs(b["vx"]) * 0.3
        if b["x"] > PL1 - R:
            b["x"] = PL1 - R; b["vx"] = -abs(b["vx"]) * 0.3
        if b["y"] < 2300:
            keep.append(b)
    loose[:] = keep
    # missed balls bump into each other (so they pile up instead of overlapping)
    if len(loose) > 1:
        lp = np.array([[b["x"], b["y"]] for b in loose])
        for a, c in cKDTree(lp).query_pairs(2 * R):
            ba, bc = loose[a], loose[c]
            dx, dy = bc["x"] - ba["x"], bc["y"] - ba["y"]
            d = math.hypot(dx, dy) + 1e-9
            nx, ny = dx / d, dy / d
            o = (2 * R - d) * 0.5
            ba["x"] -= nx * o; ba["y"] -= ny * o; bc["x"] += nx * o; bc["y"] += ny * o
            rv = (bc["vx"] - ba["vx"]) * nx + (bc["vy"] - ba["vy"]) * ny
            if rv < 0:
                ba["vx"] += 0.6 * rv * nx; ba["vy"] += 0.6 * rv * ny
                bc["vx"] -= 0.6 * rv * nx; bc["vy"] -= 0.6 * rv * ny


def start_tip():
    global pivot, base_pos, side, omega
    cx, cy = com()
    side = 1 if cx > 540 else -1
    pivot = np.array([PADX1 if side > 0 else PADX0, PADY])
    base_pos = np.array([[s[0], s[1]] for s in stuck]) - pivot
    omega = side * P["KICK"]
    song.accent(t)
    song.sfx(t, "shatter", float(side * 0.3), 0.55)
    events.append((t, "tip", side))
    for _ in range(40):
        sparks.append([pivot[0] - side * fx_rng.uniform(0, 2 * P["PW"]), PADY + fx_rng.normal(0, 4), fx_rng.uniform(6, 14), t, DANGER])


def rot(th):
    c, s = math.cos(th), math.sin(th)
    rel = np.column_stack([base_pos[:, 0] * c - base_pos[:, 1] * s, base_pos[:, 0] * s + base_pos[:, 1] * c])
    return rel


def step_tip(dt):
    global theta, omega, broken_t, free_p, free_v, free_c
    rel = rot(theta)
    I = float((rel ** 2).sum()) + len(rel) * 0.4 * R * R
    alpha = G * float(rel[:, 0].sum()) / I
    omega += alpha * dt
    theta += omega * dt
    rel = rot(theta)
    pos = rel + pivot
    hit = False
    for (x, y) in pos:
        if (PL0 < x < PL1 and y + R > plinth_y(x)) or y > PED_BOT + 120 or x < PL0 + R or x > PL1 - R:
            hit = True
            break
        # falling back across the pedestal side (left of a right pivot)
        if side > 0 and x < PADX1 - R and y > PADY:
            hit = True; break
        if side < 0 and x > PADX0 + R and y > PADY:
            hit = True; break
    if hit or abs(theta) > 1.7:
        broken_t = t
        free_p = pos.copy()
        free_v = np.column_stack([-omega * rel[:, 1], omega * rel[:, 0]])
        free_c = np.array([s[2] for s in stuck])
        # the missed balls lying around join the scatter
        if loose:
            free_p = np.vstack([free_p, [[b["x"], b["y"]] for b in loose]])
            free_v = np.vstack([free_v, [[b["vx"], b["vy"]] for b in loose]])
            free_c = np.concatenate([free_c, [b["c"] for b in loose]])
            loose.clear()
        song.sfx(t, "thump", float(side * 0.4), 1.0)
        song.sfx(t, "shatter", float(side * 0.4), 0.9)
        events.append((t, "impact", 0))
        imp = pos[np.argmax(pos[:, 1])]
        for _ in range(120):
            sparks.append([imp[0] + fx_rng.normal(0, 90), imp[1] + fx_rng.normal(0, 30), fx_rng.uniform(8, 20), t,
                           COLS[int(fx_rng.integers(len(COLS)))]])
    else:
        for k, s in enumerate(stuck):
            s[0], s[1] = pos[k]


tick_cool = 0.0


def step_free(dt):
    global tick_cool
    free_v[:, 1] += G * dt
    free_p[:] += free_v * dt
    for _ in range(2):
        tree = cKDTree(free_p)
        pairs = tree.query_pairs(2 * R, output_type="ndarray")
        if len(pairs):
            a, b = pairs[:, 0], pairs[:, 1]
            d = free_p[b] - free_p[a]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-9
            n = d / dist[:, None]
            over = (2 * R - dist)[:, None] * 0.5
            np.add.at(free_p, a, -n * over); np.add.at(free_p, b, n * over)
            rv = np.einsum("ij,ij->i", free_v[b] - free_v[a], n)
            m = rv < 0
            imp = (0.6 * rv[m])[:, None] * n[m]
            np.add.at(free_v, a[m], imp); np.add.at(free_v, b[m], -imp)
            if m.sum() and t > tick_cool and -rv[m].min() > 300:
                tick_cool = t + 0.07
                song.sfx(t, "tick", 0.0, 0.18)
    lw = free_p[:, 0] < PL0 + R
    free_p[lw, 0] = PL0 + R; free_v[lw, 0] = np.abs(free_v[lw, 0]) * 0.3
    rw = free_p[:, 0] > PL1 - R
    free_p[rw, 0] = PL1 - R; free_v[rw, 0] = -np.abs(free_v[rw, 0]) * 0.3
    on = (free_p[:, 0] > PL0) & (free_p[:, 0] < PL1)
    py = PED_BOT + 0.045 * np.abs(free_p[:, 0] - 540)
    hitp = on & (free_p[:, 1] + R > py) & (free_p[:, 1] < py + 30)
    free_p[hitp, 1] = py[hitp] - R
    vneg = hitp & (free_v[:, 1] > 0)
    free_v[vneg, 1] *= -0.25
    free_v[hitp, 0] *= 0.985
    free_v[hitp, 0] += np.sign(free_p[hitp, 0] - 540) * 300 * dt
    # pedestal block (pad top + sides)
    inped = (free_p[:, 0] > PADX0 - R) & (free_p[:, 0] < PADX1 + R) & (free_p[:, 1] > PADY - R) & (free_p[:, 1] < PED_BOT)
    if inped.any():
        idx = np.where(inped)[0]
        for i in idx:
            x, y = free_p[i]
            dl, dr, dt_ = x - (PADX0 - R), (PADX1 + R) - x, y - (PADY - R)
            mn = min(dl, dr, dt_)
            if mn == dt_:
                free_p[i, 1] = PADY - R; free_v[i, 1] = min(0, free_v[i, 1]) * -0.2
            elif mn == dl:
                free_p[i, 0] = PADX0 - R; free_v[i, 0] = -abs(free_v[i, 0]) * 0.4
            else:
                free_p[i, 0] = PADX1 + R; free_v[i, 0] = abs(free_v[i, 0]) * 0.4


def physics_step(dt):
    global payoff_t
    if broken_t is not None:
        step_free(dt)
        step_loose(dt)
    elif tip_t is not None and t >= tip_t:
        if pivot is None:
            start_tip()
            payoff_t = t
        step_tip(dt)
        step_loose(dt)
    else:
        step_build(dt)


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
spr = neon.SkinSprites(COLS, int(R), skin="orb")


def tube(pts, rgb, alpha=1.0, width=4.0, close=False):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(32, 0.05), (17, 0.10), (8, 0.26)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha)); ctx.set_line_width(w * width / 4)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        if close:
            ctx.close_path()
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.92 * alpha); ctx.set_line_width(width)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    if close:
        ctx.close_path()
    ctx.stroke(); ctx.restore()


def gauge_value():
    if not stuck:
        return 0.0
    cx, _ = com()
    return (cx - 540) / P["PW"]


def draw():
    global first
    neon.background(ctx, W, H, PAL)
    gv = gauge_value() if broken_t is None else 0.0
    lean = min(1.0, abs(gv))
    strain = 0.0
    if cross_t is not None and pivot is None:
        strain = min(1.0, (t - cross_t) / max(0.3, tip_t - cross_t))
    # ambient glow grows with the tower and reddens with the lean
    hgt = 0.0
    if stuck:
        hgt = (PADY - min(s[1] for s in stuck)) / 700
    gc = neon.mix((0.6, 0.35, 0.9), DANGER, lean ** 3)
    rg = cairo.RadialGradient(540, 950, 0, 540, 950, 1000)
    ga = 0.05 + 0.08 * min(1, hgt) + 0.05 * lean ** 3
    if payoff_t is not None:
        ga = 0.06 + 0.16 * math.exp(-(t - payoff_t) * 0.9)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    shake = 0.0
    if strain > 0:
        shake = 2 + 4 * strain
    if broken_t is not None:
        shake = max(shake, 14 * math.exp(-(t - broken_t) * 6))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    # plinth
    tube([(PL0, WALL_TOP), (PL0, plinth_y(PL0)), (540, PED_BOT), (PL1, plinth_y(PL1)), (PL1, WALL_TOP)], (0.55, 0.45, 1.0), 0.9, 5.0)
    # glass pedestal
    ctx.save()
    g = cairo.LinearGradient(PADX0, 0, PADX1, 0)
    g.add_color_stop_rgba(0, *GLASS, 0.10); g.add_color_stop_rgba(0.5, *GLASS, 0.03); g.add_color_stop_rgba(1, *GLASS, 0.10)
    ctx.rectangle(PADX0, PADY, PADX1 - PADX0, PED_BOT - PADY); ctx.set_source(g); ctx.fill(); ctx.restore()
    tube([(PADX0, PED_BOT), (PADX0, PADY + 8)], GLASS, 0.8, 3.5)
    tube([(PADX1, PED_BOT), (PADX1, PADY + 8)], GLASS, 0.8, 3.5)
    # glue pad (edges heat up as the centre of mass nears them; the far edge strains red before it tears)
    ecL = neon.mix(GLUE, DANGER, float(np.clip(-gv, 0, 1)) ** 2)
    ecR = neon.mix(GLUE, DANGER, float(np.clip(gv, 0, 1)) ** 2)
    if pivot is None:
        n = 16
        for k in range(n):
            u0, u1 = k / n, (k + 1) / n
            c = neon.mix(ecL, ecR, (u0 + u1) / 2)
            if strain > 0:
                far = (1 - (u0 + u1) / 2) if gv > 0 else (u0 + u1) / 2
                c = neon.mix(c, DANGER, strain * far)
            tube([(PADX0 + (PADX1 - PADX0) * u0, PADY), (PADX0 + (PADX1 - PADX0) * u1, PADY)], c,
                 1.0 + 0.6 * strain * (0.5 + 0.5 * math.sin(t * 30)), 6.0)
    else:
        tube([(PADX0, PADY), (PADX1, PADY)], GLASS, 0.7, 4.0)
    # balance bar under the pad: centre-of-mass marker
    if broken_t is None:
        by = PADY + 34
        tube([(PADX0, by), (PADX1, by)], neon.mix(GLASS, DANGER, lean ** 2), 0.55, 2.5)
        for xe in (PADX0, PADX1):
            tube([(xe, by - 9), (xe, by + 9)], neon.mix(GLASS, DANGER, lean ** 2), 0.8, 3.0)
        if pivot is None and stuck:
            cx, cy = com()
            mx = float(np.clip(cx, PADX0 - 30, PADX1 + 30))
            mc = neon.mix((1, 1, 1), DANGER, lean ** 1.5)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            gg = cairo.RadialGradient(mx, by, 0, mx, by, 26)
            gg.add_color_stop_rgba(0, *mc, 0.8); gg.add_color_stop_rgba(1, *mc, 0)
            ctx.set_source(gg); ctx.arc(mx, by, 26, 0, 2 * math.pi); ctx.fill(); ctx.restore()
            ctx.save(); ctx.set_source_rgba(*neon.mix(mc, (1, 1, 1), 0.5), 1); ctx.arc(mx, by, 6, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # nozzle on its rail
    tube([(150, NOZ_Y - 40), (930, NOZ_Y - 40)], (0.5, 0.5, 0.9), 0.35, 2.5)
    nc = COLS[colour_at(t)] if nozzle_open else (0.4, 0.4, 0.5)
    tube([(noz_x - 22, NOZ_Y - 40), (noz_x - 10, NOZ_Y + 12), (noz_x + 10, NOZ_Y + 12), (noz_x + 22, NOZ_Y - 40)], nc, 0.9, 3.5)
    if nozzle_open:
        ph = ((t - (next_drop - BEAT / rate(next_drop))) / (BEAT / rate(next_drop)))
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        gg = cairo.RadialGradient(noz_x, NOZ_Y + 14, 0, noz_x, NOZ_Y + 14, 30)
        gg.add_color_stop_rgba(0, *nc, 0.25 + 0.35 * max(0.0, 1 - ph * 3)); gg.add_color_stop_rgba(1, *nc, 0)
        ctx.set_source(gg); ctx.arc(noz_x, NOZ_Y + 14, 30, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # glue bonds
    if broken_t is None and bonds:
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        bc = neon.mix(GLUE, DANGER, 0.6 * strain)
        ctx.set_source_rgba(*bc, 0.16 + 0.15 * strain); ctx.set_line_width(7)
        for i, j in bonds:
            ctx.move_to(stuck[i][0], stuck[i][1]); ctx.line_to(stuck[j][0], stuck[j][1])
        ctx.stroke()
        ctx.set_source_rgba(*neon.mix(bc, (1, 1, 1), 0.5), 0.35); ctx.set_line_width(1.6)
        for i, j in bonds:
            ctx.move_to(stuck[i][0], stuck[i][1]); ctx.line_to(stuck[j][0], stuck[j][1])
        ctx.stroke(); ctx.restore()
    # balls
    pts, cis = [], []
    if broken_t is None:
        for s in stuck:
            pts.append((s[0], s[1])); cis.append(s[2])
    else:
        for k in range(len(free_p)):
            if free_p[k, 1] < H + 40:
                pts.append((free_p[k, 0], free_p[k, 1])); cis.append(int(free_c[k]))
    for b in falling + loose:
        if b["y"] < H + 40:
            pts.append((b["x"], b["y"])); cis.append(b["c"])
    spr.draw(ctx, pts, cis)
    # stick flashes
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for et, kind, data in events[-30:]:
        if kind == "stick" and t - et < 0.25 and broken_t is None:
            a = 1 - (t - et) / 0.25
            x, y = stuck[data][0], stuck[data][1]
            gg = cairo.RadialGradient(x, y, 0, x, y, 34)
            gg.add_color_stop_rgba(0, *GLUE, 0.45 * a); gg.add_color_stop_rgba(1, *GLUE, 0)
            ctx.set_source(gg); ctx.arc(x, y, 34, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    # centre of mass crosshair + plumb line
    if pivot is None and broken_t is None and stuck:
        cx, cy = com()
        mc = neon.mix((1, 1, 1), DANGER, lean ** 1.5)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*mc, 0.35); ctx.set_line_width(2); ctx.set_dash([7, 9], (t * 30) % 16)
        ctx.move_to(cx, cy + 14); ctx.line_to(cx, PADY + 26); ctx.stroke(); ctx.set_dash([])
        for w, a in [(10, 0.15), (4, 0.5), (2, 1.0)]:
            ctx.set_source_rgba(*mc, a); ctx.set_line_width(w)
            ctx.new_path(); ctx.arc(cx, cy, 11, 0, 2 * math.pi); ctx.stroke()
            ctx.move_to(cx - 18, cy); ctx.line_to(cx + 18, cy); ctx.move_to(cx, cy - 18); ctx.line_to(cx, cy + 18); ctx.stroke()
        ctx.restore()
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by_ = {}
    for x, y, sz, st_, c in lv:
        a = 1 - (t - st_) / 0.6
        by_.setdefault((c, round(a, 1)), []).append((x, y, sz * (0.6 + a)))
    for (c, a), pts_ in by_.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    # live counter: balls glued into the tower
    if payoff_t is None or t - payoff_t < 0.4:
        n = len(stuck)
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(104)
        txt = str(n)
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1825)
        ctx.text_path(txt)
        cc = neon.mix(COLS[colour_at(min(t, cross_t or t))], (1, 1, 1), 0.45)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if broken_t is not None:
        age = t - broken_t
        fa = max(0.0, 0.25 - age * 1.4)
        if fa > 0:
            ctx.set_source_rgba(1, 0.92, 0.85, fa); ctx.paint()
        if age < 1.2:
            imp = free_p[np.argmax(free_p[:, 1])] if len(free_p) else (540, PED_BOT)
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(1, 0.7, 0.4, 0.7 * (1 - age / 1.2)); ctx.set_line_width(4 + 16 * (1 - age / 1.2))
            ctx.new_path(); ctx.arc(imp[0], imp[1], 30 + 1500 * age, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = broken_t + TAIL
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
    nt = nozzle_target(t)
    step_ = float(np.clip(nt - noz_x, -P["NSP"] / FPS, P["NSP"] / FPS))      # the nozzle glides at a limited speed
    noz_v = noz_v * 0.7 + step_ * FPS * 0.3
    noz_x += step_
    for _ in range(SUB):
        physics_step(dt)
        t += dt
    if frame % 15 == 0:
        gvv = abs(gauge_value()) if broken_t is None else 1.0
        prog = min(1.0, 0.15 + 0.5 * min(1.0, t / 55) + 0.35 * min(1.0, gvv) ** 2)
        if payoff_t is not None:
            prog = 1.0
        build_keys.append((t, prog))
        if broken_t is None and pivot is None:
            com_hist.append((round(t, 1), round(gauge_value(), 2)))
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if not SIM_ONLY:
        draw(); surf.flush()
        if first is None:
            first = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(first); c2.set_source_surface(surf, 0, 0); c2.paint()
        ff.stdin.write(bytes(surf.get_data()))
    frame += 1
    if broken_t is not None and t >= broken_t + TAIL:
        break
    if SIM_ONLY and "FULL" not in os.environ and cross_t is not None and not PREVIEW:
        break
    if t > 80:
        break

if ff:
    ff.stdin.close(); ff.wait()
gmax = max((abs(g) for _, g in com_hist), default=0)
print("seed", SEED, "cross", cross_t and round(cross_t, 2), "tip", tip_t and round(tip_t, 2), "impact",
      broken_t and round(broken_t, 2), "duration", round(t, 2), "stuck", len(stuck), "drops", drops, "side", side, "top", int(min(s_[1] for s_ in stuck)))
print("gauge every 5 s", [g for tt_, g in com_hist if abs(tt_ % 5) < 0.06])
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
