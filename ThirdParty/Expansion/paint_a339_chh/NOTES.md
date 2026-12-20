# Hainan Airlines A330-941, B-32MU

The fuselage and fin show the standard Hainan scheme photographed at Beijing Capital in November and December 2025. The 2026 SPDB Financial Leasing special artwork is outside this version.

## Paint sources

- [FlightGear A330-343 neutral atlas](https://github.com/JMaverick16/Airbus_A330/blob/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/343_blank.png) is included here as `343_blank.png`. SHA-256 `93ca24e8e3043eee1ec7e31dae78af09f2b4506409f6d9e104faef3e7ba969db`.
- [FlightGear A330-243 Hainan livery](https://github.com/JMaverick16/Airbus_A330/blob/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A332RR/CHH.png) is the existing Winglight asset `330-91ed52106ddbe9.png`. SHA-256 `128253945bffdd13169f74f433fda9ca4795f38a271e281197c6013529a16a25`. The tail emblem and four Chinese glyphs are adapted from this image. B-6116, its fuselage ribbons and its short cabin layout are excluded.
- Both source atlases are 2048 × 1024, GPL v2, from [JMaverick16/Airbus_A330 at f016c7c](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d). Texture credits include J Maverick 16, Andrea Vezzali and Matthew Maring. Livery credits include Chris M., Narendran Muraleedharan, Ahmet Erfkemper, Enrico Castaldi, J Maverick 16, Gary Brown, Baptiste Campion and others. See `ThirdParty/Licenses/JMaverick16_Airbus_A330/{README.md,LICENSE}` for the upstream notices. No individual author is named in CHH.xml.
- Changes and the resulting main atlas are under GPL v2. Airline and manufacturer marks remain with their owners. No airline endorsement is implied.

## Reference check

- [Airbus November 2026 Orders and Deliveries](https://mediaassets.airbus.com/pm_38_947_947739-h1goby9oq3.xlsx?fileName=orders-and-deliveries-november-2026.xlsx), Worldwide worksheet, HAINAN AIRLINES, cells BC313–BE313. Airbus lists the A330-900 in Hainan's fleet.
- [B-32MU at PEK, 17 November 2025](https://commons.wikimedia.org/wiki/File:B-32MU%40PEK_%2820251117163226%29.jpg), [18 November 2025](https://commons.wikimedia.org/wiki/File:B-32MU%40PEK_%2820251118081016%29.jpg), and [9 December 2025](https://commons.wikimedia.org/wiki/File:B-32MU%40PEK_%2820251209081403%29.jpg). The port titles read 海南航空. The starboard titles run from nose to tail and read 空航南海 when viewed from the right. Both English titles read left to right. These photographs are visual references only. No photographic pixels are used in the artwork.
- [Other appearances of B-32MU](https://commons.wikimedia.org/wiki/Category:B-32MU_(aircraft)) include the later promotional livery.

## Regeneration and limitations

Run `.venv/bin/python scripts/expansion/paint_a339_chh.py`. It writes `Sources/Winglight/Resources/Liveries/ex-a339-chh.png` at 4096 × 2048. New red and gold sweeps, door outlines, emblem accents, registration and Latin lettering are drawn on a double-size working canvas. Inherited panel details, cabin windows, Chinese lettering and tail motif retain the source atlases' detail limits. The Latin lettering uses a raster rendering of local Arial Bold or Liberation Sans Bold, with no font files embedded. Different fonts or software versions can change the raster digest. Window layout, stencils, logo proportions, typography and colours are approximations. The engine and tip atlas is produced separately by the A339 paint team.

The two original skin islands were checked in a CPU rendering of the generated `a339-rr.mesh` using `scripts/expansion/paint_b77_kernel.py`. This check concerns the livery and UV orientation and does not measure airframe dimensions or verify a UE5 import.
