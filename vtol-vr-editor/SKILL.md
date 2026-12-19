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
  - **Caveat**: `pytol` is not installed by default in this workspace and is aimed at fresh procedural generation rather than lossless editing of existing Workshop missions. For reading map terrain heights locally, you can also use the workspace's own `vtolmap` package (`vtolmap.io`).

## Reference Docs (Read On Demand)

1. **Format, Syntax, Campaigns, Map Link, Waypoints, Paths, UnitGroups, Bases, StaticObjects, Weather, Briefings**:
   [references/mission_format_spec.md](./references/mission_format_spec.md)
2. **All 95 Verified `unitID`s, `UnitFields` per Class, `altSpawn`, `carrierSpawns`, & All Vehicle Equipment IDs**:
   [references/units_and_equipment.md](./references/units_and_equipment.md)
3. **All Logic Systems (`GlobalValues`, `Conditionals` + 11 `COMP` types, `TRIGGER_EVENTS`, `ConditionalActions`, `EventSequences`, `TimedEventGroups`, `RandomEvents`, `OBJECTIVES` + `OBJECTIVES_OPFOR`) & All 172 `EventTarget` Actions**:
   [references/logic_and_events.md](./references/logic_and_events.md)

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

## Standard Editing Workflow

### 1. Inspect the Mission First

```powershell
uv run python .agents/skills/vtol-vr-editor/scripts/vts_tool.py inspect <path/to/mission.vts_or_vtsb>
```

This prints scenario metadata, player/MP spawns, unit counts, waypoints, paths, unit groups, logic counts, objectives, and the **next free ID** in every namespace.

*(If editing a Workshop `.vtsb`, first decode it to a local editable `.vts` with `vts_tool.py decode <in.vtsb> <out.vts>`, or save directly as `.vts`.)*

### 2. Plan IDs, Coordinates & Wiring

- Consult the relevant reference doc(s) for exact `unitID`, `UnitFields`, `COMP`, `Objective`, or `EventTarget` signatures—never guess parameter names or types.
- If placing ground units or ground waypoints on a custom map in the workspace, sample terrain elevation `Y` from the map's heightmap (or match nearby existing ground units/waypoints).
- Allocate fresh IDs using `doc.next_*_id()` so existing IDs are never clobbered.

### 3. Apply Edits Programmatically with `vts_tool.py`

Write a short Python edit script importing `vts_tool` (or edit via `VTSDocument`) so the existing mission tree is preserved losslessly:

```python
import sys
sys.path.insert(0, ".agents/skills/vtol-vr-editor/scripts")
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
uv run python .agents/skills/vtol-vr-editor/scripts/vts_tool.py validate <path/to/edited_mission.vts>
```

Verify **0 errors** (and confirm any warnings are pre-existing rather than introduced by your edit).

### 5. Installing Edited Missions Into VTOL VR

- **Standalone mission**: Copy `<scenarioID>/` (containing `<scenarioID>.vts` plus any referenced audio/image files listed in `ResourceManifest`) to:
  `<SteamLibrary>\steamapps\common\VTOL VR\CustomScenarios\<scenarioID>\`
- **Campaign mission**: Copy into:
  `<SteamLibrary>\steamapps\common\VTOL VR\CustomScenarios\Campaigns\<campaignID>\<scenarioID>\` (with `<campaignID>.vtc` in `<campaignID>\`).
- If the mission uses a custom map (`mapID`), ensure `<mapID>\` is present in `<SteamLibrary>\steamapps\common\VTOL VR\CustomMaps\`.
