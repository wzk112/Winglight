# Boeing 737-8（737 MAX 8）· b38m-leap

## 模型来源与使用边界

FlightGear 737-family 提交 [d9e099249d29d3e5e67a3290bb7b817c7fc8de3d](https://github.com/naviat-dev/737-family/tree/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d)（2024-10-02）的独立 737-8 源模型。此处保留该版本的 [Models/737-8.ac](./737-8.ac)、[Models/737-common.xml](./737-common.xml)、[Models/737-8.xml](./737-8.xml)、[GPL v2 许可原文](./LICENSE)和[原始 README 及作者名单](./README.upstream.md)。737-8.ac 的 SHA-256 为 `4b3ea8f7e39faff3449b42f69ed547f830a7bc2dba6ed2513f77c8613d8ef172`。可另查该提交中的 [src/B38M.blend](https://github.com/naviat-dev/737-family/blob/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d/src/B38M.blend)，本转换直接读取 AC3D 文件。

上游将原始 3D 模型署名给 omri_ha_muglob。其他 3D 贡献者包括 Austin Tallent（falconbird16）、Braindamage、Captain Jake、Semir Gebran（CaptB）和 SP-NTX。Israel Emmanuel（naviat）参与系统和动画。完整署名见上游 README。2024-10-06 的[后续提交](https://github.com/naviat-dev/737-family/commit/f1af12a41c5c6d5b97dff3bc773b63a3b4deea54)移除了 3D 资产，提交说明未解释移除原因。未能单独核实最初模型的完整授权链。公开发布或将模型并入其他项目之前，应先复核相应权利及许可兼容性。

## 改动和证据

- [波音机场规划手册 D6-38A004，Rev K，2025 年 7 月](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737MAX_RevK.pdf)，§2.2.2，印刷页 2-10。机长 39.47 m，机鼻至尾锥 39.12 m，翼展 35.92 m，机身宽 3.76 m、高 4.01 m，平尾展 14.35 m，分叉翼尖上下端垂直高差 2.92 m，翼尖最后缘距机鼻 25.34 m。发动机轴线离中心线 4.82 m，进气口距机鼻 13.00 m。以上为机场规划尺寸，图示精度约 ±6 英寸。
- [波音 737 MAX 8 三视图](https://www.boeing.com/content/dam/boeing/v2/airports/dwgs/737_max8.zip)用于估算发动机高度、短舱轮廓、翼尖和垂尾的相对站位。旧图与新版手册不一致处采用新版手册数据。厂家图纸仅供对照，不在模型中分发。
- 保留原模的双分叉翼尖、翼面、门、舱盖、六块外层驾驶舱玻璃和尾翼。校正纵向站位并分别处理平尾、翼面和机身圆柱段。机身采用三层曲面细分，外舱门一层。按原动画设定将主轮旋转 80° 收入轮舱，保留 737 腹部可见的主轮外侧，去除处于放下姿态的支柱和前轮。
- 重建吊架和两台 LEAP-1B 的风扇、唇口、内壁、带锯齿的外罩和尾锥。具体参考、尺寸与内部简化见 [LEAP.md](./LEAP.md)。这些组件为本项目原创的外观模型，按 GPL-2.0-only 提供。
- 翼尖航行灯、频闪灯、机腹和机背防撞灯、着陆灯取自原始灯体位置，略向外偏移以免灯源被网格自身遮挡。尾灯、后向翼尖白灯及垂尾照明沿用 Winglight 的 737 外观逻辑并按本模型表面估算。未独立核验逐架实机的灯具、改装、时序或光强。原模尾部两侧的 light.posA 位置未逐一复现。Talon 的[型号公告](https://www.talonaerospace.com/news--events.html)可佐证 737 MAX LED 垂尾照明的改装资格。
- [涂装说明](../paint_b38m/NOTES.md)列出三套外观的参考。两侧机身各自投影，机翼分侧面和上下表面处理，窗户使用贴图。舱门接缝、翼根、翼型和微小部件保留社区模型的近似。未复现完整驾驶舱内饰、内部系统及所有结构分缝。

## 重建与核查

在 Winglight 项目根目录运行以下命令。

```sh
.venv/bin/python scripts/expansion/b38m.py
.venv/bin/python scripts/expansion/paint_b38m.py
.venv/bin/python scripts/expansion/airframe_check.py b38m-leap --report .build/expansion/b38m/audit.json
```

最终几何包含 532,405 个三角形。机型脚本从输出网格复测 11 项尺寸，数字模型与指定目标的差均低于 5 mm。这个阈值只检查数值转换。检查程序比对完整渲染三角形与遮挡层次包围盒中的三角形，检查旋转中心、灯位到表面距离、UV 图集范围、零面积面和法线方向。通过这些检查不能证明制造精度或任意视角下均无接缝。
