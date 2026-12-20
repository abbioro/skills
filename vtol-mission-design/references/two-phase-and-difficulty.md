# Two-Phase Campaigns, Start Fences & Hard Difficulty

Load this opt-in module for multi-phase escalating campaigns (e.g., coastal beachhead → inland fortress assault) or for generating a Normal + Hard difficulty pair.

---

## 1. Coastal "Start Approach" Activation Fence

Instead of dumping all objectives and CAP timers at `t = 0` while players are still arming on deck:
1. Create an `Immediate`, `required = True` opening objective (`Start Assault`, `Fly_To` with a tiny dummy radius at a central waypoint).
2. Place overlapping **`Player` Proximity Triggers** (`OnEnter`, `radius = 45–64 km`, `spherical = False`) along the coastline so their outer boundary sits **~7–10 km (~4–5 nm)** shoreward of every possible carrier/home-base spawn.
3. Each trigger calls `Objective:StartAssault.CompleteObjective()`.
4. Wire `StartAssault.completeEvent` to kick off:
   - Airport / Objective selection sequences (if dynamic)
   - Welcome/phase briefing display message
   - Recurring off-map CAP timer (`SEQ[Air Threat Respawn]`)
   - `+1` to `GV[LifeGain]` (so Hard-mode life pacing aligns cleanly with objective count)

---

## 2. Two-Phase Escalation & "Keep Out" Frontier Shield

When Phase 2 targets live deeper inland on the same map, prevent players from cheesing them during Phase 1 *without* using artificial invulnerability:

### Phase-1-Gated Respawning Air Defense (`SEQ[Respawn AD]`)
1. Place **2× `MAD-4` sites** (`syncAltSpawns = True`, `spawnOnStart = True`, `respawnable = True`) + **2–4 runway `SAAW`s** guarding the Phase 2 frontier.
2. **Auto-Replacement Sequence (`startImmediately = True`):**
   - Event 1 (`waitCond`): `GV[Phase1Done] < Phase1Target AND UnitList[FrontierMAD4s].SCC_AnyGetsKilled()`
   - Event 2 (`delay = 90 s`):
     - `SpawnUnits(all Frontier MAD-4s + SAAWs)`
     - `DisplayMessageTeam("Enemy air defense batteries in the deep sector have been replaced.", 12, Allied)`
     - `Restart()`
3. **Proximity Warning Sequence (`startImmediately = True`):**
   - Event 1: `delay = 480 s` (8-minute cooldown so it doesn't spam)
   - Event 2 (`waitCond`): `AnyPlayerNearWaypoint(Phase2Base, 45000) AND GV[Phase1Done] < Phase1Target` → warn team to finish Phase 1 first → `Restart()`.

### Phase 1 → Phase 2 Transition (`GV[Phase1Done] == Phase1Target`)
1. Begin Phase 2 airbase `Destroy` objectives (e.g., 2 fortress airbases).
2. `SEQ[Respawn AD]` automatically stops firing because `GV[Phase1Done] < Phase1Target` is now false—destroying the frontier `MAD-4`s now sticks permanently!
3. Run a **Phase 2 Prep Sequence:**
   - Kill Phase 1 ambient MANPADS (and optionally 2 frontier SAAWs) to keep unit count lean.
   - Spawn Phase 2 extra SAM sites (2 randomized mountain/ridge `SamFCR2+SamBattery1` pairs), 2–3 fresh Phase 2 MANPADS, and a Phase 2 mobile IRAPC patrol.
   - Trigger forward spawn relocation (see [airfield-capture.md](./airfield-capture.md)) and arm Phase 2 base damage-counter support waves (`> 3` kills → `1/2/3/4/5` elite `ASF-33`/`58` off-map support).

### Multiplayer-Safe RTB Victory Condition
Once `GV[Phase2Done] == Phase2Target`, begin final **`RTB` Conditional Objective** (`required = True`, waypoint = Carrier/Home):
- `successConditional`: For **every** `MultiplayerSpawn` slot $i$:
  ```text
  ( NOT Unit[i].SCC_IsAlive() ) OR ( Unit[i].SCC_IsAlive() AND Unit[i].SCC_Landed() )
  ```
  All slots are `AND`ed together—so empty slots or dead players never block mission completion, and the mission finishes cleanly the moment all surviving players touch down (carrier *or* any captured airfield!).

---

## 3. Normal vs. Hard Difficulty (Limited-Lives Economy)

The cleanest way to offer a Normal + Hard pair without breaking carefully tuned SAM/CAP balance is the **Limited Lives + Earned Extra Lives** model:

1. **Build Normal First (with Dormant Hard Hooks):**
   - Set all `MultiplayerSpawn` units to `limitedLives = False, lifeCount = 0`.
   - Create `GV[LifeGain] = 0`; increment it `+1` on `Start Assault` and on every objective's `completeEvent`.
   - Create `Conditional` triggers for `GV[LifeGain] == 2, 4, 6, 8` (every 2 objectives) with **empty** action lists in Normal.
2. **Derive Hard Variant Programmatically:**
   - Change every `MultiplayerSpawn` to `limitedLives = True, lifeCount = 2` (2 starting lives per slot).
   - Add `SEQ[Add Lives]`: `delay = 1 s` → `Unit.AddLives(1)` on every `MultiplayerSpawn` + `DisplayMessageTeam("+1 life added", 4, Allied)`.
   - Wire the `GV[LifeGain] == 2, 4, 6, 8` triggers to `SEQ[Add Lives].Restart()`. (Across an 8–9 objective mission, players earn up to +4 extra lives = 6 lives total per slot.)
   - Prepend a warning briefing slide explaining the limited-lives rules.

*(Optional Aggressive-Hard Extension:* If the user explicitly wants tougher enemies on Hard in addition to limited lives, shift `SCC_NumAlive` thresholds down by 1, bump `ASM-66LR` SAM altSpawn weight from `40` to `100`, and shorten CAP respawn delay from `780 s` to `540 s`.)
