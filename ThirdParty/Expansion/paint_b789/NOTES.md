# Winglight 787-9 · American Airlines and common staging

## N835AN

[FlightAware's registration record](https://www.flightaware.com/resources/registration/N835AN) identifies N835AN as a 2018 Boeing 787-9 with GE GEnx engines. The scheme was compared to the [N835AN side photograph](https://commons.wikimedia.org/wiki/File:American_Airlines_787-9_(2-1_crop).jpg) showing the American title and flag stripes. The image was used as a visual reference only. No photograph pixels are in the product.

The new drawing reuses the native 787-9 door, window, surface and seam layout, repositions American's title and eagle emblem on each side individually, and paints the stripe continuation below the common 787 fin. The coloured surfaces are baked in physical coordinates through the current 787-9 triangles. The native 787-8 fin and rudder UV layout matches this model. The nacelle artwork is common to the upstream GEnx model. The carrier's title and symbol are extracted separately to avoid transplanting short-body doors. The 8192 × 8192 output atlas is a composite. Source lettering has lower effective resolution. The US registration is relettered, and small stencils, aircraft-specific options, windows, wing markings, exact colours and alignment of the aft stripes are approximate.

## Inputs and rights

This adaptation uses GPL v2 assets and is supplied under GPL v2. See the root LICENSE, THIRD_PARTY.md and ThirdParty/Licenses. All airline and manufacturer marks remain the property of their owners. The upstream files are already part of the Winglight resource bundle. Their original SHA-256 values are in the generated row and the paint recipe.

- IskenderWang, Marsdolphin, Pilot2938, Nicolás Castellán, Naviat and [787-family contributors](../../Widebody/b787/Authors.md), revision [02626b5](https://github.com/IskenderWang/787-family/tree/02626b5b659d89b9399943ee167bbb0b46f0c871). The [787-9 blank](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/787-9.png) is 787-79f92d8e8c83d8.png. [787-8 Airframe](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-8/GEnx/AAL.png) supplies the fin, flag and palette from 787-da3c72e0b22274.png. [GEnx engine](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-engines/AAL.png) and [wings](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/wings.png) are reused unchanged.
- franck-vmd and Boeing-777-Flightgear contributors, revision [821f2d9](https://github.com/franck-vmd/Boeing-777-Flightgear/tree/821f2d9cf77cf3953c1b28df46a32740c77c73d4). [American wordmark and eagle](https://raw.githubusercontent.com/franck-vmd/Boeing-777-Flightgear/821f2d9cf77cf3953c1b28df46a32740c77c73d4/777-VMD/Models/Liveries-300ER/AFR1american.png) from 777-71bc36fbca6e3f.png.

## Reproduction

From the project root with the base resource pack, a macOS C compiler, and the Python dependencies listed in scripts/requirements-assets.txt, run `.venv/bin/python scripts/expansion/paint_b789_aal.py` to bake American only. This uses the projection helper in paint_b78x_kal.py. Both sides were inspected by sampling the atlas through the aircraft mesh.

To rebuild and stage all eight 787 paints, run `.venv/bin/python scripts/expansion/paint_b787.py --rebuild`. Without the flag, the script validates and stages the already baked assets in .build/expansion/paint_b789/rows.json. The other families of artwork have separate source and reference notes linked below.

- [China Southern and Shanghai Airlines](../paint_b789_cn/NOTES.md)
- [Aeroméxico and WestJet](../paint_b789_na/NOTES.md)
- [Air New Zealand and Qantas](../paint_b789_oceania/NOTES.md)
- [Korean Air](../paint_b78x_kal/NOTES.md)
