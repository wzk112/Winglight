# Winglight

![Winglight 1.7.0 · 大韩航空 747-8i、宿务太平洋 A330-900 与乐桃 A321neo](docs/releases/1.7.0-cover.jpg)

Winglight 是一款用 SwiftUI 和 Metal 构建的飞机三维可视化应用。Mac 版支持 **18 种机型、31 套模型装配和 350 个机型与涂装组合**，可以观察外部灯光、几何遮挡、日照、天气和飞行动效。

Native macOS aircraft visualizer with 18 aircraft types and 350 liveries. The 1.7.0 release includes a separate package of 41 self-contained glTF 2.0 aircraft scenes. See the [license notes](docs/EXPANSION_RIGHTS.md) before using the models.

## Mac 版 1.7.0

[发布页与更新说明](https://github.com/wzk112/Winglight/releases/tag/v1.7.0) ·
[macOS Apple Silicon 完整应用 ZIP](https://github.com/wzk112/Winglight/releases/download/v1.7.0/Winglight-1.7.0-macOS-arm64.zip) ·
[41 份 GLB 与离线图册](https://github.com/wzk112/Winglight/releases/download/v1.7.0/Winglight-1.7.0-GLB.zip) ·
[SHA-256 校验文件](https://github.com/wzk112/Winglight/releases/download/v1.7.0/SHA256SUMS.txt)

需要 **macOS 15+ 和 Apple Silicon**。解压后将 `Winglight.app` 拖到「应用程序」。
应用已内置全部运行资源，直接运行无需另下资源包。
此版本使用 Apple Development 签名，**未做 Developer ID 公证**；macOS
可能要求在「系统设置 → 隐私与安全性」确认允许打开。也可按下文从源码构建。

本次新增 9 种机型和 41 个组合，覆盖 24 家航司。可按航司检索机型，切换对应发动机、翼尖或舱门布局。可查看 [130 家航司与 18 款机型对照表](docs/AIRLINES.md)、[新增组合与实机依据](docs/EXPANSION_FLEETS.md) 和 [逐款涂装表](LIVERY_CATALOG.csv)。日本越洋航空 E190 为概念涂装。

### [独立模型包与导入说明](docs/GLB.md)

将 GLB 压缩包解压，打开 `index.html` 查看四个视角并对比涂装。模型以米为单位，内嵌贴图并保留独立风扇节点。已通过 Khronos 校验和 Blender 复导入，未在 UE5 内实测。

**授权提醒**　模型包含 GPL 素材。Epic 协议将 GPL 列为不兼容许可，在 Unreal Engine 中使用前需先解决相关授权。请阅读 [许可与来源说明](docs/EXPANSION_RIGHTS.md)。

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
git checkout v1.7.0
python3 scripts/assets.py fetch
./scripts/build.sh
open dist/Winglight.app
```

模型和贴图通过 [1.7.0 资源包](https://github.com/wzk112/Winglight/releases/download/v1.7.0/Winglight-1.7.0-assets.tar.gz)提供，包含本次修正后的模型。
下载脚本仅使用 Python 标准库，校验压缩包及全部 636 个文件的 SHA-256。
资源准备完成后，构建和运行无需联网；常规构建无需安装 Python 第三方包。
GitHub 自动源码 ZIP 不含大文件，仍须运行下载命令。旧版资源包保持不变。

重新制作模型或涂装时，请查看 [扩展资源重建与导出步骤](scripts/expansion/README.md)。基础机型的旧版转换脚本只适用于对应的旧版资源。

默认输出 `dist/Winglight.app`，采用临时签名。`BUILD_DIR`、`APP_PATH` 和
`SIGNING_IDENTITY` 可设置本地输出及签名，不需要提交证书或账号凭据。
GitHub 同时提供完整应用 ZIP；当前没有已公证的安装程序。

## 使用

- 拖动旋转，滚轮／双指捏合缩放，双击复位；支持正交视图和沉浸模式。
- 空格播放／暂停，Esc 关闭面板，⌘I 沉浸，⌘, 设置，⌃⌘F 全屏。
- 空客 A320、A320neo、A321-200、A321neo、A330-200/-300/-900、A350-900/-1000。
- 波音 737-800、737 MAX 8、747-400、747-8i、777-300ER、787-8/-9/-10，以及巴航工业 E190。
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

参阅 [1.7.0 发布验证](docs/releases/1.7.0-validation.md)、[开发与复现](docs/DEVELOPMENT.md)、[历史验证记录](docs/VALIDATION.md) 和 [更新记录](CHANGELOG.md)。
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
