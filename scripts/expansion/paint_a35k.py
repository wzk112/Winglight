"""A350-1000 paint adaptation, port and starboard calculated separately.

Use the A350 ACAP door stations from the companion mesh build. Raster sources
are GPL FlightGear skins already distributed with the base Winglight pack.
No aircraft photo or manufacturer drawing is sampled into the texture.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
L = ROOT / "Sources/Winglight/Resources/Liveries"
OUT = ROOT / ".build/expansion/paint_a35k"
OUT.mkdir(parents=True, exist_ok=True)
WHITE = (255, 255, 255)
BLACK = (15, 16, 20)
A359 = {
    r["code"]: r for r in json.loads((L / "catalog.json").read_text())
    if r["id"] in {"a359-xwb-CPA-extra", "a359-xwb-JAL-extra", "a359-xwb-CSN-extra"}
}
def door_edges(centres, length):
    return np.r_[0., (np.asarray(centres)[:,None]+[-.66,.66]).ravel(), length]


NEW = door_edges([6.82, 23.30, 42.38, 59.53], 73.79)
OLD = door_edges([6.75048, 18.73836, 37.818085, 52.420807], 66.8)


def source(code):
    record = A359[code]
    path = L / record["texture"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sources"][1]["sha256"]
    with Image.open(path) as im:
        assert im.size == (4096, 4096)
        return im.convert("RGB")


def wordmark(src, cathay):
    # Use corresponding port letters to restore the starboard door seams and
    # vice versa. Neither door seam belongs in a stretched lettering mask.
    pair = (((2180, 120, 3370, 232), (1816, 1331, 3006, 1443)) if cathay else
            ((1483, 132, 3207, 243), (1981, 1328, 3705, 1439)))
    a, b = [np.asarray(src.crop(box), dtype=float) for box in pair]
    if cathay:
        mask = np.maximum(a[:, :, 1] - a[:, :, 0], b[:, :, 1] - b[:, :, 0]) * (255/107.)
    else:
        mask = np.maximum(255-a[:, :, 0], 255-b[:, :, 0])
        mask[:, 897:1017] = 255-b[:, 897:1017, 0]
        mask[:, 701:829] = 255-a[:, 701:829, 0]
        mask[mask < 55] = 0
    alpha = Image.fromarray(mask.clip(0, 255).astype('uint8'))
    return alpha.crop(alpha.getbbox())


def stamp_mark(im, door_blank, mask, cathay, port):
    """Inverse-map horizontal station before compositing original panel lines."""
    lo, hi, bottom, height = (8.43, 21.10, 1.29, 1.08) if cathay else (10.40, 29.35, 1.25, .95)
    ink = (0, 92, 98) if cathay else BLACK
    uv_origin, uv_direction, y_axis = (.278749, .02093, .3669) if port else (.98738, -.020908, .0703)
    box = (1808, 1314, 3850, 1447) if port else (1368, 115, 3376, 247)
    door = (2674, 1380, 2812, 1453) if port else (2366, 167, 2506, 248)
    d = ImageDraw.Draw(im)
    # A350 liveries share the same unbranded D2 panel on the CSN atlas.
    d.rectangle(box, fill=WHITE)
    d.line((box[0], 1368 if port else 152, box[2], 1368 if port else 152),
           fill=(222, 222, 222), width=2)
    im.paste(door_blank.crop(door), door)
    if not cathay:
        # Copy a national flag to each side, always behind the last letter.
        flag = source("JAL").crop((1377, 166, 1439, 209))
        mid = round(4096 * (uv_origin + uv_direction * np.interp(30.24, NEW, OLD)))
        fy = round((y_axis - .021 * (bottom + height*.5 - .523))*4096)
        im.paste(flag, (mid - flag.width//2, fy - flag.height//2))
    x0, x1 = np.sort(4096 * (uv_origin + uv_direction * np.interp([lo, hi], NEW, OLD)))
    x0, x1 = int(x0), int(np.ceil(x1))
    y0 = round((y_axis - .021 * (bottom+height - .523)) * 4096)
    h = round(height * .021 * 4096)
    unwrapped = np.asarray(mask.resize((int((hi-lo)*86), h), Image.Resampling.LANCZOS))
    stations = np.interp(((np.arange(x0,x1)+.5)/4096 - uv_origin)/uv_direction, OLD, NEW)
    x = ((stations-lo)/(hi-lo) if port else (hi-stations)/(hi-lo)) * unwrapped.shape[1] - .5
    warped = np.empty((h, x1-x0), np.uint8)
    for j, row in enumerate(unwrapped):
        warped[j] = np.interp(x, np.arange(len(row)), row, left=0, right=0)
    panel = np.asarray(im.crop((x0, y0, x1, y0+h)))[:, :, 0]
    # The wordmark crosses D2 on JAL only. Preserve the real door seams.
    warped[panel < 190] = 0
    im.paste(ink, (x0, y0, x1, y0+h), Image.fromarray(warped))


def glyph(letter, size):
    # Draw the few missing characters without platform-specific font files.
    paths = {
        "W": [(0,0),(.155,0),(.30,.74),(.436,.18),(.564,.18),(.70,.74),(.845,0),(1,0),
              (.775,1),(.63,1),(.5,.46),(.37,1),(.225,1)],
        "X": [(0,0),(.2,0),(.50,.365),(.80,0),(1,0),(.615,.49),(1,1),(.80,1),
              (.50,.629),(.2,1),(0,1),(.385,.49)],
        "1": [(0,.23),(.56,0),(1,0),(1,1),(.43,1),(.43,.30),(0,.47)]
    }
    w,h=size
    tmp=Image.new("L",(w*8,h*8),0)
    ImageDraw.Draw(tmp).polygon([(round(x*(w*8-1)), round(y*(h*8-1))) for x,y in paths[letter]], fill=255)
    return tmp.resize(size,Image.Resampling.LANCZOS)


def replace_glyph(im, char, rect, bg, flipped=False):
    x,y,x1,y1=rect
    alpha=glyph(char,(x1-x,y1-y))
    if flipped:
        alpha=alpha.transpose(Image.Transpose.ROTATE_180)
    im.paste(bg,(x-2,y-2,x1+2,y1+2))
    im.paste((0,0,0),rect,alpha)


def tail_numbers(im, cathay):
    if cathay:
        # B-LRA -> B-LXA, full marks on the fuselage and XA on the gear doors.
        mint=im.getpixel((2557,970))
        for x,y in ((2494,947),(2731,2269)):
            replace_glyph(im,"X",(x,y,x+18,y+24),mint)
        replace_glyph(im,"X",(995,1888,1049,1957),WHITE)
        replace_glyph(im,"X",(1075,2165,1129,2234),WHITE,True)
        # Move the Swire flag and titles as a single layer so the split
        # between D3 and D4 doesn't stretch them out of proportion.
        for left,top in ((2422,778),(2574,2100)):
            tile = im.crop((left, top, left+204, top+51))
            im.paste(WHITE,(left,top,left+204,top+51))
            im.paste(tile.resize((172,51), Image.Resampling.LANCZOS),
                     (left if top<1000 else left+32, top))
        # Match the slightly cooler belly of the -1000 reference.
        for area in ((0,0,4088,1208),(1050,1210,4090,2520),(0,2520,4070,3140)):
            a = np.array(im.crop(area)).astype(float)
            pale = (np.abs(a[:,:,1]-a[:,:,2])<8) & (a[:,:,1]-a[:,:,0]>15) & (a[:,:,0]>126)
            a[pale] = np.clip(a[pale] + [13, 1, 6], 0, 255)
            im.paste(Image.fromarray(a.astype(np.uint8)),area)
    else:
        # JA04XJ -> JA04WJ, plus the small Airbus model legends on both sides.
        for x,y in ((2149,782),(3122,2105)):
            replace_glyph(im,"W",(x,y,x+29,y+35),WHITE)
        replace_glyph(im,"W",(1070,1888,1130,1957),WHITE)
        replace_glyph(im,"W",(949,2165,1009,2234),WHITE,True)
        for x,y in ((2151,954),(3171,2277)):
            zero=im.crop((x+17,y-1,x+34,y+17))
            im.paste(WHITE,(x-1,y-1,x+62,y+17))
            im.paste(BLACK,(x,y,x+8,y+16),glyph("1",(8,16)))
            for n in range(3):
                im.paste(zero,(x+9+17*n,y-1))
        # D3-D4 plug compensation for the small UNICEF strip.
        for left,top in ((2420,778),(2602,2099)):
            tile=im.crop((left,top,left+178,top+67))
            im.paste(WHITE,(left,top,left+178,top+67))
            im.paste(tile.resize((149,67),Image.Resampling.LANCZOS),(left if top<1000 else left+29,top))


def build(code, english, reg):
    base = A359[code]
    im = source(code)
    cathay=code=="CPA"
    doors=source("CSN")
    mask=wordmark(im, cathay)
    for port in (True,False):
        stamp_mark(im,doors,mask,cathay,port)
    tail_numbers(im,cathay)
    file=L/f"ex-a35k-{code}.png"
    im.save(file,compress_level=8)
    derivative=dict(file=file.name,url=base["sources"][1]["url"],
                    sha256=hashlib.sha256(file.read_bytes()).hexdigest(),size=list(im.size),bytes=file.stat().st_size,
                    derivedFrom=[base["sources"][1], A359["CSN"]["sources"][1]],
                    recipe="scripts/expansion/paint_a35k.py",license="GPL-2.0-only")
    wing=base['sources'][0]
    return dict(id=f"a35k-xwb-{code}",code=code,title=base["title"],english=f"{english} ({reg} reference)",
        region=base["region"],aircraft="a35k",model="a35k-xwb",texture=file.name,textures=[wing["file"],file.name],
        engineTexture=None,resolution=4096,textureSize=list(im.size),special=False,
        note=f"Trent XWB-97 · 参照 {reg} 调整机身字标和注册号，局部细节为近似适配",
        sources=[wing,derivative],
        credit="sriemmanuel787 / Naviat, Sbyx, Jormappapa and A350XWB contributors. Winglight A350-1000 adaptations.")


if __name__ == "__main__":
    rows=[build("CPA","Cathay Pacific","B-LXA"),build("JAL","Japan Airlines","JA04WJ")]
    (OUT/"rows.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
    for row in rows:
        print(row["id"],row["texture"],row["sources"][1]["sha256"])
