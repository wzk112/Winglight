# Winglight 扩展模型的来源与使用范围

**GLB 是交换格式。把文件用于 Unreal Engine 项目之前，需要另行核对授权。** 本批机体包含 FlightGear 社区的 GPL 素材，导出时仍保留上游许可。没有证据表明所有上游作者另行授予了与 UE 兼容的许可。

## 1.9.0 澳新机场机队

ATR 72、两款 Dash 8、Saab 340B、A220 和 A380 由 Winglight 根据截面和站位参数生成。767-300F 沿用下表 767-300ER 的 GPL v3 机体和机翼。澳航货运的袋鼠与字标来自 GPL v2 的 FG-Liveries。各素材保留各自的许可和署名。其他装配的来源、涂装借用范围与起落架制作方式见[澳新机队说明](../ThirdParty/Expansion/oceania/NOTES.md)。

## 在 UE 中使用前

[Epic 的导入文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-gltf-files-into-unreal-engine)说明 UE 可以读取包含模型、二进制数据和贴图的单文件 GLB。格式验证或其他软件的导入结果只能证明对应测试的技术表现。

[Unreal Engine EULA](https://www.unrealengine.com/en-US/eula/unreal) 的 *Non-Compatible Licenses* 条款明确列出 GPL 代码和内容。相关限制涉及将引擎授权技术与这类材料组合、分发或以其他方式一起使用，范围可能包括开发阶段。可查阅 [Steam 刊载的 Epic 协议第 6(c) 节](https://store.steampowered.com/eula/3855380_eula_0)，实际以你适用的协议版本及另行取得的书面许可为准。

- 只需检查网格、贴图和尺寸时，可以在 Blender 中单独查看 GLB。
- 要把模型加入 UE 工程，先核对引擎协议与所用机身、发动机、贴图的授权。对受限部分，取得兼容的单独许可或换用有相应授权的资产。改扩展名、只保留几何、声明免费或加上署名，都不能解决已有的许可冲突。
- 公开发布应用、分享素材包、上架或交付 UE 工程前，还要分别核实素材来源和商标使用范围。这里记录的是已查到的许可信息，未对具体项目作法律判断。

## 找到每架飞机的原始材料

按 GLB 的 `asset.extras.id` 在 `expansion.json` 或源码树 `Sources/Winglight/Resources/Liveries/catalog.json` 中查找对应条目。`model` 对应 `Sources/Winglight/Resources/Models/<model>.json`，`textures` 列出运行时贴图。原图、贴图作者、固定版本与具体修改见 `ThirdParty/Expansion/` 下各机型和 `paint_*` 子目录的说明、清单及原始 XML。早期机体及通用部件另见 `THIRD_PARTY.md`、`ThirdParty/Licenses/` 和 `ThirdParty/Widebody/`。表中版本链接指向主要机体来源，发动机、涂装可能来自其他项目。

| 机型 | 上游与主要署名 | 许可依据 |
|---|---|---|
| A320neo | [legoboyvdlp/A320-family](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade) · Josh Davidson、Jonathan Redpath、merspieler、Matthew Maring、Thorsten Herrmann、Semir Gebran | 版权声明指定 GPL v2 |
| A321-200 | [FGMEMBERS/A320-family](https://github.com/FGMEMBERS/A320-family/tree/00038142d3443d7f4aec9410520df608e8ae7ba8) · fredb、curt、mfranz、Ryan Miller、Durk Talsma 等 | COPYING，GPL v2 |
| A321neo | [FGMEMBERS/A320neo](https://github.com/FGMEMBERS/A320neo/tree/2b867a721e2bed334fdc47bfed7ae6d9e55e5004) · Narendran、Malik、Jon A. Ortuondo、Fabio Nicotra 等 | COPYING，GPL v2 |
| A330-200、A330-900 | [JMaverick16/Airbus_A330](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d) · Josh Davidson 等，-900 以 -300 为基础改建 | GPL v2 |
| A350-900、A350-1000 | [FGMEMBERS/A350XWB](https://github.com/FGMEMBERS/A350XWB/tree/04da937ab1ba0b07dabfd71d91aa33eb38316b90) · Sbyx、Jormappapa 等，-1000 以 -900 为基础改建 | README，GPL v2 或更高版本 |
| 737 MAX 8 | [naviat-dev/737-family](https://github.com/naviat-dev/737-family/tree/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d) · 原始三维模型署名 omri_ha_muglob，其他贡献者见 README | 仓库 LICENSE，GPL v2，另见下方待核实事项 |
| 747-400 | [FGMEMBERS/747-400](https://github.com/FGMEMBERS/747-400/tree/887ff4746c373e7167e664457200165fb6dfaa22) · Gijs de Rooy 等 | COPYING，GPL v2 |
| 747-8i | [FirstOfficerDelta/747-8i](https://github.com/FirstOfficerDelta/747-8i/tree/008f79086c5c8cbf84cd5ee18ad65f532c63c054) · Gijs de Rooy、Grupo FGBr、John Williams、LincolnWorks 等，国航涂装署名 E-Savageair | README 与 LICENSE，GPL v2 |
| 767-300ER | [FGMEMBERS/767-300](https://github.com/FGMEMBERS/767-300/tree/2afcefc662fa815fd3a369d23433dddd337e646c) · Liam Gathercole、Isaías V. Prestes、John Williams 等 | LICENCE，GPL v3 |
| 777-300ER | [franck-vmd/Boeing-777-Flightgear](https://github.com/franck-vmd/Boeing-777-Flightgear/tree/821f2d9cf77cf3953c1b28df46a32740c77c73d4) · franck-vmd 和 FlightGear 777 贡献者 | GPL v2 |
| 787-9、787-10 | [IskenderWang/787-family](https://github.com/IskenderWang/787-family/tree/02626b5b659d89b9399943ee167bbb0b46f0c871) · IskenderWang、Marsdolphin、Pilot2938、Nicolás Castellán、Naviat 等 | GPL v2 |
| E190 | [YV3399/E-jet-family-YV](https://github.com/YV3399/E-jet-family-YV/tree/1338d8f4a3cb884171f7136488e069e219d06611) · Narendran Muraleedharan、Gabriel Hernandez、D-ECHO、Tobias Dammers、Semir Gebran、Stefan Frank 等 | COPYING.md 对外部模型适用 GPL v2 或更高版本 |

日系机队的新增来源与改动详见 [五款涂装](../ThirdParty/Expansion/japan/NOTES.md) 和 [767-300ER](../ThirdParty/Expansion/b763/NOTES.md)。

**跨机型改动。** Winglight 在 2026 年 12 月对所选机体进行了装配、尺寸校准、外观与贴图适配、材质划分和格式转换。A321-200 与 A321neo 使用 legoboyvdlp/A320-family 的发动机，国航 747-400 的 PW4000 部件取自 A330 项目，747-8i 的风扇使用 787 项目的部件。部分涂装元素还取自 [A320-family-liveries](https://github.com/legoboyvdlp/A320-family-liveries/blob/6673dc43d191163c1a4456b3bd7b00ace35f47f6/README.md#L18)、[sriemmanuel787 / Naviat 的 FG-Liveries](https://github.com/naviat-dev/FG-Liveries/tree/eae9eaf1d079afd4a558ad115209d25cf9346205) 和 [YV3399/737-800YV](https://github.com/YV3399/737-800YV/tree/9d967d89dd2ee0ae1bf01d00c49839a574aa9da5)。这些项目提供 GPL v2 条款。逐款适配及原始署名以源文件和对应记录为准。

## 分发前的重点核对

**737 MAX 8。** 上游[移除了三维文件](https://github.com/naviat-dev/737-family/commit/f1af12a41c5c6d5b97dff3bc773b63a3b4deea54)，提交说明没有交代原因。另一次[明确提到不合规的提交](https://github.com/naviat-dev/737-family/commit/687c69dbd1ebfccf379705472808d014ed9d7c29)仅涉及 `Cockpit.blend`。目前没有独立证据确认外形网格原作者的再授权范围，应向权利人复核。本次使用的美联航 [UAL-2019.png](https://github.com/naviat-dev/737-family/blob/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d/Models/Liveries-9/UAL-2019.png) 来自该仓库的 MAX 9 目录，与旧版清单中因授权不明而移除的 737-800 同名文件内容不同。

**涂装与标志。** [GeoFS LiverySelector](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/LICENSE) 标明 MIT，© 2022 kolos26。应保留完整 MIT 声明与逐图署名。仓库[汇集多个来源的作品](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/.github/README.md#L6-L11)，[投稿表](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/main.js#L1186-L1195)未明确逐图对外转授权。仅凭仓库许可难以确认每幅图的授权链。航司名称、标志、图案和制造商标识归各自权利人所有。重绘、移植、概念涂装及实机资料引用均不代表官方合作、认证或授权。

**独立分享 GLB 或 Winglight。** 请对照 [GPL v2 第 1 至 3、6 节](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html) 和各素材原文保留版权、许可与无担保声明，标注改动及日期。对于适用源码提供要求的内容，应同时提供对应版本的可编辑源文件和转换脚本，或采用相应许可允许的其他方式。注意包含原始 AC3D、源贴图、贴图制作文件、版本清单、`scripts/expansion/` 和依赖的基础素材。仅提供导出的 GLB 或旧版应用的源代码链接，无法完整反映本次改动。
