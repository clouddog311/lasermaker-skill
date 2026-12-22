"""Read-only, offline checks for a small subset of LaserMaker 2.1.7.2 vector files."""

import argparse
import json
import math
import struct
from pathlib import Path


class Unsupported(ValueError):
    """An unknown layout must be checked in LaserMaker."""


def require(condition, message):
    if not condition:
        raise Unsupported(message)


def inspect(data):
    def uint(pos):
        require(pos + 4 <= len(data), "文件截断")
        return struct.unpack_from("<I", data, pos)[0]

    def number(pos):
        value = struct.unpack_from("<d", data, pos)[0]
        require(math.isfinite(value), "非有限参数")
        return value

    require(data[:12] == struct.pack("<4sII", b"PRJF", 11, 12), "未验证的工程头")
    layer_count = uint(12)
    require(1 <= layer_count <= 32, "未验证的图层数")
    offset = 16 + 233 * layer_count
    require(len(data) >= offset + 8, "缺少图层或图元")
    layers = {}
    for pos in range(16, offset, 233):
        color = uint(pos)
        mode = uint(pos + 4)
        require(color <= 0xFFFFFF and color not in layers, "未知或重复的图层色值")
        require(mode in (0, 2), "只验证了切割与浅雕两种记录")
        power = {number(pos + k) for k in (44, 52, 68, 76, 141, 149, 165, 173)}
        layers[color] = {
            "color": "#" + data[pos : pos + 3].hex().upper(),
            "process": "切割" if mode == 0 else "浅雕",
            "speed": number(pos + 20),
            "power": power.pop() if len(power) == 1 else None,
            "paths": 0,
            "open": 0,
        }

    top = uint(offset)
    grouped = top == 1 and uint(offset + 4) == 3
    if grouped:
        offset += 52
    count = uint(offset)
    require(1 <= count <= 100000, "未验证的图元数")
    offset += 4
    left = upper = math.inf
    right = lower = -math.inf
    for _ in range(count):
        require(
            uint(offset) == 1,
            "只支持扁平矢量或一个顶层群组，含位图或嵌套群组时请在软件检查",
        )
        color = uint(offset + 8)
        require(color in layers, "图元引用了未知图层")
        n = uint(offset + 44)
        start = offset + 48
        end = start + 9 * n
        require(2 <= n and end + 5 <= len(data), "路径长度无效")
        require(uint(end) in (0, 2, 6) and data[end + 4] == 0, "未验证的路径类型")
        run = 0
        for i, (x, y, flag) in enumerate(
            struct.iter_unpack("<ffB", memoryview(data)[start:end])
        ):
            require(math.isfinite(x) and math.isfinite(y), "非有限坐标")
            require(flag in (0, 1), "未知节点标记")
            if i == 0:
                require(flag == 0, "未知起点")
                first = (x, y)
            if flag:
                run += 1
            else:
                require(run % 3 == 0, "未知曲线编码")
                run = 0
            left, upper = min(x, left), min(y, upper)
            right, lower = max(x, right), max(y, lower)
        require(run % 3 == 0, "曲线不完整")
        layers[color]["paths"] += 1
        if math.dist(first, (x, y)) > 0.001:
            layers[color]["open"] += 1
        offset = end + 5
    require(len(data) - offset == 38, "文件尾长度异常，可能有残留数据或版本差异")
    processes = [x["process"] for x in layers.values()]
    return {
        "one_group": grouped,
        "paths": count,
        "bounds_mm": [round(right - left, 3), round(lower - upper, 3)],
        "cut_last": "切割" in processes
        and "浅雕" not in processes[processes.index("切割") :],
        "layers": list(layers.values()),
    }


def compare(report, spec):
    """Compare only explicitly supplied requirements. No machine presets."""
    fields = {"one_group", "cut_last", "bounds_mm", "layer_count", "processes"}
    if not isinstance(spec, dict) or not spec or spec.keys() - fields:
        raise ValueError("要求必须为非空对象，仅支持 " + ", ".join(sorted(fields)))
    errors = []
    for key in ("one_group", "cut_last"):
        if key in spec:
            if type(spec[key]) is not bool:
                raise ValueError(key + " 必须为布尔值")
            if spec[key] != report[key]:
                errors.append(key)
    if "layer_count" in spec:
        if type(spec["layer_count"]) is not int or spec["layer_count"] < 1:
            raise ValueError("layer_count 应为正整数")
        if len(report["layers"]) != spec["layer_count"]:
            errors.append("layer_count")
    if "bounds_mm" in spec:
        bounds = spec["bounds_mm"]
        if (
            not isinstance(bounds, list)
            or len(bounds) != 2
            or not all(
                type(x) in (int, float) and math.isfinite(x) and x > 0 for x in bounds
            )
        ):
            raise ValueError("bounds_mm 应为两个正数")
        if any(abs(x - y) > 0.05 for x, y in zip(bounds, report["bounds_mm"])):
            errors.append("bounds_mm")
    if "processes" in spec:
        rules = spec["processes"]
        if not isinstance(rules, list) or not rules:
            raise ValueError("processes 应为按图层顺序填写的非空列表")
        if len(rules) != len(report["layers"]):
            errors.append("processes.length")
        for index, rule in enumerate(rules):
            if (
                not isinstance(rule, dict)
                or not rule
                or rule.keys() - {"process", "speed", "power", "color"}
            ):
                raise ValueError(
                    "每层仅支持 process、speed、power、color，至少指定一项"
                )
            for key, expected in rule.items():
                if key in ("speed", "power") and (
                    type(expected) not in (int, float) or not math.isfinite(expected)
                ):
                    raise ValueError("缺少数值时请省略该字段")
                if key in ("process", "color") and not isinstance(expected, str):
                    raise ValueError("工艺和颜色须为字符串")
                if (
                    index < len(report["layers"])
                    and report["layers"][index][key] != expected
                ):
                    errors.append(f"layer[{index + 1}].{key}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--expect", type=Path, help="仅本次任务的 JSON 要求")
    args = parser.parse_args()
    try:
        with args.project.open("rb") as handle:
            data = handle.read(32 * 1024 * 1024 + 1)
        require(len(data) <= 32 * 1024 * 1024, "超过本工具 32 MiB 限制")
        result = inspect(data)
        if args.expect:
            result["differences"] = compare(
                result, json.loads(args.expect.read_text(encoding="utf-8-sig"))
            )
        result["notice"] = "仅检查文件记录。请在软件核实参数来源、图形与加工顺序。"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get("differences") else 0
    except (OSError, ValueError, OverflowError, struct.error) as exc:
        print(json.dumps({"manual_check": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
