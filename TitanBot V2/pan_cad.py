"""AM01 · spline and snap rails in one print, AM02 · installed B14 camera.
Units mm, Z up. B14.8 and B14.7 are the local footprint pin numbers.
"""
from itertools import combinations
from functools import lru_cache
import cadquery as cq
import numpy as np
from compact_source import ROOT, OUT, FAB, mesh
from design import save, table, finish_step
from mechanics import oem, ring, slab
from compact_controls import inspect_stl
from pan_route import BOT, HEAD, STRIP, land, PITCH, ORIGIN

CACHE=ROOT/".cache/am-parts"
INK,RESIN,TIN,GOLD="#22252a","#324853","#c4ced3","#d5a552"
AXIS=BOT+13.
PUPIL=HEAD+11.
H=40.5
SEAT=103.68
SCALES=(1.009,1.030,1.050)


def block(x,y,z,w,d,h,r=0.):
    return slab(w,d,h,r=r).val().translate((x,y,z))


def tube(x,y,z,r,h,inside=0):
    def rod(a):
        return cq.Solid.makeCylinder(a,h,(x,y,z),(1,0,0))
    return rod(r).cut(rod(inside)) if inside else rod(r)


def rail(side):
    # One long flexible beam. Only the unpopulated margin of the PCB enters
    # the two grooves. Open both catches outwards before sliding the board.
    x=HEAD+.5
    post=block(x,side*14.8,BOT-.6,5.,2.2,42.9,.28)
    for sign in (-1,1):
        lip=block(x+sign*1.64,side*13.53,BOT-.6,1.72,1.62,40.9,.22)
        post=post.fuse(lip)
    outline=[(12.45,40.8),(14.35,40.8),(14.35,42.3),(13.55,42.3),(12.45,41.3)]
    hook=(cq.Workplane("YZ").polyline([(y*side,z+BOT) for y,z in outline])
          .close().extrude(3.9).translate((x-1.95,0,0)).val())
    return post.fuse(hook).clean()


@lru_cache(None)
def boss(scale):
    # Same 3.10 mm working depth for each profile. Scale the radial fit
    # about the spindle and locate the cutter from the *top* of the spline.
    tooth=(oem(1143)[5].translate((0,0,-11.88)).rotate((0,0,0),(0,0,1),90)
           .scale(scale).translate((0,0,106.78-SEAT)))
    return ring(6,107.7-SEAT).cut(cq.Workplane("XY").add(tooth)).faces(">Z").workplane().hole(2.2).val()


def coupon():
    # A notch by the closest fit marks the start. Print in the same orientation.
    sockets=[boss(s).translate(((i-1)*10.,0,0)) for i,s in enumerate(SCALES)]
    return sockets[1].fuse(sockets[0],sockets[2]).clean().cut(
        cq.Solid.makeCylinder(1.,5.,(-16,0,-.1)))


def tip(part):
    return (part.translate((-HEAD,0,-BOT)).rotate((0,0,0),(0,1,0),PITCH)
            .translate(tuple(ORIGIN)))


@lru_cache(None)
def holder():
    # Taper to the inclined rails. The larger cylinder is driver access,
    # centered on the existing servo and kept clear of the printed seat.
    outline=[(96,-15.9),(103,-15.9),(111,-4),(111,4),(103,15.9),(96,15.9)]
    base=(cq.Workplane("XY").polyline(outline).close().extrude(2.)
          .edges("|Z").fillet(1.).translate((0,0,107.7)).val())
    base=base.cut(cq.Solid.makeCylinder(2.4,3.4,(106,0,107.6)))
    hub=boss(SCALES[1]).translate((106,0,SEAT))
    land=tip(block(HEAD+.5,0,BOT-3.,5.,31.8,3.))
    land=land.intersect(cq.Solid.makeBox(12,34,6,(95,-17,109.5)))
    return base.fuse(hub,land,tip(rail(1)),tip(rail(-1))).clean()


def flat_board():
    # The 40 mm footprint is extended at the antenna end to 40.5 mm.
    # 2.54 mm pitch, 22.86 between rows, 4.61 up from the card end.
    x,z=HEAD,BOT
    pcb=block(x+.5,0,z,1.,27.,H)
    pads=[]
    for i in range(16):
        y=(-1 if i<8 else 1)*11.43
        h=z+4.61+2.54*abs(i-7-(i>=8))
        pcb=pcb.cut(tube(x-.2,y,h,.5,1.4))
        via=tube(x,y,h,.50,1,.45)
        for u in (x-.035,x+1):
            via=via.fuse(tube(u,y,h,.75,.035,.45))
        pads.append(via.clean())
    yield "PCB",pcb,"#182e32"
    for n,p in enumerate(pads,1):
        yield f"pad_{n}",p,GOLD
    for j,tag in enumerate(("V5","GND")):
        _,y,h=land(j)
        yield "strand_"+tag,tube(x-STRIP,y,h,.215,STRIP+1.34),"#c57842"
        yield "barrel_"+tag,tube(x-.035,y,h,.45,1.07,.215),TIN
        for u,dirn,s in [(x-.035,-1,"rear"),(x+1.035,1,"face")]:
            cone=cq.Solid.makeCone(.69,.28,.29,(u,y,h),(dirn,0,0))
            yield "solder_"+tag+"_"+s,cone.cut(tube(x-1.2,y,h,.215,2.7)),TIN
        # Flexible potting bead across the stripped transition and onto mask.
        boot=tube(x-1.65,y,h,.90,1.65).cut(tube(x-1.66,y,h,.55,.51),
            tube(x-STRIP,y,h,.215,STRIP),tube(x-.035,y,h,.75,.035),
            cq.Solid.makeCone(.69,.28,.29,(x-.035,y,h),(-1,0,0)))
        yield "relief_"+tag,boot.clean(),"#547477"
    # Rear radio module, antenna keep-out and RF can, derived from C277946.
    yield "radio_pcb",block(x-.31,0,z+14.5,.62,18.,25.5),"#164348"
    yield "shield",block(x-1.315,0,z+15.3,1.39,16.4,18.,.20),TIN
    # Stylised copper artwork for the antenna region, no inferred RF gain.
    path=[(-7.,34.2),(-7.,38.9),(-4.,38.9),(-4.,35.4),(-1.,35.4),(-1.,38.9),
          (2.,38.9),(2.,35.4),(5.,35.4),(5.,38.9),(7.,38.9)]
    tracks=[block(x-.642,(a+c)/2,z+min(b,d)-.27,.044,abs(c-a)+.54,abs(d-b)+.54)
            for (a,b),(c,d) in zip(path,path[1:])]
    yield "antenna",tracks[0].fuse(*tracks[1:]).clean(),GOLD
    yield "regulator",block(x-.67,0,z+3.4,1.34,6.6,3.5),INK
    for i in (-1,0,1):
        yield "reg_pin_"+str(i+2),block(x-.18,2.3*i,z+6.9,.36,.7,1.55),TIN
    yield "reg_tab",block(x-.25,0,z+1.6,.5,4.,1.8),TIN
    yield "reset",block(x-.74,6.6,z+3,1.48,3.6,3.6,.12),TIN
    yield "button",tube(x-2.0,6.6,z+4.8,.95,.52),INK
    # Front stack, with the card insertion side open and card omitted.
    shell=block(x+1.965,.15,z+.89,1.93,16.1,14.65,.12)
    slot=block(x+1.91,.15,z+.50,1.3,13.4,12.9)
    yield "microSD",shell.cut(slot),TIN
    yield "FPC_socket",block(x+2,0,z+23.3,2.,15.9,4.65), "#eae7d7"
    yield "latch",block(x+3.32,0,z+23.6,.64,15.,2.7),INK
    for j in range(24):
        yield f"FPC_contact_{j+1}",block(x+1.20,(j-11.5)*.5,z+27.95,.4,.26,.78),GOLD
    yield "flash",block(x+1.55,0,z+30.,1.1,4.8,3.2,.12),"#f1efe3"
    yield "phosphor",block(x+2.14,0,z+30.45,.08,3.6,2.3),"#f0ce68"
    # Envelope of a short OV2640 flex and its optical stack. Keep the
    # adhesive under the sensor, off the slot opening and the moving jaws.
    yield "flex",block(x+2.345,0,z+18.54,.14,11.8,4.76),"#c37b35"
    yield "film",block(x+2.996,0,AXIS-5,.132,10,7.2),"#64757b"
    flexback=block(x+3.132,0,AXIS-5.4,.14,11.8,10.8)
    bend=block(x+2.7385,0,z+18.4,.927,11.8,.14)
    yield "sensor_flex",flexback.fuse(bend).clean(),"#c37b35"
    yield "OV2640",block(x+4.012,0,AXIS-5.,1.62,10.,10.,.19),INK
    yield "lens_base",tube(x+4.822,0,AXIS,4.85,.85),INK
    yield "barrel",tube(x+5.672,0,AXIS,4.38,5.328,3.2),"#252833"
    for j in range(5):
        yield f"focus_{j}",tube(x+7.9+.53*j,0,AXIS,4.72,.32,4.38),"#191b20"
    # Representative entrance stop and convex front element. No ray tracing
    # or focal length is inferred from the barrel dimensions.
    yield "aperture",tube(x+5.672,0,AXIS,3.2,4.428),"#100f14"
    yield "rim",tube(x+10.1,0,AXIS,3.2,.62,2.62),"#20212a"
    r=(2.55**2+.78**2)/(2*.78)
    lens=cq.Solid.makeSphere(r,(x+10.88-r,0,AXIS),(1,0,0),0.,90.,360.)
    yield "optics",lens.intersect(tube(x+10.1,0,AXIS,2.6,1.)),"#163248"

def board():
    for name,solid,color in flat_board():
        yield name,tip(solid),color


def build():
    CACHE.mkdir(exist_ok=True,parents=True)
    body=holder()
    assembly=cq.Assembly(name="AM")
    parts={}
    objects={}
    for name,part,color in [("01",body,RESIN),*board()]:
        tag="AM_"+name
        assert part.isValid() and len(part.Solids())==1,tag
        v,t=mesh(part)
        np.savez(CACHE/(tag+".npz"),v=v,t=t)
        assembly.add(part,name=tag,color=cq.Color(color))
        parts[tag]=dict(color=color,volume=part.Volume(),low=v.min(axis=0).tolist(),high=v.max(axis=0).tolist())
        objects[tag]=part
    contacts=[]
    for a,b in combinations(objects,2):
        if any(np.any(np.subtract(parts[i]["low"],parts[j]["high"])>.005) for i,j in [(a,b),(b,a)]):continue
        p,q=objects[a],objects[b]
        if p.distance(q)>1.e-6:continue
        vol=sum(s.Volume() for s in p.intersect(q).Solids())
        assert vol<1.e-6,(a,b,vol)
        contacts.append((a,b,vol))
    table(OUT/"am-contact.csv","a b interference_mm3".split(),contacts)
    print(len(parts),len(contacts),flush=True)
    dest=FAB/"AM02.step"
    assembly.export(str(dest))
    finish_step(dest)
    loaded=list(cq.Assembly.load(str(dest)))
    assert len(loaded)==len(parts) and all(s.isValid() for s,n,l,c in loaded)
    orig=body.translate((-106,0,-SEAT))
    out=FAB/"AM01.step"
    cq.exporters.export(orig,str(out))
    finish_step(out)
    check=cq.importers.importStep(str(out)).val()
    assert check.isValid() and abs(check.Volume()-orig.Volume())<.01
    out=out.with_suffix(".stl")
    cq.exporters.export(orig,str(out),tolerance=.008,angularTolerance=.08)
    inspect_stl(out,orig.Volume())
    sample=coupon()
    assert sample.isValid() and len(sample.Solids())==1
    for dest in ("AM03.step","AM03.stl"):
        path=FAB/dest
        cq.exporters.export(sample,str(path),tolerance=.008,angularTolerance=.08)
        if path.suffix==".step":finish_step(path)
        else:inspect_stl(path,sample.Volume())
    save("am-parts.json",parts)


if __name__=="__main__":
    build()
