# Dynamic Randomized Objectives Architecture

Load this opt-in module when the mission should randomly select objectives each playthrough for high replayability.

---

## 1. The "Pick $K$ of $N$ Without Replacement" Pattern

VTOL VR has no native random-subset picker. Implement uniform, duplicate-free selection with two building blocks:

### A. Uniform 1-of-$N$ Cascade (`ConditionalAction`)
Chain `ELSE_IF` blocks with exact conditional probabilities $\frac{1}{N}, \frac{1}{N-1}, \dots, \frac{1}{2}, \text{ELSE}$:
- **Pick 1 of 4:** `25% → 33% → 50% → ELSE`
- **Pick 1 of 5:** `20% → 25% → 33% → 50% → ELSE`
- **Pick 1 of 6:** `17% → 20% → 25% → 33% → 50% → ELSE`
- **Pick 1 of 8:** `12% → 14% → 17% → 20% → 25% → 33% → 50% → ELSE`
- **Pick 1 of 11:** `9% → 10% → 11% → 12% → 14% → 16% → 20% → 25% → 33% → 50% → ELSE`

### B. Self-Restarting Selector Loop (`EventSequence`)
- Event 1 (`delay = 0 s`, `waitCond = GV[Counter] < K`): Fire the 1-of-$N$ `ConditionalAction`.
- Event 2 (`delay = 0.5 s`): `Restart()` this sequence.
- **Why duplicates don't break the count:** Each candidate objective starts with `startMode = Triggered`, and its `startEvent` increments `GV[Counter]` by `+1` and spawns its units. VTOL VR ignores `BeginObjective()` on an already-started objective, so a duplicate roll simply no-ops and the loop retries `0.5 s` later until `GV[Counter] == K`!
- **Stagger multiple selectors:** If selecting both Airports (e.g., 3 of 5) and Secondary Objectives (e.g., 4 of 11), delay the second selector by ~`6 s` so notifications and spawns don't collide on the same tick.

### C. Category Cap GlobalValues
When an archetype has multiple site variants (e.g., 6 Supply Depots or 8 Cities), add a category block GV (`GV[Block_<Type>]`):
- In the top-level selector branch: `GV[Block_<Type>] < MaxAllowed AND Chance(p%)` → fire the sub-site picker CA.
- In **every** sub-site objective's `startEvent`: **`IncrementValue(GV[Block_<Type>], 1)`**.
  - *(Verify every single variant uses `IncrementValue`, never `DecrementValue`—a known bug in original Norway Fjords `OBJ 17`!)*
- Good cap ratios for a 4-objective draw: **max 1** Bunker / Jamming / EWR; **max 2** Supply Depots / City Strikes.

---

## 2. Two Ways to Randomize an Objective Archetype

| Pattern | When to Use | How It Works |
|---|---|---|
| **Multi-Objective Sub-Picker** | Static buildings, distinct named cities, or varied escort mixes | Create 4–8 separate `Triggered` objectives + a `1/M` sub-picker CA + a `Block_<Type>` GV |
| **Single Objective + Synced `altSpawn`s** | Mobile convoys, naval groups, infantry platoons, mobile SAMs | Put all units in one `UnitGroup` with `syncAltSpawns = True`, give each unit `5–18` aligned `altSpawn`s (and paths if mobile), and trigger 1 objective |

### Workaround for Stationary Escorts on Synced `altSpawn` Groups
Because stationary units (`eDecoyRadarTransmitter`, `SamFCR2`, etc.) **cannot join a `UnitGroup`**, attach them to a synced `altSpawn` objective (like a mobile `MAD-4` site) by placing a **`500 m` `Unit` proximity trigger** at each candidate waypoint (`#1..#N`). Whichever `altSpawn` rolls, the spawned mobile units trip their local proximity trigger on spawn and dynamically spawn the matching stationary decoys/props right beside them!

---

## 3. Proven Objective Archetype Menu (11 Roles)

Pick a diverse subset (6–11 archetypes) so every weapon class—HARMs, LGBs/JDAMs, Mavericks, anti-ship missiles, rockets/guns, and BVR AAMs—has a reason to shine:

| Archetype | Weapon Role | Target Composition | Special Polish |
|---|---|---|---|
| **Enemy AWACS** | Deep BVR / Stealth | `1× AEW-50` on high-alt oval path (7 km) | High-risk deep orbit; rewards stealth/high-speed intercept |
| **Supply Depot** | Strike / SEAD | `6× cylinderTent` + varied SAM/SHORAD escort | Mix light/medium/LR-SAM (`slmrm`) variants across sites |
| **Hardened Bunkers** | Precision LGB/JDAM | `6× bunker1` (optional `IRAPC + SAAW`) | Tuck into valleys/fjords requiring steep or lofted drops |
| **Damaged/Docked Naval** | Anti-Ship / Standoff | `2× DroneMissileCruiser` (`10–18` synced fjord/cove `altSpawn`s) | Parked; punishes high-altitude approach with naval SAMs |
| **Patrolling Naval Group** | Anti-Ship / Recon | `1× ESuperMissileCruiser + 1× DroneMissileCruiser` (`4–5` synced sea paths) | Moving heavy surface action group |
| **Mobile MAD-4 Site** | Heavy SEAD / DEAD | `2× MAD-4Radar + 2× MAD-4Launcher` + synced `EMWSTruck` (`6–8` `altSpawn`s) | Add an early-complete trigger when 1 unit from each battery pair dies (so dead radars = complete) + `500 m` decoy triggers |
| **Jamming System** | EW / DEAD | `2× EJammerTruck` + `EMWSTruck + eIRMDlauncher + SamFCR2/Battery` | Forces saturation or close-in attack under jamming |
| **Early Warning Radar** | Deep SEAD / DEAD | `1× ewRadarPyramid` + `EMWSTruck + eIRMDlauncher + SamFCR2/Battery` | Ridge placement; high visibility, protected by IRMD |
| **Urban / City Garrison** | CAS / Precision | `6× MBT` or `6× MPA-155 Artillery` + `2–3× SAAW/IRAPC/MANPAD/AAA` | Patrolling 3–4 km street loops (`City Path`) |
| **Moving Vehicle Column** | CAS / Interdiction | `4× MBT + 2× SAAW + 2× IRAPC` (`8–12` synced highway paths) | Force `Column` formation; add a `Convoy Stop` sequence that calls `Group.Stop()` when lead vehicle dies |
| **Infantry Platoon** | Rockets / Guns / CBU | `17× EnemySoldier + 3× EnemySoldierMANPAD` (`6–7` synced forest/valley loops) | Set `minRequired = 17` of `20` to prevent stuck-unit softlocks |
