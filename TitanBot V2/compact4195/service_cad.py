"""4195 service conversion. STEP inputs stay in the Compact reference assembly."""
from boards import ROOT,HERE,put
import json, re, math
import cadquery as cq
from spring_cad import h, RECESS, EXTEND
from compact_wheel import HANDS

out=HERE/"cad"
cache=ROOT/".cache"
corners=("FL","FR","RL","RR")

def refresh():
    from compact_audit import installed
    record,shapes=installed()
    boxes={}
    for k,p in shapes.items():
        b=p.BoundingBox()
        boxes[k]=[round(x,4) for x in (b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)]
        if k.startswith(('AH01-','FL/TT_housing','FL/Axle_sleeve','FL/Axle_long','AF07','AF01','Base/Fork_support','Base/Encoder_board')):
            cq.exporters.export(p,str(cache/(k.replace('/','_')+'.step')))
    put(cache/"lee-box.json",json.dumps(boxes))
    return shapes

def block(x,y,z,w,d,t,r=0):
    a=cq.Workplane("XY").box(w,d,t)
    if r:a=a.edges().fillet(r)
    return a.translate((x,y,z)).val()

def read(n):
    return cq.importers.importStep(str(cache/(n+".step"))).val()

from design import finish_step

def made(name,p,printed=False):
    assert p.isValid() and len(p.Solids())==1,name
    cq.exporters.export(p,str(out/(name+".step")))
    finish_step(out/(name+".step"))
    if printed:p.exportStl(str(out/(name+".stl")),tolerance=.025,angularTolerance=.2)

def coupler():
    # Retain the wheel key/datum. Close the old drawbar passage. The blind
    # double-flat shown is the fit gauge inherited from D061, pending samples.
    start=h.g.FACE
    socket=h.sleeve(RECESS)
    plug=h.tube(1.25,h.D_DEPTH,h.SHOULDER+h.KEY)
    shank=h.tie(EXTEND).translate((0,0,h.SHAFT_IN-start)).intersect(
        cq.Workplane('XY').box(20,20,32).translate((0,0,41)))
    part=socket.union(plug).union(shank).val()
    made("DriveStud",part)
    assert abs(part.BoundingBox().zmax+start-85.2)<.05
    return part

def cooling():
    import ag_cooler as au
    guards=[au.skirt().translate((0,shift,0)) for shift in (0,45)]
    tray=au.old().fuse(*guards).clean()
    made("CoolingTray",tray.translate(tuple(-x for x in au.TRAY)),True)
    a=cq.Assembly()
    a.add(tray,name="Twin tray",color=cq.Color(.85,.32,.08))
    rows=[]
    for label,shift,guard in zip("LS",(0,45),guards):
        # Both socketed carriers sit 0.11 higher than in the AT study.
        sink=au.cooler().translate((0,shift,.11+.075-au.TAPE))
        film=block(au.X,au.Y+shift,au.TOP+.11+.075/2,4,4.5,.075)
        a.add(sink,name=label+" stock sink")
        a.add(film,name=label+" bond")
        joint=au.old().intersect(guard.translate((0,0,.1))).Volume()/.1
        assert joint>35 and tray.distance(sink)>1 and sink.distance(film)<1e-5
        rows.append(dict(rail=label,min_wall_mm=round(tray.distance(sink),4),
                         roof_mm=round(au.old().distance(sink),4),root_mm2=round(joint,3)))
    a.save(str(out/"CoolingPositions.step"))
    finish_step(out/"CoolingPositions.step")
    put(HERE/"checks/cooling.json",json.dumps(rows,indent=2)+"\n")

def retention():
    # Positive Y points outboard. Slide onto the bare edge before fitting the loom.
    # 1.70 throat around 1.60 FR4. Bond the top land to resist lateral creep.
    def rounded(profile,width,r):
        return (cq.Workplane("YZ").polyline(profile).close().extrude(width/2,both=True)
                .edges("|X").fillet(r).edges("not |X").fillet(.12).val())
    shelf=rounded([(-2,0),(-2,3),(14.5,3),(14.5,0),(2.2,0),(2.2,-3.55),
                   (-2,-3.55),(-2,-1.70),(.55,-1.70),(.55,0)],19,.30)
    shelf=shelf.cut(block(0,7.9,1.45,3.6,17,1.65,.28)).clean()
    made("Dock",shelf,True)
    # A side-withdrawn keeper traps the housing even when inverted. Its lower
    # tongue keys into the shelf. Retention force remains a coupon-test item.
    for h in (8.5,13,15.5,18,20.5):
        z=3+h+.15
        clip=rounded([(3,.8),(17,.8),(17,z+1.55),(4.5,z+1.55),(4.5,z),
                      (15.45,z),(15.45,2.1),(3,2.1)],3.2,.40)
        made("Keeper"+str(int(10*h)),clip,True)

def accessories():
    retention()
    # Q02 follows the bridge. Leave the probe and its leads free on one end.
    shoe=block(0,0,3.055,14,6.8,6.11,.35).cut(block(1,0,3.055,13,4.3,8)).clean()
    made("BridgeShim",shoe,True)
    spacer=block(-34.45,18.95,49.555,10.4,16.5,7.11,.55)
    spacer=spacer.cut(cq.Solid.makeCylinder(1.23,10,(-31.9,13,45)))
    made("ImuSpacer",spacer,True)

def fit():
    out.mkdir(exist_ok=True)
    accessories()
    cooling()
    part=coupler()
    rows={}
    carrier=read("AF07")
    # Extend each module land up to the 4.57 + 2.54 mm socket stack.
    carrier=carrier.transformGeometry(cq.Matrix([[1,0,0,0],[0,1,0,0],
                                      [0,0,7.11/7,-46*.11/7],[0,0,0,1]]))
    for x,y in [(-89.11,-19.325),(-89.11,25.675),(-90.38,3.175)]:
        carrier=carrier.cut(block(x,y,49.5,3.36,10.94,9))
    made("SocketCarrier",carrier,True)
    for name in corners:
        sx=1 if name[0]=="F" else -1
        sy=1 if name[1]=="L" else -1
        x,z=60.4*sx,(15.1 if HANDS[name]==-1 else 15.2)
        frame=read("AH01-"+name+("-G2" if name in ("FL","RR") else "-G6"))
        # Integral extension to the existing upper bridge, filleted solid.
        arm=block(x,40.8*sy,29,7.2,11.50,3.8,.7)
        back=block(x,45.25*sy,z+10.8,6.8,2.60,10.2,.45)
        land=arm.intersect(frame).Volume()
        frame=frame.fuse(arm).fuse(back).clean()
        assert land>5
        made(name+"-Cradle",frame,True)
        def tube(ri,ro,a,b):
            def cy(r):return cq.Solid.makeCylinder(r,b-a,(x,sy*a,z),(0,sy,0))
            return cy(ro).cut(cy(ri))
        ring=tube(6.5,10.25,49.6,51.2)
        head=block(x,48.20*sy,z+8.375,3.2,1.5,3.2)
        card=block(x,47.05*sy,z+9.425,6,.8,7)
        adhesive=block(x,46.60*sy,z+9.425,5.8,.1,6.8)
        assert abs(head.distance(ring)-.65)<1e-5
        assert frame.distance(card)>.09
        assert frame.distance(adhesive)<1e-5
        drive=part.rotate((0,0,0),(1,0,0),-90*sy).translate((x,sy*h.g.FACE,z))
        # The stud and sleeve are bodies of revolution here only for clearance.
        swept=tube(.01,5.11,36.05,49.4)
        assert frame.distance(swept)>.1 and head.distance(swept)>1
        tail=block(sx*119,sy*25,15.1,8,15,18,.8)
        ph=block(sx*119,sy*25,27.85,5,14,7.5,.25)
        a=cq.Assembly()
        for key,obj in dict(mount=frame,rotor=ring,board=card,adhesive=adhesive,IC=head,stud=drive,
                            motor_tail_limit=tail,plug_limit=ph).items():
            a.add(obj,name=key)
        a.save(str(out/(name+"-Station.step")))
        finish_step(out/(name+"-Station.step"))
        rows[name]=dict(bridge_joint_mm3=round(land,3),head_gap_mm=round(head.distance(ring),4),
                        mount_to_sleeve_mm=round(frame.distance(swept),4),board_to_mount_mm=round(frame.distance(card),4))
    put(HERE/"checks/mechanical.json",json.dumps(rows,indent=2)+"\n")
    print(rows)
if __name__=="__main__":
    import sys
    if "--refresh" in sys.argv or not (cache/"AF07.step").exists():refresh()
    fit()
