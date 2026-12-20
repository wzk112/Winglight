# Boeing 777-300ER · 国航、南航与东航标识

标识取自 [kolos26/GEOFS-LiverySelector 的 777-300ER 目录](https://github.com/kolos26/GEOFS-LiverySelector/tree/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b777-300er)，固定提交 `bd05e90779060883a28b467a577077628c8b355c`。保留上游 [MIT 许可](../paint_b77w/LICENSE)，Copyright (c) 2022 kolos26。各文件的哈希、链接和署名见 [sources.json](../paint_b77w/sources.json)。航空公司标志和商标归各自权利人所有。

| 机身样本 | 4096 × 4096 来源 | 上游作者署名 | 核对要点 |
|---|---|---|---|
| [国航 B-2087](https://commons.wikimedia.org/wiki/Category:B-2087_%28aircraft%29) | [CA77W-01.webp](../paint_b77w/CA77W-01.webp) | random_person_in_the_world | 双面顺读的中文手写字标、英文、国旗、星空联盟标识，双蓝线、灰机腹与红凤凰 |
| [南航 B-2009](https://commons.wikimedia.org/wiki/Category:B-2009_%28aircraft%29) | [chinasouthern.webp](../paint_b77w/chinasouthern.webp) | 上游没有单独署名 | 从机头向后排列的中文、深蓝与青蓝色腰线、金色细边、蓝底木棉花 |
| [东航 B-2025](https://commons.wikimedia.org/wiki/Category:B-2025_%28aircraft%29) | [chinaeastern.webp](../paint_b77w/chinaeastern.webp) | random_person_in_the_world | 两侧繁体中文从机头向后排列、深蓝色英文、红蓝燕形尾标 |

实拍链接见[参考照片记录](../paint_b77w/REFERENCES.md)。实拍仅用于目视核对，没有合成到贴图中。未采用 B-2006 特别涂装。

`scripts/expansion/paint_b77_cn.py` 按 VMD 机体的舱门、窗列和垂尾前后缘定位，提取原始标识，重新绘制机身底色和腰线。右舷的单字、英文和注册号保持正向。中间侧投影为 100 像素/米，南航垂尾独立处理。运行 `.venv/bin/python scripts/expansion/paint_b77w.py --preview` 可重新生成全部七套贴图及左右视图。

配色、尺寸和位置均为按参考照片调整的近似值。航司专用舱窗封闭、机翼注册号、天线和小型维护标记未逐架重建。
