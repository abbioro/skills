# VTOL VR Custom Map Format Specification

Complete, standalone specification of the VTOL VR custom map format (`VTMapCustom`), verified empirically against 123 real VTOL VR maps (4,553 prefabs, 108,780 road segments, 2,644 intersections). Everything required to parse, edit, validate, pack, or generate a VTOL VR custom map from scratch is documented below.

---

## 1. Directory Layout & Steam Workshop Packing

### Local Editable Format
Install path: `<SteamLibrary>\steamapps\common\VTOL VR\CustomMaps\<mapID>\`

Required files inside `<mapID>/`:
- `<mapID>.vtm` — UTF-8 plaintext `VTMapCustom` ConfigNode file (stem must match `mapID` and folder name).
- `height0.png`, `height1.png`, `height2.png`, `height3.png` — 10-bit waterfall-split RGBA PNGs (exact terrain & city precision).
- `height.png` — 8-bit RGBA overview PNG (quarter-scale average of `height0..3.png`).
- `preview.jpg` — `512×512` RGB JPEG thumbnail shown in VTOL VR's in-game map browser.

### Steam Workshop Packed Format
Steam Workshop custom maps (`<SteamLibrary>\steamapps\workshop\content\667970\<itemID>\`) apply a simple byte-shift obfuscation of `+88` (`0x58`) **only** to `.vtm` → `.vtmb` and `height.png` → `height.pngb`:
- `<mapID>.vtmb` — byte-shifted `<mapID>.vtm`
- `height.pngb` — byte-shifted `height.png`
- `height0.png`, `height1.png`, `height2.png`, `height3.png` — **plain, unshifted** RGBA PNGs (legacy 8-bit Workshop maps may omit these 4 files)
- `preview.jpg` — **plain, unshifted** RGB JPEG (some legacy maps also include `preview.png` or `WorkshopItemInfo.xml`, neither is required)

Byte-shift codec:
```python
decode(byte) = (byte - 88) & 0xFF   # .vtmb -> .vtm,  .pngb -> .png
encode(byte) = (byte + 88) & 0xFF   # .vtm  -> .vtmb, .png  -> .pngb
```

---

## 2. Coordinate System, Grid & Chunk Geometry

VTOL VR uses Unity's left-handed world coordinate system `(X, Y, Z)` in meters:
- `X` = **East** `[0.0, world_size]`
- `Y` = **Elevation MSL** `[-80.0, 6000.0]` (`0.0` = sea level)
- `Z` = **North** `[0.0, world_size]`
- **Heading (`headingDeg`)**: clockwise compass degrees from North (`0°` = North `+Z`, `90°` = East `+X`, `180°` = South `-Z`, `270°` = West `-X`).
  - Forward unit vector on XZ plane: `fwd = (sin(rad), cos(rad))`
  - Right unit vector on XZ plane: `right = (cos(rad), -sin(rad))`

Grid & chunk constants:
- `CHUNK_SIZE = 3072.0` m per terrain chunk
- `PIXELS_PER_CHUNK = 20` → `PIXEL_SIZE = 153.6` m/pixel
- `mapSize = N` chunks (empirically `8`–`90` across real maps; valid range `8`–`128`):
  - `32` chunks = `98.3 km × 98.3 km` (`641 × 641` px)
  - `48` chunks = `147.5 km × 147.5 km` (`961 × 961` px)
  - `64` chunks = `196.6 km × 196.6 km` (`1281 × 1281` px — de facto Workshop standard)
- `world_size = N * 3072.0` m
- Heightmap PNG dimensions: `W = H = N * 20 + 1` pixels (vertex-sampled grid covering `[0, world_size]` inclusively on both borders).

Pixel ↔ World mapping (**images are North-up**):
- `col = X / 153.6` (`col = 0` is West `X = 0`, `col = W - 1` is East `X = world_size`)
- `row = (H - 1) - Z / 153.6` (`row = 0` is North `Z = world_size`, `row = H - 1` is South `Z = 0`)
- Inverse:
  - `X = col * 153.6`
  - `Z = ((H - 1) - row) * 153.6`
- Chunk grid index for any world point `(X, Z)`:
  - `grid = (floor(X / 3072.0), floor(Z / 3072.0))`

### Bilinear Sampling & 10-Bit Elevation Quantization
VTOL VR reconstructs terrain elevation from the quantized 10-bit heightmap pixels and interpolates between vertices. When placing airbases, ground prefabs, or road control points, always compute `Y` by bilinearly interpolating the **quantized** heightmap vertices so objects do not float or clip underground:
```python
def quantize_elev(elev_m: float) -> float:
    norm = min(max((elev_m + 80.0) / 6080.0, 0.0), 1.0)
    v10 = round(norm * 1020.0)
    return -80.0 + 6080.0 * (v10 / 1020.0)
```
Each discrete 10-bit elevation step is `6080.0 / 1020.0 ≈ 5.960784 m`.

---

## 3. Heightmap Channels & 10-Bit Waterfall PNG Encoding

All 5 heightmap PNGs (`height0.png`–`height3.png` and `height.png`) are `W × H` 8-bit-per-channel **RGBA** PNGs.

### 10-Bit Waterfall Split (`V ∈ [0, 1020]`)
Both the Red (`R`) and Green (`G`) channels store a 1021-level integer `V ∈ [0, 1020]` split sequentially ("waterfall") across `height0.png` through `height3.png`:
- **Encode**:
  - `height0 = clamp(V, 0, 255)`
  - `height1 = clamp(V - 255, 0, 255)`
  - `height2 = clamp(V - 510, 0, 255)`
  - `height3 = clamp(V - 765, 0, 255)`
  - `height.png = round(V / 4.0)`
- **Decode (10-bit)**:
  - `norm = (height0 + height1 + height2 + height3) / 1020.0` (`∈ [0.0, 1.0]`)
- **Legacy 8-bit fallback** (if `height0..3.png` are missing):
  - `norm = height.png / 255.0`
  - Lossless upgrade to 10-bit: `V = clamp(height.png * 4, 0, 1020)`
- **Waterfall invariant**: For every pixel and both `R` and `G` channels, `height{k+1} == 0` whenever `height{k} < 255` (`k ∈ {0, 1, 2}`), and `|round((h0+h1+h2+h3) / 4.0) - height.png| <= 1`.

### Channel Semantics
| Channel | Meaning | Exact Formula / Constraints |
| --- | --- | --- |
| **Red (`R`)** | Terrain elevation (`Y` MSL) | `Y = -80.0 + 6080.0 * R_norm`, `R_norm = clamp((Y + 80.0) / 6080.0, 0, 1)`. Sea level (`Y = 0 m`) is `R_norm = 80/6080 ≈ 0.0131579` (`V = 13` → `-2.51 m`, `V = 14` → `+3.45 m`). |
| **Green (`G`)** | Procedural city density | `G_norm ∈ [0.0, 1.0]`: `0.00` none, `~0.20` Level 1 (rural), `~0.40` Level 2 (suburbs), `~0.60` Level 3 (midtown), `~0.80` Level 4 (dense urban), `~1.00` Level 5 (downtown high-rises). |
| **Blue (`B`)** | Unused | **Must always be `0`** in all 5 PNGs. |
| **Alpha (`A`)** | Opacity | **Must always be `255`** in all 5 PNGs. |

> **CRITICAL CITY SAFETY RULES**:
> 1. Never leave `G > 0` across broad regions — VTOL VR generates city meshes for every non-zero green pixel and will freeze or OOM on load if coverage exceeds ~15%. Keep `G > 0` strictly under **5%** of map pixels (typical realistic maps are **0.2%–3%**).
> 2. Always force `G = 0` wherever `elev <= 0.5 m` (never spawn cities underwater) and clear `G = 0` across airbase pads/runways.

---

## 4. `.vtm` ConfigNode Syntax & Complete File Schema

### ConfigNode Formatting & Escaping Rules
`.vtm` files use VTOL VR's tab-indented `ConfigNode` text format (UTF-8, `\n` line endings):
- Blocks have their name on one line, `{` on the next line, body indented one additional `\t`, and `}` on its own closing line.
- Normal key/value pairs: `key = value`.
- **Escaping special values**: if `value` contains any character matching `[={}<>"\r\n]` or non-ASCII (`[^\x20-\x7E]`):
  - Replace `\r\n` and `\n` with `///n` (and strip bare `\r`).
  - Wrap **both** key and value in braces: `{key} = {value}`.
  - Example: `{mapDescription} = {Northern Strait///nVersion 2 (Boreal)}`
- Boolean strings are title-case C# booleans: `True` / `False`.
- Vector formatting:
  - 3D vectors: `(x, y, z)` (comma + space)
  - 2D chunk grids: `(gx,gz)` (no space after comma)
  - Lists & matrices: semicolon-separated with a **trailing semicolon**, e.g. `7;23;26;` or `m00;m01;...;m33;`.

### Complete `VTMapCustom` Structure
```text
VTMapCustom
{
	mapID = my_map
	mapName = My Map Display Name
	mapDescription = Description shown in map browser
	mapType = HeightMap
	edgeMode = Water
	coastSide = West
	longitude = 0
	latitude = 0
	cloudHeightOffset = -1
	biome = Boreal
	seed = seed
	mapSize = 64
	TerrainSettings
	{
	}
	StaticPrefabs
	{
		StaticPrefab
		{
			prefab = airbase1
			id = 1
			globalPos = (64000.000000, 21.333333, 92000.000000)
			rotation = (0, 45, 0)
			grid = (20,29)
			tSpacePos = (-2560, 2912, 21.3333)
			terrainToLocalMatrix = -0.7071068;-0.7071068;0;248.9016;0;0;1;-21.33333;-0.7071068;0.7071068;0;-3869.288;0;0;0;1;
			baseName = Alpha Airbase
		}
		StaticPrefab
		{
			prefab = Silo1
			id = 2
			globalPos = (66200.000000, 27.294118, 91400.000000)
			rotation = (0, 180, 0)
		}
	}
	BezierRoads
	{
		Chunk
		{
			grid = (20,29)
			Segment
			{
				id = 0
				type = 1
				bridge = False
				length = 280.5000
				s = (64500.000000, 21.333333, 90800.000000)
				m = (64640.000000, 21.333333, 90805.000000)
				e = (64780.000000, 21.333333, 90815.000000)
				ns = 1
			}
		}
		Intersection
		{
			id = 0
			segments = 7;23;26;
		}
	}
}
```

### Top-Level Fields Reference
| Key | Required | Values / Notes |
| --- | --- | --- |
| `mapID` | Yes | Unique folder/file ID (no Windows-invalid filename chars `<>:"/\|?*`). Must match `<mapID>.vtm` and directory name. |
| `mapName` | Recommended | Human-readable name displayed in-game. |
| `mapDescription` | Optional | Multi-line browser description (`///n` for newlines). |
| `mapType` | Yes | Always `HeightMap` for custom heightmap maps (123/123 Workshop maps). |
| `edgeMode` | Yes | Controls infinite procedural terrain beyond `[0, world_size]`: `Water` (infinite ocean), `Coast` (ocean on `coastSide`, inland hills elsewhere), or `Hills` (infinite surrounding hills/mountains). |
| `coastSide` | When `edgeMode = Coast` | `North`, `South`, `East`, or `West`. Omit when `edgeMode` is `Water` or `Hills`. |
| `longitude` | Optional | Decimal degrees `[-180, 180]` (default `0`). Affects sun azimuth/lighting. |
| `latitude` | Optional | Decimal degrees `[-90, 90]` (default `0`). Affects sun elevation/daylight. |
| `cloudHeightOffset` | Optional | Meters offset from biome default cloud altitude (`-1` = default; use positive values like `600`–`2000` on high-elevation mountain maps so clouds sit above valleys/airbases). |
| `biome` | Yes | `Boreal` (temperate forest/grass/snow), `Desert` (arid sand/rock), or `Arctic` (tundra/snow/ice). |
| `seed` | Yes | Arbitrary string (default `seed`) seeding procedural city/scatter generation. |
| `mapSize` | Yes | Integer chunk count per side (`8`–`128`; empirically `8`–`90`, `64` standard). |

### Top-Level Sub-Blocks
- `TerrainSettings`: Normally empty `{ }` on `HeightMap` maps. Older maps occasionally contain legacy procedural keys (`mainNoiseScale`, `maxMtnHeight`, `riverScale`); preserve them verbatim when editing existing maps.
- `StaticPrefabs`: Container of `StaticPrefab` blocks (may be empty).
- `BezierRoads`: Container of `Chunk` and `Intersection` blocks (may be empty). Note: an empty `RoadSystem { }` block appears in a few legacy pre-BezierRoads maps and is obsolete.

---

## 5. `StaticPrefabs` Schema, Exact Matrix Math & Orientation Rules

Only 8 keys ever appear inside `StaticPrefab` (verified across 4,553/4,553 real prefabs):
- `prefab`: Exact prefab name from [prefabs.md](./prefabs.md) (88 verified names).
- `id`: Unique non-negative integer across all `StaticPrefab`s in the map (typically 1-based).
- `globalPos = (x, y, z)`: World coordinates in meters (`0 <= x, z <= world_size`).
- `rotation = (pitchDeg, headingDeg, rollDeg)`: Euler degrees. Across all real maps, `pitchDeg = 0` and `rollDeg = 0`, and `headingDeg ∈ [0, 360)`.
- `baseName`: Optional ATC / mission-editor display name used on `airbase1`, `airbase2`, `airbase3` (omitted if empty).
- `grid`, `tSpacePos`, `terrainToLocalMatrix`: **Mandatory** for `airbase1`, `airbase2`, `airbase3`, and `dock1` (1,189/1,189 in real maps); **omitted** for all other 84 prefabs.

### Exact `terrainToLocalMatrix` Formula
Verified to `< 0.005` error across 1,188/1,189 real prefabs:
1. Chunk grid:
   - `gx = floor(x / 3072.0)`
   - `gz = floor(z / 3072.0)`
   - Written as `grid = (gx,gz)`
2. Terrain-chunk local position `tSpacePos`:
   - `tx = -(x - gx * 3072.0)`
   - `ty = z - gz * 3072.0`
   - `tz = y`
   - Written as `tSpacePos = (tx, ty, tz)`
3. 4×4 row-major affine matrix `M` (`yaw = radians(headingDeg)`, `c = cos(yaw)`, `s = sin(yaw)`):
   ```text
   R = [[-c, -s, 0],
        [ 0,  0, 1],
        [-s,  c, 0]]
   t = -(R @ [tx, ty, tz])
   M = [[R[0,0], R[0,1], R[0,2], t[0]],
        [R[1,0], R[1,1], R[1,2], t[1]],
        [R[2,0], R[2,1], R[2,2], t[2]],
        [0,      0,      0,      1   ]]
   ```
   Written as 16 semicolon-terminated floats in row-major order:
   `terrainToLocalMatrix = m00;m01;m02;m03;m10;m11;m12;m13;m20;m21;m22;m23;0;0;0;1;`

### Placement & Orientation Conventions (Empirically Verified)
- **`airbase1`, `airbase2`, `airbase3`**:
  - Runway longitudinal axis runs along `±forward = ±(sin(hdg), cos(hdg))`; width runs perpendicular along `±right = ±(cos(hdg), -sin(hdg))`.
  - Flatten an oriented pad to the exact quantized elevation `y` (`y >= 2.0 m`, ideally `>= 15.0 m`) with smooth blend (`~1200 m`), keeping elevation relief `< 18 m` within a `900 m` radius:
    - `airbase1` (standard military base): ~`3200 × 1600 m` pad
    - `airbase2` (large / dual-runway main base): ~`3600 × 2000 m` pad
    - `airbase3` (compact / forward airstrip): ~`2400 × 1200 m` pad
  - Clear city pixels (`G = 0`) across the airbase footprint so procedural buildings never spawn on runways/taxiways.
- **`dock1`**:
  - **Always placed at `y = 4.0` m** (exact across 811/811 real docks).
  - `+forward = (sin(hdg), cos(hdg))` points **outward into open water**; `-forward` (`hdg + 180°`) points **back onto land** (verified 94.8% water ahead vs 3.6% water behind across 307 real docks).
- **All other 84 prefabs**:
  - Snap `y` to bilinearly sampled quantized terrain elevation at `(x, z)` so buildings sit flush on the ground.

---

## 6. `BezierRoads` Schema, Curve Math & Topology Invariants

`BezierRoads` contains two child block types:
1. One `Chunk` block per occupied `3072 m × 3072 m` terrain chunk, holding all `Segment` blocks whose start point `s` falls in that chunk: `grid = (floor(s.x / 3072.0), floor(s.z / 3072.0))`.
2. Zero or more `Intersection` blocks (listed after chunks at the `BezierRoads` level).

### `Segment` Fields
| Key | Required | Meaning |
| --- | --- | --- |
| `id` | Yes | Unique non-negative integer across all segments in the map. |
| `type` | Yes | `0` = 2-lane secondary road, `1` = 4-lane highway. |
| `bridge` | Yes | `True` for elevated bridge spans over water/gorges, `False` for terrain-hugging roadbed. |
| `length` | Yes | Arc length of the quadratic Bézier curve in meters. |
| `s` | Yes | Start control point `(sx, sy, sz)` in world meters. |
| `m` | Yes | Middle (quadratic) control point `(mx, my, mz)` in world meters. |
| `e` | Yes | End control point `(ex, ey, ez)` in world meters. |
| `ps` | Optional | Neighbor `Segment.id` connected at start `s` (for 2-way continuation). |
| `ns` | Optional | Neighbor `Segment.id` connected at end `e` (for 2-way continuation). |
| `si` | Optional | `Intersection.id` connected at start `s` (for 3+ way junction). |
| `ei` | Optional | `Intersection.id` connected at end `e` (for 3+ way junction). |

### Quadratic Bézier Curve & Arc Length
Each segment is a 3D quadratic Bézier curve parameterized by $t \in [0, 1]$:
$$B(t) = (1 - t)^2 s + 2(1 - t)t m + t^2 e$$
Its `length` is the curve's arc length in meters (evaluating $B(t)$ at 17 uniform points $t = 0, \frac{1}{16}, \dots, 1$ and summing Euclidean step lengths matches real VTOL VR maps to ~1 mm median error). Typical segment lengths are ~`200–350 m`.

### Road Topology Invariants (Must Hold for Valid Maps)
1. **Unique IDs & World Bounds**: Every `Segment.id` and `Intersection.id` is unique; every `s`, `m`, `e` has `0 <= x, z <= world_size`.
2. **Mutual Exclusion Per Endpoint**: A segment's start `s` has **at most one** of `ps` or `si` (never both). Its end `e` has **at most one** of `ns` or `ei` (never both). Free dead-ends omit both.
3. **Valid & Reciprocal Neighbor Links**: Every referenced `ps` / `ns` ID must exist. In standard chains, `prev.ns == cur.id`, `cur.ps == prev.id`, and `prev.e == cur.s` (matching `(x, y, z)`). Head-to-head (`ps`↔`ps` or `ns`↔`ns`) links between reversed segments are also valid if the shared endpoints coincide.
4. **Valid Intersections (Degree 3–5)**:
   ```text
   Intersection
   {
   	id = 0
   	segments = 7;23;26;
   }
   ```
   - `segments` is a semicolon-terminated list of 3 or more existing `Segment.id`s (empirically degree 3–5; 2-way joins use `ps`/`ns` instead of an `Intersection`).
   - Every segment in `Intersection.segments` must point back to that `Intersection.id` via `si` (if meeting at `s`) or `ei` (if meeting at `e`), and all participating endpoints must share the same snapped `(x, y, z)`.
5. **Terrain Snapping vs. Bridges**:
   - When `bridge = False`, snap `s.y`, `m.y`, `e.y` to bilinearly sampled quantized terrain elevation.
   - When `bridge = True`, elevate deck points above water (typically `>= 12–14 m` MSL) with smooth ramps down to the shoreline endpoints (`s` / `e` on land).

---

## 7. Minimum Checklist to Build a Valid Map From Scratch

Any map generator (using `vtolmap` or writing raw files directly) must satisfy every item below for VTOL VR to load the map cleanly:
1. Folder `<mapID>/` contains `<mapID>.vtm`, `height0.png`–`height3.png`, `height.png`, and `512×512` `preview.jpg`, with `mapID` matching the filename stem.
2. All 5 PNGs are `(mapSize * 20 + 1) × (mapSize * 20 + 1)` RGBA, North-up, with `B = 0`, `A = 255`, valid 10-bit waterfall split on `R` and `G`, and `height.png` matching `round((h0+h1+h2+h3)/4)`.
3. City density (`G > 0`) covers `< 5%` of pixels (never `> 15%`), is `0` wherever `elev <= 0.5 m`, and is cleared under all airbases.
4. `VTMapCustom` header defines valid `mapID`, `mapType = HeightMap`, `biome`, `edgeMode` (+ `coastSide` if `Coast`), `seed`, `mapSize`, and properly escaped ConfigNode strings.
5. Every `StaticPrefab` has a unique `id`, valid name from [prefabs.md](./prefabs.md), in-bounds `globalPos`, `(0, heading, 0)` rotation, and exact `grid`/`tSpacePos`/`terrainToLocalMatrix` if (and only if) it is `airbase1`, `airbase2`, `airbase3`, or `dock1`.
6. Every airbase sits on land (`y >= 2 m`) on an oriented flat pad (relief `< 18 m` within `900 m`) at exact quantized elevation; every `dock1` sits at `y = 4.0 m` facing open water.
7. Every `BezierRoads` segment is placed in its `Chunk` matching `grid(s)`, has valid `length`, in-bounds points, and clean `ps`/`ns`/`si`/`ei`/`Intersection` references with zero dangling IDs.
8. Validation passes with **0 errors**: `uv run python -m vtolmap.validate <map_dir>`.
