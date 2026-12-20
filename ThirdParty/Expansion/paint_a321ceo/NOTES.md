# A321-200 国航与南航涂装

两套涂装直接使用 [A321-200 模型](../a321/NOTES.md) 的原生机身与垂尾 UV。它们以实机照片为布置参考，机号、舱门、边线、装饰条和机型标识均按此机身重新绘制。客舱舷窗留给实际玻璃面，贴图不重复绘制窗户。

| 航司与机号 | 装配 | 参考资料 |
| --- | --- | --- |
| 中国国际航空 B-6327 | CFM56-5B、翼尖围栏 | [登记资料](https://airport-data.com/aircraft/B-6327.html)、[左侧实照](https://image.airport-data.com/aircraft/713598.jpg)、[右侧实照](https://commons.wikimedia.org/wiki/File:Air_China_A321-200%28B-6327%29_%284694138374%29.jpg) |
| 中国南方航空 B-8638 | CFM56-5B、鲨鳍小翼 | [登记资料](https://airport-data.com/aircraft/B-8638.html)、[左侧实照](https://www.airliners.net/photo/China-Southern-Airlines/Airbus-A321/4162937)、[右侧实照](https://www.airliners.net/photo/China-Southern-Airlines/Airbus-A321/4359917) |

国航尾徽的方向随左右侧变化。南航的右侧中文按照片从机头向机尾书写，单字和拉丁字母保持正向。两款均保留实机照片所对应时期的联盟标识。实照只供比对，未从照片中提取纹理或将其打包。B-6327 的细分子型号在不同资料中有分歧，因此应用只标 A321-200 和 CFM56-5B。

## 素材与许可

下列素材及其衍生贴图按 GNU GPL 第 2 版处理。[sources.json](sources.json) 记录全部固定版本原始下载地址和 SHA-256。分发时保留上游许可、署名与对应源文件。商标属于各自权利人。

- [FGMEMBERS/A320-family](https://github.com/FGMEMBERS/A320-family/tree/00038142d3443d7f4aec9410520df608e8ae7ba8) 提供 `Paintkit/a321.paintkit.xcf`。本目录的 `A321-plain.png` 从其 1024 × 1024 Background 图层提取，保留机翼、平尾细节。作者包括 fredb、curt、mfranz、Ryan Miller、Durk Talsma、janodesbois、F-JJTH、James Turner 和其他贡献者。见 [原许可](../a321/A320-family/COPYING)。
- [legoboyvdlp/A320-family-liveries](https://github.com/legoboyvdlp/A320-family-liveries/tree/6673dc43d191163c1a4456b3bd7b00ace35f47f6) 的国航 B-8490 图集提供国旗、星空联盟标志、中英文题字和独立小翼凤凰标，见 [许可](../../AirChina-A320/LICENSE) 与 [作者约定](../../AirChina-A320/README.upstream.md)。
- [sriemmanuel787/FG-Liveries](https://github.com/sriemmanuel787/FG-Liveries/tree/eae9eaf1d079afd4a558ad115209d25cf9346205) 的 A350/CSN.png 提供南航中英文题字及木棉标，见 [许可](../../Licenses/sriemmanuel787_FG-Liveries/LICENSE)。[JMaverick16/Airbus_A330](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d) 的 A333RR/CSN.png 提供天合联盟徽记，见 [作者表](../../Licenses/JMaverick16_Airbus_A330/README.md) 和 [许可](../../Licenses/JMaverick16_Airbus_A330/LICENSE)。
- [legoboyvdlp/A320-family](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade) 的 CFM56 原生发动机贴图保持原样。Copyright © 2025 Josh Davidson, Jonathan Redpath, merspieler, Matthew Maring, Thorsten Herrmann, Semir Gebran。见 [版权声明](../../A320/README.copyright.md) 与 [许可](../../A320/LICENSE)。

## 复现与精度

在已还原基础资源的 macOS 项目根目录运行 `.venv/bin/python scripts/expansion/paint_a321ceo.py`。脚本使用 Pillow、NumPy 和系统自带 Helvetica 字体，在 `Sources/Winglight/Resources/Liveries/` 生成两张 4096 × 4096 机体图集及一张共享的 2048 × 2048 发动机贴图，并将两条记录写入 `.build/expansion/paint_a321ceo/rows.json`。

4096 表示合成图尺寸，各个图层的有效细节取决于原图。机身主要图案和文字的位置以舱门及窗排为基准，颜色、条纹宽度、机翼表面及细小维护标识为近似。未按单架飞机的真实封窗位置及机翼文字逐项复刻。已利用两份最终网格进行左右侧静态投影检查。
