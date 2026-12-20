# Air Defense Layers & Live Player-Count Scaling

Use this module for every combat mission with enemy air opposition. It provides reactive airfield scrambles, optional neighboring-base reinforcements, anti-overwhelm recurring CAP, and real-time player-count scaling.

---

## 1. Live Player-Count Scaling Pattern

Instead of fixed lobby counts, measure active player strength at the exact moment an enemy flight spawns using **`SCCUnitList.SCC_NumAlive`** over the list of all `MultiplayerSpawn` unit instance IDs.

- Empty/unoccupied slots are not alive; active players in flight or on deck are alive.
- Pair **quantitative scaling** (more jets) with **qualitative escalation** (higher player counts introduce `ASF-33` and stealth `ASF-58` into `ASF-30` flights).

### Proven Scaling Curves (for 8–9 Aircraft Lobbies)

| Flight Role | 1 Player | 2–3 Players | 4 Players | 5 Players | 6–7 Players | 8–9 Players | Unit Progression |
|---|---:|---:|---:|---:|---:|---:|---|
| **Primary Airfield Scramble** | 3 (`<5`) | 3 (`<5`) | 3 (`<5`) | 4 (`<8`) | 4 (`<8`) | 5 (`ELSE`) | 3× `ASF-30`/`33` → +`ASF-33` → +`ASF-33`/`58` |
| **Neighbor / Secondary Support** | 2 (`<5`) | 2 (`<5`) | 2 (`<5`) | 3 (`<8`) | 3 (`<8`) | 4 (`ELSE`) | 2× `ASF-30` (20% ECM) → +`ASF-33` → +`ASF-33`/`58` |
| **Major Fortress Scramble** | 3 (`<5`) | 3 (`<5`) | 3 (`<5`) | 5 (`<8`) | 5 (`<8`) | 6 (`ELSE`) | 3× `ASF-58` → +2× `ASF-30` → +3× `ASF-30` |
| **Recurring Off-Map CAP** | 1 (`<4`) | 1 (`<4`) | 2 (`<7`) | 2 (`<7`) | 2 (`<7`) / 3 (`7+`) | 3 (`ELSE`) | 1 / 2 / 3× `ASF-30` |
| **Elite / Finale Off-Map Support** | 1 (`<2`) | 2 (`<4`) | 3 (`<6`) | 3 (`<6`) | 4 (`<8`) | 5 (`ELSE`) | `1×33` → `2×33` → `2×33+1×58` → `3×33+1×58` → `3×33+2×58` |

> **2-Seater Adjustment:** `SCC_NumAlive` counts *aircraft*, not crew seats. If a lobby replaces single-seaters with 2-seaters (e.g., 7 aircraft for 10 seats), shift thresholds down by ~1 (`<4 / <6` instead of `<5 / <8`) so two-crew `EF-24G`/`T-55` lobbies aren't under-challenged.

---

## 2. Standard Enemy Fighter Settings

Apply these defaults to AI fighter units:
- `spawnOnStart = False`
- `defaultNavSpeed = 220` m/s (`180` for `GAV-25`), `initialSpeed = 220`
- `defaultRadarEnabled = True`, `engageEnemies = True`, `autoRefuel = True`, `autoRTB = True`
- Runway scrambles: `defaultBehavior = TakeOff`, `parkedStartMode = FlightReady`, `orbitAltitude = 3000`–`5000` m, `respawnable = False`
- Off-map CAP / support: `defaultBehavior = Path` or `Orbit`, `respawnable = True`, grouped with `syncAltSpawns = True`

### ECM Loadout Randomization Trick (`altSpawn`)
To give enemy flights an occasional jammer escort without scripting extra units, add a single `altSpawn` at the **same position** on the flight lead (`ASF-30`) with swapped `equips`:
- **Standard rail load:** `asf30_gun;asf_mrmRail;asf-srmx1;asf_mrmRail;asf_mrmRail;asf_mrmDrop;asf_mrmDrop;asf_mrmRail;asf_mrmRail;asf-srmx1;asf_mrmRail;`
- **Dual-ECM load:** `asf30_gun;asf30_jammer;asf-srmx1;asf_mrmRail;asf_mrmRail;asf_mrmDrop;asf_mrmDrop;asf_mrmRail;asf_mrmRail;asf-srmx1;asf30_jammer;`
- Tune probability via weights: e.g., `100` vs `25` (**20% ECM**) for regular support flights; `100` vs `80` (**56% ECM**) for heavy counter-attack waves.

---

## 3. The 4 Air Defense Layers (Mix & Match as Needed)

### Layer A — Stealth-Aware Airfield Local Scramble
Triggers once per active enemy airfield:
```text
(
  ( ANY player slot i: Unit[i].SCC_GetsDetected() AND Unit[i].SCC_NearWaypoint(BaseWpt, 40000..45000) )
  OR
  UnitList[BaseGarrisonUnits].SCC_AnyGetsKilled()
)
AND (GV[BaseActive] == 1)   // omit if base is always active in a fixed mission
```
- **Action:** Fire the base's `SCC_NumAlive` scaling `ConditionalAction` to spawn `3 / 4 / 5` fighters taking off and orbiting `BaseWpt` at `3,000–5,000 m`.
- **Why it works:** Players who stay low behind ridges or use stealth/EW can sneak right up to the airfield before triggering scrambles, while loud high-altitude approaches trigger realistic BVR intercepts.

### Layer B — Neighboring Airfield Reinforcements *(for multi-base maps)*
Give each enemy airfield a **second dedicated support squadron** (4 jets, separate `UnitGroup`) and a looping `Damage Counter` sequence:
1. **Damage Counter Sequence (`startImmediately = True`):**
   - Wait on `UnitList[BaseGarrisonUnits].SCC_AnyGetsKilled()` → delay `0.1 s` → `IncrementValue(GV[BaseDamage], 1)` → `Restart()`.
2. **Reinforcement Trigger (`GV[BaseActive] == 1 AND GV[BaseDamage] > 2`):**
   - Checks neighboring airfields in proximity priority order for the first one with `GV[NeighborActive] == 1`.
   - Fires that neighbor's `SCC_NumAlive` scaling CA (`2 / 3 / 4` jets) and commands `NeighborSupportGroup.FlyOrbit(BesiegedBaseWpt, Radius=5000, Altitude=7000)`.
- **Tactical payoff:** Capturing neighboring airfields first noticeably weakens the air response on remaining bases.

### Layer C — Milestone Counter-Attack Waves *(optional pacing spikes)*
At mission progress milestones (e.g., 40% and 80% objectives complete), launch an aggressive sweep from a rear enemy airbase:
1. Fire `SCC_NumAlive` CA (`3 / 4 / 5` jets, ~56% ECM lead) with `TakeOff`.
2. Wait **`180 s`** so the entire flight gets airborne and forms up.
3. Order `UnitGroup.FlyOrbit(CentralAO_Wpt, Radius=22000, Altitude=7000)`.
- If launching multiple waves from 2 rear bases, use a `Block` GlobalValue so Wave 2 launches from the alternate base.

### Layer D — Anti-Overwhelm Recurring Off-Map CAP
Keeps skies alive during lulls without ever piling onto an active furball:
1. **Setup:**
   - Place **5–7 off-map perimeter waypoints** `75–130 km` outside the AO at `5,000–7,500 m` altitude.
   - Create a smooth looping `Patrol Air` path (~150–200 km circumference, `6,000 m` alt) across the AO.
   - Create a 3-jet `ASF-30` group (`syncAltSpawns = True`, `respawnable = True`, `defaultBehavior = Path`) with its Default + `altSpawn`s placed at each perimeter waypoint.
2. **CAP Loop Sequence (started when mission action begins):**
   - Event 1: `delay = 780 s` (13 min; shorten to `480–600 s` for higher intensity).
   - Event 2: `waitCond` = **Zero alive enemy fighters in AO** — either `UnitList[allTrackedEnemyFighters].SCC_NumAlive(Equals;0;)` or `NOT UnitList[allTrackedEnemyFighters].SCC_AnyNearWaypoint(CenterWpt, MapCoverRadius)`. **Include the CAP group itself in the list** so it never self-overlaps!
   - Action: Fire the **Perimeter Picker CA**, which uses a `1/N` `Chance` cascade where every branch ALSO checks **`NOT UnitList[allPlayers].SCC_AnyNearWaypoint(SpawnWpt_k, 90000)`** (90 km anti-pop-in guard!). On match, call `CAPGroup.ForceAltSpawn(k)` and fire the `1 / 2 / 3` `SCC_NumAlive` spawn CA.
   - Event 3: `Restart()`.
