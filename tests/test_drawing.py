import json
import unittest
from xml.etree import ElementTree as ET

from test_skill import ROOT, SCRIPTS, fixture

# test_skill adds the bundled scripts directory to sys.path.

from arrange import arrange
from draw import build
from inspect_lcpx import inspect
from native_draft import compose
from place_art import export


def read(name):
    return json.loads(
        (SCRIPTS.parent / "assets" / (name + ".json")).read_text(encoding="utf8")
    )


class DrawingTests(unittest.TestCase):
    def test_examples(self):
        for name, bounds in (
            ("bookmark", [30, 116]),
            ("tag", [52, 52]),
            ("divider", [100, 86]),
            ("lantern", [76, 96]),
        ):
            with self.subTest(name=name):
                paths, closed, svg, report = build(read(name))
                ET.fromstring(svg)
                self.assertEqual(report["bounds_mm"], bounds)
                self.assertEqual(report["machine_settings"], "UNSET")
                self.assertEqual(
                    export(paths, closed).count("\nPOLYLINE\n"), len(paths)
                )
                self.assertEqual(
                    svg,
                    (ROOT / "docs" / "gallery" / (name + ".svg")).read_text().strip(),
                )

    def test_preserve_sheet_margin(self):
        paths, closed, _, info = build(read("tag"))
        coords = export(paths, closed, info["page_mm"][1]).splitlines()
        y = [
            float(value)
            for key, value in zip(coords[::2], coords[1::2])
            if key == "20" and float(value) > 0
        ]
        self.assertEqual((min(y), max(y)), (2, 54))

    def test_all_rotations(self):
        for angle, size in (
            (0, [30, 116]),
            (90, [116, 30]),
            (180, [30, 116]),
            (270, [116, 30]),
        ):
            paths, _, _, info = build(dict(read("bookmark"), rotate_cw=angle))
            self.assertEqual(info["bounds_mm"], size)
            if angle == 90:
                self.assertGreater(paths[-2][2][0][0], 100)

    def test_pack(self):
        data = arrange(
            [read(n) for n in ("bookmark", "tag", "lantern", "divider")], 305, 125, 5
        )
        *_, report = build(data)
        self.assertEqual(report["bounds_mm"], [285, 116])
        self.assertEqual(report["paths"], 60)
        self.assertFalse(report["warnings"])
        self.assertEqual(report["layers"][-1]["role"], "outer")

    def test_wrap_and_overflow(self):
        parts = [read("tag")] * 2
        self.assertEqual(build(arrange(parts, 60, 120, 6))[-1]["bounds_mm"], [52, 114])
        with self.assertRaises(ValueError):
            arrange(parts, 60, 110, 6)

    def test_duplicate_segment(self):
        doc = read("bookmark")
        doc["layers"][0]["shapes"].append(doc["layers"][0]["shapes"][0])
        with self.assertRaisesRegex(ValueError, "repeated"):
            build(doc)

    def test_open_and_closed(self):
        doc = read("tag")
        doc["layers"][-1]["shapes"] = [["polyline", [[0, 1], [1, 2]]]]
        with self.assertRaises(ValueError):
            build(doc)
        doc["layers"][-1]["role"] = "slit"
        paths, closed, _, _ = build(doc)
        self.assertFalse(closed[-1])
        self.assertIn("70\n0\n", export(paths, closed).split("POLYLINE")[-1])

    def test_geometry_rejects_settings(self):
        with self.assertRaises(ValueError):
            build(dict(read("tag"), power=1))
        with self.assertRaises(ValueError):
            build(dict(read("tag"), size_mm=[3, 4]))

    def test_template_roundtrip(self):
        data = read("tag")
        data["layers"] = [data["layers"][0], data["layers"][-1]]
        for grouped in (True, False):
            template = fixture(grouped=grouped)
            spec = {
                "processes": [
                    {"process": p, "color": c, "speed": 0, "power": 0}
                    for p, c in [("浅雕", "#000000"), ("切割", "#010000")]
                ]
            }
            result = inspect(compose(data, template, spec))
            self.assertEqual(result["one_group"], grouped)
            self.assertEqual(result["paths"], 5)
            self.assertEqual(result["bounds_mm"], [52, 52])
            spec["processes"][0]["speed"] = 1
            with self.assertRaises(ValueError):
                compose(data, template, spec)

    def test_missing_profile_and_unknown_version(self):
        with self.assertRaises(ValueError):
            compose(read("tag"), fixture(), {})
        with self.assertRaises(ValueError):
            inspect(b"PRJF" + bytes(4) + fixture()[8:])
