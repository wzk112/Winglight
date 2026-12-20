"""Repaint the native A330-243 atlas for a historical 4R-ALC study.

Rebuild with .venv/bin/python scripts/expansion/paint_a332_alk.py.
See ThirdParty/Expansion/paint_a332_alk/NOTES.md for sources, GPL-2.0 and limits.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / "Sources/Winglight/Resources"
L = ASSET / "Liveries"
SOURCE = ROOT / "ThirdParty/Expansion/paint_a332_alk"
OUT = ROOT / ".build/expansion/paint_a332_alk"
BLANK = SOURCE / "243_blank.png"
REV = "f016c7c0ad8c6c48b7d9eed7ed7dde49dc69059d"
BASE_URL = f"https://raw.githubusercontent.com/JMaverick16/Airbus_A330/{REV}/Models/"
S = 5
WHITE, BLUE, NAVY = "#ffffff", "#0075b4", "#103e84"
RED, GREEN, ORANGE = "#c51635", "#00834f", "#e44824"
INK = "#1e2535"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plate(size):
    return Image.new("RGB", tuple(i*S for i in size), WHITE)


def draw_curve(im, colour, start, *segments, offset=0):
    """Filled outlines. Each segment is either an endpoint or a cubic."""
    points = [np.asarray(start, dtype=float)]
    t = np.linspace(0, 1, 65)[1:,None]
    for end in segments:
        if len(end) == 2:
            points.append(np.asarray(end))
            continue
        a = points[-1]
        b, c, d = np.asarray(end).reshape(3,2)
        points.extend((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d)
    ImageDraw.Draw(im).polygon([((x+offset)*S, y*S) for x,y in points],fill=colour)


def wordmark():
    # The A333 lettering is interrupted by the longer airframe's windows and
    # second doors. Reconstruct continuous outlines under A332 surface detail.
    im = plate((476,88))
    draw_curve(im, BLUE, (56,16), (51,0,18,1,15,15), (10,33,58,38,58,59),
               (59,89,11,93,0,70), (0,64), (9,81,43,82,45,65),
               (48,46,0,44,5,16), (9,-5,49,-4,55,10))
    draw_curve(im, BLUE, (69,23), (79,23), (82,25,82,29,82,32),
               (88,23,99,17,106,26), (96,23,82,35,81,51),
               (80,62,77,78,82,83), (70,83), (65,78,76,30,69,23))
    d = ImageDraw.Draw(im)
    d.ellipse((109*S,1*S,122*S,14*S),fill=BLUE)
    draw_curve(im, BLUE, (109,22), (136,23,111,70,122,83),
               (111,83), (104,77,119,36,109,22))
    draw_curve(im, NAVY, (135,1), (145,1), (151,13,144,63,144,75),
               (173,70,177,90,201,70), (183,96,168,76,135,83),
               (131,70,142,15,135,1))
    for dx in (0,186):
        draw_curve(im, NAVY, (171,32), (179,19,219,13,219,35),
                   (218,51,213,76,219,83), (208,83), (202,78,210,42,207,33),
                   (204,22,183,23,171,32), offset=dx)
        draw_curve(im, NAVY, (210,36), (204,46,167,44,166,63),
                   (164,84,188,90,201,71), (191,80,171,84,174,63),
                   (176,50,203,57,210,36), offset=dx)
        draw_curve(im, NAVY, (229,23), (240,23), (241,26,241,30,241,34),
                   (256,14,287,16,287,36), (287,49,282,75,287,83),
                   (277,83), (272,76,278,53,277,36), (277,23,256,21,242,41),
                   (238,52,236,77,241,83), (230,83), (224,77,234,31,229,23),
                   offset=dx)
    draw_curve(im, NAVY, (297,1), (307,1), (314,15,301,76,309,83),
               (298,83), (292,73,304,16,297,1))
    draw_curve(im, NAVY, (308,47), (322,32,328,22,350,21),
               (339,25,328,34,319,46), (327,58,336,77,349,83),
               (337,83), (329,82,317,60,308,47))
    return im


def fin():
    # Port coordinates, upper-left at (1548,490) in the native 243 paintkit.
    # Extend the peacock through the fin root onto the aft door itself.
    im = plate((500,380))
    draw_curve(im, RED, (6,351), (205,329,215,285,270,216),
               (329,136,417,139,452,59), (455,42,464,34,475,29),
               (458,52,471,88,431,116), (357,158,367,199,329,250),
               (298,301,232,345,6,351))
    draw_curve(im, RED, (453,49), (442,50,445,65,432,68), (439,65,436,53,453,49))
    ImageDraw.Draw(im).ellipse((459*S,43*S,464*S,48*S),fill=WHITE)
    draw_curve(im, GREEN, (116,300), (214,278,215,179,333,144),
               (246,178,286,272,116,300))
    draw_curve(im, ORANGE, (270,308), (366,272,348,190,390,149),
               (376,196,407,289,270,308))
    return im


def label(text, size, colour):
    # Single-line lettering for small stencils and the period URL.
    shapes = {
        "I": [[(0,0),(0,10)]],
        "B": [[(0,0),(5,0),(7,1),(7,3),(5,5),(0,5),(5,5),(7,6),(7,9),(5,10),(0,10),(0,0)]],
        "U": [[(0,0),(0,8),(2,10),(5,10),(7,8),(7,0)]],
        "S": [[(7,2),(5,0),(1,0),(0,2),(1,4),(6,6),(7,8),(5,10),(1,10),(0,8)]],
        " ": [[(0,0),(4,0)]],
        "3": [[(0,1),(2,0),(5,0),(7,2),(6,4),(3,5),(6,6),(7,8),(5,10),(1,10),(0,9)]],
        "0": [[(2,0),(5,0),(7,2),(7,8),(5,10),(2,10),(0,8),(0,2),(2,0)]],
        "2": [[(0,2),(2,0),(5,0),(7,2),(6,4),(0,10),(7,10)]],
        "4": [[(6,10),(6,0),(0,7),(8,7)]],
        "R": [[(0,10),(0,0),(5,0),(7,1),(7,4),(5,5),(0,5)],[(3,5),(7,10)]],
        "-": [[(0,5),(6,5)]], "L": [[(0,0),(0,10),(6,10)]],
        "A": [[(0,10),(3.5,0),(7,10)],[(1,7),(6,7)]],
        "C": [[(7,2),(5,0),(2,0),(0,2),(0,8),(2,10),(6,10),(7,8)]],
        "w": [[(0,3),(2,10),(5,3),(8,10),(10,3)]], ".": [[(0,9),(0,10)]],
        "s": [[(6,3),(2,3),(0,4),(1,6),(5,7),(6,9),(5,10),(0,10)]],
        "r": [[(0,10),(0,3)],[(0,5),(2,3),(5,3)]],
        "i": [[(0,3),(0,10)],[(0,0),(0,1)]], "l": [[(0,0),(0,10)]],
        "a": [[(0,3),(5,3),(6,4),(6,10)],[(6,6),(1,6),(0,7),(0,9),(1,10),(6,10)]],
        "n": [[(0,10),(0,3)],[(0,4),(2,3),(5,3),(6,5),(6,10)]],
        "k": [[(0,0),(0,10)],[(6,3),(0,7)],[(3,5),(6,10)]],
        "c": [[(6,3),(2,3),(0,5),(0,8),(2,10),(6,10)]],
        "o": [[(1,3),(5,3),(6,4),(6,9),(5,10),(1,10),(0,9),(0,4),(1,3)]],
        "m": [[(0,3),(0,10)],[(0,4),(1,3),(4,3),(5,4),(5,10)],
              [(5,4),(6,3),(9,3),(10,4),(10,10)]],
    }
    im = Image.new("L",(140*len(text),128))
    d = ImageDraw.Draw(im)
    x = 12
    for c in text:
        if c==" ":
            x+=60
            continue
        for path in shapes[c]:
            d.line([(x+10*u,12+10*v) for u,v in path],fill=255,
                   width=14 if c.isupper() or c.isdigit() else 11,joint="curve")
        x += max(p[0] for path in shapes[c] for p in path)*10+3*10
    stamp = im.crop(im.getbbox()).resize(size,Image.Resampling.LANCZOS)
    return Image.composite(Image.new("RGB",size,colour),Image.new("RGB",size,WHITE),stamp)


def repaint(donor):
    base = Image.open(BLANK).convert("RGB")
    native = np.asarray(base)
    # The common RR engines and wing tips retain identical UV footprints.
    src = Image.open(donor).convert("RGB")
    for box in [(350,63,930,227),(1115,578,1702,744),
                (960,66,2048,275),(6,565,1096,773),(1982,819,2018,868)]:
        base.paste(src.crop(box),box)
    art = Image.new("RGB", base.size, WHITE)
    mark = wordmark().resize((490,83),Image.Resampling.LANCZOS)
    for pos in [(289,814),(1278,340)]:
        art.paste(mark,pos)
    flag = src.crop((123,875,153,890))
    for pos in [(1836,377),(183,851)]:
        art.paste(flag,pos)
    bird = fin().resize((500,380),Image.Resampling.LANCZOS)
    art.paste(bird,(1548,490))
    art.paste(bird.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(6,16))
    for pos in [(58,41),(1978,515)]:
        art.paste(label("LC",(15,10),INK),pos)
    for pos in [(362,399),(1640,873)]:
        art.paste(label("4R-ALC",(51,10),INK),pos)
    for pos in [(1887,405),(112,879)]:
        art.paste(label("AIRBUS A330-200",(55,6),INK),pos)
    for pos in [(518,351),(1305,825)]:
        art.paste(label("www.srilankan.com",(232,18),"#263f67"),pos)
    combined = np.array(ImageChops.multiply(base,art))
    # Prevent painted titles, lettering and fin detail from tinting glazing,
    # fairing hardware, safety legends or the fixed night-emission mask.
    mask = np.asarray(Image.open(ASSET/"Models/a332-windows.png"))[:,:,0]>0
    keep = mask | (native.min(2)<138)
    for box in [(129,317,249,394),(1803,798,1924,868)]:
        x0,y0,x1,y1 = box
        keep[y0:y1,x0:x1] |= native[y0:y1,x0:x1].min(2)<210
    painted = np.asarray(base)
    combined[keep] = painted[keep]
    assert np.array_equal(combined[mask],native[mask])
    return Image.fromarray(combined)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows = {r["id"]:r for r in json.loads((L/"catalog.json").read_text())}
    rr = rows["a332-rr-CCA"]
    donor = rows["a333-rr-ALK"]
    original = next(s for s in donor["sources"] if s["file"]==donor["texture"])
    assert sha(BLANK) == "728e55833c72d959a2b00adfd734ac7ad057dc65c6c0275dbf71fee997a8ef5a"
    assert sha(L/donor["texture"]) == original["sha256"]
    output = L/"ex-a332-alk.png"
    image = repaint(L/donor["texture"])
    image.save(output)
    model = json.loads((ASSET/"Models/a332-rr.json").read_text())
    assert model["textureSlots"] == ["paint","pw_extra.png","wings_main.png",
                                     "wings_tail.png","rr_fan.png","pw_inside.png","ge_extra.png"]
    textures = [output.name] + rr["textures"][1:]
    info = dict(file=output.name,sha256=sha(output),size=list(image.size),
                bytes=output.stat().st_size,recipe="scripts/expansion/paint_a332_alk.py",
                inputs=[dict(url=BASE_URL+"243_blank.png",sha256=sha(BLANK)),original])
    sources = [info] + rr["sources"][1:]
    for name, s in zip(textures,sources,strict=True):
        assert name==s["file"] and sha(L/name)==s["sha256"]
    result = dict(id="a332-rr-ALK",code="ALK",aircraft="a332",model="a332-rr",
                  title=donor["title"],english=donor["english"]+" (4R-ALC)",
                  region=donor["region"],texture=output.name,textures=textures,
                  engineTexture=None,resolution=image.width,textureSize=list(image.size),
                  note="Trent 700 · 参考 4R-ALC 历史涂装重绘，局部标记近似",
                  special=False,fictional=False,sources=sources,
                  credit="JMaverick16/Airbus_A330 contributors, GPL v2. Winglight repaint.")
    (OUT/"rows.json").write_text(json.dumps([result],indent=2,ensure_ascii=False)+chr(10))
    print(result["id"], info["sha256"],image.size)


if __name__=="__main__":
    main()
