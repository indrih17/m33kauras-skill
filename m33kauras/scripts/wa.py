"""Build, validate, edit and compare M33kAuras exports using trusted addon libraries."""
import argparse
import json
import re
import secrets
import string
import sys
import zlib
from pathlib import Path

from lupa.lua51 import LuaRuntime, LuaError, lua_type

from wa_packet import (changes, check_identity, describe, editable, number, numeric_tables,
                       read_json, regions, require, same)
from wa_validate import validate

LIMIT = 16 * 1024 * 1024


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
        self.region_types = {
            kind for file in (addon / "RegionTypes").glob("*.lua")
            for kind in re.findall(r'Private\.RegisterRegionType\(\s*"([^"]+)"',
                                   file.read_text(encoding="utf-8-sig"))
            if kind != "fallback"
        }
        require(self.region_types, "Cannot find registered addon region types")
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
        require(type(v) is bool or number(v), "Invalid scalar")
        return v

    def from_lua(self, v, seen):
        if lua_type(v) == "table":
            # Use Lua identity to reject shared or cyclic tables before expansion.
            require(not seen[v], "Cyclic or shared table")
            seen[v] = True
            data = {}
            for key, value in v.items():
                require(isinstance(key, bytes) or number(key), "Unsupported Lua table key")
                data[self.from_lua(key, seen)] = self.from_lua(value, seen)
            return data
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
        return self.encode(packet)

    def encode(self, packet, warnings=None):
        validate(packet, self, warnings)
        raw = self.serialize(self.to_lua(packet))
        require(len(raw) <= LIMIT, "Display too large")
        compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
        packed = compressor.compress(raw) + compressor.flush()
        result = "!WA:2!" + self.printable(packed).decode()
        restored = self.decode(result)
        require(same(restored, packet), "Round trip mismatch")
        return result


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


def template(spec):
    """Native regions for readable player buffs. Each child has its own trigger."""
    n, width, gap = spec.get("segments", 1), spec["width"], spec.get("gap", 0)
    require(1 <= n <= 40 and width > (n - 1) * gap and gap >= 0, "Invalid segment layout")
    require(type(spec["spell"]) is int and spec["spell"] > 0 and spec.get("height", 1) > 0,
            "Invalid spell or height")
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
                      automaticWidth="Fixed", fixedWidth=width if layout == "stacks" else width / 2,
                      justify="CENTER",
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


def read_packet(path, codec):
    data = path.read_text(encoding="utf-8-sig").strip()
    if data.startswith("!WA:"):
        return codec.decode(data)
    return numeric_tables(read_json(data))


def unpack(packet):
    regions(packet)
    text = json.dumps(editable(packet), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    require(same(numeric_tables(read_json(text)), packet), "JSON conversion changed the packet")
    return text + "\n"


def distinct(*paths):
    seen = []
    for path in paths:
        if path is not None:
            for prev in seen:
                require(path.resolve() != prev.resolve() and
                        not (path.exists() and prev.exists() and path.samefile(prev)),
                        "Use distinct input and output files")
            seen.append(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--addon", type=Path, required=True, help="Trusted M33kAuras folder with Libs")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "pack", "check", "unpack", "repack", "diff"):
        cmd = sub.add_parser(name)
        cmd.add_argument("input", type=Path)
        if name in ("build", "pack"):
            cmd.add_argument("--toc", required=True, type=int, help="Client interface number")
        if name not in ("check", "diff"):
            cmd.add_argument("--out", type=Path, required=True)
        if name == "build":
            cmd.add_argument("--spell", type=int)
            cmd.add_argument("--name")
            cmd.add_argument("--segments", type=int)
            cmd.add_argument("--save-tree", type=Path, help="Save editable JSON with stable UIDs")
        if name == "diff":
            cmd.add_argument("other", type=Path, help="Compare encoded strings or unpacked JSON")
        if name == "repack":
            cmd.add_argument("--original", type=Path, help="Require unchanged metadata, IDs and hierarchy")
    args = parser.parse_args()
    codec = Codec(args.addon)
    distinct(args.input, getattr(args, "out", None), getattr(args, "save_tree", None),
             getattr(args, "original", None))
    warnings = []
    if args.command in ("build", "pack"):
        tree = read_json(args.input.read_text(encoding="utf-8-sig"))
        if args.command == "build":
            tree.update({k: getattr(args, k) for k in ("spell", "name", "segments")
                         if getattr(args, k) is not None})
            tree = template(tree)
        encoded = codec.build(tree, args.toc)
        packet = codec.decode(encoded)
        if args.command == "build" and args.save_tree:
            args.save_tree.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        args.out.write_text(encoded, encoding="ascii")
    elif args.command == "unpack":
        packet = codec.decode(args.input.read_text(encoding="utf-8-sig").strip())
        args.out.write_text(unpack(packet), encoding="utf-8")
        print(f"Decoded v{packet['v']} | {len(regions(packet))} regions | not validated")
        return
    elif args.command == "repack":
        packet = numeric_tables(read_json(args.input.read_text(encoding="utf-8-sig")))
        if args.original:
            check_identity(read_packet(args.original, codec), packet)
        encoded = codec.encode(packet, warnings)
        args.out.write_text(encoded, encoding="ascii")
    else:
        packet = read_packet(args.input, codec)
        if args.command == "diff":
            diff = list(changes(packet, read_packet(args.other, codec)))
            for line in describe(diff):
                print(line)
            print("1 change" if len(diff) == 1 else f"{len(diff)} changes")
            return int(bool(diff))
        validate(packet, codec, warnings)
    for note in warnings:
        print("Warning:", note, file=sys.stderr)
    print(f"OK v{packet['v']} | {len(regions(packet))} regions | {packet['d']['id']}")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, TypeError, OSError, LuaError, zlib.error, RecursionError,
            OverflowError, AttributeError) as error:
        print(f"Cannot process display: {error}", file=sys.stderr)
        sys.exit(2)
