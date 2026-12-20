# 国泰航空与日本航空 A350-1000 参考涂装

使用原版资源包，在项目根目录运行 `.venv/bin/python scripts/expansion/paint_a35k.py`。该步骤以原始 4096 × 4096 图集为基础，输出两套新机身图集和两条目录记录。机翼沿用原始 2048 × 2048 图集。

## 实机核对

照片只用于辨认和测量涂装相对于机门的位置。输出文件没有嵌入照片或从照片裁出的图像。

- 国泰航空 B-LXA 的[左侧照片](https://commons.wikimedia.org/wiki/File:Cathay_Pacific_A350-1000_%28B-LXA%29_@_HKG,_March_2019.jpg)和[右侧照片](https://commons.wikimedia.org/wiki/File:B-LXA@HKG_%2820190125101858%29.jpg)显示英文标题处于第一和第二舱门之间，太古标志与注册号在第四舱门前方。重新定位两侧字标、太古标志和 B-LXA，修改前起落架舱门代码为 XA，调整机腹和发动机外侧颜色。
- 日本航空 JA04WJ 的[左侧照片](https://commons.wikimedia.org/wiki/File:Japan_Airlines_A350-1000_JA04WJ_%2854470692886%29.jpg)和[右侧照片](https://commons.wikimedia.org/wiki/File:JA04WJ_%2855117458262%29.jpg)显示英文标题经过第二道舱门上缘，国旗位于字标后方，JA04WJ 注册号与 AIRBUS A350-1000 机型标识位于最后一道舱门后。按照片重排标题、国旗与两侧后部标记，修改前起落架舱门代码为 04W。
- 对照 [国泰航空 A350-1000 登记索引](https://commons.wikimedia.org/wiki/Category:Current_Airbus_A350-1000_of_Cathay_Pacific)和[日本航空 A350-1000 登记索引](https://commons.wikimedia.org/wiki/Category:Current_Airbus_A350-1000_of_Japan_Airlines)确认机型与参考注册号。

标题的位置按机门相对间距估算。参考图之间的视差、拍摄角度和光线不同，色调、标识与微小检修标记存在误差。原模型通用的舷窗开孔、机翼下表面、舱门和短舱细节不保证与每架实机完全一致。没有针对特定架次的厂家喷涂模板。几何依据另见 [A350-1000 说明](../a35k/NOTES.md)。

## 生成方式与授权

机身涂装延用原生双侧 UV。先用左右两块图集中未被舱门覆盖的部分还原字标，再按新机身的舱段长度逐列反算像素位置。机门与相关标识保持各自固定位置。注册号与机型差异部分使用程序重绘的字符，不依赖外部字体。

- sriemmanuel787 / Naviat，FG-Liveries，GPL v2。使用 [CPA.png](https://github.com/sriemmanuel787/FG-Liveries/blob/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/CPA.png)、[JAL.png](https://github.com/sriemmanuel787/FG-Liveries/blob/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/JAL.png) 和 [CSN.png](https://github.com/sriemmanuel787/FG-Liveries/blob/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/CSN.png)（仅用于还原第二舱门上缘）。许可位于 `ThirdParty/Licenses/sriemmanuel787_FG-Liveries/LICENSE`。
- Sbyx、Jormappapa 和 A350XWB 贡献者，GPL v2 或更高版本。机翼使用 [wings.png](https://github.com/FGMEMBERS/A350XWB/blob/04da937ab1ba0b07dabfd71d91aa33eb38316b90/Models/wings.png)。许可位于 `ThirdParty/Widebody/a350/COPYING`。

本次修改的涂装遵循 GPL v2。商标由各自权利人持有，不表示航司认可或背书。分发时请保留素材原始许可、作者、对应原文件、生成脚本及修改说明。
