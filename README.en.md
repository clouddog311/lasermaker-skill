# LaserMaker Skill for Codex

[中文](README.md) · [Downloads](https://github.com/clouddog311/lasermaker-skill/releases/latest)

![Original vector examples](docs/gallery/cover.png)

Describe a design in plain language, give dimensions in millimetres, or bring an existing project for review. Codex can prepare vector geometry, arrange parts, help operate LaserMaker on Windows and review layer settings. The instructions are primarily in Chinese and direct Codex to respond in your language.

## Install

Send this prompt to Codex.

```text
Use $skill-installer to install https://github.com/clouddog311/lasermaker-skill/tree/main/skills/lasermaker
```

Alternatively, extract the lasermaker directory from the [skill ZIP](https://github.com/clouddog311/lasermaker-skill/releases/latest/download/lasermaker.zip) to `~/.agents/skills/`. Restart Codex if it does not appear. Desktop control requires the Windows application and an available computer-use tool. Offline utilities use Python 3.10+ with no third-party dependencies.

> $lasermaker Draw a 52 mm sailing tag with a 3.8 mm hanging hole. Keep the sail, stars, hole and outline on separate layers. Deliver a DXF and SVG without setting machine parameters.

> $lasermaker Check my project against the requirements for this workstation. Report discrepancies without editing the file.

## Try it offline

```sh
cd skills/lasermaker
python scripts/draw.py assets/tag.json tag-out
python scripts/arrange.py --sheet 305 125 --gap 5 --out sheet.json assets/bookmark.json assets/tag.json assets/lantern.json assets/divider.json
python scripts/draw.py sheet.json sheet-out
```

Start with a new output directory. Each export includes an SVG, an R12 DXF and a JSON report. Coordinates start at the top left, positive Y down. DXF uses positive Y up. Each drawing specifies a page size, an optional clockwise quarter-turn and up to 16 layers. See [example inputs](skills/lasermaker/assets) and [schema](skills/lasermaker/references/drawing.md). Packing uses input order and wraps rows. It does not optimize arbitrary shapes.

**Import into a blank tab.** DXF may be inserted into the active drawing. Imported layers can all default to cutting. Check dimensions, units, holes, fill, stroke, layer order and output switches against your own equipment and material. The skill does not operate machinery. No machine profile is shipped.

## What was verified

The combined four-example DXF opened in LaserMaker 2.1.7.2 on Windows with overall bounds of 285 × 116 mm. An experimental seven-layer native draft was also opened offline. Only the earlier pen holder case was physically fabricated. The four examples are geometry demonstrations. Check fit and material tolerances independently.

The optional LCPX reader supports a limited vector subset. Experimental draft generation replaces template geometry and inherits layer settings. Use only with your own confirmed template and an independently supplied rule for every layer. Unsupported projects require manual inspection. Neither helper is an official file format implementation.

Run `python -m unittest discover -s tests -v` at repository root. For issues, share a minimal redacted example and the application version.

[MIT](LICENSE). Independent community project. No affiliation with the software vendor.
