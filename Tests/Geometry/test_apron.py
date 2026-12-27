"""Airport exterior checks in actual aircraft coordinates (metres)."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/expansion'))
from apron import GEAR, gear
from integrate import MODELS, CAT


class AirportModels(unittest.TestCase):
    def testOceaniaGearContactsAndAirframeClearance(self):
        paints = json.loads(CAT.read_text())
        models = {r['model'] for r in paints if r.get('provenance') == 'ThirdParty/Expansion/oceania/NOTES.md'}
        self.assertEqual(len(models),13)
        for model in sorted(models):
            with self.subTest(model=model):
                spec = json.loads((MODELS / (model+'.json')).read_text())
                key = spec['aircraft']
                data, lift, wheels = gear(spec)
                self.assertEqual(wheels,22 if key=='a388' else 10 if key in ('b763f','b788') else 6)
                self.assertTrue(np.isfinite(data).all())
                xyz = data[:,:,:3].reshape(-1,3)
                contact = xyz[np.abs(xyz[:,1]+lift)<1e-5]
                # Each tyre has a wide centre tread, with exactly one centre station.
                self.assertEqual(len(np.unique(np.round(contact[:,2],4))),1+sum(g[2] for g in GEAR[key][-1]))
                self.assertAlmostEqual(float(xyz[:,1].min()),-lift,places=5)
                self.assertLess(float(contact[:,2].min()),0)
                self.assertLess(float(contact[:,0].min()),-1)
                self.assertGreater(float(contact[:,0].max()),1)
                vertices = np.memmap(MODELS / (model+'.mesh'),mode='r',dtype='<f4').reshape(-1,16)
                self.assertGreater(float(vertices[:,1].min())+lift,.15)
                if key=='b763f':
                    self.assertNotIn(13,np.unique(vertices[:,15]))

    def testTurbopropBladeCountsAndRotationalClearance(self):
        for model, count in [('at76-pw127',6),('dh8c-pw123',4),('dh8d-pw150',6),('sf34-ct7',4)]:
            spec = json.loads((MODELS / (model+'.json')).read_text())
            vertices = np.memmap(MODELS / (model+'.mesh'),mode='r',dtype='<f4').reshape(-1,16)
            x,y = spec['engineXY']
            for side in (-1,1):
                blades = vertices[(vertices[:,15]==6)&(vertices[:,11]==side),:2]-[side*x,y]
                radius = np.linalg.norm(blades,axis=1)
                self.assertGreater(y+spec['groundClearance']-radius.max(),.3)
                self.assertGreater(x-radius.max(),spec['bodyWidth']/2)
                angles = np.sort(np.arctan2(*blades[radius>radius.max()*.93].T))
                gaps = np.diff(np.r_[angles,angles[0]+np.pi*2])
                self.assertEqual(np.count_nonzero(gaps>.45),count)
