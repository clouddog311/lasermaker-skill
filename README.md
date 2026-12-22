# LaserMaker 作图助手

[English](README.en.md) · [下载技能和示例](https://github.com/clouddog311/lasermaker-skill/releases/latest) · [实操指南](skills/lasermaker/references/desktop.md) · [案例记录](skills/lasermaker/references/build.md)

![LaserMaker 作图助手的四款原创图纸](docs/gallery/cover.png)

告诉 Codex 想画什么、尺寸和限制。它能准备毫米制矢量图、辅助操作 Windows 版 LaserMaker、检查已有工程，或把多件作品排在同一张板上。最初做的是一只圆角笔筒，现在可以从任意二维图案或零件开始。

**工艺按当次设备、材料和用户要求核对。** 没有加工参数也能先作图。技能不控制激光设备。

## 一句话安装

将下面这句话发给 Codex：

```text
请用 $skill-installer 安装 https://github.com/clouddog311/lasermaker-skill/tree/main/skills/lasermaker
```

也可下载 [ZIP](https://github.com/clouddog311/lasermaker-skill/releases/latest/download/lasermaker.zip)，把其中的 lasermaker 文件夹放在 `~/.agents/skills/` 下，确认下一层直接包含 SKILL.md。如果技能未出现，请重启 Codex。参见 [Codex 技能文档](https://developers.openai.com/codex/skills/)。

电脑操作需要 Windows、已安装的 [LaserMaker](https://software.lasermaker.com.cn/) 和环境提供的电脑操作工具。技能不会自动安装桌面软件或授予权限。只有脚本需要 Python 3.10+，使用标准库。

## 安装后试一句

> $lasermaker 画一个直径 52 mm 的帆船挂件，顶部留直径 3.8 mm 穿绳孔。星星、船、孔和外圈分层。先给 DXF 和预览，不设功率。

> $lasermaker 帮我把已有的社团标志做成镂空灯板，保留字母内部的岛。先检查哪些位置需要加桥，再在 LaserMaker 副本中编辑。

> $lasermaker 我有两块不同尺寸的铭牌，放进同一张板，边距和间距按我发的课件来。另存后检查图层、实际尺寸和文字方向。

> $lasermaker 只检查这个工程。请对照这台机器的要求找出冲突，重点看叠线、开口和图层工艺，不改原文件。

## 选择工作方式

| 你手上有 | 技能能做什么 | 限制 |
|---|---|---|
| 想法、照片或线稿 | 规划图案，辅助描摹、转曲、布尔、对齐 | 实际描摹依赖桌面软件或环境提供的工具 |
| 尺寸和结构要求 | [生成 SVG、DXF 和尺寸报告](skills/lasermaker/references/drawing.md)，整页排版、旋转、检查完全重复线段 | 不是任意 CAD 格式转换器，不保证最优套料 |
| 现有 LCPX | 逐层核查，按当次规则[只读比对](skills/lasermaker/references/tools.md) | 文件解析仅支持已识别的部分矢量记录 |
| 确认过的本机模板 | [实验性原生草稿](skills/lasermaker/references/native.md)，替换几何并读回复核 | 仅限已验证的浅雕、切割子集，需重新在软件验收 |

## 从示例开始

| 设计 | 可修改源文件 | 查看线稿 |
|---|---|---|
| 山海书签 | [bookmark.json](skills/lasermaker/assets/bookmark.json) | [SVG](docs/gallery/bookmark.svg) |
| 帆船挂件 | [tag.json](skills/lasermaker/assets/tag.json) | [SVG](docs/gallery/tag.svg) |
| 星空灯板 | [lantern.json](skills/lasermaker/assets/lantern.json) | [SVG](docs/gallery/lantern.svg) |
| 十字隔板 | [divider.json](skills/lasermaker/assets/divider.json) | [SVG](docs/gallery/divider.svg) |
| 圆角笔筒 | [从造物到挂件的课堂复盘](skills/lasermaker/references/build.md) | [兼容旧入口](skills/lasermaker-pen-holder) |

在仓库根目录运行下列命令即可复现。输出目录需要是新路径。

```sh
cd skills/lasermaker
python scripts/draw.py assets/tag.json tag-out
python scripts/arrange.py --sheet 305 125 --gap 5 --out sheet.json assets/bookmark.json assets/tag.json assets/lantern.json assets/divider.json
python scripts/draw.py sheet.json sheet-out
```

在 LaserMaker 先新建空白标签，再打开 drawing.dxf。**这里的颜色只区分对象。导入后的图层可能都显示为切割。** 逐层查看和调整工艺，按当前要求核对输出次序、孔位和尺寸。请勿直接发送示例文件。

## 验证与边界

- Windows LaserMaker 2.1.7.2 中打开了四个案例合排的 DXF，60 条源路径，整体读数 285 × 116 mm。另用本地模板验证过一份七层原生挂件草稿。只做离线打开和目视检查。
- [笔筒案例](skills/lasermaker/references/build.md) 曾实际切割并组装。四个新案例未实物试切。面板仅为一片，隔板槽宽需用实测材料和试样确认。
- 在仓库根目录运行 `python -m unittest discover -s tests -v`。问题反馈请提供软件版本、预期与实际差异及脱敏的最小复现。
- 旧版 `$lasermaker-pen-holder` 仍可单独安装。新用户只需安装 `$lasermaker`。课程旧项目、私人照片和第三方角色不随仓库发布。

[MIT License](LICENSE) · 独立社区项目，与软件厂商无隶属关系。
