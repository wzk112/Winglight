# SriLankan Airlines · A330-243

This repaint uses the existing Winglight `a332-rr` exterior. Run
`.venv/bin/python scripts/expansion/paint_a332_alk.py` from the project root.
Its main output is `Sources/Winglight/Resources/Liveries/ex-a332-alk.png`
(2048 × 1024). The six remaining textures use the original A330-243 slot order.

## Sources and permissions

FlightGear [JMaverick16/Airbus_A330](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d)
at revision `f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d`, GPL v2.
The license and full project credits are retained in
[`ThirdParty/Licenses/JMaverick16_Airbus_A330`](../../Licenses/JMaverick16_Airbus_A330/).
The project credits J Maverick 16, Andrea Vezzali, Matthew Maring, Chris M.,
Narendran Muraleedharan, Ahmet Erfkemper, Enrico Castaldi, Gary Brown,
Baptiste Campion and others for textures and liveries. The ALK XML does not
identify an individual artist. The adapted texture is distributed under GPL v2.
Airline and manufacturer marks belong to their respective owners.

- The supplied [243_blank.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/243_blank.png) provides the shorter aircraft's native skin, seams, doors and window rows. Its SHA-256 is `728e55833c72d959a2b00adfd734ac7ad057dc65c6c0275dbf71fee997a8ef5a`.
- The previously bundled [A333RR/ALK.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A333RR/ALK.png) is stored as `330-10c681eb6b1eb3.png`. Its SHA-256 is `41656db9f45257847c967f2e2dd43ac3d5fc52b743f87b7ac7b06643a2cebcc6`. The nacelle, winglet and flag details come from that artwork. The wordmark was reconstructed from the letter shapes to fit the new door spacing. The tail, fin code, registration and small fuselage labels were drawn for the shorter airframe.

## Aircraft evidence and scope

- [EASA.A.004, issue 70](https://www.easa.europa.eu/en/document-library/type-certificates/easaa004), A330-200 §5.1, p. 19, lists two Rolls-Royce RB211 Trent 772B-60 or Trent 772C-60 engines for the A330-243. Winglight uses its existing Trent 700 family model.
- The [4R-ALC image index](https://commons.wikimedia.org/wiki/Category:4R-ALC_(aircraft)) identifies MSN 311 as an A330-243. The [Rome departure](https://commons.wikimedia.org/wiki/File:4R-ALC_FCO_(25128363456)_(cropped).jpg) and [side view](https://commons.wikimedia.org/wiki/File:Airbus_A330-243_4R-ALC_SriLankan_(6655746753).jpg) show the livery, `LC` fin markings and the aft URL. These photos are visual references only. No photographic pixels are included.
- This is a historical appearance study. The starboard layout was inferred from the port-side examples and the upstream art. Individual plugged panes, minor service marks, emblem proportions and colours can differ from the photographed airframe. No current service claim is made.

The script checks the input hashes, texture-slot assignments and preservation of all texels covered by the Winglight A330-200 night-window mask. Both sides were checked in an orthographic CPU rasterization of the app mesh.
