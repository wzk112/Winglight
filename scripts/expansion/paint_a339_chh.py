"""Hainan A330-941 B-32MU, November-December 2025 delivery scheme.

Run .venv/bin/python scripts/expansion/paint_a339_chh.py from the checkout.
The fuselage is the 343 kit's original side UV and windows. The tail symbol
and Chinese lettering are isolated from the same project's CHH paint. Airframe
and logo references, artwork licences and limits are in the adjacent NOTES.md.
"""
from pathlib import Path
import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
LIVERIES = ROOT / 'Sources/Winglight/Resources/Liveries'
ART = ROOT / 'ThirdParty/Expansion/paint_a339_chh'
OUTPUT = LIVERIES / 'ex-a339-chh.png'
K = 2
RED = (231, 5, 35)
GOLD = (255, 210, 0)
TITLE = (164, 12, 27)
BLACK = (21, 22, 26)
WHITE = (250, 249, 247)
SIZE = (2048 * K, 1024 * K)


def source(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Wrong source file {path}')
    return Image.open(path).convert('RGB')


def path(start, *curves):
    """Cubic segments in right-side model UV texels."""
    points = [start]
    for ctrl in curves:
        if len(ctrl) == 2:
            points.append(ctrl)
            continue
        p = np.asarray([points[-1], ctrl[:2], ctrl[2:4], ctrl[4:]])
        t = np.linspace(0, 1, 180)[:, None]
        points.extend((1-t)**3*p[0]+3*t*(1-t)**2*p[1]+3*t*t*(1-t)*p[2]+t**3*p[3])
    return points


def font(text, weight='Bold'):
    # No font file is copied into the output. The Chinese glyphs in
    # the carrier wordmark are taken directly from the upstream CHH atlas.
    options = [Path('/System/Library/Fonts/Supplemental/Arial' + (' ' + weight if weight else '') + '.ttf'),
               Path('/usr/share/fonts/truetype/liberation2/LiberationSans-' + (weight or 'Regular') + '.ttf')]
    f = ImageFont.truetype(str(next(x for x in options if x.exists())), 145)
    glyphs = Image.new('L', (2600, 210))
    ImageDraw.Draw(glyphs).text((3, 0), text, font=f, fill=255)
    return glyphs.crop(glyphs.getbbox())


def paint():
    blank = source(ART / '343_blank.png', '93ca24e8e3043eee1ec7e31dae78af09f2b4506409f6d9e104faef3e7ba969db')
    donor = source(LIVERIES / '330-91ed52106ddbe9.png', '128253945bffdd13169f74f433fda9ca4795f38a271e281197c6013529a16a25')
    # Extract the gold motif as a mask, without the source A332 fin shadow
    # or tail number. The destination fin has a shorter root-to-tip height.
    donor_gold = np.array(donor.crop((48, 40, 346, 299)), dtype=float)
    mask = (donor_gold[:, :, 1] - donor_gold[:, :, 2]) / 189
    fin_mask = Image.fromarray((np.clip(mask, 0, 1) * 255).astype('uint8'))
    # Preserve each of the four original Han characters independently.
    ink = np.array(donor.crop((1540, 345, 1700, 378)), dtype=float)
    han = (ink[:, :, 0] - ink[:, :, 1]) / 155
    glyphs = []
    for region in np.split(han, 4, axis=1):
        g = Image.fromarray((np.clip(region, 0, 1) * 255).astype('uint8'))
        glyphs.append(g.crop(g.point(lambda v: 0 if v < 40 else v).getbbox()))

    base = blank.resize(SIZE, Image.Resampling.LANCZOS)
    shapes = Image.new('RGB', SIZE, 'white')
    d = ImageDraw.Draw(shapes)

    # Positions referenced against the four port and starboard exits, not a
    # global stretch of the A332 skin. The two sides have independent UV origins.
    for port in (False, True):
        def xy(x, y):
            return (round((2046-x if port else x)*K), round((y+(486 if port else 0))*K))

        def box(l, t, r, b):
            x, y = xy(l, t)
            u, v = xy(r, b)
            return min(x, u), y, max(x, u), v

        def fill(color, *curve):
            d.polygon([xy(x,y) for x,y in path(*curve)], fill=color)

        def mark(mask, color, *bounds):
            x, y, r, b = box(*bounds)
            m = mask.resize((r-x,b-y), Image.Resampling.LANCZOS)
            shapes.paste(color, (x,y,r,b), m)

        # These delimiters avoid the two separate engine and winglet UV islands.
        # The lower gold sweep touches the fairing only near the aft wing root.
        fill(GOLD, (0,340), (387,369), (660,425,879,422,1132,420),
             (1334,424,1554,478,1780,520), (1746,530),
             (1478,487,1202,402,892,446),
             (592,500,464,495,355,481), (0,420))
        fill(RED, (0,47 if port else 34), (322,47 if port else 34), (322,296),
             (445,311), (470,307,499,325,529,332),
             (709,384,764,389,1018,397),
             (1416,407,1552,486,1780,520),
             (1541,492,1344,423,1152,422),
             (914,416,688,478,382,470), (0,426))
        fill(GOLD, (391,310), (454,314), (629,381,821,396,1148,405),
             (782,403,597,397,391,310))
        # Fin symbol, including its slightly darker lower edge.
        emblem = fin_mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if port else fin_mask
        mark(emblem, (174, 63, 10), 38, 82, 333, 298)
        mark(emblem, GOLD, 38, 81, 333, 297)
        # Far side of the APU and two sides of the root curve are red.
        fill(RED, (0,345), (145,349), (194,397), (0,407))

        # Right side reads 空航南海, left side reads 海南航空. The glyphs
        # themselves are never mirrored. English is left-to-right on both sides.
        for j, g in enumerate(glyphs):
            x = 1655 - j*29
            mark(g, TITLE, x, 360, x+24, 379)
        mark(font('Hainan  Airlines'), TITLE, 1210, 360, 1435, 379)
        mark(font('B-32MU'), BLACK, 631, 350, 707, 361)
        mark(font('AIRBUS A330neo'), BLACK, 501, 423, 556, 429)
        mark(font('HNA'), TITLE, 1897, 385, 1915, 391)

        # Small symmetrical red HNA symbol beside the Chinese titles.
        xmid, ymid = 1697, 369
        def crest(points):
            return [xy(xmid+side*x, ymid+y) for x,y in points]
        for side in (-1,1):
            # Stylised twin clasp, lower counter-rotating loops, sun.
            d.polygon(crest(path((10,-8), (18,-2,10,0,5,2),
                                 (2,3,1,5,0,8), (-1,2), (8,-1,13,-2,10,-8))),fill=TITLE)
            d.polygon(crest(path((8,-9), (9,-5,6,-2,0,-2),
                                 (0,1), (7,0,12,-5,8,-9))),fill=TITLE)
            d.line(crest(path((0,5),(6,-1,14,4,9,8),(7,9,5,8,5,7))),
                   fill=TITLE,width=K*2,joint='curve')
        d.ellipse(box(xmid-2,ymid-9,xmid+2,ymid-5),fill=TITLE)
        # Exits have gold pinstriping, the aft door has white contrast lines.
        for j, door in enumerate([(405,357,451,432), (882,372,910,431),
                                   (1450,362,1489,433), (1839,362,1880,433)]):
            if j == 0:
                d.rounded_rectangle(box(*door), radius=K*5, outline=WHITE, width=K*4)
            d.rounded_rectangle(box(*door), radius=K*5, outline=(222, 155, 50), width=K)

    # Keep native doors, glazing, latches and seams. For the red rear section,
    # isolate the original glazing and add the narrow contrasting frame.
    image = np.asarray(base, dtype=np.uint16)
    tint = np.asarray(shapes, dtype=np.uint16)
    result = ((image * tint+127)//255).astype('uint8')
    for yoff, x1, x2 in ((0, 458, 1400), (486, 646, 1590)):
        s = np.s_[(378+yoff)*K:(409+yoff)*K, x1*K:x2*K]
        panes = image[s]
        dark = (panes.max(axis=2)<179)
        frame = np.asarray(Image.fromarray((dark*255).astype('uint8')).filter(ImageFilter.MaxFilter(5)))>0
        result[s][frame] = WHITE
        result[s][dark] = panes[dark]
    # Restore safety instructions from the kit, including their white patch
    # where the access hatch is painted red.
    for x, y in ((428,395), (1618,881)):
        s = np.s_[(y-18)*K:(y+16)*K,(x-16)*K:(x+16)*K]
        layer = image[s]
        result[s][layer.min(axis=2)<218] = WHITE
    # Tapered metal stabilizer mounting plate and exhaust cone.
    for box in [(126,338,220,396), (1826,824,1920,882), (27,332,65,383), (1982,818,2020,869)]:
        x0, y0, x1, y1 = [v*K for v in box]
        s = np.s_[y0:y1, x0:x1]
        metal = image[s].max(axis=2)<225
        result[s][metal] = image[s][metal]
    # New materials are opaque. Retain a few texels of colour outside the
    # silhouette to prevent dark mipmap seams along the roof and leading edge.
    invalid = image.max(axis=2)<5
    for _ in range(7):
        if not invalid.any():
            break
        for axis, step in ((0,1),(0,-1),(1,1),(1,-1)):
            mask = invalid & ~np.roll(invalid,step,axis)
            dst = np.nonzero(mask)
            src = list(dst)
            src[axis] = (src[axis]-step)%invalid.shape[axis]
            result[dst] = result[tuple(src)]
            invalid[mask] = False
    Image.fromarray(result).save(OUTPUT)
    print(OUTPUT, SIZE, hashlib.sha256(OUTPUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    paint()
