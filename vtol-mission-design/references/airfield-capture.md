# Capturable Airfields, Resupply & Dynamic Forward Spawns

Load this opt-in module when players should be able to capture enemy airfields to rearm/refuel and/or automatically push player spawns forward as the front line advances.

---

## 1. Base Setup & Capture Flow

1. **Map Base Overrides (`BASES`):** Set every capturable airfield to `baseTeam = Enemy`.
2. **Per-Base GlobalValues:**
   - `GV[BaseActive]` (`0`/`1`): `1` while the airfield is an active enemy objective (gates scrambles & support).
   - `GV[BaseCaptured]` (`0`/`1`): `1` once captured by Allied forces.
   - `GV[SpawnAtBase]` (`0`/`1`): `1` when player spawns are currently located at this airfield (only needed if using moving spawns).
3. **Dormant Unselected Bases (if combined with random airport selection):** Never spawn garrisons at unselected airfields and leave `baseTeam = Enemy`—they pose no threat and cannot be used to resupply.
4. **Capture Sequence (triggered by the airport `Destroy` objective's `completeEvent`):**
   - `completeEvent`: Set `GV[BaseActive] = 0`, call `KillUnits` on all garrison units (safety cleanup), increment progression/life counters, and start `SEQ[Capture Base]`.
   - `SEQ[Capture Base]`:
     - Event 1 (`delay = 2 s`):
       - Spawn a friendly `alliedCylinderTent` at the airport apron (visual friendly marker).
       - Call **`Base:<BaseID>.SetTeam(Allied)`** — players can immediately land, rearm, and refuel!
       - Set `GV[BaseCaptured] = 1`.
     - Event 2 (`delay = 7 s`): `DisplayMessageTeam("<Base> has been captured and can now be used to rearm/refuel.", 10, Allied)`.

---

## 2. Dynamic Forward Spawn Relocation (`MoveSpawn`)

When transitioning closer to deeper objectives (e.g., Phase 2 start, or whenever a forward base is secured), relocate all `MultiplayerSpawn` units safely off the distant carrier/home base:

### Priority & Safety Selector (`ConditionalAction`)
Evaluate captured airfields in **strict front-line priority order** (closest to remaining objectives first):
```text
IF   GV[BestForwardBase_Captured] == 1
     AND NOT UnitList[AllEnemyAircraft].SCC_AnyNearWaypoint(BestForwardBase_Wpt, 45000)
  -> MoveSpawn each player slot onto apron (spaced ~150-200 m apart, FlightReady, speed 0)
  -> Kill any roaming ambient ground AA stationed near that base
  -> Set GV[SpawnAtBase] = 1 (and all other SpawnAtBase GVs = 0)
  -> DisplayMessageTeam("Player spawn points have moved to <Base>.", 10, Allied)
  -> Restart SEQ[Security_<Base>]

ELSE_IF (next-closest captured base, same 45 km enemy-air safety check)
  ...

ELSE
  -> DisplayMessageTeam("Couldn't move spawns due to enemy air presence. Retrying in 2 minutes.", 10, Allied)
  -> Restart SEQ[DelaySetSpawn]   // 120 s delay -> restarts SEQ[SpawnpointMove]
```

### Live Airspace Security Watch (`SEQ[Security_<Base>]`)
Prevents players from being spawn-camped if enemy fighters later push toward the forward spawn airport:
- Event 1 (`delay = 1 s`, `waitCond`):
  ```text
  GV[SpawnAtBase] == 1
  AND UnitList[AllEnemyAircraft].SCC_AnyNearWaypoint(Base_Wpt, 30000)
  ```
- Actions:
  - `DisplayMessageTeam("Airspace over <Base> compromised. Moving player spawn points...", 10, Allied)`
  - `Restart SEQ[SpawnpointMove]` (immediately checks for another safe captured base, or falls back to the 2-minute retry loop).

---

## 3. Optional Quick-Capture Central Hub (`Land` Objective)

If your mission uses randomized airports and the geographically ideal central hub (like Sandane in Norway Fjords) wasn't rolled in Phase 1:
1. When Phase 2 begins, run a sequence checking `GV[CentralHub_Captured] == 0`.
2. Start a non-required (`required = False`) **`Land` objective** at `CentralHub_Wpt` (`radius ≈ 1,300 m`) and notify the team.
3. On completion (`completeEvent`): spawn the friendly `alliedCylinderTent`, call `Base.SetTeam(Allied)`, set `GV[CentralHub_Captured] = 1`, and trigger `SEQ[SpawnpointMove]` so spawns shift there immediately.
4. Optionally add a 240 s check loop (`GV[CentralHub_Captured] == 1 AND GV[SpawnAtCentralHub] == 0`) to pull spawns back to the central hub if they had to evacuate temporarily.
