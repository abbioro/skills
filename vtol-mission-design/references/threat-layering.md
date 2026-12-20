# Layered Threat Ecosystem (IR, Radar SAMs & IADS)

Use this module to design believable, varied air-defense coverage that rewards SEAD, DEAD, EW, and low-altitude terrain masking without creating frustrating dead zones or unfair instant-kill walls.

---

## 1. Three-Tier Threat Philosophy

Always balance three threat altitudes across the AO:
1. **Low / Terrain-Masking Layer (IR & Guns):** `EnemySoldierMANPAD`, `IRAPC`, `SAAW`, `staticAAA-20x2`. Forces countermeasures, terrain awareness, and standoff munitions—cannot be detected on RWR.
2. **Mid / Area-Denial Layer (Radar SAMs):** `SamFCR2 + SamBattery1`, `slmrmRadar + slmrmLauncher`, `MAD-4Radar + MAD-4Launcher`. Drives SEAD/HARM play and forces players down into the low layer.
3. **High-Value IADS Layer (EW + Point Defense):** `EMWSTruck` orchestrating `eIRMDlauncher` (shoots down incoming HARMs/AGMs!), `eDecoyRadarTransmitter` (blinks false RWR emitters), and `EJammerTruck` (degrades player radar/datalink).

---

## 2. Ambient Map-Wide Threats (`spawnOnStart = True`)

Keep transit corridors tense with sparse, unpredictable ambient units:
- **Scattered MANPADS (6–8 units):** Place each `EnemySoldierMANPAD` with **15–25 `altSpawn` positions** along valleys, ridgelines, and probable ingress corridors. *(In two-phase missions, kill Phase 1 MANPADS when Phase 2 starts and spawn 2–3 fresh ones in the new sector.)*
- **Parked Ambush IRAPC (1–2 units):** Give **15–22 `altSpawn` positions** overlooking approaches.
- **Roaming Road SHORAD (4–6 units):** `2× IRAPC` + `4× SAAW` with `behavior = Path`, `moveSpeed = Medium_20`, patrolling long looping road paths (45–150 km) with `2–4 altSpawn`s along the route. *(Kill any roaming unit stationed near a forward airport when player spawns relocate there!)*

---

## 3. Randomized Mid-Map SAM Network (`t = 0.1 s`)

Rather than placing fixed SAMs in the same spot every playthrough, create **4–5 independent SAM slots** rolled at mission start (`EventSequence`, `startImmediately = True`, `0.1 s` intervals):
- Each slot calls a `1/N` `Chance` `ConditionalAction` selecting **1 of 5–6 candidate ridge/valley sites** (20–30 total candidates spread across the AO).
- Each site spawns `1× SamFCR2` + `1× SamBattery1` (`radarUnits = <FCR_ID>;`, `allowReload = True`, `reloadTime = 120`, `allowHOJ = True`).

### SAM Missile Technology Randomization (`altSpawn`)
Give `SamBattery1` units a single `altSpawn` at nearly identical coordinates to keep SEAD unpredictable:
- **Default (`weight = 100`, ~71%):** `equips = BSM-66LR;` (semi-active — defeated by destroying/jamming the FCR or notching).
- **AltSpawn 1 (`weight = 40`, ~29%):** `equips = ASM-66LR;` (active radar seeker — goes pitbull independently even if the FCR is killed!).

---

## 4. Standard Garrison Templates

### A. Coastal / Forward Airport Garrison (11–12 units)
Good for a 1–2 sortie capture by a small flight:
- **Soft Infrastructure (objective mass):** `4× cylinderTent`
- **Radar SAM:** `1× SamFCR2` + `1× SamBattery1`
- **IR / SHORAD / AAA:** `1× SAAW`, `1–2× IRAPC`, `2× staticAAA-20x2`
- **Optional Flavor (pick 1 airport to spice up):** swap 1–2 tents for `1× EMWSTruck + 1× eIRMDlauncher + 1× eDecoyRadarTransmitter` or add `1× EnemySoldierMANPAD`.

### B. Fortress / Final Airbase Garrison (20–22 units)
Designed as a coordinated multi-aircraft SEAD + DEAD + Strike climax:
- **Hard & Soft Targets:** `2× bunker1`, `3× cylinderTent`
- **Dual Radar SAMs:** `2× SamFCR2` + `2× SamBattery1`
- **Full IADS Triad:** `1× EMWSTruck`, `2× eIRMDlauncher`, `1× EJammerTruck`, `3–4× eDecoyRadarTransmitter`
- **SHORAD / AAA:** `1× SAAW`, `1–2× IRAPC`, `2× staticAAA-20x2`, `1× EnemySoldierMANPAD`

### C. Mini-IADS High-Value Site (EWR or Jamming Site)
- **Primary Target:** `1× ewRadarPyramid` *or* `2× EJammerTruck`
- **Escort Triad (4 units):** `1× EMWSTruck`, `1× eIRMDlauncher`, `1× SamFCR2`, `1× SamBattery1`

### D. `EMWSTruck` Wiring Checklist
An unlinked `EMWSTruck` does nothing. Always populate its `UnitFields` with semicolon-terminated unit instance IDs:
```text
radarUnits    = <SamFCR2_IDs>;
decoyUnits    = <eDecoyRadarTransmitter_IDs>;
defenseUnits  = <eIRMDlauncher_IDs>;
jammerUnits   = <EJammerTruck_IDs>;
unitsToDefend = <All_Key_Site_Unit_IDs>;
```
Place `eIRMDlauncher` units within a few hundred meters of the radars/jammers they protect, with clear sky LOS.

---

## 5. Terrain & Placement Hygiene
- Place `SamFCR2`, `ewRadarPyramid`, and `MAD-4Radar` on clear hilltops or flat plateaus with 360° horizon clearance, and place `SamBattery1` / `MAD-4Launcher` 80–250 m away so one splash bomb rarely wipes both radar and launcher.
- **SAM Revetment Orientation:** When surrounding SAM radars/launchers with 3-sided U-shaped Hesco revetments (`HescoX8`), always place the **closed front blast wall facing the threat/player approach axis** and the **open entry to the rear** (toward friendly resupply/depot), with ~12–14 m clearance from the unit center so outriggers never clip the walls.
- Keep stationary units (`SamFCR2`, `SamBattery1`, `eIRMDlauncher`, `eDecoyRadarTransmitter`, `bunker1`, `staticAAA-20x2`, `cylinderTent`) **out of `UNITGROUPS`**—VTOL VR rejects stationary units in groups.
- Keep coastal SAM engagement rings at least **40 km** away from player carrier spawn zones.
