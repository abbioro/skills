---
name: vtolvr-map-editor
description: >-
  Inspect, modify, remix, and validate existing editable VTOL VR custom maps
  (.vtm, height0..3.png, height.png, preview.jpg) — placing, moving, rotating,
  renaming, or deleting airbases, docks, and static prefabs; adding, connecting,
  moving, rerouting, or deleting BezierRoads and bridges; painting, erasing, or
  rescaling procedural cities; and flattening, raising/lowering, smoothing, or
  grading localized terrain. Use whenever the user asks to edit, tweak, remix,
  inspect, or export an existing VTOL VR map.
---

# VTOL VR Map Editor Skill

Edit existing VTOL VR custom maps safely and losslessly using `vtolmap` + `vtolmap.edit` and the companion inspection CLI [scripts/map_tool.py](./scripts/map_tool.py).

## Reference Docs (Read On Demand)

- Complete standalone VTOL VR `.vtm` / 10-bit heightmap / Workshop format spec: [references/format_spec.md](./references/format_spec.md)
- All 88 verified `StaticPrefab` names & placement/orientation rules: [references/prefabs.md](./references/prefabs.md)
- Full `vtolmap` / `vtolmap.edit` API signatures & blank-map/editing recipes: [references/editing_api.md](./references/editing_api.md)

## Non-Negotiable Editing Rules

1. **Coordinate System**: `(X, Y, Z)` in meters (`X`=East `[0..world_size]`, `Y`=Elevation MSL `[-80..6000]`, `Z`=North `[0..world_size]`). Heading `0°`=North, `90°`=East. `world_size = mapSize * 3072.0` m; `1 px = 153.6 m`.
2. **Never Edit Raw Workshop Archives Directly**: Keep `reference/` and `maps/` (`.vtmb`/`.pngb`) untouched. Export them to editable `.vtm`/PNG folders first (via `VTOLMap.load(src).save(dst)` or `scripts/export_editable_maps.py`), or save variants under a new `mapID` (updating `vmap.map_id` and output folder name together so VTOL VR recognizes it cleanly).
3. **Airbases & Docks Need Exact Terrain Matrices, Orientation & Flat Pads**:
   - `airbase1`, `airbase2`, `airbase3`, and `dock1` require `grid`, `tSpacePos`, and `terrainToLocalMatrix` (see [references/format_spec.md](./references/format_spec.md)). Always mutate them through `vmap.add_airbase()`, `vmap.add_dock()`, or `move_prefab()` — `vmap.save()` recomputes exact matrices automatically.
   - Always flatten an oriented pad (`flatten=True`, runway runs along `heading`, default `3200×1600 m` with `1200 m` blend) at exact quantized elevation and clear overlapping city pixels (`clear_city=True`) when placing or moving an airbase, preferring naturally low-slope spots (`find_flat_site`).
   - `dock1` always sits at `y = 4.0` m on the waterline with `heading` (`+forward`) pointing outward into open water.
4. **Keep Road Topology Valid**: Never delete or translate `RoadSegment`s by mutating `vmap.roads.segments` manually without repairing `ps`, `ns`, `si`, `ei`, and `Intersection` references. Always use `remove_road_segments`, `remove_roads_in_region`, `move_road_segments`, `reroute_road_component`, `connect_road_to_network`, or `link_intersections`.
5. **Re-Snap Features After Terrain Sculpting**: Any terrain edit (`flatten_area`, `sculpt_terrain`, `smooth_terrain`, `grade_corridor`, `paint_water`) defaults to `snap_features=True`, which re-snaps affected non-bridge roads and ground prefabs to the new quantized elevation and clears flooded city pixels. If you edit `vmap.elev` directly with NumPy, call `re_snap_features_in_region(...)` or `snap_roads_to_terrain(vmap)` afterward.
6. **Keep City Coverage Safe**: Procedural cities (`vmap.city`, heightmap Green channel) must stay under ~5% of the map (never >15%, which causes VTOL VR load freezes/OOM) and strictly above sea level (`elev > 0.5 m`).

## Standard Editing Workflow

### 1. Export Workshop Maps to Editable Format (If Needed)

`VTOLMap.load(...)` natively reads both local (`.vtm`/`height*.png`) and Steam Workshop (`.vtmb`/`height.pngb`) folders, so you can unpack any single map directly in Python (`VTOLMap.load(src).save(dst)`), or bulk-export a directory using `scripts/export_editable_maps.py`:

```powershell
uv run python scripts/export_editable_maps.py --source reference --out editable_maps
# Or export a single map by substring:
uv run python scripts/export_editable_maps.py --source reference --out editable_maps --filter afMtnsHills
```

### 2. Inspect Existing Features & Visual Layout First

Never edit blindly! Inspect prefabs, city clusters, and road components, then render an overview (and zoomed crop if editing a specific area) and view it with `read_file`:

```powershell
uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py inspect editable_maps/<mapID>
uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py render editable_maps/<mapID> --out editable_maps/<mapID>/inspection.png
# Zoomed 24x24 km view around (X=60000, Z=120000):
uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py render editable_maps/<mapID> --zoom 60000 120000 12 --out editable_maps/<mapID>/zoom_before.png
# Find flattest natural build site near (X, Z):
uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py find-flat editable_maps/<mapID> 60000 120000 --radius 10000
```

### 3. Apply Edits via a Short Python Script

Load the map with `VTOLMap.load(...)`, apply edits from `vtolmap.edit`, and save back (`write_preview=True, write_inspection=True`):

```python
from vtolmap import (
    VTOLMap,
    find_flat_site,
    move_prefab,
    remove_prefab,
    rename_airbase,
    paint_city,
    erase_city,
    scale_city_density,
    route_road,
    add_polyline_road,
    connect_road_to_network,
    move_road_segments,
    reroute_road_component,
    remove_road_segments,
    remove_roads_in_region,
    link_intersections,
    flatten_area,
    flatten_oriented_pad,
    sculpt_terrain,
    smooth_terrain,
    grade_corridor,
    paint_water,
    list_road_components,
    list_city_clusters,
)

vmap = VTOLMap.load("editable_maps/afMtnsHills_DL")

# Example 1: Place a new airbase on a nearby flat spot + connect it to the nearest road
site = find_flat_site(vmap, 82000, 110000, search_radius_m=8000)
ab = vmap.add_airbase(site["x"], site["z"], heading=45.0, prefab="airbase1", name="Airbase D")
connect_road_to_network(vmap, (ab.x + 1200, ab.z), road_type=1)

# Example 2: Move an existing airbase (re-flattens pad, clears cities, updates matrix)
move_prefab(vmap, prefab_id=3, x=122000, z=168000, heading=180.0, flatten=True)

# Example 3: Erase a city cluster & paint a new town elsewhere
erase_city(vmap, x=38000, z=70000, radius_m=5000, feather_m=800)
paint_city(vmap, x=85000, z=108000, radius_m=3200, max_density=0.75, seed=42)

# Example 4: Move or reroute an existing road component
comps = list_road_components(vmap)
move_road_segments(vmap, comps[0].seg_ids, dx=500.0, dz=-300.0, snap_to_terrain=True)
# Or replace a road corridor cleanly:
# reroute_road_component(vmap, comps[1].seg_ids, start_xz=(...), end_xz=(...))

# Example 5: Slight localized terrain modifications (auto-snaps roads & prefabs)
flatten_area(vmap, x=88000, z=112000, radius_m=1500, blend_m=900)
sculpt_terrain(vmap, x=95000, z=118000, radius_m=3500, delta_m=180.0, noise_amp_m=25.0)
smooth_terrain(vmap, x=80000, z=105000, radius_m=4000, sigma_px=2.0)

# Save (either overwrite in-place or save as a new variant by changing map_id)
vmap.map_id = "afMtnsHills_DL_edited"
vmap.map_name = "afMtnsHills DL Edited"
vmap.save("editable_maps/afMtnsHills_DL_edited", write_preview=True, write_inspection=True)
```

See [references/editing_api.md](./references/editing_api.md) for all parameters and additional recipes (docks, harbors, mountain passes, biome swaps, bulk road/prefab clearing).

### 4. Validate & Visually Verify Every Edit (Required!)

```powershell
uv run python -m vtolmap.validate editable_maps/<mapID>
uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py render editable_maps/<mapID> --zoom <X> <Z> 12 --out editable_maps/<mapID>/zoom_after.png
```

1. Confirm **0 errors** in `vtolmap.validate` (and no newly introduced warnings like airbase relief >18 m, underwater cities, or broken road links).
2. Open `inspection.png` and `zoom_after.png` with `read_file` to confirm runways sit flat with clear approaches, roads follow terrain cleanly without stray stubs, cities sit on land outside runways, and terrain edits blend smoothly.

### 5. Installing Into VTOL VR

- Copy the edited `<mapID>/` folder (`<mapID>.vtm`, `height0.png`–`height3.png`, `height.png`, `preview.jpg`; delete or ignore `inspection.png` / `zoom_*.png`) into:
  `<SteamLibrary>\steamapps\common\VTOL VR\CustomMaps\<mapID>\`
- If you ever need Steam Workshop `.vtmb`/`.pngb` encoding, run:
  `uv run python .agents/skills/vtolvr-map-editor/scripts/map_tool.py pack editable_maps/<mapID> <out_dir>`
