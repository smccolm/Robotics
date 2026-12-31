"""Export the fitted compact STEP in the same reference as the AF viewer."""
from collections import Counter
import cadquery as cq
import json,zipfile,sys
from hashlib import sha256
from compact_source import assembly,ROOT,OUT,FAB,np
from compact_model import placement
from compact_ends import jacket,joints
from design import finish_step,save

STEP=ROOT/".cache/TitanBot-AF.step"
ZIP=FAB/"TitanBot-AF.zip"


def build():
    robot=cq.Assembly(name="TitanBot_AF")
    groups={}
    for item,path,loc,col in assembly():
        key=path.split("/",1)[1]
        g,n=key.split("/")
        pose=placement(key)
        if not pose or g in ("Rear","LoopLeads","Harness"):continue
        if g not in groups:groups[g]=cq.Assembly(name=g)
        groups[g].add(item,name=n,loc=cq.Location(pose[1])*loc,color=col)
    from power_entry import replacements
    for name,(body,color) in replacements().items():
        groups["Servo"].add(body,name=name.split("/")[1],color=cq.Color(color))
    for group in groups.values():robot.add(group)
    robot.add(cq.Assembly.load(str(FAB/"Deck.step")),name="Deck")
    robot.add(cq.Assembly.load(str(FAB/"AK01.step")),name="Bypass")
    robot.add(cq.Assembly.load(str(FAB/"AM02.step")),name="PanHead")
    ends=cq.Assembly(name="Terminations")
    leads=cq.Assembly(name="Leads")
    for w in json.loads((OUT/"af-wires.json").read_bytes()):
        print("Wire",w["name"],flush=True)
        body=jacket(w)
        leads.add(body,name=w["name"],color=cq.Color(w["color"]))
        for n,b,color in joints(w):ends.add(b,name=n,color=cq.Color(color))
    robot.add(ends)
    robot.add(leads)
    print("Writing",len(robot.objects),flush=True)
    robot.export(str(STEP))
    finish_step(STEP)


def check():
    expected={item[0] for item in json.loads((OUT/"af-model.json").read_bytes())["parts"]}
    expected.update("Leads/"+w["name"] for w in json.loads((OUT/"af-wires.json").read_bytes()))
    groups=Counter()
    valid={}
    for p,path,loc,c in cq.Assembly.load(str(STEP)):
        n=path.split("/",1)[1]
        expected.remove(n.removeprefix("Deck/").removeprefix("Bypass/").removeprefix("PanHead/").removeprefix("Terminations/"))
        if p.wrapped not in valid:
            assert p.isValid(),n
            valid[p.wrapped]=len(p.Solids())
            assert valid[p.wrapped]>0,n
        groups[n.split("/")[0]]+=1
    assert not expected,list(expected)[:10]
    with zipfile.ZipFile(ZIP,"w") as file:
        file.writestr(zipfile.ZipInfo(STEP.name),STEP.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(ZIP) as file:
        assert file.read(STEP.name)==STEP.read_bytes()
    save("af-installed.json",dict(items=sum(groups.values()),groups=groups,
        step=sha256(STEP.read_bytes()).hexdigest(),zip=sha256(ZIP.read_bytes()).hexdigest()))
    print(groups)

if __name__=="__main__":
    if "--check" not in sys.argv:build()
    check()
