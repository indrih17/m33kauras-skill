"""Offline checks. Point --addon only at trusted installed addon code."""
import argparse
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

import api_diff
from wa import Codec, assemble, template, unpack_deflate, validate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
ADDON = None


def read(path):
    return path.read_text(encoding="utf-8-sig")


def example(name):
    return template(json.loads(read(ASSETS / "templates" / (name + ".json"))))


class Local(unittest.TestCase):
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
                                       ("timer", 1421, 1), ("stacks", 1421, 1)):
            with self.subTest(layout=layout):
                tree = example(layout)
                text = self.codec.build(tree, 120107)
                lua = self.codec.lua
                decoded = lua.globals().StringToTable(text.encode(), True)
                packet = self.codec.from_lua(decoded, lua.table())
                self.assertEqual(packet["v"], version)
                self.assertEqual(validate(packet, self.codec), count)
                self.assertEqual(packet, self.codec.decode(text))

    def test_list_thumbnails(self):
        options = ADDON.parent / "M33kAurasOptions" / "RegionOptions"
        if not options.is_dir():
            self.skipTest("M33kAurasOptions not installed")
        lua = LuaRuntime()
        lua.execute(read(HERE / "thumbnails.lua"))
        packet = assemble(example("group"), 120107, self.codec.version, self.codec.internal)
        empty = dict(regionType="empty", thumbnailIcon=134400)
        for kind in ("Group", "Text", "Texture", "AuraBar", "Empty"):
            code = read(options / (kind + ".lua"))
            start = code.index("local function " + ("GetRotatedPoints" if kind == "Texture"
                                                    else "modifyThumbnail"))
            end = code.index("\nend", code.index("local function modifyThumbnail")) + 4
            callback = lua.execute(code[start:end] + "\nreturn modifyThumbnail")
            for d in [packet["d"], *packet["c"].values(), empty]:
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
