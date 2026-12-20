# VTOL VR Mission, Campaign & Map Format Specification

Empirically verified against **270 missions** (`.vtsb` / `.vts`, VTOL VR `0.0.14` through `1.12.6f1`), **41 campaigns** (`.vtcb` / `.vtc`), and **123 custom maps** (`.vtmb` / `.vtm`) in `reference/`.

---

## 1. File Types, Locations & Workshop Encoding

### File Extensions & Directories

| File Type | Local Editable Ext | Workshop Packed Ext | Root Node | Local VTOL VR Directory |
| :--- | :--- | :--- | :--- | :--- |
| **Scenario / Mission** | `.vts` | `.vtsb` | `CustomScenario` | `CustomScenarios/Campaigns/<campaignID>/<scenarioID>/` or `CustomScenarios/<scenarioID>/` |
| **Campaign** | `.vtc` | `.vtcb` | `CAMPAIGN` | `CustomScenarios/Campaigns/<campaignID>/<campaignID>.vtc` |
| **Custom Map** | `.vtm` | `.vtmb` | `VTMapCustom` | `CustomMaps/<mapID>/<mapID>.vtm` |
| **Heightmap PNG** | `.png` | `.pngb` | *(binary PNG)* | `CustomMaps/<mapID>/height0..3.png`, `height.png` |
| **Livery** | `.vtl` | `.vtlb` | `LIVERY` | `CustomLiveries/` |

Local VTOL VR root on Windows: `<SteamLibrary>\steamapps\common\VTOL VR\`.
Steam Workshop downloads live in `<SteamLibrary>\steamapps\workshop\content\667970\<workshopID>\` (alongside `WorkshopItemInfo.xml`, mission folders, audio/image assets, and optionally a bundled `<mapID>/` map folder and `CustomAssets/<assetWorkshopID>/` folders).

### Steam Workshop `+88` Byte-Shift Encoding

Packed Workshop files (`.vtsb`, `.vtcb`, `.vtmb`, `.pngb`, `.vtlb`, `.cfgb`, `.jpgb`) are UTF-8 plaintext or raw media bytes obfuscated with a constant byte shift of `+88` (`0x58`) modulo 256:

- **Decode**: `decoded_byte = (raw_byte - 88) & 0xFF`
- **Encode**: `packed_byte = (raw_byte + 88) & 0xFF`

> **Edge case observed in corpus**: A small fraction of `.vtsb` files (e.g., `Deep Assault.vtsb`) are actually unshifted plaintext despite the `.vtsb` extension. Always auto-detect by checking whether the first 64 bytes already contain `CustomScenario`, `CAMPAIGN`, or `VTMapCustom` before applying `-88`.

---

## 2. ConfigNode Text Syntax & Escaping Rules

VTOL VR `.vts`, `.vtc`, and `.vtm` files all use the same hierarchical `ConfigNode` text format (tab-indented):

```text
NodeName
{
	key = value
	ChildNode
	{
		subKey = subValue
	}
}
```

### Critical Serialization Rules (Never Break These)

1. **Newlines inside string values**: Encoded literally as `///n` (never raw line breaks inside `key = value`!).
   ```text
   text = Line one.///n///nLine two.
   ```
2. **Brace escaping (`{key} = {value}`)**: Whenever a value contains `=`, `{`, `}`, `<`, `>`, `"`, or certain special symbols/Unicode characters, VTOL VR's `ConfigNode` wraps **both** the key and value in `{...}`:
   ```text
   {blockName} = {B == -1}
   {objectiveInfo} = {Land at secret base (recommended speed <200 knots)}
   {text} = {SHEMYA///n======///nBravo wing's target...}
   ```
   - When **parsing**: if both key and value start with `{` and end with `}`, unwrap the outer braces to get the logical key/value.
   - When **serializing**: if the value contains any of `= { } < > "` (or non-ASCII characters), write `{key} = {value}`; otherwise write `key = value`.
3. **Vectors**: 3D coordinates are parenthesized comma-space tuples `(x, y, z)` in **meters** (double precision for positions, float for rotations in Euler degrees `(pitch, yaw, roll)`).
4. **Semicolon-delimited lists**: Almost all list values (`allowedEquips`, `points`, `targets`, `radarUnits`, `factors`, `unitList`, `methodParameters`, `preReqObjectives`, `carrierSpawns`, etc.) end with a **trailing semicolon** `;` (e.g. `1;2;3;`). Empty lists are empty string `` or `null` depending on the field.
5. **Booleans**: Capitalized C# `True` / `False`.
6. **Empty / Unset references**: Some fields use `null` (e.g., `waypoint = null`, `unitGroup = null`, `defaultPath = null`, `defaultOrbitPoint = null`, `methodParameters = null`), while others use empty string `` (e.g., `rtbDestination = `, `campaignID = `, `spawnFlags = `). Follow the exact convention per field below.
7. **Text interpolation**: Strings in `objectiveInfo`, `DisplayMessage`, etc. can embed live Global Value integers using `%gv-<id>%` (e.g. `objectiveInfo = Timer: %gv-73%`).
8. **Unix LF (`\n`) line endings ONLY**: Always serialize `.vts`, `.vtc`, and `.vtm` files with pure `\n` (never Windows CRLF `\r\n`!). VTOL VR's ConfigNode parser splits on `\n` only, so trailing `\r` characters stay appended to scalar values (breaking `campaignID`, `vehicle` lookup, etc., and causing `ScenarioInfoWindow.Open()` `NullReferenceException` crashes in the Mission Editor). In Python on Windows, write via `VTSDocument.save()`, `write_bytes(text.encode("utf-8"))`, or `write_text(..., newline="\n")`.

---

## 3. Coordinate System & Map Link (`.vtm` ↔ `.vts`)

Mission coordinates in `.vts` (`globalPosition`, `globalPoint`, `globalPos`, `points`, `FixedPoint`) share the **exact** world-space coordinate system of the referenced `mapID` (`.vtm` + `height0..3.png`):

- **Axes**:
  - `X`: East (meters), `[0, mapSize * 3072]`
  - `Y`: Altitude MSL (meters), `0` = sea level, range `[-80, 6000]`
  - `Z`: North (meters), `[0, mapSize * 3072]`
- **Rotation**: `(pitch, headingDeg, roll)` — `0°` = North (`+Z`), `90°` = East (`+X`), `180°` = South (`-Z`), `270°` = West (`-X`).
- **Map scale**: `1 chunk = 3072 m`, `20 px/chunk = 153.6 m/px`. A standard `mapSize = 64` map spans `196,608 m × 196,608 m` (`1281 × 1281` heightmap px).
- **Height sampling (CRITICAL: Prefer `height0..3.png` over `height.png`!)**:
  - Single-file `height.png` is 8-bit quantized (`6080 / 255 = 23.84 m`/step!), causing `StaticObjects` to float or sink on gentle slopes!
  - Whenever a map folder contains **`height0.png`, `height1.png`, `height2.png`, `height3.png`** (4-layer 10-bit heightmap), compute base terrain elevation (~1 cm precision!) by summing their red/grayscale channels:
    `Y = -80.0 + (R0 + R1 + R2 + R3) / (4.0 * 255.0) * 6080.0` (bilinear interpolation with `fx = (X/worldSize)*(W-1)`, `fy = (1 - Z/worldSize)*(H-1)`).
  - **Apply `StaticPrefab` `VTTModFlatRect` flattening to the discrete vertex grid FIRST, then uniform `NW–SE` triangulate (CRITICAL — `0.0006 m` accuracy!):** In-game, `airbase1`, `airbase2`, `airbase3`, and `dock1` modify the discrete `153.6 m` terrain grid vertices (`g_flat[iy, ix]`) BEFORE Unity triangulates each quad (`dock1`: `center=(0,-206)`, `extents=(223.63,150)`, `radius=71`; `airbase1`: `(288.73,-122.06)`, `(905.4,1795.76)`, `579.7`; `airbase2`: `(72,26.42)`, `(791.2,1534.7)`, `550`; `airbase3`: `(428,-314)`, `(1660.1,2042.17)`, `580`). Transform each vertex `(X - pos.x, Z - pos.z)` into prefab local XZ (`lx = dx*cos(yaw) - dz*sin(yaw)`, `lz = dx*sin(yaw) + dz*cos(yaw)`), compute `dist = hypot(max(|lx-cx|-ex, 0), max(|lz-cz|-ez, 0))`, and blend `h = pos.y + min(1, dist/radius)*(h - pos.y)` on the vertex grid. Then interpolate every `(X, Z)` inside quad `(x0, y0)` using VTOL VR's **uniform `NW–SE` `(0,0)–(1,1)` diagonal** on every cell (`if tx >= ty: v00 + tx*(v10-v00) + ty*(v11-v10)` else `v00 + tx*(v11-v01) + ty*(v01-v00)` — NOT bilinear and NOT checkerboard!). For tracked ground units (`enemyMBT1`, `alliedMBT1`, `SAAW`, `Artillery`, `slmrmLauncher`, `slmrmRadar`), also add their prefab `height_from_surface = +0.57 m` to `globalPosition.y`.
  - **Terrain-contour pitch/roll for `StaticObjects`**: Static objects do NOT auto-snap to terrain tilt in-game. For walls, barriers, Hescos, tents, crates, and helipads on sloped ground, sample `(dh_dx, dh_dz)` from the 4-layer heightmap and set Unity left-handed Euler `rotation = (pitch, yaw, roll)` where `pitch = -atan(dh_dx*sin(yaw) + dh_dz*cos(yaw))` and `roll = +atan(dh_dx*cos(yaw) - dh_dz*sin(yaw))` (sink ~0.15 m to prevent corner gaps). Keep tall vertical props (`WatchTower`, `FuelTank`, `Destructible_OilContainer`) upright `(0, yaw, 0)` sunk ~0.2–0.25 m.
  - **`BezierRoads` convoy & road `PATH` elevation**: Raised road embankments follow quadratic Bezier curves `B(t) = (1-t)²·a + 2(1-t)t·m + t²·b` (orienting each segment `(s, m, e)` vs `(e, m, s)` in travel order!). Never use sparse linear chords between `s` endpoints (chords dip underneath hill crests and trap vehicles inside the road embankment). Sample dense points along `B(t)`, lift road `PATH` points to `max(B(t).y, terrainY) + 0.8 m`, and spawn road vehicles at `max(B(t).y, terrainY) + 1.5 m` so they drop cleanly onto the top of the asphalt road collider.
- **Airbase / Airport references (`map:N` vs `unit:N`) & Pavement Elevation**:
  - `map:<id>` refers to a `StaticPrefab` (`airbase1`, `airbase2`, `airbase3`, etc.) with `id = <id>` in `<mapID>.vtm`!
  - `unit:<unitInstanceID>` refers to a carrier/ship unit in `UNITS` (e.g., `unit:2` for `AlliedCarrier`).
  - `wpt:<id>` (in `rtbWptID` / `refuelWptID`) refers to a `WAYPOINT` `id`.
  - **CRITICAL — Airbase concrete slab height (`+1.91 m`):** `airbase1`, `airbase2`, and `airbase3` flatten terrain to `StaticPrefab.globalPos.y`, but their asphalt/hangar floor mesh sits **`~+1.91 m` above `globalPos.y`** (hangar wall footings at `+1.41–1.50 m`, offices/doors/markings at `+1.87–2.02 m`). Always place `PlayerSpawn` / `MultiplayerSpawn` (and parked airbase aircraft) at **`base.globalPos.y + 2.0 m`**—spawning at raw `globalPos.y` embeds gear inside the concrete collider and causes violent physics jerking on spawn.

*(For full `.vtm` terrain/heightmap/road specification, see `.agents/skills/vtolvr-map-generator/references/format_spec.md`.)*

---

## 4. Campaign File Structure (`.vtc` / `.vtcb`)

A campaign file defines metadata and unlocks for a folder of `.vts` scenarios:

```text
CAMPAIGN
{
	campaignID = Sky Wars
	campaignName = Sky Wars
	description = An epic saga of a cartel's rise and fall.
	vehicle = F/A-26B
	startingEquips = fa26_droptank;fa26_gun;af_amraam;...;
	availability = All_Available
	multiplayer = False
	wsUploadVersion = 1
}
```

| Key | Values / Notes |
| :--- | :--- |
| `campaignID` | Folder/ID string matched by each scenario's `campaignID` |
| `campaignName` | Display title |
| `description` | Supports `///n` newlines; brace-escaped if special chars present |
| `vehicle` | `AV-42C`, `F/A-26B`, `F-45A`, `AH-94`, `T-55`, `EF-24G` (ignored/mixed in MP) |
| `startingEquips` | Semicolon-delimited equipment IDs unlocked at campaign start |
| `availability` | `All_Available` or `Sequential` |
| `multiplayer` | `True` / `False` |
| `wsUploadVersion` | Integer Workshop upload counter (optional) |

Each mission in the campaign sits in its own subfolder `<campaignFolder>/<scenarioID>/<scenarioID>.vts` with `campaignID = <campaignID>` and 0-based `campaignOrderIdx = 0, 1, 2, ...` (standalone scenarios use `campaignID = ` and `campaignOrderIdx = -1`).

---

## 5. Top-Level `CustomScenario` Structure (`.vts`)

### Top-Level Scalar Keys

| Category | Key | Type / Allowed Values | Notes |
| :--- | :--- | :--- | :--- |
| **Identity** | `gameVersion` | e.g. `1.12.6f1` | VTOL VR version that saved the file |
| | `campaignID` | string (empty if standalone) | Must match `.vtc` `campaignID` if in campaign |
| | `campaignOrderIdx` | int (`-1` if standalone, `0+` in campaign) | Mission ordering in campaign |
| | `scenarioName` | string | Display name in mission select |
| | `scenarioID` | string | Must match filename/folder ID |
| | `scenarioDescription` | string | Supports `///n` |
| | `mapID` | string | Matches `<mapID>.vtm` / built-in map ID |
| | `vehicle` | `AV-42C` \| `F/A-26B` \| `F-45A` \| `AH-94` \| `T-55` \| `EF-24G` | Single-player aircraft (see MP spawns for multi-aircraft MP) |
| **Equipment & Budget** | `allowedEquips` | `id1;id2;...;` | Single-player allowed weapons/pods |
| | `forcedEquips` | `;;;;;;;` or `hp0;hp1;...;` | Per-hardpoint forced loadout (use `;;;;;;;` when unused, not empty string) |
| | `addNewEquips` | `Add` \| `Omit` | **Required in VTOL VR 1.13+** (default `Add`); omitting it (`Undefined`) forces `ScenarioInfoWindow` open on editor load |
| | `forceEquips` | `True` / `False` | Lock player to `forcedEquips` |
| | `normForcedFuel` | float `0.0`–`1.0` | Forced fuel fraction when `forceEquips = True` |
| | `equipsConfigurable` | `True` / `False` | Allow player to change loadout in briefing |
| | `equipsOnComplete` | `id1;id2;...;` | Campaign equipment unlocked on mission win |
| | `baseBudget` | float/int | Starting Allied budget (single-player & MP Team A) |
| | `baseBudgetB` | float/int | Starting OPFOR/Team B budget (MP) |
| | `infiniteAmmo` | `True` / `False` | Infinite ammo toggle |
| | `infAmmoReloadDelay` | float (seconds) | Reload delay when `infiniteAmmo = True` |
| | `fuelDrainMult` | float (`1` = normal, `0` = infinite fuel) | Fuel burn multiplier |
| **Navigation** | `rtbWptID` | `""` \| `wpt:<id>` \| `unit:<id>` | Allied default RTB waypoint/carrier |
| | `refuelWptID` | `""` \| `wpt:<id>` \| `unit:<id>` | Allied default refuel waypoint/tanker |
| | `rtbWptID_B` | `""` \| `wpt:<id>` \| `unit:<id>` | OPFOR/Team B default RTB (MP) |
| | `refuelWptID_B` | `""` \| `wpt:<id>` \| `unit:<id>` | OPFOR/Team B default refuel (MP) |
| **Environment & Time** | `envName` | `day` \| `morning` \| `night` \| `Custom` | Lighting preset (`Custom` uses time/date fields below) |
| | `selectableEnv` | `True` / `False` | Let player pick time of day |
| | `defaultWeather` | int (`0`–`7` built-in, `8+` custom `WEATHER_PRESETS` id) | Initial weather preset |
| | `customTimeOfDay` | float `0.0`–`23.99` (hours) | Used when `envName = Custom` |
| | `timeOfDaySpeed` | float (`1` = real-time) | Day/night progression speed |
| | `overrideLocation` | `True` / `False` | Override sun angle lat/lon |
| | `overrideLatitude` / `overrideLongitude` | float (degrees) | Custom sun position |
| | `year` / `month` / `day` | int | Calendar date for sun angle |
| | `windDir` | float `0`–`360` (deg) | Wind direction |
| | `windSpeed` | float (m/s) | Base wind speed |
| | `windVariation` | float | Wind variation |
| | `windGusts` | float | Gust strength |
| **Rules & Saves** | `isTraining` | `True` / `False` | Marks mission as training scenario |
| | `qsMode` | `Anywhere` \| `None` | Quicksave policy |
| | `qsLimit` | int (`-1` = unlimited, `1+` = max quicksaves) | Quicksave count limit |
| **Multiplayer** | `multiplayer` | `True` / `False` | Enables multiplayer mode |
| | `mpPlayerCount` | int (`2`–`16+`) | Total lobby slots |
| | `autoPlayerCount` | `True` / `False` | Auto-size slots from `MultiplayerSpawn` count |
| | `overrideAlliedPlayerCount` / `overrideEnemyPlayerCount` | int | Manual per-team slot caps |
| | `mpBudgetMode` | `Life` \| `Slot` \| `Team` | How MP budget is allocated |
| | `separateBriefings` | `True` / `False` | Enable `Briefing_B` for OPFOR |
| | `scorePerKill_A` / `scorePerKill_B` | int | Points per kill (Team A / B) |
| | `scorePerDeath_A` / `scorePerDeath_B` | int | Points lost/awarded per death |

### Top-Level Child Sections (Canonical Order)

Every modern `.vts` contains these child blocks under `CustomScenario`:
1. `UNITS` — `UnitSpawner` nodes (all AI, player, MP spawns, ships, buildings)
2. `PATHS` — `PATH` nodes (navigation splines / polygon zones)
3. `WAYPOINTS` — `WAYPOINT` nodes + optional `bullseyeID` / `bullseyeID_B`
4. `UNITGROUPS` — `ALLIED` and `ENEMY` NATO group membership + `*_SETTINGS`
5. `TimedEventGroups` — `TimedEventGroup` nodes (+ optional `FOLDER_DATA`)
6. `TRIGGER_EVENTS` — `TriggerEvent` nodes (+ optional `FOLDER_DATA`)
7. `OBJECTIVES` — Allied `Objective` nodes
8. `OBJECTIVES_OPFOR` — OPFOR `Objective` nodes (MP; shares global `objectiveID` namespace!)
9. `StaticObjects` — `StaticObject` props / destructibles / spectator spots
10. `Conditionals` — `CONDITIONAL` logic trees (referenced by ID)
11. `ConditionalActions` — `ConditionalAction` if/else-if/else blocks
12. `EventSequences` — `SEQUENCE` state-machine / sequential event chains (+ optional `FOLDER_DATA`)
13. `RandomEvents` — `RANDOM_EVENT` weighted random action pickers
14. `BASES` — `BaseInfo` map airbase overrides (team, name, ILS)
15. `GlobalValues` — `gv` integer mission variables
16. `Briefing` / `Briefing_B` — `BRIEFING_NOTE` slides (text, image, audio)
17. `WEATHER_PRESETS` — Custom `PRESET` weather definitions
18. `ResourceManifest` — Indexed list of relative audio/image/video asset paths

---

## 6. Map-Space Sections: Waypoints, Paths, UnitGroups, Bases, StaticObjects

### `WAYPOINTS`

```text
WAYPOINTS
{
	bullseyeID = 0
	bullseyeID_B = 1
	WAYPOINT
	{
		id = 0
		name = Bullseye
		globalPoint = (65000.0, 250.0, 72000.0)
	}
}
```
- `id`: Unique integer (`0, 1, 2, ...`).
- `bullseyeID` / `bullseyeID_B`: Optional integer `WAYPOINT.id` designating Allied / OPFOR Bullseye.
- `globalPoint`: `(X, Y, Z)` in meters. Note: `Y` matters for 3D spherical triggers (`sphericalRadius = True`) and aircraft altitude waypoints.

### `PATHS`

```text
PATHS
{
	PATH
	{
		id = 0
		name = CAP Orbit Route
		loop = True
		points = (10000, 6000, 20000);(30000, 6000, 20000);(30000, 6000, 40000);(10000, 6000, 40000);
		pathMode = Smooth
	}
}
```
- `id`: Unique integer.
- `loop`: `True` (closed loop — required for `IsUnitInsidePath` polygon checks and looping patrols) or `False`.
- `points`: Semicolon-separated `(X, Y, Z)` tuples with trailing `;`.
- `pathMode`: `Linear` | `Smooth` | `Bezier`.

### `UNITGROUPS`

```text
UNITGROUPS
{
	ALLIED
	{
		Alpha = 2;1;2;3;
		Bravo = 0;10;11;12;
		Alpha_SETTINGS
		{
			syncAltSpawns = False
		}
		Bravo_SETTINGS
		{
			syncAltSpawns = False
		}
	}
	ENEMY
	{
		Echo = 1;50;51;
		Echo_SETTINGS
		{
			syncAltSpawns = False
		}
	}
}
```

**CRITICAL RULES FOR `UNITGROUPS`:**
1. **Valid group names**: Only the 26 NATO phonetic names: `Alpha`, `Bravo`, `Charlie`, `Delta`, `Echo`, `Foxtrot`, `Golf`, `Hotel`, `India`, `Juliet`, `Kilo`, `Lima`, `Mike`, `November`, `Oscar`, `Papa`, `Quebec`, `Romeo`, `Sierra`, `Tango`, `Uniform`, `Victor`, `Whiskey`, `Xray`, `Yankee`, `Zulu`.
2. **Value format**: `<groupType>;<unitInstanceID_1>;<unitInstanceID_2>;...;`
   - `0` = **Ground** (`GroundUnitSpawn` — soldiers, tanks, APCs, trucks, mobile SAMs, artillery)
   - `1` = **Sea** (`AISeaUnitSpawn` — carriers, cruisers, gunboats, mineboats)
   - `2` = **Air** (`AIAircraftSpawn`, `PlayerSpawn`, `MultiplayerSpawn`, `MultiplayerSpawnEnemy`)
   - Do **not** mix domains (Air/Ground/Sea) in one unit group!
3. **Two-way sync**: Every unit listed in `UNITGROUPS -> ALLIED -> Alpha` **MUST** also have `unitGroup = Allied:Alpha` in its `UnitFields` (and vice versa). Same for `ENEMY -> Echo` ↔ `unitGroup = Enemy:Echo`.
4. **Numeric `targetID` in `EventTarget`**: When an action targets a `UnitGroup`, `targetID` is NOT a string — it is:
   - **Allied**: `100 + NATO_index` (`Allied:Alpha` = `100`, `Allied:Bravo` = `101`, ..., `Allied:Zulu` = `125`)
   - **Enemy**: `200 + NATO_index` (`Enemy:Alpha` = `200`, `Enemy:Bravo` = `201`, ..., `Enemy:Zulu` = `225`)
5. **Settings block**: Each defined group `<Name>` has a sibling `<Name>_SETTINGS { syncAltSpawns = False|True }` node. When `True`, all units in the group pick the same `altSpawn` index when randomized.

### `BASES`

Overrides map airbases defined as `StaticPrefab` in `<mapID>.vtm`:
```text
BASES
{
	BaseInfo
	{
		id = 32
		overrideBaseName = Incirlik AB
		baseTeam = Allied
		CUSTOM_DATA
		{
			rwyils1 = 1070
		}
	}
}
```
- `id`: Matches `StaticPrefab.id` in the `.vtm` map file (same integer referenced by `map:<id>`).
- `baseTeam`: `Allied` | `Enemy`. Can be changed mid-mission via `EventTarget(targetType=Base, targetID=<id>, methodName=SetTeam)`.
- `CUSTOM_DATA`: Optional runway ILS frequencies (`rwyils1`, etc.).

### `StaticObjects`

Places mission-specific props, barriers, destructible targets, FARPs, or spectator cameras:
```text
StaticObjects
{
	StaticObject
	{
		prefabID = Destructible_OilRig
		id = 0
		globalPos = (85260.7, 0.0, 54321.1)
		rotation = (0, 180.0, 0)
	}
	StaticObject
	{
		prefabID = StaticSpectatorSpot
		id = 1
		globalPos = (47309.4, 1922.8, 55448.9)
		rotation = (0, 292.1, 0)
		Options
		{
			pointName = Central Hill Top
			team = Allied
			bothTeams = False
		}
	}
}
```

**28 Verified Built-In `prefabID`s**:
- **Barriers & Fortifications**: `HescoX4`, `HescoX8`, `HescoX8T`, `HescoX16`, `HescoX16T`, `ConcreteBarrierX1`, `ConcreteBarrierX3`, `ConcreteBarrierX7`, `ConcreteWallX1`, `ConcreteWallX3`, `ConcreteWallX5`, `WatchTower`
  - **CRITICAL Orientation & Length Rule (verified in-game)**: At `rotation = (0, 0, 0)`, every linear barrier/wall prefab runs **North–South (long axis along local Z)**! Set **`rotation = (0, 0, 0)`** for West/East perimeter walls (running N–S) and **`rotation = (0, 90, 0)`** for North/South perimeter walls (running E–W).
  - **Verified Piece Lengths & Seamless Tiling Pitches (measured in-game)**: `HescoX4` ≈ 5.6 m (`5.5 m` pitch), `HescoX8` / `HescoX8T` ≈ 11.2 m (`11.0 m` pitch), `HescoX16` / `HescoX16T` ≈ 22.4 m (`22.0 m` pitch; ~1.4 m per gabion cell), `ConcreteBarrierX1` = 2 m, `ConcreteBarrierX3` = 6 m, `ConcreteBarrierX7` = 14 m (`14.0 m` pitch), `ConcreteWallX1` ≈ 4.9 m, `ConcreteWallX3` ≈ 14.7 m, `ConcreteWallX5` ≈ 24.4 m (`24.0 m` pitch).
  - **U-Shaped Revetment Orientation (SAMs / Artillery)**: Always orient the **closed front blast wall facing the enemy/threat approach axis** and the **open side to the rear** (for resupply access), keeping ~12–14 m clearance from the unit center so radar/launcher outriggers don't clip the walls.
- **Base & Pad Props**: `FarpA`, `helipad`, `helipadSmall`, `MilTent`, `CargoCrate`, `FuelTank`, `platform0_1x1`, `platform1`, `platform2_2x2`, `VTOL4Crashed`, `ewRadarBuilding`
- **Destructibles**: `DestrTower`, `Destructible_Crane`, `Destructible_OilContainer`, `Destructible_OilRig` (can be checked with `SCCStaticObject` -> `SCC_IsDestroyed` and destroyed via `EventTarget(targetType=Static_Object, methodName=VTE_Destroy)`)
- **Spectator**: `StaticSpectatorSpot` (uses `Options` child with `pointName`, `team`, `bothTeams`)
- **Workshop Custom Static Objects**: Formatted as `<workshopID>.<assetName>_packed` and bundled under `CustomAssets/<workshopID>/` (`.cso`, `.csp`).

---

## 7. Briefings, Weather Presets, ResourceManifest & Editor Folders

### `Briefing` & `Briefing_B`

```text
Briefing
{
	BRIEFING_NOTE
	{
		text = Mission Overview///n///nDestroy the SAM battery at Waypoint 2.
		imagePath = Briefing\map_overview.png
		audioClipPath = Briefing\brief1.ogg
	}
}
```
- `Briefing` is shown to Single-Player and MP Allied (Team A); `Briefing_B` is shown to MP OPFOR (Team B) when `separateBriefings = True`.
- Paths use Windows backslashes relative to the scenario folder. Leave `imagePath = ` or `audioClipPath = ` empty if unused.

### `WEATHER_PRESETS`

Built-in `defaultWeather` IDs are `0`–`7`. Custom presets start at `id = 8`:
```text
WEATHER_PRESETS
{
	PRESET
	{
		id = 8
		data = Light Fog;2122.767;0.4226441;0.4484294;0;0;0;0;0.6;(1, 1, 1, 1);0.07172915;567.2765;1.554125;
	}
}
```
Semicolon fields in `data` (13 fields + trailing `;`):
`name;cloudAlt;cloudDensity;cloudCoverage;precipType_or_intensity;rain_or_storm;lightning;thunder;fogDensity;fogColorRGBA;fogHeightOrFalloff;visRange;turbulence;` (preserve existing presets verbatim or copy a verified preset template such as `New Preset;4000;0.5;0.5;0;0;0;0;0;(1, 1, 1, 1);1;3000;1.5;`).

### `ResourceManifest`

```text
ResourceManifest
{
	0 = Audio\brief1.ogg
	1 = Briefing\map_overview.png
}
```
Maps consecutive integer keys `0, 1, 2, ...` to every custom audio/image/video relative path referenced in `Briefing`, `Briefing_B`, `RadioMessage`, `PlayBGM`, `DisplayMessageWithVideo`, etc. Update this manifest whenever adding new media files so Steam Workshop bundles them.

### `FOLDER_DATA` (Optional Editor Organization)

`TRIGGER_EVENTS`, `EventSequences`, `TimedEventGroups`, and `GlobalValues` may contain an optional `FOLDER_DATA { ... }` child and items may have `ListFolderName` / `ListOrderIndex`. These are purely UI organization metadata for the in-game Mission Editor and have no runtime logic effect.
