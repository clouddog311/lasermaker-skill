"""Fit original closed polylines into measured safe rectangles. No machine controls."""

import argparse
import json
import math
import re
from pathlib import Path


def numbers(items, size):
    if (
        not isinstance(items, list)
        or len(items) != size
        or not all(type(v) in (int, float) and math.isfinite(v) for v in items)
    ):
        raise ValueError(f"需要 {size} 个有限数字")
    return items


def fit(job):
    if not isinstance(job, list) or not job:
        raise ValueError("请提供非空图案列表")
    layers, boxes, paths = {}, [], []
    for item in job:
        if not isinstance(item, dict) or set(item) != {"layer", "box_mm", "rings"}:
            raise ValueError("每项只需 layer、box_mm、rings")
        name = item["layer"]
        if not isinstance(name, str) or not re.fullmatch(
            "[A-Za-z][A-Za-z0-9_-]{0,25}", name
        ):
            raise ValueError(
                "图层名用英文字母开头，最多 26 个英文、数字、下划线或连字符"
            )
        color = layers.setdefault(name, len(layers) + 1)
        if color > 6:
            raise ValueError("此辅助工具仅支持 6 种独立图案色，更多图层请分批导入核对")
        x, y, w, h = numbers(item["box_mm"], 4)
        if min(w, h) <= 0 or min(x, y) < 0:
            raise ValueError("使用非负原点和正尺寸")
        for l, t, r, b in boxes:
            if x <= r and l <= x + w and y <= b and t <= y + h:
                raise ValueError("图案区域接触或重叠，请复核预留间距")
        boxes.append((x, y, x + w, y + h))
        rings = item["rings"]
        if not isinstance(rings, list) or not rings:
            raise ValueError("缺少轮廓")
        for ring in rings:
            if not isinstance(ring, list) or len(ring) < 3:
                raise ValueError("闭合轮廓至少三个点")
            for point in ring:
                numbers(point, 2)
        xx, yy = zip(*(p for ring in rings for p in ring))
        sw, sh = max(xx) - min(xx), max(yy) - min(yy)
        if min(sw, sh) <= 0:
            raise ValueError("图案宽高应大于零")
        k = min(w / sw, h / sh)
        ox, oy = x + (w - sw * k) / 2, y + (h - sh * k) / 2
        left, top = min(xx), min(yy)
        for ring in rings:
            points = [
                (round(ox + (a - left) * k, 5), round(oy + (b - top) * k, 5))
                for a, b in ring
            ]
            if points[0] == points[-1]:
                points.pop()
            area2 = sum(
                a * d - b * c for (a, b), (c, d) in zip(points, points[1:] + points[:1])
            )
            if abs(area2) < 1e-8 or len(set(points)) != len(points):
                raise ValueError("轮廓有重复点或面积退化")
            paths.append((name, color, points))
    return paths


def export(paths, closed=None, page_height=None):
    # R12 coordinates use a Y-up design space. Units must be verified on import.
    rows = []

    def emit(*values):
        rows.extend(map(str, values))

    layers = {name: color for name, color, _ in paths}
    emit(
        0,
        "SECTION",
        2,
        "HEADER",
        9,
        "$ACADVER",
        1,
        "AC1009",
        0,
        "ENDSEC",
        0,
        "SECTION",
        2,
        "TABLES",
        0,
        "TABLE",
        2,
        "LTYPE",
        70,
        1,
        0,
        "LTYPE",
        2,
        "CONTINUOUS",
        70,
        0,
        3,
        "Solid line",
        72,
        65,
        73,
        0,
        40,
        0.0,
        0,
        "ENDTAB",
        0,
        "TABLE",
        2,
        "LAYER",
        70,
        len(layers) + 1,
    )
    for name, color in {"0": 7, **layers}.items():
        emit(0, "LAYER", 2, name, 70, 0, 62, color, 6, "CONTINUOUS")
    emit(0, "ENDTAB", 0, "ENDSEC", 0, "SECTION", 2, "ENTITIES")
    bottom = (
        page_height
        if page_height is not None
        else max(y for _, _, pts in paths for _, y in pts)
    )
    for i, (name, color, pts) in enumerate(paths):
        emit(
            0,
            "POLYLINE",
            8,
            name,
            62,
            color,
            66,
            1,
            10,
            0,
            20,
            0,
            30,
            0,
            70,
            1 if closed is None or closed[i] else 0,
        )
        for x, y in pts:
            emit(0, "VERTEX", 8, name, 10, x, 20, round(bottom - y, 5), 30, 0)
        emit(0, "SEQEND", 8, name)
    emit(0, "ENDSEC", 0, "EOF")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".dxf":
            raise ValueError("输出文件名请使用 .dxf")
        paths = fit(json.loads(args.job.read_text(encoding="utf-8-sig")))
        xx, yy = zip(*(p for _, _, pts in paths for p in pts))
        with args.output.open("x", encoding="ascii", newline="\r\n") as target:
            target.write(export(paths))
        print(
            f"Artwork only | {len(paths)} contours | {max(xx) - min(xx):.3f} x {max(yy) - min(yy):.3f} mm"
        )
        print(f"Top left in input coordinates: ({min(xx):.3f}, {min(yy):.3f}) mm")
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
