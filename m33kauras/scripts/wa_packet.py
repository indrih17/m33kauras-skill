"""Lossless JSON for supported Lua tables and UID-based packet comparisons."""
import difflib
import json
import math
import re


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def read_json(text):
    return json.loads(text, object_pairs_hook=unique_pairs)


def numeric_tables(obj):
    """JSON array -> Lua sequence. #1 -> number, ##1 -> literal '#1'."""
    if isinstance(obj, list):
        return {i: numeric_tables(x) for i, x in enumerate(obj, 1)}
    if isinstance(obj, dict):
        result = {}
        for key, value in obj.items():
            if isinstance(key, str):
                if key.startswith("##"):
                    key = key[1:]
                elif re.fullmatch(r"#-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?", key):
                    key = json.loads(key[1:])
                    require(number(key), "Invalid numeric key")
            require(key not in result, f"Key collision: {key!r}")
            result[key] = numeric_tables(value)
        return result
    require(isinstance(obj, (str, bool)) or number(obj), "Invalid scalar, null or non-finite number")
    return obj


def json_key(key):
    if isinstance(key, str):
        return "#" + key if key.startswith("#") else key
    require(number(key), f"Unsupported Lua table key: {key!r}")
    return "#" + str(key)


def editable(value):
    if not isinstance(value, dict):
        return value
    if value and all(type(k) is int and 1 <= k <= len(value) for k in value):
        return [editable(value[i]) for i in range(1, len(value) + 1)]
    return {json_key(k): editable(v) for k, v in value.items()}


def same(left, right):
    """Lua booleans are distinct from 0/1, unlike Python's equality."""
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same(v, right[k]) for k, v in left.items())
    return (type(left) is type(right) or (number(left) and number(right))) and left == right


def sequence(table, label="array"):
    require(isinstance(table, dict) and set(table) == set(range(1, len(table) + 1)),
            f"Broken {label}")
    return [table[i] for i in range(1, len(table) + 1)]


def regions(packet):
    require(isinstance(packet, dict) and packet.get("m") == "d"
            and packet.get("v") in (1421, 2000), "Expected display packet v1421 or v2000")
    items = [packet.get("d")] + sequence(packet.get("c", {}), "c")
    require(all(isinstance(d, dict) for d in items), "Invalid display table")
    for key in ("id", "uid"):
        values = [d.get(key) for d in items]
        require(all(isinstance(v, str) and v.strip() for v in values)
                and len(set(values)) == len(items), "Missing or duplicate " + key)
    return {d["uid"]: d for d in items}


def header(packet):
    return {k: v for k, v in packet.items() if k not in ("d", "c")}


def check_identity(before, after):
    old, new = regions(before), regions(after)
    require(same(header(before), header(after)), "Packet metadata changed")
    require(list(old) == list(new), "Region UIDs or order changed")
    keys = ("id", "parent", "controlledChildren", "regionType", "tocversion",
            "internalVersion", "internalVersionM33kAuras")
    for uid, item in old.items():
        for key in keys:
            require(same(item.get(key), new[uid].get(key)), f"{item['id']}: changed {key}")


def field_changes(old, new, path):
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys(), key=json_key):
            part = f"[{key}]" if number(key) else "." + key if key.isidentifier() else f"[{key!r}]"
            yield from field_changes(old.get(key), new.get(key), path + part)
    elif not same(old, new):
        yield path, old, new


def changes(before, after):
    """Compare by UID so inserting a child doesn't renumber every later field."""
    old, new = regions(before), regions(after)
    yield from field_changes(header(before), header(after), "packet")
    if ("c" in before) != ("c" in after):
        yield "packet.hasChildrenTable", "c" in before, "c" in after
    if list(old) != list(new):
        yield "packet.order", list(old), list(new)
    for uid in dict.fromkeys([*old, *new]):
        item = old.get(uid) or new[uid]
        path = f"{item['id']} [{uid}]"
        if uid not in old or uid not in new:
            yield path, old.get(uid, {}).get("id"), new.get(uid, {}).get("id")
        else:
            yield from field_changes(old[uid], new[uid], path)


def describe(diff):
    def show(value):
        if value is None:
            return "<missing>"
        return json.dumps(editable(value), ensure_ascii=False, sort_keys=True)

    for path, old, new in diff:
        if isinstance(old, str) and isinstance(new, str) and ("\n" in old or "\n" in new):
            yield path
            # Keep line endings visible, including a change to the final newline.
            yield from difflib.unified_diff(
                [show(line) for line in old.splitlines(keepends=True)],
                [show(line) for line in new.splitlines(keepends=True)],
                fromfile="before", tofile="after", n=2, lineterm="")
        else:
            yield f"{path}: {show(old)} -> {show(new)}"
