# Boeing 777-300ER paint sources

The seven schemes were adapted in December 2026 for the existing Winglight 777-300ER exterior with GE90-115B engines. The [visual references](REFERENCES.md) document the selected airframes. Photographs were consulted for comparison only.

## Base model and detail layers

The model and paint kit are from [franck-vmd/Boeing-777-Flightgear at 821f2d9](https://github.com/franck-vmd/Boeing-777-Flightgear/tree/821f2d9cf77cf3953c1b28df46a32740c77c73d4/777-VMD/Models/Liveries-300ER), under [GPL v2](../../Licenses/franck-vmd_Boeing-777-Flightgear/LICENSE), credited to franck-vmd and the FlightGear 777 contributors. The unaltered files AFR2blanc.xml, AFR1blanc.png, AFR4blanc.png, AFR5blanc.png and AFR8LAT.png are retained here. The other five shared sheets in the XML inventory come from the existing Winglight 777-300ER resources. Per-file links and digests are kept in [sources.json](sources.json) and the livery records.

## Markings and authors

The [GEOFS-LiverySelector liveries at bd05e90](https://github.com/kolos26/GEOFS-LiverySelector/tree/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b777-300er) are accompanied by the repository [MIT license](LICENSE), © 2022 kolos26. Individual credits below are from that revision's livery listing. Redistribution should preserve the notice and check individual artwork permissions, especially where no individual author is listed. Airline logos, wordmarks, alliance marks and manufacturer marks belong to their respective owners.

| Airline | Original artwork | Listed artist |
|---|---|---|
| ANA | ana.webp and the Boeing marking from jaltsurumaru.webp | Ivan Dmitriev, luca b & Ivan Dmitriev |
| Japan Airlines | jaltsurumaru.webp | luca b & Ivan Dmitriev |
| Korean Air | Korean.webp | KN5290 |
| China Southern | chinasouthern.webp | Individual artist not listed by upstream |
| China Eastern | chinaeastern.webp | random_person_in_the_world |
| Air China | CA77W-01.webp | random_person_in_the_world |
| Air New Zealand | newzealand.webp | yicha.25 |

## Regeneration

Run `.venv/bin/python scripts/expansion/paint_b77w.py --preview` from the repository root with the normal 1.5.2 resources, NumPy, Pillow with WebP support and a C99 compiler. The compiled CPU rasterizer, optional orthographic previews, temporary maps and rows.json are placed under `.build/expansion/paint_b77w`. Only new ex-b77w PNGs are written to the runtime livery directory. Each model uses the original nine bindings.

The painter reconstructs the strips, resizes and positions markings separately for both sides and aligns each of them to the exterior. It samples the resulting colour through the original mesh UV coordinates using barycentric interpolation, retains panel lines and structural markings, pads island edges and replaces the inherited donor registration. The port-side cargo compartment crosses the outer surface near the lower aft fuselage. The affected cargo wall is recoloured on the new atlases to limit a dark patch. The underlying mesh is unchanged. The Korean Air nacelles use a separate emblem projection.

The 4096-pixel output width refers to individual paint sheets. It does not establish the effective resolution of extracted markings. Actual colours, fine lettering and locally shared or cramped UV regions can differ from the photographs. Window spacing, equipment, doors and internal structure remain those of the common VMD donor. The sample registrations describe external appearance only. See [the expansion rights notes](../../../docs/EXPANSION_RIGHTS.md) before using the derived materials in an engine or distributing them.
