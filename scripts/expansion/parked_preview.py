"""Render each parked GLB as a standalone Blender Cycles preview.

blender -b --factory-startup --python-exit-code 1 -P scripts/expansion/parked_preview.py -- outputs/Oceania
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


def render(path, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True,
                              merge_vertices=False, import_shading='NORMALS')
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 1250
    scene.render.resolution_y = 680
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs[0].default_value = (.68, .79, 1.0, 1)
    background.inputs[1].default_value = .96
    bpy.context.view_layer.update()
    bounds = []
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        points = np.empty(3 * len(obj.data.vertices), dtype=np.float32)
        obj.data.vertices.foreach_get('co', points)
        matrix = np.asarray(obj.matrix_world)
        bounds.append(points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])
    points = np.concatenate(bounds)
    length = np.ptp(points[:, 1])
    bpy.ops.mesh.primitive_plane_add(size=length * 12, location=(0, 0, -.001))
    plane = bpy.context.object
    mat = bpy.data.materials.new('Concrete')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (.28, .335, .41, 1)
    bsdf.inputs['Roughness'].default_value = .74
    plane.data.materials.append(mat)

    def lamp(direction, power, width):
        offset = Vector(direction) * length
        bpy.ops.object.light_add(type='AREA', location=offset)
        light = bpy.context.object
        light.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()
        light.data.energy = power * length * length
        light.data.shape = 'DISK'
        light.data.size = width * length

    lamp((.91, -.27, 1.5), 34, .79)
    lamp((-1, 1, .83), 23, .73)
    direction = Vector((1, -.593, .358)).normalized()
    rotation = (-direction).to_track_quat('-Z', 'Y')
    projected = points @ np.asarray(rotation.to_matrix())
    scale = max(np.ptp(projected[:, 0]), np.ptp(projected[:, 1]) * 1250 / 680) * 1.13
    center = rotation @ Vector((projected.max(0) + projected.min(0)) * .5)
    bpy.ops.object.camera_add(location=center + direction * length * 2.1)
    camera = bpy.context.object
    camera.rotation_euler = rotation.to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = scale
    camera.data.clip_end = 1000
    scene.camera = camera
    scene.render.filepath = str(output / (path.stem + '-parked.png'))
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    root = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    preview = root / 'Preview'
    preview.mkdir(exist_ok=True)
    for glb in sorted((root / 'GLB').glob('*.glb')):
        render(glb, preview)
