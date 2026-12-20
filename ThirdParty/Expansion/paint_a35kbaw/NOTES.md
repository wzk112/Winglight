# 英国航空 A350-1000 外观参考

重建命令为 `.venv/bin/python scripts/expansion/paint_a35kbaw.py`。脚本使用 Winglight 原资源包中的文件，核对各输入的 SHA-256 后输出 4096 × 4096 机身图集与本条目录记录。机翼使用原 2048 × 2048 图集。

## 实机与适配

以下两张 G-XWBA 的侧面照片用于核对机型、注册号、机身色带、前舱门飘带、机身标题与盾徽、翼尖、短舱、垂尾编号及尾锥。未复制或打包照片像素。

- [左侧，伦敦希思罗，2020 年 11 月 4 日](https://commons.wikimedia.org/wiki/File:G-XWBA_A350-1000_British_Airways_LHR_4.11.20.jpg)
- [右侧，马德里，2019 年 8 月 15 日](https://commons.wikimedia.org/wiki/File:G-XWBA_LEMD_15-08-2019b.jpg)
- [同架飞机不同视角](https://commons.wikimedia.org/wiki/Category:G-XWBA_\(aircraft\))

以 A350 原生 UV 为底图，清除供体航司名称、注册号、涂装与标识。按改建后首两舱门的纵向间距校正标题宽度，左右侧分别绘制。用曲线重画首舱门红蓝飘带、垂尾飘旗和翼尖，着色机腹、起落架舱门、翼身整流罩、两侧发动机和尾锥。注册号和短码按参考照片手绘，未用外部字体。

这是一套参考涂装。颜色、飘带与字标曲率、机翼下方注册号位置、舱门文字和小型标记仍为近似。部分金属接缝沿用上游共用材质。未使用航司生产喷涂图或厂家 CAD，不可作为某个航班日期的完整复原。

## 素材与许可

适配图集遵循 GPL v2，标志与商标由各自权利人持有，不表示授权背书。保留对应源码、许可证及原项目署名。原始图集的固定版本与使用部位如下。

- sriemmanuel787 / Naviat，FG-Liveries，GPL v2。[A350/DAL.png](https://github.com/sriemmanuel787/FG-Liveries/blob/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/DAL.png) 提供舱门、检查口和通用基础材质。[A350/CPA.png](https://github.com/sriemmanuel787/FG-Liveries/blob/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/CPA.png) 提供发动机 Rolls-Royce 标识。
- IskenderWang、Marsdolphin、Pilot2938、Nicolás Castellán、Naviat 和 [787-family 贡献者](https://github.com/IskenderWang/787-family/blob/02626b5b659d89b9399943ee167bbb0b46f0c871/Authors.md)，GPL v2。[BAW.png](https://github.com/IskenderWang/787-family/blob/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-10/Trent1000/BAW.png) 提供英国航空英文标题和盾徽。未沿用 787 的机身几何或注册号。
- Sbyx、Jormappapa 等，FGMEMBERS/A350XWB，GPL v2 或更高版本。[Models/wings.png](https://github.com/FGMEMBERS/A350XWB/blob/04da937ab1ba0b07dabfd71d91aa33eb38316b90/Models/wings.png) 沿用现有机翼图集。
