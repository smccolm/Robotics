"""Parametric service calculations. Use measured material data before release."""
from math import pi,ceil
import csv,json
import numpy as np
from .print_wheel import OUT,L
from .print_inspect import load
from . import landing as impact
from . import drop

def csvfile(name,rows):
    with (OUT/(name+".csv")).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def cost():
    vol=json.loads((OUT/"P60-FL-RR-volume.json").read_text())
    density={"magnet":7.5,"screw":7.85,"nut":7.85,"silicone":1.25,"rod":7.85,"bush":7.4}
    printed=sum(v for k,v in vol.items() if k not in density)*.00112
    mass=sum(density[k]*vol[k]/1000 for k in density)+printed
    # Planning conversion rates only. Use cart totals when purchasing.
    fx=dict(CAD=1.,USD=1.40,GBP=1.85)
    table=[
        ("Bush 2 x 4 x 3",18,40,"USD",18.62,"uxcell / toolhub68 860258121458","https://www.ebay.com/itm/860258121458"),
        ("Steel axle 2 x 30",9,100,"GBP",11,"Harfington p-1263796","https://www.harfington.com/en-gb/products/p-1263796"),
        ("M2 x 25 button screw",3,25,"CAD",14.16,"Harfington p-1110475","https://www.harfington.com/en-ca/products/p-1110475"),
        ("M2 nut 4 AF",3,100,"CAD",11.27,"Harfington p-1034514","https://www.harfington.com/en-ca/products/p-1034514"),
        ("ABS-like V3.0 Pro g",1.25*printed,1000,"CAD",27.99,"Elegoo Canada","https://ca.elegoo.com/products/elegoo-abs-like-resin-v-3-0-pro"),
        ("Smooth-Sil 960 g",1.25*vol["silicone"]*.00125,1000,"CAD",48.95,"Sculpture Supply Canada 800974","https://sculpturesupply.com/products/smooth-sil-960"),
        ("Epoxy mL allowance",.8,14,"CAD",12.,"LePage / Canadian Tire 067-1407-0","https://www.canadiantire.ca/en/pdp/lepage-5-minute-instant-epoxy-0671407p.html"),
        ("Hub feedback discs N52 1 x 1",32,100,"USD",11.,"JC Magnetics JCN52-DSC1-1","https://www.jc-magnetics.com/Thin-Magnets/1mmx1mm-magnet-disc-N52")]
    rows=[]
    for part,qty,pack,cur,price,source,url in table:
        n=ceil(4*qty/pack)
        rows.append(dict(item=part,per_wheel=round(qty,4),pack_size=pack,currency=cur,
            price_per_pack=price,CAD_conversion=fx[cur],four_wheel_packs=n,
            cost_per_wheel_CAD=round(qty*price*fx[cur]/pack,4),buy_for_four_CAD=round(n*price*fx[cur],3),
            supplier_reference=source,url=url))
    csvfile("shopping",rows)
    result=dict(mass_g=mass,resin_g=printed,silicone_g=vol["silicone"]*.00125,
        cost_CAD=sum(r["cost_per_wheel_CAD"] for r in rows),
        without_discs_CAD=sum(r["cost_per_wheel_CAD"] for r in rows[:-1]),
        cart_CAD=sum(r["buy_for_four_CAD"] for r in rows),
        MR52_cost_for_four_CAD=8*14.25,bush_cost_for_four_CAD=rows[0]["buy_for_four_CAD"])
    print(result,flush=True)
    (OUT/"budget.json").write_text(json.dumps(result,indent=2)+"\n")
    return mass

def edges(x,z,tx,tz):
    # Simulate two latches for a complete magnetic period after settling.
    # Check every state transition including the wrap between pole pairs.
    states=[]
    a=b=0
    for _ in range(2):
        states=[]
        for u,v in zip(x,z):
            if abs(u)>=tx:a=int(u>0)
            if abs(v)>=tz:b=int(v>0)
            state=2*a+b
            if not states or states[-1]!=state:states.append(state)
    if states[-1]==states[0]:states.pop()
    seq=[(0,1,3,2).index(i) for i in states]
    return len(seq)==4 and len({(a-b)%4 for a,b in zip(seq,seq[1:]+seq[:1])})==1 and len(set(seq))==4

def hall():
    # Surface-charge quadrature on magnet faces. Units mm / mT.
    # No ferromagnetic neighbours, brackets, saturation or tolerances
    # except the listed stand-off and radial misregistration.
    t=np.arange(32)*np.pi/16
    polarity=(-1.)**np.arange(32)
    dphi=np.linspace(0,2*pi,16,endpoint=False)
    r=np.sqrt((np.arange(6)+.5)/6)*.5
    a=np.array([8.375*np.cos(t),8.375*np.sin(t)]).T[:,None,None,:]
    q=a+r[None,:,None,None]*np.array([np.cos(dphi),np.sin(dphi)]).T[None,None,:,:]
    points=q.reshape(-1,2)
    weights=np.repeat(polarity,96)*1400*.25/(4*96)
    loc=np.linspace(0,np.pi/8,181)
    radial=np.stack([np.cos(loc),np.sin(loc)],axis=1)
    tangent=np.stack([-np.sin(loc),np.cos(loc)],axis=1)
    rows=[]
    for face_gap in (1.,1.3,1.6,1.9,2.2,2.5):
        for shift in (0.,.35,-.35):
            d=(8.375+shift)*radial[:,None,:]-points
            d2=(d*d).sum(axis=2)
            tx=np.einsum("ijk,ik->ij",d,tangent)
            bx=bz=0
            for sign,z in ((1,face_gap),(-1,face_gap+1)):
                w=weights/(z*z+d2)**1.5
                bx+=sign*(tx*w).sum(axis=1)
                bz+=sign*z*w.sum(axis=1)
            amp=min(bx.max(),-bx.min(),bz.max(),-bz.min())
            rows.append(dict(face_to_die_mm=face_gap,radial_error_mm=shift,
                tangent_peak_mT=abs(bx).max(),axial_peak_mT=abs(bz).max(),min_peak_mT=amp,
                both_cross_2p6mT=int(amp>2.6),
                quadrature=int(all(edges(bx,bz,tx,tz) for tx in (.2,1.4,2.6)
                                    for tz in (.2,1.4,2.6)))))
    csvfile("pickup",rows)
    print("pickup",[(r["face_to_die_mm"],round(r["min_peak_mT"],2)) for r in rows[::3]],flush=True)

def service(mass):
    skin,land=sorted(load("silicone").Faces(),key=lambda f:-f.Area())[:2]
    meridian=max(skin.Edges(),key=lambda e:e.BoundingBox().zlen)
    p=np.array([meridian.positionAt(t).toTuple() for t in np.linspace(0,1,301)])
    p=p[np.argsort(p[:,2])]
    r=np.hypot(*p[:,:2].T)
    core=np.hypot(*land.Vertices()[0].toTuple()[:2])
    assert np.allclose([core,r.max(),p[0,2],p[-1,2]],[3.04,5.2,-L,L])
    profile=p[:,2],r,core
    robot,old=drop.masses()
    weight=(robot+4*(mass-old))*drop.G/4
    print("working weight",weight,flush=True)
    cases=[]
    work=[]
    for phase in np.arange(-20.,20.001,.25):
        depth=np.arange(0,1.805,.002)
        contacts=[impact.roller(phase+a,0,depth,grid=65,tread=1.,profile=profile) for a in (-40,0,40)]
        records=[r for _,r in contacts if r is not None]
        # End the tread-only energy calculation at first 75% compression
        # or the rigid sweep bound, whichever occurs first.
        limit=min(30-28.76,min(g[len(g)//2:].min() for g,*_ in records))
        for E in (3.,6.,9.):
            joules=0.
            for g,k,*_ in records:
                n=len(g)//2
                joules+=.0005*E*np.sum(k[:n]*np.maximum(limit-g[:n],0.)**2)
            work.append(dict(phase_deg=phase,modulus_MPa=E,limit_mm=limit,
                tread_work_J=joules,per_wheel_200mm_J=weight*.2,
                fraction_of_level_impact=joules/(weight*.2)))
            for factor in (1.,2.,4.):
                target=weight*factor
                # Use the true stop term separately from the initial stiffness.
                def force(dx,record):
                    g,k,arm,b,c=record
                    f=k*np.maximum(dx-g,0)
                    f[:len(g)//2]*=E
                    return f
                lo,hi=0.,1.8
                for _ in range(20):
                    mid=(lo+hi)/2
                    if sum(force(mid,z).sum() for z in records)>target:hi=mid
                    else:lo=mid
                assert abs(sum(force(hi,z).sum() for z in records)-target)<.001
                end=moment=thrust=hard=0.
                for z in records:
                    f=force(hi,z)
                    g,k,a,b,c=z
                    fsum=f.sum()
                    hard+=f[len(f)//2:].sum()
                    ends=np.array([f@(11.55-a),f@(11.55+a)])*c/23.1
                    reaction=(ends@[25.65,2.55])/28.2
                    m=max(abs(reaction),abs(fsum*c-reaction))*2.55
                    end=max(end,abs(ends).max())
                    moment=max(moment,m)
                    thrust=max(thrust,fsum*abs(b))
                cases.append(dict(phase_deg=phase,modulus_MPa=E,weight_multiple=factor,
                    load_N=target,drop_mm=hi,hard_stop_N=hard,
                    rigid_floor_gap_mm=30-28.76-hi,bush_N=end,axle_MPa=32*moment/(pi*2**3),
                    pressure_MPa=end/6,thrust_N=thrust))
    csvfile("working-load",cases)
    csvfile("tread-work",work)
    for e in (3.,6.,9.):
        v=[x for x in cases if x["modulus_MPa"]==e and x["weight_multiple"]==1.]
        print(e,max(v,key=lambda r:r["drop_mm"]),max(r["axle_MPa"] for r in v),flush=True)

if __name__=="__main__":
    m=cost()
    hall()
    service(m)
