"""Convert the non-winglet FlightGear 767 exterior and its CF6 assemblies."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np

from integrate import MODELS, ROOT
from export_glb import digest

sys.path.insert(0, str(ROOT / "scripts"))
from convert_models import build_bvh, mesh, read_ac, subdivide_surface

SOURCE = ROOT / "ThirdParty/Expansion/b763"
UPSTREAM = "https://github.com/FGMEMBERS/767-300/tree/2afcefc662fa815fd3a369d23433dddd337e646c"
MODEL = "b763-cf6"
LENGTH, SPAN, WIDTH = 54.94, 47.57, 5.03
SLOTS = ["paint", "Wings.png"]


def build():
    directory = SOURCE / "Models"
    objects = [
        obj for obj in read_ac(directory / "767-300.ac")
        if obj["faces"] and not any(word in obj["name"].lower() for word in (
            "trim", "nosegear", "whell", "tire", "eixo", "barng", "mesh", "orelinhas",
        ))
    ]
    fuselage = next(obj for obj in objects if obj["name"] == "Fuselage")
    vertices = np.concatenate([obj["vertices"] for obj in objects])
    first, last = vertices[:, 0].min(), vertices[:, 0].max()
    half_span = np.max(abs(vertices[:, 2]))
    raw_radius = np.ptp(fuselage["vertices"][:, 2]) / 2
    body_y = -1.81
    body_scale = WIDTH / (2 * raw_radius)

    def position(vertex):
        aft, up, port = np.asarray(vertex).T
        across = np.interp(abs(port), [0, raw_radius, half_span], [0, WIDTH / 2, SPAN / 2])
        return np.stack((
            -np.sign(port) * across,
            (up - body_y) * body_scale,
            (aft - first) * LENGTH / (last - first) - LENGTH / 2,
        ), axis=-1)

    animation = ET.parse(directory / "767-300.xml")
    fan = animation.find(".//animation[object-name='fanr']/center")
    def coordinates(node):
        return [float(node.findtext(axis + "-m")) for axis in "xzy"]
    right_engine = coordinates(fan)
    right_engine[2] *= -1
    engine = position(right_engine)
    objects = [obj for obj in objects if obj["name"] not in ("RlightWing2", "LlightWing2", "_White_")]
    for obj in objects:
        name = obj["name"].lower()
        obj["vertices"] = position(obj["vertices"])
        obj["textureIndex"] = {"TFL.png": 10, "Wings.png": 11}.get(obj["texture"], 0)
        if name == "glass_front":
            obj["part"] = 5
        elif name == "glass_fuselage":
            obj["part"] = 13
        elif name == "windowsfrontmetal":
            obj["part"] = 9
        elif name.endswith(("diskfan", "middlefan")) and obj["vertices"][:, 2].mean() < engine[2] + .2:
            obj["part"] = 6
        elif "turbofan" in name or name == "enginerear":
            obj["part"] = 4
        elif name.startswith(("vstab", "vrudder")):
            obj["part"] = 3
        else:
            obj["part"] = 1 if obj["textureIndex"] == 10 else 2
        if obj is fuselage:
            subdivide_surface(obj, 2)

    data, audit = mesh(objects, MODEL)
    # The source animation stations are rounded. Measure the modeled rotors
    # and align their centers to the same mirrored axes used by the renderer.
    rotor_masks = [(data[:, 15] == 6) & (np.sign(data[:, 0]) == side) for side in (-1, 1)]
    rotor_centers = []
    for mask in rotor_masks:
        rotor = data[mask, :2]
        rotor_centers.append((rotor.min(axis=0) + rotor.max(axis=0)) / 2)
    engine_xy = np.mean([rotor_centers[0] * [-1, 1], rotor_centers[1]], axis=0)
    for mask, side, center in zip(rotor_masks, (-1, 1), rotor_centers):
        data[mask, :2] += engine_xy * [side, 1] - center
    points = data[:, :3]
    tail = np.concatenate([obj["vertices"] for obj in objects if obj["name"] in ("RHStab", "LHStab")])
    lights = {}
    for key, source in {
        "nav": "Greenlight", "strobe": "flashright", "landing": "RightWingLandinglight",
        "upper": "Beaconlight.top", "lower": "Beaconlight.bottom",
    }.items():
        loc = coordinates(animation.find(f".//model[name='{source}']/offsets"))
        loc[2] = -abs(loc[2])
        lights[key] = position(loc).tolist()
    lights.update(
        logo=position([23, -.75, -2.7]).tolist(),
        logoTarget=position([23.5, 6.1, 0]).tolist(),
        tail=position([26.9, -.8, 0]).tolist(),
    )
    for value, target in zip(np.ptp(points, axis=0)[[0, 2]], [SPAN, LENGTH]):
        if abs(value - target) > .005:
            raise ValueError(f"767 envelope mismatch: {value} vs {target}")
    path = MODELS / (MODEL + ".mesh")
    path.write_bytes(data.tobytes())
    build_bvh(data, path.with_suffix(".bvh"))
    report = dict(id=MODEL, aircraft="b763", family="b767", engine="cf6",
                  length=LENGTH, span=SPAN, bodyWidth=WIDTH, tailSpan=float(np.ptp(tail[:, 0])),
                  engineXY=engine_xy.tolist(), bodyCenterY=0, finHeight=float(points[:, 1].max()),
                  lights=lights, textureSlots=SLOTS, triangles=len(data) // 3, vertices=len(data),
                  sha256=digest(path), objects=audit, source=UPSTREAM)
    path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    spec = build()
    print(spec["id"], spec["triangles"], spec["engineXY"])
