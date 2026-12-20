# Airbus A350-1000 · Rolls-Royce Trent XWB-97

## Origin and licensing

This is a Winglight reconstruction of a passenger A350-1000 in a clean, gear-up
configuration. It uses the existing [FlightGear A350XWB-900 source](https://github.com/FGMEMBERS/A350XWB/tree/04da937ab1ba0b07dabfd71d91aa33eb38316b90/Models)
by Sbyx, Jormappapa and other contributors. The upstream
[README](../../Widebody/a350/README.md) specifies GPL v2 or later. See the
[original licence](../../Widebody/a350/COPYING). Winglight's new code and the
combined derivative use GPL v2. Keep the corresponding source, notices and
licence with redistributed models. Airline artwork has separate attribution.

The two input files are unchanged and already part of Winglight's source.

| File | SHA-256 |
|---|---|
| [A350XWB-900.ac](../../Widebody/a350/A350XWB-900.ac) | `3fed417dd0bb6f2e7afc7e9d25dd285d2b95a108c5aaf5cfd118f6406bd8985e` |
| [A350XWB-900.xml](../../Widebody/a350/A350XWB-900.xml) | `3a6b0227cc6ae50f5a07de529aa5081bd022d08c4b9a66eda6afb1f5fc3b26de` |

The Airbus and Rolls-Royce diagrams were consulted to determine dimensions and
visual references. Their graphics, photos and drawings are excluded from the model.

## Reference dimensions and adjustments

The primary reference is [Airbus A350 Aircraft Characteristics, Airport and Maintenance Planning, July 2026](https://mediaassets.airbus.com/pm_38_916_916746-gxtwm2qvq4.pdf?fileName=a350-aircraft-characteristics-airport-and-maintenance-planning.pdf).

- Section 2-2-0, figure 002-C01, PDF pp. 52–53. The overall plan-view length is
  73.79 m, span 64.75 m, body width 5.96 m and horizontal stabilizer span
  18.79 m. The aft wingtip station is 50.58 m from the nose. These are the
  selected envelope dimensions. The side elevation's 73.59 m does not include
  the last part of the horizontal tail. The
  [Airbus product page](https://www.aircraft.airbus.com/en/aircraft/a350/a350-1000)
  lists 73.78 m and 5.94 m. We prefer the more recent dimensioned plan for both.
- Section 2-7-0, PDF pp. 110 and 112. Passenger door centre stations are
  6.82, 23.30, 42.38 and 59.53 m aft of the nose. Two 32-edge body loops were
  separated in the original control cage. Seven forward and four aft
  635 mm window bays were built into the skin between the doors. This gives
  22 new panes with actual openings, for 142 cabin and door panes in total.
  Small station corrections place each pair of original door outlines on the
  selected stations. The original four fuselage atlas strips are remapped to
  the revised passenger runs. The remaining side windows and door glazing
  are inherited, so blanked windows and the exact layout can differ by airline.
- The wing and engine installation shifts separately from the cabin. The two
  Airbus plans specify 21.97 m versus 25.78 m for the intake station. Engine
  lateral offset is 10.50 m. Root chord, tip and inner trailing edge use a
  tapered correction. The inner fixed trailing edge grows by approximately
  0.30 m. The fairing and closed centre gear doors grow by one frame, with
  the change blended into the belly. [Mike Gerzanics, FlightGlobal, 6 July 2018](https://www.flightglobal.com/aircraft-programmes/2018/07/flight-test-airbus-a350-1000-takes-growth-in-its-stride/)
  describes these changes for the larger six-wheel main gear. The model has
  no deployed bogies or functioning landing gear.
- Section 2-12-0, PDF p. 187 and [Rolls-Royce Trent XWB technical data](https://www.rolls-royce.com/~/media/Files/R/Rolls-Royce/documents/civil-aerospace-downloads/trent-xwb-infographic.pdf).
  The same installation drawing covers both passenger versions. The external
  nacelle width is 3.94 m. Both rotors retain the donor's 22 separate blades
  and native spiral cone artwork. The fan swept diameter is 118 in (2.9972 m).
  Rotor alignment, lip, clearance, cowl position and surface materials are
  adjusted. Core internals and the blade profile are visual approximations.
- Section 2-10-0, PDF pp. 171–174. Beacon locations are estimated from the
  drawing, near stations 14.2 and 33.85 m. Navigation, strobe and landing lamps
  follow the final wing surfaces. Tail lighting uses the tailcone and the
  upper stabilizer skin. These are estimates without OEM photometric data.

## Build and scope

Run from the checkout root after installing the project's asset dependencies.

```sh
.venv/bin/python scripts/expansion/a35k.py
.venv/bin/python scripts/expansion/airframe_check.py a35k --report .build/expansion/a35k/qa.json
```

The build checks 13 dimensions on the rendered geometry within 0.005 m of the
chosen digital targets. This is a consistency check, not a physical tolerance.
The asset uses the common 16-float vertex format, metre coordinates and texture
slots 10 (wings) and 11 (paint). Cabin emission uses part 13. The shadow and
occlusion BVH is rebuilt from the final triangles. The nose, cockpit, gear-door
seams, wing sections, fairings, empennage contours and numerous surface details
retain upstream simplifications. Do not use these surfaces as OEM CAD or for
flight, maintenance or engineering calculations.
