# Winglight 1.7.0 · 飞机模型与涂装

解压完整的 `Winglight-1.7.0-GLB.zip`，双击 `index.html`。可按航司或机型搜索、切换左侧、右侧、机头和机尾视角，点击模型链接取用对应文件。图册使用 Winglight 的 Metal 实际渲染图，开启了柔光以减少字标反光。无需连接网络。

## 模型内容

- `GLB/` 内有 41 个独立的 glTF 2.0 二进制场景，覆盖 14 种机型、20 套装配、24 家航司。每份包含一套外观模型、材质、贴图及 2 个或 4 个独立风扇节点，可用 Blender 单独查看。
- 坐标采用米、Y 轴向上、机头朝正 Z、正 X 为左舷。文件名与 `expansion.json` 中的 id 一致。以 `b744-pw-CCA.glb` 为例，分别表示 747-400、普惠发动机和中国国际航空。
- 机体为收起起落架的飞行外观，未包含飞控骨骼、可操作驾驶舱或动画轨道。Winglight 的灯光时序、天气、气流和动态窗光由应用实时计算。不同渲染器的反光、透明度和颜色会有变化。
- 40 个组合有实机依据，含历史版本。日本越洋航空 E190 为概念涂装。A330-900、A350-1000 等依据公开资料改建，局部曲面、窗位、标志及配色有近似。详细依据见 [航司机型资料](https://github.com/wzk112/Winglight/blob/v1.7.0/docs/EXPANSION_FLEETS.md)。

## 关于 Unreal Engine 5

**请先核对许可。** 本包包含 GPL 素材。Epic 的 Unreal Engine 协议在不兼容许可条款中明确列出 GPL。未经兼容授权，不应将受限模型用于 UE 工程。请阅读 [来源与使用范围](https://github.com/wzk112/Winglight/blob/v1.7.0/docs/EXPANSION_RIGHTS.md)，包内也有离线副本。

[UE 的 glTF 导入文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-gltf-files-into-unreal-engine)列出 GLB 格式支持。以下为取得兼容授权后的导入参考。本次没有在 UE5 编辑器内实测。

1. 在支持 glTF Interchange 的版本中使用 File → Import Into Level 导入单个 GLB。保留节点层级和局部变换，避免合并风扇轴心。
2. 先使用默认缩放，导入网格、原有法线、材质和贴图。检查长度是否符合 1 米等于 100 厘米的换算，例如 A330-900 全长约 6369 厘米。避免重复放大 100 倍。
3. 检查两侧字标和翼尖。若 4K 或 8K 图集的接缝处有纹理偏移，可在静态网格构建设置中尝试全精度 UV。风扇转动需自行驱动各节点。

## 核验与重建

`Validation/` 保存 GLB 导出摘要、Khronos 检查、Blender 复导入、14 套新增装配几何检查和 Mac 渲染记录。原始渲染文件名由 Metal 记录，图册使用裁去空白边缘的副本。对应源码包括 [v1.7.0 源码树](https://github.com/wzk112/Winglight/tree/v1.7.0) 与 [配套资源包](https://github.com/wzk112/Winglight/releases/download/v1.7.0/Winglight-1.7.0-assets.tar.gz)，详见 [重建步骤](https://github.com/wzk112/Winglight/blob/v1.7.0/scripts/expansion/README.md)。保留 `Legal/` 内的原始署名、许可证和修改记录。
