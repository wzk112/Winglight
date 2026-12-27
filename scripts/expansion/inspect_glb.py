#!/usr/bin/env python3
"""Re-import Winglight GLBs with Blender 5.x, in a fresh process per file.

python3 scripts/expansion/inspect_glb.py outputs/Expansion/GLB --report .build/blender-import.json
Add --catalog rows.json to require an exact match with an expansion catalog.
Checks geometry and embedded materials as interpreted by Blender. UE5's own
Interchange pipeline and visual matching to a real aircraft need separate review.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / 'Sources/Winglight/Resources/Models'
BLENDER = os.getenv('BLENDER') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
MARKER = 'WINGLIGHT_IMPORT_JSON '
TOLERANCE_M = 0.005


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def read_scene(path):
    # Blender decodes all geometry and images. Also retain the byte offset to
    # compare unit normals before Blender's own corner-normal quantization.
    with path.open('rb') as f:
        magic, version, total, size, kind = struct.unpack('<4sIII4s', f.read(20))
        require((magic, version, total, kind) == (b'glTF', 2, path.stat().st_size, b'JSON'),
                'Not a complete glTF 2.0 binary')
        require(0 < size <= min(4 << 20, total - 28), 'Unexpected JSON chunk size')
        doc = json.loads(f.read(size))
        size, kind = struct.unpack('<I4s', f.read(8))
        require(kind == b'BIN\0' and size == total - f.tell(), 'Invalid GLB binary chunk')
    require(len(doc['buffers']) == 1 and 'uri' not in doc['buffers'][0], 'External mesh data')
    require(doc.get('images') and all('bufferView' in i and 'uri' not in i for i in doc['images']),
            'Missing images or external dependency')
    require(all(i.get('mode', 4) == 4 and 'NORMAL' in i['attributes']
                for m in doc['meshes'] for i in m['primitives']),
            'Expected triangle primitives with explicit normals')
    return doc, total - size


def check_attributes(doc, data):
    import numpy as np

    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            fields = primitive['attributes']
            count = doc['accessors'][fields['POSITION']]['count']
            paint = doc['materials'][primitive['material']].get('pbrMetallicRoughness', {})
            require('baseColorTexture' not in paint or 'TEXCOORD_0' in fields,
                    'Missing UVs on painted primitive')
            for name, width in [('NORMAL', 3), ('TEXCOORD_0', 2)]:
                if name not in fields:
                    continue
                acc = doc['accessors'][fields[name]]
                require(acc['count'] == count and acc['componentType'] == 5126
                        and acc['type'] == f'VEC{width}', 'Invalid ' + name)
                view = doc['bufferViews'][acc['bufferView']]
                values = np.ndarray((count, width), dtype='<f4', buffer=data,
                                    offset=view.get('byteOffset', 0) + acc.get('byteOffset', 0),
                                    strides=(view.get('byteStride', width * 4), 4))
                require(np.isfinite(values).all(), 'Non-finite ' + name)
                if name == 'NORMAL':
                    require(np.allclose(np.einsum('ij,ij->i', values, values), 1, atol=.0001),
                            'Non-unit normals in GLB')


def check_catalog(path, row):
    doc, _ = read_scene(path)
    info = doc['asset']['extras']
    require(all(info.get(key) == row[key] for key in ('id', 'model', 'code', 'aircraft')),
            'GLB identity differs from catalog')
    require(bool(info.get('fictional')) == bool(row.get('fictional')),
            'Concept livery classification differs from catalog')
    paints = set()
    for img in doc['images']:
        match = re.search(r'_Atlas_(\d+)$', img['name'])
        require(match, 'Unrecognized texture name ' + img['name'])
        idx = int(match.group(1)) - 10
        src = img['extras']['sourceName']
        require(0 <= idx < len(row['textures']) and row['textures'][idx] == src,
                'Wrong image for texture slot ' + img['name'])
        paints.add(src)
    require(row['texture'] in paints, 'Missing main livery texture')


def inspect(path, models):
    import bpy
    import numpy as np

    doc, offset = read_scene(path)
    info = doc['asset'].get('extras', {})
    blob = np.memmap(path, mode='r', dtype=np.uint8, offset=offset)
    if 'bufferSHA256' in info:
        require(hashlib.sha256(blob).hexdigest() == info['bufferSHA256'], 'Mismatched BIN digest')
    check_attributes(doc, blob)
    del blob
    model = info.get('model', path.stem.rsplit('-', 1)[0])
    require(re.fullmatch(r'[a-zA-Z0-9_-]+', model), 'Invalid model ID')
    spec = json.loads((models / (model + '.json')).read_text())
    require(spec['id'] == model and info.get('id', path.stem) == path.stem, 'ID mismatch')
    x, y = spec['engineXY']
    centers = sorted(spec.get('engineCenters', [[-x, y], [x, y]]))
    require(len(centers) == (4 if spec['aircraft'] in ('b744', 'b748', 'a388') else 2),
            'Unexpected number of engine centers in model report')

    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True,
                                       merge_vertices=False, import_shading='NORMALS')
    require('FINISHED' in result, 'Blender import failed')
    bpy.context.view_layer.update()
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    lift = info.get('datumHeightM',0)
    gear = [o for o in objects if o.name.endswith('_LandingGear')]
    if lift:
        require(len(gear)==1 and info['wheels'] in (6,10,22), 'Missing extended gear')
        require(len(gear[0].data.polygons)==info['gearTriangles'], 'Unexpected gear triangle count')
        require(len({obj.parent for obj in objects})==1 and gear[0].parent is not None,'Missing aircraft root')
    require(len(objects) == 1 + len(centers) + int(bool(lift)), 'Expected one airframe and separate fans')
    images = {}
    materials = set()
    fans = []
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    triangles = vertices = uv_loops = reverse = 0
    warnings = []

    def read(collection, attr, width, dtype=np.float32):
        data = np.empty(len(collection) * width, dtype=dtype)
        collection.foreach_get(attr, data)
        require(np.isfinite(data).all(), 'Non-finite ' + attr)
        return data.reshape(-1, width)

    for obj in objects:
        mesh = obj.data
        count = len(mesh.polygons)
        require(count and len(mesh.loops) == 3*count, 'Missing or non-triangular geometry')
        triangles += count
        vertices += len(mesh.vertices)
        points = read(mesh.vertices, 'co', 3)
        matrix = np.array(obj.matrix_world)
        require(np.allclose(matrix[:3, :3], np.eye(3), atol=1e-6), 'Unexpected rotation or scale')
        pivot = matrix[:3, 3]
        p0, p1 = points.min(0), points.max(0)
        low = np.minimum(low, p0 + pivot)
        high = np.maximum(high, p1 + pivot)
        if lift:
            if obj in gear:
                require(abs(p0[2]+pivot[2])<TOLERANCE_M,'Tyres above or below apron')
            else:
                require(p0[2]+pivot[2]>0,'Airframe intersects apron')
            pivot = pivot - [0,0,lift]
        # glTF (port, up, forward) becomes Blender (port, aft, up).
        if re.search(r'(^|_)Fan_', obj.name):
            require((p0 < 0).all() and (p1 > 0).all(), 'Fan pivot lies outside its geometry')
            fans.append([-float(pivot[0]), float(pivot[2])])
        else:
            require(np.allclose(pivot, 0, atol=1e-6), 'Moved airframe origin')
        normals = read(mesh.corner_normals, 'vector', 3)
        require(mesh.has_custom_normals and len(normals) == 3*count and
                np.allclose(np.einsum('ij,ij->i', normals, normals), 1, atol=.001),
                'Missing or non-unit imported corner normals')
        # Compare the independently reconstructed face normals with the imported
        # corner normals. Report tiny discrepancies due to Blender quantization.
        faces = read(mesh.polygons, 'normal', 3)
        alignment = np.einsum('ij,ij->i', faces, normals.reshape(-1, 3, 3).mean(1))
        reverse += int((alignment < -.001).sum())
        slots = read(mesh.polygons, 'material_index', 1, np.int32).ravel()
        textured = []
        for slot in np.unique(slots):
            mat = mesh.materials[int(slot)]
            require(mat is not None and mat.node_tree is not None, 'Unbound material')
            materials.add(mat.name)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            require(bsdf is not None, 'No PBR shader for ' + mat.name)
            links = bsdf.inputs['Base Color'].links
            if links:
                node = links[0].from_node
                require(node.type == 'TEX_IMAGE' and node.image, 'Missing atlas on ' + mat.name)
                image = node.image
                dims = list(image.size)
                require(image.packed_file and min(dims) > 0 and image.has_data,
                        'Cannot decode embedded texture ' + image.name)
                images[image.name] = dims
                textured.append(slot)
        if textured:
            require(mesh.uv_layers.active is not None, 'Missing UV layer on ' + obj.name)
            uv = read(mesh.uv_layers.active.uv, 'vector', 2)
            require(len(uv) == 3*count, 'Incorrect UV loop count')
            painted = uv.reshape(-1, 3, 2)[np.isin(slots, textured)].reshape(-1, 2)
            require((np.ptp(painted, axis=0) > 1e-6).all(), 'Collapsed UV map on ' + obj.name)
            uv_loops += len(painted)

    require(len(fans) == len(centers) and np.allclose(sorted(fans), centers, atol=TOLERANCE_M, rtol=0),
            'Fan pivot mismatch: ' + str(fans))
    require(len(images) == len(doc['images']) and len(materials) == len(doc['materials']),
            'Not all images and materials are in use')
    require(uv_loops > 0, 'No textured triangles imported')
    require(triangles == spec['triangles'] + info.get('gearTriangles',0) - info.get('degenerateRemoved', 0)
            - info.get('duplicatesRemoved', 0) and triangles == info.get('triangles', triangles),
            f'Unexpected triangle count {triangles} vs source {spec["triangles"]}')
    span, length, height = high - low
    error = max(abs(span - spec['span']), abs(length - spec['length']))
    require(error <= TOLERANCE_M, f'Aircraft dimension error {error:.6f} m')
    if reverse:
        warnings.append(f'{reverse} faces had normals opposing their imported corner average')
    return dict(blender=bpy.app.version_string, model=model, vertices=vertices, triangles=triangles,
                spanM=round(span, 6), lengthM=round(length, 6), heightM=round(height, 6),wheels=info.get("wheels",0),groundM=round(low[2],6),
                maxDimensionErrorM=round(error, 8), engineCentersXY=sorted(fans),
                materials=len(materials), images=images, texturedCorners=uv_loops,
                reversedNormalFaces=reverse, warnings=warnings)


def run_one(path, args):
    # A new process also isolates crashes and releases all decoded 8K image buffers.
    cmd = [args.blender, '--background', '--factory-startup', '--disable-autoexec',
           '--threads', '2', '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
           '--', '--worker', str(path.resolve()), str(args.models.resolve())]
    out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
                         text=True, errors='replace')
    lines = out.stdout.splitlines()
    marker = next((line for line in lines if line.startswith(MARKER)), None)
    if out.returncode or marker is None:
        raise RuntimeError('\n'.join(lines[-15:]) or f'Blender exited with {out.returncode}')
    return json.loads(marker[len(MARKER):])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='One .glb file or a directory containing them')
    parser.add_argument('--blender', default=BLENDER)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--models', type=Path, default=MODELS)
    parser.add_argument('--catalog', type=Path, help='Expected JSON array of exported records')
    args = parser.parse_args()
    if not shutil.which(args.blender):
        parser.error('Blender not found, supply --blender or set BLENDER')
    files = sorted(args.input.glob('*.glb')) if args.input.is_dir() else [args.input]
    if not files or not all(p.is_file() and p.suffix.lower() == '.glb' for p in files):
        parser.error('Expected one or more GLB files')
    if args.catalog:
        rows = json.loads(args.catalog.read_text())
        if sorted(r['id'] for r in rows) != sorted(p.stem for p in files):
            parser.error('File names differ from catalog, or catalog contains duplicate IDs')
        catalog = {row['id']: row for row in rows}
    records = []
    for i, path in enumerate(files, 1):
        record = dict(file=path.name, ok=False)
        try:
            if args.catalog:
                check_catalog(path, catalog[path.stem])
            with path.open('rb') as fp:
                record['sha256'] = hashlib.file_digest(fp, 'sha256').hexdigest()
            record.update(run_one(path, args))
            record['ok'] = True
            result = (f"{record['triangles']:,} triangles, "
                      f"{len(record['engineCentersXY'])} fans, {len(record['images'])} images")
            if record['warnings']:
                result += ' WARNING ' + ', '.join(record['warnings'])
        except Exception as exc:
            record['error'] = str(exc)
            result = 'FAILED ' + str(exc)
        records.append(record)
        print(f'[{i}/{len(files)}] {path.name}: {result}', flush=True)
    passed = sum(r['ok'] for r in records)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(dict(passed=passed, total=len(files), files=records),
                                          indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    print(f'Blender imports: {passed}/{len(files)} passed')
    return int(passed < len(files))


if __name__ == '__main__':
    if '--worker' in sys.argv and '--' in sys.argv:
        print(MARKER + json.dumps(inspect(Path(sys.argv[-2]), Path(sys.argv[-1])), allow_nan=False))
    else:
        sys.exit(main())
