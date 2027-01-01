"""AA01 socketed host, permit and bias. All dimensions in installed mm."""
import numpy as np

PORTS={"AA1":5,"AA2":2,"AA3":1,"AA4":1}
PITCH=2.54
SEAT=46.
BOARD=58.
SOCKET=8.51
POST=5.84
PIN=.635
INSERT=POST+PITCH+SOCKET-(BOARD-SEAT)

def populate(cards,pads,add,cube):
    """Model the mated interface as separate deck and removable solids.
    The socket internals are clearance envelopes, not supplier tooling CAD.
    """
    import cadquery as cq
    key,pose=cards["mounts"]["Servo/AA01_laminate_1"]
    card=cards["boards"][key]
    through={(round(x+pose[3],4),round(y+pose[7],4)) for x,y,d,k in card["holes"]
             if d==1.05 and k=="pad"}
    if not 3.68<=INSERT<=6.35:raise ValueError("SSQ engagement")
    black,gold,tin="#20252b","#c39647","#bdc8d2"
    # Solder fillets on the top of AA01 and underside of AF01.
    def fillet(z,sign):
        ring=(cq.Workplane("XZ").moveTo(.22,0).lineTo(.79,0)
              .threePointArc((.51,.13*sign),(.38,.46*sign)).lineTo(.22,.46*sign)
              .close().revolve().val())
        return ring.cut(cq.Workplane().box(PIN,PIN,2).val()).translate((0,0,z))
    upper=fillet(BOARD+card["thickness"],1)
    lower=fillet(44.4,-1)
    for port,count,start in [("AA1",5,1),("AA2",1,1),("AA2",1,2),("AA3",1,1),("AA4",1,1)]:
        centers=[]
        for i in range(start,start+count):
            _,x,y,_,d,*_=pads[f"{port}.{i}"]
            if (x,y) not in through or d!=(1.3 if port=="AA2" else 1.05):raise ValueError((port,i,x,y))
            centers.append((x,y))
        cx,cy=centers[count//2]
        base=f"Post/{port}/{start}/"
        # Single molded insulators. Each blade has its own tapered entry.
        slot=(cq.Workplane("XY").box(count*PITCH,PITCH,SOCKET)
              .edges("|Z").fillet(.16).faces(">Z").edges().chamfer(.10)
              .translate((cx,cy,SEAT+SOCKET/2)))
        rail=(cq.Workplane("XY").box(count*PITCH,PITCH,PITCH)
              .edges("|Z").chamfer(.24).translate((cx,cy,BOARD-PITCH/2)))
        for i,(x,y) in enumerate(centers,start):
            root=f"Post/{port}/{i}/"
            bore=(cq.Workplane("XY",origin=(x,y,SEAT-.1)).rect(1.12,1.12).extrude(SOCKET-.22)
                  .faces(">Z").workplane().rect(1.12,1.12).workplane(offset=.33)
                  .rect(1.64,1.64).loft())
            slot=slot.cut(bore)
            rail=rail.cut(cq.Workplane().box(PIN,PIN,3).translate((x,y,BOARD-1.27)))
            lo=BOARD-PITCH-POST
            blade=(cq.Workplane("XY").box(PIN,PIN,10.92).faces(">Z or <Z").edges().chamfer(.15)
                   .translate((x,y,lo+5.46)))
            add(root+"pin","service",gold,blade.val())
            add(root+"solder","service",tin,upper.translate((x,y,0)))
            add(root+"tailSolder","service",tin,lower.translate((x,y,0)))
            cube(root+"tail","service",gold,(x,y,SEAT+.05),(PIN,PIN,5.38),.045)
            cube(root+"springBase","service",gold,(x,y,SEAT+2.8),(.88,.64,.12),.02)
            for side in (-1,1):
                # Nominal contact faces touch the blade on opposite sides.
                pts=[(.33,2.8),(.43,2.8),(.54,4.45),(.42,6.20),(.52,6.8),
                     (.42,6.8),(PIN/2,6.2),(.44,4.45)]
                jaw=(cq.Workplane("XZ",origin=(x,y+.28,SEAT))
                     .polyline([(a*side,h) for a,h in pts]).close().extrude(.56))
                add(root+f"spring{side}","service",gold,jaw.val())
        add(base+"socket","service",black,slot.val())
        add(base+"shoulder","service",black,rail.val())
    # R99 replaces the axial jumper between the bias feed and PWM_OE.
    cube("Servo/R99","electronics","#252631",(47.95,29.21,59.84),(1.04,.8,.46),.045)
    for i in (-1,1):
        cube(f"Servo/R99_end{i}","electronics",tin,(47.95+.68*i,29.21,59.82),(.32,.8,.52),.04)
