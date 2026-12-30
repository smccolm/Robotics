"""Complete AE example including guard, selected AD drive and current harness."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import zipfile
import numpy as np
import cadquery as cq
from design import ROOT,OUT,table,save,finish_step
from saddle import Level,ORDER,SIGNS
from saddle_cad import pads
from loop_fit import revision,continuity
from bleed_bias import form,stripped
from wire_grid import sample

FAB=ROOT/"fabrication"
DEST=FAB/"current"
TEMP=ROOT/".cache"/"TitanBot-AE.step"
FIT=Level(-2)
OMIT=("TT_tie_","Clamp_pad_","Shim_","Keel_","Pack_2S_","Sled_","Slide_guide_",
      "Foam_","End_cushion_","Permit_PCB_","Permit_loom_","Permit_lead_","Permit_R",
      "Permit_C1_","AHCT00_","PCA","Driver_bond_","TMP102_","Horn_","M2x5_",
      "Finger_","Jaw_grip_","Support_shoe_")
REMOVE={"M3x8_3","M3x8_4","M3x8_7","M3x8_8","Pillar40_2","Pillar40_4"}
SUBS={"W001","W002","W003","W014","W087","W118"}
FILES={"Bay":"series/Series","Permit":"loop/Return","Servo":"edge/Edge","Jaws":"jaw/Jaws",
       "Rear":"guard/Guard","Thermal":"paired/Q01-sensors","PackLeads":"series/Leads",
       "LoopLeads":"loop/ReturnLeads"}

def source(stem):
    print("Loading",stem,flush=True)
    a=cq.Assembly.load(str(FAB/(stem+".step")))
    for shape,path,loc,color in a:
        yield path.split("/")[-1],shape,loc,color


def move(name,loc):
    family=name.rsplit("_",1)[0]
    if family.startswith(("TT_","Axle_")) or family=="Encoder":
        (x,y,_),_=loc.toTuple()
        return ("F" if x>0 else "R")+("L" if y>0 else "R")
    if family[-2:] in ORDER:
        return family[-2:]


def shifted(p,dz):
    xyz=np.array(p,dtype=float)
    f=np.clip((16-np.linalg.norm(xyz-xyz[-1],axis=1))/14,0,1)
    xyz[:,2]+=dz*f*f*(3-2*f)
    return xyz.round(7).tolist()


def layout():
    data=revision()
    continuity(data)
    altered={}
    for w in data["wires"]:
        end=w["end"].split(".")[0]
        if end in ORDER:
            w["points"]=shifted(w["points"],FIT.offsets[ORDER.index(end)])
            data["terminals"][w["end"]]["point"]=w["points"][-1]
            altered[w["name"]]=w
        if w["name"]=="W069":altered["W069"]=w
    assert len(altered)==9
    return data,altered


def swept(points,r):
    for tol,step,frenet in ((.012,0,False),(.025,0,False),(.018,0,True),
                            (.012,.4,False),(.006,.32,False),(.04,0,False),(.004,0,False)):
        p=sample(points,step) if step else points
        try:
            edge=cq.Edge.makeSplineApprox([cq.Vector(*a) for a in p],tol=tol,minDeg=2,maxDeg=6)
            wire=cq.Wire.makeCircle(r,edge.startPoint(),edge.tangentAt(0))
            solid=cq.Solid.sweep(wire,[],cq.Wire.assembleEdges([edge]),makeSolid=True,isFrenet=frenet)
            if solid.isValid() and len(solid.Solids())==1:return solid
        except Exception as err:
            print("Retry sweep",points[0],type(err).__name__,flush=True)
    raise ValueError(points[0])

def resistor_lead(side):
    # The earlier approximate three-point arc lost tangency on a second STEP
    # conversion. Retain both original legs and construct the exact R0.7 bend.
    r=.7/np.sqrt(2)
    path=(cq.Workplane("XY").moveTo(-2.35,side*3.81).lineTo(.75,side*3.81)
          .threePointArc((.75+r,side*(3.11+r)),(1.45,side*3.11)).lineTo(1.45,side*1.7))
    return cq.Workplane("YZ",origin=(-2.35,side*3.81,0)).circle(.225).sweep(path).val()


def build():
    DEST.mkdir(exist_ok=True,parents=True)
    TEMP.parent.mkdir(exist_ok=True,parents=True)
    robot=cq.Assembly(name="TitanBot_AE")
    groups={}
    detail={}
    def add(group,n,s,loc=None,col=None,origin="generated"):
        if group not in groups:groups[group]=cq.Assembly(name=group)
        pos=loc or cq.Location()
        if isinstance(col,str):col=cq.Color(col)
        groups[group].add(s,name=n,loc=pos,color=col)
        detail[group+"/"+n]=origin
    removed=[]
    for name,shape,loc,col in source("integrated/Titan-V2-O"):
        if name.startswith(OMIT) or name in REMOVE:
            removed.append(name)
            continue
        if name.startswith(("Encoder_100R_lead_","Encoder_20k_lead_")):
            fresh=resistor_lead(1 if int(name.split("_")[-1])%2==0 else -1)
            assert (fresh.Center()-shape.Center()).Length<.0001
            assert abs(fresh.Volume()-shape.Volume())<.0001
            shape=fresh
        wheel=move(name,loc)
        if wheel:
            loc=cq.Location((0,0,FIT.offsets[ORDER.index(wheel)]))*loc
        add(wheel or "Base",name,shape,loc,col,"O")
    for i,w in enumerate(ORDER):
        code=FIT.code*SIGNS[i]
        position=cq.Location((0,25.5 if w[1]=="L" else -25.5,0),(0,0,1),180 if i>=2 else 0)
        for k,c in ((1,"#466884"),(2,"#acb8bc")):
            name=f"AD0{k}-G{code+4}"
            shape=cq.importers.importStep(str(FAB/"saddle"/(name+".step"))).val()
            add(w,name,shape,position,c,"AD")
        for j,p in enumerate(pads(code)):
            add(w,"AD03_"+str(j+1),p.val(),position,"#282e38","AD")
    for group,stem in FILES.items():
        for name,shape,loc,color in source(stem):
            if group=="Jaws":
                color=("#ea9430" if name.startswith(("AB01","AB02")) else
                       "#22252a" if name.startswith("D") else "#a2abb5")
            add(group,name,shape,loc,color,stem)
    data,changed=layout()
    for name,shape,loc,col in source("harness/Harness-K"):
        k=name.split("_")[0]
        if k=="J":
            if int(name.split("_")[1]) in (0,1,2,3,4,5,10):continue
        elif k in SUBS or k in changed:continue
        # These two jackets lose end caps on a second STEP conversion.
        # Sweep the original routed centrelines directly into this export.
        if name in ("RF_RF","W083_GND"):
            w=next(w for w in data["wires"] if w["name"]==k)
            points=w["points"] if k=="RF" else w["points"][1:-1]
            add("Harness",name,swept(points,w["width"]),col=col,origin="K path")
        else:
            add("Harness",name,shape,loc,col,"K")
    lead,config=form(data)
    for i,s in enumerate(lead):
        add("Harness","B31_OE_"+str(i),s,col="#356791" if i==0 else "#bcc4cb")
    for k,w in changed.items():
        print("Forming",k,flush=True)
        p=w["points"]
        for j,(a,b) in enumerate((p[:2],p[-2:])):
            v=cq.Vector(*b)-cq.Vector(*a)
            metal=(stripped(w)[0] if k=="W069" and j==0 else
                   cq.Solid.makeCylinder(w["core"],v.Length,a,v))
            add("Harness",k+"_tail_"+str(j+1),metal,col="#b9c4cc")
        start=config["strip_index"] if k=="W069" else 1
        add("Harness",k+"_"+w["net"],swept(p[start:-1],w["width"]),col=w["color"])
    for g in groups.values():robot.add(g)
    print("Assembled",len(detail),{k:len(g.children) for k,g in groups.items()},flush=True)
    assert len(detail)==sum(len(g.children) for g in groups.values())
    table(DEST/"superseded.csv",["O_name"],[[r] for r in removed])
    robot.export(str(TEMP))
    print("STEP",TEMP.stat().st_size,flush=True)
    finish_step(TEMP)
    table(DEST/"instances.csv",["path","source"],sorted(detail.items()))

def check_guard_contacts(placed):
    """Verify mating parts across the exported subassembly boundaries."""
    guard=placed["Rear/AE01_guard_1"]
    seats={}
    for key in ("Base/Bridge_1","Bay/Y01_Keel_1"):
        deck=placed[key]
        gap=guard.distance(deck)
        overlap=sum(s.Volume() for s in guard.intersect(deck).Solids())
        assert gap<1e-6 and overlap<1e-6,(key,gap,overlap)
        seats[key]={"gap_mm":gap,"overlap_mm3":overlap}
    joints={}
    for wire in ("W004","W005","W007","W009","W087","W119"):
        tip=placed[f"Rear/AC05_{wire}_1"]
        ends=sorted((tip.distance(s),k) for k,s in placed.items() if "/"+wire+"_tail_" in k)
        assert len(ends)==2 and ends[0][0]<1e-6 and ends[1][0]>1,(wire,ends)
        joints[wire]={"tail":ends[0][1],"gap_mm":ends[0][0]}
    return {"seats":seats,"switch_tails":joints}


def package():
    import csv
    with (DEST/"instances.csv").open() as f:
        expected={r["path"] for r in csv.DictReader(f)}
    actual={}
    placed={}
    loads=Counter()
    valid={}
    assembly=cq.Assembly.load(str(TEMP))
    print("Reimported",len(assembly.objects),flush=True)
    for item,path,location,color in assembly:
        name=path.split("/",1)[1]
        assert name not in actual,name
        # Repeated instances of the same unlocated part need only one BRep check.
        key=item.wrapped
        if key not in valid:
            assert item.isValid(),name
            valid[key]=len(item.Solids())
        assert valid[key]>0,name
        actual[name]=location.toTuple()
        if (name in ("Rear/AE01_guard_1","Base/Bridge_1","Bay/Y01_Keel_1")
                or name.startswith("Rear/AC05_") or "_tail_" in name):
            placed[name]=item.moved(location)
        loads[name.split("/")[0]]+=valid[key]
    assert set(actual)==expected,(len(actual),list(set(actual)^expected)[:6])
    for i,w in enumerate(ORDER):
        x=60.4 if w[0]=="F" else -60.4
        side=1 if w[1]=="L" else -1
        height=15.15+FIT.offsets[i]
        for n,y in (("TT_shaft",25.5),("Encoder",7.4),("TT_housing",25.5)):
            np.testing.assert_allclose(actual[f"{w}/{n}_{4-i}"][0],[x,side*y,height],atol=1e-6)
        assert f"{w}/AD02-G{4+FIT.code*SIGNS[i]}" in actual
        assert sum(k.startswith(w+"/Wheel_pin_") for k in actual)==9
    for j in range(4):
        np.testing.assert_allclose(actual["Rear/AE06_M3x8_"+str(j+1)][0],
                                   [-126,-36 if j<2 else 36,8 if j%2==0 else 38],atol=1e-6)
    contacts=check_guard_contacts(placed)
    # Bind the plain STEP and its portable compressed copy to one review record.
    archive=DEST/"TitanBot-AE.zip"
    info=zipfile.ZipInfo(TEMP.name)
    info.compress_type=zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(archive,"w") as z:z.writestr(info,TEMP.read_bytes())
    with zipfile.ZipFile(archive) as z:
        assert z.read(TEMP.name)==TEMP.read_bytes()
    metadata=dict(items=len(expected),contacts=contacts,solids=sum(loads.values()),groups=dict(loads),
        bytes=TEMP.stat().st_size,zip_bytes=archive.stat().st_size,
        sha256=sha256(TEMP.read_bytes()).hexdigest(),zip_sha256=sha256(archive.read_bytes()).hexdigest(),
        inputs={p:sha256((FAB/(p+".step")).read_bytes()).hexdigest()
               for p in ("integrated/Titan-V2-O","harness/Harness-K",*FILES.values(),
                         *(f"saddle/AD0{k}-G{v}" for v in (2,6) for k in (1,2)))})
    save("ae-installed.json",metadata)
    print(metadata["items"],metadata["solids"],metadata["bytes"],metadata["zip_bytes"],flush=True)

if __name__=="__main__":
    build()
    package()
