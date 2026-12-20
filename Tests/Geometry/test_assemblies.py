"""Verify the rendered mesh against the geometry, occluder and texture bindings."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

import numpy as np


SOURCES = Path(__file__).resolve().parents[2] / "Sources"
RESOURCES = SOURCES / "Winglight/Resources"
MODELS = RESOURCES / "Models"


class AssemblyTests(unittest.TestCase):
    def testRenderedMeshesMatchCatalogAndOcclusionBounds(self):
        profiles = json.loads((SOURCES / "WinglightCore/Resources/Aircraft.json").read_text())
        paints = json.loads((RESOURCES / "Liveries/catalog.json").read_text())
        by_model = {}
        for paint in paints:
            by_model.setdefault(paint.get("model", paint["aircraft"]), []).append(paint)
        self.assertEqual(set(by_model), {p["id"] for p in profiles})
        for profile in profiles:
            with self.subTest(model=profile["id"]):
                self.check_assembly(profile, by_model[profile["id"]])

    def check_assembly(self, profile, paints):
        key = profile["id"]
        mesh = np.memmap(MODELS / (key + ".mesh"), dtype="<f4", mode="r").reshape(-1, 16)
        self.assertGreater(len(mesh), 0)
        self.assertEqual(len(mesh) % 3, 0)
        self.assertTrue(np.isfinite(mesh).all())
        self.assertTrue((mesh[:, 3] == 1).all())
        self.assertTrue((abs(np.linalg.norm(mesh[:, 4:7], axis=1) - 1) < .02).all())
        xyz = mesh[:, :3]
        low, high = xyz.min(axis=0), xyz.max(axis=0)
        self.assertAlmostEqual(high[2] - low[2], profile["length"], delta=.005)
        self.assertAlmostEqual(high[0] - low[0], profile["span"], delta=.005)
        bvh = MODELS / (key + ".bvh")
        with bvh.open("rb") as stream:
            magic, nodes, triangles, version = struct.unpack("<4s3I", stream.read(16))
            bounds = np.frombuffer(stream.read(24), dtype="<f4").reshape(2, 3)
        self.assertEqual((magic, version), (b"WBVH", 1))
        self.assertGreater(nodes, 0)
        self.assertEqual(triangles * 3, len(mesh))
        self.assertEqual(bvh.stat().st_size, 16 + nodes * 40 + triangles * 36)
        np.testing.assert_array_equal(bounds, [low, high])

        if key in ("airbus", "boeing"):
            return  # Dedicated samplers on the original A320 and 737-800.
        spec = json.loads((MODELS / (key + ".json")).read_text())
        self.assertEqual(spec["sha256"], hashlib.sha256(mesh).hexdigest())
        slots = len(spec["textureSlots"])
        self.assertTrue(1 <= slots <= 16)
        # The Metal shader interpolates these two fields. Mixing part or
        # sampler indices inside a triangle could select another atlas.
        ids = mesh[:, 14:16].reshape(-1, 3, 2)
        self.assertTrue((ids == ids[:, :1]).all())
        texture_ids = set(np.unique(ids[:, 0, 0]))
        self.assertTrue(texture_ids <= {0, *range(10, 10 + slots)}, texture_ids)
        self.assertTrue(texture_ids - {0})
        for paint in paints:
            self.assertEqual(paint["aircraft"], spec["aircraft"], paint["id"])
            self.assertEqual(len(paint["textures"]), slots, paint["id"])


if __name__ == "__main__":
    unittest.main()
