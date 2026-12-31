"""Package envelopes in the AF installation. Front silk is in Gerber coordinates."""
import cadquery as cq
import ag_board as pcb
from mechanics import slab,ring
from design import finish_step

T=1.5748
SILVER="#bbb9b2"


def local(variant):
    pcb.cell(variant)
    pad,bore,mlcc,chip,end=[],[],[],[],[]
    for (ref,k),(_,x,y,w,h,d,_) in pcb.PADS.items():
        if d:
            bore.append(ring(d/2,T+1).val().translate((x,-y,-.5)))
            if k:pad.append(ring(w/2,.045,d/2).val().translate((x,-y,T)))
        else:
            pad.append(slab(w,h,.055,r=.05).val().translate((x,-y,T)))
    yield "Board",slab(20.32,17.78,T).val().cut(*bore),"#115650"
    yield "Lands",cq.Compound.makeCompound(pad),"#ceb277"
    for ref,(w,h,d) in pcb.BODY.items():
        if d==0:continue
        x,y=pcb.CENTRES[ref]
        if ref=="U1":
            # Flush mark. A proud dot here would penetrate the AU03 film.
            ink=ring(.24,.008).val().translate((x+1.75,-y-2,T+.055+d-.008))
            body=slab(w,h,d,r=.25).val().translate((x,-y,T+.055))
            yield "U1",body.cut(ink),"#23252b"
            yield "Index",ink,"#b7b8b4"
        else:
            a=.46 if w>2 else .21
            group=mlcc if ref.startswith("C") else chip
            group.append(slab(w-2*a,h,d,r=.048).val().translate((x,-y,T+.055)))
            for s in (-1,1):
                end.append(slab(a,h,d,r=.05).val().translate((x+s*(w-a)/2,-y,T+.055)))
    yield "Ceramic",cq.Compound.makeCompound(mlcc),"#bc9062"
    yield "Film",cq.Compound.makeCompound(chip),"#303238"
    yield "Metallization",cq.Compound.makeCompound(end),SILVER


def installed():
    for variant,y in (("L",-22.5),("S",22.5)):
        assembly=cq.Assembly(name="AG01")
        for n,p,c in local(variant):
            assert p.isValid()
            assembly.add(p,name=n,color=cq.Color(c))
            yield f"AG_{variant}_{n}",p.translate((-98,y,53)),c
        if variant=="L":
            path=pcb.FAB/"AG01.step"
            assembly.export(str(path))
            finish_step(path)
