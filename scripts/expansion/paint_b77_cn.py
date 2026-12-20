"""Transfer Air China, China Southern and China Eastern 77W markings.

Sources and projection assumptions are in ThirdParty/Expansion/paint_b77_cn.
The target is the VMD 777-300ER in metres. Coordinates are centimetres aft
of the nose, with y=1300 on the fuselage datum and the nose always at left.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

BASE = Path(__file__).resolve().parents[2] / "ThirdParty/Expansion/paint_b77w"
FILES = {"CCA": "CA77W-01.webp", "CSN": "chinasouthern.webp", "CES": "chinaeastern.webp"}
WHITE = (246, 247, 248)
INK = (12, 14, 20)
TEAL = (1, 143, 201)
BLUE = (24, 29, 124)
RED = (220, 4, 25)


def _patch(canvas, src, rect, box, color=INK, channel="ink", flip=False):
    """Separate the logo from the original sheet, omitting seams and paint shadows."""
    tile = src.crop(rect)
    r, g, b = np.moveaxis(np.asarray(tile, dtype=np.float32), -1, 0)
    channels = {
        "ink": (212 - g) / 203,
        "red": (r - g - 12) / 175,
        "blue": np.minimum((b - r - 40) / 50, (154 - g) / 107),
        "belly": (131 - g) / 115,
        "grey": (219 - g) / 175,
        "white": (g - 45) / 200,
        "flower": (r - 8) / 195,
    }
    stamp = Image.new("RGB", tile.size, color) if color else tile
    alpha = channels[channel]
    if channel == "flower":
        # The bounding box also touches the unpainted border of the fin.
        yy, xx = np.indices(alpha.shape)
        alpha[(xx + yy * .90 < 86) | (xx + yy * .34 > 415)] = 0
    if channel == "blue":
        # Exclude the donor rudder seam below the trailing tip.
        yy, xx = np.indices(alpha.shape)
        alpha[(yy > 181) & (xx + .7 * (yy - 181) > 424)] = 0
    stamp.putalpha(Image.fromarray(np.clip(alpha * 255, 0, 255).astype("uint8")))
    if flip:
        stamp = ImageOps.mirror(stamp)
    x, y, w, h = box
    stamp = stamp.resize((w, h), Image.Resampling.LANCZOS)
    canvas.paste(stamp, (x, y), stamp)


def _air_china(img, src, right):
    d = ImageDraw.Draw(img)
    # The grey belly meets the lower of two parallel blue bands.
    d.rectangle((0, 1337, 7999, 1999), fill=(165, 168, 172))
    for y0, y1 in [(1274, 1281), (1299, 1337)]:
        d.rectangle((0, y0, 7999, y1), fill=(7, 38, 85))
    _patch(img, src, (374, 723, 444, 788), (425, 1183, 82, 76),
           (48, 52, 59), "grey", right)
    flag = src.crop((682, 685, 772, 745)).resize((112, 75), Image.Resampling.LANCZOS)
    img.paste(ImageOps.mirror(flag) if right else flag, (849, 1136))
    _patch(img, src, (858, 680, 1257, 751), (1056, 1132, 495, 83), flip=right)
    _patch(img, src, (1570, 650, 2562, 750), (1892, 1101, 1199, 112), flip=right)
    _patch(img, src, (3171, 1253, 3352, 1299), (5610, 1151, 220, 53), flip=right)
    _patch(img, src, (3168, 1436, 3535, 1467), (5390, 1360, 434, 36),
           INK, "belly", right)
    # A phoenix should face the nose on both sides. Never mirror the fin in
    # projection space, as its physical orientation already flips at x = 0.
    _patch(img, src, (3552, 3550, 3914, 3948), (6520, 422, 427, 463),
           (224, 18, 33), "red")


def _china_southern(img, src, right, fin):
    d = ImageDraw.Draw(img)
    if fin:
        d.rectangle((0, 0, 7999, 1999), fill=TEAL)
    else:
        d.rectangle((5800, 0, 7999, 985), fill=TEAL)
    _patch(img, src, (3558, 3530, 3894, 3874), (6562, 431, 405, 411),
           None, "flower")
    if fin:
        return
    # Subtle lower belly and the five bands sweep into the radome. At L5/R5
    # each pair of bands terminates at a different station.
    d.polygon([(570, 1610), (1150, 1555), (5280, 1555), (5700, 1610),
               (5700, 2000), (570, 2000)], (203, 207, 211))
    for top, bottom, start, stop, color in [
        (1274, 1290, 5860, 5841, TEAL),
        (1290, 1299, 5841, 5832, (190, 138, 39)),
        (1299, 1347, 5736, 5684, (11, 23, 84)),
        (1347, 1355, 5498, 5482, (190, 138, 39)),
        (1355, 1371, 5482, 5458, TEAL),
    ]:
        top_drop = max(0, top - 1290) * .56
        bottom_drop = max(0, bottom - 1290) * .56
        d.polygon([(0, top+top_drop), (800, top), (start, top), (stop, bottom),
                   (800, bottom), (0, bottom+bottom_drop)], fill=color)
    # The Chinese title is ordered from the nose towards the tail. The
    # original starboard artwork reverses the characters, not their strokes.
    cn = (2714, 106, 3411, 194) if right else (687, 663, 1382, 750)
    _patch(img, src, cn, (826, 1112, 829, 103), flip=right)
    _patch(img, src, (1539, 681, 2091, 747), (1854, 1130, 721, 79), flip=right)
    _patch(img, src, (568, 934, 814, 969), (646, 1410, 368, 43), flip=right)
    _patch(img, src, (3138, 1239, 3280, 1282), (5691, 1141, 167, 51), flip=right)
    _patch(img, src, (3300, 1390, 3750, 1422), (5151, 1304, 514, 37),
           WHITE, "white", right)


def _china_eastern(img, src, right):
    cn = (2717, 75, 3447, 175) if right else (658, 631, 1389, 730)
    _patch(img, src, cn, (798, 1075, 866, 115), RED, "red", right)
    _patch(img, src, (1547, 645, 2525, 720), (1868, 1090, 1164, 85), BLUE, "ink", right)
    _patch(img, src, (411, 716, 480, 789), (477, 1166, 82, 88), (10, 51, 103), "grey", right)
    _patch(img, src, (3208, 1258, 3352, 1305), (5576, 1148, 176, 57), BLUE, "ink", right)
    # Match the two portions of the swallow with identical transforms.
    rect, box = (3484, 3542, 3921, 3941), (6435, 435, 524, 458)
    _patch(img, src, rect, box, RED, "red")
    _patch(img, src, rect, box, BLUE, "blue")


def paint(code, side, fin=False):
    """Produce one RGB side sheet. Pass fin=True for the separate CSN fin."""
    if code not in FILES or side not in ("left", "right"):
        raise ValueError((code, side))
    img = Image.new("RGB", (8000, 2000), WHITE)
    with Image.open(BASE / FILES[code]) as src:
        if src.size != (4096, 4096):
            raise ValueError("Unexpected 777 source texture dimensions")
        args = (img, src.convert("RGB"), side == "right")
        if code == "CCA":
            _air_china(*args)
        elif code == "CSN":
            _china_southern(*args, fin)
        else:
            _china_eastern(*args)
    return img
