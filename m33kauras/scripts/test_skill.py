"""Offline checks. Point --addon only at trusted installed addon code."""
import argparse
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

import api_diff
from wa import Codec, assemble, template, unpack, unpack_deflate, validate
from wa_packet import changes, check_identity, describe, numeric_tables, read_json, same

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
ADDON = None


def read(path):
    return path.read_text(encoding="utf-8-sig")


def example(name):
    return template(json.loads(read(ASSETS / "templates" / (name + ".json"))))


class Local(unittest.TestCase):
    def test_stack_label_width(self):
        for width in (240, 317):
            with self.subTest(width=width):
                def build(name):
                    spec = json.loads(read(ASSETS / "templates" / (name + ".json")))
                    return template(dict(spec, width=width))

                single = build("stacks")
                self.assertEqual(single["automaticWidth"], "Fixed")
                self.assertEqual((single["fixedWidth"], single["xOffset"]), (width, 0))
                labels = build("group")["children"][0]["children"]
                self.assertEqual([(d["fixedWidth"], d["xOffset"]) for d in labels],
                                 [(width / 2, -width / 4), (width / 2, width / 4)])

    def test_numeric_keys(self):
        packet = assemble(example("timer"), 120107, "mock", 90)
        packet["extra"] = {1: "numeric", "#1": "text", "##1": "escaped",
                           "1": "string", -5: True, 0.5: False, 0: {}, "name": "Ярость"}
        self.assertTrue(same(packet, numeric_tables(read_json(unpack(packet)))))
        self.assertFalse(same({1: True}, {1: 1}))
        with self.assertRaises(ValueError):
            read_json('{"uid":"first","uid":"second"}')
        with self.assertRaises(ValueError):
            numeric_tables({"#1": 1, "#1.0": 2})

    def test_links(self):
        for doc in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", read(doc)):
                if "://" not in link:
                    self.assertTrue((doc.parent / link.split("#")[0]).exists(), (doc, link))

    def test_lua_fields(self):
        lua = LuaRuntime()
        for path in ASSETS.glob("*.lua"):
            with self.subTest(path=path.name):
                code = read(path)
                if path.name.endswith("-init.lua"):
                    lua.compile("return function()\n" + code + "\nend")
                else:
                    self.assertTrue(callable(lua.execute("return " + code)))

    def test_widget_resize_and_reopen(self):
        lua = LuaRuntime()
        lua.execute(read(HERE / "widgets.lua"))
        for name in ("target-dot", "thrash-bar", "coverage", "paired-dots"):
            with self.subTest(name=name):
                lua.globals().exercise(name, read(ASSETS / (name + "-init.lua")))

    def test_native_widgets(self):
        lua = LuaRuntime()
        lua.execute(read(HERE / "widgets.lua"))
        lua.execute(read(HERE / "gameplay.lua"))
        for name in ("hidden-stacks", "external-defensives"):
            tree = example(name)
            for d in tree.get("children", [tree]):
                with self.subTest(name=d["id"]):
                    lua.globals().testWidget(lua.table_from(d, recursive=True))
        lua.globals().testCoverage(read(ASSETS / "coverage-init.lua"))

    def test_hidden_stack_settings(self):
        spec = json.loads(read(ASSETS / "templates/hidden-stacks.json"))
        for cap, ready in ((2, 1), (5, 3), (9, 8)):
            children = template(dict(spec, segments=cap, ready=ready, spell=192081))["children"]
            self.assertEqual(len(children), cap + 1)
            self.assertEqual(children[0]["fixedWidth"], spec["width"])
            for index, d in enumerate(children):
                self.assertEqual(d["authorOptions"][0], children[0]["authorOptions"][0])
                self.assertEqual(d["config"]["preview"], ready)
                self.assertEqual(d["authorOptions"][0]["max"], cap)
                self.assertIn(f"= 192081, {cap}, {ready}, {index}\n", d["actions"]["init"]["custom"])
        for invalid in (0, 6, 2.5, True, "2"):
            with self.assertRaises(ValueError):
                template(dict(spec, ready=invalid))

    def test_api_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for tag, guard in (("1", "Quantity"), ("2", "Scalar")):
                p = base / tag
                p.mkdir()
                (p / "Unit.lua").write_text(
                    '\t\t{\n\t\t\tName = "UnitPower",\n\t\t\tType = "Function",\n'
                    f'\t\t\tSecretReturnTags = {{ "{guard}" }},\n\t\t}},\n', encoding="utf-8")
            api_diff.run(base / "1", base / "2", "1", "2", base)
            self.assertIn("Scalar", read(base / "api-2.tsv"))
            self.assertIn("Quantity", read(base / "api-diff-2.tsv"))
            self.assertIn("guardian-rage.lua", read(base / "review-2.tsv"))
            with self.assertRaises(FileExistsError):
                api_diff.run(base / "1", base / "2", "1", "2", base)


class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ADDON:
            raise unittest.SkipTest("Supply --addon for TSU, import and template checks")
        cls.codec = Codec(ADDON)
        lua = cls.codec.lua
        lua.globals().inflate = unpack_deflate
        source = read(ADDON / "Transmission.lua")
        start = source.index("local compressedTablesCache =")
        end = source.index("function Private.DisplayToString(", start)
        lua.execute(b"""
            Private={} L={} configForLS={} time=os.time
            Enum={CompressionMethod={Deflate=1}}
            C_EncodingUtil={DecompressString=function(s) return inflate(s) end}
        """ + source[start:end].encode())

    def test_tsu(self):
        for test, asset in (("rage", "guardian-rage"), ("color", "guardian-rage-color")):
            lua = LuaRuntime()
            lua.execute(read(HERE / (test + ".lua")))
            lua.execute(read(ADDON / "TSUHelpers.lua"), "M33kAuras", lua.globals().Private)
            lua.globals().exercise(read(ASSETS / (asset + ".lua")))

    def test_templates_against_addon(self):
        for layout, version, count in (("group", 2000, 11), ("segments", 1421, 6),
                                       ("timer", 1421, 1), ("stacks", 1421, 1),
                                       ("hidden-stacks", 1421, 8), ("external-defensives", 1421, 1)):
            with self.subTest(layout=layout):
                tree = example(layout)
                text = self.codec.build(tree, 120200 if "m103" in self.codec.version else 120107)
                lua = self.codec.lua
                decoded = lua.globals().StringToTable(text.encode(), True)
                packet = self.codec.from_lua(decoded, lua.table())
                self.assertEqual(packet["v"], version)
                self.assertEqual(validate(packet, self.codec), count)
                self.assertEqual(packet, self.codec.decode(text))

    def test_editor_options(self):
        editor = ADDON.parent / "M33kAurasOptions" / "AuthorOptions.lua"
        if not editor.is_file():
            self.skipTest("M33kAurasOptions not installed")
        lua = LuaRuntime()
        types, main, ui = read(ADDON / "Types.lua"), read(ADDON / "M33kAuras.lua"), read(editor)
        lua.execute("""
local Private, tinsert = {}, table.insert
local function CopyTable(t)
    local copy = {}
    for k,v in pairs(t) do copy[k] = type(v)=="table" and CopyTable(v) or v end
    return copy
end
""" + types[types.index("Private.author_option_classes ="):types.index("Private.author_option_types =")]
            + main[main.index("local function customOptionIsValid("):main.index("local oldDataStub =")]
            + ui[ui.index("local function neq("):ui.index("local function name(")]
            + ui[ui.index("local function initReferences("):ui.index("local function valuesAreEqual(")]
            + """
function editorOptions(items)
    local merged = {}
    for _,d in ipairs(items) do
        local n = #d.authorOptions
        validateUserConfig(d, d.authorOptions, d.config)
        assert(n == #d.authorOptions)
        for _,option in ipairs(d.authorOptions) do assert(d.config[option.key] ~= nil) end
        mergeOptions(merged, d, d.authorOptions, d.config, {})
    end
    return merged
end
""")
        children = example("hidden-stacks")["children"]
        merged = lua.globals().editorOptions(lua.table_from(children, recursive=True))
        self.assertEqual(len(merged), 4)
        self.assertEqual(merged[1].key, "preview")
        self.assertEqual(set(merged[1].references), {child["id"] for child in children})
        external = lua.table_from([example("external-defensives")], recursive=True)
        self.assertEqual(len(lua.globals().editorOptions(external)), 6)

    def test_list_thumbnails(self):
        options = ADDON.parent / "M33kAurasOptions" / "RegionOptions"
        if not options.is_dir():
            self.skipTest("M33kAurasOptions not installed")
        lua = LuaRuntime()
        lua.execute(read(HERE / "thumbnails.lua"))
        packet = assemble(example("group"), 120107, self.codec.version, self.codec.internal)
        hidden = assemble(example("hidden-stacks"), 120200, self.codec.version, self.codec.internal)
        empty = example("external-defensives")
        for kind in ("Group", "Text", "Texture", "AuraBar", "Empty"):
            code = read(options / (kind + ".lua"))
            start = code.index("local function " + ("GetRotatedPoints" if kind == "Texture"
                                                    else "modifyThumbnail"))
            end = code.index("\nend", code.index("local function modifyThumbnail")) + 4
            callback = lua.execute(code[start:end] + "\nreturn modifyThumbnail")
            for d in [packet["d"], *packet["c"].values(), hidden["d"], *hidden["c"].values(), empty]:
                if d["regionType"] == kind.lower():
                    lua.globals().exercise(callback, lua.table_from(d, recursive=True))

    def test_segment_thresholds(self):
        source = read(ADDON / "BuffTrigger2.lua")
        helpers = source[source.index("local function IsGroupTrigger("):
                         source.index("local function HasMatchCount(")]
        scan = source[source.index("local function createScanFunc("):
                      source.index("local matchCombineFunctions =")]
        lua = LuaRuntime()
        create = lua.execute(helpers + scan + "\nreturn createScanFunc")
        segments = example("segments")["children"]
        for i, d in enumerate(segments, 1):
            trigger = d["triggers"]["#1"]["trigger"]
            check = create(lua.table_from(trigger, recursive=True))
            for stacks in (i - 1, i, i + 1):
                self.assertEqual(check(0, lua.table(stacks=stacks)), stacks >= i)

    def test_remove_child_and_reimport(self):
        tree = example("group")
        original = tree["children"][1]["children"]
        uids = [d["uid"] for d in original]
        del original[1]
        del tree["children"][0]["children"][0]
        for _ in range(2):
            packet = self.codec.decode(self.codec.build(tree, 120200))
            self.assertEqual(validate(packet, self.codec), 9)
            remaining = [d for d in packet["c"].values() if d["regionType"] == "texture"]
            self.assertEqual([d["uid"] for d in remaining], uids[:1] + uids[2:])
            for d, n in zip(remaining, [1, 3, 4, 5]):
                trigger = d["triggers"][1]["trigger"]
                self.assertEqual(trigger["stacks"], str(n))
                self.assertTrue(trigger["useStacks"])

    def test_six_regressions(self):
        for field, value in (("regionType", "bogus"), ("fixedWidth", -1),
                             ("customText", "function( ! broken"), ("tocversion", -1),
                             ("auraspellids", {}), ("untrigger", "function( ! broken")):
            with self.subTest(field=field):
                packet = assemble(example("stacks"), 120107, self.codec.version, self.codec.internal)
                region = packet["d"]
                entry = region["triggers"][1]
                if field == "auraspellids":
                    entry["trigger"][field] = value
                elif field == "untrigger":
                    entry["trigger"] = dict(type="custom", custom_type="event", custom_hide="custom",
                                            custom="function() return true end")
                    entry["untrigger"]["custom"] = value
                else:
                    region[field] = value
                    if field == "customText":
                        region["displayText"] = "%c"
                with self.assertRaisesRegex(ValueError, field):
                    self.codec.encode(packet, [])

    def test_custom_field_wrappers(self):
        packet = assemble(example("timer"), 120200, self.codec.version, self.codec.internal)
        trigger = dict(type="custom", custom_type="stateupdate",
                       custom="function() error('never call') end", customVariables='{ n="number" }')
        packet["d"]["triggers"][1]["trigger"] = trigger
        self.codec.encode(packet)
        trigger["customVariables"] = "{ n= }"
        with self.assertRaisesRegex(ValueError, "customVariables"):
            self.codec.encode(packet)
        trigger.update(custom_type="status", customOverlay2="function(!")
        with self.assertRaisesRegex(ValueError, "customOverlay2"):
            self.codec.encode(packet)

    def test_legacy_repack(self):
        for layout in ("timer", "segments", "group"):
            with self.subTest(layout=layout):
                packet = assemble(example(layout), 120105, "older", 89)
                del packet["isM33kAuras"]
                packet["wagoID"] = "untouched"
                packet["d"]["config"] = {"число": 3, 0: False, "#1": "text"}
                packet["d"]["load"] = {"use_class": True}
                if layout != "timer":
                    del packet["d"]["groupIcon"]
                edited = numeric_tables(read_json(unpack(packet)))
                notes = []
                rebuilt = self.codec.decode(self.codec.encode(edited, notes))
                self.assertTrue(notes)
                self.assertTrue(same(packet, rebuilt))
                self.assertEqual(list(changes(packet, rebuilt)), [])
                check_identity(packet, rebuilt)
                edited["d"]["uid"] = "other"
                with self.assertRaisesRegex(ValueError, "UID"):
                    check_identity(packet, edited)

    def test_nested_order_and_identity(self):
        packet = assemble(example("group"), 120107, self.codec.version, self.codec.internal)
        changed = copy.deepcopy(packet)
        c = changed["c"]
        c[2], c[3] = c[3], c[2]
        self.assertEqual([x[0] for x in changes(packet, changed)], ["packet.order"])
        with self.assertRaisesRegex(ValueError, "order"):
            check_identity(packet, changed)
        with self.assertRaisesRegex(ValueError, "Reordered"):
            validate(changed, self.codec)
        notes = []
        validate(changed, self.codec, notes)
        self.assertTrue(notes)
        del changed["d"]["controlledChildren"][3]
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            validate(changed, self.codec, [])

    def test_cli_edit(self):
        def cli(*args, expected=0):
            result = subprocess.run([sys.executable, "-X", "utf8", HERE / "wa.py", "--addon",
                                     ADDON, *args], capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, expected, result.stderr)
            return result.stdout + result.stderr

        with tempfile.TemporaryDirectory() as temp:
            source, data, out = [Path(temp) / name for name in ("in.txt", "a.json", "out.txt")]
            tree = example("group")
            source.write_text(self.codec.build(tree, 120107), encoding="ascii")
            cli("unpack", source, "--out", data)
            cli("diff", source, data)
            packet = read_json(read(data))
            packet["c"][1]["fontSize"] = 24
            data.write_text(json.dumps(packet), encoding="utf-8")
            cli("repack", data, "--original", source, "--out", out)
            cli("check", out)
            cli("diff", data, out)
            diff = cli("diff", source, out, expected=1)
            self.assertIn(".fontSize: 16 -> 24", diff)
            self.assertIn("1 change", diff)
            saved = read(out)
            packet["c"][1]["uid"] = "replacement"
            data.write_text(json.dumps(packet), encoding="utf-8")
            self.assertIn("UID", cli("repack", data, "--original", source, "--out", out, expected=2))
            self.assertEqual(read(out), saved)
            cli("repack", data, "--original", source, "--out", source, expected=2)
            self.assertEqual(tree["uid"], self.codec.decode(read(source))["d"]["uid"])

    def test_line_diff(self):
        lines = list(describe([("init", "a\nb\nc\n", "a\nB\nc\n")]))
        self.assertIn('-"b\\n"', lines)
        self.assertIn('+"B\\n"', lines)

    def test_bad_packet(self):
        good = assemble(example("group"), 120200, self.codec.version, self.codec.internal)
        for key, value in [("parent", "wrong"), ("uid", good["d"]["uid"]), ("groupIcon", 0)]:
            bad = copy.deepcopy(good)
            bad["c"][1][key] = value
            with self.assertRaises(ValueError):
                validate(bad, self.codec)
        good["v"] = 1421
        with self.assertRaises(ValueError):
            validate(good, self.codec)
        with self.assertRaises(ValueError):
            self.codec.decode("!WA:2!broken!")

    def test_never_run_imported_code(self):
        tree = example("timer")
        tree["actions"]["init"] = {"do_custom": True, "custom": "error('must not execute')"}
        self.codec.build(tree, 120200)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--addon", type=Path)
    ADDON = cli.parse_args().addon
    unittest.main(argv=[sys.argv[0]], verbosity=2)
