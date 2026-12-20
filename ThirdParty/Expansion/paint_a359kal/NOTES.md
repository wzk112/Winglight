# Korean Air A350-900 HL8598

The repaint represents the blue and white livery at entry into service in January 2025. The aircraft, registration and Rolls-Royce Trent XWB installation are documented in [Korean Air's 26 January 2025 announcement](https://news.koreanair.com/?p=26309). The [official photograph of HL8598](https://kr.img.news.koreanair.com/wp-content/uploads/2025/01/%EC%82%AC%EC%A7%841-scaled.jpg) and [a second aircraft of the same delivery batch, HL8597 at Fukuoka](https://commons.wikimedia.org/wiki/File:HL8597_@_FUK,_2025-03-29.jpg), provided visual references. No pixels from these photographs are in the deliverable.

## Artwork and permission

The modified artwork is provided under GPL v2. The following pinned FlightGear files are already in the Winglight asset set. Aircraft and airline marks belong to their respective owners. This work implies no endorsement.

* Sbyx, Jormappapa and contributors, FGMEMBERS/A350XWB, GPL v2 or later. The [wing atlas](https://raw.githubusercontent.com/FGMEMBERS/A350XWB/04da937ab1ba0b07dabfd71d91aa33eb38316b90/Models/wings.png) and existing Winglight `a359-xwb` airframe are unchanged. Licensing and author details are in `ThirdParty/Licenses/FGMEMBERS_A350XWB/`.
* sriemmanuel787, FG-Liveries, GPL v2. [JAL.png](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/JAL.png) provides neutral surface detail, door hardware, the cockpit, spinner and various stencils. The JAL livery was removed. [AFR.png](https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/AFR.png) supplies the small SkyTeam mark. See `ThirdParty/Licenses/sriemmanuel787_FG-Liveries/`.
* YV3399 and contributors, 737-800YV, GPL v2. The [bundled Korean Air livery](https://raw.githubusercontent.com/YV3399/737-800YV/9d967d89dd2ee0ae1bf01d00c49839a574aa9da5/Models/Liveries-800/KAL.png) supplies the title letter shapes and served as the geometric reference for the three-colour emblem. See `ThirdParty/Licenses/YV3399_737-800YV/`.

## Rebuild and limitations

Run `.venv/bin/python scripts/expansion/paint_a359kal.py` at the project root with the base asset pack installed. The script checks input hashes against the base catalog, creates `Sources/Winglight/Resources/Liveries/ex-a359-KAL.png` and writes `.build/expansion/paint_a359kal/rows.json`. The test platform used macOS Arial Bold and Apple SD Gothic Neo for registration numbers and the Korean inscription. No font files are embedded. Fallback letter shapes on other platforms may differ.

The 4096 × 4096 repaint is laid out on the native port, starboard, forward and aft UV islands. The original 737 lettering was extracted at 377 pixels across. The tail crest, flag, white cabin-door outlines, nacelle insignia, wingtip paint and engine positions were checked against the photographs and the assembled mesh. Positions and colours are approximate. The inboard and outboard faces of each nacelle share UVs, so the outer-panel mark repeats on the inside. The model retains its original door, cabin and fairing details. The checks covered both sides, close-ups and oblique views with a local CPU renderer using the actual mesh and atlas. The check did not measure the aircraft, verify a manufacturer's paint mask or run Unreal Engine.
