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

    def test_boss_bridges_and_bores(self):
        import mecanum as g
        from mecanum_cad import socket, tube
        p=socket().val()
        self.assertTrue(p.isValid())
        self.assertEqual(len(p.Solids()),1)
        for x,y in g.positions():
            # Probe the former air slot and the open pilot hole separately.
            core=tube(.60,-8.90,-.05).val().translate((x*16.20/g.POST,y*16.20/g.POST,0))
            self.assertLess(core.cut(p).Volume(),1e-6)
            bore=tube(1.099,-g.LAND,0).val().translate((x,y,0))
            self.assertLess(bore.intersect(p).Volume(),1e-6)

    def test_wheel_exports(self):
        from mecanum_cad import seat
        folder=BASE/'fabrication/hub'
        with (folder/'parts.csv').open() as f:
            parts=list(csv.DictReader(f))
        self.assertEqual(len(parts),12)
        for part in parts:
            self.assertEqual(hashlib.sha256((folder/part['file']).read_bytes()).hexdigest(),
                             part['sha256'])
        with (folder/'mesh-checks.csv').open() as f:
            meshes={r['file']:r for r in csv.DictReader(f)}
        self.assertEqual(len(meshes),6)
        for part in parts:
            if part['file'].endswith('.stl'):
                mesh=meshes[part['file']]
                self.assertGreater(int(mesh['triangles']),1000)
                self.assertLess(abs(float(mesh['signed_volume_mm3'])/float(part['volume_mm3'])-1),.001)
        # Detect a returned spline that folds back through the hub even
        # if the OCC validity check and the reported hole both pass.
        for hand in (-1,1):
            for side in (-1,1):
                pts=seat(hand,side).val().tessellate(.03,.1)[0]
                self.assertGreaterEqual(min((v.x*v.x+v.y*v.y)**.5 for v in pts),18.6999)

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
        old=h.dc(self.data,w,7.4,2.3,3.,1.5,legacy=True)
        self.assertLess(old['pack_margin'],0)
        self.assertFalse(old['pulse'])
        self.assertGreater(heavy['pack_margin'],4.5)
        self.assertGreater(heavy['servo_margin'],.50)
        self.assertAlmostEqual(h.dc(self.data,w,7.4,2.3,3.,1.5,revision="K")['servo_margin'],.05518)
        self.assertAlmostEqual(heavy['battery_ref_V'],6.90792)
        self.assertAlmostEqual(heavy['return_lift_V'],.06586)
        self.assertAlmostEqual(heavy['shunt_V'],6.84206)
        self.assertFalse(heavy['pulse'])
        self.assertEqual(h.pulse_test(heavy),(0,3))
        high=h.dc(self.data,w,7.6,2.3,3.,1.5)
        self.assertTrue(high['pulse'])
        self.assertEqual(h.pulse_test(high),(200,4))
        self.assertEqual(h.pulse_test(nominal),(None,1))
        self.assertEqual(h.pulse_test(low),(0,3))
        self.assertLess(low['shunt_V'],6.4)
        self.assertEqual((heavy['screen'],low['screen']),(0,0))
        # Screening radius for Belden 83008 in the insulated free span.
        power=[h.measure(x)[3] for x in w.values() if x['awg']==20]
        self.assertGreater(len(power),30)
        self.assertGreater(min(power),6.1)

    def test_stressed_supply_limits(self):
        with (h.OUT/'pack-sensitivity.csv').open() as f:
            cases=list(csv.DictReader(f))
        self.assertEqual(len(cases),105)
        for r in cases:
            self.assertGreater(float(r['pack_margin']),0)
            if float(r['shunt_V'])<6.4:
                self.assertFalse(float(r['pulse']))
                self.assertEqual((r['controller_state'],r['disable_ms']),('3','0'))
            if float(r['pack_A'])>5.65:
                self.assertEqual(r['disable_ms'],'0')
        self.assertEqual(sum(float(r['pulse']) for r in cases if r['pack_ohms']=='0.115'),6)

    def test_pulse_budget(self):
        from control import Controller
        ordinary=Controller()
        self.assertTrue(ordinary.send(0,1))
        ordinary.tick(0,a=4.6)
        self.assertEqual(ordinary.state,4)
        for amps in (5.66,-4.51,float('nan')):
            c=Controller(rl809=True)
            self.assertTrue(c.send(0,1))
            c.tick(0,a=amps)
            self.assertNotEqual(c.state,1)
        c=Controller(rl809=True)
        for t in range(0,201,20):
            self.assertTrue(c.send(t,1 if t==0 else 2))
            c.tick(t,a=5.4)
            self.assertEqual(c.state,4 if t==200 else 1)
        c=Controller(rl809=True)
        for i in range(20):
            if i==0: self.assertTrue(c.send(0,1))
            if i%5==0: self.assertTrue(c.send(10*i,2))
            c.tick(i*10,a=5.4)
            self.assertEqual(c.state,1)
        self.assertTrue(c.send(200,0))
        self.assertTrue(c.send(210,1))
        c.tick(210,a=5.4)
        self.assertEqual(c.state,4)
        self.assertTrue(c.send(220,1))
        for i in range(80):
            t=220+10*i
            if i%5==0: self.assertTrue(c.send(t,2))
            c.tick(t,a=2.5)
        c.tick(1020,a=5.4)
        self.assertEqual(c.state,1)

    def test_pan_and_sweeps(self):
        from cable_motion import pan
        cams=[w for w in self.data['wires'] if w['start'].startswith('CAM.')]
        self.assertEqual(len(cams),2)
        paths=json.loads((h.OUT/'pan-paths.json').read_bytes())
        self.assertEqual(len(paths),49)
        for i,frame in enumerate(paths):
            for j,w in enumerate(cams):
                pose=pan(w,i*1.5-36)
                self.assertEqual(frame[j],pose['points'][:122])
                self.assertAlmostEqual(h.measure(pose)[0],h.measure(w)[0],delta=.01)
                self.assertGreater(h.measure(pose)[3],6.1)
        sweep=json.loads((h.OUT/'cable-motion.json').read_bytes())
        self.assertGreater(sweep['wheel_envelope_mm'],3)
        self.assertGreater(min(sweep['sampled_gaps_mm'].values()),.45)

    def test_exchange_and_views(self):
        source=hashlib.sha256(h.SOURCE.read_bytes()).hexdigest()
        step=json.loads((h.OUT/'harness-step.json').read_bytes())
        self.assertEqual(step['source'],source)
        self.assertEqual(step['solids'],398)
        self.assertEqual(step['step'],hashlib.sha256((BASE/'fabrication/harness/Harness-K.step').read_bytes()).hexdigest())
        for key in ['board','hub','power','seated','drive','hero','interface']:
            meta=json.loads((BASE/f'renders/{key}.json').read_bytes())
            self.assertEqual(meta['harness_sha256'],source)
        clearance=json.loads((h.OUT/'wire-fit.json').read_bytes())
        self.assertEqual(clearance['harness'],source)
        self.assertFalse(clearance['clearance_below_0_02_mm'])
        self.assertFalse(clearance['below_design_clearance'])
        self.assertGreaterEqual(clearance['conservative_mesh_gap_mm'],.4)
        self.assertGreaterEqual(h.distances(self.data['wires'])[0],.4)
        for w in self.data['wires'][1:]:
            for side,i in [('start',1),('end',-2)]:
                pin=self.data['terminals'][w[side]]
                for j,u in enumerate(pin['axis']):
                    expected=pin['point'][j]+pin['exit']*u
                    self.assertAlmostEqual(w['points'][i][j],expected,delta=.0001)

    def test_bus_drills(self):
        p=design()[0]
        with (BASE/'electronics/distribution/pads.csv').open() as f:
            pins={r['pin']:r for r in csv.DictReader(f)}
        self.assertEqual(len(pins),92)
        for n in p:
            if n.startswith('U5.'):
                self.assertEqual([float(pins[n][k]) for k in ('x_mm','y_mm')],p[n]['point'][:2])
                self.assertEqual(pins[n]['net'],p[n]['net'])
            if n.startswith('BUS'):
                self.assertEqual([float(pins[n][k]) for k in ('x_mm','y_mm')],p[n]['point'][:2])
                self.assertTrue(pins[n]['net'].startswith(p[n]['net']+'_'))
        for name in ('Logic','Drive','Power','Sonar'):
            text=(h.OUT/(name+'-drc.txt')).read_text()
            self.assertIn('Found 0 DRC violations',text)
            self.assertIn('Found 0 unconnected pads',text)
