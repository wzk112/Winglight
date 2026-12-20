# 737-8 exterior paint

## Origin and licensing

Winglight generates 4096×4096 atlases for China Southern Airlines B-205P, XiamenAir B-20DX and United Airlines N27251 using independent port and starboard decals, new paint curves, two overwing exits per side, an inset cabin light mask and separate UV islands for the fin, cowls, AT winglets and the four wing surfaces. The aircraft mesh is documented in [the 737-8 geometry notes](../b38m/NOTES.md).

The script uses these existing or archived source images for lettering and emblems. All hashes are checked before generation.

* **China Southern.** The wordmarks and red kapok are adapted from [sriemmanuel787 / FG-Liveries, A350/CSN.png](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/CSN.png), from the existing Winglight resource pack, file `extra-af350f85175fd4.png`. See [the upstream notices](../../Licenses/sriemmanuel787_FG-Liveries/). GPL-2.0. SHA-256 `2395d5a5d53eb8c4df8635d5010cd4c9d403547c08ff6d6588e82d98ecfadedf`.
* **XiamenAir.** Lettering and the alliance badge are taken from [B-20AJ / TCA Design via GeoFS LiverySelector](https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/xiamen.webp). The gull was redrawn from the same reference. Winglight includes the donor as `geofs-xiamen.webp` and retains [the MIT permission notice](../../GeoFS/LICENSE), © 2022 kolos26. SHA-256 `e272c6b771d40f3e6072d3fa6cd8964ad464513672413ad6ae924fd842e365fb`.
* **United.** The star badge and the globe on the fin are adapted from the [737-family 737-9 UAL-2019 atlas](https://raw.githubusercontent.com/naviat-dev/737-family/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d/Models/Liveries-9/UAL-2019.png), with newly outlined lettering across the MAX 8 windows. This directory contains `UAL-2019.png` and the project's [author credits](README.upstream.md) and [GPL v2 license](LICENSE). SHA-256 `7d3f29c75ed5984d220de0dbf437bd9e3e8b310ee77d3dceb0b83a8edcf248d0`.

All marks remain the property of their holders. The upstream licenses and credits must accompany derived assets. Source art, author notices and licensing apply separately from the Winglight code.

## Airframe references

The photographs below were consulted for registration, paint alignment, wing and tail colors and reading direction. No photograph is included in the texture.

* [B-205P, port](https://commons.wikimedia.org/wiki/File:20251130_Boeing_737-8_MAX_of_China_Southern_Airlines_(B-205P)_landing_at_CGO.jpg) and [starboard](https://commons.wikimedia.org/wiki/File:%28CHN-Fujian%29_China_Southern_Airlines_Boeing_737_MAX_8_B-205P_@_ZSAM_2025-03-21.jpg). The kapok appears on the fin and blue winglets. The wide blue cheatline has gold outlines and a stepped tail. No SkyTeam badge on this aircraft.
* [B-20DX, left side and nacelles](https://commons.wikimedia.org/wiki/File:XiamenAir_Boeing_737_MAX_8_%28B-20DX%29_on_final_approach_towards_SHA_%28part_2%29.jpg), [B-20DU for lettering scale and badge](https://commons.wikimedia.org/wiki/File:20251130_Boeing_737-8_MAX_of_Xiamen_Airlines_%28B-20DU%29_taxiing_at_CGO.jpg), [B-1117, right side](https://commons.wikimedia.org/wiki/File:%28CHN-Fujian%29_XiamenAir_Boeing_737_MAX_8_B-1117_@_ZSAM_2025-03-21.jpg), [B-20DY, wing markings](https://commons.wikimedia.org/wiki/File:B-20DY_B737_MAX_8,_Xiamen_Airlines,_Grant_County_08-29-24_%2855178523001%29.jpg). The standard design has white nacelles and winglets, a white gull on a blue fin and a triple blue wave below the windows.
* [N27251 left](https://commons.wikimedia.org/wiki/File:Boeing_737-8_MAX_-_N27251_-_United_Airlines_-_Guatemala_City_La_Aurora_-_MGGT,_Guatemala_-_54888512148.jpg) and [right](https://commons.wikimedia.org/wiki/File:Boeing_737-8_MAX_-_N27251_-_United_Airlines_-_Guatemala_City_La_Aurora_-_MGGT,_Guatemala.jpg). [N47293](https://commons.wikimedia.org/wiki/File:N47293_737_MAX_United_SCQ_01.jpg) supplements the forward letter layout. Blue nacelles, dark blue and cyan winglets, a wave over a gray underside, and a Star Alliance badge are modeled.

China Southern and XiamenAir Chinese characters read in nose-to-tail order on both sides. On the starboard side, each character is upright and the phrase reads from right to left, matching the reference. English titles and registrations read from left to right on either side.

Wing marks follow [Chinese nationality registration provisions, Articles 24–28](https://www.gov.cn/zhengce/zhengceku/2022-08/18/content_5705858.htm) and [14 CFR 45.25](https://www.law.cornell.edu/cfr/text/14/45.25). Exact placement, typefaces, the upper starboard registration, panel seams, doors, window blanking, cowling labels and the paint wraps beneath the nose and belly are approximations. The UAL belly globe and many maintenance stencils are omitted. The 4096 dimension refers to generated atlas size. Individual emblems have the resolution of their original donor or redrawn source. No OEM paint drawings or airline color specifications are implied.

## Reproduction

With the standard Winglight assets and Python dependencies available, run `.venv/bin/python scripts/expansion/paint_b38m.py` at the project root. This writes the three PNGs, the window mask and the three-row staging manifest. The 737 geometry converter calls `assign_uv` from this module, which imports `paint_b38_wings.py`. A CJK font, Arial Bold/Italic or the documented Linux fallbacks are needed to rebuild lettering. Platform fonts and Pillow versions may change antialiasing. No font files are redistributed.
