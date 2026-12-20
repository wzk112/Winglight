# A330-941 Delta, Hainan and Cebu Pacific

Winglight uses the [A330-900 mesh](../a339/NOTES.md) with seven texture slots. The four unchanged maps for the gear doors and wing surfaces retain their original names and credits. Slot 13 holds the main livery. Slot 15 contains four independent half-cowl and wingtip panels. Slot 16 projects the underside lettering across the fairing and closed doors.

## Paint and rights

The donor project is [JMaverick16/Airbus_A330 at f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d](https://github.com/JMaverick16/Airbus_A330/tree/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d). Retain its [GPL v2 license](../../Licenses/JMaverick16_Airbus_A330/LICENSE) and [credits](../../Licenses/JMaverick16_Airbus_A330/README.md) with the adaptations. The project lists J Maverick 16, Andrea Vezzali and Matthew Maring for textures and Chris M., Narendran Muraleedharan, Ahmet Erfkemper, Enrico Castaldi, J Maverick 16, Gary Brown, Baptiste Campion and other livery contributors. The individual DAL and CHH XML files give no artist-specific credit. The new script and adaptations use GPL-2.0-only. Manufacturer and airline names and marks remain with their owners. Redistribution of brand assets and suitability for a specific game or commercial project require separate review.

- [A333PW/DAL.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A333PW/DAL.png) is the 2048 × 1024 base livery already supplied in the Winglight base resource package as `330-c9ac0a0aa652c9.png`. SHA-256 `92e6ce89ac2eb48bb22c5ccaca924262ea918ba13ec996ab7144a05298a16d35`. The new version adapts the tail and registration numbers, small nose details, UV-island edges, underside lettering and nose-to-tail blue trim to the A330neo. The donor's Pratt & Whitney nacelles and wing fences are outside the new mesh UVs.
- [A332RR/CHH.png](https://raw.githubusercontent.com/JMaverick16/Airbus_A330/f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d/Models/Liveries/A332RR/CHH.png) supplies the gold wingtip motif. The body, fin and registration sources and the B-32MU delivery-scheme photographs are listed in the [Hainan notes](../paint_a339_chh/NOTES.md).
- The custom Cebu Pacific belly uses the blue lettering from the [Cebu fuselage recipe](../paint_a339_ceb/NOTES.md), rotated to read from tail to nose as in the [RP-C3900 underside photograph](https://commons.wikimedia.org/wiki/File:Cebu_Pacific_Airbus_A330-900neo_(RP-C3900).jpg). The [RP-C3908 wing view](https://commons.wikimedia.org/wiki/File:RP-C3908_NRT_rightview_2024-12-02.jpg) informed the yellow tip, small swept colours and white cowl finish.
- All three dedicated top/bottom wingtip and nacelle maps use custom-drawn panel seams, maintenance covers, fasteners, edge treatments and colour masks. No source photo pixels are embedded.

## Airframe and Delta references

- [EASA.A.004, issue 70](https://www.easa.europa.eu/en/downloads/7518/en), A330-941 §III.5.1, p. 89, specifies two Rolls-Royce Trent 7000-72 engines. The same page lists length 63.66 m. The geometry uses 63.69 m from the Airbus product page and plan view, documented in the mesh notes.
- [AeroLOPA Delta A330-900](https://www.aerolopa.com/dl-339) and [the aircraft index for N401DZ](https://commons.wikimedia.org/wiki/Category:N401DZ_(aircraft)) support the airline and type assignment.
- [N401DZ at Paris CDG, 6 August 2023](https://commons.wikimedia.org/wiki/File:N401DZ_%40_CDG,_2023-08-06.jpg) shows the registration, 3401 fleet number, nose markings, lettering, dark nacelle and fin colours. The [forward underside view](https://commons.wikimedia.org/wiki/File:A339_Delta.jpg) shows the Delta mark running from nose to tail. The [wing view](https://commons.wikimedia.org/wiki/File:Delta_Air_Lines_Airbus_A330_Utah_2024.jpg) shows the blue tip.

## Rebuild

Restore Winglight's original resource package and generate the A330-900 geometry. From the repository root, run these commands in order.

```sh
.venv/bin/python scripts/expansion/paint_a339_chh.py
.venv/bin/python scripts/expansion/paint_a339_ceb.py
.venv/bin/python scripts/expansion/paint_a339.py
```

The final command writes three records in `.build/expansion/paint_a339/rows.json`. The main paint dimensions are 2048 × 1024 for DAL and 4096 × 2048 for CHH and CEB. Inherited door and pane linework on the latter two comes from a 2048 × 1024 kit. The additional cowling/tip and belly textures are 2048 × 1024 and 2048 × 256 respectively.

Side and belly projections of the actual mesh were inspected. Branding, stencils, panel lines and the placement of painted doors and blocked windows remain approximate. The standard Hainan paint depicts the delivery period. Wing-root art and underwing registration marks have not been independently reproduced on the shared, mirrored A330 wing atlas. These are exterior studies for visualization and carry no claim of exact maintenance-level or current fleet configuration.
