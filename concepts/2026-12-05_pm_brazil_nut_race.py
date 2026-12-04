"""2026-12-05 18:00 — brazil-nut (NEW family): "Brazil Nut Race"
Six big neon ORBS (pink, orange, gold, lime, cyan, violet) lie on the bottom of a neon glass jar, buried under ~380
small beads in colour layers. A hammer under the jar TAPS it on the beat (you see it strike, the jar jumps). Every
tap throws the bed up for an instant; small beads drop into the gaps that open under the big orbs, the big ones
can't, so they ratchet upward (the Brazil-nut effect = granular segregation); the beads sinking along the walls and
rising in the middle stir the colour layers into swirls. The taps get stronger on bar lines (bigger hammer swing).
Race: the first orb to break the surface (centre past the glowing finish line at the top of the bed) wins; the
order dots on top show who is highest right now. On the bar after the winner crosses, the whole jar floods in its
colour, shockwave; the tail crossfades back to the start.
Sound: beads/orbs bouncing off the jar walls = music (song.note); hammer tap = thump; an orb taking the lead =
tick; winner crossing = chime; payoff = accent.

usage: python3 concepts/2026-12-05_pm_brazil_nut_race.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = int(os.environ.get("SUB", "5"))
ITERS = int(os.environ.get("ITERS", "6"))
G = 1500.0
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
# random_song(2026120510, avoid=posted recipes up to 12-04 pm + 12-05 am kpop_bright) -> desert 104 E harmonic_minor pluck
song = music.random_song(int(os.environ.get("MSEED", "2026120510")), avoid=[
    dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
        ("cinematic", "D#", "harmonic_minor", "bell"), ("gamelan", "C", "phrygian", "marimba"),
        ("tropical", "A", "mixolydian", "pluck"), ("waltz", "F#", "major", "harp"),
        ("synthwave", "C#", "dorian", "saw"), ("trance_lite", "C", "minor", "pluck"),
        ("bossa", "F", "dorian", "harp"), ("space", "C", "minor", "glass"), ("chiptune", "D", "minor", "square"),
        ("musicbox", "B", "major", "musicbox"), ("kpop_bright", "G#", "major", "bell")]])
assert song.genre == "desert", song.recipe_str()
BEAT = song.beat
BAR = song.chord_len

XL, XR, FLOOR = 250.0, 830.0, 1420.0
RIM = 660.0
RB = 12.0
RN = 42.0
NB = int(os.environ.get("NB", "380"))
NN = 6
WF = float(os.environ.get("WF", "0.05"))
TAU = float(os.environ.get("TAU", "0.09"))
# hammer strength steps on bar lines (amplitude of the jar's jump in px) and taps per beat
AMPS = [float(x) for x in os.environ.get("AMPS", "11,12.5,14,15.5,17").split(",")]
ABARS = [int(x) for x in os.environ.get("ABARS", "0,4,9,15,21").split(",")]
FINISH_H = float(os.environ.get("FIN", "495"))      # finish line height above the floor (top of the settled bed)

NCOL = [(1.0, 0.38, 0.70), (1.0, 0.56, 0.22), (1.0, 0.86, 0.30), (0.55, 1.0, 0.40), (0.30, 0.90, 1.0), (0.70, 0.48, 1.0)]
# bead layers (bottom -> top): deep indigo, blue, teal, ice, lilac
LCOL = [(0.30, 0.28, 0.75), (0.28, 0.48, 0.95), (0.25, 0.75, 0.85), (0.62, 0.86, 1.0), (0.80, 0.68, 1.0)]
PAL = {"bg": ((0.022, 0.016, 0.050), (0.0, 0.0, 0.018)), "ring": (0.8, 0.85, 1.0), "balls": LCOL, "accent": (1, 1, 1)}
GLASS = (0.72, 0.85, 1.0)
GOLD = (1.0, 0.85, 0.40)
HOT = (1.0, 0.3, 0.3)

rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 777)
wj_rng = np.random.default_rng(SEED + 31)

# ---------------- initial state: orbs on the floor, beads in layers above ----------------
pos, rad = [], []
for k in range(NN):
    x = XL + (XR - XL) * (k + 0.5) / NN + rng.uniform(-6, 6)
    pos.append([x, FLOOR - RN - 1]); rad.append(RN)
y = FLOOR - 2 * RN - RB - 4
row = 0
while len(pos) < NN + NB:
    off = RB if row % 2 else 0
    x = XL + RB + 1 + off
    while x < XR - RB - 1 and len(pos) < NN + NB:
        pos.append([x + rng.uniform(-1, 1), y]); rad.append(RB); x += 2 * RB + 0.5
    y -= 2 * RB * 0.88; row += 1
p = np.array(pos, float)
r = np.array(rad)
v = np.zeros_like(p)
w = 1.0 / r ** 2
NUT = np.arange(NN)
nut_order = list(rng.permutation(NN))          # which colour sits in which slot
ncol = [NCOL[i] for i in nut_order]
hb = FLOOR - p[NN:, 1]
qs = np.quantile(hb, [0.2, 0.4, 0.6, 0.8])
bcol = np.searchsorted(qs, hb)                 # 0..4 layer index
note_cool = np.full(len(p), -9.0)

t = 0.0
yj = 0.0
tap_k = -1
tap_t = -9.0
taps = []
leader = None
lead_changes = 0
win_k = None
win_t = None
payoff_pending = None
payoff_t = None
sparks, events, build_keys = [], [], []
max_h = np.zeros(NN)


def amp_at(tt):
    b = int(tt / BAR)
    a = AMPS[0]
    for ab, av in zip(ABARS, AMPS):
        if b >= ab:
            a = av
    return a


def jar_offset(tt):
    """the jar jumps up and comes back down in TAU seconds after every tap (one tap per beat)."""
    ph = tt - tap_t
    if 0 <= ph < TAU:
        return -tap_a * math.sin(math.pi * ph / TAU)
    return 0.0


tap_a = AMPS[0]
note_budget = [0.0]


def physics_step(dt):
    global p, v, yj, tap_k, tap_t, tap_a
    k = int(t / BEAT)
    if k != tap_k and (payoff_t is None or t < payoff_t + 0.5):
        tap_k = k
        tap_t = k * BEAT
        tap_a = amp_at(tap_t + 1e-6)
        taps.append(tap_t)
        song.sfx(tap_t, "thump", 0.0, 0.16 + 0.012 * tap_a)
    yj_prev = yj
    yj = jar_offset(t)
    v[:, 1] += G * dt
    pp = p.copy()
    p += v * dt
    tree = cKDTree(p)
    pairs = tree.query_pairs(2 * RN + 1, output_type="ndarray")
    i, j = pairs[:, 0], pairs[:, 1]
    rs = r[i] + r[j]
    close = np.hypot(*(p[j] - p[i]).T) < rs + 2
    i, j, rs = i[close], j[close], rs[close]
    wall = np.zeros(len(p), bool)
    cnt = np.zeros(len(p), int)
    for it in range(ITERS):
        d = p[j] - p[i]
        dist = np.hypot(d[:, 0], d[:, 1]) + 1e-6
        over = rs - dist
        m = over > 0
        if m.any():
            n = d[m] / dist[m, None]
            wi = w[i[m]]; wj = w[j[m]]
            s = over[m] / (wi + wj)
            np.add.at(p, i[m], -n * (s * wi)[:, None]); np.add.at(p, j[m], n * (s * wj)[:, None])
            if it == 0:
                cnt = np.bincount(np.concatenate([i[m], j[m]]), minlength=len(p))
        fl = FLOOR + yj
        b = p[:, 1] + r > fl; p[b, 1] = fl - r[b]
        inj = p[:, 1] > RIM + yj
        b = (p[:, 0] - r < XL) & inj; p[b, 0] = XL + r[b] + wj_rng.uniform(0, 1.2, b.sum()); wall |= b
        b = (p[:, 0] + r > XR) & inj; p[b, 0] = XR - r[b] - wj_rng.uniform(0, 1.2, b.sum()); wall |= b
    nv = (p - pp) / dt
    # wall friction acts on beads pressed into the wall by the pile (not on loose ones), relative to the moving glass
    atw = ((p[:, 0] - r < XL + 1.5) | (p[:, 0] + r > XR - 1.5)) & (cnt >= 3)
    nv[atw, 1] *= (1 - WF)
    # music: things bouncing off the glass walls
    spv = np.hypot(v[:, 0], v[:, 1])
    hits = np.where(wall & (np.abs(v[:, 0]) > 160) & (t - note_cool > 0.5))[0]
    if len(hits) and t - note_budget[0] > 0.11:
        ii = hits[np.argmax(spv[hits])]
        note_cool[ii] = t
        note_budget[0] = t
        song.note(t, float((p[ii, 0] - W / 2) / 420), vel=min(1.0, 0.35 + spv[ii] / 1200 + (0.25 if ii < NN else 0)))
    nv *= (1 - 0.3 * dt)
    v = nv


def heights():
    return FLOOR - p[NUT, 1]


def progress():
    if payoff_t is not None:
        return 1.0
    return float(np.clip(0.10 + 0.55 * min(1.0, max_h.max() / FINISH_H) ** 1.5 + 0.35 * min(1, t / 58), 0, 1))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
BSPR = neon.BallSprites(LCOL + [neon.mix(c, (1, 1, 1), 0.15) for c in NCOL], RB, glow=2.2, glow_alpha=0.32)
NSPR = neon.BallSprites(NCOL, RN, glow=2.6, glow_alpha=0.6)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.05, 0.22)) for _ in range(200)]
flood = None          # per-bead time at which the winner's colour reaches it


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, closed=False):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for ww, a in [(40, 0.04), (24, 0.08), (13, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(ww * width / 5)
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


def glow_dot(x, y, rr, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, rr)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(0.4, *c, a * 0.35); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw_hammer(oy):
    """a neon striker under the jar: it swings up and hits the base on every tap."""
    ph = t - tap_t
    lift = 0.0
    if -0.0 <= ph < 0.06:
        lift = 1.0 - ph / 0.06
    pre = (t % BEAT) / BEAT                       # winding back before the next tap
    a = amp_at(t)
    k = (a - AMPS[0]) / max(1e-6, AMPS[-1] - AMPS[0])
    swing = 18 + 30 * k
    yhead = FLOOR + 62 - lift * 22 + (1 - lift) * swing * max(0.0, pre - 0.55) / 0.45
    c = neon.mix((0.75, 0.80, 1.0), GOLD, 0.35 + 0.5 * k)
    cx = (XL + XR) / 2
    tube([(cx, yhead + 18), (cx, FLOOR + 175)], (0.55, 0.6, 0.85), 0.7, 5.0)
    tube([(cx - 70, yhead), (cx + 70, yhead), (cx + 70, yhead + 18), (cx - 70, yhead + 18)], c, 1.0, 5.0, 1.0 + 1.5 * lift, closed=True)
    tube([(cx - 110, FLOOR + 175), (cx + 110, FLOOR + 175)], (0.5, 0.55, 0.8), 0.6, 5.0)
    if lift > 0:
        glow_dot(cx, FLOOR + 30 + oy, 160 * (0.6 + 0.4 * k), c, 0.35 * lift)


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    hsd = hs_s if hs_s is not None else heights()
    lead_c = ncol[int(np.argmax(hsd))]
    if win_k is not None:
        lead_c = ncol[win_k]
    rg = cairo.RadialGradient(W / 2, H * 0.55, 0, W / 2, H * 0.55, 1100)
    ga = 0.04 + 0.10 * pr
    if payoff_t is not None:
        ga = 0.08 + 0.25 * math.exp(-(t - payoff_t) * 1.2)
    rg.add_color_stop_rgba(0, *lead_c, ga); rg.add_color_stop_rgba(1, *lead_c, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.75, 0.8, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.3 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    oy = yj
    draw_hammer(oy)
    # finish line at the top of the bed
    fy = FLOOR - (FINISH_H - RN) + oy
    hmax = float(max_h.max()) if len(max_h) else 0.0
    near = float(np.clip((hmax - (FINISH_H - 160)) / 160, 0, 1))
    fc = GOLD if win_k is None else ncol[win_k]
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_dash([18, 12]); ctx.set_line_width(3.5)
    ctx.set_source_rgba(*fc, 0.40 + 0.45 * near + (0.3 if win_k is not None else 0))
    ctx.move_to(XL + 8, fy); ctx.line_to(XR - 8, fy); ctx.stroke(); ctx.restore()
    for xx in (XL - 22, XR + 22):
        glow_dot(xx, fy, 26 + 20 * near, fc, 0.35 + 0.4 * near)
        tube([(xx - 9, fy), (xx + 9, fy)], fc, 0.9, 4.0)
    # beads
    cols = bcol.copy()
    if flood is not None:
        cols = np.where(t >= flood, 5 + win_k_colour_index, cols)
    SB = [(x, y) for x, y in p[NN:]]
    BSPR.draw(ctx, SB, list(cols))
    # orbs (with a faint halo ring for the current leader)
    hs = hsd
    lead = int(np.argmax(hs))
    for k in range(NN):
        x, y = p[k]
        if k == lead and payoff_t is None:
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*ncol[k], 0.35 + 0.15 * math.sin(t * 8)); ctx.set_line_width(4)
            ctx.arc(x, y, RN + 9, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    NSPR.draw(ctx, [tuple(q) for q in p[NUT]], [nut_order[k] for k in range(NN)])
    # jar (glass U) moves with the taps
    jc = GLASS
    if payoff_t is not None:
        jc = neon.mix(GLASS, ncol[win_k], 0.6)
    pulse = 1.0 + (0.6 * max(0.0, 1 - (t - tap_t) / 0.12) if t - tap_t >= 0 else 0.0)
    jar_pts = [(XL - 7, RIM + oy), (XL - 7, FLOOR + 7 + oy), (XR + 7, FLOOR + 7 + oy), (XR + 7, RIM + oy)]
    tube(jar_pts, jc, 1.0, 6.0, pulse)
    tube([(XL - 30, RIM + oy), (XL - 7, RIM + oy)], jc, 0.9, 5.0)
    tube([(XR + 7, RIM + oy), (XR + 30, RIM + oy)], jc, 0.9, 5.0)
    # race order dots on top (highest first)
    order = list(np.argsort(-hs)) if win_k is None else [win_k] + [k for k in np.argsort(-hs) if k != win_k]
    for rank, k in enumerate(order):
        x = W / 2 + (rank - (NN - 1) / 2) * 92
        y = 470
        rr = 26 if rank == 0 else 18
        glow_dot(x, y, rr * 2.6, ncol[k], 0.30 if rank == 0 else 0.18)
        ctx.set_source_rgba(*neon.mix(ncol[k], (1, 1, 1), 0.25), 0.95); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.5); ctx.arc(x - rr * 0.3, y - rr * 0.35, rr * 0.25, 0, 2 * math.pi); ctx.fill()
    # sparks
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.6
        by.setdefault((c, round(al, 1)), []).append((x, y - 40 * (t - st), sz * (0.5 + al)))
    for (c, al), q in by.items():
        neon.sparkles(ctx, q, neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    if payoff_t is not None:
        dtp = t - payoff_t
        fa = max(0.0, 0.4 - dtp * 2.5)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        if dtp < 1.3:
            a = 1 - dtp / 1.3
            wx, wy = p[win_k]
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(ncol[win_k], (1, 1, 1), 0.4), 0.75 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(wx, wy, 50 + 1400 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


win_k_colour_index = 0
ff = None
if not SIM_ONLY:
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", OUT
    ], stdin=subprocess.PIPE)

frame = 0
log = []
surf_log = []
hs_s = None
EMA = float(os.environ.get("EMA", "0.8"))
while True:
    for _ in range(SUB):
        physics_step(dt)
        t += dt
    hs_raw = heights()
    hs_s = hs_raw.copy() if hs_s is None else hs_s + (hs_raw - hs_s) * min(1.0, (SUB * dt) / EMA)
    hs = hs_s
    max_h = hs.copy()
    lead = int(np.argmax(hs))
    calm = (t - tap_t) > TAU + 0.10
    if win_k is None and calm:
        if leader is not None and lead != leader and hs[lead] > hs[leader] + 6:
            lead_changes += 1
            song.sfx(t, "tick", float((p[lead, 0] - W / 2) / 500), 0.25)
            leader = lead
        elif leader is None:
            leader = lead
        if hs[lead] >= FINISH_H:
            win_k = lead
            win_t = t
            win_k_colour_index = nut_order[win_k]
            song.sfx(t, "chime", float((p[lead, 0] - W / 2) / 500), 0.6)
            for _ in range(28):
                a_ = fx_rng.uniform(0, 2 * math.pi)
                sparks.append([p[lead, 0] + RN * math.cos(a_), p[lead, 1] + RN * math.sin(a_), fx_rng.uniform(8, 16), t, ncol[lead]])
            payoff_pending = song.next_bar(t + 0.4)
            events.append((t, "win", nut_order[lead], [round(float(x)) for x in hs]))
    if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
        payoff_t = t
        song.accent(t)
        song.sfx(t, "whoosh", 0.0, 0.7)
        wx, wy = p[win_k]
        dd = np.hypot(p[NN:, 0] - wx, p[NN:, 1] - wy)
        flood = t + dd / 1400.0
        for _ in range(50):
            a_ = fx_rng.uniform(0, 2 * math.pi)
            sparks.append([wx + 60 * math.cos(a_), wy + 60 * math.sin(a_), fx_rng.uniform(8, 18), t, ncol[win_k]])
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if frame % 60 == 0:
        if (t - tap_t) > TAU + 0.10:
            surf_log.append(float(np.percentile(FLOOR - p[NN:, 1], 92)))
        log.append((round(t), [round(float(x)) for x in hs], round(surf_log[-1]) if surf_log else 0, round(float(hs.max()))))
        if DEBUG:
            print(log[-1], flush=True)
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
    if t > float(os.environ.get("TSTOP", "75")):
        break

if ff:
    ff.stdin.close(); ff.wait()
hs = heights()
second = sorted(hs)[-2] if win_t else None
print("seed", SEED, "win", win_k is not None and nut_order[win_k], "win_t", win_t and round(win_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "lead changes", lead_changes, "heights", [round(float(x)) for x in hs],
      "surface med", round(float(np.median(surf_log[5:]))) if len(surf_log) > 6 else None)
for row in log[::5]:
    print(" ", row)
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
