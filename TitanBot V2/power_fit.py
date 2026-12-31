"""BA04 lead gauge, support and assembly study for the two 20 AWG pairs."""
from math import hypot, pi, sin, cos, radians, ceil
from itertools import product,combinations
from hashlib import sha256
import json

import numpy as np
import cadquery as cq

from compact_ends import jacket, spans
from compact_wires import fillets
from compact_source import mesh
from deck import FAB,OUT,read,save,table
from power_form import export,gauge,GO,CUT
import power_entry as pe

LIFT=12.
HEAD_Z=67.08
LEG=43.98
BASELINE={"AA2.1":2.94,"AA2.2":2.94,"BAT1":6.86,"BAT2":8.316}


def progress(t,a,b):
    return min(1.,max(0.,(t-a)/(b-a)))


def pose(t):
    feed=progress(t,0,22)
    deck=progress(t,78,94)
    bends=[]
    for start in (22,47):
        approach=progress(t,22 if start==22 else 49,start+6)
        tightened=progress(t,start+6,start+19)
        retract=progress(t,start+19,45 if start==22 else 72)
        gap=pe.OPEN*(1-tightened)
        floor=pe.Z-pe.JAW-gap
        crush=progress(tightened,1-2*(pe.CORE-pe.JAW)/pe.OPEN,1)
        centre=max(pe.Z-pe.FEED,floor+pe.CORE-crush*(pe.CORE-pe.JAW))
        bends.append(dict(dx=round(7*(feed-1),7),dz=round(centre-pe.Z,7),crush=round(crush,7),
            lift=round(9*(1-approach+retract),7),gap=round(gap,7),driver=22<=t<45 if start==22 else 49<=t<=72,
            turn=round(-(pe.OPEN/pe.PITCH)*360*tightened,7)))
    # One tool. Lift clear before moving laterally and reorienting the tip.
    slide=progress(t,45,49)
    transfer=dict(y=round(pe.YS[0]+slide*(pe.YS[1]-pe.YS[0]),6),
                  turn=-450+90*slide) if 45<=t<49 else None
    return dict(t=t,wires=bends,transfer=transfer,deck=round(-LIFT*(1-deck),7),solder=t>=97)


def driver(y):
    # 2.5 x 0.4 mm working tip. The rest bounds a tool with the bit held
    # concentrically. Holder and hand clearance are reserved separately.
    return dict(tip=pe.box(pe.POST-1.25,pe.POST+1.25,y,.20,HEAD_Z,HEAD_Z+2.6),
                shank=pe.vertical(1.25,pe.POST,y,HEAD_Z+2.6,HEAD_Z+10),
                hex=pe.vertical(2.31,pe.POST,y,HEAD_Z+10,HEAD_Z+20),
                adapter=pe.vertical(5.,pe.POST,y,HEAD_Z+20,HEAD_Z+50),
                handle=pe.vertical(15.,pe.POST,y,HEAD_Z+50,HEAD_Z+160))


def leg(y):
    return pe.vertical(pe.CORE,42.25,y,LEG,46.7)


def shape_data(body):
    v,t=mesh(body)
    return dict(v=v.round(5).tolist(),t=t.reshape(-1).tolist())


def profiles(ws):
    rows=[]
    for n,w in ws.items():
        if w["awg"]!=20:continue
        body=jacket(w)
        bends=[float(np.linalg.norm(a-c)) for a,b,c,t in fillets(w["control"],w["trim"]) if t]
        _,path,_=spans(w)
        nominal=sum(p.Length() for p in path)
        assert abs(nominal-body.Volume()/(pi*w["r"]**2))<.0001
        radius=min(bends)
        assert abs(radius-w["bend"])<.00001
        bare_a=(46.7-LEG) if n.startswith("AA") else .85+1.6+.42
        aa=n.startswith("AA")
        # Battery XT30 cup depth is not dimensioned by the current CAD.
        rows.append([n,w["net"],w["start"],w["end"],"J01" if n.endswith("1") else "J02",
            round(w["mm"],3),round(nominal,3),round(bare_a,3),5. if aa else "measure cup",
            round(nominal+bare_a+pe.STRIP,3) if aa else "measure cup",5*ceil((1.05*w["mm"]+10)/5),
            BASELINE[n],round(radius,3),w["r"],round(radius-w["r"],3),round(radius-w["r"]-pe.MIN_INNER,3)])
        assert rows[-1][-1]>0
    table(FAB/"power-entry.csv",("id signal from to stock route_mm jacket_mm deck_strip_mm remote_strip_mm "
          "finished_mm rough_blank_mm former_radius_mm radius_mm jacket_r_mm inside_mm margin_mm").split(),rows)
    return rows


def alignment():
    # Finished hole, effective bundle OD (including splay), common offset
    # and error in the separation of the two preformed tails.
    rows=[]
    for bore,wire,offset,spacing,tilt in product((1.24,1.30,1.36),(.96,1.,1.10),
            (0,.05,.10,.15),(-.20,-.10,0,.10,.20),(0,1.5,3.)):
        err=max(abs(offset+spacing*s) for s in (-.5,.5))
        a=radians(tilt)
        margin=bore/2-wire/(2*cos(a))-err-1.6*sin(a)/cos(a)
        go=GO/2-wire/(2*cos(a))-err-(CUT["jacket"]-CUT["deck_end"])*sin(a)/cos(a)
        initial=go+(1.20-GO)/2
        rows.append([bore,wire,offset,spacing,tilt,round(margin,5),int(margin>1.e-6),
                     round(go,5),int(go>1.e-6),int(margin>.050001),int(initial>1.e-6)])
    table(OUT/"ba-alignment.csv",("hole_mm bundle_mm offset_mm pitch_error_mm tilt_deg gap_mm clear "
          "gauge_gap_mm gauge_clear transfer_clear previous_1_20_clear").split(),rows)
    return dict(total=len(rows),clear=sum(r[6] for r in rows),nominal_gap=.17,
                screened=sum(r[8] for r in rows),false_accept=sum(r[8] and not r[6] for r in rows),
                transfer_mm=.05,transfer_binds=sum(r[8] and not r[9] for r in rows),
                previous_screened=sum(r[10] for r in rows),previous_binds=sum(r[10] and not r[9] for r in rows))


def motion():
    # The straight insertion path has a reserved mouth. Its narrowest
    # section is between the open yoke floor and the underside of the bar.
    parts=pe.replacements()
    case=parts[pe.BLOCK][0]
    counts=0
    peak=0.
    def clash(a,b,name):
        nonlocal counts,peak
        counts+=1
        if a.distance(b)>1.e-6:return
        volume=abs(a.intersect(b).Volume())
        peak=max(peak,volume)
        assert volume<1.e-6,(name,volume)
    for (n,(a,_)),(m,(b,_)) in combinations(parts.items(),2):
        clash(a,b,(n,m))
    rows=[]
    for i,y in enumerate(pe.YS,1):
        bar=pe.busbar(y)
        screw=pe.screw(y)
        sleeve=pe.yoke(y)
        # Continuous straight feed, including the final conductor volume.
        copper=pe.axial(pe.CORE,pe.FRONT-7,pe.FRONT+pe.STRIP,y,pe.Z-pe.FEED)
        for part in (case,bar,sleeve.translate((0,0,-pe.OPEN))):
            clash(copper,part,"feed")
        assert abs(copper.distance(bar)-.17)<.0001
        # Bound the complete rotation of the blade in the mouth, including
        # the shank, holder and handle. Check blade fit in the moving slot
        # separately in the co-rotating frame.
        envelope=pe.vertical(hypot(.20,1.25),pe.POST,y,HEAD_Z,HEAD_Z+12.)
        clash(case,envelope,"driver sweep")
        clash(driver(y)["tip"],screw,"engagement")
        for frame in range(41):
            # Retain more samples in the final 60 microns of closure.
            t=(0.,.22,.44,.66,.88)[frame] if frame<5 else .88+.12*(frame-4)/36
            p=pose(28+25*(i-1)+13*t)["wires"][i-1]
            angle=p["turn"]
            cage=sleeve.translate((0,0,-p["gap"]))
            core=pe.strand(y,p["crush"]).translate((0,0,p["dz"]))
            for a,b,label in ((case,cage,"case"),(core,cage,"sleeve"),(core,bar,"bar"),
                              (core,case,"shell"),(cage,bar,"bar clearance"),(screw,cage,"screw")):
                clash(a,b,label)
            # Lower and upper normal gaps are also independent of tessellation.
            bottom=pe.JAW+p["gap"]+p["dz"]-pe.CORE+(pe.CORE-pe.JAW)*p["crush"]
            top=pe.JAW-p["dz"]-pe.CORE+(pe.CORE-pe.JAW)*p["crush"]
            assert min(bottom,top)>-1.e-6
            rows.append([i,frame,round(t,7),angle,p["gap"],round(bottom,6),round(top,6)])
        for body in (bar,cage):
            assert core.distance(body)<1.e-6
    table(OUT/"ba-jaws.csv","pin sample travel screw_deg remaining_mm bottom_mm top_mm".split(),rows)
    return dict(clash_checks=counts,max_common_mm3=peak,entry_mm=.17,driver_radial_mm=1.46-hypot(.20,1.25),
                slot_side_mm=.04,turns=pe.OPEN/pe.PITCH,post_corner_mm=.55-hypot(.45,.25))


def installation(ws,shapes):
    """Continuous vertical sweep of board + formed pair before attaching roof and leads."""
    fixed={}
    moving={}
    def bounds(s):
        b=s.BoundingBox()
        return np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])
    for k,s in shapes.items():
        if k.startswith(("Servo/","ROE","AZ_AA2.1_B","AZ_AA2.2_B","Leads/AA2")):
            moving[k]=bounds(s)
        elif not k.startswith(("Leads/","AZ_","ServoPlug_","AK_","Base/Tool_bridge")):
            fixed[k]=bounds(s)
    # AA2 board-side solder is applied last. Represent bare tails until seating.
    for i,y in enumerate(pe.YS,1):
        moving[f"tail{i}"]=bounds(leg(y))
    aa=np.stack(list(fixed.values()))
    keys=list(fixed)
    gaps=[]
    for key,(lo,hi) in moving.items():
        delta=np.maximum(lo-aa[:,1],aa[:,0]-hi-[0,0,LIFT])
        for j in np.nonzero((delta<.8).all(1))[0]:
            d=float(np.linalg.norm(np.maximum(delta[j],0)))
            k=keys[j]
            if k=="AF01":
                if key.startswith("tail"):
                    # The uncut through lead enters its own plated hole.
                    a=ws[f"AA2.{key[-1]}"]
                    x,y,_=a["points"][0]
                    deck=shapes[k]
                    d=deck.distance(pe.vertical(pe.CORE,x,y,LEG,46.70+LIFT))
                    assert abs(d-.17)<1.e-5
                elif "_film_" in key:
                    assert abs(lo[2]-46.)<1.e-5
                else:assert d>.001,(key,k)
            else:assert d>.001,(key,k)
            gaps.append((key,k,round(d,6)))
    assert sum(k.startswith("tail") and n=="AF01" for k,n,_ in gaps)==2
    table(OUT/"ba-seat.csv","moving other clearance_mm".split(),gaps)
    # Negative control with the roof already fitted, measured on STEP.
    bridge=shapes["Base/Tool_bridge_1"]
    pin=shapes["Servo/AA01_contact_J4.2_1"]
    hit=pin.translate((0,0,LIFT)).intersect(bridge).Volume()
    assert hit>1.
    limit=bridge.BoundingBox().zmin-pin.BoundingBox().zmax
    assert pin.translate((0,0,limit-.05)).distance(bridge)>.049
    assert pin.translate((0,0,limit+.05)).intersect(bridge).Volume()>.01
    # Upper tool access on supported loose board. Rotationally invariant
    # envelopes cover the driver through all turns and 9 mm of withdrawal.
    checked=0
    for i,y in enumerate(pe.YS,1):
        for name,body in driver(y).items():
            b=bounds(body)
            envelope=pe.vertical(hypot(b[1,0]-pe.POST,b[1,1]-y) if name=="tip" else b[1,0]-pe.POST,
                                 pe.POST,y,b[0,2],b[1,2]+9.)
            for k,(lo,hi) in moving.items():
                if k==f"Servo/AA01_J3_screw_{i}_1" or k.startswith("tail"):continue
                if np.all(b[0]<=hi) and np.all(b[1]+[0,0,9]>=lo):
                    assert shapes[k].distance(envelope)>1.e-5,(k,name)
                    checked+=1
        bar=f"Servo/BA_bar_{i}"
        path=[f"AZ_AA2.{i}_B",bar,f"Servo/AA01_J3_post_{i}_1",f"Servo/BA_joint_{i}",
              f"Servo/AA01_land_J3.{i}_1"]
        for a,b in zip(path,path[1:]):
            assert shapes[a].distance(shapes[b])<1.e-6,(a,b)
            assert abs(shapes[a].intersect(shapes[b]).Volume())<1.e-6,(a,b)
    # At full retraction the entire bit clears the highest part of AA01.
    tool_above=HEAD_Z+9.-max(hi[2] for lo,hi in moving.values())
    assert tool_above>0.
    return dict(moving=len(moving),fixed=len(fixed),driver_pairs=checked,tool_above_mm=round(float(tool_above),5),
                approach_mm=LIFT,blocked_at_mm=round(limit,4),overlap_mm3=round(hit,6))


def run(fitted=None):
    from compact_audit import installed,route_hash
    ws={w["name"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
    rows=profiles(ws)
    form=export(ws["AA2.1"])
    assert ws["AA2.1"]["mm"]==ws["AA2.2"]["mm"]
    movement=motion()
    trial=alignment()
    print("Form",form,"terminal",movement,"fit",trial,flush=True)
    geometry={"BA04":shape_data(gauge(ws["AA2.1"]))}
    for i,y in enumerate(pe.YS,1):
        geometry["leg"+str(i)]=shape_data(leg(y))
        for j in range(7):
            geometry[f"core{i}_{j}"]=shape_data(pe.strand(y,j/6))
    for n,b in driver(0.).items():geometry[n]=shape_data(b)
    save("ba-tools.json",geometry)
    record,shapes=fitted or installed()
    seat=installation(ws,shapes)
    print("Insertion",seat,flush=True)
    save("ba-entry.json",dict(gauge=form,geometry=movement,alignment=trial,seat=seat,
         leads=[dict(name=r[0],old=r[-5],radius=r[-4],inside=r[-2],margin=r[-1]) for r in rows],
         step=record["step"],routes=route_hash(),tools=sha256((OUT/"ba-tools.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
         positions=[pose(k*.1) for k in range(1001)]))


if __name__=="__main__":run()
