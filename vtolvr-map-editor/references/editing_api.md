# VTOL VR Map Editing API Reference (`vtolmap` + `vtolmap.edit`)

All functions below are importable directly from `vtolmap` (or `vtolmap.edit`).

## 1. Loading, Creating Blank Maps, Metadata & Saving

```python
from vtolmap import VTOLMap, validate_map

# Load an existing local (.vtm/.png) OR Steam Workshop (.vtmb/.pngb) map:
vmap = VTOLMap.load("editable_maps/afMtnsHills_DL")

# Or construct a brand-new blank map from scratch (elev initialized to -80 m, city to 0):
# vmap = VTOLMap(
#     map_id="my_new_map",
#     map_size=64,                # chunks (8..128; 64 = 196.6 km, 1281x1281 px)
#     biome="Boreal",             # "Boreal" | "Desert" | "Arctic"
#     edge_mode="Water",          # "Water" | "Coast" | "Hills"
#     coast_side=None,            # "North" | "South" | "East" | "West" (when edge_mode == "Coast")
#     map_name="My New Map",
#     description="Custom theater",
#     seed="seed",
#     latitude=0.0,
#     longitude=0.0,
#     cloud_height_offset=-1.0,   # -1 = biome default; >0 raises clouds (meters)
# )

# Optional metadata / biome / edge tweaks
vmap.map_id = "my_edited_map"
vmap.map_name = "My Edited Map"
vmap.description = "Edited theater"
vmap.biome = "Boreal"          # "Boreal" | "Desert" | "Arctic"
vmap.edge_mode = "Coast"       # "Water" | "Coast" | "Hills"
vmap.coast_side = "West"       # "North" | "South" | "East" | "West" (when edge_mode == "Coast")

# Save editable format (.vtm + height0..3.png + height.png + preview.jpg + inspection.png)
vmap.save("editable_maps/my_edited_map", write_preview=True, write_inspection=True)
# Pass workshop_encode=True to pack .vtmb + height.pngb + plain height0..3.png.

# Validate all engine invariants programmatically
report = validate_map("editable_maps/my_edited_map")
assert report.ok, report.summary()
```

Core grid & low-level format helpers on `VTOLMap` / `vtolmap`:
- `vmap.elev` (`float32 (H, W)` in `[-80, 6000]` m, North-up) and `vmap.city` (`float32 (H, W)` in `[0, 1]`).
- `vmap.world_grids(unit="m" | "km") -> (X, Z)` — 2D coordinate meshgrids aligned with `vmap.elev`.
- `vmap.world_to_pixel(x, z) -> (row, col)` and `vmap.pixel_to_world(row, col) -> (x, z)`.
- `vmap.sample_elevation(x, z, quantized=False) -> float` — bilinear terrain height lookup.
- `quantize_elev(elev_m)`, `elev_to_norm(elev_m)`, `norm_to_elev(norm)` — exact 10-bit elevation conversion.
- `compute_terrain_matrix(x, y, z, heading_deg) -> ((gx, gz), tSpacePos, mat16)` — exact airbase/dock matrix math.
- `decode_workshop_bytes(data)` / `encode_workshop_bytes(data)` — Steam Workshop `±88` byte shift.

## 2. Inspecting Existing Map Features

- `list_city_clusters(vmap, min_pixels=8, threshold=0.01) -> list[CityCluster]`
  - Returns connected urban clusters sorted largest-first (`index`, `x`, `z`, `area_km2`, `radius_m`, `pixels`, `mean_density`, `max_density`, `bbox_xz`).
- `list_road_components(vmap) -> list[RoadComponent]`
  - Groups `vmap.roads.segments` into connected road networks sorted longest-first (`index`, `seg_ids`, `seg_count`, `length_km`, `bridge_count`, `road_types`, `start_xz`, `end_xz`, `centroid_xz`, `bbox_xz`).
- `find_prefabs(vmap, prefab=None, name=None, near_xz=None, radius_m=None) -> list[StaticPrefab]`
  - Filters prefabs by type substring (e.g. `"airbase"`, `"dock1"`), `base_name` substring, and/or distance.
- `find_flat_site(vmap, x, z, search_radius_m=8000.0, pad_radius_m=1400.0, min_elev_m=8.0, max_elev_m=2500.0, avoid_airbases_m=4000.0) -> dict`
  - Finds the flattest natural land site near `(x, z)` and returns `{"x", "z", "elev", "relief_m", "mean_slope_deg", "dist_from_target_m"}`.

## 3. Airbases, Docks & Static Prefabs

- `vmap.add_airbase(x, z, heading=0.0, prefab="airbase1", name="", flatten=True, pad_length_m=3200.0, pad_width_m=1600.0, blend_m=1200.0, elevation=None, clear_city=True) -> StaticPrefab`
  - `prefab`: `"airbase1"` (large main base), `"airbase2"` (medium/compact), `"airbase3"` (small strip).
- `vmap.add_dock(x, z, heading=0.0) -> StaticPrefab`
  - Always places `dock1` at VTOL VR's waterline height `y = 4.0`.
- `vmap.add_prefab(prefab, x, z, heading=0.0, y=None, base_name="") -> StaticPrefab`
  - Places any of the 88 verified `StaticPrefab` types, snapping `y` to quantized terrain if omitted.
- `move_prefab(vmap, prefab_id, x, z, heading=None, y=None, flatten=True, pad_length_m=3200.0, pad_width_m=1600.0, blend_m=1200.0, clear_city=True, snap_nearby_roads=True) -> StaticPrefab`
  - Moves and/or rotates an existing airbase, dock, or building. Re-flattens airbase pads, clears cities under runways, re-snaps affected nearby roads, and automatically updates `terrainToLocalMatrix` on save.
- `rename_airbase(vmap, prefab_id, new_name) -> StaticPrefab`
- `remove_prefab(vmap, prefab_id) -> StaticPrefab`
- `remove_prefabs_in_region(vmap, x, z, radius_m, prefab_filter=None) -> list[StaticPrefab]`

## 4. Procedural Cities (Green Channel)

City density scale: `0.20` rural → `0.40` suburbs → `0.60` midtown → `0.80` dense urban → `1.00` downtown.

- `paint_city(vmap, x, z, radius_m=3500.0, max_density=0.80, core_radius_m=None, min_density=0.20, max_slope_deg=11.0, min_elev_m=4.0, max_elev_m=1600.0, airbase_clearance_m=2200.0, seed=123) -> int`
  - Organic fractal-edged city brush; automatically avoids water, steep slopes, and airbase runways.
- `erase_city(vmap, x, z, radius_m, feather_m=0.0) -> int`
  - Erases city pixels within `radius_m` (with optional smooth cosine fade out to `radius_m + feather_m`).
- `erase_city_box(vmap, x_min, x_max, z_min, z_max) -> int`
- `erase_all_cities(vmap) -> int`
- `scale_city_density(vmap, x, z, radius_m, factor, min_density=0.0, max_density=1.0) -> int`
  - Thin out (`factor < 1.0`) or densify (`factor > 1.0`) an existing urban zone.

## 5. BezierRoads & Bridges

`road_type`: `0` = 2-lane secondary road, `1` = 4-lane highway.

- `route_road(vmap, start_xz, end_xz, road_type=1, segment_len_m=280.0, allow_bridges=True, slope_penalty=28.0, water_penalty=35.0, max_elev_m=2800.0) -> list[RoadSegment]`
  - Terrain-following Dijkstra router that hugs valleys, avoids airbase runways, and creates arched bridges across narrow water crossings.
- `add_polyline_road(vmap, waypoints_xz, road_type=1, segment_len_m=280.0, smooth_passes=3, auto_bridges=True, bridge_water_elev_m=1.5, bridge_deck_m=14.0) -> list[RoadSegment]`
  - Builds chained quadratic Bézier segments along explicit `(x, z)` waypoints.
- `connect_road_to_network(vmap, from_xz, target_seg_ids=None, road_type=0, allow_bridges=True, segment_len_m=280.0) -> list[RoadSegment]`
  - Routes a spur road from `from_xz` to the nearest node on the existing road network (or a specific component's `seg_ids`) and cleanly wires a valid `Intersection`.
- `move_road_segments(vmap, seg_ids, dx, dz, snap_to_terrain=True, auto_bridges=True) -> list[RoadSegment]`
  - Translates selected road segments (or a full road component) by `(dx, dz)` meters, detaches any links to unmoved segments cleanly, re-snaps heights, and updates bridge flags.
- `reroute_road_component(vmap, seg_ids, start_xz=None, end_xz=None, waypoints_xz=None, road_type=None, allow_bridges=True, segment_len_m=280.0) -> list[RoadSegment]`
  - Replaces an existing road corridor with a newly routed path or explicit polyline while cleaning up old segments and intersections.
- `remove_road_segments(vmap, seg_ids) -> int`
- `remove_roads_in_region(vmap, x, z, radius_m) -> int`
- `link_intersections(vmap, snap_radius_m=320.0) -> int`
  - Snaps 3+ nearby free endpoints into a shared `Intersection`.
- `snap_roads_to_terrain(vmap, seg_ids=None, bridge_clearance_m=12.0) -> int`

## 6. Localized Terrain Sculpting & Modification

All sculpting functions clamp elevation to `[-80, 6000]` m and default to `snap_features=True` (automatically re-snapping roads/ground prefabs in the edited radius and clearing flooded city pixels).

- `flatten_area(vmap, x, z, radius_m, target_elev=None, blend_m=800.0, clear_city=False, snap_features=True) -> float`
  - Flattens a circular plateau/pad (`target_elev=None` uses the quantized local median elevation).
- `flatten_oriented_pad(vmap, x, z, length_m=3200.0, width_m=1600.0, heading_deg=0.0, target_elev=None, blend_m=1200.0, clear_city=False, snap_features=True) -> float`
  - Flattens an oriented rounded-rectangle pad (runway, staging area, FARP).
- `sculpt_terrain(vmap, x, z, radius_m, delta_m, falloff="cosine", noise_amp_m=0.0, seed=0, snap_features=True)`
  - Smoothly raises (`delta_m > 0`) or lowers (`delta_m < 0`) terrain. `falloff`: `"cosine"`, `"gaussian"`, or `"plateau"`. Pass `noise_amp_m > 0` (e.g. `15–40 m`) so sculpted hills/ridges blend naturally with rock texture.
- `smooth_terrain(vmap, x, z, radius_m, sigma_px=2.0, blend_m=600.0, snap_features=True)`
  - Localized Gaussian smoothing to soften steep/jagged ridges without touching the rest of the map.
- `grade_corridor(vmap, waypoints_xz, width_m=350.0, blend_m=600.0, target_elev=None, snap_features=True)`
  - Grades a smooth mountain pass, valley roadbed, or causeway along a polyline (`target_elev=None` interpolates endpoint terrain heights).
- `paint_water(vmap, x, z, radius_m, depth_m=-18.0, blend_m=450.0, snap_features=True)`
  - Carves a bay, harbor, or lake and clears cities underwater.
- `re_snap_features_in_region(vmap, x, z, radius_m, snap_airbases=False, exclude_prefab_ids=None) -> dict`

## 7. Visual Inspection Helpers

- `render_inspection(vmap, output_path, size=1024)` — Full-map tactical view (elevation, 250 m contours, cities, roads, bridges, airbases, docks).
- `render_region_zoom(vmap, center_x, center_z, half_extent_m=15000.0, output_path=..., size=1024, contour_step_m=100.0)` — Zoomed tactical view with `X`/`Z` coordinate ticks and prefab IDs (`#id`).
