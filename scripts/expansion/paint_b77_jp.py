"""Side projection for ANA JA795A and JAL JA735J. See paint_b77_jp/NOTES.md."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

BASE = Path(__file__).resolve().parents[2] / "ThirdParty/Expansion/paint_b77w"
WHITE = (244, 245, 246)
INK = (15, 17, 22)
ANA = (17, 40, 129)
SKY = (5, 164, 230)


def _mask(value):
    return Image.fromarray(np.clip(value * 255, 0, 255).astype(np.uint8))


def _transfer(canvas, patch, box, mirror):
    if mirror:
        patch = ImageOps.mirror(patch)
    x, y, w, h = box
    patch = patch.resize((w, h), Image.Resampling.LANCZOS)
    canvas.paste(patch, (x, y), patch)


def _decal(src, crop, ink=None, mode="dark"):
    pix = src.crop(crop)
    r, g, b = np.moveaxis(np.asarray(pix, dtype=np.float32), -1, 0)
    if mode == "red":
        alpha = (r - g - 10) / 155
    elif mode == "blue":
        alpha = (b - r - 8) / 95
    elif mode == "grey":
        alpha = (208 - g) / 100
    else:
        alpha = (199 - g) / 182
    decal = Image.new("RGB", pix.size, ink) if ink else pix
    decal.putalpha(_mask(alpha))
    return decal


def _registration(canvas, text, right, box):
    # Block capitals with bevelled corners, redrawn for donor-independent tails.
    glyphs = {
        "J": [[(60, 0), (60, 85), (46, 99), (13, 99), (0, 86)]],
        "A": [[(0, 100), (28, 0), (33, 0), (60, 100)], [(10, 70), (50, 70)]],
        "7": [[(0, 0), (60, 0), (60, 5), (13, 100)]],
        "9": [[(60, 45), (44, 55), (12, 55), (0, 43), (0, 13), (13, 0),
               (47, 0), (60, 13), (60, 85), (46, 99), (5, 99)]],
        "5": [[(58, 0), (3, 0), (2, 45), (46, 45), (60, 59), (60, 86),
               (47, 99), (12, 99), (0, 88)]],
        "3": [[(2, 0), (58, 0), (58, 5), (23, 43), (46, 43), (60, 57),
               (60, 85), (46, 99), (8, 99), (0, 90)]],
    }
    block = Image.new("RGBA", (565, 124))
    d = ImageDraw.Draw(block)
    for pos, ch in enumerate(text):
        for path in glyphs[ch]:
            d.line([(x + 10 + pos * 97, y + 12) for x, y in path], INK, 16, joint="curve")
    _transfer(canvas, block, box, right)


def _ana_fin(canvas, src, right):
    # Coordinates measured on the final VMD mesh. Fit the left and right
    # lettering separately to the swept leading edge and rudder hinge strip.
    y, x = np.mgrid[90:1078, 5920:7386]
    lead, trail = 7037 - .955 * y, 7277 - .381 * y
    cap = np.clip((y - 90) / 960, 0, 1)
    head, end = lead + 40, trail - 60 - 17 * cap
    d = ImageDraw.Draw(canvas)
    d.polygon([(7015, 90), (7305, 90), (6948, 1040), (6916, 1088),
               (6885, 1108), (6834, 1122), (6690, 1126), (6300, 990)], SKY)
    # Join the dark stripe to the fin. Only the painted part of the rudder
    # curves into the stripe. The light-blue border continues further aft.
    rim_y = np.arange(1050, 89, -1)
    edge = [(round(7277 - .381 * yy - 60 - 17 * (yy - 90) / 960), int(yy))
            for yy in rim_y]
    d.polygon([(5880, 1020), (5970, 1014), (6080, 1004), (6120, 987),
               (6160, 961), (6991, 90), *reversed(edge),
               (6784, 1081), (6761, 1099), (6734, 1110), (6696, 1116),
               (5930, 1150)], ANA)
    v = (y - 90) * .815
    u = (x - head) / np.maximum(1, end - head)
    tx = 3893 - .875 * v + u * (132 + .513 * v)
    if right:
        tx = 6064 - tx
    ty = v + 3276
    red = np.asarray(src.getchannel("R"))
    ix, iy = tx.astype(int), ty.astype(int)
    fx, fy = tx - ix, ty - iy
    ix = np.clip(ix, 0, red.shape[1] - 2)
    g = ((1 - fx) * (1 - fy) * red[iy, ix] + fx * (1 - fy) * red[iy, ix + 1]
         + (1 - fx) * fy * red[iy + 1, ix] + fx * fy * red[iy + 1, ix + 1])
    alpha = (g - 27) / 218 * ((u > .015) & (u < .985) & (y > 230) & (y < 945))
    canvas.paste(WHITE, (5920, 90, 7386, 1078), _mask(alpha))


def _ana(canvas, src, right):
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 1404, 8000, 2000), fill=(175, 179, 184))
    # The two rising stripes intersect the window row between doors 2 and 3.
    d.polygon([(1900, 1404), (3030, 1404), (6960, 1163), (7050, 1154),
               (7110, 1140), (7178, 1122), (6900, 1081), (5600, 1060)], SKY)
    d.polygon([(365, 1404), (5810, 1025), (5968, 1014), (6040, 1013),
               (6120, 1001), (6620, 1077), (6696, 1116), (2080, 1404)], ANA)
    _ana_fin(canvas, src, right)
    _transfer(canvas, _decal(src, (315, 701, 424, 794), mode="grey"),
              (417, 1147, 86, 75), right)
    _transfer(canvas, _decal(src, (919, 641, 1311, 752), mode="blue"),
              (1084, 1092, 487, 126), right)
    _transfer(canvas, _decal(src, (1510, 664, 2069, 737), ANA, "blue"),
              (1915, 1104, 900, 100), right)
    d.ellipse((967, 1118, 1027, 1178), fill=(181, 0, 48))
    d.ellipse((5780, 1301, 5819, 1340), fill=(181, 0, 48))
    _registration(canvas, "JA795A", right, (6072, 1298, 210, 45))
    with Image.open(BASE / "jaltsurumaru.webp") as donor:
        _transfer(canvas, _decal(donor, (2832, 1391, 3004, 1422), INK),
                  (5412, 1300, 276, 39), right)


def _jal(canvas, src, right):
    # Crane and title are mirrored independently, keeping JAL legible on
    # both sides in projection space. The national mark stays aft of the title.
    crane = _decal(src, (3552, 3576, 3886, 3906), (183, 8, 31), "red")
    _transfer(canvas, crane, (6512, 450, 463, 457), right)
    # The donor has a door ruling over N. Reconstruct that one glyph from
    # its full-resolution corners before scaling onto the actual door mesh.
    title = _decal(src, (913, 624, 2526, 726), INK)
    alpha = title.getchannel("A")
    letter = Image.new("L", (165 * 6, 102 * 6))
    corners = [(347, 60), (583, 60), (733, 342), (842, 60), (1045, 60),
               (841, 592), (635, 592), (465, 278), (344, 592), (141, 592)]
    ImageDraw.Draw(letter).polygon([(x - 90, y - 12) for x, y in corners], 255)
    # Keep the adjacent A's right edge outside the replaced rectangle.
    alpha.paste(letter.resize((165, 102), Image.Resampling.LANCZOS), (482, 0))
    title.putalpha(alpha)
    _transfer(canvas, title, (1000, 1075, 1894, 117), right)
    d = ImageDraw.Draw(canvas)
    d.ellipse((2950, 1106, 2998, 1154), fill=(179, 0, 45))
    _transfer(canvas, _decal(src, (638, 720, 682, 762)), (788, 1152, 44, 44), right)
    _transfer(canvas, _decal(src, (3171, 1242, 3338, 1298), INK),
              (5629, 1140, 204, 57), right)
    _registration(canvas, "JA735J", right, (6051, 1136, 239, 57))
    _transfer(canvas, _decal(src, (2832, 1391, 3004, 1422), INK),
              (6043, 1302, 255, 40), right)


def paint(code, side):
    """Return a nose-left XY side sheet at 100 pixels per metre, RGB."""
    if code not in ("ANA", "JAL") or side not in ("left", "right"):
        raise ValueError((code, side))
    canvas = Image.new("RGB", (8000, 2000), WHITE)
    name = "ana" if code == "ANA" else "jaltsurumaru"
    with Image.open(BASE / (name + ".webp")) as raw:
        (_ana if code == "ANA" else _jal)(canvas, raw.convert("RGB"), side == "right")
    return canvas
