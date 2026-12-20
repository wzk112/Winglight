"""Side-view layers for the 777-300ER VMD atlas baker, in 100 px per metre.

Both views use nose-left airframe coordinates. The words, flags and Taegeuk
are reversed on the starboard source so that they read normally after baking.
See ThirdParty/Expansion/paint_b77_ka/NOTES.md for attribution and evidence.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

SOURCE = Path(__file__).resolve().parents[2] / 'ThirdParty/Expansion/paint_b77w'
WHITE = (247, 248, 249)
BLACK = (17, 19, 26)
SKY = (121, 202, 237)
NAVY = (15, 52, 109)


def _stamp(plane, patch, position, size, flip=False, ink=None):
    if flip:
        patch = ImageOps.mirror(patch)
    patch = patch.resize(size, Image.Resampling.LANCZOS)
    if ink is None:
        plane.paste(patch, position)
    else:
        plane.paste(Image.new('RGB', size, ink), position, patch)


def _korean(src, flip):
    im = Image.new('RGB', (8000, 2000), SKY)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 1277, 7999, 1353), (178, 181, 183))
    d.rectangle((0, 1354, 7999, 1999), WHITE)

    # Door 2's frame was baked into the GeoFS art. Remove it so the VMD
    # door and windows remain the only ones in the final UV maps.
    title = np.array(src.crop((744, 586, 1992, 732)))
    for x, y in ((661-4, 115-11), (759-4, 115-11)):
        title[y-1:, x-1:x+6] = title[y-1:, x+6:x+7]
    title[102:107, 663:754] = title[101:102, 663:754]
    # Keep the roundel's white area and its metallic outline.
    y, x = np.mgrid[:title.shape[0], :title.shape[1]]
    roundel = ((x-218)/78)**2+((y-73)/67)**2 < 1.01
    title[(~roundel) & (title[:,:,1] > 143)] = SKY
    logo = Image.fromarray(title)
    _stamp(im, logo, (895, 1038), (1510, 158), flip)
    # The sky blue at the upper and lower edges is matched to our color
    # field to avoid a tiled rectangle on the cylindrical skin.
    def label(crop, where, size, paper=179):
        mark = np.array(src.crop(crop).convert('L'), dtype=np.float32)
        alpha = Image.fromarray(np.clip((paper - mark) * (255 / (paper - 65)), 0, 255).astype('uint8'))
        _stamp(im, alpha, where, size, flip, NAVY)

    label((329, 702, 400, 764), (375, 1190), (84, 79))
    label((253, 868, 426, 906), (343, 1370), (237, 46), 206)
    label((3169, 1279, 3485, 1307), (5496, 1173), (352, 27))

    # A round emblem on the original port and starboard photos, preserving
    # the same red/blue orientation when viewed from each side.
    badge = src.crop((3571, 3577, 3852, 3860)).resize((404, 404), Image.Resampling.LANCZOS)
    if flip:
        badge = ImageOps.mirror(badge)
    mask = Image.new('L', (808, 808))
    ImageDraw.Draw(mask).ellipse((2, 2, 805, 805), fill=255)
    im.paste(badge, (6560, 441), mask.resize(badge.size, Image.Resampling.LANCZOS))
    _stamp(im, src.crop((3885, 3279, 3924, 3303)), (6991, 98), (73, 45), flip)

    # The donor is HL8217. Redraw just its last digit for the photographed
    # HL8210 and keep the condensed lettering proportions of the other five.
    reg = np.array(src.crop((3353, 3945, 3499, 3985)).convert('L'), dtype=np.float32)
    alpha = Image.fromarray(np.clip((185-reg)*2.3, 0, 255).astype('uint8'))
    alpha.paste(0, (121, 0, 146, 40))
    ImageDraw.Draw(alpha).rounded_rectangle((125, 4, 143, 35), radius=9, outline=255, width=5)
    _stamp(im, alpha, (6283, 911), (160, 42), flip, NAVY)
    return im


def _cubic(p, q, r, s):
    t = np.linspace(0., 1., 40)[:, None]
    return ((1-t)**3*np.array(p) + 3*t*(1-t)**2*np.array(q)
            + 3*t**2*(1-t)*np.array(r) + t**3*np.array(s))


def _fern():
    """Build continuous leaf silhouettes instead of carrying over old windows.

    Local XY station landmarks relative to the fifth passenger door.
    The leaf tips intentionally extend from the fuselage onto the fin.
    """
    s = 4
    shape = Image.new('L', (930*s, 510*s))
    d = ImageDraw.Draw(shape)

    def fill(parts, light=True):
        pts = [(round(x*s), round((y-505)*s)) for x, y in np.vstack(parts)]
        d.polygon(pts, 255 if light else 0)

    upper = _cubic((119, 660), (330, 555), (621, 801), (855, 549))
    lower = _cubic((818, 623), (720, 783), (379, 767), (82, 923))
    fill([_cubic((82, 923), (72, 830), (84, 745), (119, 660)), upper,
          _cubic((855, 549), (858, 590), (860, 636), (818, 642)), lower])

    # Negative spaces between the upward fronds. End nodes follow the stem.
    slots = [
        (95, 929, 144, 687, 154, 894), (192, 875, 247, 659, 249, 853),
        (294, 838, 336, 652, 330, 830), (367, 820, 405, 658, 403, 806),
        (435, 803, 464, 667, 466, 797), (485, 794, 516, 679, 524, 782),
        (539, 783, 568, 682, 574, 770), (590, 771, 611, 684, 619, 765),
        (634, 759, 655, 681, 666, 748), (680, 744, 693, 674, 705, 730),
        (721, 726, 724, 660, 743, 713), (757, 703, 753, 645, 774, 689),
        (781, 682, 779, 628, 793, 665), (807, 655, 803, 605, 815, 643)
    ]
    for a, b, c, f, g, h in slots:
        bend = (c-a)*.10
        w = g-a
        fill([_cubic((a, b+12), (a-bend, b-.22*(b-f)), (c-w*.75, f+(b-f)*.18), (c,f)),
              _cubic((c,f), (c+w*.58, f+(h-f)*.11), (g+w*.42, h-(h-f)*.36), (g,h+12))], False)

    # Stem and the trailing fronds. Unlike a reflected copy of the upper
    # edge, the taper and sweep here are quite different towards the belly.
    line = _cubic((36, 971), (358, 765), (713, 793), (828, 620))
    def height(x):
        return float(np.interp(x, line[:,0], line[:,1]))
    def width(x):
        return 38 - (x-36)*.039
    def section(a, b, margin):
        return [(x, height(x)+margin*width(x)) for x in np.linspace(a, b, 80)]
    fill([section(31,829,0),section(829,31,1)])
    ends = [(116,173,219,1007),(205,274,322,973),(292,350,386,961),
            (369,422,451,940),(433,486,510,911),(492,543,573,886),
            (549,591,630,857),(599,640,682,828),(647,684,727,796),
            (690,725,765,773),(730,755,798,744),(760,786,821,712),
            (793,806,833,681),(808,819,844,652)]
    for a, b, x, y in ends:
        left = (a+5,height(a+5)+.83*width(a+5))
        right = (b-5,height(b-5)+.83*width(b-5))
        dy = y-left[1]
        dx = x-a
        fill([_cubic(left, (a+.16*dx,left[1]+.52*dy), (x-.37*dx, y-.08*dy), (x,y)),
              _cubic((x,y), (x-.025*dx,y-.42*dy), (b+.45*(x-b),right[1]+.29*dy),right)])
    # Match the physical side projection; the reference was taken from a
    # slight bank and the local window baseline slopes by about 3 degrees.
    return shape.transform((1674,918), Image.Transform.AFFINE,
        (s/1.8,0,0,.054*s/1.8,s/1.8,-.054*s*615), Image.Resampling.BICUBIC)


def _new_zealand(src, flip):
    im = Image.new('RGB', (8000, 2000), WHITE)
    d = ImageDraw.Draw(im)
    # The black field starts near door 4 and sweeps forward under the belly.
    d.polygon([(6390,0),(5115,970),(4940,1123),(4610,1330),
               (4250,1510),(3910,1635),(3730,2000),(7999,2000),(7999,0)], BLACK)
    fern = _fern()
    im.paste(Image.new('RGB', fern.size, WHITE), (4865, 763), fern)

    # Mask out the diagonal fin boundary of the source before placing the koru.
    koru = src.crop((3509, 3515, 3918, 3948)).convert('L')
    valid = Image.new('L', koru.size)
    ImageDraw.Draw(valid).polygon([(0,220),(0,195),(160,23),(190,0),(338,0),
                                   (338,153),(409,153),(381,290),(330,290),
                                   (270,433),(77,433)],255)
    koru = Image.composite(koru,Image.new('L',koru.size),valid)
    _stamp(im,koru,(6553,345),(483,537),ink=WHITE)
    text = np.asarray(src.crop((637,607,2216,740)).convert('L'),dtype=np.float32)
    mask = np.clip((108 - text)*3.6,0,255).astype('uint8')
    # A small door frame at the 'Z' in the source atlas is not part of the lettering.
    mask[77:89, 752:823] = 0
    mask[81:133, 760:770] = 0
    mask[88:119, 861:868] = 0
    mask[129:133, 861:868] = 0
    for y in range(81,88):
        mask[y,823:873] = mask[80,823+y-80:873+y-80]
    _stamp(im,Image.fromarray(mask),(838,1071),(1805,129),flip,BLACK)
    alliance = src.crop((359,724,412,780)).convert('L')
    alliance = ImageOps.invert(alliance).point(lambda x: max(0,(x-41)*1.6))
    _stamp(im,alliance,(442,1188),(67,70),flip,BLACK)
    reg = src.crop((2728,1381,2866,1435)).convert('L')
    _stamp(im,reg,(6102,1330),(159,47),flip,WHITE)
    return im


def paint(code, side):
    if side not in ('left','right'):
        raise ValueError(side)
    path, painter = {'KAL':('Korean.webp',_korean),
                     'ANZ':('newzealand.webp',_new_zealand)}[code]
    with Image.open(SOURCE / path) as src:
        return painter(src.convert('RGB'), side=='right')
