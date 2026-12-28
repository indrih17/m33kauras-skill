"""Static validation only. Never invoke a compiled field from an import."""
import re

from lupa.lua51 import LuaError

from wa_packet import number, regions, require, sequence

GROUPS = {"group", "dynamicgroup"}
ICONS = {"group": "groupIcon", "dynamicgroup": "groupIcon", "empty": "thumbnailIcon",
         "text": "displayText", "texture": "texture", "aurabar": "texture"}
CALLBACKS = ("customDuration", "customName", "customIcon", "customTexture", "customStacks",
             *(f"customOverlay{i}" for i in range(1, 8)))


def positive_integer(value):
    return type(value) is int and value > 0


def lua_field(codec, path, code, wrapper="return {}\n", *, required=False):
    require(isinstance(code, str) and (not required or code.strip()), f"{path}: missing Lua code")
    try:
        codec.lua.compile(wrapper.format(code).encode())
    except LuaError as error:
        raise ValueError(f"{path}: invalid Lua: {error}") from None


def check_fields(d, codec):
    name = d["id"]
    kind = d.get("regionType")
    require(kind in codec.region_types, f"{name}: unknown regionType {kind!r}")
    for key in ("internalVersion", "internalVersionM33kAuras"):
        if key == "internalVersion" or key in d:
            value = d.get(key)
            require(positive_integer(value) and value <= codec.internal, f"{name}: invalid {key}")
    toc = d.get("tocversion")
    require(positive_integer(toc) and 10000 <= toc <= 999999, f"{name}: invalid tocversion")
    for key in ("width", "height", "fixedWidth", "fontSize"):
        if key in d:
            require(number(d[key]) and d[key] > 0, f"{name}: invalid {key}")
    if d.get("customText"):
        lua_field(codec, f"{name}.customText", d["customText"])
    triggers = d.get("triggers")
    require(isinstance(triggers, dict) and 1 in triggers, f"{name}: missing triggers")
    entries = {i: t for i, t in triggers.items() if not isinstance(i, str)}
    for index, entry in enumerate(sequence(entries, f"{name}.triggers"), 1):
        path = f"{name}.triggers[{index}]"
        require(isinstance(entry, dict) and isinstance(entry.get("trigger"), dict),
                f"{path}: missing trigger")
        trigger = entry["trigger"]
        require(trigger.get("type"), f"{path}: missing trigger type")
        if trigger["type"] == "aura2" and trigger.get("useExactSpellId"):
            ids = sequence(trigger.get("auraspellids", {}), path + ".auraspellids")
            # The editor may leave a trailing empty input.
            ids = [v for v in ids if v != ""]
            require(ids and all(positive_integer(v) or
                                (isinstance(v, str) and re.fullmatch(r"[0-9]+", v) and int(v) > 0)
                                for v in ids), f"{path}: invalid or empty auraspellids")
        if trigger["type"] != "custom":
            continue
        lua_field(codec, path + ".trigger.custom", trigger.get("custom"), required=True)
        mode = trigger.get("custom_type")
        if mode == "stateupdate":
            if trigger.get("customVariables"):
                lua_field(codec, path + ".trigger.customVariables", trigger["customVariables"],
                          "return function() return \n{}\nend")
        else:
            for field in CALLBACKS:
                if trigger.get(field):
                    lua_field(codec, path + ".trigger." + field, trigger[field])
            untrigger = entry.get("untrigger", {})
            require(isinstance(untrigger, dict), f"{path}: invalid untrigger")
            if untrigger.get("custom") and (mode == "status" or trigger.get("custom_hide") == "custom"):
                lua_field(codec, path + ".untrigger.custom", untrigger["custom"])
    actions = d.get("actions", {})
    require(isinstance(actions, dict), f"{name}: invalid actions")
    for stage, action in actions.items():
        require(isinstance(action, dict), f"{name}.actions.{stage}: invalid action")
        for field in ("custom", "customOnLoad", "customOnUnload"):
            if action.get(field):
                lua_field(codec, f"{name}.actions.{stage}.{field}", action[field],
                          "return function()\n{}\nend")


def validate(packet, codec, warnings=None):
    """New builds require thumbnails. Existing addon defaults can be reported separately."""
    items = list(regions(packet).values())
    if warnings is None:
        require(packet.get("isM33kAuras") is True, "Missing M33kAuras marker")
    elif packet.get("isM33kAuras") is not True:
        warnings.append("No M33kAuras marker. Check compatibility in the target client.")
    by_id = {d["id"]: d for d in items}
    visited = {}

    def visit(d, parent=None):
        name = d["id"]
        require(name not in visited, "Cycle or duplicate reference: " + name)
        visited[name] = True
        check_fields(d, codec)
        kind = d["regionType"]
        children = sequence(d.get("controlledChildren", {}), name + ".controlledChildren")
        if packet["v"] == 1421:
            require(parent is None or kind not in GROUPS, "v1421 would flatten nested groups")
            flat = list(by_id)[1:] if parent is None else []
            require(not children or children == flat, "Bad flat order")
            children = flat
            require(d.get("parent", parent) == parent, "Bad flat parent")
        else:
            require(d.get("parent") == parent, "Bad parent: " + name)
        require(not children or kind in GROUPS, "Children on a non-group: " + name)
        if kind in GROUPS and not children:
            require(warnings is not None, "Empty group: " + name)
            warnings.append("Empty group: " + name)
        icon = ICONS.get(kind)
        if icon and not d.get(icon):
            problem = f"{name}: missing {icon}"
            require(warnings is not None and (icon not in d or d[icon] == ""), problem)
            warnings.append(problem)
        for child in children:
            require(child in by_id, "Unknown child: " + str(child))
            visit(by_id[child], name)

    visit(items[0])
    require(visited.keys() == by_id.keys(), "Unreachable child")
    if list(visited) != list(by_id):
        require(warnings is not None, "Reordered child")
        warnings.append("Storage order differs from group traversal. Both orders retained.")
    return len(items)
