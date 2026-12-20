"""Make two native FGMEMBERS A321-200 UV sets, preserving the physical glazing.

Use the project's Python environment from the repository root. See the sources,
photographic reference links and approximation notes in ThirdParty/Expansion/paint_a321ceo.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "Sources/Winglight/Resources"
OUT = RES / "Liveries"
SRC = ROOT / "ThirdParty/Expansion/paint_a321ceo"
WORK = ROOT / ".build/expansion/paint_a321ceo"
S = 4
WIDTH = 1024 * S
AA = Image.Resampling.LANCZOS
WHITE = (249, 249, 248)
ALLOY = (178, 182, 184)
INK = (23, 24, 27)
BLUE = (14, 69, 119)
TURQUOISE = (0, 126, 198)
INDIGO = (9, 32, 75)
GOLD = (201, 147, 60)
ENG_SRC = RES / "Textures/engine-CFM56.png"
ENG_URL = ("https://raw.githubusercontent.com/legoboyvdlp/A320-family/"
           "fec1ecba767c8fffd145337b27012e89c01e3ade/Models/Fuselage/res/engine-CFM56.png")
KIT_URL = ("https://raw.githubusercontent.com/FGMEMBERS/A320-family/"
           "00038142d3443d7f4aec9410520df608e8ae7ba8/Paintkit/a321.paintkit.xcf")
BRANDS = {
    "CCA": ("中国国际航空", "Air China", "B-6327", "a321-cfm", "翼尖围栏"),
    "CSN": ("中国南方航空", "China Southern Airlines", "B-8638", "a321-cfm-sl", "鲨鳍小翼"),
}
DONORS = {
    "CCA": ("airbus-CCA.png", "de62bb56789c1509bebcc7183e3aa135c824ec12b448be1f1281e48240253a2f"),
    "CSN": ("extra-af350f85175fd4.png", "2395d5a5d53eb8c4df8635d5010cd4c9d403547c08ff6d6588e82d98ecfadedf"),
    "SKY": ("330-919ae4a7a74b14.png", "6f9c418e4c4b0c2e60aeff0dfe3e0833a892bdd4a1d0280741b4f6722fdc8c3c"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def px(*values):
    return tuple(round(val * S) for val in values)


def colour_mask(array, rgb):
    mask = Image.fromarray(np.clip(array, 0, 255).astype(np.uint8))
    im = Image.new("RGBA", mask.size, rgb)
    im.putalpha(mask)
    return im


def lettering(im, rect):
    # Use just the dark strokes, omitting panel marks, cut outlines and glazing.
    a = np.array(im.crop(rect).convert("RGB"), dtype=np.float32)
    return colour_mask((228 - a.max(axis=2)) * 1.35, INK)


def label(text, colour=INK, bold=False):
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 100, index=int(bold))
    bounds = font.getbbox(text)
    im = Image.new("RGBA", (bounds[2]-bounds[0], bounds[3]-bounds[1]))
    ImageDraw.Draw(im).text((-bounds[0], -bounds[1]), text, font=font, fill=colour)
    return im


def insignia(code):
    with Image.open(OUT / DONORS[code][0]) as src:
        if code == "CCA":
            # The separate winglet insignia is intact. The donor's large
            # fin has pre-painted rudder shadows and split UV edges.
            emblem = np.array(ImageOps.flip(src.crop((1132, 5581, 1281, 5742)).convert("RGB")), dtype=np.float32)
            mask = emblem[:, :, 0] - np.maximum(emblem[:, :, 1], emblem[:, :, 2])
            mark = colour_mask((mask - 5) * 1.42, (204, 17, 31))
            return dict(mark=mark, flag=src.crop((1438, 614, 1592, 717)).convert("RGB"),
                        alliance=src.crop((797, 702, 914, 846)).convert("RGB"),
                        latin=lettering(src, (1776, 611, 2531, 721)),
                        han=lettering(src, (3550, 571, 5113, 737)))
        emblem = np.array(src.crop((1708, 3494, 2086, 3878)).convert("RGB"))
        # Reconstruct solid tail blue around the flower where donor UV islands end.
        bg = (emblem[:, :, 2] > 128) & (emblem[:, :, 0] < 200)
        emblem[bg] = TURQUOISE
        han = lettering(src, (1815, 1376, 2634, 1462))
        # On B-8638 the six individual Chinese glyphs read from nose to tail on
        # both sides. Reverse order without reflecting glyphs or the English title.
        cuts = [0, 117, 261, 405, 551, 697, 819]
        rev = Image.new("RGBA", han.size)
        for a, b in zip(cuts, cuts[1:]):
            rev.paste(han.crop((a, 0, b, han.height)), (han.width-b, 0))
        with Image.open(OUT / DONORS["SKY"][0]) as donor:
            sky = donor.crop((109, 858, 148, 896)).convert("RGB")
        return dict(mark=Image.fromarray(emblem), alliance=sky, han=han, hanR=rev,
                    latin=lettering(src, (2887, 1389, 3662, 1462)))


def place(out, stamp, bounds):
    left, top, right, bottom = px(*bounds)
    stamp = stamp.resize((right - left, bottom - top), AA)
    out.paste(stamp, (left, top), stamp if stamp.mode == "RGBA" else None)


def body(out, code, decals):
    # Mesh UV units at 1024. Port x=41.071+22.920*station, starboard
    # x=981.999-22.920*station. Y=106.073-22.920*height (+200 on starboard).
    # Exit stations come from the actual A321 AC3D mesh, including the short L3/R3.
    doors = [(106.2, 71.7, 129.5, 118.0), (311.8, 71.7, 330.4, 118.0),
             (566.2, 77.4, 587.3, 118.0), (827.6, 71.2, 851.1, 118.5)]
    title = label(BRANDS[code][2])
    is_cca = code == "CCA"
    draw = ImageDraw.Draw(out)
    for side in [0, 1]:
        y = 200 * side

        def rect(x0, y0, x1, y1):
            if side:
                x0, x1 = 1023.07-x1, 1023.07-x0
            return x0, y+y0, x1, y+y1

        def band(x_end, y0, y1, drop, color):
            def position(x, v):
                return px(1023.07-x if side else x, y+v)
            def curve(x):
                return drop * (max(1-x/216, 0)**2)
            top = [position(x, y0 + curve(x)) for x in range(0, 221, 3)]
            base = [position(x, y1 + curve(x)) for x in range(219, -1, -3)]
            draw.polygon(top + [position(x_end, y0), position(x_end-y1+y0, y1)] + base, fill=color)

        draw.rectangle(px(0, y+51, 1024, y+176), fill=WHITE)
        if is_cca:
            draw.rectangle(px(0, y+111.5, 1024, y+175), fill=(192, 194, 192))
            band(1025, 102.6, 105.5, 1.0, BLUE)
            band(1025, 111.8, 122.8, 1.0, BLUE)
            place(out, decals["alliance"], rect(78, 85, 90, 99))
            place(out, decals["flag"], rect(151, 73.5, 170.5, 86.5))
            place(out, decals["latin"], rect(188, 73, 269.5, 86))
            place(out, decals["han"], rect(355, 68, 490, 86))
            place(out, title, rect(735.5, 79, 779.5, 87))
            place(out, label("AIRBUS A321", bold=True), rect(749, 125, 774, 127.8))
        else:
            # Distinct staggered stripe ends, curved forward lower edge.
            band(809, 105.8, 111.3, -2.2, TURQUOISE)
            band(804, 110.5, 111.5, -0.8, GOLD)
            band(780, 111.3, 120.2, 0.1, INDIGO)
            band(742, 119.9, 121, 7.5, GOLD)
            band(741, 120.9, 125, 7.8, TURQUOISE)
            # Fill the curved nose's continuous blue field up to the lower edge.
            for x in range(219):
                curve = max(1-x/216, 0)**2
                draw.rectangle(px(*rect(x, 111.3-curve, x+1, 119.8+7.5*curve)), fill=INDIGO)
            place(out, decals["alliance"], rect(83.5, 84, 98, 98.5))
            place(out, decals["hanR" if side else "han"], rect(141, 73, 298, 87.5))
            place(out, decals["latin"], rect(344, 76, 490.5, 86.5))
            place(out, title, rect(765, 79, 800, 86))
            place(out, label("AIRBUS A321", WHITE, True), rect(714, 114, 751, 117.4))
        for x0, y0, x1, y1 in doors:
            bounds = px(*rect(x0+.7, y0+.7, x1-.7, y1-.7))
            draw.rounded_rectangle(bounds, radius=3*S, outline=BLUE if is_cca else (160, 164, 170), width=3)
            draw.rounded_rectangle(px(*rect(x0+1.4, y0+1.4, x1-1.4, y1-1.4)),
                                   radius=2.5*S, outline=WHITE, width=2)
            draw.rectangle(px(*rect(x0, y1, x1, y1+1.6)), fill=(64, 71, 78))
            if is_cca:
                draw.rounded_rectangle(px(*rect(x0-1, y0-1, x1+1, y1+1)), radius=3.6*S,
                                       outline=WHITE, width=2)
            x = x0 + (x1-x0)*.68
            draw.ellipse(px(*rect(x-1.6, 94, x+1.6, 97.2)), fill=(33, 44, 50), outline=ALLOY)
            draw.line(px(*rect(x0+4, 95, x0+8, 95)), fill=(163, 166, 165), width=2)
            draw.rectangle(px(*rect(x0+4, 92.1, x0+6.1, 93.4)), fill=(209, 84, 77))
        if side:
            for box in [(813.7, 317.7, 855.4, 353), (321.6, 317.7, 363.3, 353.2),
                        (249.7, 327.7, 271.4, 349.5)]:
                draw.rounded_rectangle(px(*box), radius=2*S, outline=(145, 147, 148), width=1)


def tail(out, code, decals):
    # The rudder and fin share UV islands. The midpoint of their paired
    # coordinate systems is x=513.183, not the centre of a 1024-square image.
    is_cca = code == "CCA"
    draw = ImageDraw.Draw(out)
    for side in (0, 1):
        def x(u):
            return 1026.367-u if side else u
        boundary = [(565, 985), (615, 974), (655, 947), (770, 825), (831, 772),
                    (923, 772), (866, 1018), (569, 1018)]
        draw.polygon([px(x(u), v) for u,v in boundary], fill=WHITE if is_cca else TURQUOISE)
        mark = ImageOps.mirror(decals["mark"]) if side else decals["mark"]
        cx = x(811)
        if is_cca:
            place(out, mark, (cx-55, 856, cx+55, 967))
        else:
            place(out, mark, (cx-53, 870, cx+53, 966))
    if is_cca:
        for cx, reverse in [(323, False), (701, True)]:
            mark = ImageOps.mirror(decals["mark"]) if reverse else decals["mark"]
            draw.rectangle(px(cx-66, 403, cx+66, 503), fill=WHITE)
            place(out, mark, (cx-12, 432, cx+12, 462))
    else:
        draw.rectangle(px(0, 397, 205, 603), fill=TURQUOISE)
        place(out, decals["mark"], (68, 467, 134, 533))


def export(code, engine):
    name, english, registration, asset, tips = BRANDS[code]
    decals = insignia(code)
    with Image.open(SRC / "A321-plain.png") as base:
        atlas = base.convert("RGB").resize((WIDTH, WIDTH), AA)
    body(atlas, code, decals)
    tail(atlas, code, decals)
    main = OUT / f"ex-a321-{code}.png"
    atlas.save(main, compress_level=7)
    print(main.name, sha(main))
    files = []
    for img, url in [(main, KIT_URL), (engine, ENG_URL)]:
        with Image.open(img) as verify:
            files.append(dict(file=img.name, url=url, size=list(verify.size),
                              bytes=img.stat().st_size, sha256=sha(img)))
            verify.verify()
    files[0].update(derived=True, recipe="scripts/expansion/paint_a321ceo.py",
                    upstream="ThirdParty/Expansion/paint_a321ceo/sources.json",
                    inputs=["a321.paintkit.xcf", DONORS[code][0]] +
                           ([DONORS["SKY"][0]] if code == "CSN" else []))
    return dict(id=asset+"-"+code, code=code, title=name, english=f"{english} ({registration})",
                region="中国", aircraft="a321", model=asset, texture=main.name,
                textures=[main.name, engine.name], engineTexture=None, resolution=WIDTH,
                textureSize=[WIDTH, WIDTH], special=False, sources=files,
                credit="FGMEMBERS/A320-family, legoboyvdlp/A320-family, " +
                       ("legoboyvdlp/A320-family-liveries" if code=="CCA" else
                        "sriemmanuel787/FG-Liveries, JMaverick16/Airbus_A330"),
                note=f"CFM56-5B · {tips} · 参考 {registration} 重绘，舷窗与细节近似")


if __name__ == "__main__":
    for name, expected in DONORS.values():
        if sha(OUT / name) != expected:
            raise RuntimeError(f"Unexpected source {name}")
    if sha(ENG_SRC) != "bb0ab4429993b90409b5e7fecf4bfd92cceca3a0a80c5c891e4842ec62c0d7b3":
        raise RuntimeError("Unexpected CFM atlas")
    WORK.mkdir(exist_ok=True, parents=True)
    engine = OUT / "ex-a321-cfm56.png"
    shutil.copyfile(ENG_SRC, engine)
    rows = [export(code, engine) for code in BRANDS]
    (WORK / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
