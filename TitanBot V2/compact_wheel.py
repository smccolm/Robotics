"""Derive the wheel viewer from the installed Compact STEP and its indexed display mesh."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from hashlib import sha256
import cadquery as cq
import numpy as np
from deck import ROOT, OUT, FAB
from compact_audit import installed

ORIGIN=(0,0,0)
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
HANDS={"FL":-1,"FR":1,"RL":1,"RR":-1}


def parts(only=None):
    stamp=json.loads((OUT/"af-installed.json").read_bytes())["step"]
    directory=ROOT/".cache"/("compact-wheels-"+stamp)
    directory.mkdir(exist_ok=True,parents=True)
    cache=directory/"index.json"
    if not cache.exists():
        record,all_parts=installed()
        assert record["step"]==stamp
        keys={}
        for k,shape in all_parts.items():
            station,name=k.split("/",1) if "/" in k else ("","")
            if station not in HANDS or name.startswith(("TT_","Encoder_")):continue
            # Local +Z points out of the robot. Local +Y passes through roller 1.
            side=1 if station[1]=="L" else -1
            x=60.4 if station[0]=="F" else -60.4
            z=15.1 if HANDS[station]==-1 else 15.2
            local=shape.translate((-x,-62*side,-z))
            if side<0:local=local.rotate(ORIGIN,Z,180)
            local=local.rotate(ORIGIN,X,90)
            key=name.replace("_"+station+"_", "_")
            if key.startswith("Axle_"):key=key.rsplit("_",1)[0]
            path=station+"_"+key+".brep"
            local.exportBrep(str(directory/path))
            keys.setdefault(station,{})[key]=path
        assert all(len(keys[k])==61 for k in HANDS)
        cache.write_text(json.dumps(keys))
    return {w:{name:cq.Shape.importBrep(str(directory/path)) for name,path in group.items()}
            for w,group in json.loads(cache.read_bytes()).items() if only is None or w==only}



def surface_normals(shape):
    """Use each face's UV normal at exactly the nodes emitted by CQ tessellate."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    for face in shape.Faces():
        loc=TopLoc_Location()
        poly=BRep_Tool.Triangulation_s(face.wrapped,loc)
        if poly is None:continue
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(face.wrapped,poly)
        tr=loc.Transformation()
        reverse=face.wrapped.Orientation()==TopAbs_REVERSED
        for i in range(1,poly.NbNodes()+1):
            n=poly.Normal(i).Transformed(tr)
            if reverse:n.Reverse()
            yield n.Coord()


def coded(body):
    c=body.Center()
    return np.array(c.toTuple())


def section(name,body,hand):
    # View toward the working cut plane. Trim the roller sample to a pair
    # of local ears so the section contains no parts from another station.
    if name=="keys":
        local=body.translate((0,-24.8,0)).rotate(ORIGIN,Y,-45*hand)
        mask=cq.Solid.makeBox(14,14,2,(-7,-7,-2))
    elif name=="roller":
        local=body.translate((0,-24.8,0)).rotate(ORIGIN,Y,45 if hand>0 else 135)
        # Include the centre band beneath the tread and the keyed joint.
        mask=cq.Solid.makeBox(38,14.1,6,(-19,-8.1,-6))
    else:
        local=body.rotate(ORIGIN,Y,90).translate((12,0,0))
        mask=cq.Solid.makeBox(94,64,33,(-47,-32,-33))
    obj=local.intersect(mask)
    assert obj.Solids() and obj.isValid()
    return obj



def equipment():
    """Keep the installed shaft and index disk with the drawbar. Tools are illustrative."""
    from mecanum_cad import tube,hexagon
    sockets={
        "socket":tube(2.50,.05,17,1.1).cut(hexagon(2.78,0,2.5)),
        "hold":tube(4.3,-16,-.1).cut(hexagon(5.60,-2.1,.1)),
        "press":tube(2.45,0,12,2.30)
    }
    details={}
    for k,obj in sockets.items():
        v,t=obj.val().tessellate(.005,.11)
        details[k]=[[list(p.toTuple()) for p in v],t]
    buf=(FAB/"compact.bin").read_bytes()
    model=json.loads((OUT/"af-model.json").read_bytes())
    assert sha256(buf).hexdigest()==model["sha256"]
    for n,group,_,count,size,low,step,offset,ix in model["parts"]:
        w=n[:2]
        if w not in HANDS or not n[3:].startswith(("Encoder_","TT_shaft_")):continue
        kind="encoder" if "Encoder_" in n else "shaft"
        v=np.frombuffer(buf,"<u2",count*3,offset).reshape(-1,3)*step+low
        t=np.frombuffer(buf,"<u2",size,ix)
        side=1 if w[1]=="L" else -1
        v-=[60.4 if w[0]=="F" else -60.4,side*62,15.1 if HANDS[w]==-1 else 15.2]
        details[w+"/"+kind]=[(v[:,[0,2,1]]*[side,-1,side]).round(6).tolist(),t.tolist()]
    assert len(details)==11
    groups=parts()
    for station,group in groups.items():
        for k in ("Hub_1","Rim_1"):
            s=group[k]
            print(station,k,len(s.Solids()),len(s.Shells()),flush=True)
            assert len(s.Solids())==1 and s.isValid()
    return details


@lru_cache(maxsize=2)
def _group(station):
    return parts(only=station)[station]


def _contact(w,n,a,b):
    # Each subprocess reads independent, untouched BReps. Do not run
    # OCCT's Boolean operations on the same objects used for tessellation.
    d=_group(w)
    gap=d[a].distance(d[b])
    common=abs(d[a].intersect(d[b]).Volume()) if gap<1.e-6 else 0.
    print(w,n,round(gap,6),round(common,7),flush=True)
    assert common<1e-5,(a,b,common)
    return [round(gap,6),round(common,7)]


def build():
    with ProcessPoolExecutor(4) as pool:
        _build(pool)


def _build(pool):
    from wheel_motion import driver
    from compact_post import BIT
    source=parts()
    pairs=[
        ("spider","Spider_1","Rim_1"),("rim","Rim_1","Hub_1"),
        ("pinSeat","Wheel_pin_1","Rim_1"),("end","Wheel_pin_1","Hub_1"),
        ("blind","Blind_bearing_1","Hub_1"),("outer","Outer_bearing_1","Rim_1"),
        ("inBore","Wheel_pin_1","Blind_bearing_1"),("outBore","Wheel_pin_1","Outer_bearing_1"),
        ("shoulderIn","Core_1","Blind_bearing_1"),("shoulderOut","Core_1","Outer_bearing_1"),
        ("tread","Roller_1","Core_1"),("cap","Spider_1","Axle_cap")]
    checks=[(w,n,pool.submit(_contact,w,n,a,b)) for n,a,b in pairs for w in ("FL","FR")]
    model=json.loads((OUT/"af-model.json").read_bytes())
    geometry={}
    normals={}
    binary=bytearray()
    def add(name,shape,flat=False):
        # Finer tessellation on the small bearing, core and screw surfaces.
        tight=any(k in name for k in ("bearing","Core","Wheel_pin","Roller"))
        # Repeated balls and keyed surfaces need fewer subdivisions in the
        # full wheel. Preserve the finer section meshes at inspection zoom.
        detail=.11 if not flat and ("bearing" in name or "Core" in name or "Roller" in name) else .065
        points,faces=shape.tessellate(.001 if tight else .005,detail if tight else .11)
        v=np.array([p.toTuple() for p in points])
        t=np.array(faces,dtype=int)
        if not flat and name.endswith(('/Rim_1','/Hub_1')):
            directions=np.asarray(list(surface_normals(shape)))
            assert directions.shape==v.shape and np.isfinite(directions).all()
            normals[name]=len(binary)
            binary.extend(np.rint(directions*32767).astype('<i2').tobytes())
        surface=t.size
        if flat:
            coplanar=np.max(abs(v[t,2]),axis=1)<1e-5
            t=np.concatenate((t[~coplanar],t[coplanar]))
            surface=3*int(sum(~coplanar))
        low=v.min(axis=0)
        step=np.maximum(np.ptp(v,axis=0),1e-5)/65535
        q=np.rint((v-low)/step).astype("<u2")
        assert np.max(abs(low+q*step-v))<.00062,name
        binary.extend(bytes((-len(binary))%4))
        offset=len(binary)
        binary.extend(q.tobytes())
        binary.extend(bytes((-len(binary))%4))
        ix=len(binary)
        binary.extend(t.astype("<u4" if len(v)>=65536 else "<u2").tobytes())
        geometry[name]=[len(v),t.size,low.tolist(),step.tolist(),offset,ix,surface]

    report={}
    for w,opposite in (("FL","RR"),("FR","RL")):
        d=source[w]
        hand=HANDS[w]
        assert d.keys()==source[opposite].keys()
        for n,s in d.items():
            # At the diagonally opposite corner the roller index counts
            # the other way around the local Z axis. Bolt indices agree.
            peer=n
            if n.startswith(("Wheel_pin","Core_","Roller_","Outer_","Blind_")):
                prefix,num=n.rsplit("_",1)
                peer=prefix+"_"+str((1-int(num))%9+1)
            other=source[opposite][peer]
            np.testing.assert_allclose(coded(s),coded(other),atol=1e-5)
            assert abs(s.Volume(1e-7)-other.Volume(1e-7))<.001
            if n.startswith(("Wheel_","Core_","Roller_","Outer_","Blind_")) and not n.endswith("_1"):
                # Instances use the same screw datum or the roller index.
                kind,num=n.rsplit("_",1)
                initial=d[kind+"_1"]
                angle=(int(num)-1)*(-72 if kind=="Wheel_screw" else -40*hand)
                if kind=="Wheel_screw":
                    # Cross recesses have a common clock angle.
                    p=initial.translate((13.6*np.sin(np.radians(-angle)),13.6*(np.cos(np.radians(angle))-1),0))
                else:p=initial.rotate(ORIGIN,Z,angle)
                np.testing.assert_allclose(coded(p),coded(s),atol=.00005)
                assert abs(p.Volume()-s.Volume())<.001
                continue
            add(w+"/"+n,s)
        print(w,"assembled",len(binary),flush=True)
        for mode,keys in [
          ("keys",["Core_1","Roller_1","Wheel_pin_1"]),
          ("roller",["Hub_1","Rim_1","Roller_1","Core_1","Blind_bearing_1","Outer_bearing_1","Wheel_pin_1"]),
          ("axle",["Hub_1","Rim_1","Spider_1","Wheel_screw_1",*[n for n in d if n.startswith("Axle_")]])]:
            for n in keys:
                print(mode,n,flush=True)
                key=w+"/"+mode+"/"+n
                if "bearing" in n:
                    # Subdivide the installed purchased assembly for section
                    # colours. Do not rely on STEP's solid enumeration order.
                    solids=sorted(d[n].Solids(),key=lambda s:s.Volume())
                    assert len(solids)==11
                    for role,group in (("balls",solids[:6]),("shields",solids[6:8]),
                                       ("cage",solids[8:9]),("rings",solids[9:])):
                        cut=section(mode,cq.Compound.makeCompound(group),hand)
                        add(key+"_"+role,cut,True)
                else:add(key,section(mode,d[n],hand),True)
    for w,name,job in checks:
        report.setdefault(w,{})[name]=job.result()
    for hexagonal,tool in [(False,"cross"),(True,"hex")]:
        for i,p in enumerate(driver(hexagonal,BIT)):add(tool+str(i),p.val())
    info=dict(model=model["sha256"],step=json.loads((OUT/"af-installed.json").read_bytes())["step"],
              sha256=sha256(binary).hexdigest(),geometry=geometry,normals=normals,checks=report,tools=equipment())
    (FAB/"wheels.bin").write_bytes(binary)
    (OUT/"compact-wheels.json").write_text(json.dumps(info,separators=(",",":"))+"\n",encoding="utf-8")
    print(len(binary),len(geometry),flush=True)


if __name__=="__main__":build()
