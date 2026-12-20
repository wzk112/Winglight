# Airbus A320neo exterior

## Source and license

The two original [FlightGear A320-family](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade) A320neo assemblies use the same [airframe](https://github.com/legoboyvdlp/A320-family/blob/fec1ecba767c8fffd145337b27012e89c01e3ade/Models/Fuselage/res/A320-216.ac) as the earlier A320, with selectable wing tips and separate engine assemblies. The A320neo model XML files here specify [A320-common.xml](https://github.com/legoboyvdlp/A320-family/blob/fec1ecba767c8fffd145337b27012e89c01e3ade/Models/A320-common.xml) and their respective engine XML. [fuselage.xml](https://github.com/legoboyvdlp/A320-family/blob/fec1ecba767c8fffd145337b27012e89c01e3ade/Models/Fuselage/fuselage.xml) loads the base hull. Those three common files are included unchanged in `ThirdParty/A320/`. [sources.json](sources.json) records the exact URLs, hashes and byte counts of all eight additional files, including the source engine textures.

Copyright © 2025 Josh Davidson, Jonathan Redpath, merspieler, Matthew Maring, Thorsten Herrmann and Semir Gebran. Aircraft XML files also carry individual credits, including © 2026 Josh Davidson (Octal450). The upstream [copyright notice](../../A320/README.copyright.md) specifies GNU GPL version 2 only. The [license](../../A320/LICENSE) and original files must accompany redistribution in accordance with that license. Airline and aircraft manufacturer marks remain the property of their respective owners. Livery provenance is separate from this airframe record.

## Assembly and measurements

From the project root with the base assets and Python dependencies present, run `.venv/bin/python scripts/expansion/a20n.py`. Pass `pw` or `leap` to build just that model.

The converter selects the source Sharklet surfaces, removes the alternative wingtip fences and optically transparent lamp bulbs, retains the closed gear doors, adds cockpit seals and evaluates the deployed position of the two landing light housings. It preserves the distinct PW1100G and CFM LEAP-1A intakes, internal stages, stationary and rotating blades, fan cones, exhausts, pylons, nacelles and reverser doors. Both use the full source rotors. The second blurred spinning discs are excluded. The original AC3D axis convention is transformed into Winglight coordinates in metres.

The primary dimensional reference is Airbus, [A320 Aircraft Characteristics – Airport and Maintenance Planning, July 2026](https://mediaassets.airbus.com/pm_38_916_916266-iujedqawwy.pdf?fileName=aca32001-jul-2026-2.pdf), SHA-256 `38ea27dbe76b510fb4fc83ae991f81732c5c28b2a29266f145a8356133876831`. No pages of the reference publication are redistributed.

| Airbus figure | Dimensions used in metres |
|---|---|
| 2-2-0-991-009-A01, sheets 1–2 | Length 37.57, span 35.80, horizontal tail span 12.45, fuselage width 3.95, fin above the fuselage crown 5.87, aft tip station 23.45 from nose, engine centres ±5.75, inlet station 11.14 |
| 2-12-0-991-046-A01 | PW1100G nacelle width 2.67, height 2.60, longitudinal extent 5.09 from 0.66 + 1.46 + 1.53 + 1.44 |
| 2-12-0-991-055-A01 | LEAP-1A nacelle width 2.60, height 2.52, longitudinal extent 5.44 from 0.67 + 1.58 + 1.98 + 0.23 + 0.98 |
| 2-3-0-991-032-A01 | Estimated lower nacelle station relative to the fuselage centreline from the jacked configuration, used for vertical placement only |

Each assembly has 16 numerical checks against final rendered triangles. A difference below 5 mm verifies conversion to the chosen reference dimensions. These results cannot establish the accuracy of surface profiles or any manufacturing tolerance.

## Materials, lighting and limitations

Slot 10 uses the original airframe UVs, 11 uses the relevant engine UVs, and 12 uses the original static elements atlas. Two folded strips at the top of the fin have their vertical coordinates refitted to the gradient on the surrounding paint. AC3D faces that collapse to one texel or a line would give a zero UV determinant during tangent generation. For these alone the script clamps out-of-range endpoints to the edge swatch and adds a local offset of 1/65536 of the UV extent. The painted cabin window masks use the existing A320 window strips on the shared UV layout. Individual blocked windows can differ.

The PW assembly uses the aft Wi-Fi fairing indicated in [JA212A's livery XML](../../Liveries/airbus-ANA.xml). The LEAP assembly omits both optional Wi-Fi fairings based on the side profile of JA201P, documented in the Peach livery references. These optional fairing choices reflect the two aircraft represented here and are independent of engine type on the real fleet.

Lamp stations use the upstream Sharklet-specific XML, Winglight's original A320 tail and logo setup and small surface clearance adjustments. The landing lamp housings remain deployed with emission switched separately. No measured lamp photometry, mechanical deployment, cabin interior, exact pylon shape or registration-specific engineering survey is claimed. Fan heights are estimated from the calibrated lower nacelle surfaces and original rotors. The intake, aerodynamic surfaces and other detail remain exterior visualization meshes.

For an independent mesh, BVH, lamp, symmetry and rotor check run `.venv/bin/python scripts/expansion/airframe_check.py a20n`.
