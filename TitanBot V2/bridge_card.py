"""AW. Place Pololu 2130 carriers by the 0J1615 bottom callouts, mm."""
from hashlib import sha256
import cadquery as cq
from deck import ROOT,PADS,layout
from mechanics import ring
from imu_mount import ledge

SOURCE=ROOT/"vendor/pololu/2130.step"
DIGEST="caf65f476a574e67e1c99106fb2ca412c118d979d3bf3c47b877a34665e34a73"
TOP=48.5748
# After rotating the supplier STEP clockwise, the logic row is at +Y.
ROWS=(("FLT","SLP","AIN1","AIN2","BIN2","BIN1","VMM","SG"),
      ("BISEN","AISEN","AOUT1","AOUT2","BOUT2","BOUT1","VIN","PG"))
OPEN={"VMM","AISEN","BISEN"}
METAL="#c0c7cf"


def split():
    assert sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==DIGEST
    p=cq.importers.importStep(str(SOURCE)).val()
    board=p.intersect(cq.Solid.makeBox(13,21,1.5748))
    chips=p.intersect(cq.Solid.makeBox(13,21,3,(0,0,1.5748))).Solids()
    # OCCT integration over the supplier spline surfaces changes by 2.7 ppm on partition.
    assert len(chips)==10 and abs(board.Volume()+sum(s.Volume() for s in chips)-p.Volume())<5e-6*p.Volume()
    yield "card",board,"#155632"
    for j,s in enumerate(sorted(chips,key=lambda c:c.Center().y)):
        b=s.BoundingBox()
        name="DRV8833" if b.ylen>4 else "component%02d"%j
        color="#b5a178" if .8<b.zlen<.95 or b.zlen>1.5 else "#252832"
        yield name,s,color


def formed(x,y,d):
    # R1 centerline, nominal 0.45 lead. Solder this single piece into both boards.
    q=2**-.5
    points=[cq.Vector(x,y,43.65),cq.Vector(x,y,50.05),
            cq.Vector(x+d*(1-q),y,50.05+q),cq.Vector(x+d,y,51.05),
            cq.Vector(66.27-d*1.7,y,51.05)]
    a,b,m,c,e=points
    path=cq.Wire.assembleEdges([cq.Edge.makeLine(a,b),cq.Edge.makeThreePointArc(b,m,c),
                                cq.Edge.makeLine(c,e)])
    return cq.Solid.sweep(cq.Wire.makeCircle(.225,a,(0,0,1)),[],path,makeSolid=True,isFrenet=False)


def parts():
    bodies=list(split())
    for side,sign in (("L",1),("R",-1)):
        tag="AW"+side+"_"
        for name,shape,color in bodies:
            yield tag+name,shape.rotate((0,0,0),(0,0,1),-90).translate((54.84,14*sign+6.35,47)),color
        resistor=cq.Workplane("YZ").circle(.95).extrude(3.4).edges("%CIRCLE").fillet(.2)
        yield tag+"bias",resistor.val().translate((64.57,14*sign+5.08,51.05)),"#3c8fb2"
        for row,names in enumerate(ROWS):
            for col,label in enumerate(names):
                n=8*row+col+1
                net,x,y,_,_,role=PADS[f"DRV{side}.{n}"]
                assert role=="DRV"+side+"."+label
                assert (x,y)==(round(56.11+2.54*col,4),14*sign+(5.08 if not row else -5.08))
                assert (not net)==(label in OPEN)
                yield tag+"pad_"+label,ring(.86,.025,.508).val().translate((x,y,TOP)),METAL
                if label in OPEN:continue
                local=label in {"SLP","SG"}
                r=.225 if local else .32
                lead=formed(x,y,1 if label=="SLP" else -1) if local else ring(r,5.60).val().translate((x,y,43.65))
                yield tag+"post_"+label,lead,METAL
                yield tag+"fillet_"+label,ledge(x,y,TOP+.025,1,r),"#a9b5be"
                yield tag+"back_"+label,ledge(x,y,44.4,-1,r),"#a9b5be"


if __name__=="__main__":
    layout()
    for name,shape,color in parts():
        assert shape.isValid() and len(shape.Solids())==1,name
        print(name,shape.Volume())
