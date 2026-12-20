# Winglight A320neo liveries

## Rebuilding

Run `.venv/bin/python scripts/expansion/paint_a320neo.py` after the two A320neo meshes are generated and the original 1.5.2 assets fetched. The two rows reference separate PW and LEAP models. The APJ painter rasterizes each Winglight mesh triangle at its actual UV coordinates. Liveries contain only static images.

## Sources and terms

The FlightGear model project credits Josh Davidson, Jonathan Redpath, merspieler, Matthew Maring, Thorsten Herrmann and Semir Gebran. The matching livery project specifies GNU GPL version 2 for contributed liveries. The references and license texts are in `ThirdParty/Licenses/legoboyvdlp_A320-family/` and `ThirdParty/Licenses/legoboyvdlp_A320-family-liveries/`. The repaint adaptations follow GPL-2.0-only. Marks and names belong to the respective companies and do not imply endorsement.

- [A320-family-liveries revision 6673dc43](https://github.com/legoboyvdlp/A320-family-liveries/tree/6673dc43d191163c1a4456b3bd7b00ace35f47f6). The [ANA artwork commit by semir](https://github.com/legoboyvdlp/A320-family-liveries/commit/bd5f0b04e64d94a007910be62e46a08ff7f2194a) contains the ANA fuselage and matching engine. The [paintkit revision by semir](https://github.com/legoboyvdlp/A320-family-liveries/commit/4694abedc2537456a342fa6fc1d19afa14455d0e) supplies the blank airframe reference.
- [A320-family revision fec1ecba](https://github.com/legoboyvdlp/A320-family/tree/fec1ecba767c8fffd145337b27012e89c01e3ade/Models). The shared static atlas and white LEAP cowl are from this tree. The engine repaint leaves the fan faces, intake, pylon and exhaust atlases untouched.
- The script and generated source records carry the exact resource URLs and SHA-256 values. `sourceSHA256` identifies the downloaded archive or original PNG. `inputSHA256` identifies the actual local painting input after flattening when applicable. `sha256` identifies the final atlas in the app.

For the [4K v21b fuselage paintkit](https://raw.githubusercontent.com/legoboyvdlp/A320-family-liveries/6673dc43d191163c1a4456b3bd7b00ace35f47f6/PAINTKIT/A320-Family-Fuselage-Paintkit-v21b4K.zip), the ZIP SHA-256 is `04e51d568dbe313facb2e27c7e3b6b1e92b1bb679c92de0f4d4213ecd8e0e312`. The included flattened input `paintkit.png` preserves the blank skin, pane markings and structure, with sample art, excess dirt, UV overlay, duplicate door details and authoring instructions removed. The ImageMagick layer recipe is

```sh
magick A320-Family-Fuselage-Paintkit-v21b4K.xcf -delete 1,9-11,16,20,23,27 -background white -flatten paintkit.png
rsvg-convert peach.svg -o peach.png
```

PNG metadata can vary with tool version. The stored flattened input and inscription masks support regeneration on other operating systems.

## Paint references and limits

- [ANA JA212A photos](https://commons.wikimedia.org/wiki/Category:JA212A_(aircraft)) and `ThirdParty/Liveries/airbus-ANA.xml` identify an A320-271N with PW1127G and sharklets. The original 4096 × 4096 ANA fuselage from the app is now paired with its corresponding 2048 × 2048 PW engine art. The source paint represents a particular livery period.
- Peach Aviation JA201P is an A320-251N. Its [port side, 17 April 2022](https://commons.wikimedia.org/wiki/File:PEACH_A320-251N_JA201P_NRT_RJAA_17-APR-2022_(52074390391).jpg), [starboard side, 11 January 2026](https://commons.wikimedia.org/wiki/File:Peach_A320-251N_JA201P_l_TPE_RCTP_l_11-JAN-2026_(55070243605).jpg) and [additional oblique view](https://commons.wikimedia.org/wiki/Category:JA201P_(aircraft)) were visual references. No photo pixels are included. The script paints the sweeping pink and purple fields and places the manually drawn wordmark separately on each side. The separate stroke at the top of the lower-case “p” and the lettering extending below the fin occur on the subject aircraft. The wing roundel uses a patch of semir’s ANA atlas. Colors, local trim, panel alignments, wing markings and registration typography are visual estimates. Small stencils and maintenance labels are inherited or simplified. These are exterior visualization assets.
