# LaserMaker 圆角笔筒 · Codex Skill

用 Codex 的电脑操作能力，把课件、尺寸和图案变成可编辑的 LaserMaker 笔筒工程。适合想把一块薄板弯成圆角笔筒、再把顶框余料做成挂件的同学和老师。

**按本次要求工作。** 换了设备、材料或课程就重新核对参数。技能不预设速度、功率、补偿值或工艺层数。只做设计与检查，不发送到机器。

## 快速安装

在 Codex 中输入下面这句话：

```text
请用 $skill-installer 安装 https://github.com/clouddog311/lasermaker-pen-holder-skill/tree/main/skills/lasermaker-pen-holder
```

也可以下载仓库，将 [skills/lasermaker-pen-holder](skills/lasermaker-pen-holder) 整个文件夹复制到 `~/.agents/skills/`，确认下一层直接包含 `SKILL.md`。若尚未发现技能，重启 Codex。参见 [Codex 技能说明](https://developers.openai.com/codex/skills/)。

本机操作需要 Windows、[LaserMaker](https://software.lasermaker.com.cn/) 和可用的 Codex 电脑操作能力。安装技能本身不会安装这些软件、授予权限或解锁许可。无电脑操作能力时仍可规划、检查文件或准备素材。两个辅助脚本可选，使用 Python 3.10+ 标准库。

## 这样提问

> 用 $lasermaker-pen-holder 看我附的本次课件和木板尺寸。保留原工程，做一个圆角笔筒，顶盖中心做挂件。图案各自分层，排成一行后整体成组，顺时针转 90°。缺少加工参数就标出待核对项。保存后重开检查，不发送设备。

> 用 $lasermaker-pen-holder 检查我已有的工程和这次老师发的要求，只报告冲突，不修改。特别检查软件在换颜色后有没有把图案保留在切割工艺上。

## 一个实物案例留下的经验

| 阶段 | 容易忽略的细节 |
|---|---|
| 造物 | 需要上沿固定框时，勾选无顶盖可能连榫槽一起去掉 |
| 装饰 | 展开图两端拼成同一个面。纸飞机和星月可分居接缝两侧 |
| 分层 | 层决定工艺，组决定移动。可以一组包含多个独立工艺层 |
| 排版 | 旋转前后宽高交换，再看非对称图案确认转向 |
| 仿真 | 小尺寸黑白预览会丢失细节。本例木板成品仍能看清门楼，其他材料需独立判断 |

[实际案例与尺寸推导](skills/lasermaker-pen-holder/references/build.md) · [桌面操作与故障处理](skills/lasermaker-pen-holder/references/desktop.md) · [脚本输入与限制](skills/lasermaker-pen-holder/references/tools.md)

## 不开软件也能试

从仓库根目录运行：

```sh
python skills/lasermaker-pen-holder/scripts/place_art.py skills/lasermaker-pen-holder/assets/sailing.json demo.dxf
python -m unittest discover -s tests -v
```

[帆船与星星](skills/lasermaker-pen-holder/assets/sailing.json) 是原创闭合轮廓，预期输出 7 条路径，图案总宽 68 mm、高 28 mm。DXF 只含装饰。先在新文档导入核对单位、实测尺寸和填充。不要把导入后的默认工艺直接用于加工。

已有工程可选用只读核对：

```sh
python skills/lasermaker-pen-holder/scripts/inspect_lcpx.py "your-project.lcpx"
```

仅识别少量 LaserMaker 2.1.7.2 矢量工程结构。可用 `--expect` 指定本次确认的规则。[示例检查表](skills/lasermaker-pen-holder/assets/check.json) 只适用于文中案例，工具不会自动读取它。未知格式请回到软件复核。

## 范围与许可

本项目为独立社区技能，与软件厂商无隶属关系。公开版提炼了实际课堂流程，包含可复用的桌面操作指南、装饰 DXF 生成与只读检查。原项目的定制二进制写入程序、私人照片、专有软件和第三方角色素材均未分发。使用自己的图案或有授权的素材。

代码、说明和原创示例采用 [MIT 许可证](LICENSE)。反馈时请附版本、问题步骤和脱敏的最小示例。
