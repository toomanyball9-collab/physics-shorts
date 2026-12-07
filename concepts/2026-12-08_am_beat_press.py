"""2026-12-08 08:00 — marble-race (variation): "Beat Press"
8 neon marbles race down a tall scrolling neon course. Heavy glass HYDRAULIC PRESSES hang over the ramps and slam
down ON THE BEAT (each one has its own rhythm: once a bar -> every 2 beats -> every beat further down). The press
face glows brighter during the beat before it slams (you can see it coming) and its danger strip glows on the ramp.
Rule: caught under a press when it slams = your glass marble is crushed (OUT). A lowered press is a wall: marbles
that arrive while it is down pile up behind it and rush through when it lifts.
Last marble standing rolls on through the finish ribbon; on the next bar the course floods in its colour.
Course (new arena): cobalt -> indigo -> violet -> magenta -> rose tubes; peg forest, bumper field, long spinner,
peg triangle, bumper diamond, twin spinners between the press ramps; the last ramp has the giant press.
Sound: marble bounces on ramps / pegs / bumpers / spinners = music (song.note); press slamming onto the ramp =
thump (on the beat, so the presses play the kick); marble crushed = pop + shatter; start = whoosh;
marble-marble = light tick; finish ribbon = chime; payoff = accent.

usage: python3 concepts/2026-12-08_am_beat_press.py <seed> [--sim | --audio]
"""
import math, sys, subprocess, os
import numpy as np
import cairo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import neon, music

W, H, FPS = 1080, 1920, 60
SUB = 8
G = float(os.environ.get("GRAV", "2100"))
VT = float(os.environ.get("VT", "900"))
DRAG = G / VT ** 2
MR = 22.0
XL, XR = 70.0, 1010.0
TAIL = 3.0
SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].lstrip("-").isdigit() else 1
AUDIO_ONLY = "--audio" in sys.argv
SIM_ONLY = "--sim" in sys.argv or AUDIO_ONLY
OUT = os.environ.get("OUT", "out_noaudio.mp4")
AUDIO_OUT = os.environ.get("AOUT", "audio.wav")
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]
QUIET = "QUIET" in os.environ
NOKILL = "NOKILL" in os.environ
HITTOL = float(os.environ.get("HITTOL", "1.5"))
# random_song(2026120801, avoid=all posted recipes since 11-18, last = 12-07 pm tropical) -> citypop 96 D# major glass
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
    ('tropical', 'E', 'major', 'steeldrum')]]
song = music.random_song(int(os.environ.get("MBASE", "2026120801")), avoid=RECENT)
assert song.genre == "citypop" and song.bpm == 96, song.recipe_str()
BEAT = song.beat
COLS = [(1.0, 0.25, 0.30), (1.0, 0.58, 0.18), (1.0, 0.92, 0.25), (0.45, 1.0, 0.35),
        (0.20, 0.90, 1.0), (0.30, 0.45, 1.0), (0.72, 0.38, 1.0), (1.0, 0.38, 0.78)]
GREY = (0.45, 0.45, 0.52)
PAL = {"bg": ((0.012, 0.012, 0.05), (0.002, 0.0, 0.015)), "ring": (0.5, 0.6, 1.0), "balls": COLS,
       "accent": (0.95, 0.9, 1.0)}
# course tubes: cobalt -> indigo -> violet -> magenta -> rose (the amber presses pop against it)
SEC_COLS = [(0.35, 0.60, 1.0), (0.40, 0.50, 1.0), (0.50, 0.45, 1.0), (0.62, 0.42, 1.0), (0.78, 0.40, 1.0),
            (0.92, 0.40, 0.95), (1.0, 0.42, 0.78), (1.0, 0.50, 0.62), (1.0, 0.80, 0.85)]
PRESS = (1.0, 0.68, 0.22)
PRESS_HOT = (1.0, 0.95, 0.80)
DANGER = (1.0, 0.30, 0.18)
P = {k: float(os.environ.get(k, v)) for k, v in dict(SPW="1.3", SPW2="1.7", DROP="140", PITCH="160", GAP="190",
                                                     GUP="118", HW0="46", HW1="44", TF="0.08", TH="0.09", TR="0.30",
                                                     SH="0").items()}
DROP = P["DROP"]
GUP = P["GUP"]
BODY_H = 84.0
rng = np.random.default_rng(SEED)
fx_rng = np.random.default_rng(SEED + 999)

# ---------------- course ----------------
SEG = []        # x0, y0, x1, y1, section
BUMP = []       # x, y, R, section
PEGS = []       # x, y, r, section
SPIN = []       # cx, cy, half, omega, phase, section
PRS = []        # dict(px, hw, k (ramp), ka (ramp above), per, off, sec)
sec = 0


def seg(x0, y0, x1, y1, s=None):
    SEG.append((x0, y0, x1, y1, sec if s is None else s))
    return len(SEG) - 1


def ramp_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def ry(k, x):
    x0, y0, x1, y1, _ = SEG[k]
    return ramp_y(x0, y0, x1, y1, x)


def ramp(y, left_to_right, drop):
    gap = P["GAP"]
    xa, xb = (XL, XR - gap) if left_to_right else (XR, XL + gap)
    k = seg(xa, y, xb, y + drop)
    return y + drop, k


def add_press(k_above, k_ramp, frac, hw, per_beats, off_beats):
    """hang a press from the ramp above; its face is parallel to ramp k_ramp and slams onto it on the beat"""
    x0, y0, x1, y1, s = SEG[k_ramp]
    px = x0 + (x1 - x0) * frac
    a0, b0, a1, b1, _ = SEG[k_above]
    PRS.append(dict(px=px, hw=hw, k=k_ramp, ka=k_above, per=per_beats * BEAT, off=(off_beats + P["SH"]) * BEAT, sec=s,
                    n=None, flash=0.0, nb=per_beats))


def zig(y, n, start_ltr, drop=None, presses=()):
    """n ramps; presses = list of (ramp index >= 1, frac along ramp, half width, period [beats], offset [beats])"""
    drop = DROP if drop is None else drop
    ltr = start_ltr
    yb = y
    ks = []
    for k in range(n):
        yb, kk = ramp(y, ltr, drop)
        ks.append(kk)
        y = yb + P["PITCH"]
        ltr = not ltr
    for pe in presses:
        add_press(ks[pe[0] - 1], ks[pe[0]], *pe[1:])
    return yb, ltr


H0, H1 = P["HW0"], P["HW1"]
START_Y = 230.0
START_SEG = seg(250, START_Y, 830, START_Y, 0)          # marbles' start shelf (opens at t = 0.35)
seg(250, 40, 250, START_Y, 0); seg(830, 40, 830, START_Y, 0)
# A: funnel -> 2 ramps (the pack spreads out), first press: once a bar
seg(XL, 340, 420, 450); seg(XR, 340, 660, 450)
y, ltr = zig(590, 2, True, drop=150, presses=[(1, 0.55, H0, 4, 3)])
# B: peg forest -> 3 ramps, two presses once a bar (off-beat to each other)
sec = 1
y0 = y + 240
for row in range(4):
    for x in np.arange(160 if row % 2 == 0 else 225, 960, 130):
        PEGS.append((float(x), y0 + row * 92, 11, sec))
y, ltr = zig(y0 + 3 * 92 + 160, 3, ltr, presses=[(1, 0.5, H0, 4, 1), (2, 0.45, H0 + 2, 4, 3)])
# C: bumper field -> 3 ramps, presses every 2 beats
sec = 2
y0 = y + 250
for r_, row in enumerate([[230, 540, 850], [385, 695], [230, 540, 850]]):
    for x in row:
        BUMP.append((float(x), y0 + r_ * 135, 34, sec))
y, ltr = zig(y0 + 2 * 135 + 170, 3, ltr, presses=[(1, 0.5, H0 + 3, 4, 0), (2, 0.5, H0 + 4, 4, 2)])
# D: one long spinning bar -> 3 ramps with an alternating PAIR on the middle one
sec = 3
cy = y + 340
SPIN.append((540, cy, 290, P["SPW"], 0.3, sec))
seg(XL, y + 130, 250, y + 210); seg(XR, y + 130, 830, y + 210)
y, ltr = zig(cy + 340, 3, ltr, presses=[(1, 0.27, H0 + 6, 4, 0), (1, 0.73, H0 + 6, 4, 2), (2, 0.5, H0 + 8, 4, 1)])
# E: peg triangle -> 2 ramps with an alternating pair
sec = 4
y0 = y + 220
for row in range(4):
    n = 4 + row
    for kx in range(n):
        PEGS.append((540 + (kx - (n - 1) / 2) * 118, y0 + row * 92, 11, sec))
y, ltr = zig(y0 + 3 * 92 + 170, 2, ltr, presses=[(1, 0.3, H0 + 10, 4, 3), (1, 0.72, H0 + 10, 4, 1)])
# F: bumper diamond -> 3 ramps, presses every beat
sec = 5
y0 = y + 230
for r_, row in enumerate([[540], [370, 710], [200, 540, 880], [370, 710], [540]]):
    for x in row:
        BUMP.append((float(x), y0 + r_ * 115, 30, sec))
y, ltr = zig(y0 + 4 * 115 + 170, 3, ltr, presses=[(1, 0.5, H1, 2, 0), (2, 0.5, H1, 2, 1)])
# G: twin spinners -> 2 ramps + the final long ramp with the GIANT press and the finish ribbon
sec = 6
cy = y + 330
SPIN.append((310, cy, 195, P["SPW2"], 0.0, sec))
SPIN.append((770, cy, 195, -P["SPW2"], 1.3, sec))
y, ltr = zig(cy + 310, 2, ltr, presses=[(1, 0.5, H1, 2, 1)])
sec = 7
k_above = len(SEG) - 1
fy_a = y + P["PITCH"]
FLTR = ltr
fxa, fxb = (XL, XR) if FLTR else (XR, XL)
fya, fyb = fy_a, fy_a + 150
FINAL = seg(fxa, fya, fxb, fyb)
add_press(k_above, FINAL, float(os.environ.get("GPOS", "0.32")), float(os.environ.get("GHW", "115")), int(os.environ.get("GPER", "4")), float(os.environ.get("GOFF", "0")))
FINISH_X = fxa + (fxb - fxa) * float(os.environ.get("FIN", "0.62"))
FINISH_Y = ramp_y(fxa, fya, fxb, fyb, FINISH_X)
END_X = fxb
END_WALL = seg(END_X, fyb - 260, END_X, fyb + 4)
COURSE_END = fyb + 260
SEGA = np.array([[s[0], s[1]] for s in SEG], float); SEGB = np.array([[s[2], s[3]] for s in SEG], float)
SEGS = np.array([s[4] for s in SEG])
seg_on = np.ones(len(SEG), bool)
BUMPA = np.array([[b[0], b[1]] for b in BUMP]); BUMPR = np.array([b[2] for b in BUMP])
PEGA = np.array([[q[0], q[1]] for q in PEGS]); PEGR = np.array([q[2] for q in PEGS])
bump_flash = np.zeros(len(BUMP))
peg_flash = np.zeros(len(PEGS))
NPRS = len(PRS)
TF, TH, TR = P["TF"], P["TH"], P["TR"]


def press_state(k, tt):
    """-> gap between the press face and its ramp, falling?, charge (0..1 during the beat before a slam), slam index"""
    q = PRS[k]
    per = q["per"]
    u = (tt - q["off"]) % per
    n = math.floor((tt - q["off"]) / per)
    tr = min(TR, per - TF - TH - 0.06)
    charge = float(np.clip(1 - (per - u) / min(BEAT, per - TH - tr * 0.5), 0, 1)) if u > TH + tr else 0.0
    if u >= per - TF:
        w = (per - u) / TF
        return GUP * w * w, True, 1.0, n + 1
    if u < TH:
        return 0.0, False, 0.0, n
    if u < TH + tr:
        w = (u - TH) / tr
        return GUP * (0.5 - 0.5 * math.cos(math.pi * w)), False, 0.0, n
    return GUP, False, charge, n


# ---------------- marbles ----------------
NM = 8
order0 = rng.permutation(NM)
p = np.array([[290 + i * 71.4 + rng.uniform(-4, 4), START_Y - MR - 0.5] for i in range(NM)])
v = np.array([[rng.uniform(-15, 15), 0.0] for _ in range(NM)])
colour = order0.copy()
alive = np.ones(NM, bool)
out_t = np.full(NM, -1.0)
hit_cool = np.zeros(NM) - 9
trail = [[] for _ in range(NM)]
STARS = [(fx_rng.uniform(0, W), fx_rng.uniform(-2000, 16000), fx_rng.uniform(0.6, 2.2), fx_rng.uniform(0.08, 0.3)) for _ in range(460)]
t = 0.0
events, sparks, shards, build_keys = [], [], [], []
winner = None
finish_t = None
payoff_pending = None
payoff_t = None
cam_y, zoom = 560.0, 0.8
started = False
smash_by = []


def race_order():
    key = []
    for i in range(NM):
        if i == winner:
            key.append((0, 0, i))
        elif alive[i]:
            key.append((1, -p[i, 1], i))
        else:
            key.append((2, -out_t[i], i))
    return [k[-1] for k in sorted(key)]


def progress():
    if payoff_t is not None:
        return 1.0
    n_out = NM - int(alive.sum())
    live = [i for i in range(NM) if alive[i]]
    lead = max((p[i, 1] for i in live), default=FINISH_Y)
    pos = np.clip((lead - 300) / (FINISH_Y - 300), 0, 1)
    return float(np.clip(0.5 * pos + 0.4 * n_out / (NM - 1) + 0.1 * min(1, t / 5), 0, 1))


def smash(x, y, c, n=10, vx=0.0, vy=0.0):
    for _ in range(n):
        a = fx_rng.uniform(0, 2 * math.pi)
        sp = fx_rng.uniform(80, 380)
        shards.append(dict(x=x, y=y, vx=sp * math.cos(a) + vx * 0.5, vy=sp * math.sin(a) - 120 + vy * 0.4,
                           a=fx_rng.uniform(0, 6.28), va=fx_rng.uniform(-9, 9), L=fx_rng.uniform(8, 18),
                           th=5, c=c, t0=t))


def crush(i, k):
    alive[i] = False
    out_t[i] = t
    smash_by.append(k)
    song.sfx(t, "pop", float((p[i, 0] - 540) / 470), 1.0)
    song.sfx(t, "shatter", float((p[i, 0] - 540) / 470), 0.4)
    events.append((t, "out", (i, k)))
    PRS[k]["flash"] = 1.0
    c = COLS[colour[i]]
    smash(p[i, 0], p[i, 1], c, 18, -v[i, 0] * 0.3, 200.0)
    for _ in range(26):
        sparks.append([p[i, 0] + fx_rng.normal(0, 22), p[i, 1] + fx_rng.normal(0, 8), fx_rng.uniform(6, 16), t, c])


def press_step():
    for k, q in enumerate(PRS):
        gap, falling, charge, n = press_state(k, t)
        px, hw = q["px"], q["hw"]
        if n != q["n"]:
            first_ = q["n"] is None
            q["n"] = n
            if not first_ and gap == 0.0:
                q["flash"] = max(q["flash"], 0.8)
                yy = ry(q["k"], px)
                if abs(yy - cam_y) < 1000:
                    song.sfx(t, "thump", float((px - 540) / 470), 0.26 + 0.1 * (hw > 100))
                    for _ in range(10):
                        sparks.append([px + fx_rng.uniform(-hw, hw), yy - fx_rng.uniform(0, 6), fx_rng.uniform(5, 11), t, PRESS])
        if gap >= 2 * MR + 4:
            continue
        for i in range(NM):
            if not alive[i]:
                continue
            dx = p[i, 0] - px
            if abs(dx) > hw + MR:
                continue
            base = ry(q["k"], p[i, 0])
            face = base - gap
            if p[i, 1] > base + MR or p[i, 1] < face - BODY_H - MR:
                continue
            if abs(dx) < hw - 2:
                if p[i, 1] - MR < face - 0.5:
                    if (falling or gap < 1.0) and not NOKILL:
                        crush(i, k)
                    else:
                        p[i, 1] = face + MR
                        v[i, 1] = max(v[i, 1], 0.0)
            elif p[i, 1] + MR > face - BODY_H and p[i, 1] - MR < face - 1:
                sgn = 1.0 if dx > 0 else -1.0
                p[i, 0] = px + sgn * (hw + MR)
                v[i, 0] = sgn * abs(v[i, 0]) * 0.25


def physics_step(dt):
    global started, payoff_pending, winner, finish_t
    if not started and t >= 0.35:
        started = True
        seg_on[START_SEG] = False
        song.sfx(t, "whoosh", 0.0, 0.6)
        events.append((t, "start", 0))
    v[:, 1] += G * dt
    spd = np.hypot(v[:, 0], v[:, 1])
    v[:] -= v * (DRAG * spd * dt)[:, None]
    p[:] += v * dt
    for a in range(NM):
        if not alive[a]:
            continue
        for b_ in range(a + 1, NM):
            if not alive[b_]:
                continue
            i, j = a, b_
            d = p[j] - p[i]
            dist = math.hypot(*d)
            if 1e-6 < dist < 2 * MR:
                nrm = d / dist
                over = 2 * MR - dist
                p[i] -= nrm * over / 2; p[j] += nrm * over / 2
                rel = np.dot(v[j] - v[i], nrm)
                if rel < 0:
                    imp = 0.9 * rel * nrm
                    v[i] += imp; v[j] -= imp
                    if -rel > 160:
                        song.sfx(t, "tick", float((p[i, 0] - 540) / 470), min(0.3, 0.12 + -rel / 2200))
    for i in range(NM):
        if not alive[i]:
            p[i] = (-999, -999); v[i] = 0
            continue
        near = seg_on & (np.minimum(SEGA[:, 1], SEGB[:, 1]) < p[i, 1] + 60) & (np.maximum(SEGA[:, 1], SEGB[:, 1]) > p[i, 1] - 60)
        for k in np.where(near)[0]:
            a, b = SEGA[k], SEGB[k]
            ab = b - a
            L2 = np.dot(ab, ab)
            if L2 < 1e-6:
                continue
            u = np.clip(np.dot(p[i] - a, ab) / L2, 0, 1)
            q = a + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if 1e-6 < dist < MR:
                nrm = d / dist
                p[i] = q + nrm * MR
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.99985 - 0.32 * vn * nrm
                    if -vn > 170 and t - hit_cool[i] > 0.09:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.45 + -vn / 1400))
                        events.append((t, "hit", (float(q[0]), float(q[1]), int(colour[i]), int(SEGS[k]))))
        if len(BUMP):
            d = p[i] - BUMPA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < BUMPR + MR)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = BUMPA[k] + nrm * (BUMPR[k] + MR)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    v[i] = v[i] - 1.9 * vn * nrm
                    sp = math.hypot(*v[i])
                    if sp < 460:
                        v[i] *= 460 / (sp + 1e-6)
                    bump_flash[k] = 1.0
                    if t - hit_cool[i] > 0.06:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=0.9)
        if len(PEGS):
            d = p[i] - PEGA
            dist = np.hypot(d[:, 0], d[:, 1])
            for k in np.where(dist < PEGR + MR)[0]:
                nrm = d[k] / (dist[k] + 1e-6)
                p[i] = PEGA[k] + nrm * (PEGR[k] + MR)
                vn = np.dot(v[i], nrm)
                if vn < 0:
                    vt = v[i] - vn * nrm
                    v[i] = vt * 0.98 - 0.55 * vn * nrm
                    peg_flash[k] = 1.0
                    if -vn > 120 and t - hit_cool[i] > 0.07:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.4 + -vn / 1200))
        for k in range(len(SPIN)):
            cx, cy, half, om, ph, s_ = SPIN[k]
            if abs(p[i, 1] - cy) > half + MR + 5:
                continue
            aa = ph + om * t
            A = np.array([cx - half * math.cos(aa), cy - half * math.sin(aa)])
            Bp = np.array([cx + half * math.cos(aa), cy + half * math.sin(aa)])
            ab = Bp - A
            u = np.clip(np.dot(p[i] - A, ab) / np.dot(ab, ab), 0, 1)
            q = A + ab * u
            d = p[i] - q
            dist = math.hypot(*d)
            if 1e-6 < dist < MR + 3:
                nrm = d / dist
                p[i] = q + nrm * (MR + 3)
                vw = om * np.array([-(q[1] - cy), q[0] - cx])
                vr = v[i] - vw
                vn = np.dot(vr, nrm)
                if vn < 0:
                    vt = vr - vn * nrm
                    v[i] = vw + vt * 0.999 - 0.55 * vn * nrm
                    if -vn > 150 and t - hit_cool[i] > 0.08:
                        hit_cool[i] = t
                        song.note(t, float((p[i, 0] - 540) / 470), vel=min(1.0, 0.5 + -vn / 1400))
                        events.append((t, "spin", (float(q[0]), float(q[1]), int(colour[i]), k)))
        if p[i, 0] < XL + MR:
            p[i, 0] = XL + MR; v[i, 0] = abs(v[i, 0]) * 0.4
        if p[i, 0] > XR - MR:
            p[i, 0] = XR - MR; v[i, 0] = -abs(v[i, 0]) * 0.4
    press_step()
    # finish ribbon: the last marble standing crosses it
    live = [j for j in range(NM) if alive[j]]
    if winner is None and len(live) == 1:
        i = live[0]
        crossed = (p[i, 0] >= FINISH_X) if FLTR else (p[i, 0] <= FINISH_X)
        if crossed and p[i, 1] > FINISH_Y - 200:
            winner = i
            finish_t = t
            song.sfx(t, "chime", float((p[i, 0] - 540) / 470), 1.0)
            events.append((t, "finish", (i,)))
            for _ in range(50):
                sparks.append([FINISH_X + fx_rng.normal(0, 20), FINISH_Y - fx_rng.uniform(0, 170), fx_rng.uniform(8, 18), t, COLS[colour[i]]])
            payoff_pending = song.next_bar(t + float(os.environ.get("PMARG", "0.1")))
    for s in shards:
        s["vy"] += G * 0.8 * dt
        s["x"] += s["vx"] * dt; s["y"] += s["vy"] * dt; s["a"] += s["va"] * dt


def do_payoff():
    global payoff_t
    payoff_t = t
    song.accent(t)
    song.sfx(t, "chime", 0.0, 0.8)
    x, y = p[winner]
    for _ in range(140):
        a = fx_rng.uniform(0, 2 * math.pi)
        rr = fx_rng.uniform(40, 560)
        sparks.append([x + rr * math.cos(a), y + rr * math.sin(a), fx_rng.uniform(10, 28), t, COLS[colour[winner]]])
    events.append((t, "payoff", 0))


# ---------------- drawing ----------------
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
first = None
sprite_cache = {}


def sprites(rpx):
    q = max(5, int(round(rpx)))
    if q not in sprite_cache:
        sprite_cache[q] = neon.SkinSprites(COLS + [GREY], q, skin="orb")
    return sprite_cache[q]


def S(x, y):
    return 540 + (x - 540) * zoom, H * 0.47 + (y - cam_y) * zoom


def tube(pts, rgb, alpha=1.0, width=4.0, glowk=1.0):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w, a in [(34, 0.05), (18, 0.10), (9, 0.25)]:
        ctx.set_source_rgba(*rgb, min(1.0, a * alpha * glowk)); ctx.set_line_width(w * zoom * width / 4)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*neon.mix(rgb, (1, 1, 1), 0.6), 0.92 * alpha); ctx.set_line_width(max(1.5, width * zoom))
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.stroke(); ctx.restore()


def sec_col(s):
    c = SEC_COLS[s % len(SEC_COLS)]
    if payoff_t is not None:
        k = min(1.0, (t - payoff_t) / 0.5)
        c = neon.mix(c, COLS[colour[winner]], 0.85 * k)
    return c


def view_y(y, m=0.62):
    return abs(y - cam_y) * zoom < H * m


def draw_press(k):
    q = PRS[k]
    px, hw = q["px"], q["hw"]
    y_r = ry(q["k"], px)
    if not view_y(y_r, 0.75):
        return
    gap, falling, charge, n = press_state(k, t)
    fl = q["flash"]
    xa, xb = px - hw, px + hw
    ya, yb = ry(q["k"], xa) - gap, ry(q["k"], xb) - gap          # face corners (parallel to the ramp)
    top_a, top_b = ya - BODY_H, yb - BODY_H
    # danger strip on the ramp: glows up in the beat before the slam and when the press is low
    low = 1 - min(1.0, gap / GUP)
    dz = max(charge * 0.8, low)
    if dz > 0.02:
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for w_, a_ in [(30, 0.10), (14, 0.22), (5, 0.6)]:
            ctx.set_source_rgba(*DANGER, a_ * dz); ctx.set_line_width(w_ * zoom)
            ctx.move_to(*S(xa, ry(q["k"], xa) - 6)); ctx.line_to(*S(xb, ry(q["k"], xb) - 6)); ctx.stroke()
        ctx.restore()
    # hydraulic rods up to the ramp above (vertical), glowing pistons
    for xr in (px - hw * 0.55, px + hw * 0.55):
        yt = ry(q["ka"], float(np.clip(xr, min(SEG[q["ka"]][0], SEG[q["ka"]][2]), max(SEG[q["ka"]][0], SEG[q["ka"]][2])))) + 8
        yr = ry(q["k"], xr) - gap - BODY_H
        sx, sy0 = S(xr, yt); _, sy1 = S(xr, yr)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*PRESS, 0.10); ctx.set_line_width(16 * zoom); ctx.move_to(sx, sy0); ctx.line_to(sx, sy1); ctx.stroke()
        ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(PRESS, (1, 1, 1), 0.55), 0.85); ctx.set_line_width(max(1.5, 5 * zoom))
        ctx.move_to(sx, sy0); ctx.line_to(sx, sy1); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(sx, sy0, 5 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    pts = [S(xa, top_a), S(xb, top_b), S(xb, yb), S(xa, ya)]
    # glass body
    g = cairo.LinearGradient(pts[0][0], pts[0][1], pts[3][0], pts[3][1])
    hot = max(charge * 0.6, fl)
    g.add_color_stop_rgba(0, 0.16, 0.09, 0.08, 0.88); g.add_color_stop_rgba(1, *neon.mix((0.45, 0.24, 0.07), PRESS, 0.55 * hot), 0.92)
    ctx.save(); ctx.move_to(*pts[0])
    for pp in pts[1:]:
        ctx.line_to(*pp)
    ctx.close_path(); ctx.set_source(g); ctx.fill(); ctx.restore()
    # neon outline
    oc = neon.mix(PRESS, PRESS_HOT, hot)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for w_, a_ in [(30, 0.07), (15, 0.16), (6, 0.42)]:
        ctx.set_source_rgba(*oc, a_ * (1 + hot)); ctx.set_line_width(w_ * zoom)
        ctx.move_to(*pts[0])
        for pp in pts[1:]:
            ctx.line_to(*pp)
        ctx.close_path(); ctx.stroke()
    ctx.restore()
    ctx.save(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_source_rgba(*neon.mix(oc, (1, 1, 1), 0.5), 0.9)
    ctx.set_line_width(max(1.5, 3 * zoom)); ctx.move_to(*pts[0])
    for pp in pts[1:]:
        ctx.line_to(*pp)
    ctx.close_path(); ctx.stroke(); ctx.restore()
    # horizontal glass ribs
    ctx.save(); ctx.set_source_rgba(*neon.mix(oc, (1, 1, 1), 0.3), 0.22); ctx.set_line_width(max(1.0, 2 * zoom))
    for u in (0.33, 0.66):
        ctx.move_to(*S(xa + 8, ya - BODY_H * u)); ctx.line_to(*S(xb - 8, yb - BODY_H * u)); ctx.stroke()
    ctx.restore()
    # the face: a bright molten edge, white-hot on impact, pulsing while it charges
    fc = neon.mix(neon.mix(PRESS, DANGER, 0.35), PRESS_HOT, max(fl, charge * (0.5 + 0.5 * math.sin(t * 30))))
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w_, a_ in [(30, 0.08 + 0.12 * hot), (14, 0.2 + 0.2 * hot), (7, 0.6)]:
        ctx.set_source_rgba(*fc, a_); ctx.set_line_width(w_ * zoom)
        ctx.move_to(*pts[3]); ctx.line_to(*pts[2]); ctx.stroke()
    ctx.restore()
    if fl > 0.05:
        cx_, cy_ = S(px, ry(q["k"], px))
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        gg = cairo.RadialGradient(cx_, cy_, 0, cx_, cy_, hw * 1.6 * zoom)
        gg.add_color_stop_rgba(0, *PRESS_HOT, 0.35 * fl); gg.add_color_stop_rgba(1, *PRESS, 0)
        ctx.set_source(gg); ctx.arc(cx_, cy_, hw * 1.6 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()


def draw_ribbon():
    if not view_y(FINISH_Y, 0.7):
        return
    top = FINISH_Y - 210
    fc = COLS[colour[winner]] if winner is not None else (1.0, 0.95, 0.75)
    fl = 0.6 + 0.4 * math.sin(t * 6)
    # posts
    tube([S(FINISH_X, top), S(FINISH_X, FINISH_Y)], fc, 0.6 + 0.3 * fl, 3.0)
    # checkered dashes along the post
    for ky in range(6):
        y0_ = top + ky * 34
        if ky % 2 == 0:
            tube([S(FINISH_X - 10, y0_ + 8), S(FINISH_X + 10, y0_ + 8)], fc, 0.7, 3.0)
    if finish_t is None:
        return
    # broken ribbon halves flutter down
    age = t - finish_t
    for sgn in (-1, 1):
        x0 = FINISH_X + sgn * (6 + 60 * min(1, age))
        pts = []
        for u in np.linspace(0, 1, 6):
            pts.append(S(x0 + sgn * 22 * u, top + 20 + 140 * u + 30 * math.sin(age * 8 + u * 3) * min(1, age)))
        if age < 2.5:
            tube(pts, fc, max(0.0, 1 - age / 2.5), 3.0)


def draw(counter=True):
    global first
    neon.background(ctx, W, H, PAL)
    pr = progress()
    gc = COLS[colour[winner]] if payoff_t is not None else neon.mix(SEC_COLS[int(np.clip(pr * 7.99, 0, 7))], PRESS, 0.25 * pr)
    rg = cairo.RadialGradient(540, H * 0.5, 0, 540, H * 0.5, 1100)
    ga = 0.04 + 0.10 * pr + 0.02 * math.sin(t * 2.0)
    if payoff_t is not None:
        ga = 0.18 * math.exp(-(t - payoff_t) * 0.8) + 0.06
    rg.add_color_stop_rgba(0, *gc, ga); rg.add_color_stop_rgba(1, *gc, 0)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_source(rg); ctx.paint(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for x, y, rr, a in STARS:
        sy = H * 0.47 + (y - cam_y * 0.45) * 0.6
        sy = sy % (H + 200) - 100
        ctx.set_source_rgba(0.85, 0.85, 1.0, a); ctx.arc(x, sy, rr, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    shake = 0.0
    for et, kind, data in events[-40:]:
        if kind == "out" and t - et < 0.25:
            shake = max(shake, 7 * (1 - (t - et) / 0.25))
    if payoff_t is not None:
        shake = max(shake, 10 * math.exp(-(t - payoff_t) * 5))
    ctx.save()
    if shake > 0:
        ctx.translate(fx_rng.uniform(-shake, shake), fx_rng.uniform(-shake, shake))
    ytop, ybot = cam_y - H * 0.6 / zoom, cam_y + H * 0.6 / zoom
    for x in (XL, XR):
        tube([S(x, max(-120, ytop)), S(x, min(COURSE_END, ybot))], (0.5, 0.55, 1.0), 0.45, 3.0)
    for k, (x0, y0, x1, y1, s_) in enumerate(SEG):
        if not seg_on[k] or not (view_y(y0) or view_y(y1)):
            continue
        tube([S(x0, y0), S(x1, y1)], sec_col(s_), 1.0, 7.0 if k == END_WALL else 5.5)
    draw_ribbon()
    for k, (x, y, r_, s_) in enumerate(PEGS):
        if not view_y(y):
            continue
        sx, sy = S(x, y)
        f = peg_flash[k]
        c = neon.mix(sec_col(s_), (1, 1, 1), 0.5 * f)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, (r_ + 22) * zoom)
        g.add_color_stop_rgba(0, *c, 0.45 + 0.4 * f); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(sx, sy, (r_ + 22) * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.6), 0.95); ctx.arc(sx, sy, r_ * zoom * 0.8, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    for k, (x, y, R, s_) in enumerate(BUMP):
        if not view_y(y):
            continue
        sx, sy = S(x, y)
        f = bump_flash[k]
        c = neon.mix(sec_col(s_), (1, 1, 1), 0.5 * f)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        for w, a in [(30, 0.06), (16, 0.12), (8, 0.3)]:
            ctx.set_source_rgba(*c, a * (1 + 1.5 * f)); ctx.set_line_width(w * zoom)
            ctx.new_path(); ctx.arc(sx, sy, R * zoom, 0, 2 * math.pi); ctx.stroke()
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, R * zoom)
        g.add_color_stop_rgba(0, *c, 0.10 + 0.35 * f); g.add_color_stop_rgba(1, *c, 0.02)
        ctx.set_source(g); ctx.arc(sx, sy, R * zoom, 0, 2 * math.pi); ctx.fill()
        ctx.restore()
        ctx.save(); ctx.set_source_rgba(*neon.mix(c, (1, 1, 1), 0.65), 0.9); ctx.set_line_width(max(1.5, 3.5 * zoom))
        ctx.new_path(); ctx.arc(sx, sy, R * zoom * (1 + 0.12 * f), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    for k in range(len(SPIN)):
        cx, cy, half, om, ph, s_ = SPIN[k]
        if not view_y(cy):
            continue
        sx, sy = S(cx, cy)
        aa = ph + om * t
        tube([S(cx - half * math.cos(aa), cy - half * math.sin(aa)), S(cx + half * math.cos(aa), cy + half * math.sin(aa))], sec_col(s_), 1.0, 7.0, 1.3)
        ctx.save(); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.arc(sx, sy, 7 * zoom, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for et, kind, data in events[-60:]:
        if kind in ("hit", "spin") and 0 <= t - et < 0.3:
            a = 1 - (t - et) / 0.3
            x, y, c, _ = data
            sx, sy = S(x, y)
            g = cairo.RadialGradient(sx, sy, 0, sx, sy, 40 * zoom)
            g.add_color_stop_rgba(0, *COLS[c], 0.5 * a); g.add_color_stop_rgba(1, *COLS[c], 0)
            ctx.set_source(g); ctx.arc(sx, sy, 40 * zoom, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(NM):
        if not alive[i] or len(trail[i]) < 3:
            continue
        pts = [S(x, y) for x, y in trail[i]]
        n = len(pts)
        for k in range(1, n):
            a = (k / n) ** 1.6
            ctx.set_source_rgba(*COLS[colour[i]], 0.38 * a); ctx.set_line_width(MR * zoom * 1.3 * a)
            ctx.move_to(*pts[k - 1]); ctx.line_to(*pts[k]); ctx.stroke()
    ctx.restore()
    spr = sprites(MR * zoom)
    pts, cis = [], []
    for i in range(NM):
        if not alive[i]:
            continue
        sx, sy = S(*p[i])
        if -60 < sy < H + 60:
            pts.append((sx, sy)); cis.append(colour[i])
    spr.draw(ctx, pts, cis)
    for k in range(NPRS):
        draw_press(k)
    if winner is not None:
        sx, sy = S(*p[winner])
        k = 0.5 + 0.5 * math.sin(t * 8)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source_rgba(*COLS[colour[winner]], 0.35 + 0.25 * k); ctx.set_line_width(4)
        ctx.new_path(); ctx.arc(sx, sy, MR * zoom * (1.6 + 0.3 * k), 0, 2 * math.pi); ctx.stroke(); ctx.restore()
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    keep = []
    for s in shards:
        age = t - s["t0"]
        if age > 1.4:
            continue
        keep.append(s)
        a = max(0.0, 1 - age / 1.4)
        x, y = S(s["x"], s["y"])
        dx, dy = math.cos(s["a"]) * s["L"] / 2 * zoom, math.sin(s["a"]) * s["L"] / 2 * zoom
        for w_, al in ((s["th"] + 12, 0.12), (s["th"] + 3, 0.35), (3, 0.9)):
            ctx.set_source_rgba(*neon.mix(s["c"], (1, 1, 1), 0.3 if al > 0.5 else 0), al * a)
            ctx.set_line_width(w_ * zoom)
            ctx.move_to(x - dx, y - dy); ctx.line_to(x + dx, y + dy); ctx.stroke()
    shards[:] = keep
    ctx.restore()
    lv = [s for s in sparks if t - s[3] < 0.6]
    sparks[:] = lv
    by = {}
    for x, y, sz, st_, c in lv:
        a = 1 - (t - st_) / 0.6
        sx, sy = S(x, y)
        by.setdefault((c, round(a, 1)), []).append((sx, sy, sz * (0.6 + a) * max(0.6, zoom)))
    for (c, a), pts_ in by.items():
        neon.sparkles(ctx, pts_, neon.mix(c, (1, 1, 1), 0.4), alpha=a * 0.9)
    ctx.restore()
    # race order dots (top) on a dark glass band
    ctx.save()
    ctx.new_path()
    x0b, x1b, y0b, y1b, rb = 150, 930, 76, 160, 42
    ctx.arc(x0b + rb, y0b + rb, rb, math.pi / 2, 3 * math.pi / 2); ctx.arc(x1b - rb, y0b + rb, rb, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(0.01, 0.01, 0.04, 0.82); ctx.fill_preserve()
    ctx.set_source_rgba(0.55, 0.6, 1.0, 0.25); ctx.set_line_width(2); ctx.stroke()
    ctx.restore()
    order = race_order()
    for slot, i in enumerate(order):
        x = 540 + (slot - 3.5) * 92
        y = 118.0
        grey = not alive[i] and i != winner
        c = (0.42, 0.42, 0.5) if grey else COLS[colour[i]]
        big = 1.35 if i == winner else 1.0
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(x, y, 0, x, y, 40 * big)
        g.add_color_stop_rgba(0, *c, 0.12 if grey else 0.45); g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g); ctx.arc(x, y, 40 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
        ctx.save(); ctx.set_source_rgba(*c, 0.35 if grey else 1.0); ctx.arc(x, y, 17 * big, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.25 if grey else 0.7); ctx.arc(x - 5, y - 6, 5 * big, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    if counter and payoff_t is None:
        n = int(alive.sum())
        ctx.save()
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(110)
        txt = str(n)
        xb, yb, tw, th_, xa, ya = ctx.text_extents(txt)
        ctx.move_to(W / 2 - tw / 2 - xb, 1820)
        ctx.text_path(txt)
        cc = neon.mix(gc, (1, 1, 1), 0.45)
        ctx.set_source_rgba(*cc, 0.10); ctx.set_line_width(20); ctx.stroke_preserve()
        ctx.set_source_rgba(*cc, 0.95); ctx.fill()
        ctx.restore()
    if payoff_t is not None:
        fa = max(0.0, 0.45 - (t - payoff_t) * 2.5)
        if fa > 0:
            ctx.set_source_rgba(*neon.mix(COLS[colour[winner]], (1, 1, 1), 0.7), fa); ctx.paint()
        age = t - payoff_t
        if age < 1.3:
            sx, sy = S(*p[winner])
            a = 1 - age / 1.3
            ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
            ctx.set_source_rgba(*COLS[colour[winner]], 0.8 * a); ctx.set_line_width(4 + 18 * a)
            ctx.new_path(); ctx.arc(sx, sy, 40 + 1800 * age, 0, 2 * math.pi); ctx.stroke(); ctx.restore()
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
while True:
    for _ in range(SUB):
        physics_step(dt)
        if payoff_pending is not None and payoff_t is None and t >= payoff_pending:
            do_payoff()
        t += dt
    bump_flash *= 0.85
    peg_flash *= 0.85
    for q in PRS:
        q["flash"] *= 0.86
    for i in range(NM):
        trail[i].append((float(p[i, 0]), float(p[i, 1])))
        if len(trail[i]) > 14:
            trail[i].pop(0)
    # camera: frame every marble still racing; after the finish: the winner
    ids = [i for i in range(NM) if alive[i]]
    ys = list(p[ids, 1]) if ids else [FINISH_Y]
    if winner is not None:
        ys = [p[winner, 1]]
    lo, hi = min(ys), max(ys)
    zt = float(np.clip(1500 / (hi - lo + 800), 0.6, 0.95))
    if winner is not None:
        zt = 0.82
    ct = (lo + hi) / 2 + 60 / zt
    if t < 1.0:
        ct = min(ct, 560)
    cam_y += (ct - cam_y) * 0.08
    zoom += (zt - zoom) * 0.04
    if frame % 15 == 0:
        build_keys.append((t, progress()))
    if PREVIEW and any(abs(t - pt) < 0.5 / FPS for pt in PREVIEW):
        draw(); surf.flush(); surf.write_to_png(f"prev_{t:05.1f}.png")
    if os.environ.get("DEBUG") and frame % 120 == 0:
        print(round(t), [(int(x), int(y)) for x, y in p], list(alive.astype(int)))
    if not SIM_ONLY:
        draw(); surf.flush()
        if first is None:
            first = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c2 = cairo.Context(first); c2.set_source_surface(surf, 0, 0); c2.paint()
        ff.stdin.write(bytes(surf.get_data()))
    frame += 1
    if payoff_t is not None and t >= payoff_t + TAIL:
        break
    if not alive.any() and t > 3:
        break
    if winner is None and alive.sum() >= 2 and all(((p[i, 0] >= FINISH_X) if FLTR else (p[i, 0] <= FINISH_X)) and p[i, 1] > FINISH_Y - 200 for i in range(NM) if alive[i]):
        print("arrive", round(t, 2))
        break
    if t > 85:
        break

if ff:
    ff.stdin.close(); ff.wait()
outs = [round(e[0], 1) for e in events if e[1] == "out"]
print("seed", SEED, "outs", outs, "by", smash_by)
print("finish", finish_t and round(finish_t, 2), "payoff", payoff_t and round(payoff_t, 2),
      "duration", round(t, 2), "winner colour", winner is not None and int(colour[winner]), "alive", int(alive.sum()),
      "presses", NPRS, "course end", int(COURSE_END))
print("music", song.recipe_str())

if not SIM_ONLY or AUDIO_ONLY:
    bk = np.array(build_keys)
    def build(tt):
        return float(np.interp(tt, bk[:, 0], bk[:, 1]))
    song.render(AUDIO_OUT, t, build=build)
