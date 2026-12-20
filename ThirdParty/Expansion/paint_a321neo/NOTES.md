# Airbus A321neo · 五套涂装

Winglight 于 2026 年 12 月根据 44.51 米机身的实际网格重新划分 UV，分别绘制左右侧、垂尾及翼尖，导出 4096 × 2048 PNG。舱门、窗列和发动机位置以 [A321neo 的装配说明](../a21n/NOTES.md) 为准。飞机照片用于核对特征，以下版本不代表各航司全部飞机的构型。

| 航司 | 参考实机与资料 | 部件与改动 |
|---|---|---|
| 南航 | [B-303G](https://commons.wikimedia.org/wiki/Category:B-303G_(aircraft)) | LEAP-1A，传统四门。取 B-20AJ 的中英文字样与木棉花，重绘蓝金色带 |
| 全日空 | [JA131A](https://commons.wikimedia.org/wiki/Category:JA131A_(aircraft)) | PW1100G，传统四门。取 CP8888 绘制的 A321 图案元素及原 A320 全日空标识，按机身重排 |
| 国航 | [B-1067](https://commons.wikimedia.org/wiki/Category:B-1067_(aircraft)) | PW1100G，传统四门。取 B-20AJ 的凤凰及徽标和原 A320 国航字样，重画腰线 |
| 乐桃 | [JA901P](https://commons.wikimedia.org/wiki/Category:JA901P_(aircraft)) | LEAP-1A，ACF。重绘紫红图案，沿用 A320neo 制作记录中的标志及发动机贴图 |
| 捷星 | [VH-OFE](https://commons.wikimedia.org/wiki/Category:VH-OFE_(aircraft)) | LEAP-1A，ACF。重绘橙银分界、星形及文字，舷窗由机型几何提供 |

三个原始 WebP 的文件名、作者、固定提交及 SHA-256 见 [manifest.json](manifest.json)，上游 GEOFS-LiverySelector 的 [MIT 许可](LICENSE) 和署名随附。原始 A320 国航与全日空图集见基础版目录的 airbus-CCA、airbus-ANA 条目和 [项目许可](../../../THIRD_PARTY.md)。其他部件来自 [A320neo](../paint_a320neo/NOTES.md) 及 [A321neo](../a21n/NOTES.md)。标志、色值、字体、机身分界和部分小字按照片近似，未逐架复原维修标记。航司及制造商标志归原权利人所有。使用前请查阅 [授权说明](../../../docs/EXPANSION_RIGHTS.md)。

在完整配套资源基础上，先执行 `scripts/expansion/paint_a320neo.py`，再执行 `scripts/expansion/paint_a321neo.py`。脚本使用 NumPy、Pillow 和系统 Arial 系列字体。机体 UV 与涂装共用 `apply_uv`，若修改 UV 需重建 A321neo 三套装配。
