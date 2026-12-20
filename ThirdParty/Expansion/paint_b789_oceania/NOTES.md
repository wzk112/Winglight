# 787-9 Air New Zealand and Qantas

| Aircraft | Source artwork | Model | Generated native 4096 × 4096 atlas |
|---|---|---|---|
| Air New Zealand ZK-NZF, black and white silver fern | [ANZ2.png](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9/ANZ2.png) and [ANZ2.xml](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9/ANZ2.xml) | b789-trent, Rolls-Royce Trent 1000 | ex-b789-ANZ.png |
| Qantas VH-ZNJ, centenary scheme | [QFA-100.png](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9/QFA-100.png) and [QFA-100.xml](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9/QFA-100.xml) | b789-genx, GE GEnx-1B | ex-b789-QFA.png |

## Sources and permissions

The two legacy 4096 × 4096 PNG files and corresponding XML files beside these notes are unmodified copies by sriemmanuel787 / Naviat from [FG-Liveries at eae9eaf1d079afd4a558ad115209d25cf9346205](https://github.com/sriemmanuel787/FG-Liveries/tree/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9). Their [GPL v2 license](../../Licenses/sriemmanuel787_FG-Liveries/LICENSE) is retained.

The native 8192 × 8192 paint base [Models/787-9.png](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/787-9.png), 787-9 geometry, [wing](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/wings.png), [Trent 1000](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-engines/Trent1000.png) and [GEnx](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-engines/GEnx.png) assets come from IskenderWang/787-family at 02626b5b659d89b9399943ee167bbb0b46f0c871. See [authors](../../Widebody/b787/Authors.md) and [Winglight attribution](../../../THIRD_PARTY.md). Both derived paint atlases remain under GPL v2. Trademarks and logos belong to their respective owners.

## Generation and accuracy

Run `.venv/bin/python scripts/expansion/paint_b789_oceania.py` from the project root with the original Winglight 1.5.2 assets. The script verifies the original paints, samples each native UV triangle in airframe coordinates, and transfers the two sides and fin separately. It removes legacy window rows and realigns the upper artwork, registration, lower fuselage and rear-door details. The detailed native 787-9 paint template is reduced to 4096 × 4096 for the composite. Both aircraft reuse the standard white nacelle and wing textures. Neither source XML supplies a registration or an engine code. The aircraft markings on the source PNGs were used to identify these registrations, and the engine families were checked separately.

References consulted for the registration, engine family, appearance and side-specific orientation only include [ZK-NZF](https://airport-data.com/aircraft/ZK-NZF), [VH-ZNJ](https://airport-data.com/aircraft/VH-ZNJ), [Australian Aviation on the Qantas centenary aircraft](https://australianaviation.com.au/2019/10/qantas-unveils-boeing-787-9-painted-in-centenary-livery/) and [the Air New Zealand 787-9](https://australianaviation.com.au/2014/12/air-new-zealand-tops-up-787-order-with-two-more-aircraft/). No photograph is incorporated into the generated artwork.

The source paints target an older mesh with different doors, windows and seams. The sweep, fronds under the exit, belly artwork, fin markings and leading edges are reconstructed approximations. Small labels and local door outlines may vary. The standard airframe and engine assemblies are not registration-specific mechanical replicas.
