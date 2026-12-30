"""AE. A single machined guard spanning both decks. Z0 is the keel bottom."""
from hashlib import sha256
from itertools import combinations
import cadquery as cq
from design import OUT, ROOT, table, save, finish_step
from mechanics import Assembly,export
from rear_cad import block, assembly as previous, COLORS
from thread import thread

DEST=ROOT/"fabrication"/"guard"
FINISH=COLORS|dict(anodize="#354654",cut="#d13a24",power="#b27622")


def cheek(side):
    # Full-depth web. Relief cuts through the sides leave three radiused chords.
    work=cq.Workplane("XZ",origin=(0,38*side+1.75,0))
    face=[(-204,27),(-195,27),(-134,3.6),(-125,3.6),(-125,42.4),
          (-134,42.4),(-195,83),(-204,83)]
    p=work.polyline(face).close().extrude(3.5)
    p=p.edges("|Y").filter(lambda e: -200<e.Center().x<-130).fillet(6)
    for outline in ([(-197,32),(-197,78),(-164,56)],
                    [(-188,30),(-137,10),(-137,38),(-159,52)]):
        hole=work.polyline(outline).close().extrude(6,both=True).edges("|Y").fillet(4.)
        p=p.cut(hole)
    p=p.edges("not |Y").fillet(.55)
    # Machine the full post from the same billet. Full overlap between the
    # pillar and both chords replaces the shallow lip on the top face.
    pillar=block(13,9,40,-127.5,side*36,23,2,"|Z")
    p=p.union(pillar)
    return p


def shell(taps=True):
    # One continuous rounded lip, no separate plates meeting on corners.
    p=block(19,84,64,-212.5,0,55,8)
    p=p.edges("<X").fillet(1.3)
    pocket=block(20,77,54,-215,0,55,5).edges(">X").fillet(1.15)
    p=p.cut(pocket)
    p=p.edges("<X").filter(lambda e:abs(e.Center().y)<39 and abs(e.Center().z-55)<27.5).fillet(.85)
    for side in (-1,1):
        p=p.cut(block(4,21.08,36.83,-204,side*20,55,.35))
        p=p.union(cheek(side))
    # Blend both sides of each deep web into the guard.
    p=p.edges("|Z").filter(lambda e:abs(e.Center().x+203)<.01 and
                           35<abs(e.Center().y)<40 and e.Length()>52).fillet(1.65)
    for y in (-36,36):
        for z in (3,36):
            bore=thread(7,True) if taps else cq.Workplane("XY").circle(1.5).extrude(7)
            p=p.cut(bore.translate((-126,y,z)),clean=False)
    assert p.val().isValid() and len(p.solids().vals())==1
    return p


def assembly():
    old,_,tags=previous()
    a=Assembly()
    part=shell()
    a.add("AE01 guard",part,(0,0,0),"anodize","frame")
    for y in (-36,36):
        a.bolt(-126,y,0,8,True,"guard")
        a.bolt(-126,y,46,8,False,"guard")
        a.add("AE02 legend",block(.08,24,2.25,0,0,0,.65),(-222.04,y*20/36,84.4),
              "power" if y<0 else "cut","frame")
    a.items=[(n.replace("M3x8","AE06 M3x8"),*r) for n,*r in a.items]
    a.items.extend(row for row in old.items if row[0].startswith(("AC03 ","AC04 ","AC05 ")) and " mark " not in row[0])
    return a,part,tags


def generate():
    DEST.mkdir(parents=True,exist_ok=True)
    a,p,tags=assembly()
    print("Guard",p.val().Volume()*.0027,p.val().Center(),flush=True)
    for key,part in (("AE01",p),("AE01-fe",shell(False))):
        path=DEST/(key+".step")
        cq.exporters.export(part,str(path))
        finish_step(path)
        check=cq.importers.importStep(str(path)).val()
        assert check.isValid() and len(check.Solids())==1 and abs(check.Volume()-part.val().Volume())<.01
    export(a,target=DEST/"guard.bin",palette=FINISH)
    product=cq.Assembly(name="AE_guard")
    full={}
    for n,s,l,c,*_ in a.items:
        product.add(s,loc=l,name=n.replace(" ","_"),color=cq.Color(FINISH[c]))
        full[n]=s.moved(l)
    file=DEST/"Guard.step"
    product.export(str(file))
    finish_step(file)
    check=cq.importers.importStep(str(file)).val()
    assert check.isValid() and len(check.Solids())==len(full)
    contacts=[]
    for (n,s),(k,v) in combinations(full.items(),2):
        if not n.startswith("AE01") and (s.Center()-v.Center()).Length>48:continue
        gap=s.distance(v)
        if gap<1e-6:
            vol=sum(piece.Volume() for piece in s.intersect(v).Solids())
            if vol>1e-6:print(n,k,vol,flush=True)
            contacts.append((n,k,vol))
    table(OUT/"ae-joints.csv","first second interference_mm3".split(),contacts)
    print("links",len(contacts),flush=True)
    assert max(c[-1] for c in contacts)<1e-6
    save("ae-solid.json",dict(guard_g=p.val().Volume()*.0027,center=p.val().Center().toTuple(),
          items=len(full),sha256={x.name:sha256(x.read_bytes()).hexdigest()
          for x in DEST.iterdir() if x.suffix in (".bin",".step")}))


if __name__=="__main__":
    generate()
