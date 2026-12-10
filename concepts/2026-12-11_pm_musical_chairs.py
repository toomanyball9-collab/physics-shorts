"""2026-12-11 18:00 — new family "musical-chairs": "Musical Chairs"   (render: seed 25)
8 neon balls play musical chairs on a neon stage: a straight plank on a pivot with 7 holes = seats. While the music
plays, the stage KICKS on every beat (an equaliser on the ceiling pumps with the music), so the balls hop around and in
and out of the holes. When the music STOPS (equaliser flat, bed really silent for 4 beats) the kicks stop and the stage
rocks once left-right: a ball that rolls into a free hole takes the seat and a lid in its colour closes over it (first
come, first served; others roll over closed lids). Then the stage tips toward the loose ball(s), the end gate swings
open and whoever has no seat rolls off into the pit (OUT, grey). The stage levels, a piston seals one seat (one seat
fewer every round, from the outside in), the lids open and the music starts again. 8 balls / 7 seats -> 2 balls / 1 seat.
Payoff on the bar after the last one is out: the winner's lid flies open, it is launched up and the stage floods in its
colour; tail crossfades back to the start.
Sound: music bed gated (it stops); bounces on the stage/walls while the music plays = lead notes (ticks while silent);
seat taken = chime; gate = tick + whoosh; landing in the pit = thump; seal = zap; payoff = accent.

usage: python3 concepts/2026-12-11_pm_musical_chairs.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
DT = 1.0 / (FPS * SUB)
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
QUIET = "QUIET" in os.environ
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]

# music: random_song(2026121168, avoid=recipes since 11-11 + the 12-11 am cinematic) -> kpop_bright 118 B major pluck
RECENT = [dict(genre=g, key=k, mode=m, lead=l) for g, k, m, l in [
    ("lofi", "C#", "dorian", "harp"), ("tropical", "E", "major", "steeldrum"), ("citypop", "D#", "major", "glass"),
    ("celtic", "B", "mixolydian", "flute"), ("ambient", "C", "lydian", "bell"), ("chiptune", "A", "mixolydian", "square"),
    ("dreamwave", "B", "lydian", "glass"), ("waltz", "A#", "harmonic_minor", "musicbox"), ("cinematic", "G", "minor", "celesta")]]
song = music.random_song(int(os.environ.get("MSEED", "2026121168")), avoid=RECENT)
BEAT = song.beat
BAR = song.chord_len

R = 26.0
G = 2600.0
NB = 8
COLS = [(1.0, 0.30, 0.62), (1.0, 0.55, 0.20), (1.0, 0.86, 0.25), (0.62, 1.0, 0.30),
        (0.25, 1.0, 0.80), (0.25, 0.80, 1.0), (0.38, 0.48, 1.0), (0.78, 0.40, 1.0)]
GREY = (0.42, 0.44, 0.52)
STAGE = (0.80, 0.70, 1.0)     # lilac stage tubes
FRAME = (0.55, 0.62, 1.0)
HOT = (1.0, 0.25, 0.3)
PAL = {"bg": ((0.03, 0.01, 0.08), (0.00, 0.00, 0.03))}

XL, XR = 70.0, 1010.0          # arena inner walls
CEIL = 470.0
RIM = 1190.0                   # cup rim level
PEAK = 22.0                    # roof height above the rim
CW = 33.0                      # cup half width (inner)
DEPTH = 2 * R + 8
NC = 7
PITCH = (XR - XL) / NC
CX = [XL + PITCH * (i + 0.5) for i in range(NC)]
PIT_Y = 1770.0
SEAL_ORDER = [0, 6, 1, 5, 2, 4]
KICK0 = float(os.environ.get("K0", "1180"))
KICK1 = float(os.environ.get("K1", "1480"))
HJIT = float(os.environ.get("HJIT", "140"))

# round schedule (in beats): round 0 = 10 play beats, the others 6; then 4 beats of silence (stop) and 6 beats (out)
PLAY0, PLAY, STOPB, OUTB = 10, 6, 4, 6
ROUNDS = []
b = 0
for rr in range(NB - 1):
    play = PLAY0 if rr == 0 else PLAY
    ROUNDS.append(dict(play0=b, stop=b + play, out=b + play + STOPB, end=b + play + STOPB + OUTB))
    b += play + STOPB + OUTB
END_BEAT = b
END_BAR = int(math.ceil(END_BEAT * BEAT / BAR - 1e-9))
TAIL = 3.2

rng = np.random.default_rng(SEED)          # physics
fx = np.random.default_rng(SEED + 555)     # drawing only


def bar_of(tt):
    return int(math.floor(tt / BAR + 1e-9))


def beat_of(tt):
    return int(math.floor(tt / BEAT + 1e-9))


def phase_at(tt):
    """('play'|'stop'|'out'|'end', round index, beat within the phase)"""
    bt = beat_of(tt)
    for k, r_ in enumerate(ROUNDS):
        if r_["play0"] <= bt < r_["stop"]:
            return "play", k, bt - r_["play0"]
        if r_["stop"] <= bt < r_["out"]:
            return "stop", k, bt - r_["stop"]
        if r_["out"] <= bt < r_["end"]:
            return "out", k, bt - r_["out"]
    return "end", NB - 2, bt - END_BEAT


def phase_u(tt):
    """0..1 progress through the current phase"""
    ph, k, bi = phase_at(tt)
    n = {"play": PLAY0 if k == 0 else PLAY, "stop": STOPB, "out": OUTB}.get(ph, 1)
    return (tt / BEAT - (beat_of(tt) - bi)) / n


# ---------------- state ----------------
p = np.zeros((NB, 2)); v = np.zeros((NB, 2))
alive = np.ones(NB, bool)
out_t = np.full(NB, -1.0)
landed_pit = np.zeros(NB, bool)
seat_of = np.full(NB, -1)
note_cool = np.full(NB, -9.0)
cup_lid = [None] * NC          # ball index seated
cup_lid_t = [0.0] * NC
cup_open_t = [-9.0] * NC
sealed = [False] * NC
seal_t = [None] * NC
t = 0.0
events = []
sparks = []
kick_flash = 0.0
last_kick_t = -9.0
payoff_t = None
winner = None
build_keys = []
gate_keys = []
order_seated = []

start_x = np.linspace(XL + 70, XR - 70, NB) + rng.uniform(-20, 20, NB)
perm = rng.permutation(NB)
for i in range(NB):
    p[i] = [start_x[perm[i]], RIM - 120 - rng.uniform(0, 330)]
    v[i] = [rng.uniform(-200, 200), rng.uniform(-700, 300)]


def kick_strength(k):
    return KICK0 + (KICK1 - KICK0) * k / (NB - 2)


# ---------------- geometry ----------------
# The stage is a straight neon plank (pivot at its centre) with 7 holes = seats, and short end walls (gates).
# Local coordinates: x along the plank (-HALF..HALF), y down (plank top at y = 0).
HALF = (XR - XL) / 2
PIV = (W / 2, RIM)
LCX = [c - PIV[0] for c in CX]
ROCK = math.radians(float(os.environ.get("ROCK", "14")))
OUT_TILT = math.radians(float(os.environ.get("OTILT", "24")))
LIP = 150.0
out_side = 0
out_tilt_t = None
level_t = None
stage_dy = 0.0


def stage_angle(tt):
    """music playing: level. music stopped: the stage rocks once (left-right). out bar: tips toward the loser."""
    ph, k, _ = phase_at(tt)
    if payoff_t is not None:
        return 0.0
    if ph == "stop":
        u = phase_u(tt)
        sgn = 1 if k % 2 == 0 else -1
        return sgn * ROCK * math.sin(2 * math.pi * u)
    if ph == "out" and out_tilt_t is not None:
        u = min(1.0, (tt - out_tilt_t) / 0.3)
        a = out_side * OUT_TILT * (u * u * (3 - 2 * u))
        if level_t is not None:
            w_ = min(1.0, (tt - level_t) / 0.3)
            a *= 1 - w_ * w_ * (3 - 2 * w_)
        return a
    return 0.0


def to_world(pts, ang, dy=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(PIV[0] + x * ca - y * sa, PIV[1] + x * sa + y * ca + dy) for x, y in pts]


def to_local(xy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dy = xy[..., 0] - PIV[0], xy[..., 1] - PIV[1]
    return np.stack([dx * ca + dy * sa, -dx * sa + dy * ca], -1)


def piston_top(i, tt):
    """local y of the seal cap: rises from the hole bottom to flush with the plank in 0.35 s"""
    if seal_t[i] is None:
        return DEPTH
    u = min(1.0, max(0.0, (tt - seal_t[i]) / 0.35))
    u = u * u * (3 - 2 * u)
    return DEPTH * (1 - u)


def gate_open(side):
    return out_tilt_t is not None and level_t is None and side == out_side


def local_segments(tt):
    segs = []
    xs = [-HALF] + [q for c in LCX for q in (c - CW, c + CW)] + [HALF]
    for q in range(0, len(xs), 2):
        segs.append(((xs[q], 0.0), (xs[q + 1], 0.0)))
    for i, c in enumerate(LCX):
        segs += [((c - CW, 0.0), (c - CW, DEPTH)), ((c - CW, DEPTH), (c + CW, DEPTH)), ((c + CW, DEPTH), (c + CW, 0.0))]
        if sealed[i]:
            y = piston_top(i, tt)
            segs.append(((c - CW, y), (c + CW, y)))
        elif cup_lid[i] is not None:
            segs.append(((c - CW, 0.0), (c + CW, 0.0)))
    for side in (-1, 1):
        if not gate_open(side):
            segs.append(((side * HALF, 0.0), (side * HALF, -LIP)))
    return segs


def stage_segments(tt):
    ang = stage_angle(tt)
    return [tuple(to_world([a_, b_], ang)) for a_, b_ in local_segments(tt)]


FX0, FX1 = 40.0, W - 40.0
FRAME_SEGS = [((FX0, CEIL), (FX0, PIT_Y)), ((FX1, CEIL), (FX1, PIT_Y)), ((FX0, CEIL), (FX1, CEIL))]
PIT = [((FX0, PIT_Y), (FX1, PIT_Y))]


def all_segments(tt):
    return list(FRAME_SEGS) + list(PIT) + stage_segments(tt)


def collide_segments(segs, e_n, mask):
    """push balls out of segments and bounce (vectorised over balls x segments)."""
    global p, v
    A = np.array([s[0] for s in segs], float); B = np.array([s[1] for s in segs], float)
    AB = B - A
    L2 = (AB ** 2).sum(1)
    hits = []
    for _ in range(2):
        AP = p[:, None, :] - A[None, :, :]
        u = np.clip((AP * AB[None]).sum(2) / L2[None], 0, 1)
        Q = A[None] + u[..., None] * AB[None]
        D = p[:, None, :] - Q
        dist = np.hypot(D[..., 0], D[..., 1])
        dist[~mask] = 1e9
        k = np.argmin(dist, axis=1)
        dmin = dist[np.arange(NB), k]
        for i in np.where(dmin < R)[0]:
            n = D[i, k[i]] / max(dmin[i], 1e-6)
            p[i] += n * (R - dmin[i])
            vn = v[i] @ n
            if vn < 0:
                v[i] -= (1 + e_n) * vn * n
                vt = v[i] - (v[i] @ n) * n
                v[i] -= vt * 0.004
                hits.append((i, -vn))
    return hits


def collide_balls():
    for i in range(NB):
        for j in range(i + 1, NB):
            d = p[j] - p[i]
            dist = math.hypot(d[0], d[1])
            if dist < 2 * R and dist > 1e-6:
                n = d / dist
                over = 2 * R - dist
                p[i] -= n * over / 2; p[j] += n * over / 2
                rv = (v[j] - v[i]) @ n
                if rv < 0:
                    imp = -(1 + 0.85) * rv / 2
                    v[i] -= imp * n; v[j] += imp * n


def on_surface(i, segs, tol=5.0):
    A = np.array([s[0] for s in segs], float); B = np.array([s[1] for s in segs], float)
    AB = B - A; L2 = (AB ** 2).sum(1)
    u = np.clip(((p[i] - A) * AB).sum(1) / L2, 0, 1)
    Q = A + u[:, None] * AB
    D = p[i] - Q
    dist = np.hypot(D[:, 0], D[:, 1])
    k = int(np.argmin(dist))
    if dist[k] < R + tol:
        return D[k] / max(dist[k], 1e-6)
    return None


def do_kick(k):
    global kick_flash, last_kick_t
    kick_flash = 1.0
    last_kick_t = t
    segs = stage_segments(t)
    K = kick_strength(k)
    for i in np.where(alive & (out_t < 0))[0]:
        n = on_surface(i, segs)
        if n is None or n[1] > -0.3:
            continue
        s = rng.uniform(0.85, 1.15)
        v[i] = n * K * s * 0.35 + np.array([rng.uniform(-HJIT, HJIT), -K * s * 0.9])
        v[i, 1] = min(v[i, 1], -K * 0.75)


def seat_check():
    ang = stage_angle(t)
    loc = to_local(p, ang)
    for i in np.where(alive & (seat_of < 0) & (out_t < 0))[0]:
        for c in range(NC):
            if sealed[c] or cup_lid[c] is not None:
                continue
            if abs(loc[i, 0] - LCX[c]) < CW - 2 and loc[i, 1] > R - 2 and math.hypot(*v[i]) < 320:
                cup_lid[c] = i; cup_lid_t[c] = t
                seat_of[i] = c
                order_seated.append(i)
                song.sfx(t, "chime", float((CX[c] - W / 2) / 540), 0.35)
                wx, wy = to_world([(LCX[c], 0.0)], ang)[0]
                for q in range(6):
                    sparks.append([wx + fx.uniform(-CW, CW), wy - 4, fx.uniform(7, 13), t, COLS[i]])
                events.append((round(t, 2), "seat", i, c))
                break


def open_lids():
    for c in range(NC):
        if cup_lid[c] is not None:
            seat_of[cup_lid[c]] = -1
            cup_lid[c] = None
            cup_open_t[c] = t
    order_seated.clear()


# ---------------- simulation step ----------------
cur_phase = None
did = set()
sealed_rounds = set()


def step():
    global t, out_side, out_tilt_t, level_t, payoff_t, winner, kick_flash
    ph, k, beat_i = phase_at(t)
    bb = bar_of(t)
    key = beat_of(t)
    if key not in did:
        did.add(key)
        if ph == "play":
            do_kick(k)
        if ph == "out" and beat_i == 0 and payoff_t is None:
            left = [i for i in range(NB) if alive[i] and seat_of[i] < 0]
            if left:
                locs = to_local(p[left], stage_angle(t))[:, 0]
                lx = float(locs.mean())
                out_side = 1 if lx >= 0 else -1
                free = [LCX[c] for c in range(NC) if not sealed[c] and cup_lid[c] is None]
                if free and len(left) > 1:
                    # a seat is still free: tip so that the nearest loose ball rolls towards it
                    fxh = free[0]
                    bx = float(locs[np.argmin(np.abs(locs - fxh))])
                    out_side = 1 if fxh > bx else -1
                out_tilt_t = t; level_t = None
                song.sfx(t, "tick", out_side * 0.8, 1.2); song.sfx(t + 0.05, "whoosh", out_side * 0.6, 0.45)
            events.append((round(t, 2), "tip", k, left))
        if ph == "end" and payoff_t is None and bb >= END_BAR and t >= END_BAR * BAR - 1e-6:
            payoff_t = t
            song.accent(t)
            w = [i for i in range(NB) if alive[i]]
            winner = w[0] if w else 0
            c = seat_of[winner]
            if c >= 0:
                cup_lid[c] = None; cup_open_t[c] = t
            seat_of[winner] = -1
            v[winner] = [0.0, -1900.0]
            song.sfx(t, "chime", 0.0, 0.9)
            events.append((round(t, 2), "payoff", winner))
    if ph == "stop" or (ph == "out" and level_t is None):
        seat_check()
    # level the stage again once every loose ball is out (not before beat 3 of the out bar)
    if ph == "out" and out_tilt_t is not None and level_t is None and beat_i >= 3:
        if not any(alive[i] and seat_of[i] < 0 for i in range(NB)) or beat_i >= 5:
            level_t = t
            song.sfx(t, "tick", out_side * 0.8, 0.8)
    # integrate
    act = alive | (out_t >= 0)
    v[act, 1] += G * DT
    p[act] += v[act] * DT
    # balls under a closed lid stay put (seated)
    for i in np.where(seat_of >= 0)[0]:
        v[i] *= 0.9
    if ph == "out" and level_t is not None and k not in sealed_rounds and k < len(SEAL_ORDER) and alive.sum() > 1:
        sealed_rounds.add(k)
        open_lids()
        seal_cup(SEAL_ORDER[k])
        while sum(1 for q in range(NC) if not sealed[q]) > alive.sum() - 1:
            rest = [q for q in SEAL_ORDER if not sealed[q]]
            if not rest:
                break
            seal_cup(rest[0])
    # pistons push balls up (in plank coordinates)
    ang = stage_angle(t)
    if any(sealed[c] and t - seal_t[c] < 0.5 for c in range(NC)):
        loc = to_local(p, ang)
        for c in range(NC):
            if sealed[c] and t - seal_t[c] < 0.5:
                y = piston_top(c, t)
                for i in range(NB):
                    if abs(loc[i, 0] - LCX[c]) < CW + 4 and y - R < loc[i, 1] < DEPTH + 5:
                        loc[i, 1] = y - R
                        p[i] = to_world([tuple(loc[i])], ang)[0]
                        v[i, 1] = min(v[i, 1], -450.0)
    collide_balls()
    segs = all_segments(t)
    hits = collide_segments(segs, 0.45, np.ones((NB, len(segs)), bool))
    for i, vn in hits:
        if vn > 260 and t - note_cool[i] > 0.12 and alive[i] and ph in ("play", "end"):
            note_cool[i] = t
            song.note(t, float((p[i, 0] - W / 2) / 540), vel=min(1.0, 0.35 + vn / 1800))
        elif vn > 300 and t - note_cool[i] > 0.12 and alive[i]:
            note_cool[i] = t
            song.sfx(t, "tick", float((p[i, 0] - W / 2) / 540), min(0.5, 0.15 + vn / 3000))
    # elimination: tipped out through the open gate
    for i in np.where(alive & (p[:, 1] > RIM + 230))[0]:
        if seat_of[i] < 0:
            alive[i] = False; out_t[i] = t
            events.append((round(t, 2), "out", i))
    for i in np.where((out_t >= 0) & ~landed_pit & (p[:, 1] > PIT_Y - R - 3))[0]:
        landed_pit[i] = True
        song.sfx(t, "thump", float((p[i, 0] - W / 2) / 540), 0.7)
        for q in range(8):
            sparks.append([p[i, 0] + fx.uniform(-30, 30), PIT_Y - 6, fx.uniform(8, 15), t, COLS[i]])
    t += DT


def seal_cup(c):
    sealed[c] = True; seal_t[c] = t
    song.sfx(t, "zap", float((CX[c] - W / 2) / 540), 0.45)
    events.append((round(t, 2), "seal", c))


def progress():
    if payoff_t is not None:
        return 1.0
    out = NB - int(alive.sum())
    return float(np.clip(0.18 + 0.82 * (out / (NB - 1)) ** 0.9 + 0.06 * min(1, t / 8), 0, 1))


def gate(tt):
    ph, k, bi = phase_at(tt)
    if ph == "stop":
        return 0.0
    if ph == "out":
        u = phase_u(tt)
        return 0.12 + 0.88 * min(1.0, max(0.0, (u - 0.3) / 0.6))
    return 1.0


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
SPR = neon.BallSprites(COLS + [GREY], R, glow=2.8, glow_alpha=0.55)
STARS = [(fx.uniform(0, W), fx.uniform(0, H), fx.uniform(0.6, 1.8), fx.uniform(0.05, 0.18)) for _ in range(160)]
EQ_PHASE = fx.uniform(0, 6.28, 18)


def tube(pts, rgb, alpha=1.0, width=5.0, glowk=1.0, closed=False):
    if len(pts) < 2:
        return
    def path():
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(36, 0.04), (22, 0.08), (12, 0.15), (7, 0.30)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * width / 5)
        path(); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.95 * alpha); ctx.set_line_width(width * 0.9)
    path(); ctx.stroke(); ctx.restore()


def glow_dot(x, y, r, c, a):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *c, a); g.add_color_stop_rgba(0.4, *c, a * 0.35); g.add_color_stop_rgba(1, *c, 0)
    ctx.set_source(g); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def music_level(tt):
    return gate(tt) if payoff_t is None else 1.0


def draw_equaliser(oy):
    """music indicator on the ceiling: bars pump with the beat while the music plays, flat when it stops"""
    lvl = music_level(t)
    n = 18
    x0, x1 = XL + 120, XR - 120
    bp = (t % BEAT) / BEAT
    pump = math.exp(-bp * 5)
    for q in range(n):
        x = x0 + (x1 - x0) * q / (n - 1)
        hgt = 6 + lvl * (14 + 34 * pump * (0.55 + 0.45 * math.sin(EQ_PHASE[q] + t * 7.0 + q)))
        c = neon.hsv(0.78 - 0.5 * q / n, 0.55, 1.0)
        tube([(x, CEIL - 34 + oy), (x, CEIL - 34 - 1.6 * hgt + oy)], c, 0.45 + 0.55 * lvl, 7.0)


def draw_stage(oy, kick_dy):
    live = phase_at(t)[0] == "play" and payoff_t is None
    sc = neon.mix(STAGE, (1, 1, 1), 0.25 * kick_flash)
    ang = stage_angle(t)
    dy = -kick_dy + oy
    Wd = lambda pts: to_world(pts, ang, dy)
    # fixed frame (ceiling + upper walls)
    tube([(FX0, PIT_Y + oy), (FX0, CEIL + oy), (FX1, CEIL + oy), (FX1, PIT_Y + oy)], FRAME, 0.7, 5.0)
    # pivot + stand
    tube([(PIV[0] - 46, RIM + 175 + oy), (PIV[0], RIM + DEPTH + 30 + oy), (PIV[0] + 46, RIM + 175 + oy)], FRAME, 0.7, 5.0)
    glow_dot(PIV[0], RIM + DEPTH + 30 + oy, 26, FRAME, 0.5)
    # plank top between holes
    xs = [-HALF] + [q for c in LCX for q in (c - CW, c + CW)] + [HALF]
    gk = 1.0 + 0.7 * kick_flash * live
    for q in range(0, len(xs), 2):
        tube(Wd([(xs[q], 0.0), (xs[q + 1], 0.0)]), sc, 0.95, 5.5, gk)
    # underside of the plank (thin) so it reads as one beam
    tube(Wd([(-HALF, DEPTH + 12), (HALF, DEPTH + 12)]), neon.mix(sc, FRAME, 0.5), 0.45, 3.5)
    # end walls / gates
    for side in (-1, 1):
        if gate_open(side):
            u = min(1.0, (t - out_tilt_t) / 0.2)
            a2 = side * u * 1.9
            ca, sa = math.cos(a2), math.sin(a2)
            tip = (side * HALF + LIP * sa * side * side, -LIP * ca)
            tip = (side * HALF + side * abs(LIP * math.sin(a2)), -LIP * math.cos(a2))
            tube(Wd([(side * HALF, 0.0), tip]), neon.mix(sc, HOT, 0.6), 0.95, 5.0, 1.4)
        else:
            tube(Wd([(side * HALF, 12.0), (side * HALF, -LIP)]), sc, 0.9, 5.0)
            glow_dot(*Wd([(side * HALF, -LIP)])[0], 16, sc, 0.4)
    # holes (seats)
    for i in range(NC):
        c = LCX[i]
        cc = sc if not sealed[i] else neon.mix(STAGE, (0.5, 0.5, 0.6), 0.5)
        tube(Wd([(c - CW, 0.0), (c - CW, DEPTH), (c + CW, DEPTH), (c + CW, 0.0)]), cc, 0.95, 5.0)
        cxw, cyw = Wd([(c, DEPTH / 2)])[0]
        if sealed[i]:
            y = piston_top(i, t)
            pc = (0.95, 0.38, 0.58)
            poly = Wd([(c - CW + 4, DEPTH - 2), (c - CW + 4, y + 4), (c + CW - 4, y + 4), (c + CW - 4, DEPTH - 2)])
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source_rgba(*pc, 0.16)
            ctx.move_to(*poly[0])
            for q in poly[1:]:
                ctx.line_to(*q)
            ctx.close_path(); ctx.fill(); ctx.restore()
            tube(Wd([(c - CW + 3, y), (c + CW - 3, y)]), pc, 1.0, 5.5, 1.0 + 1.5 * max(0.0, 1 - (t - seal_t[i]) / 0.5))
        elif cup_lid[i] is not None:
            bi = cup_lid[i]
            u = min(1.0, (t - cup_lid_t[i]) / 0.12)
            lc = COLS[bi]
            tube(Wd([(c - CW * u, -1.0), (c + CW * u, -1.0)]), lc, 1.0, 6.0, 1.0 + 1.4 * max(0.0, 1 - (t - cup_lid_t[i]) / 0.4))
            glow_dot(cxw, cyw, 70, lc, 0.2)
        else:
            ph = phase_at(t)[0]
            a = 0.05 + (0.16 if ph == "stop" else 0.0)
            glow_dot(cxw, cyw, 44, (1.0, 1.0, 1.0), a)
    # pit
    tube([(FX0, PIT_Y + oy), (FX1, PIT_Y + oy)], neon.mix(FRAME, (0.5, 0.5, 0.6), 0.3), 0.8, 5.0)


def draw_dots():
    y = 250
    for i in range(NB):
        x = W / 2 + (i - (NB - 1) / 2) * 92
        if alive[i]:
            c = COLS[i]
            glow_dot(x, y, 38, c, 0.35 + (0.3 if seat_of[i] >= 0 else 0.0))
            ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.35), 1.0); ctx.arc(x, y, 15, 0, 2 * math.pi); ctx.fill()
            if seat_of[i] >= 0:
                ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.6), 0.95); ctx.set_line_width(3)
                ctx.arc(x, y, 24, 0, 2 * math.pi); ctx.stroke()
        else:
            ctx.set_source_rgba(*GREY, 0.55); ctx.arc(x, y, 12, 0, 2 * math.pi); ctx.fill()


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    lead = COLS[winner] if payoff_t is not None else neon.mix((0.6, 0.4, 1.0), (1.0, 0.35, 0.6), pr)
    rg = cairo.RadialGradient(W / 2, RIM - 200, 0, W / 2, RIM - 200, 1000)
    ga = 0.05 + 0.09 * pr + 0.06 * kick_flash * music_level(t)
    if payoff_t is not None:
        ga = 0.10 + 0.25 * math.exp(-(t - payoff_t) * 1.0)
    rg.add_color_stop_rgba(0, *lead, ga); rg.add_color_stop_rgba(1, *lead, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        ctx.set_source_rgba(0.8, 0.75, 1.0, a * (0.7 + 0.3 * math.sin(t * 1.2 + x))); ctx.arc(x, y, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    oy = 0.0
    kick_dy = 9.0 * max(0.0, 1 - (t - last_kick_t) / 0.09) if t - last_kick_t < 0.09 else 0.0
    draw_equaliser(oy)
    draw_stage(oy, kick_dy)
    # balls (short trails for fast ones)
    pos, ci = [], []
    for i in range(NB):
        if not alive[i] and out_t[i] < 0:
            continue
        c = i if alive[i] or t - out_t[i] < 0.25 else NB
        if math.hypot(*v[i]) > 500 and alive[i]:
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for kk, a in ((0.045, 0.10), (0.025, 0.18)):
                ctx.set_source_rgba(*COLS[i], a); ctx.set_line_width(2 * R * 0.8)
                ctx.move_to(p[i, 0] - v[i, 0] * kk, p[i, 1] - v[i, 1] * kk); ctx.line_to(*p[i]); ctx.stroke()
            ctx.restore()
        pos.append((p[i, 0], p[i, 1])); ci.append(c)
    SPR.draw(ctx, pos, ci)
    # sparks
    lv = [s for s in sparks if t - s[3] < 0.5]
    sparks[:] = lv
    for x, y, sz, st, c in lv:
        al = 1 - (t - st) / 0.5
        neon.sparkles(ctx, [(x, y - 40 * (t - st), sz * (0.5 + al))], neon.mix(c, (1, 1, 1), 0.5), alpha=al * 0.9)
    draw_dots()
    if counter and payoff_t is None:
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(74)
        txt = f"{int(alive.sum())}"
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1885)
        ctx.text_path(txt)
        cc = (0.92, 0.88, 1.0)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(18); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.92); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        dtp = t - payoff_t
        wc = COLS[winner]
        fa = max(0.0, 0.40 - dtp * 2.5)
        if fa > 0:
            ctx.set_source_rgba(1, 1, 1, fa); ctx.paint()
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        fl = min(1.0, dtp / 0.6)
        g = cairo.RadialGradient(W / 2, RIM, 0, W / 2, RIM, 200 + 1400 * fl)
        g.add_color_stop_rgba(0, *wc, 0.35 * (1 - 0.5 * fl)); g.add_color_stop_rgba(0.7, *wc, 0.18 * fl); g.add_color_stop_rgba(1, *wc, 0)
        ctx.set_source(g); ctx.paint(); ctx.restore()
        if dtp < 1.3:
            a = 1 - dtp / 1.3
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*neon.mix(wc, (1, 1, 1), 0.4), 0.7 * a); ctx.set_line_width(4 + 16 * a)
            ctx.new_path(); ctx.arc(W / 2, RIM, 60 + 1300 * dtp, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
        end = payoff_t + TAIL
        xf = (t - (end - 1.4)) / 1.4
        if xf > 0 and first is not None:
            ctx.set_source_surface(first, 0, 0); ctx.paint_with_alpha(min(1.0, xf) ** 1.5)


ff = None
if not SIM_ONLY:
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                           "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)

frame = 0
while True:
    for _ in range(SUB):
        step()
    kick_flash *= 0.85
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
outs = [e for e in events if e[1] == "out"]
traps = [e for e in events if e[1] == "tip"]
per_round = [sum(1 for e in outs if phase_at(e[0])[1] == k and phase_at(e[0])[0] == 'out') for k in range(NB - 1)]
ok = per_round == [1] * (NB - 1) and alive.sum() == 1
print("seed", SEED, "ok", ok, "payoff", payoff_t and round(payoff_t, 2), "dur", round(t, 2), "winner", winner,
      "outs", [(e[0], e[2]) for e in outs], "unseated/round", [len(e[3]) for e in traps], "outs/round", per_round)
if not QUIET:
    for e in events:
        print(" ", e)
print("music", song.recipe_str())
if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build, gate=gate)
