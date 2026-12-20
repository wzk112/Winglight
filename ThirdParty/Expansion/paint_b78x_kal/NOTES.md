# Korean Air 787-10 · HL8515

## Subject

[HL8515](https://airport-data.com/aircraft/HL8515) is a Korean Air Boeing 787-10, serial 66878, built in 2024, powered by two General Electric GEnx-1B engines. The [airframe photo index](https://commons.wikimedia.org/wiki/Category:HL8515_(aircraft)) independently identifies the aircraft. Winglight uses its existing b78x-genx assembly.

The paint study depicts the light blue 2024 scheme. The side view by [FerryPNL, Incheon, 2 October 2024](https://airport-data.com/aircraft/photo/001848138) guided the stripe, title, registration, tail roundel, flag and nacelle badge positions. No photo pixels are in the paint kit or delivered textures. There is no claim that this matches an aircraft after a later repaint.

## Sources and license

The generated derivative textures use GPL v2. See the root LICENSE, THIRD_PARTY.md and ThirdParty/Licenses for notices. Airline and manufacturer trademarks remain the property of their owners.

- [787-10 neutral exterior paint kit](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/787-10.png), stored here as 787-10.png. [GEnx neutral nacelle atlas](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/Liveries-engines/GEnx.png) and [wing atlas](https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/wings.png) already in the application. IskenderWang, Marsdolphin, Pilot2938, Nicolás Castellán, Naviat and contributors in ThirdParty/Widebody/b787/Authors.md. GPL v2.
- [A330-300 Korean Air livery](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A333PW/KAL.png) by JMaverick16/Airbus_A330 contributors, GPL v2. The English wordmark outline was isolated from the library asset 330-7ffc2e39a0ede0.png and recoloured.
- [737-800 Korean Air livery](https://raw.githubusercontent.com/YV3399/737-800YV/9d967d89dd2ee0ae1bf01d00c49839a574aa9da5/Models/Liveries-800/KAL.png) by YV3399/737-800YV contributors, GPL v2. The SkyTeam and Korean lettering were isolated from the library asset boeing-KAL.png. The Korean Air taegeuk symbols and flag were redrawn.

## Reproduction and precision

Run `.venv/bin/python scripts/expansion/paint_b78x_kal.py` from the project root on macOS with the baseline mesh and textures present, clang on PATH, Pillow, NumPy, and the system supplemental Arial fonts. The script checks four source file hashes, compiles a local CPU rasterizer, and bakes both designs through the actual 787-10 triangles into their native UV islands. The nacelle emblem placement uses the measured outer GEnx cowl UV coordinates. The wing texture is unchanged. No font file is redistributed.

Generated files are ex-b78x-KAL.png (8192 × 8192) and ex-b78x-KAL-engine.png (4096 × 4096). Canvas dimensions refer to the native templates. Source wordmark and secondary decals have lower effective resolution. Positions, design curves, lettering, livery colours and paint edge widths were estimated visually. Both sides were checked in a local CPU projection using actual model UVs. Port-side reference dimensions are reflected for starboard with reading direction preserved. Small access markings, window arrangement, door positions, antennae, underside and engine detail retain the FlightGear model's approximations. No approved airline paint drawing or calibrated colour chart was available.
