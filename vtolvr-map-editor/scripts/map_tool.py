"""CLI inspection, zoomed rendering, site-finding, validation, and packing tool for editable VTOL VR maps."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from vtolmap.edit import find_flat_site, list_city_clusters, list_road_components
from vtolmap.io import VTOLMap
from vtolmap.validate import validate_map
from vtolmap.viz import render_inspection, render_region_zoom


def cmd_inspect(args: argparse.Namespace) -> int:
    vmap = VTOLMap.load(args.map_dir)
    cities = list_city_clusters(vmap, min_pixels=args.min_city_px)
    roads = list_road_components(vmap)

    airbases = [p for p in vmap.prefabs if p.prefab.startswith("airbase")]
    docks = [p for p in vmap.prefabs if p.prefab == "dock1"]
    others = [p for p in vmap.prefabs if not p.prefab.startswith("airbase") and p.prefab != "dock1"]

    land_pct = float(np.mean(vmap.elev >= 0.0) * 100.0)
    city_pct = float(np.mean(vmap.city > 0.01) * 100.0)

    if args.json:
        payload = {
            "mapID": vmap.map_id,
            "mapName": vmap.map_name,
            "description": vmap.description,
            "biome": vmap.biome,
            "edgeMode": vmap.edge_mode,
            "coastSide": vmap.coast_side,
            "mapSize": vmap.map_size,
            "worldSizeM": vmap.world_size,
            "resolution": vmap.res,
            "elevMinM": round(float(vmap.elev.min()), 1),
            "elevMaxM": round(float(vmap.elev.max()), 1),
            "landPct": round(land_pct, 2),
            "cityPct": round(city_pct, 3),
            "nextPrefabId": vmap._next_prefab_id(),
            "nextRoadSegmentId": vmap.roads.next_segment_id(),
            "nextIntersectionId": vmap.roads.next_intersection_id(),
            "airbases": [
                {
                    "id": p.id,
                    "prefab": p.prefab,
                    "baseName": p.base_name,
                    "x": round(p.x, 1),
                    "y": round(p.y, 1),
                    "z": round(p.z, 1),
                    "heading": round(p.heading_deg, 1),
                }
                for p in airbases
            ],
            "dockCount": len(docks),
            "docks": [
                {"id": p.id, "x": round(p.x, 1), "z": round(p.z, 1), "heading": round(p.heading_deg, 1)}
                for p in docks[: args.limit]
            ],
            "otherPrefabCounts": dict(Counter(p.prefab for p in others)),
            "cityClusters": [
                {
                    "index": c.index,
                    "x": round(c.x, 1),
                    "z": round(c.z, 1),
                    "radiusM": round(c.radius_m, 1),
                    "areaKm2": round(c.area_km2, 2),
                    "pixels": c.pixels,
                    "meanDensity": round(c.mean_density, 2),
                    "maxDensity": round(c.max_density, 2),
                }
                for c in cities[: args.limit]
            ],
            "roadTotalSegments": len(vmap.roads.segments),
            "roadTotalKm": round(vmap.roads.total_length_km(), 2),
            "intersectionCount": len(vmap.roads.intersections),
            "roadComponents": [
                {
                    "index": r.index,
                    "segCount": r.seg_count,
                    "lengthKm": round(r.length_km, 2),
                    "bridges": r.bridge_count,
                    "roadTypes": r.road_types,
                    "startXZ": [round(r.start_xz[0], 1), round(r.start_xz[1], 1)],
                    "endXZ": [round(r.end_xz[0], 1), round(r.end_xz[1], 1)],
                    "centroidXZ": [round(r.centroid_xz[0], 1), round(r.centroid_xz[1], 1)],
                    "segIdRange": [r.seg_ids[0], r.seg_ids[-1]],
                }
                for r in roads[: args.limit]
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"=== Map: {vmap.map_id} ({vmap.map_name or 'unnamed'}) ===")
    edge = f"{vmap.edge_mode} ({vmap.coast_side})" if vmap.coast_side else vmap.edge_mode
    print(
        f"  Size: {vmap.map_size}x{vmap.map_size} chunks ({vmap.world_size/1000:.1f} km, {vmap.res}px) | "
        f"Biome: {vmap.biome} | Edge: {edge}"
    )
    print(
        f"  Terrain: elev [{vmap.elev.min():.1f}m .. {vmap.elev.max():.1f}m] | "
        f"land={land_pct:.1f}% | city={city_pct:.2f}%"
    )
    print(
        f"  Next free IDs: prefab={vmap._next_prefab_id()}, "
        f"road_seg={vmap.roads.next_segment_id()}, intersection={vmap.roads.next_intersection_id()}"
    )

    print(f"\nAirbases ({len(airbases)}):")
    for p in airbases:
        print(
            f"  id={p.id:3d}  {p.prefab:8s}  name={p.base_name!r:20s}  "
            f"pos=({p.x:8.1f}, {p.y:6.1f}, {p.z:8.1f})  hdg={p.heading_deg:5.1f}°"
        )

    print(f"\nDocks ({len(docks)}) | Other prefabs ({len(others)}):")
    if docks:
        for p in docks[: min(args.limit, 12)]:
            print(f"  dock1 id={p.id:3d}  pos=({p.x:8.1f}, {p.z:8.1f})  hdg={p.heading_deg:5.1f}°")
        if len(docks) > min(args.limit, 12):
            print(f"  ... (+{len(docks) - min(args.limit, 12)} more docks)")
    if others:
        print("  Other prefab types:", dict(Counter(p.prefab for p in others).most_common(12)))

    print(f"\nCity Clusters ({len(cities)} clusters >= {args.min_city_px} px):")
    for c in cities[: args.limit]:
        print(
            f"  city[{c.index:2d}]  center=({c.x:8.0f}, {c.z:8.0f})  "
            f"r≈{c.radius_m:5.0f}m  area={c.area_km2:5.2f}km²  "
            f"density mean={c.mean_density:.2f} max={c.max_density:.2f}"
        )
    if len(cities) > args.limit:
        print(f"  ... (+{len(cities) - args.limit} smaller clusters)")

    print(
        f"\nRoad Network: {len(vmap.roads.segments)} segments ({vmap.roads.total_length_km():.1f} km), "
        f"{len(vmap.roads.intersections)} intersections, {len(roads)} connected components:"
    )
    for r in roads[: args.limit]:
        print(
            f"  road[{r.index:2d}]  segs={r.seg_count:4d}  len={r.length_km:6.1f}km  "
            f"bridges={r.bridge_count:2d}  types={r.road_types}  "
            f"start=({r.start_xz[0]:.0f},{r.start_xz[1]:.0f}) -> end=({r.end_xz[0]:.0f},{r.end_xz[1]:.0f})"
        )
    if len(roads) > args.limit:
        print(f"  ... (+{len(roads) - args.limit} shorter components)")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    vmap = VTOLMap.load(args.map_dir)
    map_path = Path(args.map_dir)
    if args.zoom:
        cx, cz, half_km = args.zoom
        out = Path(args.out) if args.out else map_path / f"zoom_{int(cx)}_{int(cz)}.png"
        render_region_zoom(
            vmap,
            center_x=cx,
            center_z=cz,
            half_extent_m=half_km * 1000.0,
            output_path=out,
            size=args.size,
            contour_step_m=args.contour,
        )
        print(f"Wrote zoomed inspection image: {out.resolve()}")
    else:
        out = Path(args.out) if args.out else map_path / "inspection.png"
        render_inspection(vmap, output_path=out, size=args.size)
        print(f"Wrote full inspection image: {out.resolve()}")
    return 0


def cmd_find_flat(args: argparse.Namespace) -> int:
    vmap = VTOLMap.load(args.map_dir)
    res = find_flat_site(
        vmap,
        x=args.x,
        z=args.z,
        search_radius_m=args.radius,
        pad_radius_m=args.pad,
        min_elev_m=args.min_elev,
        max_elev_m=args.max_elev,
        avoid_airbases_m=args.avoid_airbases,
    )
    print(json.dumps({k: round(v, 2) for k, v in res.items()}, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    rep = validate_map(args.map_dir)
    print(rep.summary())
    return 0 if rep.ok else 1


def cmd_pack(args: argparse.Namespace) -> int:
    vmap = VTOLMap.load(args.map_dir)
    out = vmap.save(args.out_dir, write_preview=True, write_inspection=False, workshop_encode=True)
    print(f"Packed Workshop map ({vmap.map_id}.vtmb + height.pngb + height0..3.png) to {out.resolve()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect, render, validate, and pack editable VTOL VR maps.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_insp = sub.add_parser("inspect", help="Print map metadata, airbases, docks, city clusters, and road components.")
    p_insp.add_argument("map_dir", help="Path to map directory (.vtm or .vtmb).")
    p_insp.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_insp.add_argument("--limit", type=int, default=20, help="Max items printed per section (default: 20).")
    p_insp.add_argument("--min-city-px", type=int, default=8, help="Minimum pixels for a city cluster (default: 8).")
    p_insp.set_defaults(func=cmd_inspect)

    p_ren = sub.add_parser("render", help="Render full inspection.png or a zoomed tactical crop.")
    p_ren.add_argument("map_dir", help="Path to map directory.")
    p_ren.add_argument("--out", default=None, help="Output PNG path.")
    p_ren.add_argument(
        "--zoom",
        nargs=3,
        type=float,
        metavar=("X_M", "Z_M", "HALF_KM"),
        help="Render zoomed crop centered at (X_M, Z_M) meters with half-extent HALF_KM km.",
    )
    p_ren.add_argument("--size", type=int, default=1024, help="Output width/height in pixels (default: 1024).")
    p_ren.add_argument("--contour", type=float, default=100.0, help="Zoom contour interval in meters (default: 100).")
    p_ren.set_defaults(func=cmd_render)

    p_flat = sub.add_parser("find-flat", help="Find the flattest natural land spot near (X, Z) meters.")
    p_flat.add_argument("map_dir", help="Path to map directory.")
    p_flat.add_argument("x", type=float, help="Target X coordinate in meters.")
    p_flat.add_argument("z", type=float, help="Target Z coordinate in meters.")
    p_flat.add_argument("--radius", type=float, default=8000.0, help="Search radius in meters (default: 8000).")
    p_flat.add_argument("--pad", type=float, default=1400.0, help="Pad radius to evaluate flatness (default: 1400).")
    p_flat.add_argument("--min-elev", type=float, default=8.0, help="Minimum elevation in meters (default: 8).")
    p_flat.add_argument("--max-elev", type=float, default=2500.0, help="Maximum elevation in meters (default: 2500).")
    p_flat.add_argument("--avoid-airbases", type=float, default=4000.0, help="Min distance from existing airbases (m).")
    p_flat.set_defaults(func=cmd_find_flat)

    p_val = sub.add_parser("validate", help="Validate a VTOL VR map directory.")
    p_val.add_argument("map_dir", help="Path to map directory.")
    p_val.set_defaults(func=cmd_validate)

    p_pack = sub.add_parser("pack", help="Pack an editable map directory into Steam Workshop .vtmb/.pngb format.")
    p_pack.add_argument("map_dir", help="Path to editable map directory.")
    p_pack.add_argument("out_dir", help="Destination directory for packed Workshop files.")
    p_pack.set_defaults(func=cmd_pack)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
