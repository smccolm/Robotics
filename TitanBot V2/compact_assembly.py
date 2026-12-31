"""Export the fitted compact STEP in the same reference as the AF viewer."""
from collections import Counter
import cadquery as cq
import json,zipfile,sys
from hashlib import sha256
from compact_source import assembly,ROOT,OUT,FAB,np
from compact_model import placement
from compact_wires import fillets
from design import finish_step,save

STEP=ROOT/".cache/TitanBot-AF.step"
ZIP=FAB/"TitanBot-AF.zip"


def jacket(w):
    edges=[]
    for a,b,center,theta in fillets(w["control"],w["trim"]):
        if theta:
            direction=a+b-2*center
            mid=center+direction*np.linalg.norm(a-center)/np.linalg.norm(direction)
            edges.append(cq.Edge.makeThreePointArc(cq.Vector(*a),cq.Vector(*mid),cq.Vector(*b)))
        else:
            edges.append(cq.Edge.makeLine(cq.Vector(*a),cq.Vector(*b)))
    trim=0.
    if "jacket" in w:
        head,tail=(cq.Vector(*w["jacket"][i]) for i in (0,-1))
        a,b=w["end_trims"]
        assert abs((head-edges[0].startPoint()).Length-a)<1e-5 and edges[0].Length()>a
        assert abs((tail-edges[-1].endPoint()).Length-b)<1e-5 and edges[-1].Length()>b
        edges[0]=cq.Edge.makeLine(head,edges[0].endPoint())
        edges[-1]=cq.Edge.makeLine(edges[-1].startPoint(),tail)
        trim=a+b
    if "outer" in w:
        seat=cq.Vector(*w["outer"][-1])
        trim=(seat-edges[-1].endPoint()).Length
        assert abs(trim-w.get("strip_mm",6.6))<1e-5 and edges[-1].Length()>trim
        edges[-1]=cq.Edge.makeLine(edges[-1].startPoint(),seat)
    path=cq.Wire.assembleEdges(edges)
    start=edges[0]
    wire=cq.Wire.makeCircle(w["r"],start.startPoint(),start.tangentAt(0))
    part=cq.Solid.sweep(wire,[],path,makeSolid=True,isFrenet=False)
    assert part.isValid() and len(part.Solids())==1,w["name"]
    assert abs(part.Volume()/(np.pi*w["r"]**2)+trim-w["mm"])<.2,w["name"]
    return part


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
    for group in groups.values():robot.add(group)
    robot.add(cq.Assembly.load(str(FAB/"Deck.step")),name="Deck")
    robot.add(cq.Assembly.load(str(FAB/"AK01.step")),name="Bypass")
    robot.add(cq.Assembly.load(str(FAB/"AM02.step")),name="PanHead")
    leads=cq.Assembly(name="Leads")
    for w in json.loads((OUT/"af-wires.json").read_bytes()):
        print("Wire",w["name"],flush=True)
        body=jacket(w)
        leads.add(body,name=w["name"],color=cq.Color(w["color"]))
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
        expected.remove(n.removeprefix("Deck/").removeprefix("Bypass/").removeprefix("PanHead/"))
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
