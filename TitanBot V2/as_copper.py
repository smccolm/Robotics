"""Cross-check AF01 manufacturing exports against electrical and connector models."""
import json,math,re
from itertools import product
from deck import layout,OUT,ROOT,PADS,table
from xh import XH,ports
from compact_power import case
from ag_profile import SERVO,LOGIC
from ag_power import HEAD

CAM=ROOT/"exports/cam/Deck"


def release():
    job=json.loads((CAM/"Deck-job.gbrjob").read_bytes())
    spec=job["GeneralSpecs"]
    assert spec["LayerNumber"]==4 and spec["BoardThickness"]==1.6
    stack=job["MaterialStackup"]
    assert abs(sum(r.get("Thickness",0) for r in stack)-1.6)<1.e-6
    layers={p["Name"]:p["Thickness"] for p in stack if p["Type"]=="Copper"}
    assert layers=={"F.Cu":.07,"In1.Cu":.035,"In2.Cu":.035,"B.Cu":.07}
    assert layers==json.loads((OUT/"af-plane.json").read_bytes())["copper_mm"]
    files=job["FilesAttributes"]
    assert len(files)==9
    for rec in files:
        assert (CAM/rec["Path"]).is_file()
    tools,drills={},{}
    for line in (CAM/"Deck.drl").read_text().splitlines():
        if m:=re.fullmatch(r"T(\d+)C([.0-9]+)",line):tools[m[1]]=float(m[2])
        if m:=re.fullmatch(r"T(\d+)",line):tool=m[1]
        if m:=re.fullmatch(r"X([.0-9-]+)Y([.0-9-]+)",line):
            drills[round(float(m[1])-180,4),round(float(m[2])+115,4)]=tools[tool]
    layout()
    checks=[]
    for ref in XH:
        for i,xy in enumerate(ports(ref),1):
            key=ref+"."+str(i)
            dia=drills[xy]
            assert dia==PADS[key][4] and dia>math.hypot(.64,.64)
            # Symmetric square, concentric hole. No plating, pin corner
            # rounding, stamping tolerance or misregistration inferred.
            slack=(dia-math.sqrt(2)*.64)/2
            checks.append([key,*xy,dia,round(slack,6),round(slack-.025,6)])
    table(OUT/"as-drills.csv","pin x y drill_mm radial_mm minus_50um_radial_mm".split(),checks)


def comparison():
    # Same 70 C sheet geometry and load, only the outer copper is changed.
    rows=[]
    for outer,ocv,s,l in product((35,70),(10.8,11.4,12.6),SERVO,LOGIC):
        rows.append([outer,*case(ocv,s,l,outer=outer/70)])
    table(OUT/"as-copper.csv",["outer_um",*HEAD],rows)
    for t in (35,70):
        cases=[r for r in rows if r[0]==t and r[1]==11.4]
        print(t,len(cases),min(r[4] for r in cases),min(r[5] for r in cases),max(r[7] for r in cases))


if __name__=="__main__":
    release()
    comparison()
