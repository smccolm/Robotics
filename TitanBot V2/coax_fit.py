"""AQ · Clearance of the B12 cable from the compact deck, installed hardware and adjacent leads."""
import json
import numpy as np
from scipy.spatial import cKDTree
from compact_fit import surface
from compact_wires import smooth
from deck import OUT, FAB, table, save
import coax


class Screen:
    def __init__(self):
        self.items=[]
        self.leads=[]
        for w in json.loads((OUT/"af-wires.json").read_bytes()):
            if w["name"]=="RF":continue
            p=np.array(w["points"])
            if p[:,0].min()>-15 or p[:,2].max()<43:continue
            self.leads.append((w["name"],cKDTree(p),float(w["r"])))
        self.buf=(FAB/"compact.bin").read_bytes()
        for row in json.loads((OUT/"af-model.json").read_bytes())["parts"]:
            n,g,c,nv,nt,lo,step,off,idx=row
            low=np.array(lo)
            high=low+65535*np.array(step)
            if low[0]>-15 or high[2]<43 or low[2]>95:continue
            self.items.append((n,low,high,row))
        self.data={}

    def test(self,path,cut,step_mm=.14,lift=0.):
        pts,r=smooth(path,cut)
        pts=coax.jacket(path,pts)
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        q=np.linspace(0,s[-1],int(s[-1]/step_mm)+2)
        p=np.stack([np.interp(q,s,k) for k in pts.T],axis=1)
        p[:,2]+=lift
        # A fixed 3 mm search hides the nearest surface after a large lift.
        # The initial limit grows by the full displacement. Reject any
        # sample without a hit inside that limit. Verify the coarse
        # prefilter encloses every point and its complete search radius.
        bound=2.+lift
        extent=bound+coax.RADIUS
        assert p[:,0].max()+extent<-15
        assert p[:,2].min()-extent>43 and p[:,2].max()+extent<95
        scores=[]
        for n,k,r2 in self.leads:
            # The two short looms are unplugged and supported with the roof.
            if lift and n.startswith(("FAN","BLE")):continue
            d=k.query(p)[0]
            i=d.argmin()
            scores.append((float(d[i])-r2-coax.RADIUS,n,*p[i]))
        for n,low,high,row in self.items:
            if lift and row[1]=="roof":continue
            if n in ("AQ_ferrule","AQ_crimp","AQ_plug"):continue
            margin=coax.RADIUS+bound
            mask=((p+margin>=low)&(p-margin<=high)).all(axis=1)
            if not mask.any():continue
            if n not in self.data:
                _,_,_,nv,nt,_,step,off,idx=row
                v=np.frombuffer(self.buf,"<u2",3*nv,off).reshape(-1,3)*step+low
                f=np.frombuffer(self.buf,"<u2" if nv<65536 else "<u4",nt,idx)
                self.data[n]=surface(v,f)
            x=p[mask]
            dist=self.data[n]
            d=np.array([dist.EvaluateFunction(a) for a in x])-coax.RADIUS
            i=d.argmin()
            scores.append((float(d[i]),n,*x[i]))
            bound=min(bound,max(0.,d[i]))
        assert min(scores)[0]<2.+lift
        return sorted(scores)

def vertical_sweep(parts,screen):
    """Conservative swept boxes parallel to Z, with exact cutout on the can."""
    import cadquery as cq
    x,y,z=coax.SOCKET
    def check(low,high,ignore):
        low,high=np.array(low),np.array(high)
        box=cq.Solid.makeBox(*(high-low),tuple(low))
        for n,l,h,_ in screen.items:
            if n in ignore or np.any(low>h+.01) or np.any(high<l-.01):continue
            assert n in parts,n
            assert box.distance(parts[n])>0,n
        for n,k,r in screen.leads:
            # Cover both the jacket and gaps between adjacent wire samples.
            path=k.data
            margin=r+np.linalg.norm(np.diff(path,axis=0),axis=1).max()/2
            assert np.min(np.linalg.norm(path-np.clip(path,low,high),axis=1))>margin,n
        return box
    # A vertical withdrawal leaves the bore concentric and only reduces
    # engagement. Static socket contact is checked separately below.
    omit={"AQ_plug","AQ_crimp","AQ_socket","AQ_pin"}
    bounds=[parts[n].BoundingBox() for n in ("AQ_plug","AQ_crimp")]
    box=check([min(getattr(b,c+"min") for b in bounds) for c in "xyz"],
              [max(getattr(b,c+"max") for b in bounds)+d for c,d in zip("xyz",(0,0,12))],omit)
    # All five round gauges fit within this box. Handle shield separately.
    check((x-3,y-3,coax.BOARD+1.15),(x+3,y+3,coax.BOARD+27.15),
          omit|{"AQ_shield","AQ_insulator"})
    return round(box.distance(parts["AQ_shield"]),4)


def solid_checks(screen):
    import cadquery as cq
    from itertools import combinations
    from compact_assembly import jacket
    parts={n:p for n,p,_ in coax.parts()}
    w=next(r for r in json.loads((OUT/"af-wires.json").read_bytes()) if r["name"]=="RF")
    parts["lead"]=jacket(w)
    assert all(p.isValid() for p in parts.values())
    for name,count in (("AQ_lands",40),("AQ_toes",40),("AQ_headers",44)):
        assert len(parts[name].Solids())==count
    box_gap=vertical_sweep(parts,screen)
    contacts=[]
    for (a,p),(b,q) in combinations(parts.items(),2):
        gap=p.distance(q)
        if gap<1e-6:
            vol=sum(s.Volume() for s in p.intersect(q).Solids())
            assert vol<1e-6,(a,b,vol)
            contacts.append([a,b])
    for pair in (["AQ_socket","AQ_plug"],["AQ_plug","lead"],["AQ_ferrule","lead"]):
        assert pair in contacts,pair
    # Clear a vertical tool envelope to the plug. This does not establish
    # extractor fit or allowable mating force for a particular cable.
    x,y,z=coax.SOCKET
    access=[]
    for d in (4.,4.5,5.,5.5,6.):
        tool=cq.Solid.makeCylinder(d/2,26.,(x,y,coax.BOARD+1.15))
        can=parts["AQ_shield"]
        v=sum(s.Volume() for s in tool.intersect(can).Solids())
        access.append(dict(diameter=d,gap_mm=round(tool.distance(can),5),clash_mm3=round(v,6)))
    return dict(contacts=contacts,access=access,plug_box_gap=box_gap,jacket_mm=parts["lead"].Volume()/(np.pi*coax.RADIUS**2))


def trial():
    screen=Screen()
    # Same interfaces. The first guess cut through the AG servo regulator.
    start=[coax.SOCKET,(-41.,6.,61.30),(-61.,-11.,64.4),(-92.,24.,64.5),
           (-119.,22.,49.5),(-119.,-6.,49.5),coax.MAST]
    def initial(swing):
        start[2]=(-61.,-swing,64.4)
        return coax.tangents(start,[14.,14.,14.,11.2,11.])
    swing=coax.brentq(lambda v:initial(v)[0]+coax.PLUG/2-150,0,30)
    _,cuts,_=initial(swing)
    first=[dict(against=n,gap_mm=round(d,5),point=np.round(x,4).tolist())
           for d,n,*x in screen.test(start,cuts) if d<0]
    assert first
    print("Original conflicts",first,flush=True)
    fits=[]
    poses=[]
    lift_rows=[]
    for mm in np.arange(145.,155.01,.25):
        p,t,spans,length=coax.route(mm)
        assert abs(length+coax.PLUG/2-mm)<1e-6
        scores=screen.test(p,t)
        d,n,*x=scores[0]
        # Explicit screening allowances for path and fixture displacement,
        # sampled centerlines and tessellation. See the build notes.
        reserve=d-.50-.07-.15-.06
        assert reserve>0
        fits.append([mm,length,spans[0],spans[-1],min(spans),min(coax.RADII),n,d,reserve,*x])
        if mm in (145.,150.,155.):
            for lift in np.arange(0.,12.01,.25):
                hit,part,*point=screen.test(p,t,lift=lift)[0]
                assert hit>0,(mm,lift,part,hit)
                lift_rows.append([mm,lift,part,hit,*point])
        pts,bend=smooth(p,t)
        poses.append(dict(mm=mm,swing=round(p[2][1],3),gap=round(d,4),limit=n,
                          runout=round(spans[0]-coax.CRIMP,3),
                          points=coax.jacket(p,pts).round(5).tolist()))
    table(OUT/"aq-length.csv","cable_mm axis_mm start_mm tail_mm shortest_mm radius_mm against gap_mm reserve_mm x y z".split(),fits)
    table(OUT/"aq-lift.csv","cable_mm lift_mm against gap_mm x y z".split(),lift_rows)
    info=solid_checks(screen)
    lifts=[dict(mm=l,z=h,limit=n,gap=round(g,4)) for l,h,n,g,*_ in lift_rows]
    save("aq-feed.json",dict(**info,initial=first,paths=poses,lifts=lifts,socket=coax.SOCKET,
                             gauge_base=coax.BOARD+1.15,min_lift_mm=min(r[3] for r in lift_rows)))
    print("AQ",len(fits),min(r[7] for r in fits),len(lift_rows),min(r[3] for r in lift_rows),info,flush=True)


if __name__=="__main__":
    trial()
