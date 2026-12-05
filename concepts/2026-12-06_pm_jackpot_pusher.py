"""2026-12-06 18:00 — NEW family "pusher": "Jackpot Pusher"
An arcade coin-pusher machine in neon, seen from the side. A dropper drops a ball on the beat onto the play shelf
(1 -> 2 -> 3 -> 4 per beat, switching on bar lines; colour changes every 4 bars -> strata). A heavy glass PUSHER
block slides back and forth along the shelf, one stroke per bar (it is fully forward on the beat). The balls are
felt-on-felt (sliding friction), so they only move when pushed: every stroke shoves the pile towards the edge and
the balls at the front tumble over the edge into the glass win-bin below (they pile up in colour layers).
Buried in the pile sits the gold JACKPOT orb (14x heavier). The pile behind it shoves it forward a little on every
stroke; a dashed gauge on the shelf shows how far its centre still is from the edge. When its centre passes the
edge it tips over, falls into the bin and its weight lands on the already heavily loaded glass floor (the floor heats
with the load): on the bar the floor gives way and everything pours out of the bottom; the tail crossfades to the
opening.
Sound: balls hitting the machine walls / bin glass / pusher face = music (song.note); pile landing = tick/thump;
jackpot tipping = whoosh + chime; jackpot landing = thump; floor breaking = shatter + accent.

usage: python3 concepts/2026-12-06_pm_jackpot_pusher.py <seed> [--sim | --audio]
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
BR = float(os.environ.get("BR", "15"))
G = 1600.0
TAIL = 3.0
DT = 1.0 / (FPS * SUB)
dt = DT
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
DEBUG = "DEBUG" in os.environ
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120664, avoid=all posted recipes since 11-06 + 12-06 am jazzhop) -> synthwave 110 A# minor glass
song = music.random_song(int(os.environ.get("MSEED", "2026120664")), avoid=[
    dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
        ("cinematic", "D#", "harmonic_minor", "bell"), ("waltz", "F#", "major", "harp"),
        ("jazzhop", "G#", "major", "ep"), ("synthwave", "C#", "dorian", "saw"), ("trance_lite", "C", "minor", "pluck"),
        ("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
        ("musicbox", "B", "major", "musicbox"), ("kpop_bright", "G#", "major", "bell"),
        ("desert", "E", "harmonic_minor", "pluck"), ("jazzhop", "D", "major", "ep")]])
assert song.genre == "synthwave" and song.bpm == 110, song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

BCOLS = [(1.0, 0.28, 0.82), (0.25, 0.90, 1.0), (0.62, 0.38, 1.0), (1.0, 0.50, 0.30), (0.35, 0.55, 1.0),
         (1.0, 0.38, 0.55), (0.40, 1.0, 0.85)]
PAL = {"bg": ((0.035, 0.008, 0.07), (0.004, 0.0, 0.025)), "ring": (1.0, 0.3, 0.85), "balls": BCOLS, "accent": (1, 0.85, 0.3)}
MACH = (0.55, 0.75, 1.0)
PUSHC = (0.85, 0.45, 1.0)
GOLD = (1.0, 0.80, 0.30)
HOT = (1.0, 0.22, 0.25)

SHELF_Y = 1010.0
BACK_X = 70.0
EDGE = float(os.environ.get("EDGE", "800"))
PT = 640.0                    # pusher roof height at its front
F0 = float(os.environ.get("F0", "210"))
PA = float(os.environ.get("PA", "165"))
PH = float(os.environ.get("PH", "0.55"))     # stroke peaks PH seconds before each bar line
BX0, BX1, BY0, BY1 = 600.0, 1025.0, 1190.0, 1745.0
DROP_X, DROP_Y = float(os.environ.get("DX", "455")), 330.0
JR = 56.0
JM = (JR / BR) ** 2 * float(os.environ.get("JMK", "4"))
JX0 = float(os.environ.get("JX", "605"))
N0 = int(os.environ.get("N0", "120"))
KF = float(os.environ.get("KF", "14"))       # felt friction on the shelf
KFJ = float(os.environ.get("KFJ", "10"))
KB = float(os.environ.get("KB", "4"))
MU = float(os.environ.get("MU", "0.12"))
TAU = float(os.environ.get("TAU", "0.2"))   # grip of the jackpot on the felt (px per substep)       # felt-on-felt: a packed bed does not slump
TIERS = [float(x) for x in os.environ.get("TIERS", "10,24,40").split(",")]
TIER_N = [int(x) for x in os.environ.get("TN", "1,2,3,4").split(",")]
TIER_BARS = [math.ceil(x / BAR) for x in TIERS]
CAPB = float(os.environ.get("CAPB", "205"))  # bin floor limit (balls), the jackpot is the last straw

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)

p = np.zeros((0, 2)); v = np.zeros((0, 2)); col = np.zeros(0, int); note_cool = np.zeros(0)
jp = np.array([JX0, SHELF_Y - JR]); jv = np.zeros(2); j_ang = 0.0
t = 0.0
tip_t = None
impact_t = None
payoff_pending = None
payoff_t = None
sparks, events, build_keys = [], [], []
next_drop = 0.0
drop_k = 0
tick_cool = -9.0
note_g = -9.0
frags = []
frozen = False
fell_n = 0
bin_n = 0
heat = 0.0


def front(tt):
    if frozen:
        return F0 + PA
    ph = 2 * math.pi * (tt - (BAR - PH)) / BAR
    return F0 + PA * (1 + math.cos(ph)) / 2


def per_beat(tt):
    b = int(tt / BAR + 1e-9)
    k = sum(1 for tb in TIER_BARS if b >= tb)
    return TIER_N[min(k, len(TIER_N) - 1)]


def colour_at(tt):
    return int(tt / (4 * BAR)) % len(BCOLS)


def jack_gap():
    return float(EDGE - jp[0])


def progress():
    if payoff_t is not None:
        return 1.0
    g = float(np.clip(1 - jack_gap() / (EDGE - JX0 + 1e-6), 0, 1))
    return float(np.clip(0.08 + 0.55 * g + 0.37 * min(1, t / 58), 0, 1))


def add_balls(xy, vv, c):
    global p, v, col, note_cool
    p = np.vstack([p, xy]); v = np.vstack([v, vv])
    col = np.append(col, c)
    note_cool = np.append(note_cool, np.full(len(xy), -9.0))


def release():
    global next_drop, drop_k
    while t >= next_drop and payoff_t is None and t < 75:
        if len(p) and (np.hypot(p[:, 0] - DROP_X, p[:, 1] - DROP_Y - 14) < 2 * BR + 2).any():
            return
        x = DROP_X + rng.uniform(-6, 6)
        add_balls(np.array([[x, DROP_Y + 14]]), np.array([[rng.uniform(-30, 30), 150.0]]), [colour_at(next_drop)])
        drop_k += 1
        next_drop += BEAT / per_beat(next_drop + 1e-6)


def segments():
    f = front(t)
    s = [((BACK_X, PT - 70), (BACK_X, SHELF_Y)),        # back wall
         ((BACK_X, SHELF_Y), (EDGE, SHELF_Y)),           # shelf (felt)
         ((f, PT), (f, SHELF_Y - 1)),                    # pusher face
         ((BACK_X, PT - 70), (f, PT)),                   # pusher roof (sloped forward)
         ((BX0, BY0), (BX0, BY1)), ((BX1, BY0 - 260), (BX1, BY1))]   # bin walls
    if payoff_t is None:
        s.append(((BX0, BY1), (BX1, BY1)))               # bin floor
    return s


def seg_push(segs, pp, Rr, pos):
    """capsule segments (two-sided): push points out, keeping each on the side it was on before the step."""
    R = Rr
    contact = np.zeros(len(pos), int) - 1
    if not len(pos):
        return contact
    for si, (a, b) in enumerate(segs):
        a = np.asarray(a, float); b = np.asarray(b, float)
        ab = b - a
        L2 = ab @ ab
        if L2 < 1e-9:
            continue
        lo = np.minimum(a, b) - R - 2; hi = np.maximum(a, b) + R + 2
        m = (pos[:, 0] > lo[0]) & (pos[:, 0] < hi[0]) & (pos[:, 1] > lo[1]) & (pos[:, 1] < hi[1])
        if not m.any():
            continue
        idx = np.where(m)[0]
        ap = pos[idx] - a
        u = np.clip((ap @ ab) / L2, 0, 1)
        q = a + u[:, None] * ab
        d = pos[idx] - q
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
        pos[idx[sel]] += dirv[sel] * depth[sel, None]
        contact[idx[sel]] = si
    return contact


def physics_step(dt):
    global p, v, col, note_cool, tick_cool, note_g, jp, jv, j_ang, tip_t, impact_t, payoff_pending, fell_n
    n = len(p)
    segs = segments()
    # jackpot integrate
    jv[1] += G * dt
    jpp = jp.copy()
    jp += jv * dt
    if n:
        v[:, 1] += G * dt
        v -= v * 0.05 * dt
    pp = p.copy()
    p += v * dt
    pairs = cKDTree(p).query_pairs(2 * BR + 1.0, output_type="ndarray") if n > 1 else np.zeros((0, 2), int)
    i, j = (pairs[:, 0], pairs[:, 1]) if len(pairs) else (None, None)
    contact = np.zeros(n, int) - 1
    jx_before = float(jp[0])
    for it in range(ITERS):
        if i is not None:
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = 2 * BR - dist
            m = over > 0
            if m.any():
                corr = (d[m] / dist[m, None]) * (over[m] * 0.5)[:, None]
                np.add.at(p, i[m], -corr); np.add.at(p, j[m], corr)
        # jackpot vs balls (mass weighted)
        if n:
            d = p - jp
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = BR + JR - dist
            m = over > 0
            if m.any():
                nrm = d[m] / dist[m, None]
                p[m] += nrm * (over[m] * JM / (1 + JM))[:, None]
                jp -= (nrm * (over[m] / (1 + JM))[:, None]).sum(axis=0)
        c = seg_push(segs, pp, BR + 3.0, p)
        contact = np.where(c >= 0, c, contact)
        jpa = jp[None, :].copy()
        cj = seg_push(segs, jpp[None, :], JR + 3.0, jpa)
        jp[:] = jpa[0]
    # static friction: the heavy jackpot only slides when the shove beats its grip on the felt
    if jp[0] < EDGE - 4 and tip_t is None:
        dx = float(jp[0]) - jx_before
        jp[0] = jx_before + math.copysign(max(0.0, abs(dx) - TAU), dx)
        if n:
            d = p - jp
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            over = BR + JR - dist
            m = over > 0
            if m.any():
                p[m] += d[m] / dist[m, None] * over[m, None]
            seg_push(segs, pp, BR + 3.0, p)
    # velocities
    nv = (p - pp) / dt if n else np.zeros((0, 2))
    jnv = (jp - jpp) / dt
    if n:
        spv = np.hypot(v[:, 0], v[:, 1])
        wall = (contact >= 0) & (contact != 1)
        hitw = np.where(wall & (spv > 360) & (np.hypot(nv[:, 0], nv[:, 1]) < 0.75 * spv))[0]
        for ii in hitw:
            if t - note_cool[ii] > 0.4 and t - note_g > 0.05:
                note_cool[ii] = t
                note_g = t
                song.note(t, float((p[ii, 0] - W / 2) / 500), vel=min(1.0, 0.3 + spv[ii] / 1600))
        if i is not None:
            cnt = np.bincount(np.concatenate([i, j]), minlength=n)
            calm = (cnt >= 3)
            nv[calm] *= 1 - 5.0 * dt
            if t - tick_cool > 0.12:
                dv = v[:, 1] - nv[:, 1]
                land = np.where(dv > 600)[0]
                if len(land) > 2:
                    tick_cool = t
                    song.sfx(t, "tick", float((p[land, 0].mean() - W / 2) / 500), min(0.28, 0.08 + len(land) / 60))
                    if len(land) > 12:
                        song.sfx(t, "thump", float((p[land, 0].mean() - W / 2) / 500), min(0.4, 0.1 + len(land) / 120))
        # felt friction: balls resting on the shelf (or on balls that rest on it) only move when pushed
        on_shelf = (p[:, 0] < EDGE - 2) & (p[:, 1] > PT - 40) & (p[:, 1] < SHELF_Y)
        nv[on_shelf, 0] *= max(0.0, 1 - KF * dt)
        if i is not None:
            packed = on_shelf & (cnt >= 2)
            nv[packed] *= max(0.0, 1 - KB * dt)
            # contact friction (felt-like balls): damp the sliding of touching balls past each other -> piles keep a slope
            d = p[j] - p[i]
            dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
            m = dist < 2 * BR + 0.8
            if m.any():
                ii, jj = i[m], j[m]
                nrm = d[m] / dist[m, None]
                rel = nv[jj] - nv[ii]
                tr = rel - (rel * nrm).sum(axis=1)[:, None] * nrm
                np.add.at(nv, ii, MU * 0.5 * tr); np.add.at(nv, jj, -MU * 0.5 * tr)
        nv[:, 1] = np.maximum(nv[:, 1], -300.0)
        nv[:, 0] = np.clip(nv[:, 0], -260.0, 260.0)
        sp = np.hypot(nv[:, 0], nv[:, 1])
        fast = sp > 1300
        if fast.any():
            nv[fast] *= (1300 / sp[fast])[:, None]
        v = nv
    if jp[0] < EDGE - 4 and tip_t is None:
        # heavy: it stays down on the felt (small balls can't lift it) and only slides when shoved
        jp[1] = min(jp[1], SHELF_Y - JR)
        jnv[1] = max(0.0, jnv[1]) if jp[1] < SHELF_Y - JR - 0.5 else 0.0
        jnv[0] *= max(0.0, 1 - KFJ * dt)
    if tip_t is not None and jp[1] < SHELF_Y:
        jnv[0] = min(jnv[0], 170.0)       # it rolls over the edge, it is not shot off it
        jp[0] = min(jp[0], jpp[0] + 170.0 * dt)
    jnv[1] = max(jnv[1], -300.0)
    j_ang += (jp[0] - jpp[0]) / JR
    if tip_t is None and jp[0] > EDGE:
        tip_t = t
        song.sfx(t, "whoosh", 0.4, 0.9)
        song.sfx(t, "chime", 0.4, 0.9)
        events.append((t, "tip", 0))
        for _ in range(40):
            sparks.append([jp[0] + fx_rng.normal(0, 30), jp[1] + fx_rng.normal(0, 30), fx_rng.uniform(8, 18), t, GOLD])
    landed = False
    if tip_t is not None and impact_t is None and jp[1] > SHELF_Y + 40 and jv[1] > 250:
        if jp[1] + JR > BY1 - 4:
            landed = True
        elif n:
            dd = np.hypot(p[:, 0] - jp[0], p[:, 1] - jp[1])
            landed = bool(((dd < JR + BR + 1.5) & (p[:, 1] > jp[1]) & (p[:, 1] > BY0)).any())
    if landed:
        impact_t = t
        song.sfx(t, "thump", 0.4, 1.0)
        events.append((t, "impact", 0))
        payoff_pending = song.next_bar(t + float(os.environ.get("PMARG", "0.0")))
        for _ in range(50):
            sparks.append([jp[0] + fx_rng.normal(0, 40), jp[1] + JR * 0.6 + fx_rng.normal(0, 15), fx_rng.uniform(8, 18), t, GOLD])
    jv[:] = jnv
    if n:
        keep = (p[:, 1] < H + 120) & (p[:, 0] > -150) & (p[:, 0] < W + 150)
        if not keep.all():
            p, v, col, note_cool = p[keep], v[keep], col[keep], note_cool[keep]


def count_state():
    global bin_n, fell_n
    if not len(p):
        bin_n = 0
        return
    bin_n = int(((p[:, 0] > BX0) & (p[:, 0] < BX1) & (p[:, 1] > BY0 - 40) & (p[:, 1] < BY1)).sum())


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "shatter", 0.3, 0.9)
    song.sfx(t, "thump", 0.3, 0.8)
    song.sfx(t + 0.05, "whoosh", 0.3, 0.7)
    for k in range(14):
        u = (k + 0.5) / 14
        x = BX0 * (1 - u) + BX1 * u
        frags.append([x, BY1, fx_rng.uniform(-160, 160), fx_rng.uniform(-120, 60), fx_rng.uniform(-0.3, 0.3),
                      fx_rng.uniform(-6, 6), (BX1 - BX0) / 15, t])
    for _ in range(70):
        u = fx_rng.uniform()
        sparks.append([BX0 * (1 - u) + BX1 * u, BY1, fx_rng.uniform(8, 18), t, neon.mix(MACH, HOT, 0.7)])
    events.append((t, "payoff", 0))


def preload():
    global t, frozen
    frozen = True
    # a heap on the shelf in front of the pusher, the jackpot sitting in it
    x0, x1 = F0 + PA + BR + 4, EDGE - 30
    row, k = 0, 0
    while k < N0:
        y = SHELF_Y - BR - 1 - row * (2 * BR - 3)
        xs = np.arange(x0 + (BR if row % 2 else 0), x1 - row * 22, 2 * BR + 1)
        if row > 30:
            break
        for x in xs:
            if k >= N0:
                break
            if abs(x - jp[0]) < JR + BR + 2 and y > SHELF_Y - 2 * JR - BR:
                continue
            add_balls(np.array([[x, y]]), np.zeros((1, 2)), [len(BCOLS) - 1 - (row % 2)])
            k += 1
        row += 1
    for _k in range(int(float(os.environ.get('PRE_T', '1.5')) / dt)):
        physics_step(dt)
        if DEBUG and _k % 60 == 0:
            print('pre', _k, len(p), jp.round(1), flush=True)
    v[:] = 0; jv[:] = 0
    frozen = False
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


def draw_dropper():
    x, y = DROP_X, DROP_Y
    c = (0.85, 0.85, 1.0)
    last = next_drop - BEAT / per_beat(max(0.0, next_drop - 1e-3))
    pulse = max(0.0, 1 - (t - last) / 0.15) if drop_k else 0.0
    glow_dot(x, y, 80, c, 0.22 + 0.3 * pulse)
    tube([(x - 36, y - 120), (x - 36, y - 30), (x - 13, y)], MACH, 0.9, 4.5)
    tube([(x + 36, y - 120), (x + 36, y - 30), (x + 13, y)], MACH, 0.9, 4.5)
    glow_dot(x, y - 60, 24, BCOLS[colour_at(t)], 0.65)


def draw_pusher():
    f = front(t)
    # glass body
    ctx.save()
    ctx.move_to(BACK_X, PT - 70); ctx.line_to(f, PT); ctx.line_to(f, SHELF_Y); ctx.line_to(BACK_X, SHELF_Y); ctx.close_path()
    g = cairo.LinearGradient(BACK_X, 0, f, 0)
    g.add_color_stop_rgba(0, *PUSHC, 0.04); g.add_color_stop_rgba(1, *PUSHC, 0.13)
    ctx.set_source(g); ctx.fill(); ctx.restore()
    # chevrons that move with the block (show the stroke)
    ctx.save()
    ctx.move_to(BACK_X, PT - 70); ctx.line_to(f, PT); ctx.line_to(f, SHELF_Y); ctx.line_to(BACK_X, SHELF_Y); ctx.close_path(); ctx.clip()
    ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(-2, 9):
        xc = f - 40 - k * 70
        ctx.set_source_rgba(*PUSHC, 0.16)
        ctx.move_to(xc - 26, PT + 90); ctx.line_to(xc, (PT + SHELF_Y) / 2 + 20); ctx.line_to(xc - 26, SHELF_Y - 60); ctx.stroke()
    ctx.restore()
    tube([(BACK_X, PT - 70), (f, PT), (f, SHELF_Y)], PUSHC, 1.0, 6.0)
    glow_dot(f, (PT + SHELF_Y) / 2, 60, PUSHC, 0.10)


def draw_jackpot(ox=0.0, oy=0.0):
    x, y = jp[0] + ox, jp[1] + oy
    near = float(np.clip(1 - jack_gap() / 160, 0, 1)) if tip_t is None else 1.0
    pulse = 0.5 + 0.5 * math.sin(t * (6 + 10 * near))
    glow_dot(x, y, JR * (2.4 + 0.5 * near), GOLD, 0.28 + 0.25 * near * pulse)
    g = cairo.RadialGradient(x - JR * 0.35, y - JR * 0.4, JR * 0.05, x, y, JR)
    g.add_color_stop_rgb(0, 1.0, 0.98, 0.85); g.add_color_stop_rgb(0.35, 1.0, 0.78, 0.25); g.add_color_stop_rgb(1, 0.45, 0.22, 0.02)
    ctx.save(); ctx.set_source(g); ctx.arc(x, y, JR, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    # rolling star facets
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_width(3)
    for k in range(5):
        a = j_ang + k * 2 * math.pi / 5
        ctx.set_source_rgba(1.0, 0.95, 0.7, 0.35)
        ctx.move_to(x + JR * 0.25 * math.cos(a), y + JR * 0.25 * math.sin(a))
        ctx.line_to(x + JR * 0.78 * math.cos(a), y + JR * 0.78 * math.sin(a)); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for w, a in [(16, 0.16), (7, 0.4)]:
        ctx.set_source_rgba(*GOLD, a * (1 + near * pulse)); ctx.set_line_width(w); ctx.new_path(); ctx.arc(x, y, JR, 0, 2 * math.pi); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_source_rgba(1, 0.95, 0.75, 0.9); ctx.set_line_width(3); ctx.new_path(); ctx.arc(x, y, JR - 1, 0, 2 * math.pi); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.7); ctx.arc(x - JR * 0.38, y - JR * 0.42, JR * 0.13, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = neon.mix((0.75, 0.35, 1.0), GOLD, 0.5 * pr)
    rg = cairo.RadialGradient(W / 2, H * 0.5, 0, W / 2, H * 0.5, 1100)
    ga = 0.04 + 0.09 * pr
    if payoff_t is not None:
        ga = 0.06 + 0.2 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.85, 0.75, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if heat > 0.7 and payoff_t is None:
        shake = 3.0 * (heat - 0.7) / 0.3
    if impact_t is not None and payoff_t is None:
        shake = max(shake, 7 * math.exp(-(t - impact_t) * 3) + 3)
    if payoff_t is not None:
        shake = max(0.0, 10 * math.exp(-(t - payoff_t) * 5))
    ox = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    oy = fx_rng.uniform(-shake, shake) if shake > 0 else 0.0
    draw_dropper()
    draw_pusher()
    # shelf + edge
    ec = neon.mix(MACH, GOLD, 0.7 * float(np.clip(1 - jack_gap() / 200, 0, 1)) if tip_t is None else 0.7)
    tube([(BACK_X, PT - 70), (BACK_X, SHELF_Y), (EDGE, SHELF_Y), (EDGE, SHELF_Y + 34)], MACH, 1.0, 6.0)
    glow_dot(EDGE, SHELF_Y, 50, ec, 0.35)
    # jackpot gauge: dashed line from under the jackpot to the edge
    if tip_t is None:
        gap = jack_gap()
        near = float(np.clip(1 - gap / 220, 0, 1))
        gcl = neon.mix((1.0, 0.95, 0.7), HOT, near ** 2 * 0.7)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_dash([10, 9]); ctx.set_line_width(4)
        ctx.set_source_rgba(*gcl, 0.45 + 0.4 * near)
        ctx.move_to(jp[0], SHELF_Y + 18); ctx.line_to(EDGE, SHELF_Y + 18); ctx.stroke(); ctx.restore()
        tube([(jp[0], SHELF_Y + 8), (jp[0], SHELF_Y + 28)], gcl, 0.9, 3.5)
        tube([(EDGE, SHELF_Y + 8), (EDGE, SHELF_Y + 28)], gcl, 0.9, 3.5)
    # bin (glass), floor heats with the load
    hc = neon.mix(MACH, HOT, 0.9 * heat ** 1.5)
    pulse = 1.0
    if heat > 0.75 and payoff_t is None:
        pulse += 0.6 * (0.5 + 0.5 * math.sin(t * 20)) * (heat - 0.75) / 0.25
    tube([(BX1 + ox, BY0 - 260 + oy), (BX1 + ox, BY1 + oy)], MACH, 1.0, 6.0)
    tube([(BX0 + ox, BY0 + oy), (BX0 + ox, BY1 + oy)], MACH, 1.0, 6.0)
    if payoff_t is None:
        tube([(BX0 + ox, BY1 + oy), (BX1 + ox, BY1 + oy)], hc, 1.0, 6.5, pulse)
        g = cairo.LinearGradient(0, BY1 - 160, 0, BY1)
        g.add_color_stop_rgba(0, *hc, 0); g.add_color_stop_rgba(1, *hc, 0.10 + 0.25 * heat)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(g)
        ctx.rectangle(BX0 + ox, BY1 - 160 + oy, BX1 - BX0, 160); ctx.fill(); ctx.restore()
    for q in ((BX0, BY1), (BX1, BY1), (BX0, BY0)):
        glow_dot(q[0] + ox, q[1] + oy, 16, hc, 0.45)
    # balls (bin balls shake with the bin)
    if len(p):
        inb = (p[:, 0] > BX0) & (p[:, 0] < BX1) & (p[:, 1] > BY0 - 20) & (payoff_t is None)
        vis = (p[:, 1] < H + 40)
        a = vis & ~inb
        SPR.draw(ctx, [(x, y) for x, y in p[a]], list(col[a]))
        b = vis & inb
        SPR.draw(ctx, [(x + ox, y + oy) for x, y in p[b]], list(col[b]))
    jin = tip_t is not None and payoff_t is None and jp[1] > BY0
    draw_jackpot(ox if jin else 0.0, oy if jin else 0.0)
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
        ctx.set_font_size(78)
        txt = f"{bin_n}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to((BX0 + BX1) / 2 - tw / 2 - xb, 1860)
        ctx.text_path(txt)
        cc = neon.mix(neon.mix((0.9, 0.85, 1.0), HOT, heat * 0.6), (1, 1, 1), 0.3)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.45 - dtp * 2.8)
        if fa > 0:
            ctx.set_source_rgba(1, 0.97, 0.85, fa); ctx.paint()
        if dtp < 1.2:
            a = 1 - dtp / 1.2
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(GOLD, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc((BX0 + BX1) / 2, BY1, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


preload()
sparks.clear(); events.clear()
song.notes.clear(); song.sfxs.clear(); song._last_slot = -1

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
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    count_state()
    if payoff_t is None:
        heat = float(np.clip(bin_n / CAPB, 0, 1)) ** 1.3
        if impact_t is not None:
            heat = 1.0
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        log.append((round(t), len(p), bin_n, round(jack_gap()), round(front(t)), jp.round().tolist()))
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
print("seed", SEED, "tip", tip_t and round(tip_t, 2), "impact", impact_t and round(impact_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "drops", drop_k, "bin", bin_n)
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
