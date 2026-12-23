# VTOL VR Verified StaticPrefabs Catalog

All 88 `StaticPrefab` names empirically verified across 123 real VTOL VR maps (4,553 total prefab instances).

## Airbases & Naval (Require `grid`, `tSpacePos`, `terrainToLocalMatrix`)

| Prefab | Description | Placement & Orientation Notes |
| --- | --- | --- |
| `airbase1` | Standard military airbase | Use `vmap.add_airbase(..., prefab="airbase1")`; flatten ~`3200×1600 m` pad along `heading` axis; optional `baseName`. |
| `airbase2` | Large / dual-runway main airbase | Use `vmap.add_airbase(..., prefab="airbase2")`; flatten ~`3600×2000 m` pad along `heading` axis; optional `baseName`. |
| `airbase3` | Compact / forward operating airstrip | Good for islands or tight mountain valleys; flatten ~`2400×1200 m` pad along `heading` axis; optional `baseName`. |
| `dock1` | Coastal harbor pier / dock | Use `vmap.add_dock(x, z, heading)`; **always `y = 4.0 m`**; `heading` (`+forward`) points outward into open water with land behind at `heading + 180°`. |

> All 4 prefabs above **must** include `grid`, `tSpacePos`, and `terrainToLocalMatrix` in `.vtm` (see [format_spec.md](./format_spec.md#5-staticprefabs-schema-exact-matrix-math--orientation-rules)). None of the 84 prefabs below use those 3 fields.

## Industrial, Fuel & Logistics

Place with `vmap.add_prefab(name, x, z, heading=...)` (auto-snaps `y` to quantized terrain elevation):
- **Silos / Refineries**: `Silo1`, `Silo2`, `Silo3`, `WaterTower`
- **Warehouses / Depots**: `StoreHouse1`, `StoreHouse2`, `StoreHouse3`, `StoreHouse4`, `StoreHouse5`
- **Agricultural / Outposts**: `Barn1`, `Barn2`, `RuralHouse1`, `RuralHouse2`

## Helipad Buildings & High-Rise Landmarks

- **Helipad towers** (ideal for helicopter / VTOL / rooftop assault missions):
  `DoubleHPadBldg`, `JpnTwrHPad`, `RectBldgHPad1`, `RectBldgHPad2`,
  `SmallRectTwrHPad1`, `SmallRectTwrHPad2`, `SmallRectTwrHPad3`
- **Iconic skyscrapers & towers**:
  `TwinTower`, `TriTower`, `SqrTwrTall`, `SqrTwr1`, `SqrTwr2`, `SlantSideTower`,
  `EssTower1`, `EssTower2`, `EssTower3`, `EssTower4`,
  `LTower1`, `LTower2`, `LTower3`, `LTower4`, `LTower5`

## Urban, Commercial & Residential

- **Commercial / Large**:
  `ParkingGarage`, `TMart`, `BDMart`, `UBldg`, `CornerArea`,
  `RectBldg1`, `RectBldg2`, `RectBldg3`, `RectBldg4`, `RectBldg5`,
  `StepBldg1`, `StepBldg2`, `StepBldg3`, `StepStackLBldg`,
  `ParkAveSmall`, `ParkeAveMedium`, `ParkAveLarge` *(note exact in-game spelling `ParkeAveMedium`)*
- **Stores**:
  `Store1`, `Store2`, `Store3`, `Store4`, `Store5`, `Store6`,
  `SmallStore1`, `SmallStore2`, `SmallStore3`, `SmallStore4`, `SmallStore5`
- **Apartments & Townhouses**:
  `SmallAppt1`, `SmallAppt2`, `SmallAppt3`,
  `Townhouses1`, `Townhouses2`, `Townhouses3`
- **Houses**:
  `House1`, `House2`, `House3`, `House4`, `House5`, `House6`,
  `House7`, `House8`, `House9`, `House10`, `House11`, `House12`,
  `HouseFence1`, `HouseFence2`, `HouseFence3`
