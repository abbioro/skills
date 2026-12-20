# VTOL VR Logic, Triggers, Conditionals, Objectives & Actions Reference

Empirically verified across **7,978 `CONDITIONAL`s**, **3,951 `ConditionalAction`s**, **2,437 `TriggerEvent`s**, **2,299 `EventSequence`s**, **1,053 `TimedEventGroup`s**, **92 `RandomEvent`s**, **1,432 `GlobalValue`s**, and **2,721 `Objective`s** in `reference/`.

---

## 1. Mental Model: How VTOL VR Mission Scripting Fits Together

| System | Section Name | How It Runs | Best Used For |
| :--- | :--- | :--- | :--- |
| **Global Values** | `GlobalValues` | Integer state variables (`0, 1, 2...`), readable via `%gv-N%` | Counters, phases, wave index, score flags |
| **Conditionals** | `Conditionals` | Reusable boolean expression DAGs (`CONDITIONAL` -> `COMP`) | Complex AND/OR predicates referenced by Triggers, Sequences, and Objectives |
| **Triggers** | `TRIGGER_EVENTS` | Continuously polled while `enabled = True`; fires **once** and auto-disables unless re-enabled | Zone entry/exit (`Proximity`), event-driven reactions (`Conditional`) |
| **Conditional Actions** | `ConditionalActions` | On-demand `if / else if / else` decision tree; **never runs automatically** — call via `System(0).FireConditionalAction` | Branching state dispatch, chance tables, switch statements |
| **Event Sequences** | `EventSequences` | Ordered list of `EVENT` steps with `delay`, optional `conditional` gate (wait until true), optional `exitConditional` | Multi-step mission phases, dialogue chains, state machines, loops (`Restart`) |
| **Timed Event Groups** | `TimedEventGroups` | Parallel timeline where each `TimedEventInfo` fires at `time` seconds after group start (+ `initialDelay`) | Scripted radio briefings, staggered wave spawns, countdown warnings |
| **Random Events** | `RandomEvents` | Weighted random draw among `ACTION` branches; call via `System(0).FireRandomEvent` | Random threat selection, dynamic patrol routes |
| **Objectives** | `OBJECTIVES` / `OBJECTIVES_OPFOR` | Player-visible tasks with `startEvent`, `completeEvent`, `failEvent` | Mission progression, HUD waypoints, win/fail conditions |

> **All actions everywhere** (`TriggerEvent.EventInfo`, `ConditionalAction` `ACTIONS`/`ELSE_ACTIONS`, `SEQUENCE.EVENT.EventInfo`, `TimedEventGroup.TimedEventInfo`, `RANDOM_EVENT.ACTION.EVENT_INFO`, `Objective` `startEvent`/`completeEvent`/`failEvent`) execute the exact same **`EventTarget`** nodes!

---

## 2. `GlobalValues`

```text
GlobalValues
{
	gv
	{
		data = 0;WaveNumber;Current enemy wave;1;
	}
	gv
	{
		data = 1;SAMsAlive;Remaining SAM radars;4;
	}
}
```
- Format of `data`: `<id>;<name>;<description>;<initialIntValue>;` (trailing `;` required).
- Referenced by integer `<id>` in `SCCGlobalValue`, `SCCGlobalValueCompare`, `Global_Value` objectives, `RANDOM_EVENT.ACTION.gvWeight`, and `System(targetID=2)` math actions.
- Can be interpolated inside text strings (`objectiveInfo`, `DisplayMessage`) via `%gv-<id>%`.

---

## 3. `Conditionals` (`CONDITIONAL` & `COMP`)

A `CONDITIONAL` is a tree/DAG of `COMP` nodes whose `root` points to the output `COMP.id`:

```text
Conditionals
{
	CONDITIONAL
	{
		id = 6
		outputNodePos = (332, 2, 0)
		root = 3
		COMP
		{
			id = 0
			type = SCCUnit
			uiPos = (-488, 344, 0)
			unit = 9
			methodName = SC_IsAlive
			methodParameters = null
			isNot = False
		}
		COMP
		{
			id = 1
			type = SCCUnit
			uiPos = (-372, -16, 0)
			unit = 10
			methodName = SC_IsAlive
			methodParameters = null
			isNot = True
		}
		COMP
		{
			id = 3
			type = SCCAnd
			uiPos = (-3, 186, 0)
			factors = 0;1;
		}
	}
}
```
- `CONDITIONAL.id`: Unique integer across `Conditionals` (Note: inline `CONDITIONAL` inside a `ConditionalAction`'s `BASE_BLOCK` / `ELSE_IF` always uses `id = 0` local to that block!).
- `root`: Integer `COMP.id` evaluated as the boolean result.
- `outputNodePos` and `uiPos`: Editor graph coordinates `(x, y, 0)` — any readable layout works (e.g. leaves at `(-350, 0, 0)`, combinators at `(-100, 0, 0)`, output at `(200, 0, 0)`).

### All 11 `COMP` Types

| `type` | Required Fields | Notes |
| :--- | :--- | :--- |
| `SCCAnd` | `id`, `type`, `uiPos`, `factors = 0;1;` | Logical AND of child `COMP.id`s |
| `SCCOr` | `id`, `type`, `uiPos`, `factors = 0;1;` | Logical OR of child `COMP.id`s |
| `SCCUnit` | `id`, `type`, `uiPos`, `unit`, `methodName`, `methodParameters`, `isNot` | Single unit predicate (see **Player vs AI trap** below!) |
| `SCCUnitList` | `id`, `type`, `uiPos`, `unitList = 4;5;6;`, `methodName`, `methodParameters`, `isNot` | Predicate over explicit semicolon list of `unitInstanceID`s |
| `SCCUnitGroup` | `id`, `type`, `uiPos`, `unitGroup = Enemy:Alpha`, `methodName`, `methodParameters`, `isNot` | Predicate over a NATO `Team:Group` |
| `SCCGlobalValue` | `id`, `type`, `uiPos`, `gv`, `comparison`, `c_value` | Compare GV to constant int (`comparison`: **`Equals` \| `Greater_Than` \| `Less_Than`**) |
| `SCCGlobalValueCompare` | `id`, `type`, `uiPos`, `gvA`, `gvB`, `comparison` | Compare two GVs (`comparison`: **`Equals` \| `NotEquals` \| `Greater` \| `Greater_Or_Equal` \| `Less` \| `Less_Or_Equal`**) |
| `SCCChance` | `id`, `type`, `uiPos`, `chance` (`0`–`100`) | Random roll (% chance true when evaluated) |
| `SCCStaticObject` | `id`, `type`, `uiPos`, `objectReference`, `methodName = SCC_IsDestroyed`, `methodParameters = null`, `isNot` | Check if destructible `StaticObject.id` is destroyed |
| `SCCMPTeamStats` | `id`, `type`, `uiPos`, `team` (`Allied`\|`Enemy`), `statType`, `comparison`, `count` | `statType`: `Deaths` \| `Kills` \| `Lives_Left` \| `Score` \| `Team_Budget`; `comparison`: **`Equals` \| `Greater_Than` \| `Less_Than`** |
| `SCCVehicleControl` | `id`, `type`, `uiPos`, `vehicleControl`, `controlCondition = Interacted`, `controlValue = 0`, `isNot` | Training cockpit switch check, e.g. `AV-42C;Lever;RampInteractable;` |

### CRITICAL TRAP #1: Comparison Operator Enum Names Differ by `COMP` Type!
- `SCCGlobalValue`, `SCCMPTeamStats`, and `methodParameters` (e.g. `SCC_NumAlive`, `SCC_Altitude`): use **`Equals`**, **`Greater_Than`**, **`Less_Than`** (with underscores!).
- `SCCGlobalValueCompare`: uses **`Equals`**, **`NotEquals`**, **`Greater`**, **`Greater_Or_Equal`**, **`Less`**, **`Less_Or_Equal`** (NO `_Than`!).

### CRITICAL TRAP #2: `SCCUnit` Method Prefix Split (`SCC_*` vs `SC_*`)!
VTOL VR uses **different C# reflection method names** on Player spawns (`PlayerSpawn`, `MultiplayerSpawn`, `MultiplayerSpawnEnemy`) vs AI units!

**Player Unit (`PlayerSpawn` / `MultiplayerSpawn` / `MultiplayerSpawnEnemy`) methods:**

| `methodName` | `methodParameters` Format | Meaning |
| :--- | :--- | :--- |
| `SCC_IsAlive` | `null` | Player is alive |
| `SCC_Spawns` | `` or `null` | Player spawns (edge event) |
| `SCC_GetsKilled` | `null` | Player gets killed |
| `SCC_Landed` | `null` | Player is on the ground |
| `SCC_LandedAtWaypoint` | `<wptId>;<radiusM>;` | Player landed within radius of waypoint |
| `SCC_NearWaypoint` | `<wptId>;<radiusM>;` | Player within radius of waypoint |
| `SCC_Altitude` | `<cmp>;<metersMSL>;` | MSL altitude (`Greater_Than;4572;`) |
| `SCC_AltitudeRadar` | `<cmp>;<metersAGL>;` | Radar/AGL altitude (`Greater_Than;100;`) |
| `SCC_Airspeed` | `<cmp>;<m_per_s>;` | Airspeed in m/s (`Greater_Than;62;`) |
| `SCC_SurfaceSpeed` | `<cmp>;<m_per_s>;` | Ground/surface speed in m/s |
| `SCC_EnginesOn` | `null` | Engines running |
| `SCC_FuelLevel` | `<cmp>;<percent>;` | Fuel percentage (`Less_Than;30;`) |
| `SCC_DetectedBy` | `Enemy;` | Detected by team |
| `SCC_GetsDetected` | `null` | Detected by opposing team |
| `SCC_LivesRemaining` | `<cmp>;<count>;` | MP remaining lives (`Equals;0;`) |
| `SCC_IsLockingTarget` | `<unitId>;<TGP|Radar>;` | Player locking single unit (`243;TGP;`) |
| `SCC_IsLockingTgtList` | `<id1>;<id2>;...;;<TGP|Radar>;` | Player locking any unit in list (note `;;` before sensor!) |
| `IsUnitInsidePath` | `<Inside|Outside>;<pathId>;` | Inside/outside closed loop `PATH` polygon |
| `IsUnitXOfPath` | `<North|South|East|West>;<pathId>;` | Cardinal side of an open `PATH` line |

**AI Unit (aircraft, ground, sea, structures) methods:**

| `methodName` | `methodParameters` Format | Meaning |
| :--- | :--- | :--- |
| `SC_IsAlive` | `null` | AI unit is alive (use `isNot = True` for dead!) |
| `SC_IsLanded` | `null` | AI aircraft is landed |
| `SC_DetectedBy` | `<Allied|Enemy>;` | AI unit detected by team |
| `SC_HealthLevel` | `<cmp>;<percent>;` | AI unit health % (`Less_Than;50;`) |
| `SC_FuelPercent` | `<cmp>;<percent>;` | AI aircraft fuel % (`Less_Than;20;`) |
| `SC_MissileDestroyed` | `null` | Ballistic missile from `missileSilo_e`/`a` intercepted |
| `SCC_NearWaypoint` | `<wptId>;<radiusM>;` | AI unit near waypoint |
| `SCC_NearPosition` | `<(x,y,z)>;<radiusM>;` | AI unit near fixed point |
| `SCC_GetsKilled` | `null` | AI unit killed event |

**`SCCUnitList` methods:**
- `SCC_NumAlive` -> `<Equals|Greater_Than|Less_Than>;<count>;`
- `SCC_AllAlive` -> `null`
- `SCC_AnyGetsKilled` -> `null`
- `SCC_AnyGetsKilledBy` / `SCC_AnyGetsDamagedBy` -> `<unitListOrTeam>`
- `SCC_AnyUnitDetected` / `SCC_AllUnitDetected` -> `<Allied|Enemy>;`
- `SCC_AnyNearWaypoint` -> `<wptId>;<radiusM>;`
- `SCC_NumNearWP` -> `<wptId>;<radiusM>;<cmp>;<count>;`
- `SCC_AnyNearPoint` -> `<(x,y,z)>;<radiusM>;`

**`SCCUnitGroup` methods:**
- `SCC_NumAlive` -> `<cmp>;<count>;`
- `SCC_AllAlive` -> `null`
- `SCC_AnyGetsKilled` -> `null`
- `SCC_AnyNearWaypoint` -> `<wptId>;<radiusM>;`
- `SCC_AnyNearPoint` -> `<(x,y,z)>;<radiusM>;`
- `SCC_AnyUnitDetected` / `SCC_AllUnitDetected` -> `<Allied|Enemy>;`
- `AllAirborne` / `AllLanded` / `AllPlayersAlive` -> `null`
- `NumAirborne` / `NumLanded` -> `<cmp>;<count>;`
- `LivePlayersPresentNearWP` -> `<wptId>;<radiusM>;<True|False>;`

---

## 4. `TRIGGER_EVENTS`

Two `triggerType`s exist: **`Proximity`** and **`Conditional`**.

### Proximity Trigger
```text
TriggerEvent
{
	id = 13
	enabled = True
	triggerType = Proximity
	waypoint = 4                 # Waypoint id (e.g. 4) OR unit:<unitInstanceID> (e.g. unit:2)
	radius = 5000                # Meters
	sphericalRadius = False      # False = vertical cylinder (XZ only); True = 3D sphere
	triggerMode = Player         # Player | Unit | AnyAllied | AnyEnemy | AnyUnit
	unit = 8                     # Only used when triggerMode = Unit (unitInstanceID)
	proxyMode = OnEnter          # OnEnter | OnExit
	eventName = Enter AO
	EventInfo
	{
		eventName = 
		EventTarget { ... }
	}
}
```

### Conditional Trigger
```text
TriggerEvent
{
	id = 14
	enabled = True
	triggerType = Conditional
	conditional = 6              # CONDITIONAL.id from Conditionals section
	eventName = SAMs Destroyed
	EventInfo
	{
		eventName = 
		EventTarget { ... }
	}
}
```

---

## 5. `ConditionalActions`, `EventSequences`, `TimedEventGroups`, `RandomEvents`

### `ConditionalActions` (`if / else if / else`)
Executed **only** when invoked by `EventTarget(targetType=System, targetID=0, methodName=FireConditionalAction, Action=<id>)`:
```text
ConditionalAction
{
	id = 0
	name = Check Wave Branch
	BASE_BLOCK
	{
		blockName = Wave 1
		blockId = 1
		CONDITIONAL { id = 0; outputNodePos = (0, 0, 0); root = 0; COMP { ... } }
		ACTIONS
		{
			eventName = 
			EventTarget { ... }
		}
		ELSE_IF
		{
			blockName = Wave 2
			blockId = 2
			CONDITIONAL { id = 0; outputNodePos = (0, 0, 0); root = 0; COMP { ... } }
			ACTIONS { eventName = ... }
			ELSE_ACTIONS { eventName = }
		}
		ELSE_ACTIONS
		{
			eventName = 
			EventTarget { ... }
		}
	}
}
```
- `BASE_BLOCK` has its own inline `CONDITIONAL` (local `id = 0`), `ACTIONS`, zero or more `ELSE_IF` siblings, and `ELSE_ACTIONS`.

### `EventSequences` (`SEQUENCE`)
Runs `EVENT` nodes sequentially in order:
```text
SEQUENCE
{
	id = 3
	sequenceName = Strike Phase 1
	startImmediately = False     # True to auto-start at mission launch
	whileLoop = False
	EVENT
	{
		delay = 15               # Seconds to wait before checking/firing this step
		nodeName = Wait for IP
		conditional = 28         # Optional CONDITIONAL.id to wait until True before firing
		exitConditional = 13     # Optional CONDITIONAL.id that aborts sequence if True
		EventInfo
		{
			eventName = 
			EventTarget { ... }
		}
	}
}
```
Control via `EventTarget(targetType=Event_Sequences, targetID=<id>)` -> `BeginEvent`, `Stop`, `Restart`.

### `TimedEventGroups` (`TimedEventGroup`)
```text
TimedEventGroup
{
	groupName = Opening Radio Brief
	groupID = 0                  # Note key is 'groupID', NOT 'id'!
	beginImmediately = True
	initialDelay = 5             # Seconds before t=0
	TimedEventInfo
	{
		eventName = Line 1
		time = 0                 # Seconds after initialDelay
		EventTarget { ... }
	}
	TimedEventInfo
	{
		eventName = Line 2
		time = 12
		EventTarget { ... }
	}
}
```
Control via `EventTarget(targetType=Timed_Events, targetID=<groupID>)` -> `Begin`, `Stop`.

### `RandomEvents` (`RANDOM_EVENT`)
```text
RANDOM_EVENT
{
	id = 0
	note = Pick Random Threat
	ACTION
	{
		id = 1
		actionName = Fighters
		fixedWeight = 100
		gvWeight = -1            # GlobalValue id if useGv = True
		useGv = False
		EVENT_INFO
		{
			eventName = 
			EventTarget { ... }
		}
	}
}
```
Invoke via `EventTarget(targetType=System, targetID=0, methodName=FireRandomEvent, Event=<id>)`.

---

## 6. `OBJECTIVES` & `OBJECTIVES_OPFOR`

> **Global ID rule**: `OBJECTIVES` (Allied) and `OBJECTIVES_OPFOR` (MP Enemy) share a **single global `objectiveID` namespace** — never reuse an `objectiveID` across the two sections!
>
> **Cockpit MFD UI & start-mode guidelines**:
> - **Default to `startMode = Immediate` for combat objectives and `startMode = Final` for RTB** unless sequential gating (`PreReqs`/`Triggered`) is explicitly requested; set `autoSetWaypoint = True` on the priority initial objective (`False` on other `Immediate` objectives) and `True` on the `Final` RTB objective. Never set RTB to `Immediate`—VTOL VR's MFD OBJ tab focuses the last `Immediate` objective started on frame 0, so an `Immediate` RTB hijacks initial MFD focus onto the final page.
> - Keep `objectiveName` **short (≤ ~20 chars)** (e.g. `Destroy Convoy`, `Destroy Staging`, `RTB to Sentinel AB`). VTOL VR automatically appends ` (X/Y)` (and a `min` clause when `minRequired < total`) on `Destroy` objectives, and marks `required = False` as optional—long names or redundant `(Optional)` tags wrap and spill over `objectiveInfo` on the small MFD!
> - Set `minRequired` equal to total targets for vehicles/structures unless partial completion is truly needed (avoiding the extra `min` text).
> - Keep `objectiveInfo` short and simple (one brief sentence, no ranges/distances) to fit the small MFD box.
> - Skip initial-spawn `DisplayMessage` banners (`TimedEventGroup`) and verbose `DisplayMessage` pop-ups on `completeEvent`—VTOL VR's briefing, MFD checklist, and built-in audio ding are sufficient unless an urgent tactical warning is needed.

```text
Objective
{
	objectiveName = Destroy SAM Site
	objectiveInfo = Eliminate all SAM launchers at Waypoint 2.
	objectiveID = 5
	orderID = 5                  # Display sort order
	required = True              # True = required for mission victory; False = optional/bonus
	completionReward = 5000      # Optional budget reward
	waypoint = 2                 # null | <wptId> | unit:<unitInstanceID>
	autoSetWaypoint = True       # Auto-selects this waypoint on player's MFD when objective begins
	startMode = Triggered        # Immediate | Triggered | PreReqs | Final
	preReqObjectives = 0;1;      # Only when startMode = PreReqs (semicolon-delimited objectiveIDs)
	objectiveType = Destroy
	startEvent
	{
		EventInfo { eventName = Start Event }
	}
	failEvent
	{
		EventInfo { eventName = Failed Event }
	}
	completeEvent
	{
		EventInfo { eventName = Completed Event }
	}
	fields
	{
		targets = 65;66;
		minRequired = 2
		perUnitReward = 0
		fullCompleteBonus = 0
	}
}
```

### All 10 Verified `objectiveType` Values & `fields`

| `objectiveType` | `fields` Keys | Notes |
| :--- | :--- | :--- |
| `Destroy` | `targets = 1;2;`, `minRequired`, `perUnitReward`, `fullCompleteBonus` | Destroy at least `minRequired` units in `targets` |
| `Conditional` | `successConditional = <id|null>`, `failConditional = <id|null>` | Driven by `Conditionals` IDs (most flexible!) |
| `Fly_To` | `triggerRadius = 2000`, `sphericalRadius = False` | Fly to `Objective.waypoint` |
| `Land` | `radius = 150` | Land within `radius` m of `Objective.waypoint` (e.g. `unit:2` for carrier or airbase waypoint) |
| `Protect` | `target = <unitId>`, `radius = 5`, `completionMode = Trigger|Waypoint` | Fails if `target` dies; completes via `CompleteObjective` (`Trigger`) or when `target` reaches `Objective.waypoint` (`Waypoint`) |
| `Join` | `targetUnit = <unitId>`, `radius = 2500` | Join up within `radius` m of `targetUnit` |
| `Pick_Up` | `targets = 1;2;`, `minRequired`, `perUnitReward`, `fullCompleteBonus` | Load infantry/cargo units into AV-42C |
| `Drop_Off` | `targets = 1;2;`, `minRequired`, `unloadRadius`, `dropoffRallyPt` (`wptId` or `null`), `perUnitReward`, `fullCompleteBonus` | Unload troops near `Objective.waypoint` |
| `Global_Value` | `currentValue = <gvId>`, `targetValue = <gvId|-1>` | Progress tracker objective (`targetValue = -1` for info/timer display using `%gv-N%`) |
| `Refuel` | `targets = <tankerUnitId>;`, `fuelLevel = 0.8` | Refuel from tanker to target fuel fraction |

---

## 7. Complete `EventTarget` Action Catalog (All 9 `targetType`s, 172 Methods)

Every action inside an `EventInfo` / `TimedEventInfo` / `ACTIONS` / `ELSE_ACTIONS` / `EVENT_INFO` block looks like:

```text
EventTarget
{
	targetType = System
	targetID = 1
	eventName = Display Message
	methodName = DisplayMessage
	ParamInfo
	{
		type = System.String
		value = Reinforcements inbound!
		name = Text
		ParamAttrInfo
		{
			type = TextInputModes
			data = MultiLine
		}
		ParamAttrInfo
		{
			type = System.Int32
			data = 140
		}
	}
	ParamInfo
	{
		type = System.Single
		value = 8
		name = Duration
		ParamAttrInfo
		{
			type = MinMax
			data = (1,9999)
		}
	}
}
```
> **Parameter order & names matter**: Match `methodName`, `ParamInfo.type`, `ParamInfo.name`, and `targetID` routing exactly! (`eventName` is just the editor label.)

### CRITICAL `targetID` Routing Table

| `targetType` | What `targetID` Must Be |
| :--- | :--- |
| `Unit` | `UnitSpawner.unitInstanceID` |
| `UnitGroup` | **`100 + NATO_idx`** for Allied (`100`=Alpha .. `125`=Zulu), **`200 + NATO_idx`** for Enemy (`200`=Alpha .. `225`=Zulu) |
| `Objective` | `Objective.objectiveID` (works for both `OBJECTIVES` and `OBJECTIVES_OPFOR`) |
| `Trigger_Events` | `TriggerEvent.id` |
| `Timed_Events` | `TimedEventGroup.groupID` |
| `Event_Sequences` | `SEQUENCE.id` |
| `Base` | `BaseInfo.id` / map `StaticPrefab.id` |
| `Static_Object` | `StaticObject.id` |
| `System` | **MUST match the exact subsystem ID below**: **`0`** = Scenario/Audio/Weather/Actions, **`1`** = Display Messages, **`2`** = Global Values, **`3`** = Bulk Unit Lists! |

### A. `targetType = System` (43 Methods — Note Exact `targetID`!)

#### `targetID = 0` (Scenario, Audio, Logic Dispatch, Environment, MP/Budget)
| `methodName` | Parameters (`name : type = example`) |
| :--- | :--- |
| `FireConditionalAction` | `Action : ConditionalActionReference = 0` |
| `FireRandomEvent` | `Event : RandomEventReference = 0` |
| `ForceQuicksave` | *(none)* |
| `RadioMessage` | `Audio : VTSAudioReference = Audio\clip.ogg` |
| `PlayPriorityMessage` | `Audio : VTSAudioReference = Audio\clip.ogg` |
| `PlayCopilotRadioMessageLowPriority` | `Audio : VTSAudioReference [VTAudioRefProperty+FieldTypes:CopilotRadio] = Audio\clip.ogg` |
| `RadioMessageTeam` | `Audio : VTSAudioReference = ...`, `Team : MPUITeams = Team_A` (`Team_A` \| `Team_B`) |
| `StopCommRadio` | *(none)* |
| `PlayBGM` | `Song : VTSAudioReference [VTAudioRefProperty+FieldTypes:BGM] = ...`, `Loop : System.Boolean = True` |
| `StopBGM` | *(none)* |
| `LightFlareAtPos` | `Position : FixedPoint = (x, y, z)`, `Seconds : System.Single = 120`, `Color : SmokeFlare+FlareColors = Green` (`Red`\|`Green`\|`Blue`\|`White`\|`Orange`\|`Yellow`\|`Purple`) |
| `SendWaypointToGPS` | `Target Group : System.Single [Int, (1,10)] = 1`, `Waypoint : Waypoint = 16` |
| `SendPathToGPS` | `Target Group : System.Single [Int, (1,10)] = 1`, `Path : FollowPath = 0` |
| `AddFundsToTeam` / `RemoveFundsFrom` | `Team : Teams = Allied`, `Amount : System.Single = 10000` |
| `AddTeamScore` | `Team : Teams = Allied`, `Add : System.Single [Int] = 1` |
| `MP_SetRTB` / `MP_SetFuelWP` | `Team : Teams = Allied`, `Waypoint : Waypoint = 1` |
| `MP_SetRTBUnit` / `MP_SetFuelUnitWP` | `Team : Teams = Allied`, `Unit : UnitReference = 2` |
| `MP_SetRTBSpawn` | `Team : Teams = Allied` |
| `SetTimeSpeed` | `Time Speed : System.Single = 1` |
| `TransitionTime` / `TransitionTimeImmediate` | `Time of Day : System.Single [FloatTime:True, (0,23.99)] = 17` (`TransitionTime` also takes `Transition Seconds : System.Single = 60`) |
| `TransitionWeather` | `Weather Preset : WeatherPresetReference = 8`, `Transition Seconds : System.Single = 120` |
| `TransitionWind` | `Direction : System.Single = 90`, `Speed : System.Single = 5`, `Variation : System.Single = 2`, `Gusts : System.Single = 1`, `Transition Seconds : System.Single = 60` |

#### `targetID = 1` (On-Screen Messages)
| `methodName` | Parameters |
| :--- | :--- |
| `DisplayMessage` | `Text : System.String = Hello///nWorld`, `Duration : System.Single = 5` |
| `DisplayMessageTeam` | `Text : System.String = ...`, `Duration : System.Single = 10`, `Team : Teams = Allied` |
| `DisplayControlMessage` | `Text : System.String = ...`, `Duration : System.Single = 5`, `Control : VehicleControlReference = AV-42C;Button;MFD2-Button-T4;` |
| `DisplayMessageWithVideo` | `Text : System.String = `, `Duration : System.Single = 22`, `Video : VTSVideoReference = path\clip.mp4` |
| `HideMessage` | *(none)* — hides currently displayed message |

#### `targetID = 2` (Global Value Math)
| `methodName` | Parameters |
| :--- | :--- |
| `SetValue` | `Global Value : GlobalValue = 0`, `Set to : System.Single [Int] = 1` |
| `IncrementValue` | `Global Value : GlobalValue = 0`, `Add : System.Single [Int] = 1` |
| `DecrementValue` | `Global Value : GlobalValue = 0`, `Subtract : System.Single [Int] = 1` |
| `MultiplyValue` | `Global Value : GlobalValue = 0`, `Multiply : System.Single [Int] = 2` |
| `ResetValue` | `Global Value : GlobalValue = 0` |
| `CopyValue` / `AddValues` / `SubtractValues` / `MultiplyValues` | `Source : GlobalValue = 1`, `Destination : GlobalValue = 0` |

#### `targetID = 3` (Bulk Unit List Actions)
| `methodName` | Parameters |
| :--- | :--- |
| `SpawnUnits` | `Units : UnitReferenceListAI = 10;11;12;` |
| `KillUnits` | `Units : UnitReferenceListAI = 10;11;12;` |
| `SetEngage` | `Units : UnitReferenceListAI = 10;11;12;`, `Engage : System.Boolean = True` |

### B. Control-Flow Targets (`Objective`, `Trigger_Events`, `Timed_Events`, `Event_Sequences`, `Base`, `Static_Object`)

| `targetType` | `methodName` | Parameters |
| :--- | :--- | :--- |
| `Objective` | `BeginObjective`, `CompleteObjective`, `FailObjective`, `CancelObjective`, `ResetObjective` | *(none)* |
| `Trigger_Events` | `Enable`, `Disable`, `Trigger` | *(none)* |
| `Timed_Events` | `Begin`, `Stop` | *(none)* |
| `Event_Sequences` | `BeginEvent`, `Stop`, `Restart` | *(none)* |
| `Base` | `SetTeam` | `Team : Teams = Allied` (`Allied` \| `Enemy`) |
| `Static_Object` | `VTE_Destroy` | *(none)* |

### C. `targetType = Unit` (81 Methods) & `targetType = UnitGroup` (37 Methods)

**Lifecycle & Spawning**:
- `SpawnUnit` (`Unit`) / `SpawnAll` (`UnitGroup`)
- `DestroySelf` (`Unit`, AI) / `DestroyVehicle` (`Unit`, Player) / `KillAll` (`UnitGroup`)
- `SetInvincible` (`Invincible : System.Boolean`)
- `SetEnabled` (`Unit`: `Enabled : System.Boolean`)
- `RandomizeAltSpawn` (`Unit`) / `RandomizeAltSpawns` (`UnitGroup`)
- `ForceAltSpawn` (`Spawn # : System.Int32 = 1`) — 1-based index into `altSpawn` list!
- `SetAltSpawnAvailable` (`Unit`: `Available : System.Boolean`)
- `MoveSpawn` (`Unit`, MP/Player: `Position : FixedPoint`, `Heading : System.Single`, `Start Mode : PlayerSpawn+FlightStartModes = Cold`, `Initial Speed : System.Single = 0`)
- `SetLives` / `AddLives` (`Unit`, MP: `Lives : System.Single [Int]`)
- `AddFunds` / `RemoveFunds` (`Unit`, MP: `Amount : System.Single`)
- `SetRTBWP` / `SetFuelWP` (`Unit`: `Waypoint : Waypoint`), `SetRTBToSpawn` (`Unit`)

**Aircraft Movement & Flight**:
- `TakeOff` (`Unit` & `UnitGroup`), `LaunchAllAircraft` (`Unit`, carrier), `LaunchDrones` (`Unit`, DroneCarrier)
- `Land` (`Airfield : AirportReference = map:0` or `unit:2`), `RearmAt` (`Airfield : AirportReference`)
- `LandAtWpt` (`Unit`: `Waypoint : Waypoint`), `LandAtWptHdg` (`Waypoint`, `In Heading`), `LandAtWptHdgFcg` (`Waypoint`, `In Heading`, `Land Facing`)
- `SetOrbitNow` (`Unit`) / `FlyOrbit` (`UnitGroup`): `Waypoint : Waypoint`, `Radius : System.Single`, `Altitude : System.Single`
- `SetPath` (`Unit`) / `FlyNavPath` (`UnitGroup`): `Path : FollowPath`
- `SetWaypoint` (`Unit`: `wpt : Waypoint`)
- `SetAltitude` (`Altitude : System.Single`), `SetNavSpeed` (`Airspeed : System.Single`), `ParkNow` (`Unit`), `TaxiPath` (`Path : FollowPath`), `TaxiPathSpeed` (`Path : FollowPath`, `Speed : System.Single`)
- `FormOnLeader` (`UnitGroup`), `FormOnPilot` (`Target Leader : UnitReference`), `SetFormationDistance` (`Unit`: `Distance : AIAircraftSpawn+FormationDistances = Medium`)
- `RefuelWithUnit` (`Unit`: `Target Tanker : UnitReference`)
- `SetPlayerCommands` (`Mode : AIAircraftSpawn+PlayerCommandsModes = Unit_Group_Only|Force_Allow|Force_Disallow`)
- `SetRadioComms` (`Enable : System.Boolean`)

**Ground & Sea Movement**:
- `MovePath` (`path : FollowPath`), `MoveTo` (`Waypoint` on `Unit`, `wpt` on `UnitGroup`), `MoveToPoint` (`Point`/`point : FixedPoint`), `Stop` (`UnitGroup`)
- `SetMovementSpeed` (`Speed : GroundUnitSpawn+MoveSpeeds = Slow_10|Medium_20|Fast_30`)
- `SetFormation` (`UnitGroup`: `formation : GroundSquad+GroundFormations = Column|Vee|Spread|Grid|EchelonLeft|EchelonRight`)
- Troop transport: `BoardAIBay` (`Target : UnitReference`), `DismountAIBay` (`Rally Point : Waypoint`), `LoadPassengers` (`Targets : UnitReferenceListSame`), `LoadPassengerGroup` (`Group : VTUnitGroup+UnitGroup = Allied:Bravo`), `UnloadAllPassengers` (`Rally Waypoint : Waypoint`)

**Combat, Targeting, Artillery, Bombers, Ships & EW**:
- `SetEngageEnemies` (`Engage : System.Boolean`), `SetRadar` (`Radar On : System.Boolean`), `SetMaxMissilesPerTarget` (`UnitGroup`: `Missiles : System.Single [Int]`)
- `AttackTarget` (`Target : UnitReference`), `CancelAttackTarget`
- Target lists (`Targets : UnitReferenceListOtherSubs = 1;2;`): `SetDesignatedTargets`, `AddDesignatedTargets`, `RemoveDesignatedTargets` (`UnitGroup`), `ClearDesignatedTargets`; `SetPriorityTargets`, `AddPriorityTargets`, `ClearPriorityTargets` (`UnitGroup`); `SetNonTargets`, `AddNonTargets`, `ClearNonTargets`
- `BombWaypoint` (`Unit`: `Waypoint`, `Heading`, `Count`, `Altitude`)
- `FireOnWaypoint` (`Waypoint`, `Shot Count`), `FireMultiOnWaypoint` (`Waypoint`, `Shots per salvo`, `Salvos`), `FireMultiOnWaypointRadius` (`Waypoint`, `Radius`, `Shots per salvo`, `Salvos`), `FireOnUnit` (`Target`, `Shots per salvo`, `Salvos`), `ClearFireOrders`, `SetRippleRate` (`RPM`)
- `FireASMOnPath` (`Path : FollowPath`, `Terminal Mode : AntiShipGuidance+ASMTerminalBehaviors = Direct|Popup|SSEvasive`)
- `VT_BeginLaunch` (`missileSilo_e`/`a`: `Countdown : System.Single`, `Turn Direction : System.Single`)
- JTAC / Lasing: `LaseTarget` (`Target`, `Laser Code`), `JTACLaseUnit` (`Laser Code`, `Target`, `NVG Marker`), `JTACLaseUnits` (`Laser Code`, `Targets`, `NVG Marker`), `SetToLasingMode` (`Laser Code`), `StopJTACLaser`, `SetIRStrobeEnabled` (`Enabled`)
- EW / Countermeasures: `SetJammingAtWill` (`Allow : System.Boolean`), `CountermeasureProgram` (`Flares`, `Chaff`, `Count`, `Interval`), `FireJammerPath` (`Path`), `FireDecoyPathE` (`Model : ...EnemyDecoyOptions = ASF_30|Manta_UCAV|HB_106|GAV_25`, `Path`), `FireDecoyPathERandom` (`Path`), `VT_AutoTargetBand` (`Band : AIGroundECMSpawn+EMBandOptions = Low|High`), `VT_ManualTarget` (`Target`, `Band`), `VT_ManualDirection` (`Bearing`, `Elevation`, `Band`)
