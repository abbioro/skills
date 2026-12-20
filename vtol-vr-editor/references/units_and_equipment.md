# VTOL VR Units, UnitFields & Equipment Reference

Empirically verified across **44,043 `UnitSpawner` instances** and **270 missions** in `reference/`.

---

## 1. `UnitSpawner` Anatomy

Every unit in `UNITS` is a `UnitSpawner` node:

```text
UnitSpawner
{
	unitName = SAM Launcher 1
	globalPosition = (125703.82, 849.88, 86100.36)
	unitInstanceID = 66
	unitID = SamBattery1
	rotation = (0, 88.74, 0)
	spawnChance = 100
	lastValidPlacement = (125703.82, 849.88, 86100.36)
	editorPlacementMode = Ground
	onCarrier = False
	mpSelectEnabled = True
	spawnFlags = 
	UnitFields
	{
		...
	}
}
```

### `UnitSpawner` Common Keys

| Key | Type / Values | Notes |
| :--- | :--- | :--- |
| `unitName` | string | Display/editor name (brace-escaped `{unitName}` if special chars) |
| `globalPosition` | `(X, Y, Z)` | World position in meters (`Y` = MSL altitude) |
| `unitInstanceID` | int | **Globally unique integer ID** across all `UNITS` |
| `unitID` | string | Exact VTOL VR unit prefab ID (see Section 2 below — case-sensitive!) |
| `rotation` | `(pitch, yawDeg, roll)` | Heading in degrees (`0`=N, `90`=E, `180`=S, `270`=W) |
| `spawnChance` | int `0`–`100` | Probability (%) unit spawns (optional in newer versions; default `100`) |
| `lastValidPlacement` | `(X, Y, Z)` | Editor fallback position (set equal to `globalPosition`) |
| `editorPlacementMode` | `Ground` \| `Air` \| `Sea` \| `Unknown` | Editor snap mode |
| `onCarrier` | `True` / `False` | True if parked on a carrier/cruiser deck |
| `mpSelectEnabled` | `True` / `False` | Whether MP unit selector includes this unit |
| `spawnFlags` | `""` or `carrier;` | Set `carrier;` when spawned on a carrier deck |
| `parentSpawnerID` | int (optional) | Used when a unit starts loaded inside another unit (e.g., `AlliedSoldier` inside `AV-42CAI`) |

### Alternate Spawns (`altSpawn`)

Any `UnitSpawner` can contain one or more `altSpawn` child nodes (selectable via `RandomizeAltSpawn` or `ForceAltSpawn(1..N)`, where index `1` = first `altSpawn`, etc.):

```text
	altSpawn
	{
		globalPos = (106184.88, 56.11, 53207.44)
		rotation = (0, 87.85, 0)
		weight = 100
		placementMode = Ground
		onCarrier = False
		mpSelectEnabled = True
		unitFields
		{
			...  # lowercase 'unitFields' inside altSpawn!
		}
	}
```
> **Note the casing**: `UnitFields` (capital U) on `UnitSpawner`, vs `unitFields` (lowercase u) inside `altSpawn`!

---

## 2. All 96 Verified `unitID`s (Case-Sensitive!)

### Player & Multiplayer Spawns

| `unitID` | Faction | Role |
| :--- | :--- | :--- |
| `PlayerSpawn` | Allied | Single-player aircraft spawn |
| `MultiplayerSpawn` | Allied | MP Team A aircraft spawn slot |
| `MultiplayerSpawnEnemy` | Enemy | MP Team B aircraft spawn slot |

### Allied Aircraft

| `unitID` | Role |
| :--- | :--- |
| `FA-26B AI` | Multi-role fighter (AI) |
| `F-45A AI` | Stealth V/STOL fighter (AI) |
| `AV-42CAI` | VTOL troop transport / gunship (AI) |
| `T-55 AI` | Light fighter / trainer (AI) |
| `EF-24 AI` | Electronic warfare fighter (AI) |
| `ABomberAI` | Heavy bomber (AI) |
| `KC-49` | Aerial refueling tanker |
| `E-4` | Allied AWACS (`commsEnabled`, `awacsVoiceProfile`, `reportToGroups`) |
| `MQ-31` | Allied carrier-capable UCAV drone |

### Enemy Aircraft

| `unitID` | Role |
| :--- | :--- |
| `ASF-30` | Enemy 4th-gen multirole fighter |
| `ASF-33` | Enemy light fighter |
| `ASF-58` | Enemy stealth 5th-gen fighter |
| `GAV-25` | Enemy VTOL fighter/attacker |
| `T-55 AI-E` | Enemy T-55 fighter |
| `EBomberAI` | Enemy heavy bomber |
| `AIUCAV` | Enemy UCAV drone |
| `AEW-50` | Enemy AWACS (`commsEnabled`, `awacsVoiceProfile`, `reportToGroups`) |

### Allied Ships

| `unitID` | Role |
| :--- | :--- |
| `AlliedCarrier` | Aircraft carrier (`carrierSpawns`, `hullNumber`, `lsoFreq`) |
| `AlliedAAShip` | Amphibious Assault Ship / LHA (`carrierSpawns`, `hullNumber`) |
| `EscortCruiser` | Guided-missile escort cruiser (`carrierSpawns` helipad slot, `hullNumber`) |

### Enemy Ships

| `unitID` | Role |
| :--- | :--- |
| `EnemyCarrier` | Enemy aircraft carrier (`carrierSpawns`) |
| `DroneCarrier` | Enemy drone carrier (`LaunchDrones` action) |
| `ESuperMissileCruiser` | Heavy missile cruiser |
| `DroneMissileCruiser` | Missile cruiser |
| `DroneGunBoat` | Patrol gunboat |
| `DroneGunBoatRocket` | Rocket gunboat |
| `MineBoat` | Explosive mine boat |

### Allied Ground Vehicles & Infantry

| `unitID` | Role |
| :--- | :--- |
| `AlliedSoldier` | Infantry rifleman (loadable into AV-42C / JTAC) |
| `AlliedSoldierMANPAD` | MANPADS infantry |
| `alliedMBT1` | Main battle tank |
| `APC` | Armored personnel carrier |
| `AlliedIFV` | Infantry fighting vehicle (`allowReload`, `reloadTime`) |
| `ALogisticTruck` | Logistics truck |
| `ARocketTruck` | MLRS rocket artillery (`defaultShotsPerSalvo`, `rippleRate`, `allowReload`, `reloadTime`) |
| `PhallanxTruck` | Mobile CIWS truck |
| `SRADTruck` | Mobile short-range air defense |
| `SLAIM120Truck` | Mobile NASAMS/AIM-120 SAM launcher (`radarUnits`) |
| `WatchmanTruck` | Mobile SAM search/track radar |
| `AJammerTruck` | Mobile EW jammer truck |
| `AMWSTruck Variant` | Mobile Missile Warning System coordinator (`radarUnits`, `decoyUnits`, `defenseUnits`, `jammerUnits`, `unitsToDefend`) |

### Enemy Ground Vehicles & Infantry

| `unitID` | Role |
| :--- | :--- |
| `EnemySoldier` | Infantry rifleman |
| `EnemySoldierMANPAD` | MANPADS infantry |
| `enemyMBT1` | Main battle tank |
| `EnemyAPC` | Armored personnel carrier |
| `IFV-1` | Infantry fighting vehicle (`allowReload`, `reloadTime`) |
| `IRAPC` | IR-missile anti-air APC |
| `SAAW` | Mobile radar-guided SPAAG (Shilka-style) |
| `Artillery` | Self-propelled artillery (`FireOnWaypoint`, `FireMultiOnWaypointRadius`, `FireOnUnit`) |
| `ERocketTruck` | Enemy MLRS rocket artillery (`defaultShotsPerSalvo`, `rippleRate`) |
| `ELogisticsTruck` | Enemy logistics truck |
| `MAD-4Launcher` | Mobile long-range SAM launcher (`radarUnits`, `allowHOJ`, `equips`) |
| `MAD-4Radar` | Mobile MAD-4 SAM radar |
| `slmrmLauncher` | Mobile medium-range SAM launcher (`radarUnits`, `equips`) |
| `slmrmRadar` | Mobile medium-range SAM radar |
| `EJammerTruck` | Enemy mobile EW jammer truck |
| `EMWSTruck` | Enemy Mobile Missile Warning System coordinator (`radarUnits`, `decoyUnits`, `defenseUnits`, `jammerUnits`, `unitsToDefend`) |

### Static SAMs, Radars, Defenses, Structures & Rearm Points

| Category | Allied `unitID`s | Enemy `unitID`s |
| :--- | :--- | :--- |
| **Static SAM Launchers** | `PatriotLauncher`, `AlliedBackstopSAM` | `SamBattery1` |
| **Static SAM Radars** | `PatRadarTrailer`, `BSTOPRadar` | `SamFCR`, `SamFCR2` |
| **Early Warning Radars** | `AlliedEWRadar`, `ewRadarSphere` | `ewRadarPyramid` |
| **Static AAA / CIWS** | `staticCIWS` | `staticAAA-20x2` |
| **Static UCAV Launcher** | — | `staticUcavLauncher` |
| **IR Missile Defense** | `aIRMDlauncher` | `eIRMDlauncher` |
| **EW Decoys** | `staticDecoyLauncherA`, `aDecoyRadarTransmitter` | `staticDecoyLauncher`, `eDecoyRadarTransmitter` |
| **Ballistic Missile Silos** | `missileSilo_a` | `missileSilo_e` |
| **Bunkers / Buildings** | `bunker2`, `bunkerHillsideAllied`, `alliedCylinderTent`, `factory1` | `bunker1`, `bunkerHillside`, `cylinderTent`, `factory1e` |
| **Rearm / Refuel Points** | `AlliedRearmRefuelPoint`, `...B`, `...C`, `...D` | `EnemyRearmRefuelPoint`, `...B`, `...C`, `...D` |

---

## 3. `UnitFields` Schema by Unit Class

### Common Combat Unit Fields (Most AI Units)
```text
engageEnemies = True            # True | False
detectionMode = Default         # Default | Force_Undetected | Force_Detected
spawnOnStart = True             # True | False (set False to spawn later via SpawnUnit / SpawnAll)
invincible = False              # True | False
respawnable = False             # True | False (allows re-spawning after death)
receiveFriendlyDamage = True    # True | False
```

### Player Spawns (`PlayerSpawn` / `MultiplayerSpawn` / `MultiplayerSpawnEnemy`)

**Single-player (`PlayerSpawn`)**:
```text
UnitFields
{
	startMode = Cold              # Cold | FlightReady | FlightAP
	initialSpeed = 0              # m/s (e.g. 220 for airborne FlightAP start)
	unitGroup = Allied:Alpha      # Allied:<NATO> or null
	receiveFriendlyDamage = True
}
```

**Multiplayer (`MultiplayerSpawn` / `MultiplayerSpawnEnemy`)**:
```text
UnitFields
{
	vehicle = F/A-26B             # F/A-26B | F-45A | AV-42C | AH-94 | T-55 | EF-24G (legacy aliases: FA26B, F45A, AV42C, AH94)
	unitGroup = Allied:Charlie
	startMode = Cold              # Cold | FlightReady | FlightAP
	initialSpeed = 0
	slotLabel = SEAD 1-1          # Optional custom slot label in MP lobby
	slots = 2                     # 1 or 2 (2 for two-seat T-55 / AH-94 / EF-24G)
	b_eqAssignmentMode = False    # False = 'equipment' is a BLACKLIST (BANNED equips!); True = per-pylon forced ('forcedEquipsList')
	equipment = t55_cagm-6;t55_cbu97x1;  # BLACKLIST when b_eqAssignmentMode=False (empty = all allowed! List ONLY banned weapons!)
	forcedEquipsList = fa26_gun;free;free;...|   # Optional when b_eqAssignmentMode = True (ends with | or |<fuel>;)
	rtbIsSpawn = False            # True = RTB points to spawn pad
	limitedLives = True           # True | False
	lifeCount = 2                 # Lives per slot when limitedLives = True
	costToSpawn = 0               # Budget cost per spawn
	selectableAltSpawn = False    # Let player choose among altSpawns
	liveryRef = 0;                # Built-in livery ID or '<workshopID>;<name>'
	receiveFriendlyDamage = True
}
```

### AI Aircraft (`FA-26B AI`, `ASF-30`, `ASF-58`, `GAV-25`, `EBomberAI`, `KC-49`, `E-4`, `AEW-50`, etc.)
```text
UnitFields
{
	unitGroup = Enemy:Alpha
	defaultBehavior = Orbit       # Parked | TakeOff | Orbit | Path
	parkedStartMode = Cold        # Cold | FlightReady (when Parked)
	initialSpeed = 250            # m/s (when spawned airborne)
	defaultNavSpeed = 250         # m/s cruise speed
	defaultOrbitPoint = 4         # Waypoint id or null
	defaultPath = null            # Path id or null
	orbitAltitude = 6000          # meters MSL
	fuel = 100                    # percent (0-100)
	autoRefuel = True
	autoRTB = True
	rtbDestination = map:0        # "" | map:<baseId> | unit:<carrierUnitId>
	defaultRadarEnabled = True    # (aircraft with radar)
	allowJammingAtWill = False    # (EW-capable aircraft)
	engageEnemies = True
	detectionMode = Default
	spawnOnStart = True
	invincible = False
	respawnable = False
	receiveFriendlyDamage = True
	equips = ...                  # Optional pylon-by-pylon AI loadout string
	# Allied AI wingmen only:
	playerCommandsMode = Unit_Group_Only  # Unit_Group_Only | Force_Allow | Force_Disallow
	voiceProfile = null                   # null | DefaultWingmanVoice | ...
	# AWACS (E-4 / AEW-50) only:
	commsEnabled = True
	awacsVoiceProfile = null
	reportToGroups = all;                 # all; or Alpha;Bravo;...;
}
```

### AI Ground Vehicles & Infantry
```text
UnitFields
{
	unitGroup = Enemy:Bravo
	behavior = Parked             # Parked | Path | StayInRadius | RailPath | Follow
	defaultPath = null            # Path id or null
	waypoint = null               # Waypoint id or null
	moveSpeed = Slow_10           # Slow_10 | Medium_20 | Fast_30 (vehicles only; omitted on infantry)
	stopToEngage = True           # Tanks/APCs/IFVs/SAAW
	engageEnemies = True
	detectionMode = Default
	spawnOnStart = True
	invincible = False
	respawnable = False
	receiveFriendlyDamage = True
}
```
- **Rocket Artillery (`ARocketTruck`, `ERocketTruck`)** adds: `defaultShotsPerSalvo`, `rippleRate`, `allowReload`, `reloadTime`.
- **SAM Launchers (`SamBattery1`, `MAD-4Launcher`, `PatriotLauncher`, `AlliedBackstopSAM`, `slmrmLauncher`, `SLAIM120Truck`)** add:
  - `radarUnits = 64;` (semicolon-delimited `unitInstanceID`s of paired radar units — **mandatory** for radar-guided SAMs to fire!)
  - `allowReload = False` / `True`, `reloadTime = 120` (seconds)
  - `allowHOJ = True` / `False` (Home-On-Jam capability)
  - `equips = BSM-66LR;` (missile variant: `BSM-66;` / `BSM-66LR;` / `ASM-66LR;` / `PAC-3;` / `MAD-4 Missile;` / `MAD-4A Missile;` / `FLKM-100;`)
- **EW / EMWS Coordinator (`EMWSTruck`, `AMWSTruck Variant`)** adds:
  - `radarUnits = ...;`, `decoyUnits = ...;`, `defenseUnits = ...;`, `jammerUnits = ...;`, `unitsToDefend = ...;` (all semicolon-delimited `unitInstanceID` lists).
- **Buildings (`cylinderTent`, `alliedCylinderTent`, `factory1`, `factory1e`)** add: `combatTarget = True|False`. **Footprint warning:** `cylinderTent` / `alliedCylinderTent` are huge Quonset hangars (**~40 m wide × ~100 m long along local Z at `yaw = 0°`**, `override_physical_radius = 51.3 m`); space them ≥ 55 m side-to-side and ≥ 115 m end-to-end so they never clip into each other or perimeter walls (`bunker1` ≈ 24 m, `bunker2` ≈ 20 m).

### AI Ships (`AlliedCarrier`, `AlliedAAShip`, `EscortCruiser`, `EnemyCarrier`, `DroneMissileCruiser`, etc.)
```text
UnitFields
{
	unitGroup = Allied:Echo
	defaultBehavior = Navigate_Path   # Parked | Navigate_Path | Move_To_Waypoint
	defaultWaypoint = null            # Waypoint id or null
	defaultPath = 0                   # Path id or null
	hullNumber = 78                   # Carrier/cruiser hull number
	lsoFreq = 0                       # AlliedCarrier LSO radio preset (optional)
	carrierSpawns = 0:-1;1:-1;2:24;3:-1;4:-1;5:22;6:15;7:1;8:23;
	engageEnemies = True
	detectionMode = Default
	spawnOnStart = True
	invincible = False
}
```
> **Carrier parking (`carrierSpawns`)**: Maps `<slotIndex>:<unitInstanceID>;` (`-1` = empty slot). `AlliedCarrier` has slots `0..8` (or `0..9`); `AlliedAAShip` has `0..5`; `EscortCruiser` has `0` (helipad). Every aircraft assigned to a carrier slot MUST also have `spawnFlags = carrier;` (and `onCarrier = True`).

---

## 4. Verified Player Equipment IDs by Aircraft

Use these exact semicolon-delimited IDs in `allowedEquips`, `forcedEquips`, `equipsOnComplete`, `startingEquips`, and MP `equipment` / `forcedEquipsList`:

### `AV-42C` (37 equips)
- **Guns**: `gau-8`, `m230`
- **A2A**: `42c_aim9ex1`, `42c_aim9ex2`, `sidewinderx1`, `sidewinderx2`, `sidewinderx3`, `iris-t-x1`, `iris-t-x2`, `iris-t-x3`
- **Rockets**: `h70-x7`, `h70-4x4`, `h70-x19`
- **A2G Missiles**: `hellfirex4`, `maverickx1`, `maverickx3`, `cagm-6`, `agm89x1`, `marmx1`, `sidearmx1`, `sidearmx2`, `sidearmx3`
- **Bombs**: `mk82x1`, `mk82x2`, `mk82x3`, `mk82HDx1`, `mk82HDx2`, `mk82HDx3`, `cbu97x1`, `av42_gbu12x1`, `av42_gbu12x2`, `av42_gbu12x3`, `gbu38x1`, `gbu38x2`, `gbu38x3`, `gbu39x3`, `gbu39x4u`

### `F/A-26B` (49 equips)
- **Gun / Fuel / Pods**: `fa26_gun`, `fa26_droptank`, `fa26_droptankXL`, `fa26-cft`, `fa26_tgp`, `fa26_jammer`
- **A2A**: `fa26_aim9e`, `fa26_aim9ex2`, `af_aim9`, `fa26_aim9x2`, `fa26_aim9x3`, `fa26_iris-t-x1`, `fa26_iris-t-x2`, `fa26_iris-t-x3`, `fa26_aim7`, `fa26_aim7Rail`, `af_amraam`, `af_amraamRail`, `af_amraamRailx2`
- **Rockets**: `h70-x7ld`, `h70-x7ld-under`, `h70-x14ld`, `h70-x14ld-under`
- **A2G / Anti-Ship / SEAD**: `fa26_maverickx1`, `fa26_maverickx3`, `fa26_cagm-6`, `fa26_agm89x1`, `fa26_agm161`, `fa26_harmx1`, `fa26_harmx1dpMount`, `fa26_sidearmx1`, `fa26_sidearmx2`, `fa26_sidearmx3`
- **Bombs**: `af_mk82`, `fa26_mk82x2`, `fa26_mk82x3`, `fa26_mk82HDx1`, `fa26_mk82HDx2`, `fa26_mk82HDx3`, `fa26_mk83x1`, `fa26_cbu97x1`, `fa26_gbu12x1`, `fa26_gbu12x2`, `fa26_gbu12x3`, `fa26_gbu38x1`, `fa26_gbu38x2`, `fa26_gbu38x3`, `fa26_gbu39x4uFront`, `fa26_gbu39x4uRear`

### `F-45A` (25 equips)
- **Gun / Fuel**: `f45_gun`, `f45_droptank`
- **A2A**: `f45_aim9x1`, `f45_sidewinderx2`, `f45_amraamInternal`, `f45_amraamRail`
- **A2G / SEAD**: `f45-agm145I`, `f45-agm145ISide`, `f45-agm145x3`, `f45_agm161`, `f45_agm161Internal`, `f45_harmSDx1`, `f45_harmSDx2`
- **Bombs**: `f45_mk82Internal`, `f45_mk82x1`, `f45_mk82x4Internal`, `f45_mk83x1`, `f45_mk83x1Internal`, `f45_gbu12x1`, `f45_gbu12x2Internal`, `f45_gbu38x1`, `f45_gbu38x2Internal`, `f45_gbu38x4Internal`, `f45-gbu39`, `f45-gbu53`

### `AH-94` (15 equips)
- **Guns / Fuel / Radar**: `ah94_gun`, `ah94_gun_30`, `ah94_droptank`, `ah94_agRadar`
- **A2A**: `ah94_stingerL`, `ah94_stingerR`
- **Rockets**: `h70-x7`, `h70-4x4`, `h70-x19`, `h70-x57`, `apkws-x7`, `apkws-x19`
- **A2G**: `hellfirex4`, `agm145x4`, `gbu39er-x4`

### `T-55` (41 equips)
- **Gun / Fuel / Pods**: `t55_gun`, `t55_droptank`, `t55_tgp`, `t55_jammer`
- **A2A**: `t55_aim9e`, `t55_aim9ex2`, `t55_aim9x1`, `t55_aim9x2`, `t55_aim9x3`, `t55_iris-t-x1`, `t55_iris-t-x2`, `t55_aim7Rail`, `t55_amraamRail`, `t55_amraamRailx2`
- **Rockets**: `t55_h70-x7ld`, `t55_h70-x14ld`, `t55_apkws-x7`
- **A2G / SEAD**: `t55_maverickx1`, `t55_maverickx3`, `t55_cagm-6`, `t55_agm89x1`, `t55_agm161`, `t55_harmx1`, `t55_sidearmx1`, `t55_sidearmx2`, `t55_sidearmx3`
- **Bombs**: `t55_mk82`, `t55_mk82x2`, `t55_mk82x3`, `t55_mk82HDx1`, `t55_mk82HDx2`, `t55_mk82HDx3`, `t55_mk83x1`, `t55_cbu97x1`, `t55_gbu12x1`, `t55_gbu12x2`, `t55_gbu12x3`, `t55_gbu38x1`, `t55_gbu38x2`, `t55_gbu38x3`, `t55_gbu39x4u`

### `EF-24G` (37 equips)
- **Gun / Fuel / Pods**: `ef24_gun`, `ef24_droptank`, `ef24_tgp`, `ef24_jammerSuper`
- **A2A**: `ef24_aim9e`, `ef24_aim9x1`, `ef24_airst-x1`, `ef24_aim7Rail`, `ef24_aim7drop`, `ef24_amraamRail`, `ef24_amraamUnder`, `ef24_phoenixSide`, `ef24_phoenixUnder`
- **A2G / SEAD / EW**: `ef24_maldx1`, `ef24_marmx1`, `ef24_harmx1`, `ef24_harmSDx1`, `ef24_sidearmx1`, `ef24_agm89x1`, `ef24_agm161`
- **Bombs**: `ef24_mk82x1`, `ef24_mk82x2`, `ef24_mk82x3`, `ef24_mk82x4`, `ef24_mk82HDx1`, `ef24_mk82HDx2`, `ef24_mk82HDx3`, `ef24_mk82HDx4`, `ef24_mk83x1`, `ef24_mk83x2`, `ef24_gbu12x1`, `ef24_gbu12x2`, `ef24_gbu12x3`, `ef24_gbu38x1`, `ef24_gbu38x2`, `ef24_gbu38x3`, `ef24_gbu39x4`
