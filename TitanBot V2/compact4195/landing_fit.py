"""Production wheel fixtures with the landed wheel substitutions."""
import csv,json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cadquery as cq
import rolling_paths,rolling_register,compact_clearance
from .landing_cad import CAD,OUT,load,HANDS,flip,PROFILES,SEAT,START,PITCH,O,Z,flange
from . import post
from .viewer_release import read
from .check_service import solids,jacket
from .service_motion import classify
from mecanum_cad import inclined

def modified(name):
    return load(name.replace('Rim-Inner-', 'O01-').replace('Rim-Outer-', 'O02-'))

def paths(hand):
    return rolling_paths.check(hand,load,load("L01"),thread_start=post.START,seat=post.SEAT,
        head_radius=post.HEAD,bit_tip=post.BIT,lead=post.LEAD,tip=post.TIP,fault_offset=.03)

def current(name):
    return load("L15" if name=="O04" else name)

def backed(name):
    key=name.replace("Rim-Inner-","O01-").replace("Rim-Outer-","O02-")
    return current("B-"+key if key.startswith(("O01-","O02-")) else key)

def supported(hand,wide=False):
    from .landing_journal import group
    parts=group()
    return rolling_paths.check(hand,backed if wide else current,load("L17"),thread_start=post.START, seat=post.SEAT,
        head_radius=post.HEAD,bit_tip=post.BIT,lead=post.LEAD,tip=post.TIP,fault_offset=.03,
        journal=(parts[1],parts[-2:]))

def mating(hand,side,padded=True):
    inside=side=='inside'
    name=("L04" if inside else "L05") if padded else ("L02" if inside else "L03")
    if padded=="thin":name="L11" if inside else "L12"
    if padded=="rib":name="L31" if inside else "L32"
    if padded=="back":name="L21" if inside else "L22"
    ring=load(name)
    seat=(backed if padded in ("rib","back") else load)(("O01-" if inside else "O02-")+HANDS[hand])
    sign=-1 if inside else 1
    result={}
    # The flange above the threaded portion is axisymmetric. Its closest
    # approach to the other parts occurs at full insertion.
    roller={"O03":load("O03"),"O05":load("O05")}
    if padded in ("rib","thin","back"):
        from .landing_journal import group
        roller.update(zip(("L15","L16","L17a","L17b","L18a","L18b"),group()))
    else:
        roller.update(O04=load("O04"),L01=load("L01").translate((0,0,sign*12.65)))
    for tag,piece in roller.items():
        d=ring.distance(inclined(piece,hand))
        result[tag]=d
        assert d>(1.08 if tag=="O05" else 0)
    if padded:
        pad=load(("L33" if inside else "L34") if padded=="rib" else ("L23" if inside else "L24") if padded=="back" else ("L13" if inside else "L14") if padded=="thin" else ("L06" if inside else "L07"))
        result["band_tread_mm"]=pad.distance(inclined(load("O05"),hand))
        result["band_rim_mm"]=pad.distance(seat)
        result["band_overlap_mm3"]=abs(pad.intersect(ring).Volume())
        result["band_hardware_mm"]=min(pad.distance(inclined(piece,hand))
                                       for tag,piece in roller.items() if tag!="O05")
        assert result["band_hardware_mm"]>0,result
        assert result["band_tread_mm"]>1.08 and result["band_rim_mm"]>0 and result["band_overlap_mm3"]<1e-5,result
    for turns in (5.,4.25,2.5,.125,0.):
        at=ring.rotate(O,Z,sign*360*turns).translate((0,0,sign*turns*PITCH))
        volume=abs(at.intersect(seat).Volume())
        result[str(turns)]=volume
        print(hand,side,turns,volume,flush=True)
        assert volume<1e-5,result
    fault=abs(ring.rotate(O,Z,180).intersect(seat).Volume())
    result["cross_thread_mm3"]=fault
    assert fault>1.
    return result

def spin(padded=False, *, profile=None, exclude=(), scan_from=40, refine=.08):
    # Bound every triangle and cable segment against annuli covering the
    # entire inboard profile at all angles, fillets included.
    parts=read("af-model")["parts"]
    labels={n:k for k,v in classify(parts).items() for n in v}
    boxes=[(16.88,19.68,17.36),(19.2,23.5,18.31),(23,29.81,18.31)]
    if padded:
        boxes=[(16.88,24.69,17.31),(24.69,29.81,18.43)]
    if padded=="rib":
        boxes=[(16.88,21.18,17.31),(21.18,24.69,17.77),(24.69,29.87,18.49)]
    if profile is not None:
        boxes=profile
    results={}
    for station in ("FL","FR","RL","RR"):
        sx,sy=[1 if i in 'FL' else -1 for i in station]
        axis=np.array([sx*60.4,15.1 if sx*sy==1 else 15.2])
        def gap(p,level=0):
            delta=p[:,:,[0,2]]-axis
            direction=delta.mean(axis=1)
            direction/=np.maximum(1.e-9,np.linalg.norm(direction,axis=1))[:,None]
            low=np.einsum('ijk,ik->ij',delta,direction).min(axis=1)
            high=np.linalg.norm(delta,axis=2).max(axis=1)
            z=62-sy*p[:,:,1]
            bounds=np.min([np.hypot(np.maximum(0,np.maximum(i-high,low-o)),
                     np.maximum(0,z.min(axis=1)-face)) for i,o,face in boxes],axis=0)
            # Split loose triangles before reporting a zero lower bound.
            if p.shape[1]==3 and level<6 and bounds.min()<refine:
                chosen=bounds<refine
                a,b,c=p[chosen].transpose(1,0,2)
                u,v,w=(a+b)/2,(b+c)/2,(c+a)/2
                sub=np.array([[a,u,w],[b,u,v],[c,v,w],[u,v,w]]).transpose(0,2,1,3)
                return min(bounds[~chosen].min(initial=1.e3),gap(sub.reshape(-1,3,3),level+1))
            return float(bounds.min())
        fixed=[p for p in parts if not labels[p[0]].endswith((".wheel",".retainer"))
               and not any(s in p[0] for s in exclude)
               and max(sy*p[5][1],sy*(p[5][1]+65535*p[6][1]))>scan_from]
        hardware={name:gap(v[f]) for name,v,f in solids(fixed)}
        wires={}
        for w in read("af-wires"):
            v=jacket(w)
            a,b=v[:-1],v[1:]
            # Subdivide long straight lines to tighten the convex bounds.
            t=np.linspace(0,1,17)
            lines=a[:,None,:]+(b-a)[:,None,:]*t[None,:,None]
            lines=np.stack([lines[:,:-1],lines[:,1:]],axis=2).reshape(-1,2,3)
            wires[w['name']]=gap(lines)-w['r']
        results[station]={k:[min(d,key=d.get),min(d.values())] for k,d in (("hardware",hardware),("wire",wires))}
    print(results,flush=True)
    return results

def main(thin=False):
    wide=thin=="back"
    dest=OUT/("backed" if wide else "supported" if thin else ".")
    dest.mkdir(exist_ok=True)
    with ProcessPoolExecutor(7) as pool:
        tests={name:[pool.submit(f,h,*args) for h in HANDS] for name,f,args in
               (("paths",supported if thin else paths,(wide,) if thin else ()),("register",rolling_register.check,(backed if wide else load,)))}
        trials={f'{h}-{side}':pool.submit(mating,h,side,"back" if wide else "thin" if thin else True) for h in HANDS for side in PROFILES}
        tests["clearance"]=[pool.submit(compact_clearance.measure,(h,s),backed if wide else modified)
                           for h in HANDS for s in ("Inner","Outer")]
        results={"spin":spin(True)}
        for key,jobs in tests.items():
            rows=[row for job in jobs for row in job.result()]
            header={"paths":"hand operation obstacle method gap_mm overlap_mm3 fault pass",
                    "register":"hand operation station pose common_mm3 required_mm3 fault pass",
                    "clearance":"rim roller shift_mm gap_mm lower_bound_mm x_mm y_mm z_mm"}[key]
            with (dest/(key+".csv")).open("w",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([header.split(),*rows])
            if key!="clearance":
                assert all(r[-1] for r in rows),[r for r in rows if not r[-1]]
                results[key]=[len(rows),sum(r[-2] for r in rows)]
            else:
                results[key]=[len(rows),min(r[4] for r in rows)]
        results["mating"]={k:job.result() for k,job in trials.items()}
        (dest/"fit.json").write_text(json.dumps(results,indent=2)+"\n")
        assert min(gap for corner in results['spin'].values() for _,gap in corner.values())>0

if __name__=="__main__":
    import sys
    if "--rib" in sys.argv:
        with ProcessPoolExecutor(4) as pool:
            jobs={f'{h}-{s}':pool.submit(mating,h,s,"rib") for h in HANDS for s in PROFILES}
            result=dict(spin=spin("rib"),mating={k:v.result() for k,v in jobs.items()})
        (OUT/"rib-fit.json").write_text(json.dumps(result,indent=2)+"\n")
        assert min(d for c in result["spin"].values() for _,d in c.values())>0
        sys.exit()
    main("back" if "--back" in sys.argv else "--thin" in sys.argv)
