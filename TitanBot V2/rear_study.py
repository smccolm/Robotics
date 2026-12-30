"""AC mechanical attachment. Gravity, support withdrawal and obstacle contact."""
from xml.etree import ElementTree as ET
import json
import numpy as np
import mujoco as mj
from design import ROOT, OUT, save, table
from rig import Rig,base
from rear_mount import attach, COM, MASS
from wire_grid import meshes,sample
from rear_cad import assembly
from window_fit import limits
from series_fit import spacing
from csv import DictReader

add=ET.SubElement


def release(step=.0000625,gravity=-9.81,fixed=False,*,guarded=False):
    root=ET.Element("mujoco")
    add(root,"compiler",inertiafromgeom="false")
    add(root,"option",timestep=str(step),gravity=base.vec(0,0,gravity),
        integrator="implicitfast",iterations="60",tolerance="1e-10")
    add(add(root,"default"),"geom",friction=".45 .003 .0002",solref=".00030 1",solimp=".97 .995 .0002")
    world=add(root,"worldbody")
    add(world,"geom",name="bench",type="plane",size="1 1 .01",pos="0 0 -.01485")
    add(world,"geom",name="bridge",type="box",size=".132 .043 .0015",pos="0 0 .0445")
    add(world,"geom",name="deck",type="box",size=".126 .043 .021",pos="0 0 .022")
    if guarded:
        import guard
        # Guard columns replace the rear posts. Release only after clearing both decks.
        guard.attach(world,base.vec)
    else:
        for i,y in enumerate((-.036,.036)):
            add(world,"geom",name=f"pillar{i}",type="cylinder",size=".003 .020",pos=base.vec(-.126,y,.023))
        attach(world,base.vec)
    carrier=world.find("body")
    carrier.set("pos","0 0 0")
    if not fixed:
        add(carrier,"freejoint")
    m=mj.MjModel.from_xml_string(ET.tostring(root,encoding="unicode"))
    d=mj.MjData(m)
    if guarded and not fixed:d.qpos[0]=-guard.SLIDE*.001
    idx=m.body("AE_mount" if guarded else "AC_mount").id
    first=None
    max_penetration=0
    rows=[]
    for i in range(round(1/step)+1):
        mj.mj_step(m,d)
        if d.ncon:
            max_penetration=max(max_penetration,-1000*min(d.contact.dist))
            if first is None and m.geom("bench").id in d.contact.geom:
                first=i*step*1000
        if i%round(.002/step)==0:
            rows.append([1000*i*step,*d.xpos[idx]*1000,*d.xquat[idx],*d.xipos[idx]*1000])
    if not fixed and gravity<0:
        # The toe stays on the rear deck after the panel hits the bench.
        touching=set(d.contact.geom.flatten())
        assert m.geom("bench").id in touching,touching
        if not guarded:assert m.geom("bridge").id in touching,touching
        assert np.linalg.norm(d.qvel[:3])<.002,d.qvel
    return np.round(rows,8),first,max_penetration


def reverse(on):
    r=Rig(rear=on)
    m,d=r.m,r.d
    d.qpos[0]=-.99
    d.qvel[0]=-.30
    wall=m.geom("block3").id
    for _ in range(round(1.2/m.opt.timestep)):
        mj.mj_step(m,d)
        for a,b in d.contact.geom:
            if wall in (a,b):
                other=m.geom(b if a==wall else a).name
                return [other,1000*d.xpos[1,0],1000*d.time]
    raise AssertionError("no wall collision")


def gravity():
    r=Rig(rear=True)
    assert np.allclose(r.m.opt.gravity,[0,0,-9.81])
    d,m=r.d,r.m
    d.qpos[2]+=.05
    z=d.qpos[2]
    for _ in range(round(.04/m.opt.timestep)):
        mj.mj_step(m,d)
    drop=1000*(z-d.qpos[2])
    assert abs(drop-7.848)<.4,drop
    a,first,pen=release()
    b,fine,fpen=release(.00003125)
    for record in (release(gravity=0),release(fixed=True)):
        assert record[1] is None and np.max(abs(record[0][:,-1]-COM[2]))<1e-5
    assert max(pen,fpen)<.15
    assert 0<first<300 and abs(first-fine)<1 and abs(a[-1,-1]-b[-1,-1])<.05,(first,fine,a[-1])
    assert np.max(abs(a[:30]-b[:30]))<.5
    table(OUT/"ac-drop.csv","ms x_mm y_mm z_mm qw qx qy qz cx_mm cy_mm cz_mm".split(),a)
    moving=reverse(True)
    assert moving[0].startswith("AC_guard"),moving
    result=dict(gravity=m.opt.gravity.tolist(),drop=drop,first=first,fine=fine,
                max_penetration=pen,fine_penetration=fpen,rest_mm=a[-1,-1],reverse=moving,
                budget_kg=MASS,step_us=62.5,free=a.tolist())
    print({k:v for k,v in result.items() if k!="free"},flush=True)
    save("ac-gravity.json",result)


def fit():
    from series_fit import box, gap, bounds
    from loop_fit import revision
    # Axis-aligned outer envelopes. Split the channel into its material
    # regions so the loom is not rejected for occupying the central void.
    parts={"plate":box((-212.5,0,55),(19,84,64))}
    for s in (-1,1):
        parts["arm"+str(s)]=box((-168,36*s,51),(70,5,10))
        parts["pad"+str(s)]=box((-127,36*s,47),(12,10,2))
        parts["head"+str(s)]=box((-126,36*s,49.5),(5.5,5.5,3))
    for name,pts,meta in meshes(ROOT/"fabrication/rear/rear.bin"):
        if not name.startswith(("AC01","AC02")):
            parts[name]=limits(pts)
    # Existing screws are exchanged. Only the two pad undersides
    # deliberately contact the deck. Reject all other intersections.
    geometry=[]
    seats=[]
    for n,pts,meta in meshes(ROOT/"exports/assembly.bin"):
        if n in ("M3x8 4","M3x8 8"):
            assert int(meta["pos"][0])==-126 and meta["pos"][2]==38
            seats.append(meta["pos"])
            continue
        if pts[:,0].min()>-100: continue
        b=limits(pts)
        for k,v in parts.items():
            if n=="Bridge 1" and k.startswith("pad"):
                assert abs(v[0,2]-b[1,2])<1e-6
                continue
            geometry.append([spacing(v,b),k,n])
    assert sorted(seats)==[[-126,-36,38],[-126,36,38]]
    _,slide=bounds()
    for n,b in slide.items():
        b[0,1]-=116
        geometry.extend([spacing(v,b),k,n] for k,v in parts.items())
    table(OUT/"ac-rigid.csv","lower_mm carrier adjacent".split(),sorted(geometry))
    print("rigid",sorted(geometry)[:3],flush=True)
    with (OUT/"ac-tails.csv").open() as f:
        tails={r["wire"]:[float(r["exit_"+k]) for k in "xyz"] for r in DictReader(f)}
    results=[]
    for name,h in (("O",json.loads((OUT/"harness.json").read_bytes())),("AC",revision())):
        seen=set()
        for w in h["wires"]+json.loads((OUT/"q-kit.json").read_bytes())["wires"]:
            label=w["name"]
            if label in tails:
                assert any(np.allclose(tails[label],w["points"][i]) for i in (0,-1))
                seen.add(label)
            pitch=.08
            p=sample(w["points"],pitch)
            threshold=w["width"]+pitch/2
            lower,against=min((float(gap(p,b).min()-threshold),k) for k,b in parts.items()
                              if not k.startswith("AC05 "+label+" "))
            results.append([name,label,against,lower])
        assert seen==set(tails)
    results.sort(key=lambda row:row[-1])
    table(OUT/"ac-jackets.csv","revision wire nearest lower_mm".split(),results)
    print("wire",len(results),results[:4],flush=True)
    assert min(geometry)[0]>.1 and results[0][-1]>.1


if __name__=="__main__":
    gravity()
    fit()
