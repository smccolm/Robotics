"""Manufacturer imports and the actual print solids, in the installed frame."""
import cadquery as cq
import math, zipfile
from design import *

def block(x,y,z,w,d,h,corner=0):
    w0=cq.Workplane("XY").box(w,d,h)
    if corner: w0=w0.edges("|Z").fillet(corner)
    return w0.val().translate((x,y,z))
def hole(x,y,z,r,h):
    return cq.Solid.makeCylinder(r,h,(x,y,z))
def hexhole(x,y,z,af,h):
    return cq.Workplane("XY").polygon(6,af*2/math.sqrt(3)).extrude(h).val().translate((x,y,z))
def join(body, *adds):
    return body.fuse(*adds).clean() if adds else body

def soften(s,r,top=True,bottom=True):
    selector='>Z or <Z' if top and bottom else ('>Z' if top else '<Z')
    return cq.Workplane(obj=s).faces(selector).edges().fillet(r).val()

def flared_post(x,y):
    # Tangent quarter-circle foot spreads the post load into a wider bearing pad.
    raw=(cq.Workplane('XZ').moveTo(0,33.8).lineTo(6.8,33.8).lineTo(6.8,34)
         .threePointArc((5.5272078,34.5272078),(5,35.8)).lineTo(5,63.6)
         .threePointArc((4.88284,63.88284),(4.6,64)).lineTo(0,64).close().revolve().val())
    return raw.translate((x,y,0))

def chassis():
    # Cross-slide is open to the right. Two continuous ledges carry the pack.
    shell=soften(block(0,0,15.5,CONFIG['length'],CONFIG['width'],3,8),.55)
    shell=shell.cut(block(0,0,15,38.6,120,15))
    extra=[];cuts=[]
    for a in [-1,1]:
        extra.append(soften(block(a*20.8,0,13.25,3,106,7.5,1),.38))
        extra.append(soften(block(a*16.1,0,8.65,12.4,105,2.7,1.8),.44))
        # Shoulders seat on the housing, before the connector bottoms.
        extra.append(soften(block(a*16.9,35.3,19.15,9.2,8.6,19.8,1.8),.61))
        for b in (-1,1):
            extra.append(soften(block(a*21.6,b*30,25.6,4.6,9,19.5,1),.55))
            extra.append(soften(block(a*18.8,b*30,36.7,10.4,9,2.9,1.2),.51))
    # Cross ties underneath, finger space between them. One USB saddle at the stop.
    for y in (-25,18,44):
        extra.append(soften(block(0,y,8.65,42,9,2.7,2),.45))
    extra.append(soften(block(0,44,14.08,18,10,9,2),.5))
    for a in (-1,1):
        extra.append(soften(block(a*8.55,44,19.5,2.9,10,8,1),.48))
    cuts.append(block(0,44,14.2,23,3.6,2,.45))
    for s in [-1,1]:
        extra.append(soften(block(4.88*s,54.53,18.1,2.55,2.06,12, .62),.45))
        extra.append(soften(block(4.88*s,50.55,14.81,2.55,7.5,3.45,.55),.32))
        extra.append(soften(block(6*s,32,18.5,1.9,1.7,7,.52),.4))
        extra.append(soften(block(6*s,36,16.3,2,9.5,3,.3),.26))
    # Full-depth pivot boss with a captive nut seated against the underside.
    extra.append(soften(block(23.15,-49.9,14.18,7.5,8,5.64,2),.35))
    cuts.extend([hole(23.15,-49.9,10,1.65,10),hexhole(23.15,-49.9,10,5.87,4.1)])
    # Front camera shoe. Side runners grip the end faces. The USB edge stays open.
    for b in (-1,1):
        extra.append(soften(block(63.1,b*14.5,47,7.2,6.6,61,1.85),.65))
        extra.append(soften(block(63.1,b*10.6,76,18.1,8.8,4,2.3),.78))
        extra.append(soften(block(55.26,b*10.6,85.4,2.44,8.8,21.8,1),.46))
        extra.append(soften(block(71.4,b*10.6,80.7,2.44,8.8,12.1,1),.48))
        extra.append(soften(block(63.1,b*13.55,80.8,17.8,2.44,12,1),.51))
    for a in (-1,1):
        for b in (-1,1):
            # One continuous U-shaped nose with a radiused shaft opening.
            x=a*CONFIG['axle']
            pocket=block(x,b*41,22.91,19.6,26,12.18,2.38)
            pocket=pocket.cut(block(x,b*38,25,12.44,28.4,15,.35))
            pocket=pocket.cut(cq.Workplane(obj=block(x,b*53,28,6.65,7,14)).edges('|Y').fillet(3.3).val())
            pocket=soften(pocket,.43,bottom=False)
            extra.extend([pocket,block(x,b*40.15,17.98,16,22.7,2.04,1)])
            for c in (-1,1):
                extra.append(soften(block(x+c*10,b*37,22.95,7.8,11,12.1,3.2),.45,bottom=False))
                cuts.extend([hole(x+c*10,b*37,12,1.7,20),
                             hexhole(x+c*10,b*37,13,5.84,3.65)])
            # rear stop at the base of the end cap. Keep the JST exit free.
            extra.append(soften(block(x,b*19.2,20,11,2,7,0.85),.5,bottom=False))
            cuts.append(block(a*59,b*3,16,7,18,6,3.2))
        # supports at each end of a bridge, outside the extraction path
        for b in (-1,1):
            extra.append(block(a*28.25,b*36.2,24.6,10,7.2,15.6,2.8))
        beam=join(block(a*28.25,0,32.3,10,79.6,3.4,2.8),
                  *[hole(x,y,30.6,7.5,3.4) for x,y in MOUNTS if x*a>0])
        beam=cq.Workplane(obj=beam).edges('|Z').fillet(2.3).val()
        extra.append(soften(beam,.58))
    # Each fin is grown from a beam, with two radiused through guides.
    for a in (-1,1):
        web=(cq.Workplane('YZ',origin=(a*28.25-1.75,0,0))
             .moveTo(-37.7,33.7).lineTo(-37.7,53.15)
             .threePointArc((-35.9,55.93),(-32.38,55.26)).lineTo(-26.99,49.62)
             .threePointArc((-26.35,48.68),(-26.16,47.5))
             .lineTo(-26.16,33.7).close().extrude(3.5))
        extra.append(web.edges('not |X').fillet(.54).val())
        for b in (-1,1):
            p,u=guide(a,b)
            d=cq.Vector(*u).normalized()
            rod=cq.Solid.makeCylinder(2.86,6.4,cq.Vector(*p)-d*3.2,d)
            extra.append(cq.Workplane(obj=rod).edges('%Circle').fillet(.45).val())
            cuts.append(cq.Solid.makeCylinder(1.73,15,cq.Vector(*p)-d*7.5,d))
    # Rear fuse location. Its outer side opens for a lay-in harness.
    seat=soften(block(-35.75,-13.78,37.53,8.6,6.62,9.24,1.52),.39)
    seat=seat.cut(hole(-38,-13.78,31,2.38,14),block(-40.4,-13.78,37,4.84,4.76,14))
    extra.append(seat)
    # Leave both sides of the harness open for access.
    # Bottom of posts has a horizontal nut loading window. Round outside, gusset at foot.
    for x,y in MOUNTS:
        extra.append(flared_post(x,y))
        cuts.extend([hole(x,y,50,1.85,16),hexhole(x,y,56.35,5.88,2.86),
                     block(x+math.copysign(3.6,x),y,57.78,7.2,5.88,2.86)])
    shell=join(shell,*extra).cut(*cuts).clean()
    # Vents flanking the central deck.
    return shell

def hatch():
    # Low swing bar rotates outward about the screw. No resin snap features.
    arm=soften(block(10.15,-49.9,19.3,33.4,7.4,4.6,3.65),.67)
    return arm.cut(hole(23.15,-49.9,15,1.68,9))

def clamp():
    # Wide top flange, rounded buttresses and two recessed screw seats.
    pad=soften(block(0,0,32.15,28,17.6,6.3,3.7),.8)
    for a in (-1,1):
        pad=pad.cut(hole(a*10,0,28,1.7,10),hole(a*10,0,32.15,3.14,5))
    return pad.clean()

def washer():
    return soften(hole(0,0,0,6,2.4).cut(hole(0,0,-1,2.18,5)),.23)

def prints():
    return {'E01':('Quick-change chassis',chassis(),1,'frame'),
            'E02':('Pivot gate',hatch(),1,'power'),
            'E03':('Deep motor saddle',clamp(),4,'drive'),
            'E04':('Wheel thrust ring',washer(),4,'drive')}

def supplier(s):
    name,member,sha={
      'motor':('m','With Encoder, Back Connector/mmgm-pm-enc-back-con.step',
               'eeafd5682d7a2c7deed7c7c7e24719eeb36761706aca4a1c5c815c07c36cbb55'),
      'L':('nexus','14209L-left-model-r03-no-center-hub.STEP','6f8a51a80da595526e112c6144a914da8cb3287edbec05af1a99eb2eedb06e9c'),
      'R':('nexus','14209R-right-model-r03-no-center-hub.STEP','6f8a51a80da595526e112c6144a914da8cb3287edbec05af1a99eb2eedb06e9c'),
      'wifi':('p','PicoW.stp','fc282d072183f645718b3c1b0f456117b23b681c6b17073a8aa7131b53dba367')
    }[s]
    p=CACHE/(name+'.zip')
    if digest(p)!=sha: raise ValueError('Manufacturer archive mismatch '+name+' '+digest(p))
    with zipfile.ZipFile(p) as z:
        step=CACHE/(s+'.step' if name=='nexus' else name+'.step')
        step.write_bytes(z.read(member))
    return cq.importers.importStep(str(step)).val()

def produce():
    items={}
    for code,(name,shape,qty,group) in prints().items():
        assert shape.isValid() and len(shape.Solids())==1, code
        b=shape.BoundingBox()
        size=[round(v,3) for v in [b.xlen,b.ylen,b.zlen]]
        assert all(a<b for a,b in zip(size,CONFIG['buildBox']))
        print(code,size,round(shape.Volume(),1),flush=True)
        for suffix in ['step','stl']:
            cq.exporters.export(shape,str(CAD/(code+'.'+suffix)),tolerance=.035,angularTolerance=.08)
        items[code]=dict(name=name,qty=qty,size=size,cm3=shape.Volume()/1000,group=group)
    save(CAD/'prints.json',items)
if __name__=='__main__':produce()
