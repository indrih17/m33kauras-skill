"""Build, pack and inspect M33kAuras displays. Only load trusted addon libraries."""
import argparse
import json
import math
import re
import secrets
import string
import zlib
from pathlib import Path

from lupa.lua51 import LuaRuntime, LuaError, lua_type

GROUPS = {"group", "dynamicgroup"}
LIMIT = 16 * 1024 * 1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def uid():
    return "".join(secrets.choice(string.ascii_letters + string.digits + "()") for _ in range(11))


def unpack_deflate(data):
    stream = zlib.decompressobj(-15)
    raw = stream.decompress(data, LIMIT + 1)
    require(len(raw) <= LIMIT and stream.eof and not stream.unused_data, "Invalid or oversized Deflate")
    return raw


class Codec:
    def __init__(self, addon):
        toc = (addon / "M33kAuras.toc").read_text(encoding="utf-8-sig")
        self.version = re.search(r"^## Version:\s*(\S+)", toc, re.M)[1]
        source = (addon / "M33kAuras.lua").read_text(encoding="utf-8-sig")
        self.internal = int(re.search(r"local internalVersion\s*=\s*(\d+)", source)[1])
        self.lua = LuaRuntime(encoding=None, unpack_returned_tuples=True, max_memory=128 * 1024**2)
        for name in ("LibSerialize", "LibDeflate"):
            path = addon / "Libs" / name / (name + ".lua")
            self.lua.globals()[name.encode()] = self.lua.execute(path.read_bytes())
        self.serialize = self.lua.eval(b"""function(t)
            return LibSerialize:SerializeEx({errorOnUnserializableType=true}, t)
        end""")
        self.printable = self.lua.eval(b"function(s) return LibDeflate:EncodeForPrint(s) end")
        self.binary = self.lua.eval(b"function(s) return LibDeflate:DecodeForPrint(s) end")
        self.deserialize = self.lua.eval(b"function(s) return LibSerialize:Deserialize(s) end")

    def to_lua(self, v):
        if isinstance(v, dict):
            return self.lua.table_from({self.to_lua(k): self.to_lua(x) for k, x in v.items()})
        if isinstance(v, str):
            return v.encode()
        require(type(v) in (bool, float, int) and math.isfinite(v), "Invalid scalar")
        return v

    def from_lua(self, v, seen):
        if lua_type(v) == "table":
            # Use Lua identity to reject shared or cyclic tables before expansion.
            require(not seen[v], "Cyclic or shared table")
            seen[v] = True
            return {self.from_lua(k, seen): self.from_lua(x, seen) for k, x in v.items()}
        return v.decode() if isinstance(v, bytes) else v

    def decode(self, text):
        require(len(text) <= LIMIT and re.fullmatch(r"!WA:2![a-zA-Z0-9()]+", text), "Expected !WA:2!")
        packed = self.binary(text[6:].encode())
        require(packed and self.printable(packed) == text[6:].encode(), "Noncanonical encoding")
        result = self.deserialize(unpack_deflate(packed))
        require(isinstance(result, tuple) and len(result) == 2 and result[0], "Invalid serialization")
        return self.from_lua(result[1], self.lua.table())

    def build(self, tree, toc):
        packet = assemble(tree, toc, self.version, self.internal)
        validate(packet, self)
        raw = self.serialize(self.to_lua(packet))
        require(len(raw) <= LIMIT, "Display too large")
        compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
        packed = compressor.compress(raw) + compressor.flush()
        result = "!WA:2!" + self.printable(packed).decode()
        restored = self.decode(result)
        require(restored == packet, "Round trip mismatch")
        validate(restored, self)
        return result


def numeric_tables(obj):
    """JSON arrays become 1-based tables. #1 etc. allow mixed trigger tables."""
    if isinstance(obj, list):
        return {i: numeric_tables(x) for i, x in enumerate(obj, 1)}
    if isinstance(obj, dict):
        return {int(k[1:]) if re.fullmatch(r"#\d+", k) else k: numeric_tables(x)
                for k, x in obj.items()}
    return obj


def assemble(tree, toc, version, internal):
    items = []

    def visit(node, parent=None):
        d = dict(node)
        children = d.pop("children", [])
        require(isinstance(children, list), "children must be an array")
        require("parent" not in d and "controlledChildren" not in d, "Use children for hierarchy")
        d.setdefault("uid", uid())
        d.setdefault("internalVersion", internal)
        d.setdefault("internalVersionM33kAuras", internal)
        d["tocversion"] = toc
        if parent:
            d["parent"] = parent
        items.append(d)
        if children:
            d["controlledChildren"] = [c["id"] for c in children]
            for child in children:
                visit(child, d["id"])

    visit(tree)
    nested = any(d.get("controlledChildren") for d in items[1:])
    if not nested:
        for d in items:
            d.pop("parent", None)
            d.pop("controlledChildren", None)
    packet = dict(m="d", d=items[0], v=2000 if nested else 1421, s=version, isM33kAuras=True)
    if len(items) > 1:
        packet["c"] = items[1:]
    return numeric_tables(packet)


def sequence(t):
    require(isinstance(t, dict) and set(t) == set(range(1, len(t) + 1)), "Broken array")
    return [t[i] for i in range(1, len(t) + 1)]


def validate(packet, codec):
    require(packet.get("m") == "d" and packet.get("isM33kAuras") is True
            and packet.get("v") in (1421, 2000), "Unsupported M33kAuras display")
    items = [packet["d"]] + sequence(packet.get("c", {}))
    for k in ("id", "uid"):
        values = [d.get(k) for d in items]
        require(all(isinstance(x, str) and x.strip() for x in values)
                and len(set(values)) == len(items), "Missing or duplicate " + k)
    by_id = {d["id"]: d for d in items}
    order = []

    def visit(d, parent=None):
        name, kind = d["id"], d["regionType"]
        require(name not in order, "Cycle or duplicate reference: " + name)
        order.append(name)
        require(0 < d["internalVersion"] <= codec.internal, "Unsupported internalVersion: " + name)
        require(isinstance(d.get("triggers"), dict) and 1 in d["triggers"], "Missing trigger: " + name)
        children = sequence(d.get("controlledChildren", {}))
        if packet["v"] == 1421:
            require(parent is None or kind not in GROUPS, "v1421 would flatten nested groups")
            flat = list(by_id)[1:] if parent is None else []
            require(not children or children == flat, "Bad flat order")
            children = flat
            require(d.get("parent", parent) == parent, "Bad flat parent")
        else:
            require(d.get("parent") == parent, "Bad parent: " + name)
        require(bool(children) == (kind in GROUPS), "Wrong group structure: " + name)
        icon = {"group": "groupIcon", "dynamicgroup": "groupIcon", "empty": "thumbnailIcon",
                "text": "displayText", "texture": "texture", "aurabar": "texture"}.get(kind)
        if icon:
            require(d.get(icon), "Missing " + icon + ": " + name)
        for key, entry in d["triggers"].items():
            if isinstance(key, int):
                trigger = entry["trigger"]
                require(trigger.get("type"), "Missing trigger type: " + name)
                if trigger["type"] == "custom":
                    codec.lua.compile(("return " + trigger["custom"]).encode())
        for action in d.get("actions", {}).values():
            for field in ("custom", "customOnLoad", "customOnUnload"):
                if action.get(field):
                    codec.lua.compile(("return function()\n" + action[field] + "\nend").encode())
        for child in children:
            require(child in by_id, "Unknown child: " + str(child))
            visit(by_id[child], name)

    visit(items[0])
    require(order == list(by_id), "Unreachable or reordered child")
    return len(items)


def template(spec):
    """Native regions for readable player buffs. Each child has its own trigger."""
    n, width, gap = spec.get("segments", 1), spec["width"], spec.get("gap", 0)
    require(1 <= n <= 40 and width > (n - 1) * gap and gap >= 0, "Invalid segment layout")
    require(spec["spell"] > 0 and spec.get("height", 1) > 0, "Invalid spell or height")
    require(spec["name"].strip() and spec.get("fontSize", 1) > 0, "Invalid name or font size")
    for key in ("color", "textColor"):
        if key in spec:
            rgba = spec[key]
            require(len(rgba) == 4 and all(0 <= c <= 1 for c in rgba) and rgba[3] > 0,
                    "Expected visible RGBA color: " + key)
    layout = spec["template"]
    require(layout in ("group", "segments", "stacks", "timer"), "Unknown template")
    prefix = spec["name"]

    def region(kind, title, x=0, y=0, threshold=None, **fields):
        trigger = dict(type="aura2", event="Health", unit="player", debuffType="HELPFUL",
                       useExactSpellId=True, auraspellids=[str(spec["spell"])], matchesShowOn="showOnActive")
        if threshold:
            trigger.update(useStacks=True, stacksOperator=">=", stacks=str(threshold))
        return dict(uid=uid(), id=prefix + " · " + title, regionType=kind, xOffset=x, yOffset=y,
                    selfPoint="CENTER", anchorPoint="CENTER", anchorFrameType="SCREEN",
                    frameStrata=1, alpha=1, information={}, conditions=[], subRegions=[],
                    authorOptions=[], config={}, load=spec.get("load", {}),
                    animation={k: {"type": "none"} for k in ("start", "main", "finish")},
                    actions=dict(init={}, start={}, finish={}),
                    triggers={"#1": dict(trigger=trigger, untrigger={}), "disjunctive": "all",
                              "activeTriggerMode": -10}, **fields)

    def group(title, children, y=0):
        return region("group", title, y=y, groupIcon=spec["icon"], scale=1, children=children)

    def label(title, text, x=0):
        return region("text", title, x=x, displayText=text, font="Friz Quadrata TT",
                      fontSize=spec["fontSize"], color=spec["textColor"], outline="OUTLINE",
                      automaticWidth="Fixed", fixedWidth=width / 2, justify="CENTER",
                      wordWrap="Elide", customTextUpdate="event")

    def timer(y=0):
        return region("aurabar", "Время", y=y, width=width, height=spec["height"],
                      progressSource=[-1, ""], texture="Blizzard", textureSource="LSM",
                      orientation="HORIZONTAL", barColor=spec["color"], backgroundColor=[0, 0, 0, .6])

    if layout == "timer":
        return timer()
    if layout == "stacks":
        return label("Стаки", "%s")
    w = (width - (n - 1) * gap) / n
    row = group("Сегменты", [
        region("texture", str(i), x=(i - (n + 1) / 2) * (w + gap), threshold=i,
               width=w, height=spec["height"], texture=r"Interface\Buttons\WHITE8X8",
               blendMode="BLEND", color=spec["color"]) for i in range(1, n + 1)])
    if layout == "segments":
        return row
    labels = group("Подписи", [label("Стаки", "%s", -width / 4), label("Осталось", "%p", width / 4)],
                   (spec["fontSize"] + spec["height"]) / 2 + gap)
    return group("Группа", [labels, row, timer(-spec["height"] - gap)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--addon", type=Path, required=True, help="Trusted M33kAuras folder with Libs")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "pack", "check"):
        cmd = sub.add_parser(name)
        cmd.add_argument("input", type=Path)
        if name != "check":
            cmd.add_argument("--toc", required=True, type=int, help="Client interface number")
            cmd.add_argument("--out", type=Path, required=True)
        if name == "build":
            cmd.add_argument("--spell", type=int)
            cmd.add_argument("--name")
            cmd.add_argument("--segments", type=int)
            cmd.add_argument("--save-tree", type=Path, help="Save editable JSON with stable UIDs")
    args = parser.parse_args()
    codec = Codec(args.addon)
    data = args.input.read_text(encoding="utf-8-sig")
    if args.command == "check":
        packet = codec.decode(data.strip())
    else:
        require(args.out.resolve() != args.input.resolve(), "Use a separate output file")
        tree = json.loads(data)
        if args.command == "build":
            tree.update({k: getattr(args, k) for k in ("spell", "name", "segments")
                         if getattr(args, k) is not None})
            tree = template(tree)
        encoded = codec.build(tree, args.toc)
        packet = codec.decode(encoded)
        if args.command == "build" and args.save_tree:
            require(args.save_tree.resolve() not in (args.input.resolve(), args.out.resolve()), "Use distinct paths")
            args.save_tree.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        args.out.write_text(encoded, encoding="ascii")
    print(f"OK v{packet['v']} | {validate(packet, codec)} regions | {packet['d']['id']}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, LuaError, zlib.error) as error:
        raise SystemExit(f"Cannot process display: {error}") from None
