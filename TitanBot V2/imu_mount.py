"""AV. Pololu 2862 carrier and AF01 interface. Millimetres in chassis coordinates."""
from hashlib import sha256
from math import cos,pi
import cadquery as cq
from deck import ROOT,FAB,PADS,layout
from mechanics import slab,ring
from thread import thread
from motor_cradle import export

SOURCE=ROOT/"vendor/pololu/2862.step"
DIGEST="9c1fcc8f9904387e8d0bb1263f9c29e5ce9db7b1b80da619739bd252c865edce"
ORIGIN=(-42.06,30.77,48.50)
AXIS=(-31.90,12.99)
TOP=49.516
# Label order taken from the underside view, indexed like Pololu's diagram.
PINS={"SCL":11.43,"SDA":8.89,"GND":6.35,"VIN":3.81,"VDD":1.27,"SA0":6.35}


def place(body):
    return body.rotate((0,0,0),(0,0,1),-90).translate(ORIGIN)


def spacer():
    # All four holes and the M2 seat are on the same print. Keep the
    # underside of the carrier clear at VDD and the staggered SA0 pad.
    body=slab(10.4,2.95,2.5,r=.65).translate((-34.45,29.35,0))
    body=body.union(slab(4.6,19.4,2.5,r=1.7).translate((-31.9,20.39,0)))
    for x,y,r in [(*AXIS,1.25)]+[(*PADS["IMU."+str(j)][1:3],.76) for j in range(1,5)]:
        body=body.cut(ring(r,4).translate((x,y,-.5)))
    body=body.edges("|Z").filter(lambda e:abs(e.Center().x+34.2)<.01 and
                                   abs(e.Center().y-27.875)<.01).fillet(.8)
    return body.val()


def fasteners():
    # DIN 84 head envelope. Slot width and edge radius await a purchase sample.
    head=(cq.Workplane("XY").workplane(offset=8).circle(1.9).extrude(1.3)
          .edges(">Z").fillet(.12).faces(">Z").workplane().rect(4,.55).cutBlind(-.6))
    bolt=thread(8,False,2,.4).union(head,clean=False).val()
    nut=cq.Workplane("XY").polygon(6,4/cos(pi/6)).extrude(1.6).edges("not |Z").chamfer(.12)
    dz=42.8-(TOP-8)
    nut=nut.cut(thread(1.6,True,2,.4).rotate((0,0,0),(0,0,1),360*dz/.4),clean=False)
    yield "AV_screw",bolt.translate((*AXIS,TOP-8)),"#e9e3d3"
    yield "AV_nut",nut.val().translate((*AXIS,42.8)),"#ded8ca"


def ledge(x,y,z,s,r=.32):
    # Revolved nominal solder fillet. A hollow center surrounds the cut post.
    return (cq.Workplane("XZ").polyline([(r,0),(.79,0)])
            .threePointArc((.47,.19*s),(r,.53*s)).close().revolve().val()
            .translate((x,y,z)))


def carrier():
    assert sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==DIGEST
    body=cq.importers.importStep(str(SOURCE)).val()
    # Partition the single supplier solid into PCB and its 19 packages.
    card=body.intersect(cq.Solid.makeBox(22,13,1.016))
    chips=body.intersect(cq.Solid.makeBox(22,13,3,(0,0,1.016))).Solids()
    assert len(chips)==19 and abs(sum(c.Volume() for c in chips)+card.Volume()-body.Volume())<.000001*body.Volume()
    yield "AV_board",place(card),"#156043"
    for j,chip in enumerate(sorted(chips,key=lambda c:c.Center().x)):
        b=chip.BoundingBox()
        label="LSM6DSO" if b.xlen>3.05 else "LIS3MDL" if abs(b.xlen-2.15)<.01 else f"package{j:02}"
        color="#242731" if b.xlen>2 or b.zlen<.7 else "#b59d75"
        yield "AV_"+label,place(chip),color
    for name,y in PINS.items():
        x=3.81 if name=="SA0" else 1.27
        pad=ring(.86,.025,.508).val().translate((x,y,1.016))
        yield "AV_pad_"+name,place(pad),"#d1b977"


def parts():
    yield from carrier()
    yield "AV01",spacer().translate((0,0,46)),"#497485"
    yield from fasteners()
    for i,pin in enumerate(("SCL","SDA","GND","VIN"),1):
        net,x,y,*_=PADS[f"IMU.{i}"]
        assert net==("V33" if pin=="VIN" else pin)
        assert abs(x-ORIGIN[0]-PINS[pin])<1e-6 and abs(y-ORIGIN[1]+1.27)<1e-6
        yield "AV_link_"+pin,ring(.32,6.60).val().translate((x,y,43.65)),"#c4ced5"
        yield "AV_top_"+pin,ledge(x,y,TOP+.025,1),"#afb9c2"
        yield "AV_bottom_"+pin,ledge(x,y,44.4,-1),"#afb9c2"


if __name__=="__main__":
    layout()
    print(export(spacer().translate((34.45,-20.7575,0)),"AV01",True))
    for name,shape,color in parts():
        assert shape.isValid() and len(shape.Solids())==1,name
        print(name,shape.Volume())
