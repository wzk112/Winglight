# Embraer ERJ 190-100 · GE CF34-10E

Winglight 于 2026 年 12 月 21 日改制的第一代 E190 飞行外形。起落架已收起，机腹轮舱开口内仍可看到外侧轮胎。轮舱边缘和轮胎贴合位置经过简化。模型仅表现外部可见部件，未还原客舱内饰、起落架机构或飞行动力学。

Japan Transocean Air 版为[概念涂装](../paint_e190/NOTES.md)，没有虚构注册号。JAL 集团实际运营 E190 的 J-AIR 与 Japan Transocean Air 是两家航司。详见[机队核对记录](../../../docs/EXPANSION_FLEETS.md)。

## 来源和许可

原始机体、灯位和发动机选型来自 [FlightGear E-jet-family-YV 固定版本](https://github.com/YV3399/E-jet-family-YV/tree/1338d8f4a3cb884171f7136488e069e219d06611) 的 `Models/erj190.ac`、`Models/E190-Model.xml`、`Models/E190.xml` 和 `Embraer190-set.xml`。[清单](sources.json)记录上游文件的原始链接、大小和 SHA-256。主要作者有 Narendran Muraleedharan、Gabriel Hernandez、D-ECHO、Tobias Dammers、Semir Gebran、Stefan Frank 和 legoboyvldp 等，完整署名见 [README](README.md) 和 [Thanks](Thanks.txt)。

本目录机体素材适用 [GPL v2 或更高版本](COPYING.md)，[许可全文](License.txt)随附。未使用上游例外条款中列出的声音、图标或字体。GLB 格式转换保留原许可。合并涂装及用于 Unreal Engine 前，请查阅[素材授权与引擎协议说明](../../../docs/EXPANSION_RIGHTS.md)。

## 实测依据和估算范围

- [Embraer APM-1901 第 14 版](https://web.archive.org/web/20190306044242id_/https://www.flyembraer.com/irj/go/km/docs/download_center/Anonymous/Ergonomia/Home%20Page/Documents/APM_190.pdf)（2018-05-25）图 2.1、2.4、2.6 及 §2.2.4 用于校准机长 36.24 米、翼展 28.72 米、机身最大宽度 3.01 米、平尾展长 12.08 米。以机鼻为原点向后量，翼梢小翼前缘根部约 20.04 米，左右前舱门前缘分别为 4.71、4.27 米，后舱门约 27.60 米。可见门框外缘与净开口有差别。
- [EASA.IM.A.071 第 29 版](https://www.easa.europa.eu/en/downloads/7382/en)第 16 页第 4、5 节用于复核机长、翼展与发动机型号。地面状态全高 10.57 米包含起落架，与收轮模型的局部坐标高度不能直接对照。
- **图上估读**的发动机轴线距中线 4.50 米、低于机身基准 1.80 米，进气口距机鼻 12.04 米，垂尾顶端高于机身基准 6.95 米。这几项依据三视图比例确定，精度受图像分辨率和基准选择影响。
- [GE CF34-10E 规格表](https://www.geaerospace.com/sites/default/files/2022-03/CF34-10E-Datasheet.pdf)给出风扇直径 53 英寸，即 1.3462 米。[EASA.IM.E.021 第 6 版](https://www.easa.europa.eu/en/downloads/7761/en)第 6 页列出的动力装置外形含反推和尾喷组件，模型采用 4.519 米总长和 1.864 米宽度目标。这些数值不代表裸机芯尺寸。
- 参照 GE 配图和[静止风扇正面照片](<https://commons.wikimedia.org/wiki/File:JetBlue_Embraer_190_(3696473641)_(2).jpg>)制作黑色整流锥和 24 片扭曲宽弦扇叶。[PH-EXA](https://commons.wikimedia.org/wiki/File:KLC_E-190_PH-EXA_25sep14_LFBO-3.jpg) 和 [PH-EZP](https://commons.wikimedia.org/wiki/File:PH-EZP_Embraer_190_KLM_Cityhopper_CF34_SCQ_01.jpg) 的照片用于判断核心机尾部锯齿和金属分区。扇叶弦长、扭转、尾喷口截面和锯齿形状为视觉近似。以上手册与照片只作参考。

## 改制与复核

Winglight 模型以米为单位，X 朝右舷、Y 向上、Z 向后。转换脚本对机身和舱门作 Catmull–Clark 曲面细分，调整机翼、舱门、尾翼、吊架和短舱的位置及比例。原左右外翼弦长不一致，右外翼和翼梢改用左侧镜像并翻转绕序。每侧保留 27 个客舱窗位。主轮按上游 XML 的 75° 收起角摆放，再与机腹整流罩对齐。

脚本重新生成风扇、整流锥、核心机罩、锯齿和尾锥，并调整进气道内壁间隙。机身和垂尾逐三角形分左右舷投影。机翼及短舱外壁保留上游贴图坐标，右翼上表面和左翼下表面单独使用带标记的贴图。上下防撞灯、航行灯、频闪灯和着陆灯从 XML 位置重新投影到外表面。尾灯和标志灯位置为估计值。

在项目根目录执行以下命令重建并检查资源。

```sh
.venv/bin/python scripts/expansion/e190.py
.venv/bin/python scripts/expansion/airframe_check.py e190
```

输出位于 `Sources/Winglight/Resources/Models/e190-cf34.{mesh,bvh,json}`。本版共 277,648 个三角形。机身最大外宽为 3.010 米，独立检查在前段截面采样得到约 3.000 米。网格尺寸、贴图坐标、风扇轴心、灯位和加速结构检查只针对生成的外形资源，不能据此认定工程精度或 UE 实机导入结果。
