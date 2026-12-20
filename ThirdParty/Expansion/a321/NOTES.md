# Airbus A321-200 · CFM56-5B

Winglight 外观模型，2026 年 12 月。两个版本各有独立的机翼、灯位、模型描述和光线查询数据。涂装来源见 [paint_a321ceo](../paint_a321ceo/)。

| Winglight ID | 参考飞机 | 翼尖 | 翼展 | 三角形 |
| --- | --- | --- | ---: | ---: |
| `a321-cfm` | 中国国际航空 B-6327 | 翼尖围栏 | 34.10 m | 190,252 |
| `a321-cfm-sl` | 中国南方航空 B-8638 | 鲨鳍小翼 | 35.80 m | 194,085 |

## 原始模型与许可

[sources.json](sources.json) 列出 15 份本地文件对应的上游固定版本、逐文件网址和 SHA-256。上游文件保持原样，所有几何修改均在 [a321.py](../../../scripts/expansion/a321.py) 中完成。衍生几何采用 GNU GPL 第 2 版，分发时须保留相应许可、署名并按 GPL 提供对应源文件与构建脚本。许可不涉及航空公司的商标授权。

- [FGMEMBERS/A320-family @ 00038142d3443d7f4aec9410520df608e8ae7ba8](https://github.com/FGMEMBERS/A320-family/tree/00038142d3443d7f4aec9410520df608e8ae7ba8) 提供 FlightGear 的 A321 原生机身、机翼、翼尖围栏、水平与垂直尾翼及 XML 定位数据。见 [COPYING](A320-family/COPYING) 及 [README](A320-family/README.md)。作者包括 fredb、curt、mfranz、Ryan Miller、Durk Talsma、janodesbois、F-JJTH、James Turner 及其他涂装贡献者。
- [legoboyvdlp/A320-family @ fec1ecba767c8fffd145337b27012e89c01e3ade](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade) 提供已有的 `ThirdParty/A320/CFM56.ac` 和 `A320-216.ac` 中的 `Sharklet` 对象。Copyright © 2025 Josh Davidson, Jonathan Redpath, merspieler, Matthew Maring, Thorsten Herrmann, Semir Gebran。见 [版权声明](../../A320/README.copyright.md) 和 [GPL-2.0-only](../../A320/LICENSE)。

## 尺寸与构型依据

根据 Airbus 的 [A321 Aircraft Characteristics – Airport and Maintenance Planning，2026-07-01](https://mediaassets.airbus.com/pm_38_916_916230-7u6neg4lfg.pdf?fileName=aca32101-jul-2026.pdf) 校准。所有纵向距离均从机鼻向后量取。

- §2-2-0 第 2–5 页的外形图给出机长 44.51 m，机身宽 3.95 m，平尾翼展 12.45 m，单侧发动机轴线距中线 5.75 m，进气口前缘距机鼻 15.46 m。围栏版和鲨鳍版的翼尖后缘分别距机鼻 26.72 m 和 27.72 m。两种翼展见上表。
- §2-7-0 第 3 页的舱门定位图给出四对客舱门中心 5.02、13.84、24.79、36.58 m，三个货舱门中心 8.16、29.62、33.22 m。
- [Airbus A321ceo](https://www.aircraft.airbus.com/en/aircraft/a320-family/a321ceo) 与 [EASA.A.064 第 63 版第 92 页](https://www.easa.europa.eu/en/downloads/16507/en) 用于核对机型和发动机系列。[B-6327 照片与标签](https://commons.wikimedia.org/wiki/Category:B-6327_(aircraft)) 和 [登记资料](https://airport-data.com/aircraft/B-6327) 的细分子型号记录存在差异，故只标注两种记录都支持的 A321-200 和 CFM56-5B，按照片选用翼尖围栏。[B-8638 资料](https://airport-data.com/aircraft/B-8638) 与 [照片 4162937](https://www.airliners.net/photo/China-Southern-Airlines/Airbus-A321-211/4162937)、[照片 4637965](https://www.airliners.net/photo/China-Southern-Airlines/Airbus-A321-211/4637965) 用于核对南航构型及鲨鳍小翼。以上图册和照片只作参考，不随模型分发。

## 转换与核验

按 `XMLs/A321.xml` 装配，沿机身对舱门位置分段校正，接合雷达罩与舱盖边缘，再对机身、腹部、发动机外壳和进气道做曲面细分。保留源模型的 96 片客舱玻璃、6 片驾驶舱风挡及侧窗、8 扇客舱门和 3 扇货舱门。用详细的 CFM56 组件替换原有发动机，调整吊架与翼面交接。鲨鳍版另建翼端过渡面，并沿纹理边界切分小翼面片，以保留两侧木棉标识的比例。机身与机翼共用第 10 号纹理槽，发动机用第 11 号。风扇为部件 6，进气唇为部件 8。

在项目根目录使用 Winglight 的 Python 环境运行以下命令。

```sh
.venv/bin/python scripts/expansion/a321.py
.venv/bin/python scripts/expansion/airframe_check.py a321 --report .build/expansion/a321/check.json
```

脚本校验输入文件摘要，并对每架飞机的 14 项尺寸及位置设定 0.005 m 数值容差。每项实测值见生成的模型 JSON 内的 `constraints`。两版均通过几何、灯位、风扇和 BVH 检查。相同环境中第二次独立生成的 6 个 `.mesh`、`.bvh`、`.json` 文件与首次输出逐字节一致。

模型用于飞行状态的外观展示，起落架收起，舱门及操纵面处于闭合或收拢位置。舷窗分布、翼尖过渡、吊架、发动机内部和部分灯位按公开模型与照片近似，不包含客舱内饰。上述容差仅适用于选定的数字基准点，不能代表全机表面与实物的误差或工程适航精度。
