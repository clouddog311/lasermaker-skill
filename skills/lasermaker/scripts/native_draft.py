"""Experimental offline draft from a user-supplied, confirmed vector template."""

import argparse
import json
import math
import struct
from itertools import pairwise
from pathlib import Path

from draw import build, check
from inspect_lcpx import compare, inspect


def compose(job, template, expected):
    paths, closed, _, report = build(job)
    check(not report["warnings"], "review drawing layer order")
    profile = inspect(template)
    check(
        isinstance(expected, dict) and set(expected) == {"processes"},
        "provide only processes",
    )
    rules = expected["processes"]
    check(
        isinstance(rules, list) and len(rules) == len(job["layers"]),
        "need one rule per layer",
    )
    for layer, rule in zip(job["layers"], rules):
        check(
            isinstance(rule, dict)
            and set(rule) == {"process", "speed", "power", "color"},
            "require current process, color, speed and power",
        )
        role = layer["role"]
        check(role != "score", "score unsupported; use DXF and configure in LaserMaker")
        check(
            rule["process"] == ("浅雕" if role == "fill" else "切割"),
            "drawing role does not match requested operation",
        )
    check(not compare(profile, expected), "template differs from current job")
    count = len(rules)
    start = 16 + 233 * count
    grouped = profile["one_group"]
    first = start + 4 + (52 if grouped else 0)
    check(
        struct.unpack_from("<I", template, first)[0] == 1, "expected a vector template"
    )
    header = bytearray(template[:first])
    struct.pack_into("<I", header, first - 4, len(paths))
    if grouped:
        struct.pack_into("<I", header, start + 8, 0)
    colors = {
        layer["id"]: template[16 + i * 233 : 19 + i * 233] + bytes(1)
        for i, layer in enumerate(job["layers"])
    }
    result = header
    for (name, _, pts), loop in zip(paths, closed):
        prefix = bytearray(template[first : first + 44])
        prefix[4:8] = bytes(4)
        prefix[8:12] = colors[name]
        prefix[32:36] = bytes(4)
        vertices = pts + pts[:1] if loop else pts
        packed = [struct.pack("<ffB", x, y, 0) for x, y in vertices]
        check(all(a != b for a, b in pairwise(packed)), "coordinate precision loss")
        result += (
            prefix
            + struct.pack("<I", len(vertices))
            + b"".join(packed)
            + struct.pack("<IB", 2, 0)
        )
    result += template[-38:]
    reread = inspect(result)
    check(
        not compare(reread, expected)
        and reread["paths"] == len(paths)
        and reread["one_group"] == grouped
        and all(
            math.isclose(x, y, abs_tol=0.01)
            for x, y in zip(report["bounds_mm"], reread["bounds_mm"])
        ),
        "round-trip verification failed",
    )
    return bytes(result)


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("job", type=Path)
    cmd.add_argument("--template", required=True, type=Path)
    cmd.add_argument("--expect", required=True, type=Path)
    cmd.add_argument("--out", required=True, type=Path)
    args = cmd.parse_args()
    try:
        check(
            args.template.suffix.lower() == ".lcpx"
            and args.out.suffix.lower() == ".lcpx",
            "use .lcpx",
        )
        check(args.template.stat().st_size <= 32 * 1024 * 1024, "template too large")
        data = compose(
            json.loads(args.job.read_text(encoding="utf-8-sig")),
            args.template.read_bytes(),
            json.loads(args.expect.read_text(encoding="utf-8-sig")),
        )
        with args.out.open("xb") as output:
            output.write(data)
        print(
            "Draft only. Inherits template layer settings. Reopen, check and simulate offline."
        )
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        struct.error,
    ) as exc:
        cmd.error(str(exc))
