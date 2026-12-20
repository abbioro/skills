"""Lossless VTOL VR ConfigNode (.vts/.vtsb/.vtc/.vtcb/.vtm/.vtmb) toolkit.

Zero third-party dependencies (stdlib only). Usable as:
1. CLI:
   python vts_tool.py inspect <file>
   python vts_tool.py validate <file>
   python vts_tool.py decode <in_file> <out_file>
   python vts_tool.py encode <in_file> <out_file>
2. Importable Python API for safe, lossless mission editing:
   from vts_tool import VTSDocument, ConfigNode, make_event_target, nato_group_target_id
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import pathlib
import shutil
import sys
from typing import Iterable

NATO_GROUPS: tuple[str, ...] = (
    "Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel",
    "India", "Juliet", "Kilo", "Lima", "Mike", "November", "Oscar", "Papa",
    "Quebec", "Romeo", "Sierra", "Tango", "Uniform", "Victor", "Whiskey",
    "Xray", "Yankee", "Zulu",
)

PLAYER_UNIT_IDS: frozenset[str] = frozenset({
    "PlayerSpawn", "MultiplayerSpawn", "MultiplayerSpawnEnemy",
})

SYSTEM_TARGET_IDS: dict[str, str] = {
    # targetID = 1 (Messages)
    "DisplayMessage": "1",
    "DisplayMessageTeam": "1",
    "DisplayControlMessage": "1",
    "DisplayMessageWithVideo": "1",
    "HideMessage": "1",
    # targetID = 2 (Global Values)
    "SetValue": "2",
    "IncrementValue": "2",
    "DecrementValue": "2",
    "MultiplyValue": "2",
    "ResetValue": "2",
    "CopyValue": "2",
    "AddValues": "2",
    "SubtractValues": "2",
    "MultiplyValues": "2",
    # targetID = 3 (Bulk Unit Lists)
    "SpawnUnits": "3",
    "KillUnits": "3",
    "SetEngage": "3",
}

PLAYER_ONLY_SCC_METHODS: frozenset[str] = frozenset({
    "SCC_IsAlive", "SCC_Landed", "SCC_LandedAtWaypoint", "SCC_DetectedBy",
    "SCC_GetsDetected", "SCC_FuelLevel", "SCC_Altitude", "SCC_AltitudeRadar",
    "SCC_Airspeed", "SCC_SurfaceSpeed", "SCC_EnginesOn", "SCC_IsLockingTarget",
    "SCC_IsLockingTgtList", "SCC_LivesRemaining", "SCC_Spawns",
    "IsUnitInsidePath", "IsUnitXOfPath",
})

AI_ONLY_SC_METHODS: frozenset[str] = frozenset({
    "SC_IsAlive", "SC_IsLanded", "SC_DetectedBy", "SC_FuelPercent",
    "SC_HealthLevel", "SC_MissileDestroyed",
})

_BRACE_TRIGGER_CHARS = frozenset('={}<>"')


def needs_brace_escape(value: str) -> bool:
    if any(ch in _BRACE_TRIGGER_CHARS for ch in value):
        return True
    return any(ord(ch) > 127 for ch in value)


def escape_vtol_string(text: str) -> str:
    return text.replace("\r\n", "///n").replace("\n", "///n")


def unescape_vtol_string(text: str) -> str:
    return text.replace("///n", "\n")


def decode_vtol_bytes(raw: bytes) -> tuple[str, bool]:
    """Decode .vts/.vtsb/.vtc/.vtcb/.vtm/.vtmb bytes. Returns (text, was_encoded)."""
    head = raw[:96]
    if any(tok in head for tok in (b"CustomScenario", b"CAMPAIGN", b"VTMapCustom", b"LIVERY")):
        return raw.decode("utf-8", errors="replace"), False
    decoded = bytes((b - 88) & 0xFF for b in raw)
    return decoded.decode("utf-8", errors="replace"), True


def decode_vtol_binary(raw: bytes) -> tuple[bytes, bool]:
    """Decode Workshop +88 binary media (.pngb/.jpgb) safely. Returns (bytes, was_encoded)."""
    if raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        return raw, False
    return bytes((b - 88) & 0xFF for b in raw), True


def unpack_map_dir(src_dir: pathlib.Path, dst_dir: pathlib.Path) -> list[str]:
    """Unpack a Workshop/local VTOL VR map folder (.vtmb/.pngb/.jpgb -> .vtm/.png/.jpg) for CustomMaps."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for p in sorted(src_dir.iterdir()):
        if not p.is_file():
            continue
        suf = p.suffix.lower()
        if suf in (".vtmb", ".vtm"):
            text, _ = decode_vtol_bytes(p.read_bytes())
            text = text.replace("\r\n", "\n").replace("\r", "\n")
            out = dst_dir / (p.stem + ".vtm")
            out.write_bytes(text.encode("utf-8"))
            written.append(out.name)
        elif suf in (".pngb", ".jpgb"):
            data, _ = decode_vtol_binary(p.read_bytes())
            out = dst_dir / (p.stem + suf[:-1])
            out.write_bytes(data)
            written.append(out.name)
        elif suf in (".png", ".jpg", ".jpeg", ".cfg"):
            out = dst_dir / p.name
            if p.resolve() != out.resolve():
                shutil.copy2(p, out)
            written.append(out.name)
    return written


def encode_vtol_bytes(text: str, packed: bool = False) -> bytes:
    raw = text.encode("utf-8")
    if not packed:
        return raw
    return bytes((b + 88) & 0xFF for b in raw)


def nato_group_target_id(team: str, group_name: str) -> str:
    """Return numeric EventTarget targetID for a UnitGroup (100..125 Allied, 200..225 Enemy)."""
    idx = NATO_GROUPS.index(group_name)
    t = team.strip().lower()
    if t in ("allied", "a", "team_a"):
        return str(100 + idx)
    if t in ("enemy", "opfor", "b", "team_b"):
        return str(200 + idx)
    raise ValueError(f"Unknown team {team!r}; expected Allied or Enemy")


def format_vec3(x: float, y: float, z: float) -> str:
    return f"({x}, {y}, {z})"


@dataclasses.dataclass
class ConfigNode:
    name: str
    # Logical (unwrapped) key/value pairs; bracing is re-applied automatically on serialize
    values: list[tuple[str, str]] = dataclasses.field(default_factory=list)
    children: list[ConfigNode] = dataclasses.field(default_factory=list)

    def get(self, key: str, default: str | None = None) -> str | None:
        for k, v in self.values:
            if k == key:
                return v
        return default

    def get_all(self, key: str) -> list[str]:
        return [v for k, v in self.values if k == key]

    def set(self, key: str, value: str) -> None:
        for idx, (k, _) in enumerate(self.values):
            if k == key:
                self.values[idx] = (key, str(value))
                return
        self.values.append((key, str(value)))

    def remove_key(self, key: str) -> bool:
        before = len(self.values)
        self.values = [(k, v) for k, v in self.values if k != key]
        return len(self.values) < before

    def child(self, name: str) -> ConfigNode | None:
        for c in self.children:
            if c.name == name:
                return c
        return None

    def get_or_create_child(self, name: str) -> ConfigNode:
        existing = self.child(name)
        if existing is not None:
            return existing
        node = ConfigNode(name=name)
        self.children.append(node)
        return node

    def find_children(self, name: str) -> list[ConfigNode]:
        return [c for c in self.children if c.name == name]

    def to_text(self, indent: int = 0) -> str:
        pad = "\t" * indent
        lines = [f"{pad}{self.name}", f"{pad}{{"]
        for k, v in self.values:
            if needs_brace_escape(v) or needs_brace_escape(k):
                lines.append(f"{pad}\t{{{k}}} = {{{v}}}")
            else:
                lines.append(f"{pad}\t{k} = {v}")
        for c in self.children:
            lines.append(c.to_text(indent + 1))
        lines.append(f"{pad}}}")
        return "\n".join(lines)


def _split_kv(raw_line: str) -> tuple[str, str]:
    s = raw_line.strip()
    if s.startswith("{"):
        end_k = s.find("}")
        if end_k != -1:
            rest = s[end_k + 1:].lstrip()
            if rest.startswith("="):
                val = rest[1:].strip()
                key = s[1:end_k]
                if val.startswith("{") and val.endswith("}"):
                    val = val[1:-1]
                return key, val
    k, v = raw_line.split("=", 1)
    return k.strip(), v.strip()


def parse_config_node(text: str) -> ConfigNode:
    lines = text.splitlines()
    n = len(lines)

    def skip_blank(idx: int) -> int:
        while idx < n and not lines[idx].strip():
            idx += 1
        return idx

    i = skip_blank(0)
    if i >= n:
        raise ValueError("Empty ConfigNode file")

    def parse_node(idx: int) -> tuple[ConfigNode, int]:
        name = lines[idx].strip()
        idx = skip_blank(idx + 1)
        if idx >= n or lines[idx].strip() != "{":
            got = lines[idx] if idx < n else "EOF"
            raise ValueError(f"Expected '{{' after node '{name}' at line {idx + 1}, got {got!r}")
        idx += 1
        node = ConfigNode(name=name)
        while idx < n:
            raw_line = lines[idx]
            stripped = raw_line.strip()
            if not stripped:
                idx += 1
                continue
            if stripped == "}":
                return node, idx + 1
            nxt = skip_blank(idx + 1)
            if nxt < n and lines[nxt].strip() == "{":
                child, idx = parse_node(idx)
                node.children.append(child)
            elif "=" in raw_line:
                k, v = _split_kv(raw_line)
                node.values.append((k, v))
                idx += 1
            elif node.values:
                pk, pv = node.values[-1]
                node.values[-1] = (pk, pv + "///n" + raw_line)
                idx += 1
            else:
                raise ValueError(f"Unexpected line {idx + 1} in '{name}': {raw_line!r}")
        raise ValueError(f"Unclosed ConfigNode '{name}'")

    root, _ = parse_node(i)
    return root


# --- Builder Helpers ---

def make_param(
    name: str,
    ptype: str,
    value: str,
    attrs: Iterable[tuple[str, str]] = (),
) -> ConfigNode:
    p = ConfigNode("ParamInfo", values=[("type", ptype), ("value", str(value)), ("name", name)])
    for atype, adata in attrs:
        p.children.append(ConfigNode("ParamAttrInfo", values=[("type", atype), ("data", adata)]))
    return p


def make_event_target(
    target_type: str,
    target_id: int | str,
    method_name: str,
    event_label: str = "",
    params: Iterable[ConfigNode] = (),
) -> ConfigNode:
    if target_type == "System":
        expected = SYSTEM_TARGET_IDS.get(method_name, "0")
        if str(target_id) != expected:
            raise ValueError(
                f"System.{method_name} requires targetID={expected}, got {target_id!r}"
            )
    node = ConfigNode(
        "EventTarget",
        values=[
            ("targetType", target_type),
            ("targetID", str(target_id)),
            ("eventName", event_label or method_name),
            ("methodName", method_name),
        ],
        children=list(params),
    )
    return node


def make_display_message(text: str, duration: float = 6.0, team: str | None = None) -> ConfigNode:
    params = [
        make_param("Text", "System.String", escape_vtol_string(text), [("TextInputModes", "MultiLine"), ("System.Int32", "140")]),
        make_param("Duration", "System.Single", str(duration), [("MinMax", "(1,9999)")]),
    ]
    if team is not None:
        params.append(make_param("Team", "Teams", team))
        return make_event_target("System", 1, "DisplayMessageTeam", "Display Message (Team)", params)
    return make_event_target("System", 1, "DisplayMessage", "Display Message", params)


# --- High-level VTSDocument Wrapper ---

class VTSDocument:
    """High-level wrapper over a CustomScenario ConfigNode for safe inspection, editing & validation."""

    def __init__(self, root: ConfigNode, was_packed: bool = False, has_crlf: bool = False):
        self.root = root
        self.was_packed = was_packed
        self.has_crlf = has_crlf

    @classmethod
    def load(cls, path: str | pathlib.Path) -> VTSDocument:
        p = pathlib.Path(path)
        text, packed = decode_vtol_bytes(p.read_bytes())
        return cls(parse_config_node(text), was_packed=packed, has_crlf=("\r" in text))

    def save(self, path: str | pathlib.Path, packed: bool | None = None) -> None:
        p = pathlib.Path(path)
        if packed is None:
            packed = p.suffix.lower().endswith("b")
        raw = encode_vtol_bytes(self.root.to_text() + "\n", packed=packed)
        p.write_bytes(raw)

    # --- ID Allocation ---
    def _next_int_id(self, section: str, child_name: str, id_key: str = "id") -> int:
        sec = self.root.child(section)
        if not sec:
            return 0
        used = []
        for c in sec.find_children(child_name):
            v = c.get(id_key)
            if v is not None and v.lstrip("-").isdigit():
                used.append(int(v))
        return (max(used) + 1) if used else 0

    def next_unit_id(self) -> int:
        return self._next_int_id("UNITS", "UnitSpawner", "unitInstanceID")

    def next_waypoint_id(self) -> int:
        return self._next_int_id("WAYPOINTS", "WAYPOINT", "id")

    def next_path_id(self) -> int:
        return self._next_int_id("PATHS", "PATH", "id")

    def next_trigger_id(self) -> int:
        return self._next_int_id("TRIGGER_EVENTS", "TriggerEvent", "id")

    def next_conditional_id(self) -> int:
        return self._next_int_id("Conditionals", "CONDITIONAL", "id")

    def next_conditional_action_id(self) -> int:
        return self._next_int_id("ConditionalActions", "ConditionalAction", "id")

    def next_sequence_id(self) -> int:
        return self._next_int_id("EventSequences", "SEQUENCE", "id")

    def next_timed_group_id(self) -> int:
        return self._next_int_id("TimedEventGroups", "TimedEventGroup", "groupID")

    def next_random_event_id(self) -> int:
        return self._next_int_id("RandomEvents", "RANDOM_EVENT", "id")

    def next_static_object_id(self) -> int:
        return self._next_int_id("StaticObjects", "StaticObject", "id")

    def next_objective_id(self) -> int:
        used = []
        for sec_name in ("OBJECTIVES", "OBJECTIVES_OPFOR"):
            sec = self.root.child(sec_name)
            if sec:
                for o in sec.find_children("Objective"):
                    v = o.get("objectiveID")
                    if v is not None and v.lstrip("-").isdigit():
                        used.append(int(v))
        return (max(used) + 1) if used else 0

    def next_global_value_id(self) -> int:
        sec = self.root.child("GlobalValues")
        if not sec:
            return 0
        used = []
        for gv in sec.find_children("gv"):
            data = gv.get("data", "")
            first = data.split(";", 1)[0]
            if first.lstrip("-").isdigit():
                used.append(int(first))
        return (max(used) + 1) if used else 0

    # --- Safe Mutation Helpers ---
    def add_waypoint(self, name: str, x: float, y: float, z: float, wpt_id: int | None = None) -> int:
        wid = self.next_waypoint_id() if wpt_id is None else wpt_id
        sec = self.root.get_or_create_child("WAYPOINTS")
        sec.children.append(
            ConfigNode("WAYPOINT", values=[
                ("id", str(wid)),
                ("name", name),
                ("globalPoint", format_vec3(x, y, z)),
            ])
        )
        return wid

    def add_path(
        self,
        name: str,
        points: Iterable[tuple[float, float, float]],
        loop: bool = False,
        path_mode: str = "Smooth",
        path_id: int | None = None,
    ) -> int:
        pid = self.next_path_id() if path_id is None else path_id
        pts_str = ";".join(format_vec3(x, y, z) for x, y, z in points) + ";"
        sec = self.root.get_or_create_child("PATHS")
        sec.children.append(
            ConfigNode("PATH", values=[
                ("id", str(pid)),
                ("name", name),
                ("loop", "True" if loop else "False"),
                ("points", pts_str),
                ("pathMode", path_mode),
            ])
        )
        return pid

    def add_global_value(self, name: str, description: str = "", initial: int = 0, gv_id: int | None = None) -> int:
        gid = self.next_global_value_id() if gv_id is None else gv_id
        sec = self.root.get_or_create_child("GlobalValues")
        sec.children.append(ConfigNode("gv", values=[("data", f"{gid};{name};{description};{initial};")]))
        return gid

    def add_conditional(self, comps: list[ConfigNode], root_comp_id: int, cond_id: int | None = None) -> int:
        cid = self.next_conditional_id() if cond_id is None else cond_id
        sec = self.root.get_or_create_child("Conditionals")
        sec.children.append(
            ConfigNode(
                "CONDITIONAL",
                values=[("id", str(cid)), ("outputNodePos", "(250, 0, 0)"), ("root", str(root_comp_id))],
                children=comps,
            )
        )
        return cid

    def add_proximity_trigger(
        self,
        name: str,
        waypoint_ref: int | str,
        radius: float,
        targets: list[ConfigNode],
        trigger_mode: str = "Player",
        unit_id: int | None = None,
        proxy_mode: str = "OnEnter",
        spherical: bool = False,
        enabled: bool = True,
        trig_id: int | None = None,
    ) -> int:
        tid = self.next_trigger_id() if trig_id is None else trig_id
        vals = [
            ("id", str(tid)),
            ("enabled", "True" if enabled else "False"),
            ("triggerType", "Proximity"),
            ("waypoint", str(waypoint_ref)),
            ("radius", str(radius)),
            ("sphericalRadius", "True" if spherical else "False"),
            ("triggerMode", trigger_mode),
        ]
        if trigger_mode == "Unit" and unit_id is not None:
            vals.append(("unit", str(unit_id)))
        vals.extend([("proxyMode", proxy_mode), ("eventName", name)])
        ev = ConfigNode("EventInfo", values=[("eventName", "")], children=targets)
        sec = self.root.get_or_create_child("TRIGGER_EVENTS")
        sec.children.append(ConfigNode("TriggerEvent", values=vals, children=[ev]))
        return tid

    def add_conditional_trigger(
        self,
        name: str,
        conditional_id: int,
        targets: list[ConfigNode],
        enabled: bool = True,
        trig_id: int | None = None,
    ) -> int:
        tid = self.next_trigger_id() if trig_id is None else trig_id
        ev = ConfigNode("EventInfo", values=[("eventName", "")], children=targets)
        sec = self.root.get_or_create_child("TRIGGER_EVENTS")
        sec.children.append(
            ConfigNode(
                "TriggerEvent",
                values=[
                    ("id", str(tid)),
                    ("enabled", "True" if enabled else "False"),
                    ("triggerType", "Conditional"),
                    ("conditional", str(conditional_id)),
                    ("eventName", name),
                ],
                children=[ev],
            )
        )
        return tid

    def add_unit_to_group(self, team: str, group_name: str, group_type: int, unit_instance_id: int) -> None:
        """Assign unit_instance_id to UNITGROUPS AND update its UnitFields.unitGroup."""
        if group_name not in NATO_GROUPS:
            raise ValueError(f"Invalid NATO group name: {group_name!r}")
        if group_type not in (0, 1, 2):
            raise ValueError("group_type must be 0 (Ground), 1 (Sea), or 2 (Air)")
        team_upper = "ALLIED" if team.lower() in ("allied", "a") else "ENEMY"
        team_title = "Allied" if team_upper == "ALLIED" else "Enemy"
        ugs = self.root.get_or_create_child("UNITGROUPS")
        t_node = ugs.get_or_create_child(team_upper)
        existing = t_node.get(group_name)
        uid_s = str(unit_instance_id)
        if existing:
            parts = [x for x in existing.split(";") if x]
            if uid_s not in parts[1:]:
                parts.append(uid_s)
            t_node.set(group_name, ";".join(parts) + ";")
        else:
            t_node.set(group_name, f"{group_type};{uid_s};")
            settings = t_node.get_or_create_child(f"{group_name}_SETTINGS")
            if settings.get("syncAltSpawns") is None:
                settings.set("syncAltSpawns", "False")
        # Sync UnitFields.unitGroup
        units = self.root.child("UNITS")
        if units:
            for u in units.find_children("UnitSpawner"):
                if u.get("unitInstanceID") == uid_s:
                    uf = u.get_or_create_child("UnitFields")
                    uf.set("unitGroup", f"{team_title}:{group_name}")
                    break

    # --- Inspection ---
    def summary(self) -> str:
        r = self.root
        if r.name != "CustomScenario":
            return f"Root node: {r.name} ({len(r.values)} keys, {len(r.children)} children)"
        lines = [
            f"Scenario: {r.get('scenarioName', '')} (ID={r.get('scenarioID', '')})",
            f"Map: {r.get('mapID', '')} | Vehicle: {r.get('vehicle', '')} | Version: {r.get('gameVersion', '?')} | MP: {r.get('multiplayer', 'False')}",
            f"Env: {r.get('envName', '')} | Weather: {r.get('defaultWeather', '')} | Budget: {r.get('baseBudget', '')} / B={r.get('baseBudgetB', '-')}",
        ]
        # Units
        units = r.child("UNITS")
        u_ctr = collections.Counter()
        spawns = []
        if units:
            for u in units.find_children("UnitSpawner"):
                uid = u.get("unitID", "?")
                u_ctr[uid] += 1
                if uid in PLAYER_UNIT_IDS:
                    uf = u.child("UnitFields")
                    veh = uf.get("vehicle", r.get("vehicle", "")) if uf else ""
                    spawns.append(f"#{u.get('unitInstanceID')} {uid}({veh}) '{u.get('unitName')}' @ {u.get('globalPosition')}")
        lines.append(f"\nUnits: {sum(u_ctr.values())} total (next ID: {self.next_unit_id()})")
        for s in spawns[:10]:
            lines.append(f"  Spawn: {s}")
        if len(spawns) > 10:
            lines.append(f"  ... and {len(spawns) - 10} more player/MP spawns")
        lines.append("  Top unitIDs: " + ", ".join(f"{k}={v}" for k, v in u_ctr.most_common(12)))

        # Waypoints
        wpts = r.child("WAYPOINTS")
        if wpts:
            wlist = wpts.find_children("WAYPOINT")
            lines.append(f"\nWaypoints: {len(wlist)} (next ID: {self.next_waypoint_id()}, bullseye={wpts.get('bullseyeID')}, bullseyeB={wpts.get('bullseyeID_B')})")
            for w in wlist[:15]:
                lines.append(f"  [{w.get('id')}] {w.get('name')} @ {w.get('globalPoint')}")
            if len(wlist) > 15:
                lines.append(f"  ... +{len(wlist) - 15} more")

        # Paths
        paths = r.child("PATHS")
        if paths:
            plist = paths.find_children("PATH")
            lines.append(f"\nPaths: {len(plist)} (next ID: {self.next_path_id()})")
            for pa in plist[:12]:
                npts = len([x for x in pa.get("points", "").split(";") if x.strip()])
                lines.append(f"  [{pa.get('id')}] {pa.get('name')} ({npts} pts, mode={pa.get('pathMode')}, loop={pa.get('loop')})")
            if len(plist) > 12:
                lines.append(f"  ... +{len(plist) - 12} more")

        # Unit groups
        ugs = r.child("UNITGROUPS")
        if ugs:
            lines.append("\nUnit Groups:")
            gtypes = {"0": "Ground", "1": "Sea", "2": "Air"}
            for team in ugs.children:
                items = []
                for k, v in team.values:
                    parts = [x for x in v.split(";") if x]
                    gt = gtypes.get(parts[0], parts[0]) if parts else "?"
                    items.append(f"{k}({gt}:{len(parts)-1})")
                lines.append(f"  {team.name}: {', '.join(items) if items else '(none)'}")

        # Logic counts
        counts = [
            ("Triggers", "TRIGGER_EVENTS", "TriggerEvent", self.next_trigger_id()),
            ("Conditionals", "Conditionals", "CONDITIONAL", self.next_conditional_id()),
            ("ConditionalActions", "ConditionalActions", "ConditionalAction", self.next_conditional_action_id()),
            ("EventSequences", "EventSequences", "SEQUENCE", self.next_sequence_id()),
            ("TimedEventGroups", "TimedEventGroups", "TimedEventGroup", self.next_timed_group_id()),
            ("RandomEvents", "RandomEvents", "RANDOM_EVENT", self.next_random_event_id()),
            ("GlobalValues", "GlobalValues", "gv", self.next_global_value_id()),
            ("StaticObjects", "StaticObjects", "StaticObject", self.next_static_object_id()),
        ]
        lines.append("\nLogic & Objects:")
        for label, sec, ch, nxt in counts:
            sn = r.child(sec)
            cnt = len(sn.find_children(ch)) if sn else 0
            lines.append(f"  {label:20s}: {cnt:4d} (next ID: {nxt})")

        # Objectives
        for osec in ("OBJECTIVES", "OBJECTIVES_OPFOR"):
            on = r.child(osec)
            if on and on.children:
                olist = on.find_children("Objective")
                lines.append(f"\n{osec} ({len(olist)}, next global ID: {self.next_objective_id()}):")
                for o in olist[:15]:
                    lines.append(f"  [{o.get('objectiveID')}] ({o.get('objectiveType')}, {o.get('startMode')}, req={o.get('required')}) {o.get('objectiveName')}")
                if len(olist) > 15:
                    lines.append(f"  ... +{len(olist) - 15} more")

        return "\n".join(lines)

    # --- Structural & Referential Validation ---
    def validate(self) -> tuple[list[str], list[str]]:
        """Validate structure, ID uniqueness, cross-references, and silent VTOL VR traps.

        Returns (errors, warnings).
        """
        errors: list[str] = []
        warnings: list[str] = []
        r = self.root
        if self.has_crlf:
            errors.append("File contains CR/CRLF (\\r\\n) line endings; VTOL VR requires pure LF (\\n) or values like campaignID/vehicle break on load")
        if r.name != "CustomScenario":
            return errors, warnings
        if r.get("addNewEquips") not in ("Add", "Omit"):
            warnings.append("CustomScenario missing 'addNewEquips' (set 'Add' by default or 'Omit') — VTOL VR 1.13+ forces ScenarioInfoWindow open on load when Undefined")

        # Collect ID registries & detect duplicates
        def collect_ids(sec_name: str, child_name: str, key: str = "id") -> set[str]:
            seen: set[str] = set()
            sec = r.child(sec_name)
            if sec:
                for c in sec.find_children(child_name):
                    v = c.get(key)
                    if v is None:
                        errors.append(f"{sec_name}.{child_name} missing '{key}'")
                    elif v in seen:
                        errors.append(f"Duplicate {sec_name}.{child_name} {key}={v}")
                    else:
                        seen.add(v)
            return seen

        unit_ids = collect_ids("UNITS", "UnitSpawner", "unitInstanceID")
        unit_types: dict[str, str] = {}
        unit_declared_groups: dict[str, str] = {}
        units_sec = r.child("UNITS")
        if units_sec:
            for u in units_sec.find_children("UnitSpawner"):
                uid = u.get("unitInstanceID", "")
                unit_types[uid] = u.get("unitID", "")
                uf = u.child("UnitFields")
                if uf:
                    ug = uf.get("unitGroup")
                    if ug and ug != "null":
                        unit_declared_groups[uid] = ug

        wpt_ids = collect_ids("WAYPOINTS", "WAYPOINT", "id")
        path_ids = collect_ids("PATHS", "PATH", "id")
        trig_ids = collect_ids("TRIGGER_EVENTS", "TriggerEvent", "id")
        cond_ids = collect_ids("Conditionals", "CONDITIONAL", "id")
        ca_ids = collect_ids("ConditionalActions", "ConditionalAction", "id")
        seq_ids = collect_ids("EventSequences", "SEQUENCE", "id")
        teg_ids = collect_ids("TimedEventGroups", "TimedEventGroup", "groupID")
        re_ids = collect_ids("RandomEvents", "RANDOM_EVENT", "id")
        so_ids = collect_ids("StaticObjects", "StaticObject", "id")

        # Objectives share global namespace across OBJECTIVES & OBJECTIVES_OPFOR
        obj_ids: set[str] = set()
        for osec in ("OBJECTIVES", "OBJECTIVES_OPFOR"):
            sn = r.child(osec)
            if sn:
                for o in sn.find_children("Objective"):
                    oid = o.get("objectiveID")
                    if oid is None:
                        errors.append(f"{osec}.Objective missing objectiveID")
                    elif oid in obj_ids:
                        errors.append(f"Duplicate Objective objectiveID={oid} (must be unique across OBJECTIVES and OBJECTIVES_OPFOR)")
                    else:
                        obj_ids.add(oid)

        # GlobalValues
        gv_ids: set[str] = set()
        gvs = r.child("GlobalValues")
        if gvs:
            for g in gvs.find_children("gv"):
                first = g.get("data", "").split(";", 1)[0]
                if not first.lstrip("-").isdigit():
                    errors.append(f"Malformed GlobalValues.gv data={g.get('data')!r}")
                elif first in gv_ids:
                    errors.append(f"Duplicate GlobalValues id={first}")
                else:
                    gv_ids.add(first)

        # Check UNITGROUPS <-> UnitFields.unitGroup sync
        ug_members: dict[str, str] = {}
        ugs = r.child("UNITGROUPS")
        if ugs:
            for team_node in ugs.children:
                team_title = "Allied" if team_node.name == "ALLIED" else ("Enemy" if team_node.name == "ENEMY" else team_node.name)
                for gname, val in team_node.values:
                    if gname not in NATO_GROUPS:
                        warnings.append(f"Non-standard UNITGROUPS name {team_node.name}.{gname}")
                    parts = [x for x in val.split(";") if x]
                    if not parts or parts[0] not in ("0", "1", "2"):
                        errors.append(f"UNITGROUPS.{team_node.name}.{gname} missing valid type prefix (0/1/2): {val!r}")
                        continue
                    for uid in parts[1:]:
                        if uid not in unit_ids:
                            warnings.append(f"UNITGROUPS.{team_node.name}.{gname} references missing unit {uid}")
                        ug_members[uid] = f"{team_title}:{gname}"
        for uid, decl in unit_declared_groups.items():
            if ug_members.get(uid) != decl:
                warnings.append(f"Unit {uid} has UnitFields.unitGroup={decl} but UNITGROUPS has {ug_members.get(uid)}")

        # Check Conditionals (top-level and inline inside ConditionalActions)
        def check_conditional_node(cnode: ConfigNode, label: str) -> None:
            comp_ids: set[str] = set()
            for comp in cnode.find_children("COMP"):
                cid = comp.get("id", "")
                comp_ids.add(cid)
                ctype = comp.get("type", "")
                cmp_op = comp.get("comparison")
                if ctype in ("SCCGlobalValue", "SCCMPTeamStats") and cmp_op:
                    if cmp_op not in ("Equals", "Greater_Than", "Less_Than"):
                        errors.append(f"{label} COMP[{cid}] ({ctype}) invalid comparison={cmp_op!r} (use Equals/Greater_Than/Less_Than)")
                if ctype == "SCCGlobalValueCompare" and cmp_op:
                    if cmp_op not in ("Equals", "NotEquals", "Greater", "Greater_Or_Equal", "Less", "Less_Or_Equal"):
                        errors.append(f"{label} COMP[{cid}] (SCCGlobalValueCompare) invalid comparison={cmp_op!r}")
                if ctype == "SCCGlobalValue":
                    gv = comp.get("gv")
                    if gv is not None and gv not in gv_ids:
                        warnings.append(f"{label} COMP[{cid}] references missing GlobalValue {gv}")
                if ctype == "SCCGlobalValueCompare":
                    for k in ("gvA", "gvB"):
                        gv = comp.get(k)
                        if gv is not None and gv not in gv_ids:
                            warnings.append(f"{label} COMP[{cid}] references missing GlobalValue {k}={gv}")
                if ctype == "SCCUnit":
                    uid = comp.get("unit")
                    mn = comp.get("methodName", "")
                    if uid and uid in unit_types:
                        is_player = unit_types[uid] in PLAYER_UNIT_IDS
                        if is_player and mn in AI_ONLY_SC_METHODS:
                            errors.append(f"{label} COMP[{cid}] uses AI method '{mn}' on player unit {uid} ({unit_types[uid]})")
                        elif (not is_player) and mn in PLAYER_ONLY_SCC_METHODS:
                            errors.append(f"{label} COMP[{cid}] uses Player method '{mn}' on AI unit {uid} ({unit_types[uid]})")
            root_id = cnode.get("root")
            if root_id and root_id != "-1" and comp_ids and root_id not in comp_ids:
                warnings.append(f"{label} root={root_id} not in COMP ids {sorted(comp_ids)}")

        conds_sec = r.child("Conditionals")
        if conds_sec:
            for c in conds_sec.find_children("CONDITIONAL"):
                check_conditional_node(c, f"CONDITIONAL[{c.get('id')}]")

        # Check Triggers
        trigs_sec = r.child("TRIGGER_EVENTS")
        if trigs_sec:
            for t in trigs_sec.find_children("TriggerEvent"):
                tid = t.get("id")
                ttype = t.get("triggerType")
                if ttype == "Conditional":
                    cid = t.get("conditional")
                    if cid and cid != "null" and cid not in cond_ids:
                        warnings.append(f"TriggerEvent[{tid}] references missing CONDITIONAL {cid}")
                elif ttype == "Proximity":
                    wp = t.get("waypoint", "")
                    if wp.startswith("unit:"):
                        if wp[5:] not in unit_ids:
                            warnings.append(f"TriggerEvent[{tid}] references missing unit waypoint {wp}")
                    elif wp and wp != "null" and wp not in wpt_ids:
                        warnings.append(f"TriggerEvent[{tid}] references missing waypoint {wp}")

        # Walk entire tree for EventTarget validation & inline Conditionals
        def walk_tree(node: ConfigNode, ctx: str) -> None:
            if node.name == "CONDITIONAL" and ctx != "Conditionals":
                check_conditional_node(node, f"{ctx}.CONDITIONAL")
            if node.name == "EventTarget":
                tt = node.get("targetType", "")
                tid = node.get("targetID", "")
                mn = node.get("methodName", "")
                if tt == "System":
                    expected = SYSTEM_TARGET_IDS.get(mn, "0")
                    if tid != expected:
                        errors.append(f"{ctx} System.{mn} has targetID={tid!r}, expected {expected!r}")
                elif tt == "UnitGroup":
                    if not (tid.isdigit() and ((100 <= int(tid) <= 125) or (200 <= int(tid) <= 225))):
                        errors.append(f"{ctx} UnitGroup.{mn} has invalid targetID={tid!r} (must be 100..125 or 200..225)")
                elif tt == "Unit" and tid not in unit_ids:
                    warnings.append(f"{ctx} Unit.{mn} references missing unit {tid}")
                elif tt == "Objective" and tid not in obj_ids:
                    warnings.append(f"{ctx} Objective.{mn} references missing objective {tid}")
                elif tt == "Trigger_Events" and tid not in trig_ids:
                    warnings.append(f"{ctx} Trigger_Events.{mn} references missing trigger {tid}")
                elif tt == "Timed_Events" and tid not in teg_ids:
                    warnings.append(f"{ctx} Timed_Events.{mn} references missing timed group {tid}")
                elif tt == "Event_Sequences" and tid not in seq_ids:
                    warnings.append(f"{ctx} Event_Sequences.{mn} references missing sequence {tid}")
                elif tt == "Static_Object" and tid not in so_ids:
                    warnings.append(f"{ctx} Static_Object.{mn} references missing static object {tid}")
                # Check key ParamInfo references
                for p in node.find_children("ParamInfo"):
                    pt = p.get("type", "")
                    pv = p.get("value", "")
                    if pt == "ConditionalActionReference" and pv and pv != "null" and pv not in ca_ids:
                        warnings.append(f"{ctx} {tt}.{mn} references missing ConditionalAction {pv}")
                    elif pt == "RandomEventReference" and pv and pv != "null" and pv not in re_ids:
                        warnings.append(f"{ctx} {tt}.{mn} references missing RandomEvent {pv}")
                    elif pt == "GlobalValue" and pv and pv != "-1" and pv not in gv_ids:
                        warnings.append(f"{ctx} {tt}.{mn} references missing GlobalValue {pv}")
                    elif pt == "FollowPath" and pv and pv != "null" and pv not in path_ids:
                        warnings.append(f"{ctx} {tt}.{mn} references missing PATH {pv}")
            for ch in node.children:
                walk_tree(ch, node.name if not ctx else f"{ctx}/{ch.name}")

        walk_tree(r, "")
        return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VTOL VR .vts/.vtsb/.vtc/.vtcb inspection, validation, and decode/encode tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Print structured summary of a mission/campaign file")
    p_ins.add_argument("file", type=pathlib.Path)

    p_val = sub.add_parser("validate", help="Validate syntax, IDs, references, and VTOL VR logic traps")
    p_val.add_argument("file", type=pathlib.Path)

    p_dec = sub.add_parser("decode", help="Decode Workshop +88 .vtsb/.vtcb/.vtmb/.pngb/.jpgb to local editable file")
    p_dec.add_argument("src", type=pathlib.Path)
    p_dec.add_argument("dst", type=pathlib.Path)

    p_enc = sub.add_parser("encode", help="Encode plaintext .vts/.vtc/.vtm to Workshop +88 format")
    p_enc.add_argument("src", type=pathlib.Path)
    p_enc.add_argument("dst", type=pathlib.Path)

    p_umap = sub.add_parser("unpack-map", help="Unpack a Workshop map folder (.vtmb/.pngb -> .vtm/.png) for CustomMaps")
    p_umap.add_argument("src_dir", type=pathlib.Path)
    p_umap.add_argument("dst_dir", type=pathlib.Path)

    args = parser.parse_args(argv)

    if args.cmd == "inspect":
        doc = VTSDocument.load(args.file)
        print(doc.summary())
        return 0

    if args.cmd == "validate":
        doc = VTSDocument.load(args.file)
        errors, warnings = doc.validate()
        print(f"File: {args.file} | Errors: {len(errors)} | Warnings: {len(warnings)}")
        for e in errors:
            print(f"  [ERROR] {e}")
        for w in warnings[:40]:
            print(f"  [WARN]  {w}")
        if len(warnings) > 40:
            print(f"  ... and {len(warnings) - 40} more warnings")
        return 1 if errors else 0

    if args.cmd == "decode":
        args.dst.parent.mkdir(parents=True, exist_ok=True)
        if args.src.suffix.lower() in (".pngb", ".jpgb"):
            data, was_packed = decode_vtol_binary(args.src.read_bytes())
            args.dst.write_bytes(data)
        else:
            text, was_packed = decode_vtol_bytes(args.src.read_bytes())
            args.dst.write_bytes(text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8"))
        print(f"Decoded {args.src} -> {args.dst} (was_packed={was_packed})")
        return 0

    if args.cmd == "encode":
        text = args.src.read_text(encoding="utf-8").replace("\r\n", "\n")
        args.dst.parent.mkdir(parents=True, exist_ok=True)
        args.dst.write_bytes(encode_vtol_bytes(text, packed=True))
        print(f"Encoded {args.src} -> {args.dst} (+88 byte shift)")
        return 0

    if args.cmd == "unpack-map":
        files = unpack_map_dir(args.src_dir, args.dst_dir)
        print(f"Unpacked map {args.src_dir} -> {args.dst_dir} ({len(files)} files: {', '.join(files)})")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
