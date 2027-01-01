"""Analyse and publish the same piecewise-linear motions used by the web studio."""
import ctypes as ct
import json
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from .viewer_release import ROOT, HERE, FAB, read, digest, keyset
from .service_motion import classify, sequence, anchors
from .flex import bake, jacket, length

def substrate(info,board,buf):
    # Extrude the drilled dielectric profile to finished thickness (includes mask).
    layer = next(x for x in board["layers"] if x["type"]=="Dielectric")
    part = info["meshes"][layer["parts"][0][0]]
    n,i,off = (part[k] for k in ("points","indices","offset"))
    xy = np.frombuffer(buf,"<f4",n*2,off).reshape(-1,2)
    z = board.get("thickness",1.60)/2
    cap = np.frombuffer(buf,"<i4",i,off+8*n).reshape(-1,3)
    rings = np.frombuffer(buf,"<i4",part["rings"],off+8*n+i*4)
    a = np.arange(n)
    b = a+1
    ends = np.cumsum(abs(rings))
    b[ends-1] = ends-abs(rings)
    v = np.vstack([np.c_[xy,np.full(n,h)] for h in (-z,z)])
    return v,np.vstack([cap[:,::-1],cap+n,np.c_[a,b,b+n],np.c_[a,b+n,a+n]])

def solids(parts):
    display,cards,deck,wheels = map(read,("compact-display","compact-cards","compact-pcb","compact-wheels"))
    buffers = {k:(FAB/(k+".bin")).read_bytes() for k in ("compact","cards","pcb","wheels")}
    for name,_,_,*shape in parts:
        pose = None
        if name in cards["mounts"]:
            key,pose = cards["mounts"][name]
            v,f = substrate(cards,cards["boards"][key],buffers["cards"])
        elif name=="AF01":
            v,f = substrate(deck,deck,buffers["pcb"])
            v[:,2] += display["deckZ"]
        else:
            buf = buffers["compact"]
            if name in display["instances"]:
                key,pose = display["instances"][name]
                shape = wheels["geometry"][key]
                buf = buffers["wheels"]
            nv,size,lo,step,off,idx = shape[:6]
            assert nv and size,name
            v = np.frombuffer(buf,"<u2",nv*3,off).reshape(-1,3)*step+lo
            f = np.frombuffer(buf,"<u2" if nv<65536 else "<u4",size,idx).reshape(-1,3)
        if pose:
            M = np.reshape(pose,(3,4))
            v = v@M[:,:3].T+M[:,3]
        yield name, np.ascontiguousarray(v,float), np.ascontiguousarray(f,np.int32)

def kernel(parts):
    lib = ROOT/".cache"/("service_check.dll" if sys.platform=="win32" else "service_check.so")
    if lib.stat().st_mtime < (HERE/"service_check.cpp").stat().st_mtime:
        raise ValueError("Rebuild the geometry library")
    dll = ct.CDLL(str(lib))
    real = np.ctypeslib.ndpointer(np.float64,flags="C_CONTIGUOUS")
    ints = np.ctypeslib.ndpointer(np.int32,flags="C_CONTIGUOUS")
    dll.add_mesh.argtypes = [real,ints,ct.c_int]
    dll.rigid.argtypes = [real,real,real]
    dll.gaps.argtypes = [real,ct.c_int,real,ints,real,ints,ct.c_double,real]
    dll.correct.argtypes=[real,real,ct.c_int,real,real]
    dll.clear_meshes()
    triangles = 0
    for _,v,f in solids(parts):
        dll.add_mesh(v,f,len(f))
        triangles += len(f)
    print(triangles,"triangles",flush=True)
    return dll,triangles

def trim(p,d=1.5):
    # Exclude the crimp/strip at both ends, including partial segments.
    s = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    a,b = np.searchsorted(s,[d,s[-1]-d])
    ends = np.stack([np.interp([d,s[-1]-d],s,x) for x in p.T],axis=1)
    return np.vstack((ends[0],p[a:b],ends[1]))

def radius(p):
    u,v = np.diff(p,axis=0)[:-1],np.diff(p,axis=0)[1:]
    norm = lambda a:np.linalg.norm(a,axis=1)
    area = norm(np.cross(u,v))
    ok = area>1e-9
    r = (norm(u)*norm(v)*norm(u+v))[ok]/(2*area[ok])
    return r.min(initial=1e4)

def limit(w):
    # Centreline design screens, not material certifications.
    if w["group"]=="RF":
        return 18.
    if w["awg"]=="20":
        return 6.1+w["r"]
    return 6*w["r"]

def at(track,t,data,n):
    i=1
    while track[i][0]<t:
        i+=1
    a,start=track[i-1]
    b,end=track[i]
    f=(t-a)/(b-a)
    return ((1-f)*data[start:start+n*3]+f*data[end:end+n*3]).reshape(n,3)

def is_interface(a,b):
    # Keep the raw crossing in the report. These pairs require inspection
    # of engaged contacts or thread geometry rather than a free-space test.
    # A square header blade slides against two spring tips. Keep these
    # contacts in the report and only pair tips on the very same pole.
    if a.startswith("Post/") and a.endswith("/pin"):
        return b in (a[:-3]+"spring-1",a[:-3]+"spring1")
    if a=="AF08":return b.startswith("Base/Monitor_CB")
    if a.startswith("Terminal_"):return b=="Pin_"+a[9:]
    if a.startswith("Base/M3x8_"):return b.startswith(("Base/Tool_column","Base/ACM_column","Base/Pillar40"))
    if a.startswith("Base/M1.6x5_"):return b=="AF07" or b.startswith(("AG_","Base/R2850"))
    if a.startswith("Base/M3x6_"):return b.startswith("Base/Permit_pillar")
    if a.startswith("Base/M2x8_"):return b.startswith("Base/Fork_support")
    if a.startswith("Base/Monitor_CB2-5_"):return b=="AF08"
    if a=="AV_screw":return b in ("AV_nut","AV_board")
    if a.startswith("PostTop_"):return b.startswith("Post_")
    return "/Wheel_screw_" in a and b == a.replace("/Wheel_screw_", "/Wheel_nut_")

def scan(plan,blob,wires,parts,installed=False,built=None):
    dll,triangles=built or kernel(parts)
    group={n:key for key,names in plan["groups"].items() for n in names}
    bodies=[p[0] for p in parts]
    labels=[w["name"] for w in wires]
    owners=[plan["anchors"][n][0] for n in labels]
    ids=labels+bodies
    N=len(labels)
    radii=np.array([w["r"] for w in wires])
    requirements=np.array([limit(w) for w in wires])
    data=np.frombuffer(blob,"<f4").astype(float)
    paths=[jacket(w) for w in wires]
    lengths=[length(p) for p in paths]
    cut=list(map(trim,paths))
    pos=np.zeros((len(parts),3))
    origin=np.zeros((N,3))
    result=np.empty((max(len(parts)**2//2,N*len(ids)),3))
    records=[]
    count=0
    worst=np.full(N,1e4)
    max_error=np.zeros(N)
    baseline={}
    rows=[]
    for index,step in enumerate([dict(label="Installed",move={},curves={}),*plan["steps"]]):
        label=step["label"]
        move=step["move"]
        D=np.array([move.get(group[n],(0,0,0)) for n in bodies],float)
        U=np.array([move.get(n,(0,0,0)) for n in owners],float)
        affected={i:step["curves"][n] for i,n in enumerate(labels) if n in step["curves"]}
        active=np.any(U,axis=1)
        active[list(affected)] = True
        flags=np.r_[active,np.any(D,axis=1)].astype(np.int32)
        if not index:
            flags[:]=1
        contacts={}
        crossings=dll.rigid(pos,D,result)
        for i,j,t in result[:crossings]:
            contacts["solid",bodies[int(i)],bodies[int(j)]]=(0.,t)
        # Subdivide every linear interpolation interval. Aim for <= 0.5 mm
        # displacement of each vertex, even on a returning service loop.
        knots=sorted({0.,1.,*(t for seq in affected.values() for t,_ in seq)})
        times=[0.]
        if index:
            distance=max(np.linalg.norm(D,axis=1).max(),np.linalg.norm(U,axis=1).max())
            for a,b in zip(knots,knots[1:]):
                travel=distance*(b-a)
                for i,track in affected.items():
                    p0,p1=[at(track,t,data,len(paths[i]))+t*U[i] for t in (a,b)]
                    travel=max(travel,np.linalg.norm(p1-p0,axis=1).max())
                times.extend(np.linspace(a,b,max(2,int(np.ceil(travel/.5)))+1)[1:])
        for t in times:
            for i,track in affected.items():
                paths[i]=at(track,t,data,len(paths[i]))
                cut[i]=trim(paths[i])
            for i in (affected if index else range(N)):
                p=paths[i]
                delta=abs(length(p)-lengths[i])
                max_error[i]=max(max_error[i],delta)
                r=radius(p)
                worst[i]=min(worst[i],r)
                key=("bend",labels[i],"")
                if r<requirements[i] and r<contacts.get(key,(1e4,))[0]:
                    contacts[key]=(r,t)
            sizes=np.array(list(map(len,cut)),np.int32)
            points=np.vstack(cut)+np.repeat(origin+t*U,sizes,axis=0)
            hits=dll.gaps(pos+t*D,N,points,sizes,radii,flags,.75,result)
            for i,j,gap in result[:hits]:
                key=("jacket" if j<N else "obstacle",ids[int(i)],ids[int(j)])
                if gap<contacts.get(key,(1e4,))[0]:
                    contacts[key]=(gap,t)
        pos+=D
        origin+=U
        count+=len(times)
        if not index:
            baseline=contacts.copy()
        issues=[]
        for (kind,a,b),(gap,t) in sorted(contacts.items()):
            if kind not in ("bend","solid") and gap>=.75:
                continue
            required=requirements[labels.index(a)] if kind=="bend" else .25
            stat="crossing" if kind=="solid" else "tight" if kind=="bend" else (
                "overlap" if gap<-.0001 else "close" if gap<required else "review")
            if kind=="solid" and is_interface(a,b):stat="interface"
            initial=baseline.get((kind,a,b))
            if index and initial and gap>=initial[0]-.0001:
                continue
            rows.append([index,round(t,6),kind,a,b,round(gap,5),stat])
            issues.append(len(rows)-1)
        records.append(dict(label=label,frames=len(times),issues=issues))
        print(index,label,len(times),len(issues),"flags",crossings,"crossings",flush=True)
        if installed:break
    return dict(triangles=triangles,frames=count,stages=records,findings=rows,
                fields=["step","travel_fraction","type","first","second","mm","status"],
                bends={k:[round(v,4),round(l,4)] for k,v,l in zip(labels,worst,requirements)},
                maxLengthError=round(max_error.max(),6),segments=N)

def inputs():
    return keyset({FAB/name for name in ("af-model.json","af-wires.json","compact-display.json","connections.json")} |
                  {HERE/name for name in ("service_motion.py","flex.py","check_service.py","service_check.cpp","wheel_clearance.py")})

def main():
    parts=read("af-model")["parts"]
    wires=read("af-wires")
    groups=classify(parts)
    plan=dict(groups=groups,steps=sequence(groups),anchors={w["name"]:anchors(w) for w in wires})
    built=kernel(parts)
    installed="--installed" in sys.argv
    blob=b"" if installed else bake(plan["steps"],wires,plan["anchors"],(built[0],groups,parts))
    report=scan(plan,blob,wires,parts,installed,built)
    if not installed:
        from .wheel_clearance import sweep
        report["wheelBounds"]=sweep(plan,blob,wires,parts)
    summary=json.dumps(report,separators=(",",":"),ensure_ascii=True)+"\n"
    (ROOT/".cache"/"service.json").write_text(summary,encoding="utf8")
    if "--installed" in sys.argv or "--trial" in sys.argv:return
    (FAB/"service.bin").write_bytes(blob)
    plan.update(digest=digest(FAB/"service.bin"),inputs=inputs(),report=report)
    (FAB/"service.json").write_text(json.dumps(plan,separators=(",",":"),ensure_ascii=True)+"\n",encoding="utf8",newline="\n")

if __name__=="__main__":
    main()
