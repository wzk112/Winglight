"""Build the fictional Japan Transocean Air E190 scheme. See paint_e190/NOTES.md.

Uses calibrated E190 side projections, real cabin panes, the project's GPL
brand artwork, and the E-jet's native wing and engine UVs. No fonts or network
services are required. Run with .venv/bin/python scripts/expansion/paint_e190.py.
"""
from pathlib import Path
import hashlib
import json
import shutil
import math
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'ThirdParty/Expansion/paint_e190'
WORK = ROOT / '.build/expansion/paint_e190'
DEST = ROOT / 'Sources/Winglight/Resources/Liveries'
WORK.mkdir(parents=True, exist_ok=True)
WHITE = '#f9fafb'
INK = '#171b22'
RED = '#c71934'
JET = 'https://raw.githubusercontent.com/YV3399/E-jet-family-YV/1338d8f4a3cb884171f7136488e069e219d06611/Models/'
JTA = 'https://raw.githubusercontent.com/YV3399/737-800YV/9d967d89dd2ee0ae1bf01d00c49839a574aa9da5/Models/Liveries-800/JTA.png'
JAL = 'https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/JAL.png'
SOURCES = {
    DEST / 'boeing-JTA.png': 'aa89ccf15904625c9fcd9a146ce2bad6133eb1d8a93cabc63897c677209c60aa',
    DEST / 'extra-2bcc9343a8728b.png': '65ee351f6723ec0b443f3de0166634b588b621361d1a75be2d3d0c01005c2df9',
    SOURCE / 'wing.png': 'de22d20bec3526d2235a2f8d71ff03d598cf5820cf740835be3d2f5033fd8834',
    SOURCE / 'blank.png': 'e024755a441e992abb55e963032ca59ab56544038e48b4d0b96e4de34e715183'
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def title_mask():
    # Individually drawn letterforms. Shear the baseline-independent shapes so
    # the side reading direction, stroke and tracking match the 737 photo.
    widths = dict(J=78, A=110, P=94, N=100, T=94, R=99, S=95, O=105, C=103, E=87, I=31)
    line = Image.new('L', (4500, 200))
    x = 0
    for c in 'JAPAN TRANSOCEAN AIR':
        if c == ' ':
            x += 58
            continue
        w = widths[c]
        glyph = Image.new('L', (2*w, 200))
        d = ImageDraw.Draw(glyph)

        def poly(points, color=255):
            d.polygon([(2*a, 2*b) for a, b in points], fill=color)

        def rect(a, b, g, h, color=255):
            d.rectangle([2*a, 2*b, 2*g, 2*h], fill=color)

        def oval(a, b, g, h, color=255):
            d.ellipse([2*a, 2*b, 2*g, 2*h], fill=color)

        if c == 'J':
            rect(48, 0, 78, 58)
            oval(-1, 20, 78, 99)
            rect(0, 0, 47, 52, 0)
            oval(-9, 25, 47, 77, 0)
            rect(0, 50, 25, 76, 0)
            rect(0, 77, 42, 99)
        elif c == 'A':
            poly([(0, 100), (36, 0), (74, 0), (110, 100), (77, 100),
                  (72, 82), (37, 82), (32, 100)])
            poly([(42, 61), (55, 23), (66, 61)], 0)
        elif c in 'PR':
            rect(0, 0, 30, 100)
            rect(29, 0, 58, 67)
            oval(25, 0, 94, 67)
            rect(31, 22, 51, 45, 0)
            oval(40, 22, 64, 45, 0)
            if c == 'R':
                poly([(38, 55), (74, 52), (99, 100), (65, 100)])
        elif c == 'N':
            rect(0, 0, 27, 100)
            rect(73, 0, 100, 100)
            poly([(5, 0), (31, 0), (93, 100), (69, 100)])
        elif c == 'T':
            rect(0, 0, 94, 24)
            rect(32, 22, 62, 100)
        elif c == 'S':
            points = [(92, 30)]
            for control1, control2, end in [
                ((91, 9), (74, 0), (48, 0)), ((13, 0), (2, 13), (2, 31)),
                ((2, 61), (63, 54), (63, 69)), ((63, 83), (32, 84), (31, 66)),
                ((31, 66), (0, 66), (0, 66)), ((2, 93), (22, 100), (48, 100)),
                ((78, 100), (95, 89), (95, 68)), ((95, 35), (33, 42), (33, 28)),
                ((33, 16), (60, 16), (61, 30))]:
                p = np.array([points[-1], control1, control2, end])
                for t in np.linspace(0, 1, 29)[1:]:
                    u = 1-t
                    points.append(tuple(np.array([u**3, 3*u*u*t, 3*u*t*t, t**3]) @ p))
            poly(points)
        elif c in 'OC':
            oval(0, 0, 104, 99)
            oval(31, 22, 73, 77, 0)
            if c == 'C':
                rect(60, 37, 104, 60, 0)
        elif c == 'E':
            rect(0, 0, 30, 100)
            rect(30, 0, 87, 22)
            rect(30, 39, 80, 60)
            rect(30, 77, 87, 100)
        elif c == 'I':
            rect(0, 0, 31, 100)
        line.paste(glyph, (x, 0))
        x += 2*w + 19
    line = line.transform(line.size, Image.Transform.AFFINE, (1, .278, -55.6, 0, 1, 0),
                          Image.Resampling.BICUBIC)
    return line.crop(line.getbbox())


def pigment(image, box, red=True):
    # Isolate the coloured printed artwork from white and grey aircraft seams.
    rgb = np.array(image.crop(box).convert('RGB'), dtype=np.int16)
    opacity = rgb[:, :, 0] - rgb[:, :, 1] if red else 255-rgb[:, :, 0]
    a = np.clip((opacity - 5) * (255. / (208 if red else 244)), 0, 255).astype('uint8')
    mask = Image.fromarray(a)
    return mask.crop(mask.getbbox())


class Side:
    """Plane coordinates in metres from nose station, height above centre."""
    def __init__(self, image, right, is_fin=False):
        self.image = image
        self.draw = ImageDraw.Draw(image)
        self.right = right
        self.origin, self.top, span, height = (26.12, 9, 11, 20) if is_fin else (-1, 2.5, 38.24, 10)
        self.sx, self.sy = image.width/span, image.height/height

    def point(self, s, y):
        x = (s-self.origin)*self.sx
        return (round(self.image.width-x if self.right else x),
                round((self.top-y)*self.sy) + self.right*(self.image.height//2))

    def bounds(self, s1, y1, s2, y2):
        x0, t = self.point(s1, max(y1, y2))
        x1, b = self.point(s2, min(y1, y2))
        return min(x0, x1), t, max(x0, x1), b

    def decal(self, mask, color, *coords):
        a, b, c, d = self.bounds(*coords)
        self.image.paste(color, (a, b, c, d), mask.resize((c-a, d-b), Image.Resampling.LANCZOS))

    def seam(self, points, color='#dfe3e6', size=1):
        self.draw.line([self.point(*p) for p in points], color, size)

    def hatch(self, bounds, r, color='#adb6bc', width=2, fill=None):
        self.draw.rounded_rectangle(self.bounds(*bounds), radius=round(r*self.sy),
                                    outline=color, width=width, fill=fill)

    def dot(self, s, y, radius, color):
        self.draw.ellipse(self.bounds(s-radius, y-radius, s+radius, y+radius), color)

    def door(self, s1, s2, y1, y2, emergency=False):
        centre = (s1+s2)/2
        self.hatch((s1, y1, s2, y2), .13, '#687481', 5)
        self.hatch((s1+.022, y1+.021, s2-.022, y2-.021), .11, '#bec6ce', 6)
        self.hatch((s1+.052, y1+.05, s2-.052, y2-.05), .09, '#d0d5d8')
        if emergency:
            self.seam([(centre-.08, .247), (centre+.08, .247)], RED, 2)
            self.hatch((centre-.065, .108, centre+.065, .19), .017)
            self.seam([(centre-.042, .146), (centre+.042, .146)], INK, 4)
            return
        self.dot(centre, .593, .087, '#b3bdc5')
        self.dot(centre, .593, .069, '#1d2a34')
        self.dot(centre+.007, .608, .05, '#334352')
        self.hatch((centre-.194, .275, centre+.194, .372), .037, '#a3a9b0', fill='#edf0f2')
        self.hatch((centre-.129, .298, centre+.129, .344), .019, '#6d7885', fill='#1b242d')
        self.seam([(centre-.137, .794), (centre+.137, .794)], RED, 3)
        for y in (.181, .105, .081):
            self.seam([(centre-.062, y), (centre+.062, y)], RED, 2)
        for y in (.348, .771):
            self.hatch((s2-.033, y-.021, s2+.12, y+.021), .01)
        self.seam([(s1+.084, y1), (s2-.084, y1)], '#687482', 9)
        self.seam([(s1, y2+.06), (s2, y2+.06)], '#c7cfd6', 6)


def skin(jta):
    image = Image.new('RGB', (8192, 2048), WHITE)
    word = title_mask()
    flower = pigment(jta, (271, 277, 298, 305)).point(lambda p: min(255, p*1.52))
    script = pigment(jta, (164, 343, 300, 385)).point(lambda p: min(255, p*2.3))
    arrow = script.copy()
    ImageDraw.Draw(arrow).rectangle([0, 0, int(.689*arrow.width), int(.55*arrow.height)], 0)
    aft = pigment(jta, (1426, 269, 1530, 306), False)
    for right in (False, True):
        b = Side(image, right)
        # Panel lines and latches; no painted window strip over real glass.
        for s in (4.01, 6.054, 11.74, 14.127, 20.663, 24.207, 27.178, 29.053, 32.128):
            b.seam([(s, -1.98), (s, 1.78)], '#e7eaed')
        for y in (-.714, .193, 1.443):
            b.seam([(3.83, y), (29.053, y)], '#ebedf0')
        b.seam([(1.75, .47), (1.55, -.90), (1.76, -1.54)], '#c0c7cc', 2)
        b.seam([(1.57, -.25), (.226, -.64)], '#d7dbe1')
        b.seam([(1.71, .30), (.316, -.56)], '#d7dbe1')
        b.dot(1.89, -.273, .039, '#495561')
        b.hatch((1.922, -.156, 2.154, -.071), .03)
        b.hatch((3.478, -.86, 3.904, -.662), .04)
        for s, y in [(3.365, -.351), (6.258, -.113), (32.637, .84)]:
            b.dot(s, y, .038, '#606a75')
            b.dot(s, y, .025, '#b1b7bd')
        if right:
            b.hatch((6.86, -1.58, 8.17, -.654), .12, '#a4adb5', 3)
            b.hatch((23.864, -1.39, 25.133, -.627), .10, '#a4adb5', 3)
            for s in (7.19, 7.88, 24.176, 24.77):
                b.hatch((s-.101, -.994, s+.101, -.919), .03)
        start, end, height = (4.27, 5.04, .93) if right else (4.71, 5.59, 1.39)
        b.door(start, end, -.55, height)
        b.door(15.056, 15.726, -.226, .934, True)
        b.door(27.60, 28.36, -.55, 1.28)
        b.decal(word, INK, 6.41, .953, 18.83, 1.408)
        b.hatch((19.056, 1.054, 19.44, 1.31), .004, '#c8cfd3', fill='#ffffff')
        b.dot(19.248, 1.182, .077, '#bc002d')
        b.decal(script, '#bf2239', start-2.56, -.258, start-.193, .337)
        if right:
            b.decal(arrow, '#b36a12', start-2.56, -.258, start-.193, .337)
        for s in (start-.261, end+.258):
            f = ImageOps.mirror(flower) if (s>end) != right else flower
            b.decal(f, '#d72835', s-.16, height-.176, s+.16, height+.042)
            b.dot(s, height-.136, .036, '#f6a223')
        b.decal(aft, '#272c32', 24.86, .992, 26.51, 1.394)
    return image


def fin(jal):
    tail = Image.new('RGB', (2048, 4096), WHITE)
    mark = pigment(jal, (290, 3465, 642, 3825))
    for right in (False, True):
        b = Side(tail, right, is_fin=True)
        b.decal(mark, '#d6102e', 31.49, 1.989, 34.35, 4.849)
        # Fine annotations remain outside the crane emblem.
        b.seam([(33.612, 6.49), (35.48, 6.49)], '#cdd2d6', 2)
        b.seam([(33.565, 6.414), (35.501, 6.414)], '#e8ebed', 1)
        b.hatch((33.99, 5.792, 34.387, 5.936), .033, '#c5ccd0')
        for y in (5.827, 5.853, 5.879):
            b.seam([(34.059, y), (34.32, y)], '#a1aab0')
        b.seam([(32.661, 2.366), (34.97, 6.942)], '#b1b8bf', 2)
    return tail


def cf34(blank):
    # The nacelle/ reverser use only the top 33% of the original AC islands.
    # Extend the white silhouette over black edges to avoid mipmap bleed.
    image = Image.new('RGB', blank.size, WHITE)
    rgb = np.array(blank.crop((514, 16, 1463, 349)).convert('RGB'))
    rgb[rgb.max(axis=2)<52] = (248,249,251)
    image.paste(Image.fromarray(rgb), (514, 16))
    d = ImageDraw.Draw(image)
    for x, col in ((.25, '#404952'), (.5, '#1d242b'), (.75, WHITE)):
        d.rectangle([int((x-.11)*2048), 512, int((x+.11)*2048), 864], col)
    for x in (860, 1105):
        d.line([(x, 82), (x, 276)], fill='#c71934', width=1)
        d.polygon([(x-3, 90), (x, 79), (x+3, 90)], fill=RED)
        d.rectangle((x+8, 164, x+15, 173), fill=RED)
    return image


def marked_wing(wing):
    # The upper right and lower left share the original outboard UV.  Fit
    # the roundel using the inverse local Jacobian at x=10.8 m, z=.55 m.
    a = np.array([[8.742, -.366, 1], [8.742, .135, 1], [13.742, 1.780, 1],
                  [13.742, 2.067, 1], [8.742, -.866, 1], [13.742, 1.494, 1]])
    uv = np.array([[.474, .617], [.474, .652], [.224, .728], [.224, .75],
                   [.474, .582], [.224, .706]])
    matrix = np.linalg.lstsq(a, uv, rcond=None)[0]
    angles = np.linspace(0, 2*math.pi, 150)
    circle = np.stack([10.8+.423*np.cos(angles), .555+.423*np.sin(angles),
                       np.ones_like(angles)], axis=1) @ matrix
    mask = Image.new('L', (4096,4096))
    ImageDraw.Draw(mask).polygon([tuple(i) for i in circle*4096], fill=255)
    marked = wing.copy()
    marked.paste('#bc002d', (0,0,*marked.size), mask.resize(marked.size, Image.Resampling.LANCZOS))
    return marked


def main():
    for path, expected in SOURCES.items():
        if sha(path) != expected:
            raise ValueError(f'Unexpected source artwork: {path}')
    jta, jal, wing, blank = [Image.open(p).convert('RGB') for p in SOURCES]
    images = []
    sources = []

    def add(label, artwork, url, original=False):
        path = DEST / ('ex-e190-'+label+'.png')
        if original:
            shutil.copyfile(SOURCE/'wing.png', path)
        else:
            artwork.save(path, compress_level=7)
        images.append(path.name)
        sources.append(dict(file=path.name, url=url, sha256=sha(path),
                            size=list(artwork.size), bytes=path.stat().st_size,
                            adapted=not original))

    add('JTA-body', skin(jta), JTA)
    add('JTA-fin', fin(jal), JAL)
    add('JTA-cf34', cf34(blank), JET+'blank.png')
    # Winglets on the current white JTA fleet have no airline titles.
    add('JTA-tip', Image.new('RGB', (512,512), WHITE), 'https://jta-okinawa.com/aircraft_information/')
    add('wing', wing, JET+'wing.png', original=True)
    add('JTA-roundel', marked_wing(wing), JET+'wing.png')
    row = dict(id='e190-cf34-JTA', code='JTA', title='日本越洋航空',
               english='Japan Transocean Air (concept)', region='亚洲与中东',
               aircraft='e190', model='e190-cf34', texture=images[0], textures=images,
               engineTexture=None, resolution=8192, textureSize=sources[0]['size'],
               note='CF34-10E · 参照日本越洋航空 737-800 绘制的 E190 概念涂装。日本运营 E190 的是 J-AIR。',
               fictional=True, special=False, sources=sources,
               credit='Winglight concept repaint · YV3399/E-jet-family-YV, YV3399/737-800YV, sriemmanuel787/FG-Liveries')
    (WORK/'rows.json').write_text(json.dumps([row], ensure_ascii=False, indent=2)+'\n')
    print(row['id'], '·', sum(s['bytes'] for s in sources), 'bytes', images)


if __name__ == '__main__':
    main()
