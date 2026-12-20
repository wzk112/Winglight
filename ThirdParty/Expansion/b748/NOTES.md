# Boeing 747-8 Intercontinental (b748-genx)

## Source and attribution

The passenger exterior, lamp stations and all three paint schemes are from
[FirstOfficerDelta/747-8i, revision 008f79086c5c8cbf84cd5ee18ad65f532c63c054](https://github.com/FirstOfficerDelta/747-8i/tree/008f79086c5c8cbf84cd5ee18ad65f532c63c054).
The upstream [README](README), [README.md](README.md) and [GPL v2 license](LICENSE)
are retained here. The original files listed in [SHA256SUMS](SHA256SUMS) are
byte-identical to that revision. The imported exterior is Models/747-8i.ac.
The script reads the lamp offsets as data in Models/747-8i.xml.

Credits include Gijs de Rooy, Ivan Ngeow, Jentron, Syd Adams, Torsten Dreyer,
Markus Bulik, Grupo FGBr (Aurino das Neves, Isaias Prestes, Rick Britto and
Wagner Silva), John Williams and LincolnWorks. FirstOfficerDelta and
Cpt. FlightWings maintain the family in this fork. The pinned revision
credits Hornet for textures. E-Savageair is credited in the original
[Air China artwork notes](Models/Liveries/748I/CCA-Read-Me.txt).
Airline names and marks belong to the respective rights holders.

The 18-blade rotor and spinner use only the eng1fan and eng1fanb shapes from
[IskenderWang/787-family GEnx.ac, revision 02626b5b659d89b9399943ee167bbb0b46f0c871](https://github.com/IskenderWang/787-family/blob/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/GEnx.ac).
Source and credits are in [the base 787 directory](../../Widebody/b787/),
including [Authors.md](../../Widebody/b787/Authors.md). The source is GPL v2.
See [THIRD_PARTY.md](../../../THIRD_PARTY.md) for the full project notices.
The GEnx-2B rotor adaptation, inlet, duct and station corrections are implemented
in [the Winglight conversion script](../../../scripts/expansion/b748.py).

## Measurement references

- [Boeing 747-8 Airplane Characteristics for Airport Planning](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/747-8_Rev_E.pdf),
  D6-58326-3, Rev E, January 2026, §1.3, §2.2.2, printed page 2-5
  (PDF page 16), §2.3.2 and §2.5.2. The passenger model uses the published
  76.25 m overall length, 68.40 m span, 6.50 m body width and 21.99 m
  horizontal stabilizer span. The wing/body bulge is excluded from the
  cabin barrel measurement. The inner and outer engine lateral stations
  are 11.93 m and 21.18 m from the symmetry plane. Their inlet stations
  are 27.25 m and 35.86 m aft of the nose.
- [GE Aerospace GEnx](https://www.geaerospace.com/commercial/aircraft-engines/genx),
  engine comparison table for the -2B67B and description of its 18 fan blades.
  The modeled fan diameter is 104.7 inches, or 2.65938 m. The 3.20 m
  nacelle cross-section in the Boeing drawing is a distinct measurement.

## Reconstruction and limits

The conversion preserves the 747-8 passenger upper deck, raked wing tips,
four nacelles, chevrons, control surfaces and gear doors in flight position.
It removes interior duplicates and unreferenced vertices, subdivides the
body and cowls, matches the six windshield outlines to the skin openings
and projects the 247 source window patches onto the smoothed double-deck
shell. Window and door layouts can differ from individual aircraft.

All four fans have independent signed pivot centers. The 18-blade GEnx
donor is resized to the published fan diameter. The 747 spinner marking
is remapped to the replacement dome. The effective inlet throat, pylon
fit, vertical stations and detailed blade shape are visual approximations.
The source toe-in is removed to keep each rotor concentric during the
app's axial animation. No internal compressor or gear motion is simulated.

Navigation, strobe, tail, beacon, two pairs of landing lights and tail-logo
source locations are based on the original XML, then seated on the final
mesh with small outward offsets. Rear white wing lamp locations and logo
aim points are inferred. The sources supply no certified lamp photometry.
The script checks the stated digital dimensions, rotor diameters and
intake stations within 5 mm. These checks do not establish surveyed
surface accuracy, airworthiness or manufacturer CAD fidelity.

## Paints and reproduction

| Catalog ID | Upstream fuselage | Engine source |
| --- | --- | --- |
| b748-genx-CCA | CCA.png | CCA_turbofan.png |
| b748-genx-DLH | DLH_2018.png | DLH_2018-turbofan.png |
| b748-genx-KAL | KAL_fuselage.png | KAL_turbofan.png |

The files are original FlightGear atlases, including Lufthansa's 2018 scheme
and Korean Air's earlier design. They represent the illustrated versions,
including any inaccuracies in the source artwork. The Lufthansa XML uses
an underscore where the actual engine texture filename has a hyphen.
The script resolves this one spelling difference. Fuselage/fin, wings,
and engine atlases use sampler IDs 10, 11, 12. Their native sizes are
2048 × 1024, 1024 × 1024 and 1024 × 1024 respectively.

From the Winglight project root, with the asset dependencies installed, run

```sh
.venv/bin/python scripts/expansion/b748.py
.venv/bin/python scripts/expansion/airframe_check.py b748 --report .build/expansion/b748/qa.json
```

The resulting mesh, BVH and model metadata go into the application models
directory and the three catalog entries are staged in
`.build/expansion/b748/rows.json`.
