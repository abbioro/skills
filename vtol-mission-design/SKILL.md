---
name: vtol-mission-design
description: >-
  Designs well-paced, balanced VTOL VR multiplayer and COOP missions using proven
  tactical architecture (spatial pacing, layered IR/radar/EW threats, stealth-aware
  airfield scrambles, anti-overwhelm CAP, live player-count scaling, and optional
  airfield capture, dynamic objectives, two-phase campaigns, and Hard difficulty).
  Use this skill whenever the user asks to design, plan, balance, or architect a
  VTOL VR mission or scenario on a map—before handing off to a scenario-building or
  .vts/pytol generation skill.
---

# VTOL VR Mission Design Skill

Design missions around **player experience, pacing, and tactical fairness** first, then hand a concrete Mission Design Spec to the scenario-building skill for `.vts` / `pytol` implementation.

This skill distills the proven architecture of *Norway Fjords Dynamic COOP* into **always-on core invariants** plus **opt-in modules** so every mission feels crisp and balanced without forcing every scenario to be a two-phase randomized campaign.

---

## Step 1 — Confirm Mission Mode (4 Toggles)

Before placing units or wiring logic, determine these four switches from the user's request (ask briefly if ambiguous, otherwise adopt sensible defaults for the prompt):

| Switch | Default (Focused Op) | Opt-In Fjords Module | Reference to Load |
|---|---|---|---|
| **Air Defense & Scaling** | Always on | Always on | [air-and-scaling.md](./references/air-and-scaling.md) |
| **Threat Layering (IR/Radar/EW)** | Always on | Always on | [threat-layering.md](./references/threat-layering.md) |
| **Airfield Capture & Moving Spawns** | Static enemy bases | Capturable resupply + forward `MoveSpawn` + airspace watch | [airfield-capture.md](./references/airfield-capture.md) |
| **Objectives** | Fixed hand-crafted objectives | Randomized pool with category caps | [dynamic-objectives.md](./references/dynamic-objectives.md) |
| **Campaign Arc & Difficulty** | Single-phase, unlimited lives | Two-phase escalation, coastal start fence, Hard limited-lives | [two-phase-and-difficulty.md](./references/two-phase-and-difficulty.md) |

Read **only** the reference files needed for the chosen switches.

---

## Step 2 — Always-On Core Design Invariants

Apply these rules to every mission unless the user explicitly asks for something different:

### 1. Spatial Pacing & Distance Bands
Transit time makes or breaks VTOL VR missions. Keep objectives close enough for brisk sorties (3–7 min to first contact) while leaving room for BVR, terrain masking, and fuel management:

| Leg | Target Distance | Rationale |
|---|---|---|
| Carrier / Home Base → First Contact / Nearest Target | **45–65 km** (~25–35 nm) | Fast action off catapult; outside coastal SAM rings (`> 40 km` safety buffer) |
| Carrier / Home Base → Main Objective Belt | **60–125 km** (~32–67 nm) | Meaningful ingress/egress and tanker/resupply value |
| Carrier → Deep / Phase 2 Targets | **150–190 km** (~80–103 nm) | Justifies forward airfield capture; keep forward base → deep target at **70–95 km** (~40–50 nm) |
| Off-Map CAP Rim Spawns → Main AO | **75–130 km outside AO** | Prevents pop-in; pair with **90 km** player-exclusion checks |
| Carrier Behavior in MP | Prefer `Parked` (heading into wind/open approach) or slow synchronized loop | `Parked` eliminates MP deck-desync bugs; use `invincible = True` on carrier group |

### 2. Layered Threat Ecosystem (Never One-Dimensional)
Never build a mission with only long-range SAMs or only ground targets. Combine:
- **Ambient low-altitude tension:** Multi-`altSpawn` MANPADS and patrolling road `IRAPC`/`SAAW` units so low-altitude terrain-masking stays exciting.
- **Mid-range radar SAM backbone:** Paired `SamFCR2 + SamBattery1` sites (`allowReload = True`, `reloadTime = 120 s`, `allowHOJ = True`), using weighted `altSpawn`s to occasionally upgrade `BSM-66LR` (SARH) to `ASM-66LR` (active-radar).
- **Integrated Air Defense (IADS) on key sites:** Wire `EMWSTruck` to local `SamFCR2`, `eIRMDlauncher` (HARM/AGM intercept), `eDecoyRadarTransmitter`, and `EJammerTruck` so SEAD/EW players have rich tactical puzzles.

### 3. Reactive, Fair Enemy Air Defense
- **Stealth-aware scrambles:** Trigger airfield takeoffs on `(Player Detected AND Within 40–45 km) OR (Any Garrison Unit Killed)` so terrain masking and stealth ingress are rewarded.
- **Anti-overwhelm recurring CAP:** Gate periodic off-map CAP (`10–15 min` timer) on **zero alive enemy fighters remaining in the AO** so random CAP never snowballs on top of an active airfield dogfight.
- **Live player-count scaling:** Scale every fighter wave using `SCCUnitList.SCC_NumAlive` over all `MultiplayerSpawn` slots (counts actively spawned players in real time).

### 4. Cleanliness & Engine Guardrails
- **Never put stationary units in `UNITGROUPS`** (`SamFCR2`, `SamBattery1`, `eDecoyRadarTransmitter`, `eIRMDlauncher`, `bunker1`, `staticAAA-20x2`, `cylinderTent`). For stationary escorts tied to a synced `altSpawn` group, use the `500 m` `Unit` proximity trigger pattern (see [dynamic-objectives.md](./references/dynamic-objectives.md)).
- **Forgiving infantry thresholds (only where needed):** Set infantry-platoon `minRequired` to ~85% (e.g., `17/20`) so a single soldier stuck in terrain never softlocks the mission. For vehicles/structures, default `minRequired` to the full target count so the cockpit MFD title stays clean without an extra `min` clause.
- **No dead stubs:** Keep GlobalValues, Conditionals, and Sequences cleanly named and free of unused leftovers.
- **Minimal metadata, standard 6-part briefing format & MFD-friendly objectives:**
  - Keep `scenarioDescription` as basic as possible—a single-sentence summary with no weapon-ban lists or technical clutter.
  - **Standard Briefing Slide Structure** (keep each slide short so text never overflows the small in-game briefing box; attach an overhead tactical map with large VR-legible labels ≥ 28–34 px bold outlined TrueType on a 760–1024 px image):
    1. **Situation (no title):** High-level description of what happened / why players are launching. Do NOT repeat `scenarioName` inside Slide 1—VTOL VR already shows it above the briefing window.
    2. **Tasking / Context (1+ short slides, no title):** Plain verbal explanation of what needs to be done and brief tactical context.
    3. **Objectives (`OBJECTIVES`):** Numbered list stated clearly, briefly, and plainly.
    4. **Threat Estimate (`THREAT ESTIMATE`):** **0 to 5** bar scale (5-segment bars, e.g. `[#####]`, `[###--]`, `[-----]`) for `A2G`, `SAM`, `A2A`, `SHIPS` (omit minor/assumed threats like AAA).
    5. **Intel (`INTEL`):** High-level in-universe force overview telling players roughly how many units to prepare for + approximate bearings/distances (e.g. total vehicle count for a moving convoy; do NOT list structure/target counts for static depots since the MFD Objectives tab already shows `(0/N)`, and never leak informal user placement wording like `"border bend"`).
    6. **Meta (no title):** Direct note to players stating the mission's difficulty and design intent (e.g. what skills/tactics it is meant to test).
  - Keep `objectiveName` as short as possible (≤ ~20 chars, e.g. `"Destroy Convoy"`, `"Destroy Staging"`, `"RTB to Sentinel AB"`; omit `(Optional)` since `required = False` already marks it) so VTOL VR's auto-appended `(X/Y)` counter never wraps over the description text on the small cockpit MFD.
  - Keep `objectiveInfo` to a single short, simple sentence without ranges/distances (supplementary info only).
  - **Start all combat objectives at mission start (`startMode = Immediate`) by default, and use `startMode = Final` for RTB:** Unless the user explicitly asks for sequential/gated phases, start combat objectives `Immediate` (with `autoSetWaypoint = True` on the priority first objective only, `False` on the rest) and use VTOL VR's native `startMode = Final` (`autoSetWaypoint = True`) for the final RTB/Land objective. Never set RTB to `Immediate`—VTOL VR's MFD OBJ page focuses the *last* `Immediate` objective initialized on frame 0, so an `Immediate` RTB steals initial MFD focus onto the last page and causes awkward MFD page jumps on earlier completions.
  - **No initial-spawn or objective-completion pop-up spam:** Do NOT fire an opening `TimedEventGroup` / spawn `DisplayMessage` banner when players spawn in, nor verbose `DisplayMessage` pop-ups on objective completion—the briefing, MFD checklist, and built-in audio ding are sufficient. Reserve `DisplayMessage` strictly for urgent mid-mission alerts (e.g. base perimeter warning).
- **Convoy formations (road vs. off-road) & tactical order:**
  - **Shared route + `GroundSquad` leader-follower groups (Fatal Skies gold standard):** Reuse **1 single shared `Smooth` `PATH`** for all convoy clusters along a corridor (mid-path groups join at their closest segment and drive forward without backtracking to `points[0]`). Put each cluster in a ground `UNITGROUP` ordered strictly **front-to-back**, set `behavior = Parked`, `defaultPath = null`, `stopToEngage = False`, matching `moveSpeed`, and activate at `t = 0` via a silent `TimedEventGroup` calling `UnitGroup.SetFormation(...)` + `UnitGroup.MovePath(<pathId>)`.
  - **On roads (default single file unless specified otherwise):** Call `SetFormation(Column)` so VTOL VR's `GroundSquad` keeps the group strictly single-file on the pavement instead of spreading off the shoulders.
  - **Off-road / open terrain (default spread V / wedge formation unless specified otherwise):** Call `SetFormation(Vee)` (or `Spread`) so clusters advance in a realistic wedge formation where one bomb cannot wipe the whole group (and switch mid-route via a trigger to `SetFormation(Column)` if entering roads/cities).
  - **Sensible tactical order (both on-road and off-road):** Always list and place heavy armor (**MBTs**) in front / leading apex, followed by **IFVs/APCs** in the middle/flanks, and **IRAPC/SHORAD + logistics trucks** protected toward the rear (with optional IFVs/APCs as rear security). Never lead a column with thin-skinned support or AA vehicles.
- **Airbase spawn height (`+2.0 m`):** Always place `PlayerSpawn` / `MultiplayerSpawn` at `base.globalPos.y + 2.0 m` on `airbase1`/`airbase2`/`airbase3` (their concrete slab sits `~+1.91 m` above `globalPos.y`); spawning at raw `globalPos.y` embeds landing gear into the pavement and jerks aircraft violently on spawn.
- **Realistic field-base & depot layouts (no hollow squares):** Never enclose a staging area or FOB in a generic oversized square wall with empty dead space in the middle. Design realistic, terrain-hugging shapes—L-shaped harbor/road hubs, chamfered 45° polygons/octagons, or split dual-compound garrisons—tied directly to nearby roads, docks, and ridges, with tight functional zones (warehouse bays, loading apron, isolated fuel berm, bunker citadel, armor revetments, helipad) sized to real building footprints (`cylinderTent` ≈ 40 × 100 m, `bunker1`/`bunker2` ≈ 20–24 m) and ~15–25 m service lanes. Place defensive base infantry (`EnemySoldierMANPAD`, `EnemySoldier`) **inside** the fortified perimeter (spread across separate sectors/corners), not stranded outside the walls in the open.

---

## Step 3 — Produce a Mission Design Spec (Handoff Output)

Before invoking the scenario-building skill (or writing generator code), lay out a concise **Mission Design Spec** covering:

1. **Map & Spatial Plan:** Map name/size, home base or carrier coords (plus `altSpawn`s if any), Bullseye coords, distance table to every airbase and objective.
2. **Player Roster & Variants:** Aircraft slots, seat counts, starting mode (`FlightReady` vs `Cold`), and whether Hard/2SEAT variants will be generated.
3. **Objective Roster & Progression:** Fixed or randomized pool, completion conditions, target + escort compositions, and phase/victory triggers (e.g., `RTB` conditional).
4. **Threat & IADS Layout:** Ambient IR/SHORAD counts, randomized SAM clusters, airport garrisons, and any IADS `EMWSTruck` linkages.
5. **Air Defense & Scaling Matrix:** Scramble triggers, neighbor support rules (if used), CAP timer + rim spawn waypoints, and the exact `SCC_NumAlive` scaling table.

Once the spec is confirmed (or immediately if the user asked to design and build in one go), hand it directly to the scenario-building skill and validate the output `.vts`.
