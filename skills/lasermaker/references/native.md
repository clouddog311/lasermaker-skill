# 实验性 LCPX 草稿

首选在软件里新建、导入和另存。仅当目标确实是新建原生工程，并且用户指定了本次适用的模板及已确认的逐层要求时才考虑此脚本。它只替换图形，不保留模板内原来的图案、边界或文字。编辑旧图、合并图案、图片、描线、深雕、嵌套群组、未知记录都走软件路线。

```sh
python scripts/native_draft.py job.json --template verified.lcpx --expect current.json --out review.lcpx
python scripts/inspect_lcpx.py review.lcpx --expect current.json
```

- 支持范围见 [只读检查](tools.md)，只在 Windows LaserMaker 2.1.7.2 做过有限样例打开测试。非官方格式，无通用兼容性承诺。越出已识别的有限记录类型就停止，不尝试猜测偏移量或绕过检查。
- job.json 使用 [绘图格式](drawing.md)。当前仅 fill 对应浅雕，inner、outer、slit 对应切割。每个逻辑层按顺序对应一个模板层；只保留一个顶层组或扁平结构。绝不能用其他课程或机器的历史工程补齐当前要求。
- current.json 只含 processes 数组，每层必须填 process、color、speed、power，工艺用中文，颜色用大写 #RRGGBB，速度和功率须来自用户本次确认并按软件单位填写。不要自动照抄待核对工程生成期望值。缺值时使用 SVG/DXF 路线。
- 脚本复用模板内其他工艺字段，不能验证模板的适用性、设备型号、次数、补偿、输出开关和机台行为。不得发布含用户模板数据的工程。先在本地隔离副本重开、适配全图、逐层确认、核对方向和闭合性、检查仿真。仍属待验收草稿，不作为加工许可。
