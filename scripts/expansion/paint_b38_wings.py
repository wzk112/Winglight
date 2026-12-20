"""737-8 wing atlas, projected in metres from the calibrated model.

Rows 2816..4095 contain four separate skins. The lateral offset below
removes most sweep in UV space and is undone when drawing markings.
Winglets, metallic lips, gear, engines and pylons have separate materials.

References for marking placement:
https://www.gov.cn/zhengce/zhengceku/2022-08/18/content_5705858.htm
https://www.law.cornell.edu/cfr/text/14/45.25
"""
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = 2816
SIDE = 2048
HEIGHT = 640
X_SCALE, Z_SCALE, SWEEP = 131, 87, .40
SKIN = (198, 201, 205)
BLACK = (33, 36, 40)
MARKS = {"CSN": ("中国南方航空", "B-205P"), "CXA": ("厦门航空", "B-20DX")}


def _uv(r, z):
    return X_SCALE*r-204, 474 + Z_SCALE*(z-SWEEP*(r-2))


def assign_wing_uv(data, audit):
    """Use a single projection per triangle to avoid interpolation across islands."""
    start = 0
    for obj in audit:
        end = start + obj["triangles"]*3
        wing = data[start:end]
        start = end
        name = obj["name"]
        if not name.startswith(("wing.L", "wing.R", "spoiler.", "aileron.",
                                "flap.L", "flap.R", "flap.kruger", "slat.L", "slat.R")):
            continue
        tri = wing.reshape(-1, 3, 16)
        right = tri[:, :, 0].mean(1) > 0
        lower = tri[:, :, 5].mean(1) < 0
        u, v = _uv(abs(tri[:, :, 0]), tri[:, :, 2])
        assert u.min() >= 8 and u.max() < SIDE-8, name
        assert v.min() >= 8 and v.max() < HEIGHT-8, name
        tri[:, :, 12] = (u + SIDE*right[:, None]) / 4096
        tri[:, :, 13] = (v + BASE + HEIGHT*lower[:, None]) / 4096
        tri[:, :, 14] = 10


def _font(cjk):
    fonts = ("/System/Library/Fonts/STHeiti Medium.ttc",
             "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc") if cjk else (
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    path = next((f for f in fonts if Path(f).is_file()), None)
    if not path:
        raise RuntimeError("Wing marks require a CJK sans-serif and a bold Latin font")
    return ImageFont.truetype(path, 200)


def _titles(tile, code, registration, scale):
    """Read in the aircraft's direction of flight on both upper and lower views."""
    text = MARKS[code][int(registration)]
    cjk = not registration
    glyphs = _font(cjk)
    # The manufacturer-specific stencils have been approximated. Preserve the
    # registration character aspect ratio 2:3, top towards the leading edge.
    h = .68 if registration else .62
    w = h*(2/3) if registration else h*.97
    step = w + (.17 if registration else .21)
    px = 320
    ink = Image.new("L", (round(px*(step*(len(text)-1)+w)), round(px*h)), 0)
    for i, char in enumerate(text):
        glyph = Image.new("L", (320, 320))
        ImageDraw.Draw(glyph).text((155, 155), char, anchor="mm", font=glyphs, fill=255)
        height = round(px*h/(6 if char == "-" else 1))
        glyph = glyph.crop(glyph.getbbox()).resize((round(w*px), height), Image.Resampling.LANCZOS)
        ink.paste(glyph, (round(step*px*i), (ink.height-height)//2))
    # On the underside of the port wing the observer sees the tip on
    # the right; on the starboard underside the company name runs inboard.
    direction = 1 if registration else -1
    u, v = _uv(11.48, 1.54)
    c = 1/math.sqrt(1+SWEEP*SWEEP)
    s = SWEEP*c
    ax, az = px*direction/(X_SCALE*c), px*direction*s/Z_SCALE
    bz = px*c/Z_SCALE
    inverse = (ax/scale, az/scale, ink.width/2-ax*u-az*v,
               0., bz/scale, ink.height/2-bz*v)
    mask = ink.transform(tile.size, Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC)
    tile.paste(BLACK, (0, 0, *tile.size), mask)


def _skin(code, right, lower):
    scale = 2
    tile = Image.new("RGB", (SIDE*scale, HEIGHT*scale), SKIN)
    draw = ImageDraw.Draw(tile)

    def pt(r, z):
        u, v = _uv(r, z)
        return (round(u*scale), round(v*scale))

    def line(coords, color=(134, 142, 149), width=.8):
        draw.line([pt(*q) for q in coords], fill=color,
                  width=max(1, round(width*scale)), joint="curve")

    def poly(coords, fill):
        draw.polygon([pt(*q) for q in coords], fill=fill)

    # Piecewise panel paths through sections of the actual Winglight 737-8
    # mesh. Here r is distance from the centreline, z increases aft.
    def front(r):
        return .492*r-4.77 if r >= 5.1 else .662*r-5.80

    def rear(r):
        return .302*r-.84 if r >= 5 else .567-.043*r

    def chord(r):
        return .243*r+.272 if r >= 5 else 1.657-.034*r

    metal = (181, 187, 192)
    border = (111, 120, 128)
    # Moving surfaces and walks have independent chordwise divisions.
    poly([(1.5, -.0), (1.5, 2.2), (4.98, 1.75), (4.98, .20)], (203, 206, 209))
    poly([(5., .20), (5., 1.79), (10.5, 3.), (10.5, 1.91)], (204, 207, 210))
    poly([(10.5, 2.31), (10.5, 3.04), (14.2, 4.), (14.2, 3.41)], (202, 205, 208))
    for r in (5.10, 8.04, 10.85, 13.63, 16.49):
        line([(r,front(r)-.55), (r-.19,front(r-.19))],border,1.5)
    line([(r,front(r)) for r in (5.10,8.04,10.85,13.63,16.49)],border,1.45)
    line([(2.,front(2.)), (4.56,front(4.56))],border)
    line([(r, rear(r)) for r in (1.7,4.98,5.,10.5,14.2)],border,1.35)
    line([(2.,1.18),(3.9,1.07),(3.9,1.8)],border)
    line([(5.35,1.52),(5.48,1.16),(10.21,2.39),(10.20,2.7)],border)
    for r in (2.22, 4.46, 5.0, 6.06, 7.08, 8.09, 9.12, 10.45, 10.57, 14.19):
        aft = chord(r) if r in (5.,10.45,10.57,14.19) else rear(r)+.44
        line([(r, rear(r)-.12), (r-.16,aft+.02)],border,1.15)
    line([(2.17,.97),(4.46,.89)],border)
    line([(4.94,.88),(10.39,2.46)],border)
    line([(10.57,2.71),(12.69,3.34),(12.69,3.54)],border)
    # Rib joints, removable panel seams, spar caps and fastener rows.
    for r in np.arange(2.4,16.5,.60):
        line([(r, front(r)), (r, rear(r))], (169, 177, 183),.5)
    for q in (.18, .74):
        line([(r,front(r)*(1-q)+rear(r)*q) for r in (2.,4.88,5.12,10.55,16.5)], metal)
    if lower:
        # The underwing access panels line up near the rear spar.
        for r in np.arange(3.3, 15.97, .535):
            if abs(r-4.9)<.34:
                continue
            z=rear(r)-(.54 if r<6.4 else .39)
            w=.181 if r<14 else .141
            x,y=pt(r-w,z-SWEEP*w-.094)
            X,Y=pt(r+w,z+SWEEP*w+.094)
            draw.rounded_rectangle((x,y,X,Y),radius=8*scale,fill=(192,196,201),
                                   outline=(154,162,170),width=2)
        for r in (2.97,6.12,8.98,13.67):
            u,v=pt(r,front(r)+.38)
            draw.ellipse((u-11*scale,v-8*scale,u+11*scale,v+8*scale),outline=border,width=scale)
        # Boundaries of the retracted gear doors beside the root.
        line([(2.16,-.37),(3.07,-.27),(3.07,.31),(2.20,.34)],border,1.2)
    else:
        # 737 overwing escape route and walk boundary, two exits per wing.
        line([(1.78,-3.65),(2.88,-3.65),(5.63,-1.80),(14.85,2.65),
              (14.85,3.32),(10.54,2.13),(5.87,.51)],(75,82,88),1.8)
        line([(3.52,-3.09),(3.52,1.80)],BLACK,3.5)
        for r in (2.52,3.20):
            for z in (-1.86,-.96,-.06,.84):
                line([(r,z-.19),(r,z+.19)],BLACK,4.5)
                poly([(r-.107,z+.079),(r,z+.252),(r+.107,z+.079),
                      (r,z+.137)],BLACK)
        for r in (5.10,10.78,13.67):
            u,v=pt(r,rear(r)-.38)
            draw.ellipse((u-6*scale,v-4*scale,u+6*scale,v+4*scale),
                         fill=metal,outline=border,width=scale)
    if code in MARKS:
        _titles(tile, code, registration=(right != lower), scale=scale)
    return tile.resize((SIDE, HEIGHT),Image.Resampling.LANCZOS)


def paint_wings(im, code):
    """Write only rows 2816 to 4095 of the parent livery atlas."""
    assert im.size == (4096, 4096)
    for lower in (False, True):
        for right in (False, True):
            im.paste(_skin(code, right, lower), (SIDE*right, BASE+HEIGHT*lower))
