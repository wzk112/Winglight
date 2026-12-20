# Airbus A330-900 · Rolls-Royce Trent 7000

## Source and licensing

The exterior uses Winglight's existing GPL v2 FlightGear A330-300 fuselage,
glazing, controls, wing skins, fairings and tail surfaces. The source is
[JMaverick16/Airbus_A330, revision f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d](https://github.com/JMaverick16/Airbus_A330/blob/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/a330-300-main.ac).
The upstream team includes Josh Davidson (Octal450), Jonanthan Redpath,
J Maverick 16, merspieler, Matthew Maring, Andrea Vezzali and other contributors.
See the [original credits](../../Licenses/JMaverick16_Airbus_A330/README.md),
[license](../../Widebody/a330/LICENSE) and [source manifest](../../Widebody/manifest.json).
The SHA-256 of the [original AC3D file](../../Widebody/a330/a330-300-main.ac) is
`e5ea7b1bc0fcc45fcfea07117db44394068706ac3a690f2aa3b02916a8591652`.

The new reconstruction and script are supplied under Winglight's GPL-2.0-only
terms. No third-party A330neo mesh or commercial simulator package was imported.
Airbus, EASA and Rolls-Royce publications served as references. Their illustrations
and photographs are excluded from the model and package. Airline artwork has
separate provenance.

## Geometry and measurement choices

- [Airbus A330-900 product page](https://www.aircraft.airbus.com/en/aircraft/a330/a330-900)
  and [Airbus A330 Aircraft Characteristics, December 2026](https://mediaassets.airbus.com/pm_38_947_947445-4pkcw1ooov.pdf?fileName=ac-a330-dec-2026.pdf),
  section 2-2-0, pp. 7–8, PDF pp. 66–67, give the external dimensions.
  The model uses **63.69 m** overall length from the product page and plan view.
  The manual's side elevation gives **63.66 m**. The chosen interpretation
  retains the full plan-view horizontal stabilizer envelope. Span is 64.00 m,
  fuselage width 5.64 m, tailplane span 19.40 m and engine spacing 18.74 m.
- Section 2-3-0, pp. 5–6, PDF pp. 77–78, gives ground clearances for a level,
  jacked aircraft. The mesh takes the fuselage datum line as zero by subtracting
  6.50 m from the jacked values. This places the fin at 11.12 m above datum and
  the wingtip near 2.15 m. No landing gear is deployed. The published aircraft
  height on wheels is a different dimension.
- Section 2-12-0, pp. 19–20, PDF pp. 217–218, supplies the Trent 7000 installation.
  New lofts model rolled intake lips, ducts, fan cowls, bypass linings, primary
  nozzles, exhaust plugs, pylons and inboard strakes. Intake station is 21.05 m
  aft of the nose. The 2.71 m throat and 2.85 m fan diameter apply at different
  stations. The engine centre height of −2.45 m follows the approximate lower
  nacelle radius and jacked clearance.
- [EASA type certificate E.036, Issue 24, 9 June 2026](https://www.easa.europa.eu/en/downloads/7733/en),
  pp. 11–12, covers the Trent 7000 and gives the 2.85 m fan diameter. The count
  of 20 independently shaped blade positions per engine comes from visual
  inspection of [Rolls-Royce's Trent 7000 images](https://www.rolls-royce.com/products-and-services/civil-aerospace/widebody/trent-7000.aspx).
  A simplified Airbus installation illustration shows a different blade count.
  Blade curvature, spinner, internal backing, pylon and strake sections are
  visual approximations. The model does not include a functional compressor.
- The donor's complete engines, conventional winglets and winglet transitions
  are removed. New curved tips meet both cut wing sections along their original
  29-edge profiles. Section stations are estimated from the Airbus front and
  plan views with explicit 64 m span and 43.97 m aft tip station constraints.
  Inner wing sweep, dihedral, planform and tail geometry are adjusted. These
  are exterior render surfaces, with no claim of OEM airfoil or aerodynamic
  accuracy.
- Section 2-10-0, pp. 23–27, PDF pp. 187–191, informs the approximate lamp
  locations. Wing navigation and strobe emitters sit on the leading edge near
  the transition to the curved tip. The red beacons are projected from the
  illustrated stations to the outer skin. The landing and tail positions
  follow the model's actual housing surfaces. Emission points are offset
  about 3–9 cm for occlusion. Exact lamp coordinates and timing remain unverified.

## Rebuilding and checks

Prepare the original resource pack, including `a333-rr.mesh`, its JSON report and
`a333-windows.png`. From the project root run

```sh
.venv/bin/python scripts/expansion/a339.py
.venv/bin/python scripts/expansion/airframe_check.py a339 --report .build/expansion/a339/qa.json
```

The script validates the donor hash and generates `a339-rr.mesh`, `a339-rr.bvh`,
`a339-rr.json` and `a339-rr-windows.png`. The first five texture slots match the
A333 RR atlas layout. Slot 5 contains new engine and wingtip UVs for four
independently oriented sides. Slot 6 contains the clipped underbelly and closed
gear doors. The cockpit mask is cut into the donor geometry. The passenger
windows retain the A333 UV rows and reuse the A333 emission mask. This approximates
airline-specific window patterns and blocked windows. Some donor skin joints,
flat-colour UV islands and low-resolution markings remain visible in close-ups.

The generated mesh contains 235,675 triangles. Its checks compare dimensions against
the chosen digital targets within 5 mm. This bound applies only to the selected
mesh dimensions. It is not a physical tolerance. Independent QA checked mesh/BVH
identity, winding, UV assignments, lamp clearance and bilateral rotor centring.
