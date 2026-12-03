"""2026-12-04 18:00 — binary-counter (NEW family): "Binary Counter"
A neon marble machine that COUNTS IN BINARY. A dropper releases a ball on the beat (rate rises in steps on bar
lines). Seven stacked flip-flop PADDLES: a ball landing on a paddle rolls off its low end, and rolling off flips
the paddle the other way (tab under each end). Low end LEFT -> the ball goes left into the return chute and the
paddle flips (bit becomes 1); low end RIGHT -> the ball goes right, down a guide into the NEXT paddle (carry) and
the paddle flips back (bit 0). So every 2nd ball reaches level 2, every 4th level 3 ... every 64th level 7.
Each level has its own colour; a ball takes the colour of the deepest level it reached, so the tray fills with
~half cyan, a quarter blue, an eighth violet ... (a binary histogram). Lamps on the right show each paddle's bit
(gold = 1), so the lamp column IS the count in binary; the number at the bottom counts the balls.
Ball 127 lights all seven lamps; ball 128 cascades through every paddle (lamps go out top to bottom), runs down
the overflow ramp onto the latch lever, the lever pulls the bolt and on the bar the tray doors swing open and
everything pours out; the tail crossfades back to the empty machine.
Sound: ball hits on paddles / ramps / guides = music (song.note); paddle flip = tick; ball landing in the tray =
light tick; latch = chime; doors opening = whoosh + thump.

usage: python3 concepts/2026-12-04_pm_binary_counter.py [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
G = 2000.0
R = 15.0
TAIL = 3.0
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
# random_song(2026120492, avoid=posted recipes up to 12-03 pm + 12-04 am chiptune) -> musicbox 100 B major musicbox lead 3/4
song = music.random_song(int(os.environ.get("MBASE", "2026120492")), avoid=[
    dict(genre="cinematic", key="D#", mode="harmonic_minor", lead="bell"),
    dict(genre="waltz", key="F#", mode="major", lead="harp"),
    dict(genre="jazzhop", key="G#", mode="major", lead="ep"),
    dict(genre="synthwave", key="C#", mode="dorian", lead="saw"),
    dict(genre="trance_lite", key="C", mode="minor", lead="pluck"),
    dict(genre="bossa", key="F", mode="dorian", lead="harp"),
    dict(genre="space", key="C", mode="minor", lead="glass"),
    dict(genre="chiptune", key="D", mode="minor", lead="square")])
NS = int(os.environ.get("NS", "7"))
TX = 600.0
Y0 = 300.0
DY = float(os.environ.get("DY", "190"))
PL = 46.0                       # paddle half length
PA = math.radians(float(os.environ.get("PA", "36")))
FLIP_T = 0.11
CHX = 150.0                     # return chute (left side)
LAMP_X = 880.0
TRAY_Y0, TRAY_Y1, TRAY_X0, TRAY_X1 = 1560.0, 1765.0, 70.0, 790.0
# level colours: cool -> warm (level = deepest paddle a ball reached)
LCOL = [(0.30, 0.92, 1.0), (0.32, 0.62, 1.0), (0.50, 0.42, 1.0), (0.76, 0.38, 1.0), (1.0, 0.36, 0.82),
        (1.0, 0.36, 0.48), (1.0, 0.58, 0.25), (1.0, 0.86, 0.32)]
GOLD = (1.0, 0.84, 0.35)
PAL = {"bg": ((0.020, 0.018, 0.055), (0.0, 0.0, 0.015)), "ring": (0.7, 0.8, 1.0), "balls": LCOL, "accent": GOLD}
DIM = (0.42, 0.46, 0.62)
fx_rng = np.random.default_rng(77)

# ---------------- geometry ----------------
SEG = []        # static segments: x0, y0, x1, y1, level (for colour), kind


def seg(x0, y0, x1, y1, lv, kind="wall"):
    SEG.append((x0, y0, x1, y1, lv, kind))
    return len(SEG) - 1


def funnel(y_paddle, lv, right_guide=None):
    """spout above a paddle: V walls opening 2R+8 wide, 45 px above the paddle pivot."""
    yb = y_paddle - 44
    seg(TX - 46, yb - 34, TX - R - 4, yb, lv)
    if right_guide is None:
        seg(TX + 46, yb - 34, TX + R + 4, yb, lv)
    else:
        seg(right_guide[0], right_guide[1], TX + R + 4, yb, lv, "guide")


PY = [Y0 + k * DY for k in range(NS)]
DROP_Y = 150.0
funnel(PY[0], 0)
for k in range(NS):
    y = PY[k]
    # return ramp under the paddle's left end -> chute
    seg(TX - 22, y + 66, CHX + 22, y + 66 + 0.12 * (TX - 22 - CHX - 22), k, "ramp")
    if k < NS - 1:
        funnel(PY[k + 1], k + 1, right_guide=(TX + 135, y + 18))
# overflow ramp from the last paddle's right end -> latch cup
LATCH_P = np.array([905.0, 1600.0])
yl = PY[-1]
OVR = seg(TX + 150, yl - 30, TX + 150, yl + 40, NS, "guide")      # back-stop
OVR2 = seg(TX + 28, yl + 58, 935.0, 1545.0, NS, "ramp")
# tray walls
seg(TRAY_X0, 1480, TRAY_X0, TRAY_Y1, 0, "tray")
seg(TRAY_X1, TRAY_Y0, TRAY_X1, TRAY_Y1, 0, "tray")
# chute: left outer wall (the screen-side wall) from the top
seg(70, 260, 70, 1480, 0, "tray")
seg(1000, 1490, 1000, 1650, NS, "box")                 # latch box wall: the overflow ball drops into the cup
SEGA = np.array([[s[0], s[1]] for s in SEG], float)
SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEG_LV = [s[4] for s in SEG]

# ---------------- dynamic parts ----------------
pad_ang = np.full(NS, PA)           # +PA: right end down?  we use: angle>0 => low end RIGHT (screen y down)
# start with every bit 0 = low end LEFT -> angle negative
pad_ang[:] = -PA
pad_from = pad_ang.copy(); pad_to = pad_ang.copy(); pad_t0 = np.full(NS, -9.0)
rider = [None] * NS
bits = np.zeros(NS, int)
reached = np.zeros(NS + 1, bool)
reached_t = np.full(NS + 1, -9.0)
flip_t = np.full(NS, -9.0)
latch_ang, latch_from, latch_t0 = 0.0, 0.0, None
door_ang, doors_t0 = 0.0, None
DOOR_L = (TRAY_X1 - TRAY_X0) / 2


def pad_seg(k):
    a = pad_ang[k]
    c, s = math.cos(a), math.sin(a)
    return np.array([TX - PL * c, PY[k] - PL * s]), np.array([TX + PL * c, PY[k] + PL * s])


def pad_omega(k):
    if t - pad_t0[k] < FLIP_T:
        s = (t - pad_t0[k]) / FLIP_T
        return (pad_to[k] - pad_from[k]) * 2 * s / FLIP_T
    return 0.0


def door_segs():
    a = door_ang
    L = np.array([TRAY_X0, TRAY_Y1]); Lb = L + DOOR_L * np.array([math.cos(a), math.sin(a)])
    Rr = np.array([TRAY_X1, TRAY_Y1]); Rb = Rr + DOOR_L * np.array([-math.cos(a), math.sin(a)])
    return (L, Lb), (Rr, Rb)


def latch_segs():
    a = latch_ang
    c, s = math.cos(a), math.sin(a)
    A = LATCH_P + np.array([-70 * c, -70 * s]); B = LATCH_P + np.array([78 * c, 78 * s])
    # cup lip at the right end
    lip = B + np.array([s * 26, -c * 26])
    return (A, B), (B, lip)


# ---------------- drop schedule (on the beat grid) ----------------
BEAT = song.beat
BAR = song.chord_len
PLAN = [int(x) for x in os.environ.get("PLAN", "2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,6,6,6,6,6,6,6,6,6,6,6,6,6").split(",")]
DROPS = []
for b, n in enumerate(PLAN):
    for j in range(n):
        DROPS.append(b * BAR + j * BAR / n)
NTOT = 2 ** NS
FINAL_SHIFT = float(os.environ.get("FSHIFT", "2.1"))
DROPS = DROPS[:NTOT]
if len(DROPS) == NTOT:
    DROPS[-1] += FINAL_SHIFT
EXTRA = float(os.environ.get("T0", "0.25"))
DROPS = [d + EXTRA for d in DROPS]

# ---------------- balls ----------------
MAXN = NTOT + 4
p = np.zeros((MAXN, 2)); v = np.zeros((MAXN, 2))
lvl = np.zeros(MAXN, int)
active = np.zeros(MAXN, bool)
in_tray = np.zeros(MAXN, bool)
hit_cool = np.full(MAXN, -9.0)
n_drop = 0
t = 0.0
events, sparks, build_keys = [], [], []
payoff_pending = None
payoff_t = None
latch_hit_t = None
overflow_ball = None
pad_flash = np.zeros(NS)
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(0, H), fx_rng.uniform(0.6, 2.0), fx_rng.uniform(0.06, 0.25)) for _ in range(300)]


def spawn():
    global n_drop
    i = n_drop
    p[i] = (TX + fx_rng.uniform(-0.3, 0.3), DROP_Y)
    v[i] = (0.0, 60.0)
    active[i] = True
    lvl[i] = 0
    n_drop += 1
    reached[0] = True


def collide_seg(i_idx, A, B, omega=0.0, piv=None, kind="wall", tag=None):
    """position-based collision of balls i_idx with segment AB (moving with angular velocity omega about piv)."""
    ab = B - A
    L2 = float(ab @ ab)
    q = p[i_idx] - A
    u = np.clip((q @ ab) / L2, 0, 1)
    cp = A + u[:, None] * ab
    d = p[i_idx] - cp
    dist = np.hypot(d[:, 0], d[:, 1])
    hit = (dist < R) & (dist > 1e-6)
    out = []
    for j in np.where(hit)[0]:
        i = i_idx[j]
        nrm = d[j] / dist[j]
        p[i] = cp[j] + nrm * R
        vs = np.zeros(2)
        if omega and piv is not None:
            rr = cp[j] - piv
            vs = omega * np.array([-rr[1], rr[0]])
        vr = v[i] - vs
        vn = vr @ nrm
        if vn < 0:
            vt = vr - vn * nrm
            v[i] = vs + vt * 0.998 - 0.28 * vn * nrm
            out.append((i, -vn, cp[j]))
    return out


def note_hit(i, sp, q, lv):
    if sp > 160 and t - hit_cool[i] > 0.12:
        hit_cool[i] = t
        song.note(t, float((q[0] - 540) / 470), vel=min(1.0, 0.4 + sp / 1500))
        events.append((t, "hit", (float(q[0]), float(q[1]), int(lv))))


def physics_step(dt):
    global latch_ang, latch_hit_t, door_ang, overflow_ball, payoff_pending
    # paddles animate
    for k in range(NS):
        if t - pad_t0[k] < FLIP_T:
            s = (t - pad_t0[k]) / FLIP_T
            pad_ang[k] = pad_from[k] + (pad_to[k] - pad_from[k]) * s * s
        elif t - pad_t0[k] < FLIP_T + 0.18:
            s = (t - pad_t0[k] - FLIP_T) / 0.18
            pad_ang[k] = pad_to[k] - (pad_to[k] - pad_from[k]) * 0.07 * math.sin(s * math.pi) * (1 - s)
        else:
            pad_ang[k] = pad_to[k]
    if latch_hit_t is not None:
        s = min(1.0, (t - latch_hit_t) / 0.18)
        latch_ang = math.radians(22) * s * s
    if doors_t0 is not None:
        s = min(1.0, (t - doors_t0) / 0.4)
        door_ang = math.radians(84) * s * s
    idx = np.where(active)[0]
    if len(idx) == 0:
        return
    v[idx, 1] += G * dt
    p[idx] += v[idx] * dt
    # ball-ball (2 passes)
    for _ in range(2):
        P_ = p[idx]
        d = P_[None, :, :] - P_[:, None, :]
        dist = np.hypot(d[..., 0], d[..., 1])
        np.fill_diagonal(dist, 1e9)
        ii, jj = np.where(np.triu(dist < 2 * R))
        for a, b in zip(ii, jj):
            i, j = idx[a], idx[b]
            dd = p[j] - p[i]
            ds = math.hypot(*dd)
            if ds < 1e-6:
                continue
            nrm = dd / ds
            over = 2 * R - ds
            p[i] -= nrm * over / 2; p[j] += nrm * over / 2
            rel = (v[j] - v[i]) @ nrm
            if rel < 0:
                imp = 0.6 * rel * nrm
                v[i] += imp; v[j] -= imp
    # static segments
    near_y = p[idx, 1]
    for k in range(len(SEG)):
        A, B = SEGA[k], SEGB[k]
        lo, hi = min(A[1], B[1]) - R - 2, max(A[1], B[1]) + R + 2
        sel = idx[(near_y > lo) & (near_y < hi)]
        if len(sel) == 0:
            continue
        for i, sp, q in collide_seg(sel, A, B, kind=SEG[k][5]):
            if SEG[k][5] == "tray":
                continue
            note_hit(i, sp, q, SEG_LV[k])
    # paddles
    for k in range(NS):
        A, B = pad_seg(k)
        piv = np.array([TX, PY[k]])
        sel = idx[np.abs(p[idx, 1] - PY[k]) < PL + R + 4]
        if len(sel):
            for i, sp, q in collide_seg(sel, A, B, omega=pad_omega(k), piv=piv):
                if rider[k] is None:
                    rider[k] = i
                note_hit(i, sp, q, k)
                pad_flash[k] = 1.0
        # flip when the rider rolls off the low end (it strikes the tab under that end)
        i = rider[k]
        if i is not None and t - pad_t0[k] > FLIP_T:
            low_right = pad_to[k] > 0
            lx = p[i, 0] - TX
            if (low_right and lx > PL + R * 0.4) or ((not low_right) and lx < -PL - R * 0.4):
                rider[k] = None
                pad_from[k] = pad_to[k]
                pad_to[k] = -pad_to[k]
                pad_t0[k] = t
                flip_t[k] = t
                song.sfx(t, "tick", float((TX - 540) / 470), 0.35)
                if low_right:            # carry: the ball heads for the next level, bit -> 0
                    bits[k] = 0
                    lvl[i] = k + 1
                    if not reached[k + 1]:
                        reached[k + 1] = True
                        reached_t[k + 1] = t
                        events.append((t, "reach", k + 1))
                    if k == NS - 1:
                        overflow_ball = i
                        events.append((t, "overflow", i))
                else:
                    bits[k] = 1
                events.append((t, "flip", (k, int(bits[k]))))
            elif abs(p[i, 1] - PY[k]) > 140:
                rider[k] = None
    # latch lever + cup
    (A, B), (B2, lip) = latch_segs()
    sel = idx[np.abs(p[idx, 1] - LATCH_P[1]) < 120]
    if len(sel):
        for i, sp, q in collide_seg(sel, A, B):
            if latch_hit_t is None and i == overflow_ball:
                latch_hit_t = t
                song.sfx(t, "chime", 0.6, 1.0)
                events.append((t, "latch", 0))
                payoff_pending = song.next_bar(t + 0.05)
        collide_seg(sel, B2, lip)
    # tray doors
    (L, Lb), (Rr, Rb) = door_segs()
    sel = idx[p[idx, 1] > TRAY_Y1 - 60]
    if len(sel):
        for (A, B) in ((L, Lb), (Rr, Rb)):
            for i, sp, q in collide_seg(sel, A, B):
                if not in_tray[i] and sp > 200:
                    in_tray[i] = True
                    song.sfx(t, "tick", float((q[0] - 540) / 470), min(0.22, 0.08 + sp / 6000))
    # side clamp + retire balls far below
    p[idx, 0] = np.clip(p[idx, 0], 70 + R, 1010 - R)
    gone = idx[p[idx, 1] > H + 200]
    active[gone] = False


def do_payoff():
    global payoff_t, doors_t0
    payoff_t = t
    doors_t0 = t
    song.accent(t)
    song.sfx(t, "whoosh", 0.0, 1.0)
    song.sfx(t, "thump", 0.0, 0.9)
    for _ in range(120):
        x = fx_rng.uniform(TRAY_X0, TRAY_X1)
        sparks.append([x, TRAY_Y1 + fx_rng.normal(0, 20), fx_rng.uniform(8, 22), t, LCOL[int(fx_rng.integers(NS + 1))]])
    events.append((t, "payoff", 0))


def progress():
    if payoff_t is not None:
        return 1.0
    c = n_drop / NTOT
    lit = bits.sum() / NS
    return float(np.clip(0.6 * c + 0.3 * lit * c + 0.1 * min(1, t / 5), 0, 1))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
spr = neon.SkinSprites(LCOL, int(R), skin="orb")


def tube(pts, rgb, alpha=1.0, width=4.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(30, 0.05), (16, 0.10), (8, 0.25)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 4)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.92 * alpha); ctx.set_line_width(max(1.5, width))
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def lv_col(lv):
    """a level's tubes are dim until the first ball reaches it, then glow in its colour."""
    lv = min(lv, NS)
    if not reached[lv]:
        return DIM, 0.45
    k = min(1.0, (t - reached_t[lv]) / 0.6) if reached_t[lv] > 0 else 1.0
    return neon.mix(DIM, LCOL[lv], k), 0.45 + 0.55 * k


def glow_dot(x, y, rad, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, rad)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, rad, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw():
    neon.background(ctx, W, H, PAL)
    pr = progress()
    nlit = int(bits.sum())
    gc = neon.mix((0.35, 0.5, 1.0), GOLD, nlit / NS)
    ga = 0.04 + 0.08 * pr + 0.05 * (nlit / NS) ** 2 * (0.6 + 0.4 * math.sin(t * 5))
    if payoff_t is not None:
        ga = 0.20 * math.exp(-(t - payoff_t) * 0.8) + 0.05
    rg = cairo.RadialGradient(540, H * 0.5, 0, 540, H * 0.5, 1150)
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.8, 0.85, 1.0, a); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    if nlit == NS and payoff_t is None:
        shake = 1.5 + 1.5 * math.sin(t * 30)
    if payoff_t is not None:
        shake = 12 * math.exp(-(t - payoff_t) * 5)
    ctx.save()
    if shake:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    # dropper nozzle
    tube([(TX - 34, DROP_Y - 70), (TX - 22, DROP_Y - 10)], (0.7, 0.8, 1.0), 0.9, 4.0)
    tube([(TX + 34, DROP_Y - 70), (TX + 22, DROP_Y - 10)], (0.7, 0.8, 1.0), 0.9, 4.0)
    for k_, (x0, y0, x1, y1, lv, kind) in enumerate(SEG):
        if kind == "tray":
            c, a = (0.6, 0.72, 1.0), 0.7
            if payoff_t is None and n_drop > NTOT - 8:
                c = neon.mix(c, GOLD, 0.4 + 0.3 * math.sin(t * 8))
        else:
            c, a = lv_col(lv)
        tube([(x0, y0), (x1, y1)], c, a, 4.5)
    # paddles, pivots, lamps
    for k in range(NS):
        A, B = pad_seg(k)
        c, a = lv_col(k)
        f = pad_flash[k]
        tube([tuple(A), tuple(B)], neon.mix(c, (1, 1, 1), 0.4 * f), 1.0, 7.0, 1.2 + f)
        # little trigger tabs under each end (they get struck as the ball rolls off)
        for e, sgn in ((A, -1), (B, 1)):
            tube([tuple(e), (e[0] + sgn * 4, e[1] + 14)], c, 0.7 * a, 3.0)
        glow_dot(TX, PY[k], 26, c, 0.35 * a)
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(TX, PY[k], 6, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        # lamp (bit) on the right, linked to its paddle
        ly = PY[k]
        on = bits[k] == 1
        ft = t - flip_t[k]
        ctx.save(); ctx.set_source_rgba(*c, 0.16 * a); ctx.set_line_width(2); ctx.set_dash([4, 8])
        ctx.move_to(TX + PL + 30, ly); ctx.line_to(LAMP_X - 30, ly); ctx.stroke(); ctx.restore()
        if on:
            pulse = 0.85 + 0.15 * math.sin(t * 6 + k)
            if nlit == NS:
                pulse = 0.8 + 0.2 * math.sin(t * 14)
            glow_dot(LAMP_X, ly, 70, GOLD, 0.40 * pulse + (0.4 * max(0, 1 - ft / 0.3)))
            ctx.save(); ctx.set_source_rgba(*neon.mix(GOLD, (1, 1, 1), 0.5), 1.0); ctx.arc(LAMP_X, ly, 17, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        else:
            glow_dot(LAMP_X, ly, 40, c, 0.10 + 0.3 * max(0, 1 - ft / 0.3))
            ctx.save(); ctx.set_source_rgba(*c, 0.5); ctx.set_line_width(2.5); ctx.arc(LAMP_X, ly, 16, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    # latch lever + bolt rod to the tray doors
    (A, B), (B2, lip) = latch_segs()
    lc = GOLD if latch_hit_t is not None else lv_col(NS)[0]
    tube([tuple(A), tuple(B), tuple(lip)], lc, 1.0, 6.0)
    ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(*LATCH_P, 6, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    pull = 0.0 if latch_hit_t is None else min(1.0, (t - latch_hit_t) / 0.18) * 26
    bolt_x = (TRAY_X0 + TRAY_X1) / 2
    rod = [(A[0], A[1]), (A[0], TRAY_Y1 + 22), (bolt_x + pull, TRAY_Y1 + 22)]
    tube(rod, (0.75, 0.75, 0.9), 0.5, 2.5)
    if doors_t0 is None:
        tube([(bolt_x - 16 + pull, TRAY_Y1 + 8), (bolt_x + 16 + pull, TRAY_Y1 + 8)], GOLD, 0.9, 5.0)
    (L, Lb), (Rr, Rb) = door_segs()
    dc = (0.6, 0.72, 1.0)
    if payoff_t is None and n_drop > NTOT - 8:
        dc = neon.mix(dc, GOLD, 0.4 + 0.3 * math.sin(t * 8))
    tube([tuple(L), tuple(Lb)], dc, 0.9, 5.0)
    tube([tuple(Rr), tuple(Rb)], dc, 0.9, 5.0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for et, kind, data in events[-80:]:
        if kind == "hit" and 0 <= t - et < 0.25:
            a = 1 - (t - et) / 0.25
            x, y, lv = data
            glow_dot(x, y, 30, LCOL[min(lv, NS)], 0.45 * a)
        if kind == "reach" and 0 <= t - et < 0.8:
            a = 1 - (t - et) / 0.8
            k = data
            y = PY[k] if k < NS else LATCH_P[1]
            x = TX if k < NS else LATCH_P[0]
            ctx.set_source_rgba(*LCOL[k], 0.6 * a); ctx.set_line_width(3 + 6 * a)
            ctx.new_path(); ctx.arc(x, y, 30 + 220 * (1 - a), 0, 2 * math.pi); ctx.stroke()
    ctx.restore()
    idx = np.where(active)[0]
    spr.draw(ctx, [tuple(p[i]) for i in idx], [int(lvl[i]) for i in idx])
    live = [s for s in sparks if t - s[3] < 0.7]
    sparks[:] = live
    by = {}
    for x, y, sz, st_, c in live:
        a = 1 - (t - st_) / 0.7
        by.setdefault((c, round(a, 1)), []).append((x, y, sz * (0.6 + a)))
    for (c, a), pts_ in by.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    if payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(96)
        txt = str(n_drop)
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1880)
        ctx.text_path(txt)
        cc = neon.mix(gc, (1, 1, 1), 0.5)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        fa = max(0.0, 0.4 - (t - payoff_t) * 2.5)
        if fa > 0:
            ctx.set_source_rgba(*neon.mix(GOLD, (1, 1, 1), 0.6), fa); ctx.paint()
        age = t - payoff_t
        if age < 1.3:
            a = 1 - age / 1.3
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*GOLD, 0.8 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(430, TRAY_Y1, 40 + 1700 * age, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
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
di = 0
mism = 0
while True:
    for _ in range(SUB):
        while di < len(DROPS) and t >= DROPS[di] and payoff_t is None:
            spawn(); di += 1
        physics_step(dt)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    pad_flash *= 0.85
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if os.environ.get("DEBUG") and frame % 15 == 0 and overflow_ball is not None:
        print("ovf", round(t, 2), p[overflow_ball].round(1), v[overflow_ball].round(1), active[overflow_ball])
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
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
val = sum(int(b) << k for k, b in enumerate(bits))
print("drops", n_drop, "of", len(DROPS), "last drop", round(DROPS[-1], 2), "reach times", [round(x, 1) for x in reached_t],
      "latch", latch_hit_t and round(latch_hit_t, 2), "payoff", payoff_t and round(payoff_t, 2), "dur", round(t, 2))
print("bits value", val, "balls in tray", int(in_tray.sum()), "flips", [sum(1 for e in events if e[1] == "flip" and e[2][0] == k) for k in range(NS)])
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
