# Ideas & learning log

Running notes from researching what works in ball / physics-simulation shorts. Add a dated section every run
(2–5 bullets: new formats seen, hooks, what drove views). Use them as inspiration for ORIGINAL concepts in our
neon style — never copy a specific video, its characters, names or melodies.

## 2026-11-18 — first research pass
Sources: knowyourmeme "Will the Ball Escape? / Ball Bouncing Brainrot", satisfyinglabs.com, tellter.com/projects/balltok,
YouTube "The cage SHRINKS every bounce..." (0sGLtcen3vo).

What drives views
- Escalation with an obvious end state (count / size / speed grows) + a question in the title ("Will it escape?", "until it's full").
- Sound synced to every bounce; a melody that becomes clearer as it speeds up is the biggest known hook (KYM examples 38M–67M views).
- Series framing ("Follow so you don't miss tomorrow's simulation", "Day N of …") and comment bait: named teams, "who wins?", "guess how many".
- Climax must land inside the clip (our payoff at 55–65 s fits), endings: escape, trap/cage breaking, survivor reveal.

Mechanics worth turning into our own concepts (family in brackets)
- Shrinking cage: each wall hit pulls the walls inward — "how long can it last?" [shrinking-arena]
- Ball grows / speeds up every bounce until it fills the arena [growing-ball]
- Escape spawns 2 new balls; regenerating rings that delay the escape [escape / ring-break] — done 11-18 (Ring Escape)
- Every ball–ball collision births a new ball until packed [wall-split variant]
- Spikes on the wall: balls stick and become obstacles, so each attempt takes a new route [new: sticky-spikes]
- Timed freeze: each ball has N seconds to escape, frozen balls become obstacles that reshape the arena [new: freeze-maze]
- Team battle with cut lines / territory, last colour standing wins — viewers pick a side [color-battle]
- Each bounce draws a glowing line from wall to ball until a web/mandala forms [trails]
- Black hole in the centre eats balls; only those that slip through a gap survive [orbits]
- Multiplier zones (x2 / x5 bands) on a spiral or ring [new: multiplier-zones]
- Merge ladder: two same-size balls merge into a bigger one, final giant ball breaks the container [new: merge-ladder]
- Crusher jaws squash balls which split; the trap breaks at the end [slicer variant]
- Bounces reveal a hidden picture / shape (keep it abstract or geometric, no logos/characters) [converge]

Title patterns that work: "[thing] [verb] every bounce…", "Can one ball …?", "until it's completely full",
"Which colour wins?", "Guess how many …", "Day N of …".

## 2026-11-18 — feedback from the user
- Rejected 'Shrinking Cage' (shape changed triangle→hexagon and balls appeared on hidden size thresholds): changes without a visible cause feel random. Every change needs a rule the viewer can see.
- Replaced with 'Merge Ladder' (dropper on the beat + same-size balls merge): both rules are obvious within 2 seconds.


## 2026-11-18 (evening run) — research + numbers
Sources: ballengine "viral growth blueprint" (funcirclegames.pages.dev/blog/viral-growth-blueprint-tiktok-satisfying-content),
ballengine Accumulate/spawner mode (funcirclegames.pages.dev/modes/spawner), korpi.ai/best-ai/ball-escape-ring,
kottke.org "Randomly bouncing balls arrange themselves into satisfying patterns", funcirclegames.pages.dev/help/simulation-modes/drawer-mode.
- Our first numbers: Ball x2 (11-17) on IG 154 views, avg watch 8.8 s of 65 s → most people leave in the first ~10 s.
  The first 10 s need a visible event every 1–2 s (first spawn/bounce inside 1 s, early events dense), not just a slow build.
- Spawner tools list the common "new ball" triggers: wall hit, balls touch, split, steady drop, escape, count to goal, merge numbers.
  "Balls touch → new ball" is the one we haven't done → 11-19 am Kiss Spawn (with a visible charge ring so growth stays readable).
- Retention diagnosis rule of thumb: drop in 1st second = hook, mid-video sag = pacing, drop before the end = payoff too late.
  Keep the payoff ≤ 62 s and make the 20–40 s stretch the busiest-changing part.
- "Drawer"/trail modes (ball path left as light) + "patterns from bouncing" are a separate satisfying genre: the art itself
  is the reward even before the climax → 11-19 pm String Orb (growing ball whose path draws a rosette).
- Caption hooks that keep showing up: "wait for the last bounce", "will it escape in time?", "which colour wins?", "wait for the overflow".

## 2026-11-18 (evening) — user feedback
- Said the 2nd video of the day felt lower quality than the 1st; asked for a slicer: a blade moving repeatedly inside the circle, every cut splits a ball into two smaller ones, start BIG.
- Built 'Blade Cut' (replaces 11-19 pm String Orb). Learned: cut rate is driven by pieces crossing the blade, not blade speed → tune piece speed + blade energy; an energy-based pendulum that eventually loops over the top gives a natural visible escalation.
- User on Blade Cut v1: 'too out of place, badly made'. What was wrong: grey stick blade that didn't match the neon look, rainbow generation colours (noise), 470 crumbs, pieces piling up along the blade. v3 fixes: neon laser blade in the same glow language as the ring, one colour family (blue→mint), ONE big hero ball at the start (like Ring Escape's single ball), visible half-disc split animation, no pile-ups. Benchmark the user likes: Ring Escape — clean structure, one clear rule, few elements, steady escalation.
- Research: viral 'A spinning paddle doubles every ball it touches' short (youtube.com/shorts/pY7NhfIRwP0); ViralBalls' 10 modes (classic rings, accumulation/freeze, multiply, lines, paint %, target order, grow, shatter HP walls, colour match, portals) — viralballs.com/en.
- User: drop the slicer entirely ('too awkward'); make videos with the feel of Ring Escape (13 neon rings). Their favourite so far = Ring Escape. Lean on its structure (one ball, nested neon layers, escape → break → +2 balls, zoom out, sealed final layer bursts) and vary arena shape / palette / music / twist. Made Hex Escape for 11-19 18:00.

## 2026-11-19 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); YouTube Shorts "What happened in the end? 😳" (youtube.com/shorts/P0H8Pv7aAFw),
"sounds familiar 🤔" (youtube.com/shorts/e6ZImW6HeWc), "What sound are balls making?" (youtube.com/shorts/lDoadSgwjlk),
"Can the Ball Beat the Shrinking Circle?" (youtube.com/shorts/CPw2d5chCtg); ballengine trail mode (main-copy.funcirclegames.pages.dev/modes/trail).
- IG numbers (~36–46 h): Ring Escape 2,218 views / 36 likes / avg watch 20.2 s / skip 29.7%; Merge Ladder 2,358 views / 8 likes / 14.6 s / skip 37.2%;
  Ball x2 158 views / 8.9 s / skip 40.6%. Escape = ~4.5x the likes per view and +40% watch time; merge reaches as many people.
  → keep escape as the quality benchmark, but merge-ladder earns a variation too. TikTok still reports 0 views for all posts (check the account).
- Lowest skip rate = structure visible in frame 1 (13 rings) + motion in the first second. Every opener should show the whole "machine" at once
  and have a first event (swallow / merge / escape) inside ~1 s.
- Title trend on ball sims: mystery questions that invite comments ("What happened in the end? 😳", "Sounds familiar 🤔", "Do you know this one?")
  and versus framing ("Can the ball beat …?"). Use "vs" + a question; ask viewers to pick a side in the first comment.
- Trail modes: short coloured trails make curved paths (gravity) readable; long rainbow trails on many balls wash out to grey → keep trails short, per-ball colour.
- New this run: [orbits] Black Hole (horizon grows with every swallowed ball, r ∝ M; tide tears the ring) and a merge-ladder variation
  with two teams that can't merge with each other (Merge Duel, "teal or amber?").

## 2026-11-19 (late) — user feedback
- The zigzag crack strokes on the heated wall (Merge Duel capsule bottom, Black Hole ring, also used in Merge Ladder / Break Through) look cheap and alien to the neon look — never show them again. Tension = red heat + glow pulse + shake only. Re-rendered both 11-20 videos without them (DRAW_CRACKS = False).

## 2026-11-20 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); BallEngine escape-mode help (funcirclegames.pages.dev/help/simulation-modes/escape-mode);
UMD LecDem "Animation highlight: pendulum waves" (lecdem.physics.umd.edu/tools-and-resources/lecdem-blog/460-animation-highlight-pendulum-waves-blog.html);
Wolfram "Pendulum Waves" (demonstrations.wolfram.com/PendulumWaves/).
- Numbers (IG, 1–3 days): Ring Escape 2,233 views / 37 likes / 20.2 s avg / skip 29.7%; Hex Escape 2,207 / 10 / 17.6 s / 31.1%;
  Merge Ladder 2,386 / 9 / 14.5 s / 37.4%; Break Through 226 / 2 / 11.4 s / 42.9% (flop). YouTube finally reports: Ball x2 1,074 views
  (8 s avg), Ring Escape 813 views (16 s avg). Escape is consistently the best for watch time; ring-break (bricks) didn't land — rest it.
  TikTok still reports 0 views on every post → the account/connection needs checking.
- Escape tools now ship gap patterns (spiral, staggered, opposite), alternating rotation, shrink mode and time-trial clocks. Our own new
  twist instead: COLOUR GATES — the ball changes colour on every bounce and can only pass the gate of its own colour (near misses on the
  wrong colour are the tension). → 11-21 am Colour Gate.
- Pendulum waves: periods chosen so ball n makes exactly (K+n) swings in one cycle → patterns (wave, snakes, 2/3/4 interleaved groups,
  chaos) and a guaranteed full realignment at the cycle time. Perfect for our rules: every change has a visible cause, the payoff is pure
  physics and can be placed exactly on a bar, and the video loops by itself. → 11-21 pm Pendulum Wave (top ball's period = 1 bar).
- Escape-mode presets suggest 10–15 rings with large gaps for "quick breakout", 30–50 rings with small gaps for long tense runs — our
  12 rings + slow-opening gaps sit in the quick-breakout zone, which matches the 55–65 s payoff.

## 2026-11-21 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Know Your Meme "Weapon Ball Battles" (knowyourmeme.com/memes/weapon-ball-battles-earclacks);
BallEngine Shorts generator page (funcirclegames.pages.dev/youtube-shorts-generator); jimmylol "The bouncing ball project" devlog
(jimmylol.itch.io/the-bouncing-ball-project/devlog/853575/new-mode); integral-pixels "Ultimate Galton Board" (integral-pixels.itch.io/ultimate-galton-board).
- Numbers (IG): Merge Duel 2,271 views / 11 likes / 16.8 s avg / skip 31.0% → merge-ladder keeps the highest reach and now good watch time too.
  Black Hole 1,458 / 23 likes (best like-rate after Ring Escape) but 10.9 s avg and 42% skip → the rule is loved, the opener was too slow/empty.
  YouTube: Ring Escape 1,277, Ball x2 1,120, Merge Ladder 1,069, Hex Escape 1,033, Break Through 1,017, Black Hole 105 (new). TikTok: still 0 views on every post.
- Versus + escalation series are the big growth engine in ball battles: two circles, each hit upgrades the attacker (more damage / more spin), titles
  "A 🗡 VS 🛡 B" with emojis between the names, and tournament / "training arc" episodes that give a reason to follow. → use "X vs Y" titles and
  pick-a-side first comments; consider a recurring league format later (original names only).
- Vendor guidance from ball-sim generators: escalate (speed / size / count) so viewers don't drop mid-video; silent clips underperform; "rhythmic"
  modes play the next note of a melody on every collision; mode hooks are one-liners ("One ball becomes hundreds", "Break out through the rings").
- "Tiny difference → chaos" (many copies started 0.000001 apart) is its own satisfying genre with built-in comment bait ("which colour survives?").
  Learned while building One Survives: a ball in a round ring (even with gravity) is almost regular — the copies stay glued together for 30+ s and then
  leave all at once. Convex pegs inside the ring (Sinai-billiard style) make the split start within ~2 s and give a smooth spread of exits.
- Grow-on-every-wall-hit and Galton boards keep appearing as evergreen modes; Galton is "relaxing" rather than tense — would need a twist + payoff.

## 2026-11-22 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); BallEngine Escape Mode help (funcirclegames.pages.dev/help/simulation-modes/escape-mode) and
viral sharing tips (funcirclegames.pages.dev/help/social-and-sharing/viral-sharing-tips); WaveSpeed bouncing-ball video maker
(wavespeed.ai/free-tools/bouncing-ball-video-maker); App Store "Idle Ball Escape: Smash Rings" (apps.apple.com/us/app/idle-ball-escape-smash-rings/id6759967969).
- Numbers (IG): Colour Gate flopped (250 views, 11.7 s avg, 42.7% skip) while Ring/Hex Escape hold ~2.2k and 17–20 s → the escape
  structure works, but the twist must be readable in the first second without explanation (colour cycling + matching gates wasn't).
  Pendulum Wave got reach (2,393) but the weakest watch time (9.9 s, 41.6% skip) → calm, non-escalating concepts lose viewers early.
  YouTube: Merge Duel 1,129, Colour Gate 493 (15 s avg). TikTok: still 0 views on every post.
- Escape tools keep adding variants: shrink mode (rings close in until they break), time trial (+5 s per ring), gap patterns
  (spiral / staggered / opposite), and "progressive break stages" — the break SOUND changes as more rings are gone. Our own twist
  today: every wall hit makes a ball bigger and it must still FIT the gap (too-big balls bounce off the gap edges) → 11-23 pm Grow Escape.
- Vendor viral tips map modes to goals: suspense = escape, visible progress = counters, build-up = spawner, payoff = breaker,
  calm = drawer/wave. Calm mechanics need a progress goal + payoff on top → 11-23 am Bell Curve: a Galton board (calm) with a
  dashed target curve to fill, a live counter, rising drop rate and a floor that gives way under the weight.
- Generators ship "ring escape", "split on every bounce" and "piano bounce" as their core scenes (notes on every bounce,
  seed-picking for a good run); the idle game "Idle Ball Escape" combines escape rings with GRAVITY → future escape variation:
  gravity + rotating rings, the ball has to bounce its way up and out.

## 2026-11-23 (early) — user feedback
- Grow Escape (escape variation: balls grow on every wall hit) was rejected before posting: "it's the same video with only the song changed".
  A rule tweak inside the same 12-ring look does NOT count as a new video for the user — escape variations need a clearly different
  arena/structure, or rest the family for a while. Replaced 18:00 with Gate Race (new marble-race family, scrolling course, elimination gates).
- The user liked Bell Curve (plinko): dense gravity piles, colour strata, a target to fill and a weight-driven payoff.

## 2026-11-23 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Ball Chaos – Visual Playground (apps.apple.com/us/app/ball-chaos-visual-playground/id6479562631);
ballsimulator.com "How to create viral bouncing ball videos" (ballsimulator.com/en/blog/how-to-create-viral-bouncing-ball-videos/);
kottke.org "The ball is its own video" (kottke.org/24/11/0045638-ive-seen-a-lot-of); jimmylol devlog (jimmylol.itch.io/the-bouncing-ball-project/devlog).
- Numbers (IG): Merge Spin 2,487 views / 18 likes / 19.3 s avg (2nd-best watch time after Ring Escape) and One Survives 2,642 views (best reach,
  13.6 s avg, 33% skip). Merge-ladder is now the most reliable family (4 posts, all 2.3–2.5k, 14.5–19.3 s). Pendulum Wave keeps the weakest
  watch time (9.9 s). YouTube still only reports up to 11-21 (Colour Gate 493). TikTok: 0 views on every post — the connection/account needs a look.
- Generator vendors now ship "Accumulation" (balls freeze in place and become part of the arena) and "Infinite Loop" (perfect loop = retention)
  as headline modes; apps add "Square Race" obstacle courses and "Music Square" (rhythm-synced motion). → our own take on accumulation:
  freezing balls grow a 6-fold mirrored SNOWFLAKE (diffusion-limited growth: drifting balls stick on touch, the crystal copies each one six ways);
  the arms naturally grow toward where the balls come from, so the vents decide the shape. Payoff = frost wedging: an arm touches the ring → ring splits.
- Learned while tuning Snowflake: with 12-fold copies, ~90 real freezes are enough to reach the ring — the launch rate must start very low
  (every other beat) or it's over in 30 s. A frozen copy that lands past the ring must be clamped onto the ring (not skipped), otherwise the
  crystal stalls just short of the wall and the payoff never comes.
- Merge variation that looks new: a TILTED sieve splitting the capsule (pegs with gaps): small balls rain through, big ones roll to the low end
  and pile up; a flat sieve clogged in ~20 s and stopped the sorting — tilt keeps the upper part open so the sorting stays visible to ~45 s.
  Two-stage payoff with a visible cause each: the sieve snaps under the packed top pile, the avalanche's impact breaks the floor on the next bar.
- Engagement idea from reviews of ball apps: viewers ask for "balls that split after escaping" and "a sound on every escape" → sound design per
  event (tick on freeze, chime every few) keeps dense moments readable.

## 2026-11-24 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Jelle's Marble Runs wiki "Marble Survival 100" (jellesmarbleruns.fandom.com/wiki/Marble_Survival_100);
Know Your Meme "Treadmill Racing" (knowyourmeme.com/memes/subcultures/treadmill-racing); "Dot Battle – a Javascript physics toy"
(sheep.horse/2025/10/dot_battle_-_a_javascript_physics_toy.html).
- Numbers (IG): Gate Race (marble-race, 11-23 pm) = BEST average watch time so far (20.6 s, skip 30.9%, 2,480 views, 21 likes), ahead of
  Ring Escape (20.1 s). Bell Curve 2,364 views / 15.0 s / 39% skip (ok reach, average watch). One Survives keeps the best reach (2,774).
  → marble-race earns a variation; a clear "who's out next" elimination structure holds people. YouTube still only reports up to 11-21; TikTok 0 views.
- Elimination ladders keep audiences for months: Marble Survival 100 = one race a day, bottom two cut after each event, single elimination at the
  end, numbered "Race N" chapters. Treadmill racing titles state the stakes up front ("FIRST TO FALL OFF LOSES!", "Guess who wins").
  → 11-25 pm Lift Laps: a looping one-screen course, the last marble to finish each lap drops through a trapdoor; stakes readable at a glance.
- Physics battles with no narration ("Who will win?") let viewers work out the rules by watching, like a sports announcer (Dot Battle: colour
  armies, x2/+4 chutes, damage on contact). → 11-25 am Colour Cycle: three colours in a cycle (pink>gold>cyan>pink), explained only by a
  3-dot legend with arrows; contact converts.
- Learned while building: pong-wars-style territory painting is self-balancing (a small territory has more frontier per ball, so it paints and
  splits faster) — 4 teams never finished in 80 s, even with split-on-paint, pop-on-painted-tile and annihilation rules. Cyclic dominance on contact
  gives big swings (a colour can drop to 3 balls and come back) and a built-in plot twist: when one colour dies, the colour that beats the
  current LEADER takes everything (11-25 am seed: pink led 104-16 and still lost to cyan).
- Looping courses: a lift that only pushes marbles up must not overlap the "not yet in the lift" wall clamp, or marbles pile up at the entrance;
  open the trapdoor only once the last marble reaches the final ramp, otherwise faster marbles on the next lap fall through it.

## 2026-11-25 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); ballsimulator.com "10 pro tips to make your bouncing ball videos go viral"
(ballsimulator.com/en/blog/10-pro-tips-to-make-your-bouncing-ball-videos-go-viral/) and "How to create viral bouncing ball videos"
(ballsimulator.com/en/blog/how-to-create-viral-bouncing-ball-videos/); Tellter BallTok (tellter.com/projects/balltok);
Bustle on bottle-rolling ASMR psychology (bustle.com/life/bottle-rolling-videos-tiktok-psychology-asmr); almanac.com/calendar/date/2026-11-26 (Thanksgiving).
- Numbers (IG): Merge Sieve 2,359 views / 17.8 s / 33% skip (merge-ladder stays the most reliable family); Snowflake 2,275 views / 20 likes but only
  11.7 s and 39% skip — like Pendulum Wave, a calm "growing art" build gets likes but loses viewers early. Gate Race keeps the best watch time (20.7 s).
  YouTube now reports up to 11-22 and ranks differently from IG: Merge Duel 1,395, Break Through 1,355 (an IG flop!), Pendulum 1,349. TikTok: still 0 views on every post.
- Three hooks named in the Bustle piece: non-human motion, uncertainty over whether the object BREAKS, and a promise of transformation.
  → 11-26 am Glass Floors puts a "will this one hold?" question on every floor (visible strength = glass thickness, heat/sag as the pile grows);
  11-26 pm Feast is pure transformation (four tiny orbs → one orb that fills the ring).
- Vendor tips: start with the ball already moving toward the first obstacle (no slow intro), calibrate the climax so the peak lands inside the clip,
  rotate modes by weekday. "Expansion" (grow until it fills the frame) and "Accumulation" are standard modes — our twist on expansion is competitive:
  orbs eat leaves blown in on the beat and the clearly bigger orb swallows the smaller (agar-style), so viewers can pick a colour.
- Learned while building: with AREA-based growth the rivals' size ratio drifts back toward 1 (stalemates, nobody can swallow anyone); adding a fixed
  RADIUS per leaf + "bigger sweeps more" makes the leader pull away, so eliminations happen — and the early leader can still lose (11-26 pm seed:
  plum ate two rivals at 17 s, then got swallowed by cranberry at 43 s).
- Deep gravity piles (400 balls) need a position-based solver (8 projection passes + a little damping on resting contacts), otherwise the pile
  compresses and "boils"; a tiny random offset at the side walls stops impossible vertical columns of balls standing against a smooth wall.

## 2026-11-26 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); "Majority Rules" marble race (cyanbeast01.itch.io/majority-rules); "Last Marble Wins"
(app.cinevva.com/arcade/last-marble-wins); Spin Striker app (apps.apple.com/us/app/-/id6749786592); "Viral YouTube Video Trends, November 2026"
(blog.mean.ceo/viral-youtube-video-trends-november-2026/).
- Numbers (IG): Lift Laps (marble-race) = BEST reach so far (3,306 views) and the LOWEST skip rate (28.4%), 18.0 s avg; Gate Race keeps the best
  watch time (20.7 s). Marble-race is now the strongest family on IG for both reach and holding people. Colour Cycle got the MOST likes ever (39,
  2,292 views) but only 12.7 s / 42.9% skip → "pick a side / who wins?" earns likes, the opener needs a faster first event.
  YouTube ranks calm loops differently: Snowflake 871 views, 13 likes, 3 comments and an average view of 85 s (people loop it). TikTok: still 0 views.
- Staged knockouts keep a field narrowing in visible steps (Majority Rules: 27 marbles, 6 legs with 2–3 qualifying slots each); "Last Marble Wins"
  inverts the race rule (the LAST to cross wins); Spin Striker's race mode = race to the bottom by breaking barriers, with a clean "simple view" for
  screen recording. → 11-27 am Knockout Duels: a physical 8-marble BRACKET, raced as 1-v-1 duels; a flip gate at the finish (the first marble falls
  through and knocks the flap shut, the second rolls over it into the pit), the winner rides a glass tube up into its next bracket slot.
- Hook rule of thumb for Shorts: one outcome, one tension point, one curiosity gap, and a payoff the visuals promise. → 11-27 pm Hot Potato (new
  family): one bomb, a visible fuse arc that always runs out on the beat (tension point), "who is holding it at zero?" (curiosity gap); touching
  passes it, the holder pops, survivors grow, 10 → 1.
- Learned while building: in a bracket every duel must start the moment the previous one is decided (not when its loser is gone), and the finish
  gate must stay shut until that loser has passed — otherwise either 4 s of dead time per duel or both racers of the next duel drop into the pit.
  Pegs closer than one marble-width to a wall trap marbles forever (keep wall gaps > 2·r + peg r).

## 2026-11-27 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); BallEngine mode catalogue (ballengine.app/ball-simulator); ViralBalls "Ball Bouncing Simulator"
blog, 2026-03-10 (viralballs.com/en/blog/ball-bouncing-simulator-free-online-physics-sandbox); Loop Physics release "One ball becomes chaos"
(github.com/hthkrksy54-dotcom/Yt/releases/tag/sims-20261016-multiply-3).
- Numbers (IG): Lift Laps (marble-race) jumped to 5,061 views — twice any other post — with the lowest skip (27.2%) and 5 saves; Glass Floors
  (chain-reaction) got the MOST likes ever (47) with 18.6 s avg and 30.6% skip. The two best families right now: marble-race for reach,
  "will the glass hold?" for likes. YouTube still only reports up to 11-25 am; TikTok still reports 0 views on every post.
  → 11-28 am Glass Bridges combines both: a marble race where every glass bridge carries one marble fewer than are still racing (glowing pips);
  each marble that rolls over uses up a pip, the last one breaks through into a catch-bin.
- Generator catalogues now list "multiplier gates flood the arena until the glass breaks", "glass tower" and "balls battle down to one winner"
  as headline modes — every mode is sold with a definite end point ("until …", "down to one …"). → 11-28 pm Multiplier Rain (new
  multiplier-gates family): three sliding neon gates with PIPS instead of text labels (x2 / x3 / x2); a ball that falls through takes the gate's
  colour, through all three = gold (x12); the very first ball goes through the gates so the multiplying is clear inside 1 s; the tank fills
  with colour strata and the floor gives way under the weight.
- Mode lists keep the same core (escape rings, accumulate, multiply, HP-brick shatter, colour match, portals, increasing bounciness);
  portals and colour-match are the least used → candidates for a future original twist (e.g. portals that swap two marbles mid-race).
- Loop Physics posts every few hours with one-line hooks ("One ball becomes chaos – every bounce adds another"), every bounce playing the next
  note of a public-domain melody, and a "What would you change?" call to action → first comments that ask viewers to change a rule.
- Learned while building: collapsing a whole bridge drops the tight pack too (3–4 marbles fell at once on the first bridge) — only the spot under
  the extra marble should give way (a marble-sized hole, the rest of the glass stays). In the position-based solver, moving a freshly split ball
  sideways must also move its previous position, otherwise the shift turns into a huge sideways speed (clones flew across the tank).

## 2026-11-28 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Suika++ devlog "a new mode with an enclosing space, variable strength drops and shape swapping"
(itch.io/devlog/628090/suika-a-new-mode-with-an-enclosing-space-variable-strength-drops-and-shape-swapping); Balls Royale devlog "New version,
new game mode" (darkcodelight.itch.io/balls-royale/devlog/863797/new-version-new-game-mode); Tabcut "marble racing for the TikTok Creativity
Program" (tabcut.com/blog/post/i-found-the-perfect-niche-for-tiktok-creativity-program-marble-racing).
- Numbers (IG): Knockout Duels (marble bracket) = BEST average watch time ever (24.3 s, skip 28.7%, 3,343 views, 3 saves); Lift Laps keeps
  climbing (6,057 views). Hot Potato got the HIGHEST skip so far (44.9%, 13.0 s) — like Colour Cycle and Pendulum, zero-gravity ring battles
  lose people in the first 3 s even with an elimination hook; gravity machines/courses hold. YouTube: Glass Floors 1,219 / 11 likes, Gate Race
  now 1,133 (was 13). TikTok: still 0 views on every post. Marble-race is at 4 of the last 14 → rests tomorrow.
- Suika++ adds pressure from the ARENA itself (the floor keeps rising unless you merge fast). Our own take: the arena wears out under the
  balls — every bounce makes the tile thinner (thickness = bounces left, red = last one), last ball still bouncing wins → 11-29 pm Last Bounce
  (new floor-survival family, three floors, bounce period locked to 2 beats so the landings are the melody).
- Obstacle-course and marble-race creators stack small sound cues (countdown before the start, a bounce SFX on every hit) and keep the music
  original/royalty-free — matches our rule: notes on bounces, sfx for actions, own music engine.
- Chain-reaction variation for the morning (Glass Floors had the most likes): shishi-odoshi tipping cups with VISIBLE counterweights — a cup
  tips when the balls out-weigh its counterweight (real torque), pours into the next cup, swings back; the basin has the biggest one → 11-29 am
  Tipping Cups.
- Learned while building: the lever pivot must sit BELOW the load (with the pivot at mid-height a cup finds a half-tipped balance and never
  pours), the counterweight hangs a little below the pivot so an empty cup always swings back, and a flared outer wall pours at ~60°. Feed
  every cup near its outer lip, otherwise the stream hits the back of the tipped cup and flies off. For moving walls decide the side per wall
  from the ball's previous position (polygon membership pushed balls in the open top out through the wall). Wear-based eliminations cluster
  at the end; a thin top floor + thicker lower floors spreads the falls, and the landing test must also catch balls pushed into a floor by a
  collision (they fell through solid tiles).

## 2026-11-29 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Bloxy Marble Racing update log (devforum.roblox.com/t/bloxy-marble-racing-update-log/3892898);
Marble Music Race devlog #1 (code-artist.itch.io/marble-music-race/devlog/967128/-devlog-1-welcome-to-marble-music-race-);
Jelle's Marble Runs wiki "Marble League Showdown 2024 Event 3: Short-track" (jellesmarbleruns.fandom.com/wiki/Marble_League_Showdown_2024_Event_3:_Short-track);
BallEngine on Product Hunt (producthunt.com/products/fun-circle-games).
- BREAKOUT: Glass Bridges (11-28 am, marble race + glass that carries one marble fewer than are racing) = IG 24,091 views / 226 likes / 10 saves,
  avg watch 35.7 s, skip 21.1% — 4x our previous best reach and the best watch time + lowest skip ever. Multiplier Rain (same day pm) 2,469 / 14.1 s.
  Lift Laps keeps growing (7,348) and Knockout Duels 4,213 / 25.4 s. → marble race + a visible "will the glass hold?" rule is our strongest formula.
  YouTube still only reports up to 11-25 pm; TikTok still 0 views on every post (the connection/account needs a look).
- Inverted stakes are a cheap, readable twist on a known format ("Last Marble Wins" last week; mission rules like "pass the gates in order" in
  Bloxy Marble Racing): → 11-30 am "Don't Be First": every glass hatch drops the FIRST marble into a one-marble pocket where it plugs the hole and
  becomes the road for everyone behind; the leader wears a red ring, so every overtake is bad news.
- Racing games reward drafting (2+ s behind another racer = boost) and stack small sound cues per item; Marble Music Race lets the LEADER's music take
  over the soundscape → idea for later: the race leader's colour decides the lead instrument (switches on overtakes, snapped to the bar).
- Short-track format: a timed rotating field, rank by laps, heats → semis → final with marbles shown as "OUT" → idea: a 30-second lap sprint per heat.
- Learned while building: a plug that sits even 4 px below the road line is a dip a slow marble can never leave on a 7° ramp — the plug's top must be
  1–3 px ABOVE the line (tiny hump). Hills must START on a crest (cos²), otherwise the entry point is a valley against the wall.
  Erosion (pm): pegs that wear with every hit turn a Galton board into a canyon — big pegs (r 11) made the board clog (nothing landed for 8 s);
  r 8 → 3 and stronger gravity keep the flow lively, and smaller pegs spread the wear into a widening V instead of a single zipper.

## 2026-11-30 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); WaveSpeed marble race simulator (wavespeed.ai/free-tools/marble-race-simulator);
"100 Countries Marble Elimination" production plan (secure-show.pages.dev/d/doc_mnmabhcl_c4a8a1bf); Ball Chaos – Visual Playground
(apps.apple.com/us/app/ball-chaos-visual-playground/id6479562631); Jelle's Marble Runs store (jellesmarbleruns.com).
- Numbers (IG): Glass Bridges keeps growing (30,080 views / 302 likes / 15 saves, 36.1 s avg, 21.2% skip). Tipping Cups (chain-reaction, 11-29 am)
  = 6,456 views / 50 likes, 25.9 s avg, 22.5% skip → 2nd-best skip ever: gravity machines with a visible "will it hold / tip?" rule hold people
  like marble races do. Last Bounce 2,596 / 16.1 s, Multiplier Rain 2,492 / 14.1 s. YouTube: Glass Floors 1,245, Glass Bridges 1,147,
  Lift Laps 1,072, Tipping Cups 1,027; Duels / Hot Potato / Feast stalled at ~300. TikTok: still 0 views on every post.
  Marble-race is at 4 of the last 14 → rests until 12-02. → 12-01 am = chain-reaction variation, pm = new family.
- Marble tools sell "a winner every time" + seed replay + "end when the winner or top 3 finish"; the elimination plan stages a 100 → 1 field
  through themed legs with a 0.25x slow-motion replay of the final 2 s and "comment your country" → idea for a later marble race: slow-mo
  replay of the photo finish in the tail (it also loops back).
- Ball-sandbox app reviews ask for escapes with particles on exit and layers that delete with a sound; the app's own headline modes are
  "Square Race", "Music Square", "League" → league / season framing keeps coming up (relegation after each event in Marble League).
- Our own twists today: champagne-tower OVERFLOW (a pyramid of glasses, each full glass pours over its rim into the two below; middle fills
  first, edge glasses last → "which glass fills last?") and a SOFT-BODY family: a rubber balloon on a tap that stretches thinner and redder
  under the weight until it rips (every change has a visible cause: weight → stretch → tear).
- Learned while building: granular overflow needs short, almost vertical spout lips (sloped chutes launched balls past the glass below and
  bridged the gap between neighbours); edge spouts need a stop tab. For the balloon, light explicit springs + positional ball contacts
  inflated the membrane until it exploded — heavy-inertia / light-weight nodes, per-node averaged contact pushes and a "tap pressure" push in
  the neck (otherwise balls back up out of the nozzle) make a stable rubber that stretches with load. A spawn guard at the dropper mouth
  stops balls being spawned into each other (they shot up off-screen).

## 2026-12-01 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Matthias Wandel "Marble elevating wheel" (sentex.ca/~mwandel/marbles/wheel.html);
Ball Chaos – Visual Playground (apps.apple.com/us/app/ball-chaos-visual-playground/id6479562631); Jelle's Marble Runs "About the Series"
(jellesmarbleruns.com/?p=31).
- Numbers (IG): Don't Be First (inverted marble race, 11-30 am) = 5,303 views / 64 likes / 5 saves, avg watch 30.5 s — 2nd-best watch time
  ever after Glass Bridges (36.1 s, now 30.5k views). Erosion (plinko, 11-30 pm) 2,477 views / 13.0 s but a low 28.4% skip → the opener hooks,
  the calm Galton middle loses people. Tipping Cups keeps climbing (7,425 / 26.2 s). Marble races with a visible glass rule hold 3 of our
  top 4 watch times. YouTube still only reports up to 11-28 pm; TikTok still 0 views on every post.
- Real marble machines lift marbles with WHEELS: two gear-linked wheels stacked so gravity carries marbles from the top of one into the
  next; throughput peaks around 25–30 rpm and above that centrifugal force stops marbles leaving. → 12-02 am Ball Mill (new "wheel" family):
  two overbalanced bucket wheels in a cascade — weight on one side = torque, heavier = faster; the lower wheel starts the moment the first
  spill lands in it; strata fill a basin with trapdoors.
- League formats keep the field shrinking by rule (Marble Survival drops one team per round, Marble League relegation), and sandbox users
  ask for layers that delete with a sound. → 12-02 pm Collapse Bridges: the LEADER decides — when it rolls off a bridge the bridge
  collapses from the back; glass thickness shows how long each bridge holds, and it gets thinner every bridge.
- Learned while building: a single collapse rule gives a window of (hold time + bridge length / speed), but the start funnel spreads the
  pack ~1.5 s by the first bridge, so a uniform rule wiped out 5 marbles at once. Graduated glass (holds 1.6 s → 0.15 s, drawn as
  thickness) spreads the outs over the race, and the last bridge must be the thinnest so the duel is decided right at the finish line.
  Wheels: the lower wheel has to sit with its descending side right under the upper wheel's spill point (first try it missed and never
  turned); stray balls batted off the bucket tips need side rails into the basin; a frictionless pile levels out like a fluid, so
  "completely packed" is measured as every column of the basin reaching the dashed line.

## 2026-12-02 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); UPI "Marble Tsunami machine features 11,000 rolling marbles"
(upi.com/Odd_News/2015/06/02/Mesmerizing-Marble-Tsunami-machine-features-11000-rolling-marbles/6411433255456/);
Anijam "YouTube Shorts Trends 2026" (anijam.ai/blog/youtube-shorts-trends/); BallEngine shorts generator
(funcirclegames.pages.dev/youtube-shorts-generator).
- Numbers (IG): Glass Bridges 30,763 views / 307 likes (36.1 s avg) still leads; Lift Laps 8,384, Tipping Cups 7,505 (26.1 s, 22.5% skip),
  Don't Be First 6,200 / 72 likes / 7 saves (30.9 s). Overflow Tower (12-01 am) 2,552 / 18.8 s; Ball Balloon (12-01 pm, soft-body) is the
  weakest start in two weeks: 1,302 views, 7.2 s avg, 43.9% skip → a slow, single-object stretch with no "who/which" question loses people
  in the first seconds. YouTube reports up to 11-30 am (all ~1,000 views, avg 14–22 s). TikTok still 0 views on every post.
- Big real marble machines sell on SCALE + a mix of mechanisms in one build (tip-overs, seesaws, levers, funnels) and on the sound of
  marbles on bells/woodblocks → 12-03 am Spring Scales: hanging spring scales whose hook sinks toward a fixed pin (the gap is a live
  gauge), trapdoors release on contact, heavy dumps overshoot the next spring → early chain trips.
- "Transformation endings" (establish a look, reveal on a beat) and "hook in the first 2–3 s" keep coming up; BallEngine's modes all
  promise an end state in the title ("until the final form", "down to one winner"). Our preload trick (machine mid-cycle at t = 0, first
  chain inside 4 s) is the hook; the title must name the end state.
- New physics domain → 12-03 pm Gas Piston ("pressure" family): a free piston floats on a gas of neon balls; each injected ball raises it
  (ideal gas, height ~ N at constant pressure), a live gauge measures the hits; once the lid stops the piston the gauge climbs into the red
  and the lid blows. Educational angle ("this is how pressure works") is untested for us — watch saves/shares.

## 2026-12-03 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Jelle's Marble Runs wiki "Marble League 2023 Event 13: Elimination Race"
(jellesmarbleruns.fandom.com/wiki/Marble_League_2023_Event_13:_Elimination_Race); Matthias Wandel "Binary marble adding machine"
(woodgears.ca/marbleadd/build.html, woodgears.ca/marbleadd/index.html); Make: "Math Monday: Marbinary Counter"
(makezine.com/2017/09/25/math-monday-marbinary-counter); CMU 16-223 "Marble Lift" exercise
(courses.ideate.cmu.edu/16-223/f2023/text/exercises/marbles/marble-lift/marble-lift.html).
- Numbers (IG, ~1 day): Collapse Bridges (marble-race, 12-02 pm) 3,185 views / 35 likes, avg watch 27.3 s — marble races with a visible
  physical threat keep the best watch times (Glass Bridges 36.1 s / 30.9k views, Don't Be First 31.0 s). Ball Mill (wheel, 12-02 am) has the
  lowest skip of the new families (26.2%, 3,053 views) but only 15.3 s avg. Ball Balloon stays the weakest (1,360 / 7.2 s). YouTube now
  reports up to 12-01 am and new posts sit lower (Overflow Tower 507, Erosion 432 vs ~1,000 before). TikTok still 0 views on every post.
- Elimination races cut the slowest marble each round by a rule; our twist makes the rule PHYSICAL and visible behind the pack: a giant molten
  boulder rolls down the same course and crushes whoever it catches (12-04 am Boulder Run). No legend needed — the threat explains itself
  in the first 3 s, and the gap to the boulder is a live tension meter.
- Binary marble adders/counters: every bit is a rocker — a marble on a 0 flips it to 1 and leaves, a marble on a 1 flips it back to 0 and
  carries to the next bit; the Marbinary counter overflows on the 16th marble with a cascade. → 12-04 pm Binary Counter (new "binary-counter"
  family): 7 flip-flop paddles, lamps = the count in binary, ball 128 cascades through every paddle and trips the tray latch. Built-in comment
  hook: "how many balls to reach the bottom?" (128). Lift mechanisms for later machines: side/edge-entry wheels, Archimedes screw, ball pump,
  centrifugal impeller.
- Learned while building: rolling speed doesn't depend on size, so a heavy chaser only gains where the marbles lose time — it must SMASH the
  pegs/bumpers/spinners they bounce around; clamping the boulder at the side wall without a bounce pinned it there and cost ~2 s per ramp.
  A one-marble pocket at the finish needs a glass hatch that springs shut when the winner lands (a plug sitting below the road stalled the
  followers in the dip). For the counter, a kinematic flip-flop paddle (flips when the rider rolls off its low end) handles 3.3 balls/s;
  a tipping bucket needs the ball to settle (~0.6 s per cycle). Colouring each ball by the deepest level it reached turns the tray into a
  binary histogram (half cyan, a quarter blue, ...).

## 2026-12-04 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); BallEngine Escape Mode help (funcirclegames.pages.dev/help/simulation-modes/escape-mode);
Pica Ciamarra et al. "Granular segregation under vertical tapping" (arxiv.org/abs/cond-mat/0601284).
- NEW RECORD: Spring Scales (chain-reaction, 12-03 am) = IG 52,999 views / 369 likes / 14 saves, avg watch 27.2 s, skip 19.9% (lowest ever),
  beating Glass Bridges (31.2k). Our top three are now all "will it hold / when does it release?" machines or races with a visible gauge:
  hook→pin gap (Spring Scales), pips on the glass (Glass Bridges), counterweight vs cup (Tipping Cups 7.6k). Gas Piston (12-03 pm, zero-g gas)
  is the weakest post ever: 483 views, 6.9 s, 50.9% skip → zero-gravity + no "who/when" question loses people in the first 3 s.
  YouTube: Spring Scales 1,007 / 24 s avg, Collapse Bridges 587 / 24 s. TikTok still 0 views on every post.
  → 12-05 am Counterweight Lifts (chain-reaction variation, 4th of 14): Atwood-machine lift cages; each counterweight is a glass block that fills
  with light as the load approaches its weight (the gauge), full → the cage plunges, the buffers trip the doors, the empty cage is hauled back up.
- Escape tools add sound/visual escalation per stage: the ring-break sound changes as a % of rings is gone ("progressive break stages"),
  "stop rotation on hit" freezes the gaps where viewers last saw them, time-trial bonuses shrink per ring. → for chain machines: louder /
  higher trip sounds the deeper the stage (done in Counterweight Lifts); keep for a future escape variation.
- Tapping a mixture of big and small grains sorts them by size — big grains rise (Brazil-nut effect) or sink (reverse) depending on tap
  amplitude, frequency and friction. → 12-05 pm Brazil Nut Race (new "brazil-nut" family): six big neon orbs buried under bead layers, a
  hammer taps the jar on every beat, first orb all the way out on top wins. Built-in comment hook: "why do the big ones rise?"
- Learned while building: an Atwood machine with a 1-ball excess crawls (a = excess·g / total mass: 6 s to travel for the 76-ball cage);
  static bearing friction (holds until the load passes the counterweight, kinetic friction 4x lower) turns it into a decisive plunge and keeps
  the gauge honest. Brazil nut in the position solver needs mass-weighted contacts + a little wall friction (beads dragged down at the walls
  → convection rolls → orbs ride up the middle and get pulled down at the walls = overtakes); the rise rate is very sensitive to the tap
  (14 px → 18 px jump ≈ 3x faster), heights jitter by ±100 px per tap → smooth them over 0.8 s and judge the finish only between taps.

## 2026-12-05 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); Jelle's Marble Runs wiki "Marble Survival 100"
(jellesmarbleruns.fandom.com/wiki/Marble_Survival_100); Inverse "coin pusher machine YouTube videos"
(inverse.com/input/culture/coin-pusher-machine-youtube-videos-fakes-scams); Bustle "bottle rolling videos — psychology"
(bustle.com/life/bottle-rolling-videos-tiktok-psychology-asmr); Hackaday "3D printed marble run features neat elevator linkage"
(hackaday.com/2022/09/21/a-3d-printed-marble-run-features-neat-elevator-linkage).
- Numbers (IG): Spring Scales kept growing to 75,493 views / 616 likes / 28 saves (28.1 s avg, 19.8% skip) — the biggest post by 2.4x.
  Boulder Run (marble-race + physical threat) 3,052 views but 28.2 s avg and 4 comments (most comments of the week); Binary Counter 2,447 /
  15.8 s; Gas Piston stays the weakest (583, 7.7 s). Pattern holds: gravity + a visible threat or gauge + "who/when" question = watch time;
  zero-g / slow single-object reveals lose people in 3 s. YouTube analytics still frozen at 12-02 am; TikTok still 0 on every post.
- Survival formats keep the field shrinking by a RULE each round (Marble Survival 100: bottom marbles cut every block, last one standing
  wins after 100 races). Our twist makes the cut physical and visible: swinging WRECKING BALLS hang over the ramps; touch one = smashed.
  → 12-06 am Wrecking Balls (marble-race variation): 14 pendulums, chains get shorter/bobs bigger and lower down the course (escalation
  you can see), giant one on the last ramp. Pendulum period comes from the chain length (T = 2π√(L/g)).
- "Will it break / will it fall" clips hold attention through uncertainty about WHEN + a promised transformation (Bustle/ASMR University);
  coin-pusher videos live on the teetering prize at the ledge. → 12-06 pm Jackpot Pusher (new "pusher" family): neon coin pusher, the
  gold jackpot creeps to the edge with every stroke; a dashed gauge shows the gap; it tips, lands on the loaded win-bin floor, floor gives way.
- Learned while building: pendulum lethality is set by how far the bob dips into the marbles' lane — a 2 px change in bottom clearance
  swings it from "kills 5 at the first one" to "never hits"; graduated clearance (later bobs swing lower) + seed search gave 7 outs spread
  over the race. For the pusher, frictionless balls flow like water (pile slumps back into the gap and every stroke shoves everything);
  pair contact friction (damp tangential sliding of touching balls) gives real heaps with slopes, and a static-friction grip on the heavy
  jackpot (it only slides when the shove beats its grip) turns its run to the edge into a slow, accelerating creep. Tip timing is very
  sensitive (grip 0.20 vs 0.22 → tip at 49 s vs never), so search seeds at a fixed grip.

## 2026-12-06 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); vidIQ channel stats for @satisfyingshortly (vidiq.com/youtube-stats/channel/@satisfyingshortly/videos/index.md);
Construct "Realistic pinball physics with demo" (construct.net/en/tutorials/realistic-pinball-physics-demo-1218); Three.js forum "Neon Gutter – single-file 3D pinball
with hand-written physics" (discourse.threejs.org/t/neon-gutter-single-file-3d-pinball-with-hand-written-physics/93181); Glowforge "Glass marble balance machine"
(community.glowforge.com/t/glass-marble-balance-machine/44015).
- Numbers (IG): Spring Scales still climbing (82,661 views / 694 likes / 36 saves, 19.6% skip). Counterweight Lifts (chain-reaction variation) 3,131 / 32 likes /
  4 saves, 23.4 s avg, 27.5% skip — solid, but nowhere near Spring Scales → the mechanism family holds people, the record was partly luck. Brazil Nut Race
  (zero-ish motion, a bed of beads) is the 2nd-weakest ever: 1,512 views, 8.2 s, 50.6% skip — confirms: "slow reveal" openers lose people in 3 s. Boulder Run
  28.7 s avg + 4 comments. YouTube (up to 12-04 am): Boulder Run 1,021 / 28 s avg (best YT watch time), Gas Piston 822. TikTok still 0 views on every post.
- A big satisfying channel (median 142k views/short, top 16.7M) titles every short with a NUMBER + a definite end state and no questions/emojis: "Four long
  tables slide in until the hole is gone", "Eight tables flip into the hole and fit perfectly". → test a calmer, number-led title on one network
  ("3 scales, 1 basin: the balls tip every balance until the last one gives way") instead of always a question.
- Pinball sims are popular as hand-written-physics demos (neon look, flippers as hinged paddles; walls/bumpers with elasticity ≥ 1 so the ball leaves them
  fast). → 12-07 pm "Flipper Survival" (new pinball family): flippers fire on every BEAT by themselves (the music plays the game), pop bumpers kick,
  8 balls, drain = out, last ball on the table wins. Built-in "pick a colour" hook, gravity, a threat you can see (the drain gap).
- Balance toys (marbles tipping a balance that releases them) are an evergreen maker build. → 12-07 am "Steelyard Cascade" (chain-reaction variation,
  4th of 14): unequal-arm balances (short arm + big glass weight vs long arm + ball pan) in a zigzag; the beam itself is the gauge (rises from its stop
  as the load nears the weight's torque), pan touches a pin → trapdoor → next, bigger balance.

## 2026-12-07 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); vidIQ channel stats for @satisfyingphysicssimulation
(vidiq.com/youtube-stats/channel/@satisfyingphysicssimulation/videos/); Jelle's Marble Runs wiki "Marble League Showdown 2024 Event 3: Short-track"
(jellesmarbleruns.fandom.com/wiki/Marble_League_Showdown_2024_Event_3:_Short-track); FluxNote "Viral physics Shorts ideas 2026"
(fluxnote.io/guides/viral-physics-youtube-shorts-ideas-2026).
- Numbers (IG): Wrecking Balls (marble-race, 12-06 am) = 2,219 views but 34.8 s avg watch and 22.7% skip — the best watch time since Glass Bridges
  (36.1 s), even with a 24 s two-marble duel in the middle → a long duel is fine when the threat keeps moving in view. Jackpot Pusher (12-06 pm)
  1,996 / 16.1 s / 30.5% (a single object creeping = middling). Spring Scales keeps climbing (89.8k / 780 likes / 42 saves). YouTube analytics still
  frozen at 12-04 am; TikTok still 0 views on every post.
- A mid-size physics-sim channel (13.2K subs, 36M views, median ~48k views on its last 48 uploads) wins with "Multiplying balls inside a [object]
  (Wait for the mosaic wave!)" (533k) and "1 Bounce = 2 Balls: How fast can they fill the [object]?" (342k) — the title names the payoff in a
  "(Wait for …!)" suffix, and "You asked for…/Request:" episodes turn comments into the next video. → name the payoff in brackets in one title
  per day; reply to idea comments with "You asked for it" videos later.
- Music as the hazard: yesterday's flippers fired on every beat; today the threat itself is the rhythm → 12-08 am "Beat Press" (marble-race
  variation): glass hydraulic presses slam onto the ramps ON THE BEAT (once a bar early, every 2 beats later), the face glows during the beat
  before the slam (you see it coming), a lowered press is a wall that makes the pack queue and then rush. Every slam is a thump on the beat.
- Marble League short-track: a lap count can beat a faster time (9 laps in 28.9 s beats 8 laps in 27.2 s) → future lap-race twist where the
  clock, not the finish line, ends the race.
- 12-08 pm "Glass Bottoms" (plinko rotation): every Galton tube has its own glass floor whose thickness = how many balls it can carry; heavy stacks
  shatter their floor and drop into one basin; the basin fills (balls roll down the heap) until packed and gives way. Comment hook: "which tube
  breaks last?". Opening hook: the middle tube starts loaded to its limit (glass pulsing red) and breaks at ~6 s.
- Learned while building: a press that blocks the road is far more lethal than one you can roll under, because blocked marbles restart from rest
  (period 1 beat = impassable, 2 beats at 96 bpm ≈ 30% kill chance per marble at 60 px half-width); once a bar + narrow faces early and
  every 2 beats late spread 7 outs over the race. The Galton distribution with real ball collisions is much wider than the binomial (edge tubes
  get 3–4x more), so per-tube glass strength must be tuned from measured entry times, and physics-side randomness after the board needs its own
  RNG so floor breaks don't change the board.

## 2026-12-08 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); OutlierKit channel analysis of SimCurious (outlierkit.com/channel/simcurious4k);
KSL "This ain't your childhood marble run" (ksl.com/article/46395098/have-you-seen-this-this-aint-your-childhood-marble-run);
vidIQ channel stats for @satisfyingphysicssimulation (vidiq.com/youtube-stats/channel/@satisfyingphysicssimulation/videos/).
- Numbers (IG): Spring Scales keeps climbing (96,690 views / 885 likes / 49 saves, 19.3% skip). Wrecking Balls holds the best watch time of the
  week (34.4 s avg, 23.1% skip); Steelyard Cascade (chain-reaction, 4th variation) 2,451 / 21.5 s — the balance machines are fading but still
  above the new-family average. Flipper Survival (pinball, 12-07 pm) had the worst first day ever: 190 views, 6.2 s, 64.5% skip → an 8-ball
  pinball table with no build-up/fill reads as noise in the first 3 s. YouTube: Steelyard 797 views but 16 likes (best YT like rate).
  TikTok still 0 views on every post.
- A sim channel's biggest uploads are shape transformations driven by one rule: "Can a Cross Become a Perfect Wheel?" (191K) and "Every Hit
  Knocks a Corner Off: Is It a Wheel Yet?" (114K); titles are "Can [shape] become [target]?" questions. → 12-09 pm "Wheel Race" (new
  "shape-erosion" family, our own twist: a RACE): a triangle, a square and a pentagon tumble down three identical neon zigzag courses; every
  hard crash chips off the corner that hit (sharper corner = bigger chip), so they wear down into wheels; first across the line wins.
- Kaplamino-style marble runs are loved for the MIX of mechanisms and the sounds, with a "perfect noise at the end". → instead of a 7th
  "floor/trapdoor gives way" machine, 12-09 am "Dam Cascade" (chain-reaction variation) uses sideways pressure: glass dams bow outwards as
  the level rises and burst at their limit line; the reservoir floods down into the next one (the waterfall keeps running through burst dams).
- Learned while building: equal frictionless discs lock into a hex lattice and heap like sand; mixing three radii (±16%) and removing the
  contact damping makes the balls flow and settle level like water. Rigid polygons stall on zigzag courses wherever they lose their momentum
  against a wall — a curved elbow (fillet) between the lane wall and the next ramp keeps them rolling; small polygons lose more energy per
  metre (more corner impacts), so the triangle that rounds off first ends up the slowest. A start gate (shapes resting, gate drops on the
  beat) shows the clean original shapes in frame 1 and makes the loop work.

## 2026-12-09 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); vidIQ channel stats for @satisfyingphysicssimulation
(vidiq.com/youtube-stats/channel/@satisfyingphysicssimulation/videos/); vidanalyze "Satisfying 2D Sims" (vidanalyze.com/channel/satisfying2dsims);
Jelle's Marble Runs wiki "Marble League 2023 Event 13: Elimination Race" (jellesmarbleruns.fandom.com/wiki/Marble_League_2023_Event_13:_Elimination_Race).
- Numbers (IG): Spring Scales crossed 101k views / 951 likes / 51 saves. Beat Press (marble-race, 12-08 am) 2,000 views in ~36 h but 24.6 s avg
  watch, 27.5% skip — marble races keep the best watch time even when reach is average. Glass Bottoms (plinko) 2,126 / 17.9 s. Flipper Survival
  stays the worst ever (201 / 6.2 s / 63.5% skip). YouTube analytics frozen at 12-06 again; TikTok still 0 views on every post.
- The mid-size sim channel uses FIXED title templates with one emoji object swapped in and a payoff promise in brackets: "1 Ball vs. 🧊: Watch
  the colors transform at 100%!" (80.8k), "Can multiplying balls fill every tight corner of the 🥌?" (66.2k), "Multiplying balls inside a 💰 (Wait
  for the mosaic wave!)" (43.3k); seasonal tags (#winter, #christmas) on the plain ones. → use an emoji object + "(Wait for …!)" in YouTube titles.
- A 28k-sub sim channel titles with a COUNT that the video reveals: "It took 357 bumps to turn ice into a snowball" (25.2k), "1 ball, 545 bounces,
  0 space left". → 12-10 pm "Sticky Tower" (new balance-tower family) asks "how many balls until it tips?" with the live counter as the answer.
- Classic marble elimination race: the last marble across the line is out each round; a stranded marble closest to the start goes instead;
  the track grows every 4th round. → keep for a looping-track race (one fixed course, one out per lap, course extends on lap 4/8).
- 12-10 am "Black Hole Run" (marble-race variation): black holes hover in the open drop fields between ramp sets; every hole eats exactly ONE
  marble (its disk flares, a blast wave pushes neighbours away, then it collapses), so the leader takes the risk and the pack behind passes cleared
  space; holes get bigger further down, a giant one waits before the finish.
- Learned while building: a black hole hovering over a ramp creates a stable well — slow marbles park under it forever (vertical lift needs
  q > cos θ but the back-pull then beats g·sin θ). Holes in open fields with no ramp within ~250 px can't trap. A pack arrives as one coherent
  stream, so a growing hole eats marble after marble (cascade); the one-meal rule fixes it and a random search over hole positions/strengths +
  seed (13 holes, 120 configs) gave 7 outs spread 2→56 s. Sticky tower: first-contact sticking grows sparse coral that shoots up fast; a symmetric
  sweep never tips (the centre of mass averages out), a nozzle that hunts the PEAK adds positive feedback, so the coral leans and finally tips
  over its base edge (rigid-body rotation about the pad edge, crash into the side wall).

## 2026-12-10 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); vidIQ channel stats for @mikan2d (vidiq.com/youtube-stats/channel/@mikan2d/videos/index.md);
vidIQ channel stats for @satisfyingphysicssimulation (vidiq.com/youtube-stats/channel/@satisfyingphysicssimulation/videos/).
- Numbers (IG): Dam Cascade (chain-reaction, 12-09 am) = 9,275 views / 93 likes / 6 saves, 28.1 s avg, 23.8% skip in ~44 h — the 2nd-best
  start after Spring Scales (now 106k / 1,029 likes / 58 saves). Chain-reaction machines with a visible limit (line, pin, weight) keep winning.
  Wheel Race (shape-erosion, 12-09 pm) 1,815 / 20.2 s — solid watch time, low reach. YouTube catches up (Beat Press 962, Wrecking Balls 1,086)
  but YT avg view durations collapsed to 3–12 s in the latest pull. TikTok still 0 views on every post.
- A 3.1M-sub marble-race channel's biggest recent uploads mix two rules: "Elimination + Proliferation" (4.9M), "The Doubling – Team Elimination
  Marble Race" (7.7M), "Elimination Soft Marble Race" (10.1M); the all-time hits are "Survival ___ Race" and "The ___ Factory". → a party-game
  rule everybody already knows is a free hook: 12-11 pm "Musical Chairs" (new family) — 8 balls, 7 seats, the music really stops.
- The mid-size sim channel's newest winners are AUDIENCE REQUESTS: "Request: Multiplying balls inside a 🍍!" (198k) and "You asked for the 🥥!
  (Every bounce = 2 balls)" (155k) — comments become the next video. Still pending for us: ask "what should we try next?" in every first comment
  (doing it) and title the first answered idea "You asked for it: …".
- Same channel keeps one-rule reveals ("Everytime the ball bounces, the wall grows", "…it scratches off the silver") at 10–28k = mid; the big ones
  promise a payoff in brackets "(Wait for the mosaic wave!)". → bracket payoff in today's YouTube titles.
- Physics for 12-11 am "Last Strand" (chain-reaction variation): a rope = a fibre bundle with equal load sharing; with strengths spread 0.3–1.7×
  the mean, ~40% of the strands snap one by one as the load grows, then the rest go in one avalanche (the classic fibre-bundle model) — a gauge
  you can SEE (strands fraying, glowing red) and hear (twangs) that speeds up by itself before the break.

## 2026-12-11 (evening run) — numbers + research
Sources: Metricool analytics (brand 8158935); vidIQ channel stats for @satisfyingphysicssimulation
(vidiq.com/youtube-stats/channel/@satisfyingphysicssimulation/videos/); vidIQ channel stats for @colorsortstudio
(vidiq.com/youtube-stats/channel/@colorsortstudio/videos/index.md).
- Numbers (IG): Dam Cascade (chain-reaction, 12-09 am) climbed to 13,909 views / 157 likes / 11 saves, 29.4 s avg, 23.1% skip — now the
  2nd-best video ever after Spring Scales. Marble races hold 22–25 s avg watch at ~2k reach (Black Hole Run 2,079 / 22.6 s, Beat Press
  2,055 / 24.7 s). Wheel Race (shape-erosion) 2,379 / 21.8 s. Sticky Tower 240 views after ~10 h. YouTube analytics frozen at 12-09 am again;
  TikTok still 0 views on every post.
- The mid-size sim channel's best recent shorts all FILL AN OBJECT and promise the payoff in brackets: "Multiplying balls inside a 🧵 (Wait for
  the mosaic wave!)" 251,885, "Request: Multiplying balls inside a 🍍!" 198,256, "Can multiplying balls fill every tight corner of the 🔒?"
  179,443 — but the same templates also land at 10–20k, so the object (emoji) and the payoff matter more than the template.
- Colour sorting is one of the biggest "satisfying" niches: a bead colour-sort channel gets 150k–1.2M views per upload with one repeated title
  ("Satisfying Color Sorting Beads"). → 12-12 pm "Colour Sort" (new family "ball-sort"): the classic ball-sort puzzle, but every test tube is
  a little cannon — it tilts and FIRES its top ball on a real ballistic arc into another tube (only onto its own colour or into an empty
  tube); sorted tubes light up; ends in a fountain. Comment hook: "how many shots?".
- 12-12 am "Snowball Run" (marble-race variation): marbles pick up snow from the ramps (the leader rolls over fresh snow and grows fastest),
  knocks break snow off again, and every section ends with a weighing trapdoor that drops the first snowball too heavy for it, then locks.
- Learned while building: a scale that weighs the TOTAL load eliminates half the pack at once when marbles bunch (pairs on the plate, followers
  rolling into the open door), and a door narrower than the biggest snowball wedges it. One-shot trapdoors ("takes one, then locks", like the
  one-meal black holes) give one out per section by construction. In 2D, size sieves (gaps) wedge balls that are just too big — avoid them.
  Ball-sort: weighted A* (h = balls above the first colour change) solves 7 colours x 5 in ~35 moves; aim angle from the apex height
  (tan θ = dx / 4·apex) keeps every arc on screen.
