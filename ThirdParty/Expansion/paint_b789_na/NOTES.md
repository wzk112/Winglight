# 787-9 · Aeroméxico and WestJet

The two repaints use the existing GEnx-1B assembly and the original airframe UV islands. The selected references are Aeroméxico XA-ADG (Guadalupe, traditional eagle-and-ribbon scheme) and WestJet C-GUDH (Clive Beddoe, fleet number 901). These are visual adaptations. They do not establish the current paint or registration of any airframe.

## Rebuild

Run `.venv/bin/python scripts/expansion/paint_b789_na.py` on macOS with the repository assets restored, Xcode command-line tools, and the system Arial family. It reuses the 787-9 triangle rasterizer and geometry helpers from `scripts/expansion/paint_b789_cn.py`. The source logo and reference files are stored in this directory. The two body atlases retain the neutral template's 8192 × 8192 resolution, and the WestJet engine atlas uses 4096 × 4096. Some logo and small decal elements originate in 2048 × 2048 source art. The Aeroméxico cowl remains the stock white GEnx paint. The blade, wing and geometry files remain unchanged.

## Artwork and licenses

- [IskenderWang and 787-family contributors](https://github.com/IskenderWang/787-family/tree/02626b5b659d89b9399943ee167bbb0b46f0c871/Models), GPL v2. The source files include `Models/787-9.png`, `Models/wings.png`, and `Models/Liveries-engines/GEnx.png`. Original author credits and terms are retained in `ThirdParty/Widebody/b787` and `ThirdParty/Licenses/IskenderWang_787-family`.
- [Aeromexico GeoFS livery](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/aeromexico.webp), no individual credit in the [upstream index](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/livery.json). Used for the eagle and logotype, small flag, SkyTeam and Dreamliner details. Native doors replace source door markings. Affected lettering was repaired. The red ribbon and blue tail sweep were drawn over the actual airframe in metre coordinates.
- [WestJet GeoFS livery by Ivan Dmitriev](https://github.com/kolos26/GEOFS-LiverySelector/blob/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/westjet.webp). Used for the flag, Dreamliner decal, lettering and layout reference. Wordmark outlines, bilingual inscriptions, the horizontal sweep, maple leaf, and nacelle undersides are rebuilt to follow the WestJet references. The donor registration and fleet number are not reused.
- The GeoFS-LiverySelector repository states the MIT license, copyright 2022 kolos26. The notice is included in `LICENSE-GEOFS`. The generated FlightGear-derived textures are supplied under GPL v2 with those attributions preserved. Airline names and marks remain with their respective owners.

## Aircraft evidence and limitations

- [Aeroméxico XA-ADG, serial 44426](https://www.airport-data.com/aircraft/XA-ADG.html) identifies Boeing 787-9, GE GEnx-1B. [2018 left-side reference by Ronald](https://image.airport-data.com/aircraft/001817008.jpg) and [GE's 787 fleet announcement](https://www.geaerospace.com/news/press-releases/commercial-engines/aeromexico-selects-genx-engines-its-boeing-787-dreamliners).
- [WestJet C-GUDH, serial 64974](https://www.airport-data.com/aircraft/C-GUDH.html) identifies Boeing 787-9, GE GEnx-1B. [WestJet's fleet information](https://www.westjet.com/en-ca/aircraft/boeing-787-9-dreamliner), [starboard inscription and engine reference by Ronald](https://image.airport-data.com/aircraft/001827058.jpg), and [port-side livery reference on sister ship C-GKKN by Chris Holteby](https://image.airport-data.com/aircraft/001548430.jpg).
- The photographs were consulted for appearance only. No photo pixels are in the delivered artwork. Colours, inscription weights, gradients, cowl edge, wing markings, individual window closures and small maintenance markings are approximations. The orthographic checks verified the legibility and orientation of both sides on the native mesh without simulating the final lighting.
