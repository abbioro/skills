---
name: vtol-vr-editor
description: >-
  Inspect, decode, edit, extend, and validate VTOL VR mission (.vts/.vtsb),
  campaign (.vtc/.vtcb), and linked map files directly via structured ConfigNode
  editing or pytol. Use whenever the user asks to understand, modify, debug, or
  build VTOL VR missions — including adding units, SAM sites, waypoints, paths,
  unit groups, triggers, conditionals, sequences, timed events, global values,
  objectives, briefings, weather, or multiplayer slots.
---

# VTOL VR Mission Editor Skill

Work directly with VTOL VR mission (`.vts` / `.vtsb`) and campaign (`.vtc` / `.vtcb`) files without guessing schema details or breaking existing scenarios.

## Direct Editing vs. `pytol` (Decision Rule)

- **Default: Direct structured editing via [scripts/vts_tool.py](./scripts/vts_tool.py)**
  - **Use for**: Inspecting, editing, debugging, or extending **any existing** `.vts` / `.vtsb` / `.vtc` / `.vtcb` file (adding triggers, conditionals, waypoints, paths, units, objectives, equipment changes, MP slots, briefings), OR building targeted missions from a clean template.
  - **Why**: 100% lossless round-trip of all VTOL VR 1.12+ features (EF-24G, T-55, EW/EMWS, custom static objects, complex `ConditionalAction`/`SEQUENCE` graphs, multiplayer), zero dropped fields, zero external dependency drift, and built-in referential validation.
- **Optional: `pytol` (`pip install pytol`)**
  - **Consider only when**: The user explicitly wants to *procedurally generate* a brand-new mission from scratch using `pytol`'s Python mission-builder API and heightmap/city/road placement helpers.
  - **Caveat**: `pytol` is optional and aimed at fresh procedural generation rather than lossless editing of existing Workshop missions. For sampling map terrain heights locally, compute directly from the map's `height0..3.png` + `.vtm` using the exact mesh rules in Rule 10 below (no external packages beyond Pillow/numpy needed).

## Reference Docs (Read On Demand)

1. **Format, Syntax, Campaigns, Map Link, Waypoints, Paths, UnitGroups, Bases, StaticObjects, Weather, Briefings**:
   [references/mission_format_spec.md](./references/mission_format_spec.md)
2. **All 96 Verified `unitID`s, `UnitFields` per Class, `altSpawn`, `carrierSpawns`, & All Vehicle Equipment IDs**:
   [references/units_and_equipment.md](./references/units_and_equipment.md)
3. **All Logic Systems (`GlobalValues`, `Conditionals` + 11 `COMP` types, `TRIGGER_EVENTS`, `ConditionalActions`, `EventSequences`, `TimedEventGroups`, `RandomEvents`, `OBJECTIVES` + `OBJECTIVES_OPFOR`) & All 172 `EventTarget` Actions**:
   [references/logic_and_events.md](./references/logic_and_events.md)
4. **Ground Convoys & `Path` / `SetFormation` / `MovePath` Reference** (Fatal Skies gold-standard recipe):
   [references/ground_convoys_and_paths.md](./references/ground_convoys_and_paths.md)

## Non-Negotiable Format Rules (Avoid Silent In-Game Bugs)

1. **Workshop `+88` Encoding**: `.vtsb` / `.vtcb` / `.vtmb` files are byte-shifted by `+88` (`decode = (b - 88) & 0xFF`; a few `.vtsb` files are already plaintext—`vts_tool.py` auto-detects both). Local editable missions in `CustomScenarios/` are plaintext `.vts` / `.vtc`.
2. **String Escaping**:
   - Newlines inside values MUST be `///n` (never literal newlines).
   - Any value containing `=`, `{`, `}`, `<`, `>`, `"`, or non-ASCII characters MUST be serialized as `{key} = {value}` (`vts_tool.py` handles this automatically).
   - List values (`points`, `targets`, `factors`, `radarUnits`, `allowedEquips`, `unitList`, `methodParameters`, `preReqObjectives`) end with a trailing `;`.
3. **Coordinate System**: `(X, Y, Z)` in meters (`X`=East, `Y`=Altitude MSL, `Z`=North), matching the referenced `mapID` `.vtm` terrain. Rotations are `(pitch, headingDeg, roll)` with `0°`=North, `90°`=East.
4. **Two-Way `UNITGROUPS` Sync**:
   - `UNITGROUPS -> ALLIED|ENEMY -> <NATO> = <type>;<uid1>;<uid2>;...;` where `<type>` is **`0`=Ground, `1`=Sea, `2`=Air**, plus `<NATO>_SETTINGS { syncAltSpawns = False }`.
   - Every member unit MUST also have `unitGroup = Allied:<NATO>` or `Enemy:<NATO>` in its `UnitFields`.
   - In `EventTarget` (`targetType = UnitGroup`), `targetID` is numeric: **`100..125`** for Allied `Alpha..Zulu`, **`200..225`** for Enemy `Alpha..Zulu` (use `nato_group_target_id()`).
5. **Exact `System` `targetID` Routing** (wrong `targetID` silently fails!):
   - `0` = General / Audio / Weather / Wind / Flares / GPS / Funds / `FireConditionalAction` / `FireRandomEvent`
   - `1` = `DisplayMessage` / `DisplayMessageTeam` / `DisplayControlMessage` / `DisplayMessageWithVideo` / `HideMessage`
   - `2` = Global Value math (`SetValue`, `IncrementValue`, `DecrementValue`, `MultiplyValue`, `ResetValue`, `AddValues`, `SubtractValues`, `MultiplyValues`, `CopyValue`)
   - `3` = Bulk AI unit actions (`SpawnUnits`, `KillUnits`, `SetEngage`)
6. **Conditional Method & Comparison Traps**:
   - **Player units** (`PlayerSpawn`, `MultiplayerSpawn`, `MultiplayerSpawnEnemy`) use **`SCC_*`** (`SCC_IsAlive`, `SCC_Landed`, `SCC_DetectedBy`, `SCC_Altitude`, `SCC_FuelLevel`, `IsUnitInsidePath`, `IsUnitXOfPath`); **AI units** use **`SC_*`** (`SC_IsAlive`, `SC_IsLanded`, `SC_DetectedBy`, `SC_HealthLevel`, `SC_FuelPercent`, `SC_MissileDestroyed`). Both support `SCC_NearWaypoint` and `SCC_GetsKilled`.
   - `SCCGlobalValue` and `SCCMPTeamStats` use `Equals`, `Greater_Than`, `Less_Than` — whereas `SCCGlobalValueCompare` uses `Equals`, `NotEquals`, `Greater`, `Greater_Or_Equal`, `Less`, `Less_Or_Equal`!
7. **Global `objectiveID` Namespace**: `OBJECTIVES` (Allied) and `OBJECTIVES_OPFOR` (MP OPFOR) share a single `objectiveID` space—never duplicate an ID across them.
8. **Radar-Guided SAMs Require `radarUnits`**: Launchers (`SamBattery1`, `MAD-4Launcher`, `PatriotLauncher`, `AlliedBackstopSAM`, `slmrmLauncher`, `SLAIM120Truck`) will NOT fire unless `UnitFields.radarUnits = <radarUnitId>;` points to a matching radar unit!
9. **LF-Only Line Endings & VTOL VR 1.13+ Header Keys**:
   - **NEVER write Windows CRLF (`\r\n`)** into `.vts` / `.vtc` / `.vtm` files (e.g. avoid `Path.write_text()` without `newline="\n"` on Windows; use `VTSDocument.save()` or `write_bytes(...encode("utf-8"))`). VTOL VR splits ConfigNode lines on `\n` only, leaving trailing `\r` attached to values (`campaignID`, `vehicle`, etc.), which causes `Vehicle T-55\r not found!` and `ScenarioInfoWindow.Open()` `NullReferenceException` crashes on load!
   - Always include **`addNewEquips = Add`** (default, or `Omit` if locking out future weapons) and **`forcedEquips = ;;;;;;;`** on `CustomScenario`. Omitting `addNewEquips` (`Undefined`) forces the Mission Editor to pop open `ScenarioInfoWindow` on load.
10. **`StaticObjects` Exact Terrain Mesh, `StaticPrefab` Flattening & Wall Orientation Rules**:
    - **Reconstruct VTOL VR's EXACT triangulated terrain mesh (CRITICAL — verified `0.0006 m` median error!)**:
      1. Load base vertex heights from 4-layer `height0.png..height3.png` when present (`Y = -80.0 + (R0 + R1 + R2 + R3) / (4.0 * 255.0) * 6080.0`; `height.png` alone is coarse 8-bit `23.84 m`/step!).
      2. **Pre-apply `StaticPrefab` `VTTModFlatRect` flattening to the discrete `153.6 m` vertex grid FIRST (BEFORE interpolating!)** for every `airbase1`, `airbase2`, `airbase3`, and `dock1` in `<mapID>.vtm` (`airbase1`: center `(288.73,-122.06)`, extents `(905.4,1795.76)`, radius `579.7`; `airbase2`: `(72,26.42)`, `(791.2,1534.7)`, `550`; `airbase3`: `(428,-314)`, `(1660.1,2042.17)`, `580`; `dock1`: `(0,-206)`, `(223.63,150)`, `71`). Applying flatten *after* interpolation instead of on the discrete vertices creates 1–2 m float/bury errors across the blend ramp!
      3. **Interpolate using VTOL VR's uniform `NW–SE` `(0,0)–(1,1)` triangle diagonal on EVERY quad** (`if tx >= ty: v00 + tx*(v10-v00) + ty*(v11-v10)` else `v00 + tx*(v11-v01) + ty*(v01-v00)` — NOT bilinear and NOT checkerboard; verified `0.0006–0.0009 m` median error across both even and odd skewed cells!).
    - **Tracked ground unit `height_from_surface = +0.57 m`:** `enemyMBT1`, `alliedMBT1`, `SAAW`, `Artillery`, `slmrmLauncher`, and `slmrmRadar` have their prefab pivot **`0.57 m` above their treads** (`height_from_surface = 0.57`). Always add `+0.57 m` to their `globalPosition.y` (and align ground vehicle `rotation` with `terrain_euler`) so they sit cleanly on top of the terrain instead of sinking up to their turrets!
    - **Conform walls/barriers/tents/pads to terrain slope**: For wall chains (`add_wall_line`), fit each piece's `Y = min(h_mid, (h0+h1)/2) - 0.15` and `pitch = -atan2(h1 - h0, seg_len)` directly to its two endpoints so pieces straddling a triangle seam never float or dip underground. For standalone props (`MilTent`, `CargoCrate`, `helipad`), sample `(dh_dx, dh_dz)` (`step = 4 m`): Unity left-handed **`pitch = -atan(slope_fwd)`**, **`roll = +atan(slope_right)`** (keep tall vertical props like `WatchTower`, `FuelTank`, `Destructible_OilContainer` upright at `pitch=0, roll=0`).
    - **Faction traps (Allied vs Enemy prefabs):** `bunker1` / `ewRadarPyramid` / `staticAAA-20x2` are **Enemy** (`team = 1`), whereas **`bunker2`, `ewRadarSphere`, and `staticCIWS` are ALLIED (`team = 0`)**! Never place Allied prefabs inside an enemy base or enemy units will immediately destroy them on frame 1!
    - **Wall/Barrier Long Axis = Local Z**: All linear fortification prefabs (`HescoX4/8/8T/16/16T`, `ConcreteWallX1/3/5`, `ConcreteBarrierX1/3/7`) run **North–South at `yaw = 0°`** and **East–West at `yaw = 90°`**.
    - Verified piece lengths & seamless tiling pitches (in-game measured): `HescoX4` ≈ 5.6 m (pitch `5.5 m`), `HescoX8/T` ≈ 11.2 m (pitch `11.0 m`), `HescoX16/T` ≈ 22.4 m (pitch `22.0 m`, ~1.4 m/cell), `ConcreteBarrierX1` = 2 m, `ConcreteBarrierX3` = 6 m, `ConcreteBarrierX7` = 14 m, `ConcreteWallX1` ≈ 4.9 m, `ConcreteWallX3` ≈ 14.7 m, `ConcreteWallX5` ≈ 24.4 m (pitch `24.0 m`).
    - Verified building unit footprints (prevent clipping!): **`cylinderTent` / `alliedCylinderTent` are HUGE (~40 m wide × ~100 m long along local Z at `yaw = 0°`, `override_physical_radius = 51.3 m`)**—always leave ≥ 55 m side-to-side pitch and ≥ 115 m end-to-end pitch (and ≥ 55 m end clearance from perimeter walls!). `bunker1` ≈ 24 m diameter (`r = 11.8 m`), `bunker2` ≈ 20 m diameter (`r = 10.1 m`).
    - **Realistic base shapes (no hollow boxy squares):** Build FOBs/depots with terrain- and road-aligned shapes (L-shaped waterfront hubs, chamfered 45° polygons, or split compounds) using a point-to-point wall tiler (`wall_yaw = atan2(dx, dz)`, `n = ceil(L / pitch)`) so diagonal/chamfered walls stay seamless and contour-aligned with minimal dead space.
11. **`BezierRoads` Convoy Elevation & Single-File Rule (Prevent Buried or Off-Road Vehicles!)**:
    - Never trace a road `PATH` or spawn convoys by taking straight chords between raw `Segment.s` endpoints! Road segments may run either direction along a chain, and raised embankments/crests curve through `Segment.m`.
    - Always orient each segment `(a, m, b)` along the travel direction, evaluate the true **quadratic Bezier curve** `B(t) = (1-t)²·a + 2(1-t)t·m + t²·b` (~40–85 m steps), set `PATH` points to `max(B(t).y, terrainY) + 0.8 m`, and spawn road vehicles at `max(B(t).y, terrainY) + 1.5 m` so Unity drops them cleanly **onto** the raised asphalt collider instead of trapping them underneath it.
    - **Road vs. off-road convoy formations (1 shared `Smooth` path + `UnitGroup` `SetFormation` + `MovePath` — see [references/ground_convoys_and_paths.md](./references/ground_convoys_and_paths.md)):**
      - Multiple convoy `UNITGROUPS` can share **1 single `Smooth` `PATH`** (`loop = False`)—units placed mid-route join at their closest segment and continue forward without backtracking to `points[0]`.
      - Order each group's `UNITGROUPS` list strictly **front-to-back** (`MBTs front → IFVs/APCs → IRAPC/SHORAD & support toward rear`), set `behavior = Parked`, `defaultPath = null`, `stopToEngage = False`, matching `moveSpeed`, and activate at `t = 0` via a silent `TimedEventGroup` calling `UnitGroup.SetFormation(Column)` (for roads) or `SetFormation(Vee)` (for open off-road terrain) + `UnitGroup.MovePath(<pathId>)`. Never rely on default `UnitGroup` formation without `SetFormation(Column)` on roads or wingmen will spread off the road shoulders!
12. **`MultiplayerSpawn.UnitFields.equipment` Is a BLACKLIST (NOT a Whitelist!)**:
    - Unlike single-player `allowedEquips` / `CAMPAIGN.startingEquips` (whitelists), on `MultiplayerSpawn` / `MultiplayerSpawnEnemy` with `b_eqAssignmentMode = False`, **`UnitFields.equipment` lists BANNED / DISALLOWED weapons**!
    - Leave `equipment = ` empty to allow all weapons, or list **only** the weapons to ban (e.g. `equipment = t55_cagm-6;t55_cbu97x1;`). Putting allowed weapons into `equipment` bans all of them and leaves only the omitted weapons selectable!
13. **Airbase Pavement Height Offset (`+2.0 m` Above `StaticPrefab.globalPos.y`)**:
    - `airbase1`, `airbase2`, and `airbase3` flatten terrain to `base.globalPos.y`, **but their raised asphalt/hangar floor mesh (`asphaltMesh`) sits ~`+1.91 m` above `base.globalPos.y`** (hangar wall footings at `+1.41–1.50 m`, offices/doors/apron markings at `+1.87–2.02 m`).
    - Spawning `PlayerSpawn` / `MultiplayerSpawn` (or parked aircraft) at raw `base.globalPos.y` embeds the landing gear underneath the concrete slab, causing violent physics jerking/launching on spawn. Always place airbase aircraft spawns at **`base.globalPos.y + 2.0 m`** so wheels settle smoothly onto the pavement.
14. **Cockpit MFD Objective Formatting, Start Modes & Pop-ups**:
    - **Default to `startMode = Immediate` on combat objectives and `startMode = Final` on RTB:** Unless sequential gating (`PreReqs` / `Triggered`) is explicitly requested, start combat objectives `Immediate` (`autoSetWaypoint = True` on the priority initial objective only, `False` on the rest) and set the final RTB objective to `startMode = Final` (`autoSetWaypoint = True`). Because VTOL VR's MFD OBJ page focuses whichever `Immediate` objective initialized last on frame 0, setting RTB to `Immediate` steals initial MFD focus onto the bottom page and causes jarring MFD jumps as earlier objectives complete.
    - Keep `objectiveName` **short (≤ ~20 chars)**—VTOL VR automatically appends ` (X/Y)` (and a `min` suffix whenever `minRequired < total`) on the small MFD, so long titles or redundant `(Optional)` tags wrap and spill over `objectiveInfo`.
    - Set `minRequired` equal to total targets on vehicle/structure `Destroy` objectives (unless a forgiving threshold is truly needed, e.g. infantry) to avoid the extra `min` text.
    - Keep `objectiveInfo` to one short, simple sentence without distances/ranges. Avoid initial-spawn `DisplayMessage` banners (`TimedEventGroup`) and verbose `DisplayMessage` pop-ups on `completeEvent`—the briefing, MFD checklist, and built-in audio ding are enough feedback.
    - **Briefing hygiene:** Never repeat the mission title inside Slide 1 (VTOL VR already renders `scenarioName` above the briefing panel); keep `INTEL` general (convoy total vehicle count only, no static-depot counts that duplicate the MFD objective page); render tactical map labels large and bold (≥ 28–34 px TrueType with dark outline on a 760–1024 px image) for VR legibility.

## Standard Editing Workflow

### 1. Inspect the Mission First

```powershell
python <skill_dir>/scripts/vts_tool.py inspect <path/to/mission.vts_or_vtsb>
```

*(Where `<skill_dir>` is the directory containing this `SKILL.md`. `vts_tool.py` uses Python stdlib only — no external dependencies or `uv` required.)*

This prints scenario metadata, player/MP spawns, unit counts, waypoints, paths, unit groups, logic counts, objectives, and the **next free ID** in every namespace.

*(If editing a Workshop `.vtsb`, first decode it to a local editable `.vts` with `vts_tool.py decode <in.vtsb> <out.vts>`, or save directly as `.vts`.)*

### 2. Plan IDs, Coordinates & Wiring

- Consult the relevant reference doc(s) for exact `unitID`, `UnitFields`, `COMP`, `Objective`, or `EventTarget` signatures—never guess parameter names or types.
- If placing ground units or ground waypoints on a custom map, sample terrain elevation `Y` from the map's heightmap (or match nearby existing ground units/waypoints).
- Allocate fresh IDs using `doc.next_*_id()` so existing IDs are never clobbered.

### 3. Apply Edits Programmatically with `vts_tool.py`

Write a short Python edit script importing `vts_tool` (or edit via `VTSDocument`) so the existing mission tree is preserved losslessly:

```python
import sys
sys.path.insert(0, "<skill_dir>/scripts")  # directory containing this skill's scripts/vts_tool.py
from vts_tool import (
    VTSDocument, ConfigNode, make_event_target, make_display_message,
    make_param, nato_group_target_id,
)

doc = VTSDocument.load("path/to/mission.vts")

# Example: Add a waypoint + Proximity trigger that spawns Enemy:Alpha & shows a warning
wpt_id = doc.add_waypoint("Ambush Zone", 52000.0, 150.0, 64000.0)
doc.add_proximity_trigger(
    name="Enter Ambush Zone",
    waypoint_ref=wpt_id,
    radius=8000,
    trigger_mode="Player",
    proxy_mode="OnEnter",
    targets=[
        make_event_target("UnitGroup", nato_group_target_id("Enemy", "Alpha"), "SpawnAll", "Spawn All"),
        make_display_message("WARNING: Enemy interceptors scrambled!", duration=8),
    ],
)

doc.save("path/to/mission.vts")
```

For quick, small scalar tweaks on an already-plaintext `.vts` (e.g. changing `baseBudget`, `envName`, or `allowedEquips`), direct `edit_file` is also fine—still run `validate` afterward.

### 4. Validate Before Finishing (Required!)

```powershell
python <skill_dir>/scripts/vts_tool.py validate <path/to/edited_mission.vts>
```

Verify **0 errors** (and confirm any warnings are pre-existing rather than introduced by your edit).

### 5. Installing Edited Missions Into VTOL VR

- **Standalone mission**: Copy `<scenarioID>/` (containing `<scenarioID>.vts` plus any referenced audio/image files listed in `ResourceManifest`) to:
  `<SteamLibrary>\steamapps\common\VTOL VR\CustomScenarios\<scenarioID>\`
- **Campaign mission**: Copy into:
  `<SteamLibrary>\steamapps\common\VTOL VR\CustomScenarios\Campaigns\<campaignID>\<scenarioID>\` (with `<campaignID>.vtc` in `<campaignID>\`).
- **Custom maps (`mapID`)**: Local `CustomMaps\<mapID>\` ONLY loads **unpacked** `<mapID>.vtm` (LF-only) and `height.png` — NOT Workshop `.vtmb`/`.pngb` files! If sourcing a map from a Workshop dump, unpack it first before copying into `<SteamLibrary>\steamapps\common\VTOL VR\CustomMaps\<mapID>\` (or bundling in the campaign folder):
  ```powershell
  python <skill_dir>/scripts/vts_tool.py unpack-map <src_map_dir> <dst_map_dir>
  ```
