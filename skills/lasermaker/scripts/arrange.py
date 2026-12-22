"""Pack complete drawing pages in input order, keeping each part intact."""

import argparse
import json
import math
from pathlib import Path

from draw import build, check


def arrange(jobs, width, height, gap):
    check(
        all(math.isfinite(v) for v in (width, height, gap))
        and min(width, height) > 0
        and gap > 0,
        "supply positive sheet dimensions and spacing",
    )
    groups = {}
    x = y = row = 0
    for job in jobs:
        paths, closed, _, info = build(job)
        w, h = info["page_mm"]
        check(w <= width and h <= height, "part too large")
        if x + w > width:
            x = 0
            y += row + gap
            row = 0
        check(y + h <= height, "not enough sheet area")
        for layer in info["layers"]:
            name, role = layer["id"], layer["role"]
            group = groups.setdefault(name, {"id": name, "role": role, "shapes": []})
            check(group["role"] == role, "same layer id used for different operations")
        for (name, _, pts), loop in zip(paths, closed):
            groups[name]["shapes"].append(
                [
                    "polygon" if loop else "polyline",
                    [[round(a + x, 5), round(b + y, 5)] for a, b in pts],
                ]
            )
        x += w + gap
        row = max(row, h)
    priority = {"fill": 0, "score": 0, "inner": 1, "slit": 1, "outer": 2}
    out = {
        "size_mm": [width, height],
        "layers": sorted(groups.values(), key=lambda l: priority[l["role"]]),
    }
    build(out)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=float, nargs=2, required=True)
    p.add_argument("--gap", type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("inputs", type=Path, nargs="+")
    args = p.parse_args()
    try:
        data = arrange(
            [json.loads(f.read_text(encoding="utf-8-sig")) for f in args.inputs],
            *args.sheet,
            args.gap,
        )
        with args.out.open("x", encoding="utf8") as f:
            json.dump(data, f, ensure_ascii=False)
    except (KeyError, ValueError, OSError, TypeError, OverflowError) as exc:
        p.error(str(exc))
