# Cebu Pacific A330-900 (RP-C3908)

## Paint sources and permissions

The generated artwork adapts two textures from the FlightGear Airbus A330 project, revision [f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d). The project distributes its artwork under GNU GPL v2. The [original credits](../../Licenses/JMaverick16_Airbus_A330/README.md) name J Maverick 16, Andrea Vezzali, Matthew Maring and the livery contributor group. Individual texture authors are not specified in the CEB XML. See [the retained license](../../Widebody/a330/LICENSE).

* [343_blank.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/343_blank.png) is retained here under its original name. SHA-256 `93ca24e8e3043eee1ec7e31dae78af09f2b4506409f6d9e104faef3e7ba969db`. It supplies UV islands, door markings, surface detail and glazing on the 2048 × 1024 exterior paint kit.
* [CEB.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A333RR/CEB.png) is the existing Winglight A333 CEB texture `330-fa6ad0160cff1b.png`. SHA-256 `6381170032a9b511b2c79c144123cc2bcff1b8cbf50e15525e21ae3f77c4926f`. Only the two small Philippine flags were transferred from that earlier scheme.
* The Blue Cebu Pacific lettering and the white, yellow, turquoise and sky-blue sweeps are redrawn with cubic paths in [paint_a339_ceb.py](../../../scripts/expansion/paint_a339_ceb.py). The script and paint adaptation follow GPL-2.0-only. Marks remain the property of the respective rights holders. No endorsement or trademark clearance is implied.

## References

* [Airbus, Cebu Pacific receives first A330neo](https://www.airbus.com/en/newsroom/press-releases/2021-11-cebu-pacific-receives-first-a330neo) confirms the type and Rolls-Royce Trent 7000 engines.
* [RP-C3908 in flight, 8 October 2024](https://commons.wikimedia.org/wiki/File:RP-C3908_(8_Oct_2024).jpg) provides the airframe identifier, tail sweep, title height relative to the second exit and lower fuselage demarcation.
* [RP-C3908, Narita, 2 December 2024](https://commons.wikimedia.org/wiki/File:RP-C3908_NRT_2024-12-02.jpg) confirms the flag and type detail below the port windshield. [Right window view](https://commons.wikimedia.org/wiki/File:RP-C3908_NRT_rightview_2024-12-02.jpg) shows the nacelle and wingtip.
* [RP-C3900, underside and port view](https://commons.wikimedia.org/wiki/File:Cebu_Pacific_Airbus_A330-900neo_(RP-C3900).jpg) provides a second reference for the wordmark placement and the belly. Its special anniversary sticker does not appear on this RP-C3908 paint.

These photographs serve as visual references only. The generated textures contain no pixels sampled from them.

## Regeneration and limits

Run `.venv/bin/python scripts/expansion/paint_a339_ceb.py` from the checkout after restoring the base textures. It writes `Sources/Winglight/Resources/Liveries/ex-a339-ceb.png` for native texture slot 13 and a transparent `.build/expansion/paint_a339_ceb/wordmark.png` for the belly painter. The small registration and type label use rasterized Arial on macOS with Liberation Sans as a fallback. The letterforms of the main airline title are fully drawn in the script.

The 4096 × 2048 atlas has newly drawn markings over a lower-resolution source kit. The original A333 window positions, fine panel detail and exit outlines remain approximate for the A330-900. The reference airframe's color values, paint contours and lettering proportions are estimated. Separate assembly textures supply the nacelles, winglets and underside wordmark. Both painted sides were visually checked with an orthographic CPU projection of the A339 Winglight mesh.
