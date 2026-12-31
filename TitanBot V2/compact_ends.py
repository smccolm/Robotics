"""Shared cut planes for AF cable sweeps, installed ends and the viewer (mm)."""
from functools import lru_cache
import cadquery as cq
import numpy as np

TIN="#bdc8d2"
BRASS="#cf9f51"
BOOT="#30383e"
X,Y,Z=np.eye(3)


def allowance(w):
    """Lengths replaced by termination solids along the original curved path."""
    g=w["group"]
    if "jacket" in w:return tuple(w["end_trims"])
    a={"BAT":.85,"Edge":.7,"PAN":.83,"JAW_L":.83,"JAW_R":1.24}.get(g,0.)
    if "outer" in w:return a,w.get("strip_mm",6.6)
    if g=="Edge":
        if w["name"].startswith("AA1."):
            from host_leads import ROOT_CUT,BARE
            return ROOT_CUT,BARE
        return a,{"AA2":0.,"AA3":1.2,"AA4":2.45}[w["name"].split(".")[0]]
    if g=="NTC":return a,.34
    if g=="BAT":return a,0.
    return a,{"FAN":1.2,"BLE":2.1,"PING":1.25,"ENCF":1.13,"ENCR":1.13,
              "PAN":1.05,"JAW_L":1.05,"JAW_R":1.05}.get(g,1.55)


def spans(w):
    from compact_wires import fillets
    path=[]
    for a,b,c,theta in fillets(w["control"],w["trim"]):
        if theta:
            v=a+b-2*c
            mid=c+v*np.linalg.norm(a-c)/np.linalg.norm(v)
            path.append(cq.Edge.makeThreePointArc(*map(tuple,(a,mid,b))))
        else:path.append(cq.Edge.makeLine(tuple(a),tuple(b)))
    def take(distance,front):
        taken=[]
        while distance>1.e-8:
            i=0 if front else -1
            e=path[i]
            length=e.Length()
            if distance>=length-1.e-8:
                taken.append(path.pop(i))
                distance-=length
            else:
                p=e.paramAt((distance if front else length-distance)/length)
                left,right=e.trim(e.paramAt(0.),p),e.trim(p,e.paramAt(1.))
                path[i]=right if front else left
                taken.append(left if front else right)
                break
        return taken if front else taken[::-1]
    a,b=allowance(w)
    return take(a,True),path,take(b,False)


def prepare(w):
    if w["group"]=="RF":return
    a,b=allowance(w)
    _,path,_=spans(w)
    p=np.array(w["points"])
    d=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    center=p[(d>a+.02)&(d<d[-1]-b-.02)]
    w["insulation"]=np.vstack((path[0].startPoint().toTuple(),center,path[-1].endPoint().toTuple())).round(6).tolist()
    w["cutbacks"]=[a,b]


def swept(edges,r):
    first=edges[0]
    section=cq.Wire.makeCircle(r,first.startPoint(),first.tangentAt(0))
    return cq.Solid.sweep(section,[],cq.Wire.assembleEdges(edges),makeSolid=True,isFrenet=False)


def jacket(w):
    _,edges,_=spans(w)
    body=swept(edges,w["r"])
    assert body.isValid() and len(body.Solids())==1,w["name"]
    assert abs(body.Volume()/(np.pi*w["r"]**2)+sum(allowance(w))-w["mm"])<.2,w["name"]
    return body


def cyl(p,d,r,length):
    return cq.Solid.makeCylinder(r,length,tuple(p),tuple(d))


def bulb(p,d,r):
    return cq.Solid.makeSphere(r,tuple(p),tuple(d),0,90)


def flat(body,p,axis):
    # The face of the pad or lug clips the angled end of the conductor.
    return body.intersect(cyl(p,axis,6,7))


def through(core,p,d,r,h,land):
    # Pin continues through the hole. The fillet wets the specified side.
    return core.fuse(cyl(p,d,r,h+.42),bulb(p+h*d,d,land)).clean()


@lru_cache(None)
def scroll():
    import acm
    from mechanics import slab,ring
    return acm.blower(slab,ring).val().translate(acm.FAN)


def ends(w):
    """Return a single connected body for each newly detailed interface.
    Existing XH, camera, RF and servo tap geometry stays in its own assembly.
    """
    n,g=w["name"],w["group"]
    start,end=[np.array(w["control"][i],float) for i in (0,-1)]
    a,_,b=spans(w)
    r={20:.48,22:.36,26:.225,38:.05}.get(w["awg"])
    if n.startswith("AA1."):
        from host_leads import spec
        r=spec(n)[2]
    if g in ("Edge","BAT"):
        d=Z if g=="BAT" else -Z
        yield "A",through(swept(a,r),start,d,r,1.6,.93 if r>.4 else .71),TIN
    elif g in ("PAN","JAW_L","JAW_R"):
        # Terminate on the square tip inside the plug bore.
        contact=flat(swept(a,r).fuse(bulb(start,Z,.41)),start,Z)
        yield "A",contact,BRASS
        boot=flat(swept(a,.54).fuse(bulb(start,Z,.61)),start,Z)
        yield "sleeve",boot.cut(contact),BOOT
    if "outer" in w or g in ("BAT","RF"):return
    if g=="NTC":
        yield "B",through(swept(b,r),end,-Z,r,1.6,.435),TIN
    elif g=="FAN":
        # Three integrally moulded exits follow the actual curved scroll.
        yield "B",cyl(end-.6*X,X,.69,1.8).cut(scroll()),BOOT
    elif g in ("PAN","JAW_L","JAW_R"):
        # Moulded exit of the third, signal lead beside the AK bypass.
        # Flat upper face keeps the boot below the bypass PCB. Broaden
        # the root towards the OEM pigtail so it seats on the moulding.
        stub=swept(b,.47).fuse(cyl(end+.27*Y,X,.49,.42))
        yield "B",flat(flat(stub,end,X),end+.37*Z,-Z),BOOT
    elif g.startswith("ENC"):
        d=X*np.sign(end[0])
        p=end-.005*d
        tip=cyl(end,d,r,2.06)
        yield "B",swept(b,r).fuse(tip,bulb(p,-d,.76)).clean(),TIN
    elif n.startswith("AA1."):
        from host_leads import lap
        yield "B",lap(swept(b,r),end,r),TIN
    elif n.startswith("AA2"):
        from power_entry import strand
        yield "B",strand(end[1]),TIN
    elif n=="AA4.1":
        yield "B",swept(b,r).fuse(cyl(end,-X,.26,1.85),cyl(end-1.35*X,-X,.43,.61)).clean(),TIN
    elif g=="BLE":
        # Top-edge lap joint. The bare strand lies on the module pad.
        p=end-.58*X
        pad=cq.Solid.makeBox(1.45,1.26,.06,tuple(end-1.45*X-.63*Y))
        tip=cyl(end+.28*Z+.33*X,-X,r,1.52)
        yield "B",flat(swept(b,r).fuse(bulb(end,Z,.52),bulb(p,Z,.52),tip,pad),end,Z).clean(),TIN
    else:
        d=Z if g=="Edge" else -X if g=="PING" else Y
        land=.675 if g=="Edge" else .74
        yield "B",flat(swept(b,r).fuse(bulb(end,d,land)),end,d).clean(),TIN


def joints(w):
    for side,body,color in ends(w):
        name="AZ_"+w["name"]+"_"+side
        assert body.isValid() and len(body.Solids())==1,name
        yield name,body,color
