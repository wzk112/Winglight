# ANA and Japan Airlines 777-300ER markings

The 777 painter calls [paint_b77_jp.py](../../../scripts/expansion/paint_b77_jp.py) to create separate side sheets in the VMD model coordinates. The intermediate canvas has 100 samples per metre. Final resolution is defined by the target UV atlases.

## Artwork and licensing

The source is [GEOFS-LiverySelector at bd05e907](https://github.com/kolos26/GEOFS-LiverySelector/tree/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b777-300er). See the [MIT license](../paint_b77w/LICENSE) and [file URLs, credits and SHA-256 digests](../paint_b77w/sources.json).

- Ivan Dmitriev, [ana.webp](../paint_b77w/ana.webp). Fuselage title, alliance and separate port and starboard fin marks.
- luca b & Ivan Dmitriev, [jaltsurumaru.webp](../paint_b77w/jaltsurumaru.webp). Tsurumaru, title, oneworld and UNICEF marks. The small Boeing 777 wordmark also appears in the ANA adaptation.

The striping and registrations were redrawn to match the target model and selected photo references. Door lines embedded in the donor title were removed before the target door geometry was overlaid. The final materials also use the existing GPL 777 VMD paint kit. Airline, alliance and manufacturer marks remain property of their respective holders.

## Visual references

- [ANA JA795A, port side, 777-381ER](https://commons.wikimedia.org/wiki/File:All_Nippon_Airways,_JA795A,_Boeing_777-381_ER_(49597546742).jpg). This aircraft carries the English ANA and Inspiration of JAPAN scheme. The red national mark lies ahead of the title, the slogan follows door 2, and the blue bands rise toward the fin.
- [Japan Airlines JA735J at Haneda](https://commons.wikimedia.org/wiki/File:Japan_Airlines_Boeing_777_(JA735J)_at_Tokyo_Haneda_Airport.jpg) and [a second starboard view](https://commons.wikimedia.org/wiki/File:Japan_Airlines,_JA735J,_Boeing_777-346_ER_(46715951605).jpg). These show the later crane scheme. The national mark is aft of the JAPAN AIRLINES title and the registration sits immediately aft of door 5.

The photographs served only as visual references. They were not included in or sampled for the exported textures. Dimensions, paint colours, fine maintenance stencils, date-specific sponsorship decals and antenna placement remain approximate. The registrations identify the visual references and do not certify an exact aircraft configuration.
