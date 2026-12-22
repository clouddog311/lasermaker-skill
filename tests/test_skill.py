"""Synthetic records test structural checks. No actual projects or machine profiles."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "lasermaker" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from inspect_lcpx import Unsupported, compare, inspect
from place_art import export, fit


def fixture(modes=(2, 0), grouped=True):
    data = bytearray(struct.pack("<4sIII", b"PRJF", 11, 12, len(modes)))
    for i, mode in enumerate(modes):
        layer = bytearray(233)
        struct.pack_into("<II", layer, 0, i, mode)
        data += layer
    if grouped:
        data += struct.pack("<II", 1, 3) + bytes(44)
    data += struct.pack("<I", len(modes))
    for i in range(len(modes)):
        data += struct.pack("<III", 1, 0, i) + bytes(32) + struct.pack("<I", 2)
        data += struct.pack("<ffBffBIB", 0, 0, 0, 5, 9, 0, 2, 0)
    return bytes(data + bytes(38))


class Tests(unittest.TestCase):
    def test_rule_changes_with_job(self):
        measured = inspect(fixture())
        value = measured["layers"][0]["power"]
        self.assertEqual(
            compare(measured, {"processes": [{"power": value}, {"process": "切割"}]}),
            [],
        )
        self.assertEqual(
            compare(
                measured, {"processes": [{"power": value + 1}, {"process": "切割"}]}
            ),
            ["layer[1].power"],
        )
        self.assertEqual(compare(measured, {"one_group": True}), [])

    def test_unknown_requirements(self):
        for spec in (
            {},
            {"speed": 1},
            {"layer_count": True},
            {"processes": [{"speed": None}]},
        ):
            with self.assertRaises(ValueError):
                compare(inspect(fixture()), spec)

    def test_order_and_bounds(self):
        report = inspect(fixture((0, 2), False))
        self.assertFalse(report["cut_last"])
        self.assertFalse(report["one_group"])
        self.assertEqual(report["bounds_mm"], [5, 9])
        self.assertEqual(compare(report, {"bounds_mm": [9, 5]}), ["bounds_mm"])

    def test_unsupported(self):
        source = fixture()
        for sample in (source[:-3], source + bytes(2), b"invalid", fixture((99,))):
            with self.assertRaises(Unsupported):
                inspect(sample)

    def test_reader_never_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.lcpx"
            source = fixture()
            path.write_bytes(source)
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "inspect_lcpx.py"),
                    str(path),
                    "--expect",
                    str(SCRIPTS.parent / "assets" / "check.json"),
                ],
                check=False,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(path.read_bytes(), source)

    def test_artwork(self):
        job = json.loads(
            (SCRIPTS.parent / "assets" / "sailing.json").read_text(encoding="utf8")
        )
        paths = fit(job)
        self.assertEqual(len(paths), 7)
        self.assertEqual({x[0] for x in paths}, {"sail", "star"})
        x, y = zip(*(p for _, _, pts in paths for p in pts))
        self.assertEqual((max(x) - min(x), max(y) - min(y)), (68, 28))
        dxf = export(paths)
        self.assertEqual(dxf.count("\nPOLYLINE\n"), 7)
        self.assertIn("10\n18.0\n20\n28.0\n", dxf)
        self.assertTrue(dxf.endswith("0\nEOF\n"))

    def test_bad_shapes(self):
        item = {
            "layer": "A",
            "box_mm": [0, 0, 1, 2],
            "rings": [[[0, 0], [1, 1], [2, 0]]],
        }
        for job in (
            [item, item],
            [dict(item, layer="a\nb")],
            [dict(item, rings=[])],
            [dict(item, box_mm=[0, 0, 0, 1])],
            [dict(item, rings=[[[1, 1], [2, 2], [3, 3]]])],
        ):
            with self.assertRaises(ValueError):
                fit(job)


if __name__ == "__main__":
    unittest.main()
