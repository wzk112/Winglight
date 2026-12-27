"""Check real engine assemblies, not a mirrored example of the shader."""
import sys, unittest, json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from convert_models import ROOT, read_ac, upgrade_737_details, mesh

class EngineTests(unittest.TestCase):
    def testDonorRotorsAlignWithCalibratedAxisOnBothSides(self):
        objects=[o for f in ['LWing.ac','RWing.ac'] for o in read_ac(ROOT/'ThirdParty/737'/f)]
        upgrade_737_details(objects)
        fans=[o for o in objects if o['name'].lower()=='fan']
        self.assertEqual(len(fans),2)
        for fan in fans:
            center=(fan['vertices'].min(0)+fan['vertices'].max(0))*.5
            self.assertAlmostEqual(center[1],-1.20,places=5)
            self.assertAlmostEqual(abs(center[2]),5.164,places=5)

    def testNativeFanUVIsNotReplacedBySpinnerCoordinates(self):
        fan=next(o for o in read_ac(ROOT/'ThirdParty/Widebody/b777/777-300.ac') if o['name'].lower()=='lfan')
        fan['part']=6;fan['textureIndex']=12
        data,_=mesh([fan],'b77w')
        self.assertTrue(np.all(data[:,14]==12))
        source=np.array([uv for _,_,coords in fan['faces'] for uv in coords])
        self.assertTrue(np.allclose(data[:,12:14].min(0),source.min(0)))
        self.assertTrue(np.allclose(data[:,12:14].max(0),source.max(0)))

    def testAllBundledFanAxesRemainStableThroughFullRotation(self):
        profiles=json.loads((ROOT/'Sources/WinglightCore/Resources/Aircraft.json').read_text())
        self.assertTrue({'b744-cf6','b744-pw','b748-genx'} <= {p['id'] for p in profiles})
        for profile in profiles:
            with self.subTest(model=profile['id']):
                self.check_rotors(profile)

    def check_rotors(self, profile):
        data=np.memmap(ROOT/'Sources/Winglight/Resources/Models'/(profile['id']+'.mesh'),
                       dtype='<f4',mode='r').reshape(-1,16)
        quad=profile['id'].startswith(('b744-','b748-','a388-'))
        x,y=profile['engineXY']
        axes=np.array(profile['engineCenters'] if quad else [[-x,y],[x,y]])
        order=axes[:,0].argsort()
        axes=axes[order]
        if quad:
            self.assertEqual(axes.shape,(4,2))
            self.assertEqual(len(profile['engineZ']),4)
            fan_z=np.asarray(profile['engineZ'])[order]
            self.assertTrue(np.all(np.diff(axes[:,0])>3))
            np.testing.assert_allclose(axes[:2],axes[3:1:-1]*[-1,1],atol=.002)
            np.testing.assert_allclose(axes[2],profile['engineXY'],atol=.002)

        # Group by actual vertex positions, independently of the shader's
        # axis data. An outer fan using its inboard pivot must fail here.
        for part in ((6,8) if quad else (6,)):
            vertices=data[data[:,15]==part]
            groups=np.searchsorted((axes[1:,0]+axes[:-1,0])*.5,vertices[:,0])
            for i,axis in enumerate(axes):
                group=vertices[groups==i]
                self.assertGreater(len(group),0,(part,axis))
                if quad:
                    np.testing.assert_allclose(group[:,8:10],np.broadcast_to(axis,(len(group),2)),
                                               atol=.00001,rtol=0)
                if part!=6:
                    continue
                if quad:
                    self.assertLessEqual(float(group[:,2].min()),fan_z[i])
                    self.assertGreaterEqual(float(group[:,2].max()),fan_z[i])
                self.assertTrue(np.all(group[:,11]==np.sign(axis[0])))
                p=group[:,:2]
                center=(p.min(0)+p.max(0))*.5
                self.assertLess(np.linalg.norm(center-axis),.002,axis)
                for angle in np.linspace(0,2*np.pi,17):
                    r=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
                    self.assertLess(np.linalg.norm(r@(center-axis)),.002,axis)

if __name__=='__main__':unittest.main()
