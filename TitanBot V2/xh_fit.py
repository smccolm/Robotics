"""AS · Visible connector fits, wire clearances and AF07 solder access.
Run after compact_model. All distances in mm. No extraction force assumptions.
"""
import math
import json
from itertools import product
import numpy as np
import cadquery as cq
from deck import layout,FAB,ROOT,OUT,save,table
from xh import (TOP,XH,PITCH,FACE,UPPER,TRAVEL,WIDTH,DEPTH,
                station,ports,pin,termination,shells,place,box)
from compact_parts import stock


def overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


def tray_fit():
    # Compare against the original carrier in its installed frame and
    # independently re-import the actual replacement manufacturing STEP.
    original=next(p for name,p,c in stock(pockets=False) if name=="AF07")
    new=cq.importers.importStep(str(FAB/"AF07.step")).val().translate((-102,0,46))
    expected=2*(WIDTH*PITCH+math.pi*WIDTH**2/4)*DEPTH
    assert new.isValid() and len(new.Solids())==1
    assert abs(original.Volume()-new.Volume()-expected)<.001
    results=[]
    for ref in ("RL","RR"):
        for i,(x,y) in enumerate(ports(ref),1):
            post=pin().rotate((0,0,0),(1,0,0),180).translate((x,y,44.4))
            joint=cq.Solid.makeCylinder(1.05,2.,(x,y,UPPER))
            prior=overlap(original,post)
            assert prior>.7 and new.distance(post)>.49 and new.distance(joint)>.295
            # Locate the nearest edge of the actual tapped void in this slab.
            seats=[]
            for f in original.Faces():
                b=f.BoundingBox()
                if abs(b.zmin-48.45)<1.e-4 and b.zmax<53.001:
                    seats.append(f)
            cutter=cq.Solid.makeCylinder(WIDTH/2,DEPTH,(x,y,UPPER))
            web=min(cutter.distance(q) for q in seats)
            assert web>.49
            results.append([ref+'.'+str(i),x,y,prior,new.distance(post),new.distance(joint),web])
    table(OUT/"as-relief.csv","port x y old_pin_overlap_mm3 pin_gap joint_gap thread_gap".split(),
          [[r[0],*np.round(r[1:],6)] for r in results])
    return results


def margins():
    rows=[]
    # Total registration error and combined depth/height error are separate.
    for radius,height,shift,error in product((.975,1.05,1.15),(1.8,2.,2.1),(.0,.15,.25,.35),(.0,.1,.2)):
        horizontal=WIDTH/2-radius-shift
        vertical=DEPTH-height-error
        rows.append([radius,height,shift,error,round(horizontal,4),round(vertical,4),
                     int(min(horizontal,vertical)>.00001)])
    table(OUT/"as-tolerance.csv","radius height xy_error z_error side_gap cap_gap clear".split(),rows)


def contacts():
    fits=[]
    for n in (2,3,4):
        span=(n-1)*PITCH
        fixed,plug=shells(n)
        # Continuous outer sweep against the wafer. This encloses the
        # plug, rails and lip at every point on its straight insertion path.
        keys=[-span/2,span/2] if n>2 else [0.]
        sweep=[box(span+3.2,4.1,7.+TRAVEL,0,.525,2.05),
               box(span+4.8,5.7,.75+TRAVEL,0,.525,9.05)]
        sweep.extend(box(.90,.90,6.55+TRAVEL,x,-1.87,2.65) for x in keys)
        shell=min(fixed.distance(s) for s in sweep)
        wrong=plug.rotate((0,0,0),(0,0,1),180)
        reverse=overlap(fixed,wrong)
        assert shell>.16 and reverse>1
        for motor in ((True,False) if n==2 else (False,)):
            contact,strand,insulator=termination(motor)
            # A full-width pin continuing from each chamfer end to the
            # base encloses every cross-section through the withdrawal.
            gauge=box(.64,.64,9.95,0,0,-3.40)
            assert contact.distance(pin())<1e-6 and overlap(gauge,contact)<1e-8
            assert contact.distance(strand)<1e-6 and contact.distance(insulator)<1e-6
            assert max(overlap(contact,j) for j in (strand,insulator))<1.e-7
            for i in range(n):
                v=(span/2-i*PITCH,0,0)
                assert plug.distance(gauge.translate(v))>.30
                assert plug.distance(contact.translate(v))>.05
            for travel in (0,1,2,3,3.5,4,4.5,5,TRAVEL):
                gap=pin().distance(contact.translate((0,0,travel)))
                fits.append([n,22 if motor else 26,travel,round(shell,6),round(reverse,6),
                            round(gap,6),round(2.05+travel-7,5)])
    table(OUT/"as-contact.csv","ways awg lift_mm shell_gap reversed_overlap_mm3 post_contact_gap mouth_gap".split(),fits)


def envelope(ref,added=0):
    # Axis-aligned world bounds of the plug from header mouth to release.
    # The swept lip covers the full housing plus the KEY side.
    x=station(ref)[0]
    width=(len(ports(ref))-1)*PITCH+4.8
    part=place(ref,box(width+added*2,5.7+added*2,FACE+TRAVEL-7.,0,.525,7))
    b=part.BoundingBox()
    return part,np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])


def gap(a,b):
    return np.linalg.norm(np.maximum(0,np.maximum(a[0]-b[1],b[0]-a[1])))


def paths():
    model=json.loads((OUT/"af-model.json").read_bytes())
    wires=json.loads((OUT/"af-wires.json").read_bytes())
    bounds={n:np.array([low,np.array(low)+np.array(scale)*65535]) for n,group,c,nv,nt,low,scale,*_ in model["parts"]}
    guide=cq.importers.importStep(str(ROOT/"fabrication/series/Y12.step")).val()
    from ag_cooler import TRAY
    tray=cq.importers.importStep(str(ROOT/"fabrication/compact/AU01.step")).val().translate(TRAY)
    summary={}
    rows=[]
    for ref in XH:
        labels=[w for w in wires if w["group"]==ref]
        position,angle=station(ref)
        item=dict(origin=position,angle=angle,side=1 if ref in TOP else -1,
            pins=[dict(wire=w["name"],net=w["net"],end=w["end"],awg=w["awg"]) for w in labels])
        for added in (0.,1.,2.):
            shape,limits=envelope(ref,added)
            other=[]
            for name,b in bounds.items():
                if name.split('_',1)[0] in ("Header","Plug","Terminal","Pin","Core","Sleeve") and name.split('_',1)[1].split('.')[0]==ref:continue
                d=gap(limits,b)
                if d<6 and name=="AU01":
                    # Only the four retaining walls project below the roof.
                    d=tray.distance(shape)
                if d<4 and name.startswith("Bay/Y12_Guide_"):
                    g=guide if name.endswith("_1") else guide.rotate((0,0,0),(0,0,1),180)
                    d=g.distance(shape)
                other.append((d,name))
            rigid,name=min(other)
            for w in wires:
                if w["group"]==ref:continue
                pts=np.array(w.get("outer",w.get("jacket",w["points"])))
                # Segment bounds contain the entire polyline, including the ends.
                lo=np.minimum(pts[:-1],pts[1:])
                hi=np.maximum(pts[:-1],pts[1:])
                d=np.linalg.norm(np.maximum(0,np.maximum(limits[0]-hi,lo-limits[1])),axis=1).min()-w["r"]
                other.append((d,w["name"]))
            d,lim=min(other)
            rows.append([ref,added,round(rigid,5),name,round(d,5),lim])
            if added==0:item.update(gap=round(d,3),nearest=lim)
        summary[ref]=item
    table(OUT/"as-access.csv","port extra_per_side rigid_gap rigid_part available nearest".split(),rows)
    return summary


def swaps():
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    rows=[]
    for ref,target in product(XH,repeat=2):
        if len(ports(ref))!=len(ports(target)):continue
        reserve=[]
        for i,(x,y) in enumerate(ports(target),1):
            w=next(w for w in runs if w["start"]==ref+"."+str(i))
            z=UPPER+FACE if target in TOP else 44.4-FACE
            reserve.append(w["mm"]-math.dist(w["points"][-1],(x,y,z)))
        rows.append([ref,target,len(ports(ref)),round(min(reserve),3),
                     int(min(reserve)>=0),int(ref==target)])
    table(OUT/"as-plugs.csv","housing header ways tightest_slack_mm possible_by_length intended".split(),rows)
    return rows


def mounted_motors():
    """Read the actual display payload, independently of the jig transforms."""
    model=json.loads((OUT/"af-model.json").read_bytes())
    wires={r["start"]:r for r in json.loads((OUT/"af-wires.json").read_bytes())}
    buf=(FAB/"compact.bin").read_bytes()
    points={n:np.frombuffer(buf,"<u2",3*nv,offset).reshape(-1,3)*scale+lo
            for n,_,_,nv,_,lo,scale,offset,_ in model["parts"]
            if n.startswith(("AH_","AH01-")) or "/TT_housing_" in n or "/TT_terminal_" in n}

    def locate(v,guess,r):
        # A polygon's bounding box may miss a circular extremum. Fit the
        # vertices of the two end rings instead. Distances are in mm.
        a=v[abs(np.linalg.norm(v[:,[0,2]]-guess,axis=1)-r)<.008]
        assert len(a)>60
        x,z=a[:,[0,2]].T
        u,w,c=np.linalg.lstsq(np.c_[2*x,2*z,np.ones(len(a))],x*x+z*z,rcond=None)[0]
        center=np.array([u,w])
        assert abs(math.sqrt(c+u*u+w*w)-r)<.002
        return center,a[:,1]

    rows=[]
    for tag in ("FL","FR","RL","RR"):
        def one(prefix):
            v,=[v for n,v in points.items() if n.startswith(prefix)]
            return v
        case=one(tag+"/TT_housing_")
        mount=one("AH01-"+tag)
        tabs=one(tag+"/TT_terminal_")
        mid=(tabs[:,2].max()+tabs[:,2].min())/2
        for j in (0,1):
            bolt=points[f"AH_{tag}_bolt{j}"]
            nut=points[f"AH_{tag}_nut{j}"]
            center=lambda p:((p.max(axis=0)+p.min(axis=0))*.5)[[0,2]]
            axis,_=locate(bolt,center(bolt),2.25)
            bore,y=locate(case,axis,1.50)
            wall,wy=locate(mount,axis,1.40)
            errors=[np.linalg.norm(axis-p) for p in (bore,wall,center(nut))]
            assert max(errors)<.005 and abs(np.ptp(y)-18.6)<.005
            assert bolt[:,1].min()<wy.min()<y.min()<y.max()<wy.max()<bolt[:,1].max()
            # Which contact is at this height? Check the routed endpoint
            # against the envelope of the corresponding half of the tab pair.
            pin=2-j if tag[1]=="L" else j+1
            start=f"{tag}.{pin}"
            wire=wires[start]
            assert wire["end"]==tag+"."+("A" if pin==1 else "B")
            xyz=np.array(wire["points"][-1])
            side=tabs[(tabs[:,2]>mid)==bool(j)]
            assert np.all(xyz>=side.min(axis=0)-.001) and np.all(xyz<=side.max(axis=0)+.001)
            rows.append([tag,"roof" if j else "foot",*np.round([*axis,np.ptp(y),*errors],6),
                         start,wire["end"],"upper" if j else "lower",round(xyz[2],4)])
    table(OUT/"as-motors.csv",("station screw axis_x axis_z case_span bore_offset wall_offset "
          "nut_offset deck_pin motor_tab installed_tab tab_z").split(),rows)
    return {r[-4]:r[-2] for r in rows}


def check():
    layout()
    tabs=mounted_motors()
    seats=tray_fit()
    margins()
    print("Relief",seats,flush=True)
    contacts()
    data=paths()
    for ref,item in data.items():
        item["other_plugs"]=[]
        for i,p in enumerate(item["pins"],1):
            if tab:=tabs.get(f"{ref}.{i}"):p["installed_tab"]=tab
    for source,target,_,_,reaches,correct in swaps():
        if reaches and not correct:data[target]["other_plugs"].append(source)
    print([(k,x["gap"],x["nearest"]) for k,x in data.items()],flush=True)
    save("as-fit.json",dict(travel=TRAVEL,ports=data,pockets=dict(width=WIDTH,depth=DEPTH,
        joint_gap=round(min(x[5] for x in seats),3),web=round(min(x[6] for x in seats),3))))


if __name__=="__main__":check()
