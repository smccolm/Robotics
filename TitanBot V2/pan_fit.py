"""AM installation and pan motion. Nominal geometry, no cable elasticity model."""
from itertools import combinations
import json
import numpy as np
import cadquery as cq
from scipy.spatial import cKDTree
from compact_fit import surface
from compact_assembly import jacket
from compact_wires import smooth
from design import table,save,OUT
from deck import FAB
from mechanics import oem
from thread import screw
from pan_cad import holder,board,flat_board,AXIS,PUPIL,BOT,SEAT,HEAD
from pan_route import route,length,end,rotation,point,RUN,PIVOT,STRIP,NORMAL,PITCH,mounted,ORIGIN

SHAFT={"Base/M2x4_1","Base/MG90D_spline_3"}
R=.55


def profile(path,step,interval=0.):
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    return interpolate(path,s,interval,s[-1]-interval,int(np.ceil(s[-1]/step))+1)


def interpolate(path,s,a,b,count):
    u=np.linspace(a,b,count)
    return np.stack([np.interp(u,s,k) for k in path.T],axis=1)


def sample(j,angle):
    corners=route(j,angle)
    exact,bend=length(corners)
    path,_=smooth(corners,6.)
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    assert abs(s[-1]-RUN[j])<.01 and abs(exact-RUN[j])<1.e-7
    assert np.linalg.norm(path[-1]-point(end(j),angle))<1.e-6
    # The potted portion and the terminal barrel are checked by booleans.
    p=interpolate(path,s,1.5,s[-1]-1.5,560)
    viewer=interpolate(path,s,0,s[-1]-STRIP,193)
    return p,viewer,bend


def geometry(parts):
    buf=(FAB/"compact.bin").read_bytes()
    surfaces={}
    radius=0.
    for n,g,c,nv,nt,lo,step,off,idx in parts:
        low=np.array(lo)
        high=low+np.array(step)*65535
        moves=n.startswith("AM_") or n in SHAFT
        if moves:
            radius=max(radius,np.linalg.norm(np.maximum(abs(low-PIVOT),abs(high-PIVOT))[:2]))
        elif high[2]>SEAT-.39:
            assert np.linalg.norm(np.clip(PIVOT,low,high)[:2]-PIVOT[:2])>22.,n
        if not moves and ((low>[120,4,126]).any() or (high<[70,-46,50]).any()):continue
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+low
        t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx)
        surfaces[n]=(low,high,moves,surface(v,t))
    assert radius<21
    return surfaces,radius


def clearance(j,p,angle,surfaces):
    local=(p-PIVOT)@rotation(angle)+PIVOT
    gaps=[]
    for n,(low,high,moves,dist) in surfaces.items():
        x=local if moves else p
        own=n in ("AM_relief_"+("V5","GND")[j],"AM_strand_"+("V5","GND")[j])
        active=((x+R+1.5>=low)&(x-R-1.5<=high)).all(axis=1)
        if own:active&=np.linalg.norm(x-end(j),axis=1)>2.5
        if active.any():
            d=min(dist.EvaluateFunction(v) for v in x[active])-R
            gaps.append((d,n))
    return min(gaps)


def save_motion(payload):
    # One line per pose keeps generated trajectory diffs inspectable.
    def encode(obj):return json.dumps(obj,separators=(",",":"),allow_nan=False)
    header=encode({k:v for k,v in payload.items() if k!="frames"})
    data=",\n".join(map(encode,payload["frames"]))
    (OUT/"am-motion.json").write_text(header[:-1]+',"frames":[\n'+data+']}'+"\n",
                                      encoding="utf-8",newline="\n")


def sweep(runs):
    parts=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    surfaces,radius=geometry(parts)
    fixed=[]
    for w in runs:
        if w["group"]=="CAM":continue
        p=profile(np.array(w["points"]),.15)
        assert p[:,2].max()+w["r"]<SEAT-.40
        fixed.append((w["name"],w["r"],cKDTree(p)))
    frames=[]
    rows=[]
    last=None
    for tick in range(-144,145):
        angle=tick/4
        paths,view,bends=zip(*(sample(j,angle) for j in range(2)))
        x,y=paths
        gap=cKDTree(x).query(y)[0].min()-2*R
        d=np.vstack(paths)
        static,wire=min((tree.query(d,distance_upper_bound=8.)[0].min()-R-r,n) for n,r,tree in fixed)
        solid,part=min(clearance(j,p,angle,surfaces) for j,p in enumerate(paths))
        motion=0 if last is None else np.linalg.norm(d-last,axis=1).max()
        last=d
        assert gap>.3 and solid>.15 and static>.15 and min(bends)>=4.,(angle,gap,solid,part,static,wire,bends)
        rows.append((angle,*bends,gap,static,wire,solid,part,motion))
        if tick%4==0:
            frames.append(dict(deg=int(angle),paths=np.array(view).round(5).tolist()))
    table(OUT/"am-sweep.csv","angle_deg bend_5V_mm bend_GND_mm pair_mm static_mm wire surface_mm part step_mm".split(),rows)
    result=dict(angles=len(rows),radius_mm=radius,max_step_mm=max(r[-1] for r in rows),
                bend_mm=min(min(r[1:3]) for r in rows),pair_mm=min(r[3] for r in rows),
                wire_mm=min(r[4] for r in rows),surface_mm=min(r[6] for r in rows))
    # Recreate the WebGL interpolation at all quarter-degree intermediate poses.
    # Interpolated routes differ only slightly from the solved curves.
    error=0.
    for i,(a,b) in enumerate(zip(frames,frames[1:])):
        for t in (.25,.5,.75):
            pred=np.array(a["paths"])*(1-t)+np.array(b["paths"])*t
            truth=np.array([sample(j,a["deg"]+t)[1] for j in range(2)])
            error=max(error,np.linalg.norm(pred-truth,axis=2).max())
    assert error<.005,error
    result["interpolation_mm"]=error
    save_motion(dict(pivot=PIVOT.tolist(),eye=mounted([PUPIL,0,AXIS]).tolist(),
                     forward=NORMAL.tolist(),pitch=PITCH,hfov=62,frames=frames,metrics=result))
    print(result,flush=True)
    return result

def installation(runs):
    """Check the screw before fitting B14 and the potted tails after insertion."""
    objects=dict((n,s) for n,s,c in board())
    carrier=holder()
    def servo(i):
        return oem(1143)[i].rotate((0,0,0),(0,0,1),90).translate((106,0,94.9))
    def meet(a,b):
        return sum(s.Volume() for s in a.intersect(b).Solids())
    m2=screw(4,2).val().translate((106,0,103.7))
    shaft=servo(5)
    # Axisymmetric lower land over the case. Only the hub reaches below the
    # moving plate. The screw and the spline rotate with the head.
    shell_gap=SEAT-max(servo(i).BoundingBox().zmax for i in (0,1,2,4))
    assert shell_gap>.39
    for p in (shaft,m2):
        assert meet(p,carrier)<1.e-5 and carrier.distance(p)<.001
    assert meet(shaft,m2)<1.e-5
    head=cq.Solid.makeCylinder(1.90,55.,(106,0,107.7))
    assert meet(carrier,head)<1.e-5
    # The board blocks an axial tool if installed too early.
    blocked=meet(objects["PCB"],head)
    assert blocked>1.
    screw_gap=min(m2.distance(p) for p in objects.values())
    assert screw_gap>.9
    for w in runs:
        if w["group"]!="CAM":continue
        part=jacket(w)
        for n,p in objects.items():
            if n.endswith(w["net"]):
                assert meet(part,p)<1.e-6,n
                if n.startswith(("relief","strand")):assert part.distance(p)<1.e-6,n
    # Work in board coordinates for insertion, opening both hooks. Every
    # component starts above the seat and sweeps parallel to the inclined
    # grooves. The forward spindle land only reaches z=109.7 in the robot.
    local=(carrier.translate(tuple(-ORIGIN)).rotate((0,0,0),(0,1,0),-PITCH)
           .translate((HEAD,0,BOT)))
    guides=local.intersect(cq.Solid.makeBox(25.,36.,40.795,(94.,-18.,BOT+.001)))
    # Bound the raised base in the moving frame separately. A box around
    # the full sensor would extend into the empty space below the lens.
    objects=dict((n,s) for n,s,c in flat_board())
    # Swept side margin and component envelopes. Include relief and prewired
    # solder transitions. The loose tails are fed from behind before plugging in.
    b=objects["PCB"].BoundingBox()
    pcb=cq.Solid.makeBox(b.xlen,b.ylen,85,(b.xmin,b.ymin,b.zmin))
    edge_gap=guides.distance(pcb)
    extra=[p.BoundingBox() for n,p in objects.items() if n!="PCB"]
    side_gap=float("inf")
    for k in extra:
        stack=cq.Solid.makeBox(k.xlen,k.ylen,85.,(k.xmin,k.ymin,k.zmin))
        side_gap=min(side_gap,guides.distance(stack))
    assert edge_gap>.19 and side_gap>.38,(edge_gap,side_gap)
    info=dict(shell_gap_mm=shell_gap,screw_gap_mm=screw_gap,tool_block_mm3=blocked,
              spline_depth_mm=shaft.BoundingBox().zmax-SEAT,edge_mm=edge_gap,component_mm=side_gap,
              carrier_g=carrier.Volume()*.00115)
    print(info,flush=True)
    return info


if __name__=="__main__":
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    info=installation(runs)
    info.update(sweep(runs))
    save("am-fit.json",info)
