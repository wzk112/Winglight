# Winglight 扩展模型

## 1.9.0 奥克兰与墨尔本

从 v1.9.0 源码根目录运行。使用 Python 3.11+。在新副本中先按下面的步骤恢复资源。仅使用模型时可直接解压[停机模型包](https://github.com/wzk112/Winglight/releases/download/v1.9.0/Winglight-1.9.0-GLB.zip)，打开 `index.html`。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements-assets.txt
python3 scripts/assets.py fetch
.venv/bin/python scripts/expansion/paint_oceania.py --from-runtime
```

如果要改动原始截面、翼面、发动机或涂装，在独立副本中执行以下可选步骤。重绘会覆盖运行资源，需要 macOS、Clang 和系统字体。生成后的字形与贴图摘要可能随工具版本变化。模型站位、涂装来源和精度说明见[制作记录](../../ThirdParty/Expansion/oceania/NOTES.md)。

```sh
.venv/bin/python scripts/expansion/a21n.py pw-acf
.venv/bin/python scripts/expansion/oceania.py
.venv/bin/python scripts/expansion/paint_oceania.py --install
.venv/bin/python scripts/expansion/airlines.py
```

### 导出和回导

`--parked` 在本批 13 种机型上添加静态起落架和接地根节点。省略时导出飞行外形。回导检查使用 Blender 5.x，设置 `BLENDER` 即可指定程序路径。Khronos 验证工具的安装步骤见本文末尾。

```sh
out=outputs/Oceania
mkdir -p "$out/Validation"
cp .build/oceania/rows.json "$out/expansion.json"
cp docs/releases/1.9.0.md "$out/README.md"
python3 scripts/expansion/notices.py "$out/Legal"
.venv/bin/python scripts/expansion/airframe_check.py --complete --report "$out/Validation/geometry.json"
.venv/bin/python scripts/expansion/export_glb.py --parked --catalog "$out/expansion.json" \
  --output "$out/GLB" --report "$out/Validation/export.json"
.venv/bin/python scripts/expansion/inspect_glb.py "$out/GLB" \
  --catalog "$out/expansion.json" --report "$out/Validation/blender.json"
node .build/expansion/validator/validate.mjs "$out/GLB" > "$out/Validation/validator.log"
```

### 离线图册

用匹配资源的 Mac 应用生成四个飞行视角，另用 Blender Cycles 渲染停机视角。下例使用 `./scripts/build.sh` 默认输出路径。打包时保留 `Legal` 目录中的署名和许可。

```sh
out=outputs/Oceania
filter=$(python3 -c 'import json,sys; print(",".join(r["id"] for r in json.load(open(sys.argv[1]))))' "$out/expansion.json")
dist/Winglight.app/Contents/MacOS/Winglight --audit-catalog "$PWD/.build/oceania/metal" \
  --audit-filter "$filter" --audit-softbox
cp .build/oceania/metal/audit.json "$out/Validation/metal.json"
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b --factory-startup --python-exit-code 1 \
  -P scripts/expansion/parked_preview.py -- "$out"
.venv/bin/python scripts/expansion/gallery.py --output "$out" --metal .build/oceania/metal
```

## 1.8.0 日系机队

在 1.8.0 源码及资源就绪后，以下命令可重建 767-300ER、五款日系涂装和对应 GLB。星悦标志的栅格化使用 librsvg 的 `rsvg-convert`。

```sh
.venv/bin/python scripts/expansion/b763.py
.venv/bin/python scripts/expansion/paint_japan.py --install
.venv/bin/python scripts/expansion/airlines.py
.venv/bin/python scripts/expansion/export_glb.py --catalog .build/japan/rows.json \
  --output outputs/Japan-Fleet/GLB
```

## 1.7.0 的首批扩展

从 v1.7.0 完整源码的根目录运行以下命令。配套资源包已包含 14 套新增装配和 41 款涂装所需的网格、遮挡数据及贴图。只需导出 GLB 时可跳过重建。

## 准备资源

使用 Python 3.11 或更高版本。发布时使用 Python 3.14.7、NumPy 2.5.4、Pillow 12.3.0 和 mapbox-earcut 2.1.0。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements-assets.txt
.venv/bin/python scripts/assets.py fetch
.venv/bin/python scripts/assets.py verify
```

离线恢复可在 `fetch` 后加 `--archive /path/to/Winglight-1.7.0-assets.tar.gz`。若沿用发布版资源，执行以下命令从应用目录生成 `outputs/Expansion/expansion.json`，然后直接进入导出步骤。

```sh
.venv/bin/python scripts/expansion/integrate.py --from-runtime --install
```

## 可选重建

请使用独立、干净的源码副本。脚本会直接写入 `Sources/Winglight/Resources`，并在 `.build/expansion/*/rows.json` 暂存待合并的涂装记录。完整重建使用 macOS、Xcode 命令行工具中的 Clang、支持 WebP 的 Pillow 和系统字体，包括 Arial 系列、Helvetica、华文黑体和 Apple SD Gothic Neo。字体、图像库或编译环境变化可能使结果与发布版校验值不同。

```sh
(
  set -e
  for model in a20n a21n a321 a339 a35k b38m b744 b748 e190
  do
    .venv/bin/python "scripts/expansion/$model.py"
  done
  for paint in a320neo a321neo a321ceo a332_alk a339_chh a339_ceb a339 \
               a359kal a35k a35kbaw b38m b77w e190
  do
    .venv/bin/python "scripts/expansion/paint_$paint.py"
  done
  .venv/bin/python scripts/expansion/paint_b787.py --rebuild
  .venv/bin/python scripts/expansion/integrate.py --install
)
```

- 两个 747 脚本同时生成涂装。A321neo 读取 A320neo 的涂装记录和发动机贴图。A330-900 的汇总脚本读取海航和宿务太平洋的输出。
- A330-200、A350-900、777-300ER 和两款 787 复用已有机体。777 与 787 的入口分别处理 7 款和 8 款涂装。
- 可单独运行某个脚本查看结果。完整合并需要 41 条记录，缺少记录时可运行不带参数的 `integrate.py` 查看待补组合。重绘后应从暂存记录合并，避免沿用旧的贴图摘要。

## 导出与验证

```sh
out=outputs/Expansion
.venv/bin/python scripts/expansion/airframe_check.py --complete --report "$out/Validation/geometry.json"
.venv/bin/python scripts/expansion/export_glb.py --catalog "$out/expansion.json" \
  --output "$out/GLB" --report "$out/Validation/export.json"
```

可用 Node.js 22.17 以上版本和 Blender 分别验证 glTF 格式、实际导入后的尺寸与风扇轴心。若 Blender 不在默认位置，可用 `BLENDER` 环境变量指定可执行文件。

```sh
mkdir -p .build/expansion/validator
cp scripts/expansion/validate.mjs .build/expansion/validator/
npm install --prefix .build/expansion/validator gltf-validator@2.0.0-dev.3.10
node .build/expansion/validator/validate.mjs outputs/Expansion/GLB
.venv/bin/python scripts/expansion/inspect_glb.py outputs/Expansion/GLB \
  --catalog outputs/Expansion/expansion.json --report outputs/Expansion/Validation/blender.json
```

这些检查不能证明实机工程精度或 UE5 实测兼容性。机体与涂装依据见 [上游材料及制作说明](../../ThirdParty/Expansion/) 和 [机队核对表](../../docs/EXPANSION_FLEETS.md)。模型含 GPL 素材，在 Unreal Engine 工程中使用前请核对[授权限制](../../docs/EXPANSION_RIGHTS.md)。
