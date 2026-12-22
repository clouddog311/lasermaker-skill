"""Compile an offline millimetre drawing into SVG, layered R12 DXF and a report."""

import argparse
import json
import math
import re
from pathlib import Path

from place_art import export, numbers

COLORS = [
    "#00796B",
    "#C24F22",
    "#3354AD",
    "#7B4290",
    "#AF3154",
    "#64751F",
    "#9E6716",
    "#252938",
]
COLORS += [
    "#795548",
    "#21618C",
    "#AD1457",
    "#1C7242",
    "#2F4A5B",
    "#A35A0B",
    "#825095",
    "#111820",
]
ACI = [4, 30, 5, 6, 1, 3, 40, 7, 22, 150, 210, 92, 154, 32, 200, 250]
ROLES = {"fill", "score", "inner", "outer", "slit"}


def check(test, message):
    if not test:
        raise ValueError(message)


def shape(kind, args):
    if kind in ("polyline", "polygon"):
        return [numbers(p, 2) for p in args], kind == "polygon"
    if kind == "circle":
        x, y, r = numbers(args, 3)
        check(r > 0, "circle radius must be positive")
        n = 4 * max(6, math.ceil(math.pi * math.sqrt(r / 0.02) / 4))
        return [
            (x + r * math.cos(i * math.tau / n), y + r * math.sin(i * math.tau / n))
            for i in range(n)
        ], True
    if kind == "rect":
        x, y, w, h, r = numbers(args, 5)
        check(min(w, h) > 0 and 0 <= 2 * r <= min(w, h), "invalid rounded rectangle")
        if not r:
            return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True
        points = []
        n = max(5, math.ceil(math.pi / 4 * math.sqrt(r / 0.02)))
        for j, (cx, cy) in enumerate(
            (
                (x + w - r, y + r),
                (x + w - r, y + h - r),
                (x + r, y + h - r),
                (x + r, y + r),
            )
        ):
            for i in range(n + 1):
                t = (j - 1 + i / n) * math.pi / 2
                points.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        return points, True
    if kind in ("curve", "loop"):
        # First point, then cubic control 1, control 2, endpoint for each span.
        check(len(args) >= 4 and len(args) % 3 == 1, "cubic expects 1+3n points")
        pts = [numbers(p, 2) for p in args]
        out = [pts[0]]
        for i in range(0, len(pts) - 1, 3):
            a, b, c, d = pts[i : i + 4]
            n = max(
                8,
                math.ceil(
                    sum(math.dist(p, q) for p, q in ((a, b), (b, c), (c, d))) / 0.25
                ),
            )
            for j in range(1, n + 1):
                t = j / n
                u = 1 - t
                out.append(
                    tuple(
                        u**3 * w + 3 * u * u * t * x + 3 * u * t * t * y + t**3 * z
                        for w, x, y, z in zip(a, b, c, d)
                    )
                )
        return out, kind == "loop"
    raise ValueError("unknown shape: " + str(kind))


def build(job):
    check(
        isinstance(job, dict) and set(job) <= {"size_mm", "layers", "rotate_cw"},
        "unexpected field; do not embed machine settings",
    )
    w, h = numbers(job["size_mm"], 2)
    check(0 < min(w, h) and max(w, h) <= 100000, "invalid page")
    angle = job.get("rotate_cw", 0)
    check(angle in (0, 90, 180, 270) and type(angle) is int, "use 0/90/180/270")
    layers = job["layers"]
    check(
        isinstance(layers, list) and 1 <= len(layers) <= len(COLORS),
        "expected 1 to 16 layers",
    )
    paths, closed, names, segments, warnings = [], [], set(), set(), []
    previous = -1
    for idx, layer in enumerate(layers):
        check(
            set(layer) == {"id", "role", "shapes"} and layer["shapes"],
            "invalid or empty layer",
        )
        name, role = layer["id"], layer["role"]
        check(
            re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,25}", name)
            and name.lower() not in names,
            "invalid or duplicate layer id",
        )
        names.add(name.lower())
        check(role in ROLES, "unknown role")
        order = 2 if role == "outer" else int(role in ("inner", "slit"))
        if previous > order:
            warnings.append("Review layer order at " + name)
        previous = max(previous, order)
        for kind, args in layer["shapes"]:
            check(isinstance(args, list) and args, "missing geometry")
            for p in args:
                for v in p if isinstance(p, list) else [p]:
                    check(
                        type(v) in (float, int)
                        and math.isfinite(v)
                        and abs(v) <= 100000,
                        "invalid coordinate",
                    )
            vertices, is_loop = shape(kind, args)
            check(
                is_loop or role in ("score", "slit"), name + ": requires a closed path"
            )
            check(role != "slit" or not is_loop, name + ": slits must be open")
            pts = []
            for x, y in vertices:
                check(
                    -0.00001 <= x <= w + 0.00001 and -0.00001 <= y <= h + 0.00001,
                    name + ": outside page",
                )
                a, b = {
                    0: (x, y),
                    90: (h - y, x),
                    180: (w - x, h - y),
                    270: (y, w - x),
                }[angle]
                pt = round(a, 5), round(b, 5)
                if not pts or pt != pts[-1]:
                    pts.append(pt)
            if len(pts) > 1 and pts[0] == pts[-1]:
                check(is_loop, name + ": repeated end on open path")
                pts.pop()
            check(len(pts) >= (3 if is_loop else 2), name + ": degenerate path")
            if is_loop:
                area = sum(
                    a * d - b * c for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1])
                )
                check(abs(area) > 1e-8, name + ": zero area")
            for a, b in zip(pts, pts[1:] + (pts[:1] if is_loop else [])):
                edge = tuple(sorted((a, b)))
                check(edge not in segments, name + ": repeated segment")
                segments.add(edge)
            paths.append((name, ACI[idx], pts))
            closed.append(is_loop)
    if angle in (90, 270):
        w, h = h, w
    xs, ys = zip(*(p for _, _, pts in paths for p in pts))
    report = {
        "page_mm": [w, h],
        "bounds_mm": [round(max(xs) - min(xs), 5), round(max(ys) - min(ys), 5)],
        "top_left_mm": [min(xs), min(ys)],
        "rotate_cw": angle,
        "paths": len(paths),
        "layers": [],
        "warnings": warnings,
        "machine_settings": "UNSET",
    }
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">'
    ]
    for i, layer in enumerate(layers):
        name, role = layer["id"], layer["role"]
        color = COLORS[i]
        fill = role == "fill"
        style = (
            f'fill="{color}" fill-rule="evenodd"'
            if fill
            else f'fill="none" stroke="{color}" stroke-width="{0.36 if role == "score" else 0.16}" stroke-linejoin="round" stroke-linecap="round"'
        )
        outlines = []
        for (key, _, pts), loop in zip(paths, closed):
            if key == name:
                outlines.append(
                    "M" + " L".join(f"{x},{y}" for x, y in pts) + (" Z" if loop else "")
                )
        svg.append(f'<g id="{name}" {style}><path d="{" ".join(outlines)}"/></g>')
        report["layers"].append(
            {"id": name, "role": role, "paths": len(outlines), "dxf_aci": ACI[i]}
        )
    return paths, closed, "\n".join(svg + ["</svg>"]), report


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("job", type=Path)
    cmd.add_argument("out", type=Path, help="new directory")
    args = cmd.parse_args()
    try:
        job = json.loads(args.job.read_text(encoding="utf-8-sig"))
        paths, closed, svg, report = build(job)
        dxf = export(paths, closed, report["page_mm"][1])
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "drawing.svg").write_text(svg, encoding="utf8")
        with (args.out / "drawing.dxf").open(
            "x", encoding="ascii", newline="\r\n"
        ) as f:
            f.write(dxf)
        summary = json.dumps(report, ensure_ascii=False, indent=2)
        (args.out / "report.json").write_text(summary, encoding="utf8")
        print(summary)
    except (OSError, TypeError, KeyError, OverflowError, ValueError) as exc:
        cmd.error(str(exc))


if __name__ == "__main__":
    main()
