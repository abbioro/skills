# VTOL VR Ground Convoys & `Path` Behavior Reference

Empirically verified against all **14 missions in Fatal Skies: SoD** (`reference/2801064169`) and **241 multi-unit ground convoys** (`223` `behavior = Path`, `18` `behavior = RailPath`, `592` `UnitGroup.MovePath`, `314` `UnitGroup.SetFormation`) across the 270-mission corpus.

---

## 1. How `behavior = Path` and `MovePath` Handle Starting Position

- **Placed along the path (mid-route)**: Units do **NOT** backtrack to `points[0]`. They join at the **closest point/segment on the path** and continue forward from there toward the end of the path (or around the loop if `loop = True`).
- **Placed behind `points[0]` (before path start)**: The closest point on the polyline is `points[0]`, so units drive straight forward to `points[0]` and then follow `points[0] -> points[1] -> ...`.
- **No road-network pathfinding**: Ground units follow path nodes directly in straight/smoothed segments; they do not automatically stay on map roads unless path points are placed closely along curves.

### Empirical Evidence from Fatal Skies: SoD & Corpus

| Pattern | Mission / Campaign | Setup | Observed Placement |
| :--- | :--- | :--- | :--- |
| **Mid-path convoy (non-loop)** | `[FS-06] Breach of Contract` | `Path 0` (`Road A Path`, 12.2 km, `loop=False`) | `Enemy:Charlie` spawns at `seg 0` (`71m, 59m, 48m, 39m`); `Enemy:Alpha` spawns **7.2 km down the same path** at `seg 16` (`7,254m, 7,228m, 7,200m`, `perp = 1.7–2.7m`). |
| **Mid-path convoy (non-loop)** | `[FS-06] Breach of Contract` | `Path 12` (`Port Path`, 15.9 km, `loop=False`) | `Enemy:November` spawns at `seg 0` (`83m, 70m, 57m`); `Enemy:Mike` spawns **3.5 km down the same path** at `seg 5` (`3,508m, 3,493m, 3,471m`). |
| **Solo patrols spread on loop** | `[FS-06] Breach of Contract` | `Path 10` (`City Patrol A Path`, 7.5 km, `loop=True`, `behavior=Path`, `unitGroup=null`) | 3 solo vehicles placed at `seg 10` (`1.8 km`), `seg 18` (`4.1 km`), and `seg 24` (`6.1 km`), all within `0.2–3.0 m` of centerline. |
| **Large solo patrol loop** | `Dynamic Liberation` | `Path 13` (`City C-1+2 patrol`, 88 km, `loop=True`, `behavior=Path`, `unitGroup=null`) | 28 solo `enemyMBT1` units scattered across `seg 0` through `seg 55` (`perp < 3 m`), each patrolling forward from its spawn segment. |
| **Staged behind `points[0]`** | `[FS-08] Diplomatic Immunity` & `[FS-04] Midnight Strike` | `UnitGroup` + `SetFormation(Column)` + `MovePath` | Vehicles lined up single-file behind `points[0]` at `-7m, -19m, -34m` (`Allied:Alpha`), `-8m, -17m, -28m` (`Allied:Echo`), and `-8m, -17m, -27m` (`Enemy:Delta`). |

---

## 2. Comparing the Three Ways to Move Ground Units Along a Path

### A. `UnitGroup` (Ground) + `SetFormation(Column)` + `MovePath` *(Recommended for Convoys)*
This is the standard pattern used for **nearly every convoy in Fatal Skies: SoD**:
- VTOL VR's `GroundSquad` leader-follower AI takes control: the **first unit listed in `UNITGROUPS`** leads the path, and all remaining vehicles follow in a coordinated single-file `Column` with spacing and speed matching.
- Supports dynamic formation switching mid-route (e.g., in `[FS-02] Enemy of my Enemy`, `Enemy:Foxtrot` and `Enemy:Mike` move in `Vee` across open terrain, then a trigger calls `SetFormation(Column)` as they enter city streets).

### B. Individual `behavior = Path` + `defaultPath` (`unitGroup = null`)
- Best for **widely spaced independent patrol vehicles** (e.g., 1–2 km apart on a looping route) or short infantry walks.
- **Not ideal for tight convoys**: Each vehicle drives independently without spacing coordination, leading to bunching, overtaking, or clipping if speeds differ or a vehicle pauses.

### C. `behavior = RailPath` *(Legacy / Rare)*
- Used **0 times** in Fatal Skies and only 18 convoys across 270 missions (mostly older missions like `Sky Wars` and `Korengal Valley`, where ungrouped vehicles are pre-spaced 15–30 m apart behind `points[0]`).
- Pins each unit rigidly to the spline without `GroundSquad` formation coordination. Prefer `UnitGroup` + `SetFormation(Column)` + `MovePath` for modern missions.

---

## 3. Fatal Skies Gold-Standard Recipe for a Single-File Convoy

### Step 1: Draw the Path
- Use **`pathMode = Smooth`** for road convoys (`Linear` is mainly used for short/angular tracks).
- Place path points tightly through road turns (Fatal Skies typically uses **20–59 points** for an 8–27 km road route).
- Set `loop = False` for one-way convoys (stops at the final point) or `loop = True` for continuous patrols.

### Step 2: Place Vehicles Front-to-Back
- Place vehicles in a single-file line **either right along segment 0 (or any mid-path segment) or right behind `points[0]`**.
- Space vehicles **~12–25 m apart**, within **`1–4 m` laterally** of the centerline, all rotated to face the path heading.
- Configure `UnitFields`:
  - `behavior = Parked` and `defaultPath = null` (let the `MovePath` action start the group cleanly; alternatively `behavior = Path` + `defaultPath = <id>` if starting immediately).
  - **`stopToEngage = False`** on tanks/APCs/IFVs/SAAWs so a lead vehicle does not brake mid-road to duel a target and stall the column.
  - Matching `moveSpeed` (`Slow_10`, `Medium_20`, or `Fast_30`) across all vehicles in the convoy.
  - Matching `unitGroup = Enemy:Charlie` (or `Allied:<NATO>`).

### Step 3: Order `UNITGROUPS` Front-to-Back
List the **lead (front-most) vehicle first** in `UNITGROUPS`, matching physical order along the path, so vehicles don't have to swap places when `Column` formation engages:

```text
UNITGROUPS
{
	ENEMY
	{
		Charlie = 0;23;24;25;26;
		Charlie_SETTINGS
		{
			syncAltSpawns = False
		}
	}
}
```
*(In `[FS-06] Breach of Contract`, `#23` is at `71.3m`, `#24` at `59.3m`, `#25` at `48.1m`, `#26` at `38.6m`.)*

### Step 4: Activate with `SetFormation(Column)` + `MovePath`
Fire these `EventTarget` actions together (in a `TimedEventGroup` with `beginImmediately = True`, `initialDelay = 0`, or in a `TriggerEvent` / `EventSequence`):

```text
EventTarget
{
	targetType = UnitGroup
	targetID = 202
	eventName = Spawn All
	methodName = SpawnAll
}
EventTarget
{
	targetType = UnitGroup
	targetID = 202
	eventName = Set Formation
	methodName = SetFormation
	ParamInfo
	{
		type = GroundSquad+GroundFormations
		value = Column
		name = formation
	}
}
EventTarget
{
	targetType = UnitGroup
	targetID = 202
	eventName = Move Path
	methodName = MovePath
	ParamInfo
	{
		type = FollowPath
		value = 0
		name = path
	}
}
```
*(Remember: `targetID = 100 + NATO_idx` for Allied groups, `200 + NATO_idx` for Enemy groups — e.g., `Enemy:Charlie` = `202`.)*
