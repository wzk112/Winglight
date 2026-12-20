# Boeing 747-400 passenger exterior

## Source and licence

The files named in [SHA256SUMS](SHA256SUMS) are unchanged inputs from
[FGMEMBERS/747-400 at 887ff4746c373e7167e664457200165fb6dfaa22](https://github.com/FGMEMBERS/747-400/tree/887ff4746c373e7167e664457200165fb6dfaa22).
The source paths are preserved. Gijs de Rooy is the main developer.
See [AUTHORS](AUTHORS), [747-400-set.xml](747-400-set.xml) and the upstream GNU GPL v2
[COPYING](COPYING). The CCA and DLH livery XML files identify the airlines
without individual painter credits.

The Pratt & Whitney variant also uses the existing
[JMaverick16/Airbus_A330 at f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d)
`Models/pw4000.ac`, `Models/pw_extra.png`, `Models/pw_fan.png` and
`Models/pw_inside.png`. See the existing [licence and contributor notes](../../Licenses/JMaverick16_Airbus_A330/)
(GPL v2, Josh Davidson/Octal450 and other contributors), the [manifest](../../Widebody/manifest.json)
and the app's existing A330-200 PW texture set.

The converted models and artwork remain under GNU GPL v2.
Keep the licence, credits and corresponding sources with redistributions.
Airline trademarks belong to their owners. The references below informed
dimensions and markings. Their photographs and documents are excluded from the assets.

## Aircraft selection

| Winglight model | Airline and registration | Evidence |
| --- | --- | --- |
| `b744-cf6` | Lufthansa D-ABVA “Berlin”, historical blue and yellow tail, four GE CF6-80C2B1F engines | [Aircraft and engines](https://www.airport-data.com/aircraft/D-ABVA), [photograph dated 16 August 2005](https://commons.wikimedia.org/wiki/File:D-ABVA_B747-430_Lufthansa_FRA_16AUG05_(6546306511).jpg), [registration history](https://commons.wikimedia.org/wiki/Category:D-ABVA_(aircraft)) |
| `b744-pw` | Air China B-2447, four Pratt & Whitney PW4056 engines | [Aircraft and engines](https://www.airport-data.com/aircraft/B-2447), [photographs](https://commons.wikimedia.org/wiki/Category:B-2447_(aircraft)) |

The two liveries represent documented combinations. They do not establish current fleet status.

## Dimensions

[Boeing D6-58326-1, Rev F, December 2024, section 2.2.1, printed page 2-14](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747-400_Rev_F.pdf)
gives overall length 70.67 m, fuselage length 68.63 m, full-fuel span
64.92 m, forebody width 6.50 m, horizontal tail span 22.17 m and
horizontal tail aft station 69.85 m. The width check uses the cylindrical
forebody ahead of the wider wing fairing.

| Engine | Inboard / outboard inlet from nose (m) | Offset from centreline (m) | Cowl width (m) | Fan diameter (m) |
| --- | --- | --- | --- | --- |
| CF6 | 23.01 / 32.16 | ±11.68 / ±21.00 | 2.84 | 2.362 |
| PW4000 | 23.24 / 32.41 | ±11.68 / ±21.00 | 2.79 | 2.3876 |

Inlet locations and widths follow the same Boeing drawing. Fan diameters follow
[GE Aviation AE-44037B, June 2014, p. 2](https://www.geaerospace.com/sites/default/files/datasheet-CF6-80C2.pdf)
and [Pratt & Whitney's 94-inch PW4000](https://www.rtx.com/prattwhitney/products/commercial-engines/pw4000-94).

## Winglight modifications and limitations

- Converted the flying exterior with closed gear doors. Removed interior parts, triangulated and smoothed selected surfaces, fitted the station and span references and aligned the rudder and radome seams.
- Preserved the original 747 CF6 mesh for Lufthansa. Adapted the A330 PW4000-100 donor to the PW4000-94 inlet, fan, cowl and mounting dimensions for Air China. Adjusted pylon attachments, reshaped the ducts, separated four rotor axes and added dark geometry behind the fan roots. Engine height follows the source XML. Pylon contours, the PW4056 profile, blades and exhaust detail are approximate.
- Repaired texture coordinates for the radome, nose gear doors, cargo door, APU fairing, wing repeats and hidden hinge surfaces. Projected the replacement PW nacelles onto grey areas of the CCA engine artwork. Removed red drawing guides and white cargo door blocks on CCA. Replaced the leftover TD letters on both sides of the DLH tail with VA, following the photograph.
- Generated the shared two-deck night mask from common window pixels in the 4096 × 1024 skins. The illuminated panes are a visual approximation. Lamp positions use the XML and mesh surface intersections, with wingtip lenses fitted to the mesh. Light photometry and timing are unverified.
- Scale checks cover selected dimensions. These visual models are unsuitable for engineering or flight performance calculations.

## Rebuild

From the repository root, with the original Winglight A330-200 PW resources
and catalogue available, run `.venv/bin/python scripts/expansion/b744.py`.
The [script](../../../scripts/expansion/b744.py) checks the pinned inputs
and existing engine textures, writes both model sets, `b744-windows.png` and
`ex-b744-*.png`, then writes two catalogue entries in
`.build/expansion/b744/rows.json`. The separate expansion integration
and GLB export steps consume these results.

The generated mesh uses metres with positive X to starboard, Y up and Z aft.
`engineCenters` contains four signed XY pairs from port to starboard.
`engineZ` records the rotor centres in the same order. Vertex colour XY
stores the corresponding axis for parts 6 and 8. Atlas index 10 starts at
the first entry in each row's `textures` array.
