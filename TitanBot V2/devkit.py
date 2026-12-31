"""B10, Compact ESP32-S3-DevKitC-1U-N16R8, mounted on the 44 header pins.

XY below is the Espressif v1.1 drawing frame, Z above the top solder mask.
Only component envelopes above supplier pads are reconstructed. The 1U
module, socket, header solder and matched coax geometry live in coax.py.
"""
from collections import defaultdict
from hashlib import sha256
from functools import lru_cache
from pathlib import Path
import csv
import cadquery as cq
from interfaces import DIGEST, ORIGIN, WIDTH, ROOT
from coax import BOARD

PADS = ROOT / "sourcing/devkit-top.csv"
EMPTY = {"C13", "C14", "C15", "R14"}
MASK = "#23242c"
NICKEL, TIN, GOLD = "#b9bab9", "#c0c3c6", "#d7ab55"
BODY, PLASTIC, WHITE = "#1d1e23", "#343439", "#ebe8df"
SOLDER = .065


def extract(path):
    """Regenerate the offline footprint witness with the exact vendor DXF."""
    import ezdxf
    assert sha256(path.read_bytes()).hexdigest() == DIGEST
    model = ezdxf.readfile(path).modelspace()
    pads = list(model.query('SOLID[layer=="PADLAYER_TOP"]'))
    assert len(pads) == 226
    groups = [(0,4,'SW2'), (38,4,'D6'), (42,3,'Q1'), (45,3,'Q2'),
              (74,4,'SW1'), (78,4,'U2'), (82,29,'U3'), (208,9,'J2'), (217,9,'J4')]
    for start, names in [(4,'C1 C10 C11 C12 C13 C14 C2 C3 C6 C7 C8 C9 D7 D8 D9 D10 D5'),
                         (48,'R10 R11 R12 R13 R14 R16 R17 R18 R19 R5 R7 R8 R9'),
                         (111,'C4 C15 D1 D4 D2 D3')]:
        groups.extend((start+2*i,2,n) for i,n in enumerate(names.split()))
    with PADS.open("w", newline="", encoding="ascii") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["ref","index","x","y","width","length"])
        for start,count,ref in sorted(groups):
            for i in range(start,start+count):
                x,y,_ = zip(*pads[i].vertices())
                xy = [(min(t)+max(t))/2 for t in (x,y)]
                out.writerow([ref,i,*[round(a,5) for a in (*xy,max(x)-min(x),max(y)-min(y))]])


    # Short top-side package outlines. Keep the 1U shield area clear of
    # the PCB-antenna drawing and omit centre marks, dimensions and drills.
    segments = set()
    for e in model.query('LWPOLYLINE[layer=="2DLINES_1"]'):
        p = e.get_points("xy")
        if len(p)!=2 or e.closed: continue
        a,b = sorted(tuple(round(float(k),4) for k in q) for q in p)
        if not all(3 < x < 22.4 and 6.4 < y < 41.5 for x,y in (a,b)): continue
        if max(b[0]-a[0],abs(b[1]-a[1])) < .10: continue
        segments.add((*a,*b))
    with PADS.with_name("devkit-outline.csv").open("w",newline="",encoding="ascii") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(["u1","v1","u2","v2"])
        out.writerows(sorted(segments))


def screen():
    """Project the package outlines as ink, excluding the connector bodies."""
    from math import hypot
    with PADS.with_name("devkit-outline.csv").open(encoding="ascii") as f:
        for line in list(csv.reader(f))[1:]:
            a,b,c,d = map(float,line)
            scale = .0475 / hypot(c-a,d-b)
            du,dv = (b-d)*scale,(c-a)*scale
            yield [[round(ORIGIN-v,5),round(u-WIDTH/2,5),BOARD+.009]
                   for u,v in [(a-du,b-dv),(c-du,d-dv),(c+du,d+dv),(a+du,b+dv)]]


def footprints():
    groups = defaultdict(list)
    with PADS.open(encoding="ascii") as f:
        for row in csv.DictReader(f):
            groups[row["ref"]].append(tuple(float(row[k]) for k in ("x","y","width","length")))
    return groups


def box(x,y,z,w,d,h,r=0,edge=0):
    a = cq.Workplane("XY").box(w,d,h,centered=(True,True,False))
    if r: a = a.edges("|Z").fillet(r)
    if edge: a = a.edges(">Z").fillet(edge)
    return a.val().translate((x,y,z))


def disk(x,y,z,r,h):
    return cq.Solid.makeCylinder(r,h,(x,y,z))


def usb(pads):
    # J2 and J4, mouth faces -Y. A rolled lip, two latch windows,
    # separate insulator tongue, five contacts and four shell stakes.
    x = pads[2][0]
    def sleeve(y,d,w,h,t,flare):
        def profile(inset):
            a,b = w-inset,h-inset
            return (cq.Workplane("XZ",origin=(x,y,1.49)).polyline([
                (-a,-b+.67),(-a+.67,-b),(a-.67,-b),(a,-b+.67),
                (a,b),(-a,b)]).close().extrude(d).edges("|Y").fillet(flare))
        return profile(0).cut(profile(t)).val()
    shell = sleeve(5.10,5.75,3.69,1.32,.20,.16)
    for dx in (-1.52,1.52):
        shell = shell.cut(box(x+dx,.88,2.5,1.22,1.24,.6,.16),
                          box(x+dx,3.64,2.5,.42,.98,.6,.09))
    lip = sleeve(-.65,.22,3.84,1.41,.35,.20)
    shell = shell.fuse(lip)
    for u,v,_,_ in pads[5:]:
        shell = shell.fuse(box(u,v,SOLDER,.64,.68,1.02,.06))
    yield "shell",shell.clean(),NICKEL
    # Rear wall and connector tongue. The mating volume stays open.
    core = box(x,4.71,.37,6.72,.85,2.24,.12)
    tongue = box(x,2.17,1.76,4.78,4.36,.48,.14,.05)
    yield "insert",core.fuse(tongue).cut(shell),BODY
    for u,_,_,_ in pads[:5]:
        yield "contact",box(u,2.24,1.66,.30,4.09,.10,.045),GOLD
        yield "tail",box(u,5.505,SOLDER,.30,.91,.105,.04).fuse(
            box(u,5.325,.17,.30,.38,.66,.04)).clean(),TIN


def switch(pads):
    x,y = ((pads[0][j]+pads[2][j])/2 for j in (0,1))
    yield "case",box(x,y,.21,4.1,3.18,1.02,.26,.09),BODY
    bezel = box(x,y,1.23,4.04,3.12,.115,.24)
    for u,v,_,_ in pads:
        s = 1 if u>x else -1
        yield "lead",box(u-.16*s,v,SOLDER,.98,.49,.145,.05),TIN
        px = x+1.58*s
        bezel = bezel.cut(disk(px,v,1.18,.185,.2))
        yield "rivet",disk(px,v,1.23,.178,.19),BODY
    yield "bezel",bezel.cut(disk(x,y,1.2,1.12,.20)),NICKEL
    yield "button",cq.Workplane("XY").circle(1.06).extrude(.72).edges(">Z").fillet(.14).val().translate((x,y,1.23)),PLASTIC


def package(ref,p):
    if ref in ("J2","J4"):
        yield from usb(p)
    elif ref.startswith("SW"):
        yield from switch(p)
    elif ref=="U3":
        x,y,_,_ = p[-1]
        yield "case",box(x,y,.20,4.96,4.96,.75,.08,.055).cut(disk(x-1.94,y+1.94,.9,.18,.1)),BODY
        for a,b,w,d in p:
            yield "lead",box(a,b,SOLDER,w*.92,d*.92,.135,.035),TIN
    elif ref=="U2":
        x,y = p[1][:2]
        yield "case",box(x+3.07,y,.28,3.52,6.48,1.55,.115,.11),BODY
        for a,b,_,_ in p[:3]:
            lead = (cq.Workplane("XZ",origin=(a,b+.34,0)).polyline([
                (-.63,SOLDER),(.34,SOLDER),(.86,.66),(1.31,.66),
                (1.31,.88),(.76,.88),(.24,.285),(-.63,.285)])
                .close().extrude(.68).edges("|Y").fillet(.05).val())
            yield "lead",lead,TIN
        yield "tab",box(x+5.82,y,SOLDER,2.62,3.36,.215,.1),NICKEL
    elif ref.startswith("Q"):
        x,y = p[-1][:2]
        yield "case",box(x,y-1.15,.20,2.90,1.37,1.03,.1,.08),BODY
        for u,v,_,_ in p:
            yield "lead",box(u,v+(.17 if v<y else -.17),SOLDER,.44,1.02,.135,.04),TIN
    elif ref=="D6":
        x,y = ((p[0][j]+p[2][j])/2 for j in (0,1))
        for a,b,_,_ in p:
            yield "lead",box(a,b,SOLDER,.82,1.2,.16,.06),TIN
        led = box(x,y,.225,3.46,3.46,1.19,.18,.08)
        yield "case",led.cut(disk(x,y,1.24,1.32,.4)),WHITE
        yield "lens",disk(x,y,1.24,1.318,.105),"#e1d2b5"
        for dx in (-.43,0,.43):
            yield "die",box(x+dx,y,1.345,.18,.27,.02,.035),"#bfa16d"
    else:
        (a,b,w,d),(u,v,_,_) = p
        x,y = (a+u)/2,(b+v)/2
        along = abs(u-a)>abs(v-b)
        pitch = max(abs(a-u),abs(b-v))
        width = min(.80,(d if along else w)*.91)
        h = .46 if ref.startswith("R") else min(1.,.88*width+.13)
        tint = "#b59470" if ref.startswith("C") else "#c83c27" if ref=="D5" else BODY
        def chip(shift,length,height):
            block = box(shift,0,SOLDER,length,width,height,.035,.028)
            if not along: block=block.rotate((0,0,0),(0,0,1),90)
            return block.translate((x,y,0))
        cap = min(.38,pitch*.25)
        yield "case",chip(0,pitch-cap,h),tint
        for s in (-1,1):
            yield "lead",chip(s*pitch/2,cap,h+.015),TIN


def components():
    for ref,p in footprints().items():
        for x,y,w,d in p:
            yield ref,"pad",box(x,y,0,w,d,SOLDER,.04),TIN
        if ref not in EMPTY:
            yield from ((ref,*entry) for entry in package(ref,p))


def installed(shape):
    return shape.rotate((0,0,0),(0,0,1),90).translate((ORIGIN,-WIDTH/2,BOARD))


@lru_cache(None)
def parts():
    # Keep a separate CAD identity per component and finish. Reuse the
    # same solids for the STEP, compact.bin, and the studio camera.
    batches = defaultdict(list)
    for ref,role,body,color in components():
        batches[ref,role,color].append(body)
    return [(f"Base/B10_{ref}_{role}",installed(cq.Compound.makeCompound(solids)),color)
            for (ref,role,color),solids in batches.items()]


def legends():
    """Surface markings only. Local XY, installed Z, nominal print height."""
    rows = ("3V3 3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V G",
            "G TX RX 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 G G")
    for x,words in zip((1.27,24.13),rows):
        for i,text in enumerate(words.split()):
            yield text,x,60.03-2.54*i,BOARD+.012,.64,"ink"
    for text,x,y,h in [("UART",6,6.97,.90),("USB",19.4,6.97,.90),
                       ("BOOT",7.525,16.36,.86),("RESET",17.905,16.36,.86),
                       ("RGB@IO38",7.49,31.72,.72),("5V",19.11,33.08,.72)]:
        yield text,x,y,BOARD+.012,h,"ink"
    yield "CP2102N",13.589,20.40,BOARD+.958,.68,"laser"
    yield "A02",13.589,19.48,BOARD+.958,.57,"laser"
    yield "SGM2212",13.408,37.07,BOARD+1.838,.55,"laser"
    yield "3.3",13.408,36.18,BOARD+1.838,.55,"laser"
    # Capacity and module IDs only, no fabricated serial or certification.
    for text,x,y,h in [("ESPRESSIF",10.04,59.76,1.05),
                       ("ESP32-S3-WROOM-1U",12.57,55.46,1.23),
                       ("N16R8",12.57,53.44,1.03),("Wi-Fi   /   BT LE",12.57,49.05,.77)]:
        yield text,x,y,BOARD+3.212,h,"etch"


if __name__=="__main__":
    import sys
    extract(Path(sys.argv[1]))
