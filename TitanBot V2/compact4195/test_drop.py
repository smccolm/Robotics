"""Physics and playback consistency checks for the P60 first-contact and elastic post study."""
import csv
from types import SimpleNamespace
from unittest import TestCase
import numpy as np

from . import drop
from .viewer_release import read, FAB, digest


class Impact(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read("p60-fea")
        with (FAB/"p60-impact.csv").open() as f:
            cls.review = list(csv.DictReader(f))

    def test_reference_impact(self):
        # One undamped mass on a unilateral spring. On the contact interval
        # x = v0 sin(wt)/w + g(1-cos(wt))/w^2. Compare against the solver.
        system = SimpleNamespace(M=np.array([[100.]]),K=np.zeros((1,1)),D=np.zeros((1,1)),
            A=np.ones((1,1)),gap=np.zeros(1),k=np.array([400.]),travel=np.ones(1),
            tags=np.array([0]),arm=np.zeros(1),post=SimpleNamespace(pin=np.zeros(0)),
            slot=slice(1,1))
        run = drop.transient(system,.001)
        time = run.t[:,0]
        z = drop.SPEED*np.sin(2*time)/2+drop.G*(1-np.cos(2*time))/4
        np.testing.assert_allclose(run.t[:,3],400*z.clip(min=0),atol=.0005)
        self.assertLess(run.impulse_error,1e-7)
        self.assertEqual(run.t[-1,3],0)

    def test_material_invariants(self):
        cases = np.array([[1.,1,1,0,0,0],[0.,0,0,1,0,0],[0.,5,0,0,0,0]])
        np.testing.assert_allclose(np.linalg.norm(drop.equivalent(cases),axis=1),[0,np.sqrt(3),5])

    def test_contact_work_and_tangent(self):
        a = np.array([-.2,.3,.2,-.3,.4])
        b = np.array([.3,-.1,.1,-.2,.4])
        k = np.array([13.,40.,9.,12.,100.])
        active,force,tangent = drop.discrete_force(a,b,k)
        work = .5*k*(b.clip(min=0)**2-a.clip(min=0)**2)
        np.testing.assert_allclose(force*(b-a)[active],work[active],atol=1e-13)
        high = drop.discrete_force(a,b+1e-6,k)[1]
        low = drop.discrete_force(a,b-1e-6,k)[1]
        np.testing.assert_allclose(tangent,(high-low)/2e-6,rtol=1e-7)

    def test_contact_history(self):
        from .p60_analysis import inputs
        self.assertEqual(self.data["inputs"], inputs())
        self.assertEqual(self.data["wheel"], read("compact-wheels")["sha256"])
        history = self.data["history"]
        self.assertEqual(set(map(int,history)), set(range(-20,21,5)))
        self.assertEqual(len(self.review), 9*121)
        for angle,frames in history.items():
            export = [[float(v) for v in list(row.values())[1:]] for row in self.review if row["phase_deg"]==angle]
            np.testing.assert_array_equal(export,frames)
            t,x,force,outer,_,inner,_,work = np.array(frames).T
            self.assertTrue(np.all(np.diff(t)>0))
            self.assertTrue(np.all(np.diff(force)>=0))
            self.assertLess(work[-1], self.data["energy"])
            self.assertAlmostEqual(work[0],0.)
            self.assertAlmostEqual(x[1]/t[1], np.sqrt(2*9.80665*.2), places=3)
            self.assertTrue(np.all((outer+inner) <= force+2e-6))

    def test_both_post_solutions(self):
        path = FAB/"p60-fea.bin"
        self.assertEqual(self.data["sha256"], digest(path))
        self.assertEqual(set(self.data["models"]), {"outer","inner"})
        for m in self.data["models"].values():
            cells = np.fromfile(path,dtype="<u4",offset=m["indices"],count=m["size"])
            self.assertLess(cells.max(),m["count"])
            for case in m["stats"]:
                self.assertLess(case["residual_N"],1e-6)
                n=m["count"]
                values=np.fromfile(path,dtype="<f4",offset=m[case["load"]],count=n*9).reshape(n,9)
                self.assertTrue(np.isfinite(values).all())
                self.assertGreater(np.abs(values[:,3:]).max(),0)
                self.assertLessEqual(np.linalg.norm(values[:,:3],axis=1).max(),case["max_mm"]+1e-6)

    def test_installer_pitch_and_order(self):
        import subprocess
        program = """
          import fs from 'node:fs';
          import assert from 'node:assert/strict';
          const source=fs.readFileSync('web/wheel_sequence.js').toString('base64');
          const {assemblyPose,explodedPose,displacement,duration}=await import('data:text/javascript;base64,'+source);
          const moving=new Set();
          function inspect(state,animated){
            const {pins,rollers,bushes,plate,driver,screws}=state;
            if(rollers>0)assert.ok(pins.every(z=>z>=39));
            if(bushes>0)assert.equal(rollers,34);
            if(pins.some(z=>z>0))assert.ok(plate>49);
            for(const [index,z] of screws.entries()){
              if(plate>0)assert.ok(z-plate>25);
              const turn=displacement({kind:'screw',index},state)[3]/(2*Math.PI);
              assert.ok(Math.abs(turn*.4-Math.min(z,1.85))<1e-9);
              if(animated&&z>0&&z<1.85){
                assert.equal(driver.index,index);
                assert.equal(driver.lift,0);
                moving.add(index);
              }
            }
          }
          for(let i=0;i<=duration*60;i++)inspect(assemblyPose(i/60),true);
          for(let i=0;i<=1000;i++)inspect(explodedPose(i/1000),false);
          assert.equal(moving.size,3);
          for(const state of [assemblyPose(duration),explodedPose(0)]){
            const wheel=JSON.parse(fs.readFileSync('compact4195/studio/compact-wheels.json'));
            for(const item of Object.values(wheel.parts).flat())
              assert.ok(displacement(item,state).every(x=>x===0));
          }
        """
        subprocess.run(["node","--input-type=module","-e",program],cwd=drop.ROOT,check=True)
