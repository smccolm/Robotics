"""AD clamp. Reference corner FL in assembled robot coordinates, then reflect."""
from itertools import combinations
from hashlib import sha256
import cadquery as cq
import numpy as np
from design import ROOT,OUT,finish_step,save,table
from mechanics import Assembly,export,subassembly,slab,C
from saddle import STEP,POCKET,PAD,NOMINAL,BUDGET

DEST=ROOT/"fabrication"/"saddle"
STRIPS=(61.,78.)
PAD_W,PAD_D=8.,12.
BOLTS=[(x,y) for x in (73,96) for y in (-14.5,14.5)]
GAP=.35


def box(x0,x1,width,z,h):
    return slab(x1-x0,width,h).translate(((x0+x1)/2,0,z))


def cap(code):
    depth=POCKET+STEP*code
    p=box(69.5,99.5,36,27,3).cut(box(76.5,92.5,24.,26.5,4))
    # Rib stops short of W035. Anti-roll lands limit housing rotation if
    # an upward axle load peels the case away from the outside shoe edge.
    p=p.union(box(54,83.5,14.5,27,3)).union(box(54,81,18.,27,3))
    p=p.edges("|Z").fillet(.7)
    p=p.union(slab(26,18,1.1,r=1.).translate((67,0,30)))
    for s in (-1,1):
        h=.65-STEP*code-.005
        p=p.union(slab(24,2,h,r=.65).translate((68,7.7*s,27-h)))
    for x,y in BOLTS:
        p=p.cut(cq.Workplane("XY").circle(1.70).extrude(4).translate((x,y,26.5)))
    for x in STRIPS:
        p=p.cut(slab(PAD_W+2*GAP,PAD_D+2*GAP,1+depth,r=.85).translate((x,0,26)))
    return p


def foot(code):
    h=NOMINAL+code*STEP
    p=box(54.5,84.5,16.8,3,h).union(box(67.5,78.5,29,3,h))
    for y in (-14.5,14.5):
        cut=cq.Workplane("XY").circle(3.05).extrude(3).translate((73,y,2.5))
        p=p.cut(cut)
    return p.edges("|Z").fillet(.5)


def pads(code):
    return [slab(PAD_W,PAD_D,PAD,r=.65).translate((x,0,26.35+code*STEP)) for x in STRIPS]


def motor(code):
    return subassembly(3777,[0,5,2,3,4,6,7]).rotate((0,0,0),(0,1,0),-90).translate((60.4,0,15.15+code*STEP))


def shape_record(p):
    body=p.val()
    assert body.isValid() and len(body.Solids())==1
    return body.Volume()


def key(code):
    return "G"+str(code+4)


def write(p,stem):
    path=DEST/(stem+".step")
    cq.exporters.export(p,str(path))
    finish_step(path)
    r=cq.importers.importStep(str(path)).val()
    assert r.isValid() and len(r.Solids())==1 and abs(r.Volume()-p.val().Volume())<.001


def make():
    DEST.mkdir(exist_ok=True)
    catalogue=[];fit=[]
    a=Assembly()
    view=cq.Assembly(name="AD")
    for code in range(-4,5):
        version=key(code)
        bridge,base=cap(code),foot(code)
        soft=pads(code)
        bits=[bridge,base,*soft]
        volumes=[shape_record(b) for b in bits]
        # 6061 density 2.70 g/cm3, 480 kg/m3 pad before squeeze.
        gross=sum(volumes[:2])*.00270+sum(volumes[2:])*.00048/.75
        net=gross-2*682.1589*.00270-(77.35+83.3+791.35)*.00112
        assert net<BUDGET*1000,(version,gross,net)
        for k,b in enumerate(bits):
            stem=f"AD0{k+1}-{version}" if k<2 else f"AD03-{version}-{k}"
            if k<2:
                write(b,stem)
            a.add(stem,b,(0,0,0),"shim" if k==1 else "pad" if k>=2 else "frame","saddle")
            if code==0:
                view.add(b.val(),name=stem+"_"+str(k))
        if code==0:
            view.add(motor(code).val(),name="TT_envelope")
        catalogue.append([version,code,STEP*code,NOMINAL+STEP*code,POCKET+STEP*code,gross,net])
        # The two compression faces and the flat reference must touch the
        # vendor housing. The shoulders sit on the four original pillars.
        case=motor(code)
        for i,j in combinations(range(5),2):
            u,v=(bits+[case])[i],(bits+[case])[j]
            gap=u.val().distance(v.val())
            volume=0
            if gap<1e-5:
                volume=sum(q.Volume() for q in u.val().intersect(v.val()).Solids())
            expected=(i,j) in ((0,2),(0,3),(1,4),(2,4),(3,4))
            fit.append([version,i,j,gap,volume,int(expected)])
            assert (gap<1e-5)==expected and volume<1e-6,fit[-1]
        print(catalogue[-1],flush=True)
    view.export(str(DEST/"AD.step"))
    finish_step(DEST/"AD.step")
    blank=slab(PAD_W,PAD_D,1.14,r=.65)
    write(blank,"AD03")
    drawing=DEST/"AD03.dxf"
    cq.exporters.export(blank.faces(">Z").wires(),str(drawing))
    # Match the repository's LF checkout policy before recording the hash.
    drawing.write_bytes(drawing.read_bytes().replace(b"\r\n",b"\n"))
    export(a,target=DEST/"saddle.bin",palette=C|dict(frame="#466884",shim="#acb8bc",pad="#282e38"))
    table(DEST/"grades.csv","grade code lift_mm shoe_mm pocket_mm gross_g extra_g".split(),
          [[v,k,*np.round(vals,6)] for v,k,*vals in catalogue])
    table(OUT/"ad-seat.csv","grade first second clearance_mm overlap_mm3 intended".split(),fit)
    save("ad-solid.json",{p.name:sha256(p.read_bytes()).hexdigest() for p in DEST.iterdir()
                         if p.name!="Mount.step" and p.suffix in (".bin",".step",".dxf")})


if __name__=="__main__":
    make()
