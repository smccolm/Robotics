"""Installation regression gates for the reconstructed face, routing and electrical model."""
import csv
from copy import deepcopy
import hashlib
import json
from math import sin,cos,radians
import unittest
import harness_check as h
from terminals import BASE, design


class InstallationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(h.SOURCE.read_bytes())

    def test_web_has_no_open_pockets(self):
        from mecanum_cad import insert
        p=insert().val()
        self.assertTrue(p.isValid())
        self.assertEqual(len(p.Solids()),1)
        # Check every radial sector, not only the five former inserts.
        for a in range(0,360,3):
            for r in (4.71,5.2,8.5,12.9):
                self.assertTrue(p.Solids()[0].isInside((r*cos(radians(a)),r*sin(radians(a)),10.0)))

    def test_contacts(self):
        wires=h.matrix(self.data)
        self.assertEqual(len(wires),124)
        rows=h.continuity(self.data,wires)
        self.assertEqual(len(rows),123)
        self.assertEqual(sum(r[3] for r in rows),13)
        self.assertTrue(all(not alt or wires[k]['net'] in ('GND','V33') for k,a,b,alt in rows))

    def test_bad_joints_rejected(self):
        for i in range(1,len(self.data['wires'])):
            bad=deepcopy(self.data['wires'][i])
            bad['end']=bad['start']
            changed=self.data['wires'].copy()
            changed[i]=bad
            with self.assertRaises(AssertionError):
                h.matrix({**self.data,'wires':changed})
        short={**self.data,'bonds':[*self.data['bonds'],['L.5','S.5']]}
        with self.assertRaises(AssertionError): h.components(short,h.matrix(self.data))

    def test_power_envelope(self):
        w=h.matrix(self.data)
        nominal=h.dc(self.data,w,7.4,.95,1.5,1.25)
        heavy=h.dc(self.data,w,7.4,2.3,3.,1.5)
        low=h.dc(self.data,w,6.4,.45,.4,.95)
        self.assertEqual(nominal['screen'],1)
        self.assertLess(nominal['pack_A'],3)
        self.assertGreater(heavy['pack_A'],5)
        self.assertLess(low['shunt_V'],6.4)
        self.assertEqual((heavy['screen'],low['screen']),(0,0))
        # Screening radius for Belden 83008 in the insulated free span.
        power=[h.measure(x)[3] for x in w.values() if x['awg']==20]
        self.assertGreater(len(power),30)
        self.assertGreater(min(power),6.1)

    def test_exchange_and_views(self):
        source=hashlib.sha256(h.SOURCE.read_bytes()).hexdigest()
        step=json.loads((h.OUT/'harness-step.json').read_bytes())
        self.assertEqual(step['source'],source)
        self.assertEqual(step['solids'],398)
        self.assertEqual(step['step'],hashlib.sha256((BASE/'fabrication/harness/Harness-J.step').read_bytes()).hexdigest())
        for key in ['board','hub','power','seated','drive','hero','interface']:
            meta=json.loads((BASE/f'renders/{key}.json').read_bytes())
            self.assertEqual(meta['harness_sha256'],source)
        clearance=json.loads((h.OUT/'wire-fit.json').read_bytes())
        self.assertEqual(clearance['harness'],source)
        self.assertFalse(clearance['clearance_below_0_02_mm'])
        self.assertGreaterEqual(h.distances(self.data['wires'])[0],.1)

    def test_bus_drills(self):
        p=design()[0]
        with (BASE/'electronics/distribution/pads.csv').open() as f:
            pins={r['pin']:r for r in csv.DictReader(f)}
        self.assertEqual(len(pins),88)
        for n in p:
            if n.startswith('BUS'):
                self.assertEqual([float(pins[n][k]) for k in ('x_mm','y_mm')],p[n]['point'][:2])
                self.assertTrue(pins[n]['net'].startswith(p[n]['net']+'_'))
        for name in ('Logic','Drive','Power','Sonar'):
            text=(h.OUT/(name+'-drc.txt')).read_text()
            self.assertIn('Found 0 DRC violations',text)
            self.assertIn('Found 0 unconnected pads',text)
