# 787-9 上海航空与中国南方航空

模型及底图来自 [IskenderWang/787-family](https://github.com/IskenderWang/787-family/tree/02626b5b659d89b9399943ee167bbb0b46f0c871)，按 GPL v2 使用。作者见项目 ThirdParty/Widebody/b787/Authors.md，包括 IskenderWang、Marsdolphin、Pilot2938、Nicolás Castellán、Naviat 和其他贡献者。采用该项目 [Models/787-9.png](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/787-9.png) 8192 × 8192 原生白模图集，Winglight 文件名为 787-79f92d8e8c83d8.png。

## 标志与字样素材

[GeoFS LiverySelector](https://github.com/kolos26/GEOFS-LiverySelector/tree/bd05e90779060883a28b467a577077628c8b355c) 的 MIT 许可和版权声明 © 2022 kolos26 保存在本目录 MIT-LICENSE.txt。以下两张 2048 × 2048 源图提供部分字样、航司标识和构图参考，署名据 [livery.json](https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/livery.json)。航空公司商标归各所属权利人，未获得其背书。

- 上海航空 [shanghai.webp](https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/shanghai.webp)，原记录未单列署名。SHA-256 14580f7d546c0cef0179e8126b0c5bc253c6adc332a2f5f50e3be72739909846。
- 南航 [China_Southern_787-9_Final.webp](https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/China_Southern_787-9_Final.webp)，署名 TOMAIIM。SHA-256 c508de152ef85ba1e8ce19dbe43b6f6da2b99b90ac53fdd46d21b3eea2a8749e。

## 参考和处理

- 上海航空参照 [B-20D8](https://www.flightradar24.com/data/aircraft/b-20d8) 和 [该机实拍](https://commons.wikimedia.org/wiki/File:Shanghai_Airlines,_B-20D8,_Boeing_787-9_Dreamliner_(54008480258).jpg)，调整黑红机腹线、后部白线和尾标位置。另见 [波音交付公告](https://boeing.mediaroom.com/2018-09-21-Boeing-Delivers-First-787-Dreamliner-for-Shanghai-Airlines) 及 [GE 东航集团 GEnx 公告](https://www.geaerospace.com/news/press-releases/commercial-engines/china-eastern-selects-genx-engine-power-its-boeing-787)。
- 南航参照 [B-20D7](https://www.flightradar24.com/data/aircraft/b-20d7) 的蓝羽标准涂装，重画曲线和注册号，纠正原图误植的 [B-2007](https://www.flightradar24.com/data/aircraft/b-2007)（777-300ER）。另见 [GE 南航 GEnx 公告](https://www.geaerospace.com/news/press-releases/regional-business-engines/china-southern-selects-genx-engine-power-its-boeing-787) 及 [B-1168 的右舷参考](https://commons.wikimedia.org/wiki/File:B-1168@SHA_(20191114090326).jpg)。B-1168 为纪念涂装，只参考中文排列、图案和标志位置。未将实拍图像并入模型或纹理。
- 两款使用 Winglight 的 787-9 GEnx 双发模型。动力选型以机队和厂方公布信息为依据，未获得逐架发动机序列号或原厂涂装施工图。
- 在项目根目录运行 `.venv/bin/python scripts/expansion/paint_b789_cn.py`。需 macOS、Clang、NumPy、Pillow、系统 Arial Bold 和已生成的 b789-genx.mesh。脚本基于模型空间分侧绘制机身及垂尾，再将颜色烘焙到 UV。中文字形在右舷按机头至机尾逐字排列，英文和注册号各自保持可读。不复制来源图的窗户和舱门。
- 局限包括源文字和标志清晰度受 2K 素材限制、线条与颜色属外观拟合。机翼和发动机使用通用底图，未还原翼下注册号、短舱细标和逐架封窗差异。输出尺寸为 8192 × 8192，不能据此推断原始标志具有 8K 细节。
