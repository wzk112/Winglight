# Winglight

![Winglight 1.9.0 · 奥克兰与墨尔本机场机队](docs/releases/1.9.0-cover.jpg)

Winglight 是一款用 SwiftUI 和 Metal 构建的飞机三维可视化应用。Mac 版支持 **26 种机型、41 套装配和 372 款涂装**，可观察外部灯光、几何遮挡、日照、天气和飞行动效。

Native macOS aircraft visualizer with 26 aircraft types and 372 liveries. Version 1.9.0 includes 17 parked glTF models for Auckland and Melbourne airport scenes.

## Mac 版 1.9.0

[发布页](https://github.com/wzk112/Winglight/releases/tag/v1.9.0) ·
[macOS Apple Silicon 完整应用](https://github.com/wzk112/Winglight/releases/download/v1.9.0/Winglight-1.9.0-macOS-arm64.zip) ·
[17 份停机 GLB 与离线图册](https://github.com/wzk112/Winglight/releases/download/v1.9.0/Winglight-1.9.0-GLB.zip) ·
[SHA-256 校验](https://github.com/wzk112/Winglight/releases/download/v1.9.0/SHA256SUMS.txt)

需要 **macOS 15+ 和 Apple Silicon**。解压后将 `Winglight.app` 拖到「应用程序」。应用内置运行资源。此版使用 Apple Development 签名，未做 Developer ID 公证，也可以从源码构建。

奥克兰机坪新增新西兰航空 ATR 72-600 和 Dash 8-300。墨尔本机队包括澳航与阿联酋航空 A380、QantasLink Q400 和 A220、Rex Saab 340B、四款 767-300F 货机涂装及六款已有机型的新涂装。查看[完整机型清单与导入步骤](docs/releases/1.9.0.md)、[航司与机型对照表](docs/AIRLINES.md) 和[逐款涂装表](LIVERY_CATALOG.csv)。

模型包解压后打开 `index.html`，即可按航司和机型找飞机。每份 GLB 内嵌贴图，以米为单位，带静态起落架和独立风扇或螺旋桨节点。Mac 版保持飞行构型。部分涂装为历史或示意方案，详见[制作说明](ThirdParty/Expansion/oceania/NOTES.md)。UE5 未实测，使用 GPL 素材前请核对 [Epic 许可限制](docs/EXPANSION_RIGHTS.md)。

以往模型包仍可下载，包括 [1.8.0 日系机队](https://github.com/wzk112/Winglight/releases/tag/v1.8.0) 和 [1.7.0 的 41 份 GLB](https://github.com/wzk112/Winglight/releases/tag/v1.7.0)。

## iPad / iPhone 1.6.0

[iOS 发布页](https://github.com/wzk112/Winglight/releases/tag/ios-v1.6.0) ·
[完整 IPA（需自行签名）](https://github.com/wzk112/Winglight/releases/download/ios-v1.6.0/Winglight-1.6.0-iOS-unsigned.ipa) ·
[iOS 适配、功能与构建](docs/IOS.md)

需要 **iOS / iPadOS 18+**。优先适配 iPad，兼顾 iPhone、横竖屏和窄窗口。
与 Mac 1.5.2 共享场景功能和原始资源，内置 9 种机型与 309 个机型／涂装组合。
公开 IPA 需用自己的账号签名后安装；应用内不再下载资源。

## 从源码运行

需要 macOS 15+、Xcode（Swift 6 与 Apple Metal Toolchain）及 Python 3。
macOS 26+ 使用原生 Liquid Glass，较早系统使用材质回退。

```sh
git clone https://github.com/wzk112/Winglight.git
cd Winglight
git checkout v1.9.0
python3 scripts/assets.py fetch
./scripts/build.sh
open dist/Winglight.app
```

模型和贴图通过 [1.9.0 资源包](https://github.com/wzk112/Winglight/releases/download/v1.9.0/Winglight-1.9.0-assets.tar.gz)提供。
下载脚本仅使用 Python 标准库，校验压缩包及各个资源的 SHA-256。
资源准备完成后，构建和运行无需联网；常规构建无需安装 Python 第三方包。
GitHub 自动源码 ZIP 不含大文件，仍须运行下载命令。旧版资源包保持不变。

重新制作模型或涂装时，请查看 [扩展资源重建与导出步骤](scripts/expansion/README.md)。基础机型的旧版转换脚本只适用于对应的旧版资源。

默认输出 `dist/Winglight.app`，采用临时签名。`BUILD_DIR`、`APP_PATH` 和
`SIGNING_IDENTITY` 可设置本地输出及签名，不需要提交证书或账号凭据。
GitHub 同时提供完整应用 ZIP；当前没有已公证的安装程序。

## 使用

- 拖动旋转，滚轮／双指捏合缩放，双击复位；支持正交视图和沉浸模式。
- 空格播放／暂停，Esc 关闭面板，⌘I 沉浸，⌘, 设置，⌃⌘F 全屏。
- 空客 A220-300、A320、A320neo、A321-200、A321neo、A330-200/-300/-900、A350-900/-1000、A380-800。
- 波音 737-800、737 MAX 8、747-400、747-8i、767-300ER、767-300F、777-300ER、787-8/-9/-10。
- ATR 72-600、Dash 8-300 / Q300、Dash 8 Q400、Saab 340B 和巴航工业 E190。
  涂装支持中英文、航司代码、地区、收藏和彩绘筛选；清单见 [LIVERY_CATALOG.csv](LIVERY_CATALOG.csv)。
- 可控制频闪、防撞、航行、尾翼照明、着陆灯及夜间客舱照明；试闪运行一个完整周期。
- 云层、气流、星空、摄影棚背景；晴朗、多云、雨、雾、雷雨天气。
  天气手动选择，气流为解析可视化，不是 CFD 求解。
- 日照支持手动城市／经纬度、本地时区和时间滑块；定位由系统授权，坐标在本机用于计算。
- HDR/EDR 根据显示器和系统可用余量调整，普通屏幕回退到 SDR；不会修改系统亮度。

默认暂停及 60 帧高精度，可切换节能、标准或最高 120 帧模式。
资源内置，运行时无账号、遥测或资源下载服务。

## 精度与限制

用于外观与灯光可视化，不用于飞行训练或维修。主要包络尺寸按公开资料校准，
曲面、灯位及部分时序没有厂家 CAD 级精度保证。
参考 [LIGHTING_REFERENCE.md](LIGHTING_REFERENCE.md) 和 [MODEL_ACCURACY.md](MODEL_ACCURACY.md)。
涂装包含历史版本及发动机／翼尖适配，不代表现役机队；厦航 787-9 为投影适配。
开发机实时定位曾返回 `locationUnknown`，尚未确认取得实际坐标；可用手动地点。
帧率、功耗、HDR 和定位应在目标设备验证，截图不能证明实际 HDR 峰值。

## 开发与验证

```sh
./scripts/build.sh
swift test
# 仅转换模型或运行几何测试时需要以下依赖
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements-assets.txt
.venv/bin/python -m unittest discover -s Tests/Geometry
```

参阅 [1.9.0 发布说明](docs/releases/1.9.0.md)、[1.7.0 发布验证](docs/releases/1.7.0-validation.md)、[开发与复现](docs/DEVELOPMENT.md)、[历史验证记录](docs/VALIDATION.md) 和 [更新记录](CHANGELOG.md)。
1.5.1 的优化、画面对比与闪电调整见 [性能记录](docs/PERFORMANCE.md)。

## 开源与致谢

原创代码采用 **GPL-2.0-only**，见 [LICENSE](LICENSE)。
模型、涂装及可选转换工具保留上游许可。完整项目、用途、固定提交、作者及许可证文件见
**[THIRD_PARTY.md](THIRD_PARTY.md)**。

主要资源来自 FlightGear 社区；应用不链接 FlightGear 引擎。
部分涂装使用 GEOFS-LiverySelector 以 MIT 许可发布的素材。Apple 系统框架随 macOS 提供。
航空公司及制造商标志属于各权利人，不表示合作或背书。
分发应用时请保留署名、适用许可证和对应源码；资源包须与对应版本源码一起使用。

欢迎通过 Issues 反馈问题。新增资源须提供来源、固定提交和许可证。
