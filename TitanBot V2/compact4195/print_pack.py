"""Verify and package the P60 printable and bought geometry."""
from .print_inspect import *
from .cap_datums import CAP_COLOR
from pathlib import Path

def mesh(path):
    # Check each oriented half-edge has exactly one distinct reverse.
    data=path.read_bytes()
    f=np.frombuffer(data,dtype=[("v","<f4",(4,3)),("tag","<u2")],offset=84)["v"][:,1:,:]
    assert int.from_bytes(data[80:84],"little")==len(f)
    v,i=np.unique(f.reshape(-1,3),axis=0,return_inverse=True)
    i=i.reshape(-1,3).astype(np.int64)
    j=np.roll(i,-1,axis=1)
    edges=np.sort((i*len(v)+j).ravel())
    rev=np.sort((j*len(v)+i).ravel())
    a,b,c=f.transpose(1,0,2).astype(float)
    normals=np.cross(b-a,c-a)
    volume=np.sum(a*normals)/6.
    delta=abs(volume/load(path.stem).Volume(1e-7)-1)
    result=dict(triangles=len(f),volume_mm3=volume,error=delta,
        radius_mm=float(np.hypot(*v[:,:2].T).max()),
        open_edges=int(np.count_nonzero(edges!=rev)),duplicate_edges=int(np.count_nonzero(np.diff(edges)==0)),
        degenerate=int(np.count_nonzero(np.linalg.norm(normals,axis=1)==0)))
    print(path.name,result,flush=True)
    return result

def verify():
    results={p.name:mesh(p) for p in sorted(CAD.glob("*.stl"))}
    (OUT/"mesh.json").write_text(json.dumps(results,indent=2)+"\n")
    assert len(results)==7
    assert all(r["error"]<.002 and not (r["open_edges"] or r["duplicate_edges"] or r["degenerate"])
               for r in results.values())

def layout(hand):
    key=HANDS[hand]
    for tag in ("drive","rim-"+key,"face-"+key):
        yield tag,tag,load(tag)
    yield "magnet","magnet",load("magnet")
    for k,tag in (("screw","screw"),("nut","nut")):
        for n,part in enumerate(bolts(load(k))):
            yield tag+"-"+str(n+1),tag,part
    for k,p in roller_group().items():
        tag=dict(pin="rod",inner="bush",outer="bush").get(k,k)
        for n,part in enumerate(ring(inclined(p,hand))):
            yield k+"-"+str(n+1),tag,part

def export(hand):
    name="P60-"+HANDS[hand]
    build=cq.Assembly(name=name)
    cache=OUT.parents[1]/".cache"/"P60-9042"
    cache.mkdir(exist_ok=True)
    volumes={}
    for key,tag,p in layout(hand):
        color=dict(magnet="gray70",core="lightsteelblue",bush="goldenrod",rod="gray50",screw="gray65",
                   nut="gray60",silicone="gray12",drive="gray34").get(tag,"gray26")
        finish=cq.Color(CAP_COLOR) if tag.startswith("face-") else cq.Color(color)
        build.add(p,name=key,color=finish)
        volumes[tag]=volumes.get(tag,0.)+load(tag).Volume(1.e-7)
        if hand==-1 and not tag.startswith(("face","rim")):
            p.exportStl(str(cache/(key+".stl")),tolerance=.012,angularTolerance=.14,relative=False)
    (OUT/(name+"-volume.json")).write_text(json.dumps(volumes,indent=2)+"\n")
    filename=OUT/(name+".step")
    build.export(str(filename))
    # Count transferred solids, including each pin, bush and fastener.
    loaded=cq.importers.importStep(str(filename))
    n=len(loaded.solids().vals())
    print(name,n,volumes,flush=True)
    assert n==55

if __name__=="__main__":
    if "mesh" in sys.argv:verify()
    else:
        for h in HANDS:export(h)
