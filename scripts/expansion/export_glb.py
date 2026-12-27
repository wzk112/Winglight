#!/usr/bin/env python3
"""Build portable glTF 2.0 / GLB aircraft from Winglight's atlas assemblies.

Run .venv/bin/python scripts/expansion/export_glb.py --catalog rows.json --output GLB
with a JSON array of catalog records. Each GLB is a complete scene containing
an airframe, separate fan meshes with local origins, and embedded PBR textures.
No project files are modified. Keep the asset notices and source with the files.

Reference: https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc
https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-gltf-files-into-unreal-engine
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import re
import struct
from tempfile import NamedTemporaryFile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RESOURCES = ROOT / 'Sources/Winglight/Resources'
MODELS = RESOURCES / 'Models'
PAINTS = RESOURCES / 'Liveries'
# Winglight is already right-handed and metric. Turn 180 degrees about Y so
# glTF +Z is forward, +X is port, +Y is up. A proper rotation preserves winding.
TO_GLTF = np.array([-1, 1, -1], dtype='<f4')
# Approximate the daylight, opaque exterior surfaces of Lights.metal. These
# factors are linear. Atlas base color is sRGB, interpreted by the consumer.
# Part -> name, linear RGB for untextured faces, roughness, metallic.
SURFACES = {
    1: ('Fuselage', (.76, .78, .79), .26, 0),
    2: ('Airframe', (.53, .56, .59), .37, 0),
    3: ('Fin', (.76, .78, .79), .26, 0),
    4: ('Nacelle', (.72, .72, .72), .26, 0),
    5: ('Glazing', (.012, .023, .032), .095, 0),
    6: ('Fan', (.16, .185, .21), .36, .45),
    7: ('WindowFrame', (.67, .70, .71), .25, 0),
    8: ('IntakeLip', (.65, .69, .72), .19, .92),
    9: ('Seals', (.021, .025, .028), .65, 0),
    12: ('Alloy', (.65, .69, .72), .30, .92),
    13: ('CabinGlass', (.012, .023, .032), .095, 0),
    -4: ('EngineInterior', (.025, .035, .042), .45, 0),
}
HEADER = struct.Struct('<4sIIII')
CHUNK = struct.Struct('<II')
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def digest(path):
    with path.open('rb') as f:
        return digest_stream(f)


def digest_stream(f):
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1 << 20), b''):
        h.update(block)
    return h.hexdigest()


def add_view(doc, blob, data, **fields):
    """Each typed view and GLB chunk is 4-byte aligned, excluding pad from view size."""
    view = dict(buffer=0, byteOffset=len(blob), byteLength=len(data), **fields)
    blob.extend(data)
    blob.extend(bytes(-len(blob) % 4))
    doc['bufferViews'].append(view)
    return len(doc['bufferViews']) - 1


def accessor(doc, view, count, typ, fmt, **fields):
    doc['accessors'].append(dict(bufferView=view, count=count, type=typ,
                                 componentType=fmt, **fields))
    return len(doc['accessors']) - 1


def indexed_primitive(doc, blob, triangles, pivot, textured):
    """Merge only bit-identical vertices within a primitive. Preserve creases and UV seams."""
    src = triangles.reshape(-1, 16)
    attributes = np.empty((len(src), 8 if textured else 6), dtype='<f4')
    attributes[:, :3] = (src[:, :3] - pivot) * TO_GLTF
    norm = src[:, 4:7]
    lengths = np.linalg.norm(norm, axis=1)
    if (lengths < .01).any():
        raise ValueError('Invalid vertex normal')
    attributes[:, 3:6] = norm / lengths[:, None] * TO_GLTF
    if textured:
        # Winglight already stores top-left texture coordinates. Keep seams
        # and out-of-range values. Clamp on sampling, as the Metal sampler does.
        attributes[:, 6:8] = src[:, 12:14]
    attributes[attributes == 0] = 0   # canonicalise negative zero before byte-wise weld
    stride = attributes.strides[0]
    keys = attributes.view('V' + str(stride)).ravel()
    _, first, inverse = np.unique(keys, return_index=True, return_inverse=True)
    # Restore source order for spatial locality instead of byte-lexicographic order.
    order = np.argsort(first)
    remap = np.empty(len(order), dtype='<u2' if len(order) < 65536 else '<u4')
    remap[order] = np.arange(len(order))
    indices = remap[inverse.reshape(-1)]
    # Some source AC3D assemblies duplicate whole triangles. With matching
    # normals, UVs and material these add no detail and some importers discard
    # them. Retain the first face, in its original winding and spatial order.
    triples = indices.reshape(-1, 3)
    ordered = np.sort(triples, axis=1)
    unique_faces = np.unique(ordered.view('V' + str(ordered.strides[0])).ravel(),
                             return_index=True)[1]
    if len(unique_faces) < len(triples):
        indices = triples[np.sort(unique_faces)].ravel()
    vertices = attributes[first[order]]
    # An importer may recompute angle-weighted corner normals even with explicit
    # unit normals. At extremely acute angles that weight can round to zero.
    # Isolate these corners before import, preserving their UVs and geometry.
    faces = indices.reshape(-1, 3)
    pts = vertices[faces, :3]
    edges = pts - np.roll(pts, 1, axis=1)
    longest2 = np.einsum('ijk,ijk->ij', edges, edges).max(axis=1)
    area2 = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1)
    # The float32 cosine can round to 1 for angles below ~sqrt(2*eps).
    # Use a factor of two to also cover cancellation on thin fuselage strips.
    skinny = area2 < longest2 * (2 * np.sqrt(2 * np.finfo(np.float32).eps))
    if skinny.any():
        fresh = faces.astype(np.int64)
        extra = vertices[faces[skinny].ravel()]
        fresh[skinny] = np.arange(len(extra)).reshape(-1, 3) + len(vertices)
        used, inverse = np.unique(fresh.ravel(), return_inverse=True)
        vertices = np.concatenate((vertices, extra))[used]
        indices = inverse.astype('<u2' if len(vertices) < 65536 else '<u4').ravel()
    view = add_view(doc, blob, vertices.tobytes(), target=34962, byteStride=stride)
    attrs = dict(POSITION=accessor(doc, view, len(vertices), 'VEC3', 5126,
                                   min=vertices[:, :3].min(0).tolist(),
                                   max=vertices[:, :3].max(0).tolist()),
                 NORMAL=accessor(doc, view, len(vertices), 'VEC3', 5126, byteOffset=12))
    if textured:
        attrs['TEXCOORD_0'] = accessor(doc, view, len(vertices), 'VEC2', 5126, byteOffset=24)
    ids = add_view(doc, blob, indices.tobytes(), target=34963)
    idx = accessor(doc, ids, len(indices), 'SCALAR', 5123 if indices.itemsize == 2 else 5125)
    return dict(attributes=attrs, indices=idx, mode=4)


def rotor_groups(tris, parts, meta):
    """Return per-triangle mesh IDs and each mesh's offset in the source frame."""
    rotor = np.zeros(len(tris), dtype=np.int32)
    groups = [('Airframe', np.zeros(3, dtype='<f4'))]
    fan = np.flatnonzero(parts == 6)
    if not len(fan):
        raise ValueError('No rotating fans in ' + meta['id'])
    if 'engineCenters' in meta:
        # For a four-engine model the actual signed axis of each fan is encoded in color.xy.
        xy = tris[fan, 0, 8:10]
        expected = np.asarray(meta['engineCenters'])
        if expected.shape != (4, 2):
            raise ValueError('Expected four independent engine centers')
    else:
        x, y = meta['engineXY']
        expected = np.array([[-x, y], [x, y]])
        xy = np.column_stack((tris[fan, 0, 11] * x, np.full(len(fan), y)))
    expected = expected[expected[:, 0].argsort()]
    distance = np.linalg.norm(xy[:, None, :] - expected, axis=2)
    assignment = np.argmin(distance, axis=1)
    if distance.min(axis=1).max() > .005:
        raise ValueError('Rotor vertex center differs from engine metadata')
    for i, center in enumerate(expected):
        selected = fan[assignment == i]
        if not len(selected):
            raise ValueError('Missing fan for engine ' + str(i+1))
        z = tris[selected, :, 2]
        pivot = np.array([*center, (z.min() + z.max()) / 2], dtype='<f4')
        rotor[selected] = i + 1
        groups.append((f"Fan_{i+1:02d}_" + ('L' if center[0] < 0 else 'R'), pivot))
    return rotor, groups


def geometry(mesh_path, meta, parked=False):
    tris = np.fromfile(mesh_path, dtype='<f4').reshape(-1, 3, 16)
    if (len(tris) != meta['triangles'] or not np.isfinite(tris).all() or
            (tris[:, :, 14:16] != tris[:, 0:1, 14:16]).any()):
        raise ValueError('Invalid triangle data or inconsistent material IDs: ' + str(mesh_path))
    # Fix winding only where the supplied shading normals oppose the face.
    p = tris[:, :, :3]
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    dot = np.einsum('ij,ij->i', face, tris[:, :, 4:7].sum(axis=1))
    flip = dot < 0
    tris[flip] = tris[flip, ::-1]
    valid = (face != 0).any(axis=1)
    if not valid.all():
        tris = tris[valid]
    dimensions = np.ptp(tris[:, :, :3].reshape(-1, 3), axis=0)
    if max(abs(dimensions[0]-meta['span']), abs(dimensions[2]-meta['length'])) > .005:
        raise ValueError(f"Envelope mismatch {mesh_path.name}: {dimensions}")
    parts = tris[:, 0, 15].astype(np.int32)
    slots = tris[:, 0, 14].astype(np.int32)
    if meta['aircraft'] == 'airbus':
        # The legacy A320 binds skin and nacelles as two separate materials.
        slots = np.select([slots == 1, slots == 2], [10, 11], default=0)
    elif meta['aircraft'] == 'boeing':
        slots = np.where(slots == 4, 10, 0)
    if ((slots != 0) & ((slots < 10) | (slots >= 26))).any():
        raise ValueError('Only atlas assemblies are supported: ' + str(mesh_path))
    slots[np.isin(parts, [5, 7, 8, 9, 12, 13])] = 0
    parts[(parts == 4) & (slots == 0) & (tris[:, 0, 8] < .1)] = -4
    rotor, groups = rotor_groups(tris, parts, meta)
    fan_count = len(groups)-1
    gear_info = {}
    if parked:
        from apron import gear
        undercarriage,lift,wheels = gear(meta)
        if dimensions[1] <= 0 or tris[:,:,1].min() <= -lift:
            raise ValueError('Airframe intersects the ground')
        rotor = np.r_[rotor,np.full(len(undercarriage),len(groups),np.int32)]
        groups.append(('LandingGear',np.zeros(3,dtype='<f4')))
        tris = np.concatenate([tris,undercarriage])
        parts = np.r_[parts,undercarriage[:,0,15].astype(np.int32)]
        slots = np.r_[slots,np.zeros(len(undercarriage),np.int32)]
        gear_info = dict(gearTriangles=len(undercarriage),wheels=wheels,datumHeightM=lift)
    doc = dict(meshes=[], nodes=[], materials=[], bufferViews=[], accessors=[],
               scene=0, scenes=[dict(nodes=list(range(len(groups))))])
    blob = bytearray()
    material_ids = {}
    textures = {}
    for i, (name, pivot) in enumerate(groups):
        node = dict(name=name, mesh=i)
        if 0 < i <= fan_count:
            node.update(translation=(pivot * TO_GLTF).tolist(), extras=dict(rotationAxis=[0, 0, 1]))
        doc['nodes'].append(node)
        mesh = dict(name=name, primitives=[])
        doc['meshes'].append(mesh)
        # Sort a packed material key only once for all faces in this node.
        ids = np.flatnonzero(rotor == i)
        keys = parts[ids] * 32 + slots[ids]
        order = np.argsort(keys, kind='stable')
        keys, counts = np.unique(keys[order], return_counts=True)
        for key, subset in zip(keys, np.split(ids[order], counts.cumsum()[:-1])):
            part, slot = divmod(int(key), 32)
            if key not in material_ids:
                title, color, roughness, metal = SURFACES[part]
                pbr = dict(roughnessFactor=roughness, metallicFactor=metal)
                if slot:
                    title += '_T' + str(slot)
                    pbr['baseColorTexture'] = dict(index=textures.setdefault(slot, len(textures)))
                else:
                    pbr['baseColorFactor'] = [*color, 1.0]
                    if part == 6:
                        pbr['metallicFactor'] = .8
                material_ids[key] = len(doc['materials'])
                doc['materials'].append(dict(name=title, pbrMetallicRoughness=pbr, doubleSided=True))
            prim = indexed_primitive(doc, blob, tris[subset], pivot, slot != 0)
            prim['material'] = material_ids[key]
            mesh['primitives'].append(prim)
    if parked:
        # Put the origin on the apron. A single parent moves the whole aircraft.
        for node in doc['nodes']:
            node.setdefault('translation',[0,0,0])[1] += lift
        doc['nodes'].append(dict(name='Parked',children=list(range(len(groups)))))
        doc['scenes'][0]['nodes'] = [len(groups)]
    if not textures:
        raise ValueError('Assembly contains no atlas-mapped surfaces')
    count = sum(a['count'] for a in doc['accessors'] if a['type'] == 'SCALAR') // 3
    stats = dict(triangles=count, correctedWinding=int(flip.sum()), duplicatesRemoved=len(tris)-count,
                 degenerateRemoved=int((~valid).sum()), fans=fan_count, **gear_info,
                 vertices=sum(a['count'] for a in doc['accessors'] if a['type']=='VEC3' and 'min' in a),
                 lengthM=float(dimensions[2]), spanM=float(dimensions[0]))
    return doc, blob, list(textures), stats


def gltf_png(data):
    # glTF base color is sRGB and the spec requires image color profiles to
    # be ignored. Avoid unsupported-profile warnings without recompressing,
    # touching pixel data or removing credits. Keep original files on disk.
    clean = bytearray(data[:8])
    pos = 8
    while pos < len(data):
        size, name = struct.unpack_from('>I4s', data, pos)
        end = pos + 12 + size
        if name not in (b'iCCP', b'gAMA', b'cHRM', b'pHYs'):
            clean.extend(data[pos:end])
        if name == b'IEND':
            return clean
        pos = end
    raise ValueError('Missing PNG end chunk')


def image_bytes(path):
    with Image.open(path) as im:
        if im.format in ('PNG', 'JPEG') and im.mode in ('RGB', 'RGBA'):
            mime = 'image/png' if im.format == 'PNG' else 'image/jpeg'
            im.verify()
            data = path.read_bytes()
            return (gltf_png(data) if mime == 'image/png' else data), mime
        # WebP and indexed imagery are normalised without reducing resolution.
        buffer = io.BytesIO()
        im.convert('RGB').save(buffer, format='PNG')
        return buffer.getvalue(), 'image/png'


def scene(geom, row, texture_paths, key):
    base, data, slots, stats = geom
    doc, blob = copy.deepcopy(base), bytearray(data)
    meta = {k: row[k] for k in ('id', 'model', 'aircraft', 'code', 'title', 'english',
                                'note', 'credit', 'fictional') if k in row}
    doc['asset'] = dict(version='2.0', generator='Winglight GLB exporter',
                        copyright='Aircraft and liveries retain original licenses. See Winglight source and notices.',
                        extras=dict(**meta, units='m', sourceDigest=key, **stats))
    prefix = re.sub('[^a-zA-Z0-9_]', '_', row['id'])
    doc['scenes'][0]['name'] = prefix
    for group in ('meshes', 'nodes', 'materials'):
        for obj in doc[group]:
            obj['name'] = prefix + '_' + obj['name']
    doc['samplers'] = [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    doc['textures'], doc['images'] = [], []
    for slot in slots:
        path = texture_paths[slot - 10]
        name = f'{prefix}_Atlas_{slot}'
        data, mime = image_bytes(path)
        doc['textures'].append(dict(name=name, sampler=0, source=len(doc['images'])))
        doc['images'].append(dict(name=name, bufferView=add_view(doc, blob, data),
                                  mimeType=mime, extras=dict(sourceName=path.name)))
    doc['buffers'] = [dict(byteLength=len(blob))]
    doc['asset']['extras']['bufferSHA256'] = hashlib.sha256(blob).hexdigest()
    return doc, blob


def write_glb(path, doc, blob):
    payload = encode(doc)
    payload += b' ' * (-len(payload) % 4)
    size = HEADER.size + len(payload) + CHUNK.size + len(blob)
    header = HEADER.pack(b'glTF', 2, size, len(payload), JSON_CHUNK)
    with NamedTemporaryFile(dir=path.parent, suffix='.partial', delete=False) as dest:
        tmp = Path(dest.name)
        try:
            dest.write(header)
            dest.write(payload)
            dest.write(CHUNK.pack(len(blob), BIN_CHUNK))
            dest.write(blob)
            dest.flush()
            tmp.chmod(0o644)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def existing(path, key):
    if not path.is_file():
        return None
    try:
        with path.open('rb') as f:
            sig, ver, total, n, tag = HEADER.unpack(f.read(HEADER.size))
            if ((sig, ver, total, tag) != (b'glTF', 2, path.stat().st_size, JSON_CHUNK)
                    or n > min(total, 4*1024*1024)):
                return None
            doc = json.loads(f.read(n))
            length, kind = CHUNK.unpack(f.read(CHUNK.size))
            if (length != total-f.tell() or kind != BIN_CHUNK or
                    doc['asset']['extras']['sourceDigest'] != key or
                    doc['asset']['extras']['bufferSHA256'] != digest_stream(f)):
                return None
            return doc
    except (KeyError, ValueError, struct.error):
        return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--report', type=Path, help='Optional JSON file listing outputs and their checksums')
    p.add_argument('--parked', action='store_true', help='Fit Oceania landing gear and put the origin on the apron')
    p.add_argument('--force', action='store_true', help='Do not reuse previously exported GLBs')
    args = p.parse_args()
    rows = json.loads(args.catalog.read_text())
    if not isinstance(rows, list) or not rows:
        p.error('Expected a nonempty JSON array of atlas liveries')
    groups, seen = {}, set()
    for row in rows:
        ident = row['id']
        if not re.fullmatch('[A-Za-z0-9_-]+', ident) or ident.lower() in seen:
            p.error('Duplicate or invalid livery ID: ' + ident)
        seen.add(ident.lower())
        if not re.fullmatch('[A-Za-z0-9_-]+', row['model']):
            p.error('Invalid assembly ID')
        groups.setdefault(row['model'], []).append(row)
    args.output.mkdir(parents=True, exist_ok=True)
    script_sha = digest(Path(__file__))
    if args.parked:
        for dependency in ('apron.py','oceania.py'):
            script_sha += digest(Path(__file__).with_name(dependency))
    report, cached = [], {}
    for model, matches in groups.items():
        mesh = MODELS / (model + '.mesh')
        source = MODELS / (model + '.json')
        meta = json.loads(source.read_text())
        mesh_sha = digest(mesh)
        if meta['id'] != model or meta.get('sha256', mesh_sha) != mesh_sha:
            raise ValueError(f'Model data and report do not match for {model}')
        geom = None
        for row in matches:
            if row['aircraft'] != meta['aircraft'] or not 0 < len(row['textures']) <= 16:
                raise ValueError('Model/atlas mismatch for ' + row['id'])
            if any(Path(f).name != f for f in row['textures']):
                raise ValueError('Atlas paths must be basenames')
            files = [PAINTS / f for f in row['textures']]
            for f in files:
                if f not in cached:
                    cached[f] = digest(f)
            key = hashlib.sha256(encode([script_sha, mesh_sha, digest(source), row,
                                          [cached[f] for f in files]])).hexdigest()
            output = args.output / (row['id'] + '.glb')
            doc = existing(output, key) if not args.force else None
            action = 'Reused'
            if doc is None:
                if geom is None:
                    geom = geometry(mesh, meta, args.parked)
                doc, blob = scene(geom, row, files, key)
                write_glb(output, doc, blob)
                del blob
                action = 'Exported'
            stats = doc['asset']['extras']
            print(f"{action} {output.name} ({stats['triangles']:,} triangles, {stats['fans']} fans)", flush=True)
            if args.report:
                report.append(dict(file=output.name, sha256=digest(output), bytes=output.stat().st_size,
                                   materials=len(doc['materials']), images=len(doc['images']), **stats))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    main()
