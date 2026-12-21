"""Build the five Japanese fleet liveries for Winglight 1.8."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw

import b763
import paint_b789_cn as projection
from paint_b77_kernel import uv_map
from paint_b789_na import text
from integrate import (CAT, CORE, EXTRA, GEOMETRY, MODELS, PAINT, ROOT, check_assembly,
                       check_row, csv_data, dump)
from export_glb import digest

WORK = ROOT / ".build/japan"
SOURCE = ROOT / "ThirdParty/Expansion/japan"
RECIPE = "scripts/expansion/paint_japan.py"
PROVENANCE = "ThirdParty/Expansion/japan/NOTES.md"
INVENTORY = json.loads(CAT.read_text())
SOURCES = {s["file"]: s for row in INVENTORY for s in row.get("sources", [])}
WHITE = "#ffffff"
BLACK = "#151618"


def pixels(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB")).copy()


def describe(path, **source):
    with Image.open(path) as image:
        size = list(image.size)
    return dict(file=path.name, size=size, bytes=path.stat().st_size, sha256=digest(path), **source)


def output(name, data):
    path = PAINT / name
    Image.fromarray(data).save(path)
    return describe(path, recipe=RECIPE)


def records(aircraft, model, code, title, english, note, sources, credit, **extra):
    ident = (aircraft if aircraft == "airbus" else model) + "-" + code
    return dict(id=ident, code=code, title=title, english=english, region="亚洲与中东",
                aircraft=aircraft, model=model, texture=sources[0]["file"],
                textures=[source["file"] for source in sources], engineTexture=extra.pop("engineTexture", None),
                resolution=sources[0]["size"][0], textureSize=sources[0]["size"],
                special=False, note=note, sources=sources, credit=credit, provenance=PROVENANCE, **extra)


def decal(array, mask, color):
    alpha = Image.fromarray(np.clip(mask * 255, 0, 255).astype("uint8"))
    image = Image.new("RGBA", (array.shape[1], array.shape[0]), color)
    image.putalpha(alpha)
    return image.crop(alpha.getbbox())


def jal_marks():
    source = pixels(PAINT / "extra-2bcc9343a8728b.png").astype(np.float32)
    title = source[1291:1456, 1950:3735]
    crane = source[3445:3860, 260:684]
    return [
        decal(title, (193 - title.min(2)) / 185, "#14161a"),
        decal(crane, (crane[:, :, 0] - crane[:, :, 1] - 15) / 155, "#c3122b"),
    ]


def box(canvas, color, coords):
    z0, y0, z1, y1 = coords
    ImageDraw.Draw(canvas).ellipse([projection.xy(z0, y1), projection.xy(z1, y0)], fill=color)


def jal_design(aircraft, registration, marks):
    title, crane = marks
    if aircraft == "b763":
        nose_title = (-18.5, 1.02, -4.6, 1.98)
        tail_logo = (20.75, 4.6, 24.75, 8.6)
        aft = (15.6, -.34, 17.5, .06)
        flag = (-4, .94, -3.55, 1.39)
    else:
        shift = -3.05 if aircraft == "b789" else 0
        nose_title = (-20.7 + shift, 1.15, -6.1 + shift, 2.16)
        tail_logo = (20.60 - shift, 4.6, 24.60 - shift, 8.6)
        aft = (11.85 - shift, -.35, 14.05 - shift, .08)
        flag = (-5.65 + shift, 1.37, -5.1 + shift, 1.92)
    sides = []
    for starboard in (False, True):
        canvas = Image.new("RGB", (projection.W, projection.H), WHITE)
        projection.stamp(canvas, title, nose_title, starboard)
        projection.stamp(canvas, crane, tail_logo, starboard)
        projection.stamp(canvas, text(registration, BLACK, "Arial"), aft, starboard)
        box(canvas, "#b6092e", flag)
        if aircraft != "b763":
            z0, y0, z1, y1 = aft
            projection.stamp(canvas, text("BOEING " + ("787-8" if aircraft == "b788" else "787-9"),
                                          BLACK, "Arial Bold Italic"),
                             (z0, y0 - .46, z1, y0 - .20), starboard)
        sides.append(np.asarray(canvas))
    return sides


def uv_paint(base, vertices, sides, *, unprinted_above=None):
    """Project separate real-world sides into a native UV atlas, retaining its ink."""
    height, width = base.shape[:2]
    coords = uv_map(vertices, width, height, bleed=7)
    out = base.copy()
    for start in range(0, height, 128):
        stop = min(start + 128, height)
        x, y, z = coords[start:stop].transpose(2, 0, 1)
        painted = y > -90
        row = np.clip(np.rint((12 - y) * projection.PPM).astype(int), 0, projection.H - 1)
        col = np.clip(np.rint((32 + z) * projection.PPM).astype(int), 0, projection.W - 1)
        for starboard, side in enumerate(sides):
            select = painted & ((x > 0) == starboard)
            tint = side[row[select], col[select]].astype(np.float32) / 255
            original = base[start:stop][select].astype(np.float32)
            if unprinted_above is not None:
                original[y[select] > unprinted_above] = 247
            out[start:stop][select] = np.rint(original * tint).astype("uint8")
    return out


def mesh_vertices(model):
    return np.fromfile(MODELS / (model + ".mesh"), dtype="<f4").reshape(-1, 16)


def japanese_787(aircraft, registration, marks, bake):
    base = SOURCE / "787-8.png" if aircraft == "b788" else PAINT / "787-79f92d8e8c83d8.png"
    atlas = pixels(base)
    sides = jal_design(aircraft, registration, marks)
    model = aircraft + "-genx"
    vertices = mesh_vertices(model)
    bake(len(vertices) // 3, vertices.ctypes.data, projection.PPM, atlas.shape[0],
         atlas.ctypes.data, sides[0].ctypes.data, sides[1].ctypes.data)
    paint = output(f"ex-{aircraft}-JAL.png", atlas)
    paint["derivedFrom"] = [dict(file=base.name, sha256=digest(base)), SOURCES["extra-2bcc9343a8728b.png"]]
    return records(aircraft, model, "JAL", "日本航空", f"Japan Airlines ({registration})",
                   "GEnx-1B · 现行鹤丸涂装 · 原生 UV 重绘",
                   [paint, SOURCES["787-8a761a7e2b430a.png"], SOURCES["787-2a8774bd162d54.png"]],
                   "IskenderWang / 787-family · FGMEMBERS/A350XWB and contributors")


def remove_painted_767_windows(image):
    """Replace the template's gray window prints with the adjacent skin colors."""
    for first, last, left, right in [(99, 121, 261, 1540), (377, 402, 510, 1788)]:
        area = image[first:last, left:right].copy()
        # Both the neutral template and the ANA repaint print neutral gray
        # panes. Leave the saturated cheatline and pale door borders intact.
        window_ink = (area.max(2) < 184) & (np.ptp(area, axis=2) < 35)
        above = image[first - 5, left:right].astype(float)
        below = image[last + 4, left:right].astype(float)
        fraction = np.linspace(.17, .83, last - first)[:, None, None]
        fill = np.rint(above + (below - above) * fraction).astype("uint8")
        image[first:last, left:right][window_ink] = fill[window_ink]
    return image


def japanese_767(marks):
    source = b763.SOURCE / "Models"
    wing_path = PAINT / "ex-b763-wings.png"
    shutil.copyfile(source / "Wings.png", wing_path)
    wings = describe(wing_path, url=b763.UPSTREAM.replace("github.com", "raw.githubusercontent.com")
                     .replace("/tree/", "/") + "/Models/Wings.png")
    vertices = mesh_vertices(b763.MODEL)
    skin = vertices[(vertices[:, 14] == 10) & np.isin(vertices[:, 15], [1, 3])]
    jpn = uv_paint(remove_painted_767_windows(pixels(source / "template.png")), skin,
                   jal_design("b763", "JA622J", marks))
    jal = output("ex-b763-JAL.png", jpn)
    jal["derivedFrom"] = [dict(file="template.png", sha256=digest(source / "template.png")),
                          SOURCES["extra-2bcc9343a8728b.png"]]
    ana_source = source / "Liveries/ANA.png"
    ana = output("ex-b763-ANA.png", remove_painted_767_windows(pixels(ana_source)))
    ana["derivedFrom"] = [dict(file=ana_source.name, sha256=digest(ana_source))]
    credit = "Liam Gathercole, Isaías V. Prestes, John Williams and FGMEMBERS/767-300 contributors"
    return [
        records("b763", b763.MODEL, "JAL", "日本航空", "Japan Airlines (JA622J)",
                "CF6-80C2 · 标准翼尖 · 现行鹤丸涂装", [jal, wings],
                credit + " · FGMEMBERS/A350XWB and contributors"),
        records("b763", b763.MODEL, "ANA", "全日空", "All Nippon Airways",
                "CF6-80C2 · 标准翼尖 · ANA 蓝色横带涂装", [ana, wings], credit),
    ]


def logo_parts():
    drawing = subprocess.check_output(["rsvg-convert", str(SOURCE / "StarFlyer.svg")])
    with Image.open(BytesIO(drawing)) as logo:
        alpha = logo.convert("L").point(lambda v: max(0, round((v - 3) * 255 / 252)))
    top, bottom = alpha.crop((0, 0, 1024, 680)), alpha.crop((0, 680, 1024, 850))
    return [mask.crop(mask.getbbox()) for mask in (top, bottom)]


def tinted(mask, color):
    image = Image.new("RGBA", mask.size, color)
    image.putalpha(mask)
    return image


def starflyer_design():
    emblem, title = logo_parts()
    sides = []
    for starboard in (False, True):
        canvas = Image.new("RGB", (projection.W, projection.H), WHITE)
        boundary = projection.bez([(-18.9, -1.72), (-.4, -1.7), (6.8, -1.77), (9.9, -.72)])
        boundary += projection.bez([(9.9, -.72), (13.8, .54), (16.0, 1.2), (18.9, 1.18)])
        projection.shape(canvas, boundary + [(19, 2.05), (-19, 2.05)], "#17181b")
        if not starboard:
            projection.shape(canvas, [(9.7, 1.62), (14.2, 2.1), (19, 1.15), (19, 8.2), (9.7, 8.2)], "#17181b")
        projection.stamp(canvas, tinted(title, "#f1f1f2"), (-12.95, .88, -8.02, 1.23), starboard)
        projection.stamp(canvas, tinted(emblem, BLACK if starboard else WHITE),
                         (13.93, 3.54, 16.28, 5.60), starboard)
        projection.stamp(canvas, text("JA07MC", BLACK, "Arial"), (9.03, -1.46, 10.74, -1.15), starboard)
        box(canvas, "#c11b3d", (10.96, -1.44, 11.24, -1.16))
        for station in [-13.77, 10.85]:
            ImageDraw.Draw(canvas).rounded_rectangle([
                projection.xy(station - .43, 1.54), projection.xy(station + .43, -.52)],
                radius=12, outline="#c7c9cc", width=4)
        sides.append(np.asarray(canvas))
    return sides


def starflyer():
    textures = PAINT.parent / "Textures"
    audit = json.loads((MODELS / "audit.json").read_text())["airbus"]
    vertices = mesh_vertices("airbus")
    # Source UVs and part IDs for the normal-map based legacy A320 are retained.
    kept, tips = [], []
    start = 0
    for obj in audit["objects"]:
        end = start + obj["triangles"] * 3
        if obj["name"] in ("Fuselage", "Rudder", "Vstab", "DoorL1", "DoorR1", "DoorL4", "DoorR4",
                           "Cargo1", "Cargo2", "Cargo3"):
            kept.append(vertices[start:end])
        if obj["name"] == "WingtipFence":
            tips.append(vertices[start:end])
        start = end
    skin = np.concatenate(kept)
    skin = skin[skin[:, 14] == 1]
    template = pixels(textures / "Fuse-Main.png")
    base = np.repeat(np.minimum(template.max(-1, keepdims=True).astype(int) + 34, 255), 3, axis=2).astype("uint8")
    painted = uv_paint(base, skin, starflyer_design(), unprinted_above=2.05)
    painted = uv_paint(painted, np.concatenate(tips),
                       [np.full((projection.H, projection.W, 3), shade, dtype="uint8") for shade in (25, 255)],
                       unprinted_above=-90)
    paint = output("airbus-SFJ.png", painted)
    name = "engine-SFJ.png"
    engine = pixels(textures / "engine-CFM56.png")
    emblem, _ = logo_parts()
    engine_sheets = []
    for starboard in (False, True):
        sheet = Image.new("RGB", (projection.W, projection.H), WHITE)
        projection.stamp(sheet, tinted(emblem, BLACK), (-6.10, -2.43, -5.25, -1.70), starboard)
        engine_sheets.append(np.asarray(sheet))
    nacelle = vertices[(vertices[:, 14] == 2) & (vertices[:, 15] == 4)]
    engine_source = output(name, uv_paint(engine, nacelle, engine_sheets))
    return records("airbus", "airbus", "SFJ", "星悦航空", "StarFlyer (JA07MC)",
                   "A320-214 · CFM56-5B4/3 · 左黑右白垂尾 · 原生 UV 重绘",
                   [paint, engine_source], "StarFlyer artwork · legoboyvdlp/A320-family contributors",
                   engineTexture=name)


def install(rows):
    profiles = json.loads(CORE.read_text())
    a320 = next(profile for profile in profiles if profile["id"] == "airbus")
    audit = json.loads((MODELS / "audit.json").read_text())["airbus"]
    dump(MODELS / "airbus.json", {
        **a320, "aircraft": "airbus", "engine": "cfm", "textureSlots": ["paint", "engine"],
        "triangles": audit["triangles"], "sha256": audit["sha256"],
    })
    assemblies = {key: check_assembly(key) for key in {row["model"] for row in rows}}
    for row in rows:
        check_row(row, assemblies[row["model"]])
    new_ids = {row["id"] for row in rows}
    catalog = [row for row in json.loads(CAT.read_text()) if row["id"] not in new_ids] + rows
    profiles = [profile for profile in profiles if profile["id"] != b763.MODEL]
    b767 = assemblies[b763.MODEL]
    profiles.append({key: b767[key] for key in GEOMETRY + EXTRA if key in b767})
    if len({row["id"].casefold() for row in catalog}) != len(catalog):
        raise ValueError("Duplicate livery ID")
    dump(CAT, catalog)
    dump(CORE, profiles)
    dump(ROOT / "LIVERY_CATALOG.csv", csv_data(catalog))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Merge verified rows into the app catalogs")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    marks = jal_marks()
    bake = projection.load_kernel()
    new_rows = [
        japanese_787("b788", "JA846J", marks, bake),
        japanese_787("b789", "JA862J", marks, bake),
        *japanese_767(marks),
        starflyer(),
    ]
    target = WORK / "rows.json"
    target.write_text(json.dumps(new_rows, ensure_ascii=False, indent=2) + "\n")
    print(target)
    if args.install:
        install(new_rows)


if __name__ == "__main__":
    main()
