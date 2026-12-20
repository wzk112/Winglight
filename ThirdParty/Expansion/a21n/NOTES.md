# Airbus A321neo exterior

## Sources and license

The dedicated A321neo airframe comes from [FGMEMBERS/A320neo at 2b867a721e2bed334fdc47bfed7ae6d9e55e5004](https://github.com/FGMEMBERS/A320neo/tree/2b867a721e2bed334fdc47bfed7ae6d9e55e5004). [COPYING](COPYING) contains the GNU General Public License version 2. The original [author field](A320neo-common.xml) credits Narendran, Malik, Jon A. Ortuondo (Bicyus), Fabio Nicotra (Artix) and the A320-family project. The [A321neo model declaration](A321neo.xml) also credits Bicyus (Jon Ortuondo). [manifest.json](manifest.json) lists the unmodified files, exact URLs, SHA-256 digests and byte counts. The included stock A321neo artwork serves as a UV reference. The exported airline paint is assembled independently.

The two engine models and their original textures come from [legoboyvdlp/A320-family at fec1ecba767c8fffd145337b27012e89c01e3ade](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade), copyright © 2025 Josh Davidson, Jonathan Redpath, merspieler, Matthew Maring, Thorsten Herrmann and Semir Gebran. The [copyright notice](../../A320/README.copyright.md) specifies GNU GPL version 2 only. See [engine sources](../a20n/sources.json), [engine notes](../a20n/NOTES.md) and [license](../../A320/LICENSE). Keep the source, conversion scripts, original attribution and applicable license texts with distributions. Airline artwork and its attribution are recorded separately in [paint_a321neo](../paint_a321neo/). Airline and manufacturer marks belong to their owners.

## References and geometry

The dimensional source is Airbus, [A321 Aircraft Characteristics – Airport and Maintenance Planning, July 2026](https://mediaassets.airbus.com/pm_38_916_916230-7u6neg4lfg.pdf?fileName=aca32101-jul-2026.pdf), SHA-256 `50ae7a11b9834cbb1b0f8b862fcb6e85aa7817e77596cd12903033e81456d40d`. The planning document was consulted for measurements only. No pages are redistributed.

| Reference | Applied values in metres |
|---|---|
| §2-2-0, pp. 6–9 | Length 44.51, span 35.80, horizontal tail span 12.45, forward fuselage width 3.95, engine centres ±5.75, inlet station 15.40 from nose, rear wingtip station 27.72, sharklet rise 2.43 |
| §2-7-0, pp. 3, 6–7 and 9 | Standard four-pair door centre stations 5.02, 13.84, 24.79 and 36.58 from nose |
| §2-7-0, pp. 5, 8–9 | Cabin Flex (ACF) stations 5.04, 18.70, 19.54, 26.82 and 36.47, with 0.84 between adjacent overwing exits |
| §2-7-0, pp. 6–9 | Main door opening 0.81 × 1.85, intermediate door 0.76 × 1.52, overwing opening 0.57 × 1.04 |

The converter reads the A321neo fuselage, sharklets, wings and both stabilizers from the [model hierarchy](Models/A321neo.xml). It separates the cockpit panes by original AC3D material, removes near-coincident inward-facing nose faces and duplicate fairing backfaces, smooths the shell and belly and calibrates the finished dimensions. The production A320neo-family CFM LEAP-1A or Pratt & Whitney PW1100G mesh replaces the early simulator's engine. The two fans have independent signed pivots. The A321neo reference sets inlet position and lateral spacing. Vertical placement uses the common A320neo nacelle adjustment relative to the body centre.

| Assembly | Cabin exit arrangement | Engine | Operator references |
|---|---|---|---|
| `a21n-leap` | Four pairs | CFM LEAP-1A | China Southern [B-303G](https://www.airliners.net/photo/China-Southern-Airlines/Airbus-A321-253N/8214865) |
| `a21n-pw` | Four pairs | PW1100G | ANA [JA131A](https://commons.wikimedia.org/wiki/Category:JA131A_(aircraft)), Air China [B-1067](https://commons.wikimedia.org/wiki/Category:B-1067_(aircraft)) |
| `a21n-leap-acf` | Two pairs of main doors, two pairs of overwing exits and one pair of intermediate doors aft of the wing | CFM LEAP-1A | Peach [JA901P](https://commons.wikimedia.org/wiki/Category:JA901P_(aircraft)), [Jetstar Australia](https://www.jetstar.com/au/en/about-us/our-fleet) |

These are reference airframes for configuration selection. Individual registrations, livery dates, placards and optional equipment may vary. Both cabin configurations use surface-fitted geometric seals, handles and sight glasses. ACF uses additional surface-mounted pane meshes over the closed standard door locations and painted plugs in two former window bays on each side. The original closed shell remains beneath this conversion. The emitted cabin mask comes from the glazing geometry. The cargo-door shell, small protrusions, pane count and local surface joints remain approximate. The exterior is static with retracted gear. No opening doors, detailed cabin, LR fuel-system differences, measured photometry or engineering-grade aerodynamic surfaces are supplied.

Wingtip, beacon and landing lamp positions start from upstream XML and are projected to the actual triangle surface with small stand-offs. Wingtip flash and navigation centres are separated. Tail light, logo lamp and target locations are visual estimates based on the mesh. Slot 10 maps the custom fuselage, fin and sharklet artwork, 11 the engine atlas and 12 the original wing texture. The horizontal stabilizer uses a neutral finish. Degenerate atlas samples are expanded locally for tangent generation.

## Reproduction and validation

From the project root, with the project's Python dependencies installed, run the following.

```sh
.venv/bin/python scripts/expansion/a21n.py
.venv/bin/python scripts/expansion/airframe_check.py a21n --report .build/expansion/a21n/check.json
```

The converter uses the shared engine geometry functions in `a20n.py` and the UV layout in `paint_a321neo.py`. It checks seven dimensions on the final triangles to within 5 mm of the selected nominal values. The independent check covers both fan axes, lamp clearance, left and right wing sections, UV coverage, triangle normals and exact BVH contents. These digital checks do not establish manufacturing tolerances or complete airframe accuracy.
