# Changelog

## macOS 1.9.0

- 新增 ATR 72-600、Dash 8-300、Dash 8 Q400、Saab 340B、A220-300、A380-800 和 767-300F。
- 为奥克兰、墨尔本机场补齐 17 个机型与涂装组合，保留原有的 355 款涂装和 32 套装配。
- 支持涡桨机旋转轴心、A380 四发装配和货机搜索。新增停机 GLB 导出，提供独立起落架和 85 张预览图。
- [下载、Blender 导入与验证](docs/releases/1.9.0.md) · [机队来源和近似范围](ThirdParty/Expansion/oceania/NOTES.md)

## macOS 1.8.0

- 新增波音 767-300ER 标准翼尖机体及 CF6-80C2 发动机。
- 新增日航 787-8、787-9、767-300ER，全日空 767-300ER 和星悦航空 A320-214。
- 发布五套独立 GLB，内嵌涂装贴图并保留独立风扇节点。
- [下载与导入说明](docs/releases/1.8.0.md)

## macOS 1.7.0 — 2026-12-21

- 新增 9 种机型、14 套模型装配和 41 个航司机型组合，保留原有 309 款涂装。
- 747 支持四个风扇轴心和四发气流。机型选择器支持按航司查找，尺寸随装配切换。
- 增加 41 份独立 GLB、离线图册、资料核对和导出校验脚本。日本越洋航空 E190 标记为概念涂装。
- [下载与版本说明](docs/releases/1.7.0.md) · [模型及使用限制](docs/EXPANSION_RIGHTS.md)

## iOS / iPadOS 1.6.0 — 2026-10-25

- 新增原生 iOS/iPadOS 18+ 应用：iPad 宽窗口侧栏，竖屏、窄窗口和 iPhone 使用控制面板。
- 与 Mac 共用完整 Metal 渲染器、全部机型和 309 个涂装组合、灯光、天气、日照、气流与画质设置。
- 支持触控旋转、捏合、双击复位、沉浸模式、外接键盘、场景生命周期和内存警告处理。
- 新增 Xcode 工程、iOS Metal 构建、IPA 打包脚本与横竖屏／GPU 回归测试。
- 同步当前 Mac 开发树的发动机 UV、轴心、面板交互和资源校验改进；保留已发布的 Mac 1.5.2 包。



## 1.5.2 — 2026-10-25

- Avoid resetting Metal's display-link/demand-drawing mode on every input event;
  orbit/zoom updates now invalidate the renderer without rebuilding the sidebar.
- Keep a bounded cache of the current and most recent aircraft assembly, BVH,
  and collision-filtered airflow; never pair a cached model with another model's paint.
- Present one modal panel at a time, hide background controls from accessibility
  while a panel is open, and give glass sliders explicit keyboard focus and useful steps.
- Center both 737 donor engines on the calibrated rotor axes and close the
  missing internal sightline behind the fans with compressor backing. Preserve native
  fan UVs and spinner textures, smooth the A320 intake material boundary, and
  restrict Xiamen's text-island correction to its own model.
- Publish a complete 1.5.2 resource pack containing the corrected meshes; normal
  source builds fetch and verify all 504 resources without running mesh conversion.
  Keep the 1.5.0 pack immutable and retain the 18-file refinement provenance.
- Include the offline Metal demo exporter and native window recording utility.
  See `docs/ENGINE_UI_AUDIT.md` for coverage and remaining source limits.

## 1.5.1 — 2026-10-16

- Publish a complete macOS 15+ Apple Silicon application ZIP, checksums and
  corresponding-source instructions. The unchanged 1.5.0 resource pack remains
  compatible; all upstream license texts and credits are included in the app.

- Skip lighting and shadow calculations only when their contribution is exactly
  zero; preserve active lighting and fractional scene transitions.
- Draw the depth-tested far background after opaque aircraft geometry and before
  translucent flow/rain, retaining the same MSAA sample count and all particles.
- Skip the previous-frame texture read after scene crossfades finish.
- Avoid assembling diagnostic dictionaries during normal rendering.
- Keep ordinary drawables framebuffer-only; enable texture readback only for QA.
- Replace smooth oversized lightning ribbons with finer angular channels,
  irregular branches, partial cloud veiling and localized cloud illumination.
  Return strokes reuse the channel, vary between events, and light aircraft
  through their existing material response. Reduced-motion and SDR/HDR limits remain.
- Add deterministic full-resolution performance/float-image audits and a comparison
  script. Measurements and quality checks are recorded in `docs/PERFORMANCE.md`.
- On the development M5 Pro, six representative unchanged scenes used 4.0–10.4%
  less GPU time at identical resolution/MSAA. These are controlled GPU timings,
  not a guarantee of higher FPS or lower battery use on every Mac.

## 1.5.0 — 2026-10-16

First public source release, based on the local Winglight 1.5 project.

- Native SwiftUI/AppKit interface and Metal renderer, nine aircraft variants,
  17 geometry assemblies, exterior lighting, shadows, HDR/EDR, solar time,
  manually selected weather, motion, and multiple backgrounds.
- Publish 309 model/livery combinations with pinned upstream provenance.
  Exclude the previous United Airlines 2019 and Transavia 737 textures from
  YV3399/B737800-Liveries because that pinned repository has no license grant.
- Consolidate the working project into one Git repository. Keep previous
  releases and raw machine-specific QA outside the public source tree.
- Make build paths relative to the checkout; default output is
  `dist/Winglight.app`, with ad hoc signing unless explicitly overridden.
- Publish large binary resources separately with archive and per-file SHA-256
  checks; retain original AC3D sources, conversion scripts, and source records.
- Add a dependency/license inventory and bundle upstream license notices.

Earlier 1.1–1.4 builds were local iterations, not public Git releases.
