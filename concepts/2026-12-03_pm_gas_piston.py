"""2026-12-03 18:00 — NEW family "pressure": "Gas Piston"
A tall neon glass cylinder with a heavy free PISTON resting on a gas of neon balls (zero gravity for the balls,
elastic collisions, constant temperature = constant ball speed). Every ball that hits the piston's underside kicks
it up; the piston's weight pulls it down. An injector valve at the bottom shoots one more ball in on the beat
(1 -> 2 -> 3 -> 4 -> 6 per beat on bar lines; colour changes every 4 bars, so the colours mix like a real gas).
More balls = more hits = the piston floats higher (ideal gas: height ~ number of balls). A pressure gauge on the
side measures the real hits on the piston: it stays level while the piston can rise (constant pressure).
When the piston reaches the glass LID it can't rise any more: now every new ball raises the pressure, the gauge
needle climbs into the red, the lid glows red, pulses and shakes, and on the bar the lid shatters outward: the
piston is blasted out of the top and the gas sprays out through the open cylinder. Tail crossfades to the start.
Sound: balls hitting the glass walls = music (song.note); injector = pop; piston hitting the lid = thump;
lid shattering = shatter + accent.

usage: python3 concepts/2026-12-03_pm_gas_piston.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
BR = float(os.environ.get("BR", "12"))
SPEED = float(os.environ.get("SPEED", "520"))
GP = 1500.0                                         # gravity on the piston only
TAIL = 3.0
dt = 1.0 / (FPS * SUB)
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 3
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# picked with random_song(2026120360, avoid=all posted recipes + 12-03 am bossa) -> space 86 C minor glass
song = music.random_song(2026120360, avoid=[
    dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
        ("tropical", "A", "mixolydian", "pluck"), ("cinematic", "D#", "harmonic_minor", "bell"),
        ("waltz", "F#", "major", "harp"), ("jazzhop", "G#", "major", "ep"), ("synthwave", "C#", "dorian", "saw"),
        ("trance_lite", "C", "minor", "pluck"), ("bossa", "F", "dorian", "harp")]])
assert song.genre == "space" and song.bpm == 86, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

BCOLS = [(0.30, 1.0, 0.78), (0.28, 0.72, 1.0), (0.62, 0.48, 1.0), (0.95, 0.45, 0.90), (1.0, 0.62, 0.45),
         (1.0, 0.88, 0.40), (0.70, 1.0, 0.50)]
PAL = {"bg": ((0.0, 0.025, 0.06), (0.0, 0.0, 0.02)), "ring": (0.4, 0.9, 1.0), "balls": BCOLS, "accent": (1, 1, 1)}
GLASS = (0.45, 0.85, 1.0)
PIST = (0.80, 0.70, 1.0)
HOT = (1.0, 0.22, 0.25)
GAUGE = (0.55, 1.0, 0.75)

XL, XR = 270.0, 810.0           # inner walls of the cylinder
FLOOR = 1770.0
LID = 300.0                      # underside of the glass lid
THICK = 72.0                     # piston thickness (the heavy slab carries its weight inside)
MP = float(os.environ.get("MP", "9.7"))
N0 = int(os.environ.get("N0", "22"))
TIERS = [float(x) for x in os.environ.get("TIERS", "12,27,40,51").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "1,2,3,4,6").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
LIMIT = float(os.environ.get("LIMIT", "1.7"))       # pressure ratio at which the lid gives way
NOZ_Y = FLOOR - 40.0
TAU = 0.8                                            # thermostat time (walls keep the gas at constant temperature)

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0)
yp = FLOOR - 200.0              # piston underside
vp = 0.0
t = 0.0
heat = 0.0
press = 1.0                     # measured pressure / piston weight (EMA of impulses)
imp_acc = 0.0
on_lid = False
lid_t = None
full_t = None
payoff_pending = None
payoff_t = None
sparks, events, build_keys = [], [], []
next_drop = 0.0
drop_k = 0
inj_flash = 0.0
max_n = 0
frags = []
lid_flash = 0.0
tick_cool = -9.0


def per_beat(tt):
    b = int(tt / BAR)
    k = 0
    for tb in TIER_BARS:
        if b >= tb:
            k += 1
    return TIER_N[min(k, len(TIER_N) - 1)]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def ratio():
    """ideal-gas pressure / piston weight from N and the gas height (smooth version of the gauge)."""
    h = max(40.0, FLOOR - yp)
    return len(p) * SPEED ** 2 / (2 * h) / (MP * GP)


def progress():
    if payoff_t is not None:
        return 1.0
    hk = (FLOOR - yp) / (FLOOR - LID)
    pk = max(0.0, (press - 1.0) / (LIMIT - 1.0)) if on_lid else 0.0
    return float(np.clip(0.08 + 0.55 * hk + 0.25 * pk + 0.12 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))


def inject():
    global next_drop, drop_k, inj_flash
    while t >= next_drop and payoff_t is None and t < 75:
        a = rng.uniform(-0.55, 0.35)
        add_balls(np.array([[XL + BR + 3, NOZ_Y]]), np.array([[SPEED * math.cos(a), SPEED * math.sin(a)]]), [colour_at(next_drop)])
        drop_k += 1
        inj_flash = 1.0
        song.sfx(t, "pop", -0.45, 0.18)
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def step(dt):
    global p, v, yp, vp, imp_acc, on_lid, lid_t, max_n, tick_cool, lid_flash
    n = len(p)
    # piston
    if payoff_t is None:
        vp += GP * dt
        vp *= (1 - 0.6 * dt)
        yp += vp * dt
        if on_lid and ratio() >= 1.0:          # the gas pushes harder than the weight: pinned against the lid
            yp, vp = LID + THICK, 0.0
        elif yp - THICK <= LID:
            if not on_lid:
                on_lid = True
                if lid_t is None:
                    lid_t = t
                    events.append((t, "lid", n))
                if vp < -60:
                    song.sfx(t, "thump", 0.0, min(0.6, 0.2 + abs(vp) / 600))
                    lid_flash = 1.0
            yp = LID + THICK
            vp = max(0.0, vp)
        elif yp - THICK > LID + 3:
            on_lid = False
    else:
        vp -= 2600 * dt                     # blasted up and out by the escaping gas
        yp += vp * dt
    if not n:
        return
    p += v * dt
    # side walls + floor (elastic)
    hl = p[:, 0] < XL + BR
    hr = p[:, 0] > XR - BR
    hf = p[:, 1] > FLOOR - BR
    if True:
        v[hl, 0] = np.abs(v[hl, 0]); p[hl, 0] = XL + BR
        v[hr, 0] = -np.abs(v[hr, 0]); p[hr, 0] = XR - BR
    v[hf, 1] = -np.abs(v[hf, 1]); p[hf, 1] = FLOOR - BR
    wall = np.where(hl | hr)[0]
    for ii in wall:
        if t - note_cool[ii] > 0.5:
            note_cool[ii] = t
            song.note(t, float((p[ii, 0] - W / 2) / 400), vel=0.75)
    # piston underside (elastic, masses 1 and MP)
    if payoff_t is None:
        hp = np.where((p[:, 1] < yp + BR) & (v[:, 1] < vp))[0]
        for ii in hp:
            u1, u2 = v[ii, 1], vp
            if on_lid:                       # piston pinned by the lid: the ball just reflects
                v1, v2 = 2 * u2 - u1, u2
            else:
                v1 = ((1 - MP) * u1 + 2 * MP * u2) / (1 + MP)
                v2 = ((MP - 1) * u2 + 2 * u1) / (1 + MP)
                vp = v2
            v[ii, 1] = v1
            imp_acc += (v1 - u1)             # momentum the ball took = momentum pushed into the piston
            p[ii, 1] = yp + BR
        if len(hp) and t - tick_cool > 0.09:
            tick_cool = t
            song.sfx(t, "tick", 0.0, 0.05 + min(0.08, len(hp) * 0.02))
    # ball-ball elastic collisions (equal masses)
    if n > 1:
        pairs = cKDTree(p).query_pairs(2 * BR, output_type="ndarray")
        if len(pairs):
            i, j = pairs[:, 0], pairs[:, 1]
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-9
            nrm = d / dist[:, None]
            rel = ((v[j] - v[i]) * nrm).sum(1)
            m = rel < 0
            if m.any():
                imp = (rel[m])[:, None] * nrm[m]
                np.add.at(v, i[m], imp); np.add.at(v, j[m], -imp)
            over = 2 * BR - dist
            corr = nrm * (over * 0.5)[:, None]
            np.add.at(p, i, -corr); np.add.at(p, j, corr)
    # thermostat: the glass keeps the gas at one temperature (constant ball speed)
    sp = np.hypot(v[:, 0], v[:, 1]) + 1e-9
    if payoff_t is None:
        v *= (1 + (SPEED / sp - 1) * min(1.0, dt / TAU * 6))[:, None]
    max_n = max(max_n, n)
    if payoff_t is not None:
        keep = (p[:, 1] > -200) & (p[:, 0] > -200) & (p[:, 0] < W + 200) & (p[:, 1] < H + 200)
        if not keep.all():
            p, v = p[keep], v[keep]
            globals()["col"] = col[keep]; globals()["note_cool"] = note_cool[keep]


def do_payoff():
    global payoff_t, vp
    payoff_t = t
    song.accent(t)
    song.sfx(t, "shatter", 0.0, 1.0)
    song.sfx(t + 0.04, "whoosh", 0.2, 0.9)
    vp = -900.0
    for k in range(16):
        u = (k + 0.5) / 16
        x = (XL - 30) * (1 - u) + (XR + 30) * u
        frags.append([x, LID - 10, (x - W / 2) * 1.6 + fx_rng.uniform(-150, 150), fx_rng.uniform(-1300, -700),
                      fx_rng.uniform(-0.4, 0.4), fx_rng.uniform(-8, 8), (XR - XL + 60) / 17, t])
    for _ in range(36):
        x = fx_rng.uniform(XL - 30, XR + 30)
        sparks.append([x, LID - 10 + fx_rng.uniform(-60, 40), fx_rng.uniform(7, 15), t, neon.mix(GLASS, HOT, 0.6)])
    # the gas rushes out of the open top: everything gets an upward push and spreads
    if len(p):
        v[:, 1] -= 500 + 900 * (1 - (p[:, 1] - LID) / (FLOOR - LID))
        v[:, 0] += (p[:, 0] - W / 2) * 0.8
    events.append((t, "payoff", len(p)))


def preload():
    global p, v, col, note_cool, yp, vp
    for k in range(N0):
        x = rng.uniform(XL + BR + 4, XR - BR - 4)
        y = rng.uniform(yp + BR + 6, FLOOR - BR - 4)
        a = rng.uniform(0, 2 * math.pi)
        add_balls(np.array([[x, y]]), np.array([[SPEED * math.cos(a), SPEED * math.sin(a)]]), [int(rng.integers(0, 2))])
    for _ in range(int(3.0 / dt)):
        step(dt)


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(BCOLS, BR, glow=2.8, glow_alpha=0.5)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(220)]
TICKS = [FLOOR - k * (FLOOR - LID) / 10 for k in range(1, 10)]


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


def draw_cylinder(ox, oy):
    pk = max(0.0, (press - 1.0) / (LIMIT - 1.0)) if on_lid or full_t is not None else 0.0
    lid_heat = max(pk, heat)
    gc = GLASS
    # faint glass body
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    lg = cairo.LinearGradient(XL, 0, XR, 0)
    lg.add_color_stop_rgba(0, *gc, 0.06); lg.add_color_stop_rgba(0.15, *gc, 0.015); lg.add_color_stop_rgba(0.85, *gc, 0.015); lg.add_color_stop_rgba(1, *gc, 0.06)
    ctx.set_source(lg); ctx.rectangle(XL - 14, LID - 20, XR - XL + 28, FLOOR - LID + 34); ctx.fill(); ctx.restore()
    # walls + floor
    tube([(XL - 8, LID - 30), (XL - 8, FLOOR + 8), (XR + 8, FLOOR + 8), (XR + 8, LID - 30)], gc, 1.0, 6.0)
    # height ticks on the left wall: light up once the piston has passed them
    for ty in TICKS:
        lit = yp < ty
        c = neon.mix(gc, (1, 1, 1), 0.3) if lit else gc
        tube([(XL - 8, ty), (XL + 16, ty)], c, 1.0 if lit else 0.3, 3.5, 2.0 if lit else 1.0)
        tube([(XR + 8, ty), (XR - 16, ty)], c, 1.0 if lit else 0.3, 3.5, 2.0 if lit else 1.0)
    # lid (glass plate)
    if payoff_t is None:
        c = neon.mix(GLASS, HOT, 0.9 * min(1, lid_heat) ** 1.0)
        pulse = 1.0 + 0.8 * lid_flash
        if lid_heat > 0.6:
            pulse += 0.7 * (0.5 + 0.5 * math.sin(t * 20)) * min(1.0, (lid_heat - 0.6) / 0.4)
        tube([(XL - 34 + ox, LID - 8 + oy), (XR + 34 + ox, LID - 8 + oy)], c, 1.0, 9.0, pulse)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*c, 0.10 + 0.25 * lid_heat); ctx.rectangle(XL - 30 + ox, LID - 20 + oy, XR - XL + 60, 18); ctx.fill(); ctx.restore()
    # injector (left, bottom)
    nx, ny = XL - 8, NOZ_Y
    tube([(nx - 120, ny + 30), (nx - 60, ny + 30), (nx - 30, ny), (nx, ny)], (0.55, 0.65, 1.0), 0.85, 5.0)
    glow_dot(nx - 4, ny, 34 + 30 * inj_flash, BCOLS[colour_at(t)], 0.35 + 0.5 * inj_flash)
    glow_dot(nx - 120, ny + 30, 26, BCOLS[colour_at(t)], 0.5)


def draw_piston():
    y0 = yp - THICK
    x0, x1 = XL + 2, XR - 2
    c = PIST
    # body
    ctx.save()
    g = cairo.LinearGradient(0, y0, 0, yp)
    g.add_color_stop_rgba(0, *neon.mix(c, (0, 0, 0), 0.55), 0.95); g.add_color_stop_rgba(1, *neon.mix(c, (0, 0, 0), 0.25), 0.95)
    ctx.set_source(g); ctx.rectangle(x0, y0, x1 - x0, THICK); ctx.fill(); ctx.restore()
    tube([(x0, y0), (x1, y0), (x1, yp), (x0, yp)], c, 1.0, 5.0, 1.0, closed=True)
    # underside glows with the hits
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    lg = cairo.LinearGradient(0, yp, 0, yp + 60)
    lg.add_color_stop_rgba(0, *c, 0.22 + 0.3 * min(1.0, press - 0.5)); lg.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(lg); ctx.rectangle(x0, yp, x1 - x0, 60); ctx.fill(); ctx.restore()
    # the weight: a glowing heavy core inside the slab
    ix0, ix1, iy0, iy1 = W / 2 - 150, W / 2 + 150, y0 + 18, yp - 18
    ctx.save()
    ctx.set_source_rgba(*neon.mix(c, (0, 0, 0), 0.7), 1.0); ctx.rectangle(ix0, iy0, ix1 - ix0, iy1 - iy0); ctx.fill(); ctx.restore()
    tube([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], (1.0, 0.85, 0.55), 0.8, 3.0, 1.0, closed=True)
    glow_dot(W / 2, (iy0 + iy1) / 2, 60, (1.0, 0.85, 0.55), 0.35)
    ctx.set_source_rgba(1, 0.95, 0.85, 0.9); ctx.arc(W / 2, (iy0 + iy1) / 2, 7, 0, 2 * math.pi); ctx.fill()


def draw_gauge(ox, oy):
    cx, cy, R = 950.0, 1560.0, 82.0
    # pipe from the cylinder
    tube([(XR + 8, 1690), (cx, 1690), (cx, cy + R)], (0.45, 0.6, 0.95), 0.7, 3.5)
    a0, a1 = math.radians(150), math.radians(390)     # dial sweep (240 deg)
    def ang(r):
        return a0 + (a1 - a0) * float(np.clip(r / (LIMIT + 0.15), 0, 1))
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(10)
    ctx.set_source_rgba(*GAUGE, 0.35); ctx.arc(cx + ox, cy + oy, R - 12, a0, ang(1.15)); ctx.stroke()
    ctx.set_source_rgba(1.0, 0.75, 0.3, 0.4); ctx.arc(cx + ox, cy + oy, R - 12, ang(1.15), ang(LIMIT * 0.92)); ctx.stroke()
    ctx.set_source_rgba(*HOT, 0.6); ctx.arc(cx + ox, cy + oy, R - 12, ang(LIMIT * 0.92), a1); ctx.stroke()
    ctx.restore()
    pk = max(0.0, (press - 1.0) / (LIMIT - 1.0))
    rc = neon.mix(GAUGE, HOT, min(1.0, pk) ** 1.3)
    ring_pts = [(cx + ox + R * math.cos(k / 48 * 2 * math.pi), cy + oy + R * math.sin(k / 48 * 2 * math.pi)) for k in range(49)]
    tube(ring_pts, rc, 0.9, 4.0, 1.0 + 0.6 * max(0.0, pk - 0.7))
    a = ang(press if payoff_t is None else LIMIT + 0.15)
    tube([(cx + ox, cy + oy), (cx + ox + (R - 18) * math.cos(a), cy + oy + (R - 18) * math.sin(a))], neon.mix(rc, (1, 1, 1), 0.3), 1.0, 4.5)
    glow_dot(cx + ox, cy + oy, 24, rc, 0.6)
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.arc(cx + ox, cy + oy, 6, 0, 2 * math.pi); ctx.fill()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix((0.3, 0.7, 1.0), HOT, max(0.0, heat - 0.5) / 0.5 * 0.6)
    rg = cairo.RadialGradient(W / 2, (yp + FLOOR) / 2, 0, W / 2, (yp + FLOOR) / 2, 1000)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.75, 0.85, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.55 and payoff_t is None:
        shake = 4.0 * (heat - 0.55) / 0.45
    if payoff_t is not None:
        shake = max(0.0, 12 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_cylinder(ox, oy)
    if payoff_t is None:
        # faint glow of the gas volume (tinted by the newest colour)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        gg = cairo.LinearGradient(0, yp, 0, FLOOR)
        cc = BCOLS[colour_at(t)]
        gg.add_color_stop_rgba(0, *cc, 0.07); gg.add_color_stop_rgba(1, *cc, 0.025)
        ctx.set_source(gg); ctx.rectangle(XL, yp, XR - XL, FLOOR - yp); ctx.fill(); ctx.restore()
    if len(p):
        # short light streaks behind every molecule
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(BR * 1.1)
        for ci in range(len(BCOLS)):
            m = col == ci
            if not m.any():
                continue
            ctx.set_source_rgba(*BCOLS[ci], 0.12)
            for (x, y), (vx, vy) in zip(p[m], v[m]):
                ctx.move_to(x - vx * 0.05, y - vy * 0.05); ctx.line_to(x, y)
            ctx.stroke()
        ctx.restore()
        SPR.draw(ctx, [(x, y) for x, y in p], list(col))
    draw_piston()
    draw_gauge(ox * 0.5, oy * 0.5)
    for f in frags:
        x, y, vx, vy, ang_, om, ln, st = f
        dtf = t - st
        cx_ = x + vx * dtf; cy_ = y + vy * dtf + 0.5 * 1800 * dtf * dtf
        a = ang_ + om * dtf
        al = max(0.0, 1 - dtf / 1.8)
        if al > 0:
            tube([(cx_ - ln / 2 * math.cos(a), cy_ - ln / 2 * math.sin(a)), (cx_ + ln / 2 * math.cos(a), cy_ + ln / 2 * math.sin(a))],
                 neon.mix(GLASS, HOT, 0.5), al, 6.0)
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.6
        by.setdefault((c, round(al, 1)), []).append((x, y - 260 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(74)
        txt = f"{len(p)}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1890)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.85, 0.95, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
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
            ctx.set_source_rgba(*neon.mix(GLASS, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(W / 2, LID, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1
events.clear(); imp_acc = 0.0
t = 0.0
press = ratio()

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
    imp_acc = 0.0
    for _ in range(SUB):
        inject()
        step(dt)
        if full_t is not None and payoff_t is None:
            heat = min(1.0, heat + dt / max(0.3, payoff_pending - full_t) * 0.45)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    # gauge: measured momentum delivered to the piston per frame / its weight per frame (EMA)
    meas = imp_acc / (MP * GP / FPS) if payoff_t is None else press
    if on_lid:
        meas = ratio()                       # piston pinned: the lid takes the rest, gas law gives the pressure
    press += (meas - press) * (0.035 if not on_lid else 0.08)
    inj_flash *= 0.85
    lid_flash *= 0.88
    if payoff_t is None and full_t is None:
        pk = max(0.0, (press - 1.0) / (LIMIT - 1.0)) if on_lid else 0.0
        heat = 0.75 * min(1.0, pk) ** 1.2
        if on_lid and ratio() >= LIMIT:
            full_t = t
            payoff_pending = song.next_bar(t + 0.3)
            events.append((t, "limit", len(p)))
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), round(FLOOR - yp), round(press, 2), round(ratio(), 2), on_lid))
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
print("seed", SEED, "lid", lid_t and round(lid_t, 2), "limit", full_t and round(full_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "drops", drop_k, "max balls", max_n)
for row in log[::4]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
