# 毫米制绘图与排版

从安装后的技能目录运行，Python 3.10+，无第三方依赖。用工作目录中的新路径存放输出。以下为演示，所有尺寸与间隙由本次要求决定。

```sh
python scripts/draw.py assets/tag.json out-tag
python scripts/arrange.py --sheet 180 140 --gap 5 --out sheet.json assets/tag.json assets/bookmark.json assets/tag.json
python scripts/draw.py sheet.json out-sheet
```

每次输出至新目录。drawing.svg 用于看图和矢量编辑，drawing.dxf 是 R12 折线交换文件，report.json 列出图层意图、路径数、外接框与警告。脚本不设置机器参数。**DXF 的每个颜色层都可能被软件默认分配为切割。** 先在空白文档核对图形、尺寸、填充意图和输出顺序，再另存。DXF 以毫米数值写入，软件可能重置起点或自动拟合圆弧。SVG 页面保留边距，DXF 靠图形外接框判断尺寸。

## 自定义输入

```json
{
  "size_mm": [50, 35],
  "rotate_cw": 0,
  "layers": [
    {"id":"Line","role":"score","shapes":[["polyline",[[15,19],[25,11],[35,19]]]]},
    {"id":"Hole","role":"inner","shapes":[["circle",[8,8,1.5]]]},
    {"id":"Edge","role":"outer","shapes":[["rect",[2,2,46,31,3]]]}
  ]
}
```

左上为零点，X 向右、Y 向下，单位毫米。先在未旋转页面内作图，再按 rotate_cw 整页顺时针旋转 0、90、180、270 度。图层按输入顺序输出，最多 16 个。id 用字母开头，后接字母、数字、下划线或连字符，最长 26 字符，忽略大小写后仍要唯一。

- fill 是闭合填充意图，SVG 按同层奇偶规则显示。score 是沿线描绘。inner 和 outer 分别标记内切及外切，slit 是开放切缝。工艺与深浅均须在软件中按实际要求核定。
- circle 为 [圆心X,圆心Y,半径]。rect 为 [左,上,宽,高,圆角半径]。polygon 和 polyline 分别是闭合与开放点列，按 [[x,y],...] 填写。curve 和 loop 是开放、闭合三次贝塞尔曲线，按起点和每段两个控制点、一个终点连续填写。闭合形状末端自动直线回到起点。
- 重复的整段边（含反向）、退化形状及越界会报错。部分重叠、自交、材料桥宽、间距、装配强度需要独立核对。圆和曲线离散为折线，精密配合件按导入实测尺寸验收。
- arrange.py 按输入次序排整页，放不下就换行，不自动旋转或搜索最优排法。gap 是页面间距，实际线间距还包括两边页内留白。名称及工艺相同的层合并；需独立控制时先改层名。排版结果保留雕刻、内切、外切的次序意图。
- assets/divider.json 的槽宽只是几何例子，例图不含实测补偿。assets/lantern.json 仅是单片灯板。assets/bookmark.json 和 assets/tag.json 可改图案、孔径和尺寸。旧式仅闭合装饰数据见 [辅助工具](tools.md)。
