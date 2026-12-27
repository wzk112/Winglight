# Auckland and Melbourne airport fleet · December 2026

Winglight 1.9.0 adds 17 exterior models with embedded paint. The catalog and
`expansion.json` use the same IDs as the GLB filenames. The airframe stations,
engine centers, blade profiles, light anchors and ground positions are visual
estimates. No photograph, OEM drawing or airport asset is embedded.

## Airframes

Winglight generated the following exteriors from section curves, planforms and
station tables in `scripts/expansion/oceania.py`. The table gives design targets
in metres. The two Dash 8 models have different fuselages, nacelle positions
and rotors. The A380 has two window decks and four separate fan pivots.

| Type | Length | Span | Engine or blades per propeller |
|---|---:|---:|---|
| ATR 72-600 | 27.17 | 27.05 | PW127 · 6 |
| Dash 8-300 (Q300) | 25.68 | 27.43 | PW123 · 4 |
| Dash 8-400 (Q400) | 32.84 | 28.42 | PW150 · 6 |
| Saab 340B | 19.73 | 21.44 | CT7 · 4 |
| A220-300 | 38.70 | 35.10 | PW1500G |
| A380-800 | 72.72 | 79.75 | Trent 900 |

The 767-300F uses the [767-300ER exterior and wings](../b763/NOTES.md)
from FGMEMBERS/767-300 (GPL v3). Winglight fills the passenger windows,
removes their light emission, reprojects the skin and paints a cargo door.
The loading system, door mechanism and interior are omitted. The Qantas Freight
paint and underlying 767 geometry are separate assets with separate notices.

The other six combinations use the existing 787-8, 737 MAX 8, E190, 737-800,
A320neo and A321neo sources listed in [the rights index](../../../docs/EXPANSION_RIGHTS.md)
and [the project notices](../../../THIRD_PARTY.md). Winglight separates the
starboard MAX fin UVs for the Virgin script and combines the A321neo ACF door
layout with the PW assembly. The [MAX source caveats](../b38m/NOTES.md) still apply.

`scripts/expansion/apron.py` adds a separate static landing gear assembly
to parked exports. Axle positions, wheel sizes and struts are simplified.
The Mac renderer uses the in-flight configuration. The model geometry is
intended for airport visualization. It is unsuitable for engineering, stand
clearance certification, flight simulation or maintenance.

## Paint sources

- The silver fern, koru, kangaroo and airline lettering are adapted by Winglight
  from `ANZ2.png` and `QFA-100.png` by sriemmanuel787 / Naviat, FG-Liveries,
  GPL v2. See [original files, XML and credits](../paint_b789_oceania/NOTES.md).
- The gold Emirates titles use the retained `777-b7b3fcdb6924ef.png` from
  [franck-vmd / Boeing-777-Flightgear](https://github.com/franck-vmd/Boeing-777-Flightgear/blob/821f2d9cf77cf3953c1b28df46a32740c77c73d4/Models/Liveries-300ER/AFR1emirates.png),
  GPL v2. The Virgin script uses `boeing-VOZ.png` from
  [YV3399 / 737-800YV](https://github.com/YV3399/737-800YV/tree/9d967d89dd2ee0ae1bf01d00c49839a574aa9da5),
  GPL v2. Both source textures are in the versioned resource archive.
- The remaining graphics, curves and lettering are drawn in
  `scripts/expansion/paint_oceania.py`. Existing paint bases, engines, wings,
  masks and details are documented under [787-8](../japan/NOTES.md),
  [A320neo](../paint_a320neo/NOTES.md), [A321neo](../paint_a321neo/NOTES.md),
  [MAX 8](../paint_b38m/NOTES.md) and [E190](../paint_e190/NOTES.md).
  Exact texture names and checksums are recorded in the catalog. Rendering
  uses local fonts. No font binaries are supplied.

Original notices, copyright and licensing terms remain in effect. All marks
belong to their owners. No airline or manufacturer endorsement is implied.

## Identifications and limitations

Registration references include
[ZK-MVA](https://commons.wikimedia.org/wiki/Category:ZK-MVA_(aircraft)),
[ZK-NEA](https://commons.wikimedia.org/wiki/Category:ZK-NEA_(aircraft)),
[VH-OQA](https://commons.wikimedia.org/wiki/Category:VH-OQA_(aircraft)),
[A6-EVA](https://commons.wikimedia.org/wiki/Category:A6-EVA_(aircraft)),
[VH-QOA](https://commons.wikimedia.org/wiki/Category:VH-QOA_(aircraft)),
[VH-ZLA](https://commons.wikimedia.org/wiki/Category:VH-ZLA_(aircraft)),
[VH-EFR](https://commons.wikimedia.org/wiki/Category:VH-EFR_(aircraft)),
[VH-X4B](https://commons.wikimedia.org/wiki/Category:VH-X4B_(aircraft)),
[VH-VKA](https://commons.wikimedia.org/wiki/Category:VH-VKA_(aircraft))
and [VH-8IA](https://commons.wikimedia.org/wiki/Category:VH-8IA_(aircraft)).
These are type and scheme references. Individual registrations, engines,
colours and small markings have not all been independently verified.

Rex 737-800 and [Qantas Freight 767-300F](https://en.wikipedia.org/wiki/Qantas_Freight)
represent earlier operations. The DHL, Tasman Cargo and FedEx designs are
illustrative, without individual registrations. Tasman Cargo uses a DHL scheme
with additional titles. Catalog codes such as QLK and DHL identify brands here.
They do not establish a specific operator, current route or airport assignment.
