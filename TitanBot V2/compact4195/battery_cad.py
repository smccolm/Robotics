"""Y22. Sealed 3s1pmj1 supplier limit and fitted bay. Millimetres, installed axes."""
from .viewer_release import ROOT, HERE, read
from .service_motion import FRAME_MOUNTS, STATIONS
import numpy as np
import cadquery as cq

REPLACE=("Base/Quick_keeper","Base/End_stop","Base/Retaining_clip","Base/Detent_pin",
         "Bay/Y06_","Bay/Y11_","Bay/Y12_","Bay/Y15_","Bay/Y17_","Bay/Y18_","Bay/Y22_", "Bay/Y13_", "Bay/Y14_", "Bay/Y16_", "PackLeads/W001", "PackLeads/W002")
PAD="#303941"
PACK="Bay/Y22_Factory_pack_1"
FORK_HEADS=tuple((x,y) for x in (-36.8,36.8) for y in (-5.75,5.75))


def lead(i):
    # Assumed exit fixture. Two parallel planes, tangent R8 bends into XT30.
    x,y,end=((-23,-31,6),(-20,-34,11))[i]
    r=8
    h=r/2**.5
    u,v=x+r,end-r
    path=cq.Wire.assembleEdges([
        cq.Edge.makeLine((x,y,25.2),(x,y,28)),
        cq.Edge.makeThreePointArc((x,y,28),(u-h,y,28+h),(u,y,36)),
        cq.Edge.makeLine((u,y,36),(v,y,36)),
        cq.Edge.makeThreePointArc((v,y,36),(v+h,y+r-h,36),(end,y+r,36)),
        cq.Edge.makeLine((end,y+r,36),(end,-19.9,36))])
    return cq.Workplane("XY",origin=(x,y,25.2)).circle(.9).sweep(path).val(),path.Length()


def parts():
    def block(size,center,r):
        return cq.Workplane().box(*size).edges().fillet(r).val().translate(center)
    # Conservatively rectangular wrap with modest rolled corners. No invented internals.
    yield PACK,"#1874bf",block((58,72,21),(0,0,14.7),1.65)
    for i,s in enumerate((-1,1)):
        k=str(i+1)
        yield "Bay/Y13_Side_"+k,PAD,block((.5,54,20),(29.75*s,0,15),.12)
        yield "Bay/Y14_End_"+k,PAD,block((46,1.5,12),(0,37*s,10),.35)
        yield "Bay/Y16_Crown_"+k,PAD,block((3,49,2.5),(27*s,0,26.75),.45)
        jacket,length=lead(i)
        assert length+6<80 and jacket.isValid()
        yield "PackLeads/W00"+k,("#bb3622","#252931")[i],jacket


    yield "Bay/Y11_Hatch_1","#354350",door()
    yield "Bay/Y15_Cushion_1",PAD,block((53,70,4.2),(0,0,2.1),.65)
    yield "Bay/Y12_End_gates_1","#425568",frame()
    nut,lock,screw=fasteners()
    for i,(x,y) in enumerate((*STATIONS,*FRAME_MOUNTS),1):
        yield f"Bay/Y17_Locknut_{i}","#a9b1bc",nut.translate((x,y,0))
        yield f"Bay/Y17_Insert_{i}","#3663a1",lock.translate((x,y,0))
    for i,(x,y) in enumerate(STATIONS,1):
        yield f"Bay/Y18_M3x12_{i}","#acb7c2",screw.translate((x,y,0))
    fixed=socket_screw(8,0)
    for i,(x,y) in enumerate(FRAME_MOUNTS,1):
        yield f"Bay/Y06_M3x8_{i}","#acb7c2",fixed.translate((x,y,0))


def plate(w,h,z,r):
    return cq.Workplane().box(w,h,3).edges("|Z").fillet(r).val().translate((0,0,z))


def drill(body,centers):
    for x,y in centers:
        body=body.cut(cq.Solid.makeCylinder(1.75,10,(x,y,-4)))
    return body.clean()


def portal(keel):
    # Fill the retired pin bores before profiling the two ears.
    for x in (-19,19):
        keel=keel.fuse(cq.Solid.makeCylinder(1.85,3,(x,-40.25,0)))
    for s in (-1,1):
        keel=keel.fuse(plate(49,7,1.5,2).translate((0,s*43,0)))
    aperture=cq.Workplane().box(59.6,74.2,5).edges("|Z").fillet(2).val().translate((0,0,1.5))
    return drill(keel.cut(aperture),FRAME_MOUNTS)


def door():
    # Rounded shoulders extend over the rails, inside the four pillar heads.
    body=plate(85,63,-1.5,6).fuse(plate(59,77,-1.5,4.5)).clean()
    body=cq.Workplane(obj=body).edges("|Z").fillet(3.1).val()
    for x,y in FORK_HEADS:
        body=body.cut(cq.Solid.makeCylinder(2.6,6,(x,y,-4)))
    return drill(body,STATIONS)


def frame():
    # Two padded crossbars and four return webs, all printed with the guides.
    def rounded(x,y,z,w,d,h,r):
        return cq.Workplane().box(w,d,h).edges().fillet(r).val().translate((x,y,z))
    pieces=[]
    for s in (-1,1):
        x=31.1*s
        pieces.extend([rounded(x,0,16.35,2.2,56,26.7,.5),
                       rounded(28.85*s,0,28.85,6.7,56,1.7,.45)])
        for t in (-1,1):
            # The wider boss carries a trapped nut instead of a resin thread.
            pieces.append(rounded(35.625*s,t*22,7,11.25,11,8,.8))
            pieces.extend([rounded(27.45*s,33*t,27.95,3.9,15.5,3.5,.8),
                           rounded(24.5*s,39.75*t,16.35,9.8,4,26.7,.9)])
        bar=rounded(0,42*s,10,49,8.5,14,1)
        # Outside relief between the nut bosses leaves a continuous padded web.
        pieces.append(bar.cut(rounded(0,47*s,11,26,11,20,2)))
    body=pieces[0].fuse(*pieces[1:]).clean()
    for x,y in (*STATIONS,*FRAME_MOUNTS):
        pocket=cq.Workplane().polygon(6,5.8/(.75**.5)).extrude(5.2).val()
        body=body.cut(pocket.translate((x,y,2)),cq.Solid.makeCylinder(1.95,18,(x,y,2)))
    return body.clean()


def fasteners():
    # DIN 985 nominal 5.5 AF, 4 high. Female thread at the major envelope.
    def hexagon(af,h,z):
        return cq.Workplane().polygon(6,af/(.75**.5)).extrude(h).val().translate((0,0,z))
    nut=hexagon(5.5,2.8,3).fuse(cq.Solid.makeCylinder(2.68,1.25,(0,0,5.75)))
    nut=nut.cut(cq.Solid.makeCylinder(1.51,6,(0,0,2)),cq.Solid.makeCylinder(2.18,2,(0,0,6.35)))
    insert=cq.Solid.makeCylinder(2.18,.58,(0,0,6.35)).cut(cq.Solid.makeCylinder(1.51,2,(0,0,6)))
    return nut,insert,socket_screw(12,-3)


def socket_screw(length,seat):
    # M3 x 0.5. Use a major-diameter envelope for thread contact checks.
    head=cq.Workplane().circle(2.75).extrude(3).edges("<Z").fillet(.25).val()
    recess=cq.Workplane().polygon(6,2.5/(.75**.5)).extrude(1.65).val().translate((0,0,-.1))
    head=head.cut(recess).translate((0,0,seat-3))
    return head.fuse(cq.Solid.makeCylinder(1.5,length-.3,(0,0,seat)),
                     cq.Solid.makeCone(1.5,1.2,.3,(0,0,seat+length-.3)))


def original():
    leads=cq.importers.importStep(str(ROOT/"fabrication/series/Leads.step")).solids().vals()
    for n,g,c,nv,size,low,step,*_ in read("af-model")["parts"]:
        if n.startswith("Bay/Y01"):
            shape=cq.importers.importStep(str(HERE/"cad/Y01.step")).val()
        elif n.startswith("PackLeads/X"):
            shape,=[v for v in leads if np.allclose(bounds(v),np.r_[low,np.array(step)*65535],atol=.015)]
        else:continue
        yield n,c,shape


def bounds(shape):
    b=shape.BoundingBox()
    return np.array([b.xmin,b.ymin,b.zmin,b.xlen,b.ylen,b.zlen])


def export_print(shape,path):
    shape.exportStl(str(path),tolerance=.015,angularTolerance=.15)
    # OCCT emits repeated vertices on spherical poles. Drop only zero-area
    # records after the conversion to the STL's single precision.
    data=path.read_bytes()
    records=np.frombuffer(data,dtype=[("n","<3f"),("v","<9f"),("attr","<u2")],offset=84)
    a,b,c=records["v"].reshape(-1,3,3).astype(float).transpose(1,0,2)
    faces=records[np.any(np.cross(b-a,c-a)!=0,axis=1)]
    path.write_bytes(data[:80]+len(faces).to_bytes(4,"little")+faces.tobytes())


def export():
    from . import motor
    from design import finish_step
    base=motor.keel(cq.importers.importStep(str(ROOT/"fabrication/series/Y01.step")).val())
    for key,shape in (("Y01",portal(base)),("Y11",door()),("Y12",frame())):
        print(key,bounds(shape),shape.Volume(),flush=True)
        assert shape.isValid() and len(shape.Solids())==1,key
        step=HERE/"cad"/(key+".step")
        cq.exporters.export(shape,str(step))
        finish_step(step)
        assert cq.importers.importStep(str(step)).val().isValid()
        if key=="Y12":
            export_print(shape,step.with_suffix(".stl"))
    kit=cq.Assembly(name="Y22_MJ1_bay")
    solids=[*original(),*parts()]
    for name,c,s in solids:
        kit.add(s,name=name.replace("/","_"),color=cq.Color(c))
    out=HERE/"Y22.step"
    kit.export(str(out))
    finish_step(out)
    assert len(cq.importers.importStep(str(out)).solids().vals())==len(solids)
    print("Verified",len(solids),"solids in",out)


if __name__=="__main__":
    export()
